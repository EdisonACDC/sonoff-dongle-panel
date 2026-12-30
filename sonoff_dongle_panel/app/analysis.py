"""The radio analysis: what can be measured here, the measures, and their page.

It never stops Zigbee and changes nothing. When the user starts it, it asks SMLIGHT dongles
only for the name of their chip. By itself it reads again the errors now and then, to know
the state of the network over a whole day. If a part is missing or refused, the others still work. Everything stays in memory: nothing is saved or sent.
"""

import asyncio
import hashlib
import json
import logging
import platform
import re
import time
from datetime import datetime

from aiohttp import web

import pages
import radio
import radio_page
import supervisor
from discovery import SMLIGHT, Registry

LOG = logging.getLogger("panel")

PAUSE_SECONDS = 2  # between two Wi-Fi measures
FRESH_SECONDS = 300  # opening the page looks again at what is there after this time
WATCH_SECONDS = 900  # how often the errors are read again when no page is open
STALE_SECONDS = 2 * WATCH_SECONDS + 300  # older than this, the state is not known
FAILURES = 2  # in a row, then the measure stops
MAX_NETWORKS = 30
HOST_RE = re.compile(r"^(?:tcp|socket)://\[?([^/:\]]+)", re.I)
ARCHITECTURES = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "aarch64", "arm64": "aarch64"}


def clock() -> datetime:
    return datetime.now()


def short_id(kind: str, name: str) -> str:
    return hashlib.sha256(f"{kind}:{name}".encode()).hexdigest()[:8]


class Analysis:
    def __init__(self, reader: supervisor.Reader, registry: Registry, read_chips) -> None:
        """read_chips(dongle) returns the radios of an SMLIGHT dongle: smlight.Mirror.chips."""
        self._reader, self._registry, self._read_chips = reader, registry, read_chips
        self._chips: dict[str, list[dict]] = {}  # dongle id -> chip and firmware of its radios
        self._task: asyncio.Task | None = None
        self._step, self._done = "", 0
        self._detected = float("-inf")
        self._finished = 0.0  # when the last complete analysis ended
        self._home: dict | None = None
        self._home_why = "wait"
        self._cards: list[str] = []
        self._cards_why = "wait"
        self._apps: list[dict] = []
        self._apps_why = "wait"
        self._logs: dict[str, dict] = {}  # radio id -> errors, rates or why not
        self._history: dict[str, radio.History] = {}  # radio id -> failed commands of a day
        self._read = float("-inf")  # when the logs were last read
        self._quiet = False  # the work going on was not asked by the user
        self._watcher: asyncio.Task | None = None
        self._measures: list[list[dict]] = []
        self._scan_why = ""
        self._channels: dict[str, int] = {}  # written by the user
        self._networks: list[tuple[int, int | None]] = []  # written by the user

    # ------------------------------------------------------------------- requests

    def routes(self, app: web.Application) -> None:
        app.router.add_get("/radio", self.handle_page)
        app.router.add_get("/radio/data", self.handle_data)
        app.router.add_post("/radio/start", self.handle_start)
        app.router.add_post("/radio/manual", self.handle_manual)

    @staticmethod
    def is_admin(request: web.Request) -> bool:
        """Stricter than the rest of the app: without the groups, nobody enters."""
        groups = request.headers.get("X-Remote-User-Groups", "")
        return "system-admin" in groups.split(",")

    def _admins_only(self, request: web.Request, writes: bool = False) -> None:
        if not self.is_admin(request):
            raise web.HTTPForbidden
        site = request.headers.get("Sec-Fetch-Site", "same-origin")
        if writes and (request.headers.get("X-Panel-Radio") != "1" or site != "same-origin"):
            raise web.HTTPForbidden  # another site: it cannot add this header

    async def handle_page(self, request: web.Request) -> web.Response:
        lang = pages.language(request.headers.get("Accept-Language", ""))
        headers = {
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
        }
        if not self.is_admin(request):
            page, status = pages.message_page(lang, "forbidden"), 403
        else:
            self.refresh()
            page = radio_page.page(lang, request.headers["X-Ingress-Path"])
            status = 200
        return web.Response(text=page, status=status, content_type="text/html", headers=headers)

    async def handle_data(self, request: web.Request) -> web.Response:
        self._admins_only(request)
        self.refresh()
        return web.json_response(self.view(), headers={"Cache-Control": "no-store"})

    async def handle_start(self, request: web.Request) -> web.Response:
        """Start the analysis. It takes no parameters: the app decides what to read."""
        self._admins_only(request, writes=True)
        self._launch(self._everything())
        return web.json_response(self.view(), headers={"Cache-Control": "no-store"})

    async def handle_manual(self, request: web.Request) -> web.Response:
        """Channels written by the user. Only numbers in a range are accepted."""
        self._admins_only(request, writes=True)
        try:
            data = json.loads(await request.text())
            channels, networks = data["channels"], data["networks"]
            known = {r["id"] for r in self._radios()} | {"thread"}
            for name, channel in channels.items():
                if name not in known or type(channel) is not int or channel not in radio.ZIGBEE:
                    raise ValueError
            items = [(n["channel"], n["width"]) for n in networks]
            if len(items) > MAX_NETWORKS or not all(
                type(c) is int and 1 <= c <= 14 and (w is None or type(w) is int and w in (20, 40))
                for c, w in items
            ):
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            raise web.HTTPBadRequest from None
        self._channels, self._networks = dict(channels), items
        return web.json_response(self.view(), headers={"Cache-Control": "no-store"})

    # ----------------------------------------------------------------------- work

    def _launch(self, job, quiet: bool = False) -> None:
        if self._task and not self._task.done():
            if quiet or not self._quiet:
                job.close()  # one at a time
                return
            self._task.cancel()  # the user does not wait for a reading in the background
        self._step, self._quiet = "detect", quiet  # already true in the answer to who started it
        self._task = asyncio.create_task(self._guarded(job))

    def refresh(self) -> None:
        """Read again, in the background, what is no longer fresh. Only what is needed."""
        if time.monotonic() - self._detected > FRESH_SECONDS:
            self._launch(self._look(), quiet=True)

    async def _guarded(self, job) -> None:
        try:
            await job
        except Exception as err:  # a problem here must never stop the consoles
            LOG.error("Radio analysis stopped (%s)", type(err).__name__)
        finally:
            if asyncio.current_task() is self._task:
                self._step, self._quiet = "", False

    def start(self) -> None:
        """At the start of the app: look at what is there, without measuring the Wi-Fi."""
        self._launch(self._look(), quiet=True)
        self._watcher = asyncio.create_task(self._watch())

    async def _watch(self) -> None:
        while True:
            # Home Assistant may still be starting: try again soon.
            await asyncio.sleep(60 if self._home_why else WATCH_SECONDS)
            self._launch(self._look(), quiet=True)

    async def close(self) -> None:
        tasks = [t for t in (self._watcher, self._task) if t]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _look(self) -> None:
        await self._detect()
        await self._read_logs()

    async def _ask(self, call) -> tuple[object, str]:
        try:
            return await call, ""
        except supervisor.Refused:
            return None, "denied"
        except supervisor.Unavailable:
            return None, "no_answer"

    async def _detect(self) -> None:
        self._step = "detect"
        home, cards, apps = await asyncio.gather(
            self._ask(self._reader.home()),
            self._ask(self._reader.wifi_cards()),
            self._ask(self._reader.apps()),
        )
        self._home, self._home_why = home
        self._cards, self._cards_why = cards[0] or [], cards[1] or ("" if cards[0] else "no_card")
        self._apps, self._apps_why = apps[0] or [], apps[1]
        self._detected = time.monotonic()

    async def _everything(self) -> None:
        await self._detect()
        self._step = "logs"
        await asyncio.gather(self._read_logs(), self._ask_chips())
        await self._scan()
        self._finished = time.time()

    async def _ask_chips(self) -> None:
        dongles = [d for d in self._registry.usable() if d.brand is SMLIGHT and d.present]
        found = await asyncio.gather(*(self._read_chips(d) for d in dongles))
        self._chips.update({d.id: radios for d, radios in zip(dongles, found) if radios})

    def _chip(self, dongle: str, item: dict) -> str:
        """The chip told by the dongle. With several radios, the one of this family or firmware."""
        kind = radio.family(item["firmware_type"])
        radios = [r for r in self._chips.get(dongle, [])
                  if not kind or radio.family(r["chip"]) in ("", kind)]
        if len(radios) > 1:
            radios = [r for r in radios if r["firmware"] and r["firmware"] == item["firmware"]]
        return radios[0]["chip"] if len(radios) == 1 else item["chip"]

    def _z2m_apps(self) -> list[dict]:
        found = [a for a in self._apps if supervisor.Z2M_RE.search(a["slug"])]
        return [a for a in found if a["state"] == "started"] or found

    async def _read_logs(self) -> None:
        bridges = self._bridges()
        apps = self._z2m_apps()
        results: dict[str, dict] = {}
        now = clock()
        candidates: dict[str, list[tuple[radio.LogReader, str]]] = {}
        why = self._apps_why or ("" if apps else "no_app")
        for app in apps:
            targets = bridges or [self._app_radio(app)]
            readers = {
                r["id"]: radio.LogReader(radio.Devices(r["devices"]), r["base"]) for r in targets
            }

            def feed(line: str, readers=tuple(readers.values())) -> None:
                for one in readers:
                    one.feed(line)

            _, problem = await self._ask(self._reader.log(app["slug"], feed))
            for name, one in readers.items():
                # A log cut short by a slow connection is still worth reading.
                if problem and not one.understood:
                    why = problem
                elif len(apps) == 1 and len(targets) == 1 or not bridges or one.ours:
                    candidates.setdefault(name, []).append((one, problem))
        for target in bridges or [self._app_radio(a) for a in apps]:
            readers = candidates.get(target["id"], [])
            if len(readers) != 1:
                results[target["id"]] = {"why": why or "which_log"}
            elif not readers[0][0].understood:
                results[target["id"]] = {"why": "format" if readers[0][0].lines else "empty"}
            else:
                reader, cut = readers[0]
                history = self._history.setdefault(target["id"], radio.History())
                history.add(reader.first, reader.last, reader.errors, now)
                results[target["id"]] = {
                    "why": "", "cut": cut, "rates": reader.rates(),
                    "errors": reader.result(
                        self._local(target["started"]), now if target["online"] else None),
                }
        self._logs, self._read = results, time.monotonic()

    @staticmethod
    def _local(moment: float | None) -> datetime | None:
        try:
            return datetime.fromtimestamp(moment) if moment else None
        except (ValueError, OverflowError, OSError):
            return None

    async def _scan(self) -> None:
        self._step, self._done = "wifi", 0
        measures, why, failed = [], self._cards_why, 0
        while self._cards and self._done < radio.MEASURES and failed < FAILURES:
            points = []
            answers = [await self._ask(self._reader.scan(card)) for card in self._cards]
            for found, problem in answers:
                why = problem
                points += found or []
            if all(problem for _, problem in answers):
                failed += 1
                if why == "denied":
                    break
            else:
                failed, why = 0, ""
                measures.append(points)
            self._done += 1
            if self._done < radio.MEASURES:
                await asyncio.sleep(PAUSE_SECONDS)
        self._measures, self._scan_why = measures, "" if measures else why

    # --------------------------------------------------------------------- results

    def _bridges(self) -> list[dict]:
        found = (self._home or {}).get("bridges", {})
        return [
            {
                "id": short_id("mqtt", base), "system": "Zigbee2MQTT", "base": base,
                "name": base if len(found) > 1 else "", "devices": bridge.get("devices", []),
                "online": bridge.get("online"), "rates": bridge.get("rates"),
                "level": bridge["level"], "version": bridge["version"], "chip": "",
                "started": bridge.get("started"), "watched": bridge["watched"],
                **{k: bridge[k] for k in ("channel", "firmware_type", "firmware", "port")},
            }
            for base, bridge in sorted(found.items())
        ]

    @staticmethod
    def _app_radio(app: dict) -> dict:
        """Zigbee2MQTT seen only as an app: MQTT did not tell its channel."""
        return {
            "id": short_id("app", app["slug"]), "system": "Zigbee2MQTT", "base": "zigbee2mqtt",
            "name": app["name"], "devices": [], "online": app["state"] == "started",
            "rates": None, "level": "", "version": app["version"],
            "channel": None, "chip": "", "firmware_type": "", "firmware": "", "port": "",
            "started": None, "watched": False,
        }

    def _radios(self) -> list[dict]:
        found = self._bridges() or [self._app_radio(a) for a in self._z2m_apps()]
        if zha := (self._home or {}).get("zha"):
            found.append(
                {
                    "id": short_id("zha", ""), "system": "ZHA", "name": "",
                    "online": zha["online"], "watched": True,
                    "rates": None, "level": "", "version": "",
                    **{k: zha[k] for k in ("channel", "chip", "firmware_type", "firmware",
                                            "port", "devices")},
                }
            )
        # Without a known network the user can still write the channel.
        return found or [
            {
                "id": short_id("manual", ""), "system": "", "name": "", "online": None,
                "watched": False,
                "rates": None, "level": "", "version": "", "channel": None, "chip": "",
                "firmware_type": "", "firmware": "", "port": "", "devices": [],
            }
        ]

    def _antenna(self, port: str) -> tuple[str, str]:
        """(id of the dongle in the list, kind of connection) for a serial port."""
        if match := HOST_RE.match(port):
            host = match[1].lower()
            for dongle in self._registry.listed():
                if host == dongle.ip or host.split(".")[0] == dongle.name.lower():
                    return dongle.id, "network"
            return "", "network"
        return "", "usb" if port.startswith("/dev/") else ""

    def _errors_of(self, item: dict) -> dict:
        """Errors and messages of a radio, each with the reason if it is missing."""
        devices = radio.Devices(item["devices"])
        if item["system"] == "ZHA":
            entries = self._home["zha"]["log"]
            errors = radio.zha_errors(entries, devices) if entries is not None else None
            return {"errors": errors, "why": "" if errors else "no_answer",
                    "talk": None, "talk_why": "zha", "talk_from": ""}
        if not item["system"]:
            return {"errors": None, "why": "no_network", "talk": None,
                    "talk_why": "no_network", "talk_from": ""}
        log = self._logs.get(item["id"], {"why": "not_yet"})
        coordinators = {d["ieee"] for d in item["devices"] if d["coordinator"]}
        rates = {devices.by_ieee(i): r for i, r in (item["rates"] or {}).items()
                 if i not in coordinators}
        source = "health" if rates else "log"
        talk = radio.talkers(rates or log.get("rates") or {})
        return {
            "errors": log.get("errors"), "why": log["why"], "talk": talk,
            "talk_why": "" if talk else "not_yet" if log["why"] == "not_yet" else "few",
            "talk_from": source if talk else "",
        }

    def _capabilities(self, radios: list[dict]) -> list[dict]:
        """What can be analysed here: available, or why not."""
        real = [r for r in radios if r["system"]]
        z2m = [r for r in real if r["system"] == "Zigbee2MQTT"]
        channel = all(r["channel"] for r in real)
        if self._home_why:
            why_radio = self._home_why
        elif self._home and not self._home["mqtt"]:
            why_radio = "no_mqtt"
        else:
            why_radio = "nobody"
        logs_why = self._apps_why or ("" if self._z2m_apps() else "no_app")
        zha = any(r["system"] == "ZHA" for r in real)
        # With both, what ZHA does not tell makes the answer partial.
        partial = {}
        if zha:
            partial["errors"] = logs_why if z2m and logs_why else "zha_errors"
            if z2m:
                partial["talk"] = "zha_talk"
        items = [
            ("antennas", bool(self._registry.listed()), "no_antenna"),
            ("network", bool(real), why_radio),
            ("channel", bool(real) and channel, "write_channel"),
            ("thread", bool((self._home or {}).get("thread")), self._home_why or "no_thread"),
            ("wifi", not self._cards_why, self._cards_why),
            ("errors", zha or bool(z2m and not logs_why),
             logs_why if z2m or self._apps_why else "nobody"),
            ("talk", bool(z2m), "zha" if zha else "nobody"),
            ("scan", False, "version2"),
        ]
        return [
            {"id": name, "state": "no", "why": why} if not ok
            else {"id": name, "state": "partial" if name in partial else "yes",
                  "why": partial.get(name, "")}
            for name, ok, why in items
        ]

    def _own_networks(self, radios: list[dict]) -> list[dict]:
        """Every Zigbee and Thread network of this Home Assistant with a known channel."""
        found = []
        for item in radios:
            if channel := item["channel"] or self._channels.get(item["id"]):
                found.append({"id": item["id"], "kind": "zigbee", "channel": channel,
                              "name": " ".join(filter(None, (item["system"], item["name"])))})
        thread = (self._home or {}).get("thread") or []
        if not thread and (channel := self._channels.get("thread")):
            thread = [{"name": "", "channel": channel}]
        return found + [{"id": "", "kind": "thread", **t} for t in thread]

    def _failures(self, item: dict) -> list[tuple]:
        if item["system"] == "ZHA":
            return radio.zha_failures(self._home["zha"]["log"] or [], radio.Devices(item["devices"]))
        history = self._history.get(item["id"])
        return history.failures if history else []

    def _status(self, item: dict, alone: bool, now: datetime) -> dict:
        """The colour of a network. alone: no other network is known here."""
        online, problem, partial, since = item["online"], "", "", None
        if time.monotonic() - self._read > STALE_SECONDS:
            return {"level": "grey", "say": [["why_wait"]], "do": [], "to": "can"}
        if not item["system"]:
            problem = self._home_why or "no_network"
        elif item["system"] == "ZHA":
            problem = "no_answer" if self._home["zha"]["log"] is None else ""
            partial = "w_zha"
        else:
            log = self._logs.get(item["id"], {"why": "no_answer"})
            problem = log["why"] or log["cut"]
            if not problem and log["errors"]["undated"]:
                problem = "undated"
            partial = "low_level" if item["level"] == "error" else ""
            if history := self._history.get(item["id"]):
                since = history.since
            if online is False and not alone and not self._bridges():
                online = None  # an app installed but not used: another network works here
        gone = tuple(d["name"] or d["ieee"] for d in item["devices"] if not d["reachable"])
        found = radio.status(now, online, self._failures(item), since, problem, partial, gone)
        if found["level"] == "green" and not item["watched"]:
            found["say"].append(["w_unwatched"])
        return found

    def _coloured(self, errors: dict | None, failures: list[tuple], now: datetime) -> dict | None:
        """The errors, with the colour of each hour and which devices failed just now."""
        if not errors:
            return errors
        recent = {f[2] for f in radio.within(failures, radio.RED_WINDOW, now)}

        def devices(part: dict) -> dict:
            return {**part, "devices": [{**d, "level": "red" if d["name"] in recent else "yellow"}
                                        for d in part["devices"]]}

        return {
            **devices(errors), "before": devices(errors["before"]),
            "early": not radio.settled(errors),
            "hours": [{**h, "level": radio.hour_level(sum(h["kinds"].values()))}
                      for h in errors["hours"]],
        }

    def lights(self) -> dict[str, str]:
        """The colour of each dongle in the list: the worst of its networks."""
        self.refresh()
        radios, now, found = self._radios(), clock(), {}
        for item in radios:
            dongle, _ = self._antenna(item["port"])
            level = self._status(item, len(radios) == 1, now)["level"]
            found[dongle] = max(found.get(dongle, level), level, key=radio.LEVELS.index)
        return {d.id: found.get(d.id, "grey") for d in self._registry.listed()}

    def view(self) -> dict:
        """Everything the page shows. No secret, no hardware address of the networks."""
        radios = self._radios()
        scanned = radio.networks(self._measures)
        if self._measures:
            networks, source = scanned, "scan"
        elif self._networks:
            networks, source = radio.manual_networks(self._networks), "manual"
        else:
            networks, source = None, ""
        own = self._own_networks(radios)
        shown, users, now = [], {}, clock()
        for item in radios:
            manual = item["channel"] is None
            channel = self._channels.get(item["id"]) if manual else item["channel"]
            dongle, connection = self._antenna(item["port"])
            chip = self._chip(dongle, item)
            family = radio.family(chip) or radio.family(item["firmware_type"])
            if dongle:
                users[dongle] = {"system": item["system"], "firmware": item["firmware"],
                                 "firmware_type": item["firmware_type"]}
            taken = tuple(n["channel"] for n in own if n["id"] != item["id"])
            unreachable = [{"name": d["name"] or d["ieee"], "seen": d.get("seen", "")}
                           for d in item["devices"] if not d.get("reachable", True)]
            result = self._errors_of(item)
            shown.append(
                {
                    **{k: item[k] for k in ("id", "system", "name", "version", "online",
                                            "firmware_type", "firmware", "level")},
                    "chip": chip, "family": family,
                    "experimental": family not in radio.TESTED,
                    "antenna": dongle, "connection": connection,
                    "channel": channel, "ask_channel": manual,
                    "suspect": radio.suspect(networks, channel) if networks and channel else None,
                    "unreachable": unreachable,
                    **result,
                    "errors": self._coloured(result["errors"], self._failures(item), now),
                    "status": self._status(item, len(radios) == 1, now),
                    "diagnosis": radio.diagnose(
                        channel, networks, len(self._measures), result["errors"], result["talk"],
                        taken, len(unreachable),
                    ),
                }
            )
        nobody = {"system": "", "firmware": "", "firmware_type": ""}
        return {
            "step": "" if self._quiet else self._step, "red": radio.RED_FAILURES,
            "done": self._done, "measures": radio.MEASURES,
            "finished": self._finished,
            "arch": ARCHITECTURES.get(platform.machine().lower(), platform.machine()),
            "can": self._capabilities(radios),
            "antennas": [
                {"id": d.id, "brand": d.brand.name, "model": d.model, "name": d.name,
                 "chip": " + ".join(r["chip"] for r in self._chips.get(d.id, [])),
                 **users.get(d.id, nobody)}
                for d in self._registry.listed()
            ],
            "radios": shown,
            "own": own, "close": radio.neighbours([n["channel"] for n in own]),
            "ask_thread": not (self._home or {}).get("thread"),
            "thread_channel": self._channels.get("thread"),
            "wifi": {
                "source": source, "measured": len(self._measures), "why": self._scan_why,
                "networks": [
                    {k: n[k] for k in ("name", "channel", "width", "signal", "seen")}
                    for n in networks or []
                ],
                "channels": radio.channel_table(networks or []),
            },
        }
