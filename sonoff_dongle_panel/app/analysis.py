"""The radio analysis: what can be measured here, the measures, and their page.

It never stops Zigbee and changes nothing. When the user starts it, it asks SMLIGHT dongles
only for the name of their chip. By itself it reads again the errors now and then, to know
the state of the network over a whole day. If a part is missing or refused, the others still work. Only the errors of the last days,
the chips and the last analysis are saved, in the folder of the app. Nothing is sent.
"""

import asyncio
import hashlib
import json
import logging
import platform
import re
import time
from collections import Counter, deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from aiohttp import web

import history
import pages
import radio
import radio_page
import supervisor
from discovery import SMLIGHT, Registry

LOG = logging.getLogger("panel")

PAUSE_SECONDS = 2  # between two Wi-Fi measures
FRESH_SECONDS = 300  # opening the page looks again at what is there after this time
WATCH_SECONDS = 600  # how often the new errors are read when no page is open
STALE_SECONDS = history.LATE  # older than this, the state is not known
MAX_PARTS = 10  # of a log, in one reading: the rest at the next one
TALK_SECONDS = 6 * 3600  # who transmits too much: the older messages weigh less and less
FAILURES = 2  # in a row, then the measure stops
MAX_NETWORKS = 30
HOST_RE = re.compile(r"^(?:tcp|socket)://\[?([^/:\]]+)", re.I)
ARCHITECTURES = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "aarch64", "arm64": "aarch64"}


def clock() -> datetime:
    return datetime.now(UTC)


def short_id(kind: str, name: str) -> str:
    return hashlib.sha256(f"{kind}:{name}".encode()).hexdigest()[:8]


@dataclass
class Reading:
    """What one reading of a log found."""

    readers: dict[str, radio.LogReader]
    joined: bool = False  # it starts exactly where the last one ended
    problem: str = ""
    full: bool = False  # as many lines as one answer can have
    place: dict = field(default_factory=dict)  # where to start next time
    heads: list = field(default_factory=list)  # its first lines, if older ones may exist


class Analysis:
    def __init__(self, reader: supervisor.Reader, registry: Registry, read_chips,
                 folder: Path | None = None, unlocked=lambda: True, donated=lambda: True) -> None:
        """read_chips(dongle) returns the radios of an SMLIGHT dongle: smlight.Mirror.chips.

        unlocked(): whether the donation code includes the analysis. Without it only the colours are given.
        donated(): whether there is a code, also without the analysis.
        """
        self._unlocked, self._donated = unlocked, donated
        self._reader, self._registry, self._read_chips = reader, registry, read_chips
        self._store = history.Store(folder)
        self._chips = self._store.chips  # dongle id -> chip and firmware of its radios
        last = self._store.last  # what was found before the app restarted
        self._asked: set[str] = set(last.get("asked", ()))  # dongles already asked for their chip
        self._task: asyncio.Task | None = None
        self._step, self._done = "", 0
        self._detected = float("-inf")
        self._finished = last.get("finished", 0.0)  # when the last complete analysis ended
        self._level = last.get("level", "")  # its result: the worst of the networks
        self._home: dict | None = None
        self._home_why = "wait"
        self._cards: list[str] = []
        self._cards_why = "wait"
        self._apps: list[dict] = []
        self._apps_why = "wait"
        self._logs: dict[str, dict] = {}  # radio id -> errors, rates or why not
        self._talk = self._store.talk  # radio id -> messages and seconds
        self._read = float("-inf")  # when the logs were last read
        self._quiet = False  # the work going on was not asked by the user
        self._watcher: asyncio.Task | None = None
        self._found: list[dict] = last.get("networks", [])  # the Wi-Fi networks measured
        self._measured = last.get("measured", 0)  # how many times
        self._scan_why = last.get("why", "")
        self._channels: dict[str, int] = last.get("channels", {})  # written by the user
        self._networks: list[tuple[int, int | None]] = last.get("manual", [])  # written by the user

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
        """Page, data and commands: only administrators, and only with the donation code."""
        if not self.is_admin(request) or not self._unlocked():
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
        elif not self._unlocked():
            page, status = radio_page.locked(lang, request.headers["X-Ingress-Path"], self._donated()), 403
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
        self._remember()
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
        self._note_zha()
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
        self._note_zha()
        self._step = "logs"
        await asyncio.gather(self._read_logs(), self._ask_chips())
        await self._scan()
        self._finished, self._level = radio.epoch(clock()), self._worst()
        self._remember()

    def _remember(self) -> None:
        """Save the last analysis: it is still there after a restart."""
        self._store.last = {
            "finished": self._finished, "level": self._level, "why": self._scan_why, "measured": self._measured,
            "networks": self._found, "asked": sorted(self._asked),
            "channels": self._channels, "manual": self._networks,
        }
        self._store.save(radio.epoch(clock()))

    async def _ask_chips(self) -> None:
        dongles = [d for d in self._registry.usable() if d.brand is SMLIGHT and d.present]
        found = await asyncio.gather(*(self._read_chips(d) for d in dongles))
        self._asked |= {d.id for d in dongles}
        self._chips.update({d.id: radios for d, radios in zip(dongles, found) if radios})
        self._store.save(radio.epoch(clock()))

    def _chip(self, dongle: str, item: dict) -> str:
        """The chip told by the dongle. With several radios, the one of this family or firmware."""
        kind = radio.family(item["firmware_type"])
        radios = [r for r in self._chips.get(dongle, [])
                  if not kind or radio.family(r["chip"]) in ("", kind)]
        if len(radios) > 1:
            radios = [r for r in radios if r["firmware"] and r["firmware"] == item["firmware"]]
        return radios[0]["chip"] if len(radios) == 1 else item["chip"]

    def _chip_later(self, dongle: str) -> bool:
        """Not known yet, but the analysis can ask the dongle."""
        return any(d.id == dongle and d.brand is SMLIGHT and d.id not in self._asked
                   for d in self._registry.usable())

    def _z2m_apps(self) -> list[dict]:
        found = [a for a in self._apps if supervisor.Z2M_RE.search(a["slug"])]
        return [a for a in found if a["state"] == "started"] or found

    def _note_zha(self) -> None:
        zha = (self._home or {}).get("zha")
        if not zha or zha["log"] is None:
            return
        now, one = radio.epoch(clock()), self._store.network(short_id("zha", ""))
        joined = bool(one.cover) and now - one.cover[-1][1] <= history.LATE
        one.add_zha(zha["log"], radio.Devices(zha["devices"]), now, joined)
        self._store.save(now)

    async def _part(self, slug: str, make, place: dict, follow: bool, readers=None) -> Reading:
        """Read a log: follow=True only what comes after the place, otherwise its last lines."""
        tips = place.get("tips", [])
        tail, new = history.Tail(tips), readers or make()
        whole = {} if follow else make()

        def feed(line: str) -> None:
            for one in (new if tail.feed(line) else whole).values():
                one.feed(line)

        after = (place["cursor"], max(place["count"] - len(tips), 0)) if follow else None
        problem = cursor = ""
        try:
            cursor = await self._reader.log(slug, feed, after)
        except supervisor.Refused:
            problem = "denied"
        except supervisor.Unavailable as err:
            problem, cursor = "no_answer", err.cursor
        return Reading(
            new if tail.found or follow else whole, tail.found, problem,
            follow and tail.count >= supervisor.LOG_LINES,
            {"cursor": cursor, "count": tail.count, "tips": list(tail.tips)} if tail.count else {},
            # Fewer lines than asked: the log has no older ones.
            tail.heads if cursor and tail.count >= supervisor.LOG_LINES - supervisor.OVERLAP else [],
        )

    async def _follow(self, slug: str, make, place: dict) -> Reading:
        """Only the new lines, if the point reached is still in the log. Otherwise what is left."""
        if place.get("cursor") and place["tips"]:
            found = await self._part(slug, make, place, True)
            for _ in range(MAX_PARTS - 1):
                if not found.joined or not found.full or found.problem:
                    break
                more = await self._part(slug, make, found.place, True, found.readers)
                if not more.joined:
                    break
                found = more
            if found.joined:
                return found
        return await self._part(slug, make, place, False)

    async def _read_back(self, slug: str, make) -> None:
        """The first time, look further back: a part at a time, up to 24 hours or to the first line.

        Each part is saved at once: if something stops the reading, it goes on from there.
        """
        for _ in range(MAX_PARTS):
            place = self._store.logs.get(slug, {})
            if not (back := place.get("back")):
                return
            tail, readers, older = history.Tail(back["heads"]), make(), 0
            waiting: deque[str] = deque()  # the lines that may be the first ones already read

            def feed(line: str) -> None:
                nonlocal older
                if tail.feed(line) or tail.found:
                    return
                waiting.append(line)
                if len(waiting) >= len(back["heads"]):
                    older += 1
                    line = waiting.popleft()
                    for name in back["networks"]:
                        readers[name].feed(line)

            try:
                cursor = await self._reader.log(
                    slug, feed, (back["cursor"], supervisor.OVERLAP - supervisor.LOG_LINES))
            except (supervisor.Refused, supervisor.Unavailable):
                return  # again at the next reading
            now, more = radio.epoch(clock()), {}
            if tail.found and older:
                for name, one in back["networks"].items():
                    if name in readers and self._store.network(name).add_before(readers[name], now, one):
                        more[name] = one
            full = older >= supervisor.LOG_LINES - 2 * supervisor.OVERLAP
            place["back"] = ({"cursor": cursor, "heads": tail.heads, "networks": more}
                             if more and full and cursor else None)
            self._store.save(now)

    async def _read_logs(self) -> None:
        bridges, apps = self._bridges(), self._z2m_apps()
        results: dict[str, dict] = {}
        candidates: dict[str, list[tuple[radio.LogReader, Reading, str]]] = {}
        why = self._apps_why or ("" if apps else "no_app")
        makers = {}
        places = self._store.logs
        known = {name for place in places.values() for name in place["networks"]}
        silent = set()  # apps whose log could not be read at all: the place stays good
        for app in apps:
            targets, slug = bridges or [self._app_radio(app)], app["slug"]

            def make(targets=tuple(targets)) -> dict[str, radio.LogReader]:
                return {r["id"]: radio.LogReader(radio.Devices(r["devices"]), r["base"])
                        for r in targets}

            makers[slug] = make
            # For a network never read before, the lines already passed are needed too.
            place = places.get(slug, {}) if all(r["id"] in known for r in targets) else {}
            reading = await self._follow(slug, make, place)
            readers = reading.readers
            if reading.problem and not reading.place:
                silent.add(slug)
            for name, one in readers.items():
                sure = len(apps) == 1 and len(targets) == 1 or not bridges or one.ours
                told = reading.joined and name in place.get("networks", ()) and not any(
                    r.ours for r in readers.values())
                # A log cut short by a slow connection is still worth reading.
                if reading.problem and not one.understood:
                    why = reading.problem
                elif sure or told:
                    candidates.setdefault(name, []).append((one, reading, slug))
        # From here on nothing waits: what was read and where it ended are saved together.
        now, read = radio.epoch(clock()), {}
        back: dict[str, dict] = {}  # app -> networks whose older lines may still be in the log
        for target in bridges or [self._app_radio(a) for a in apps]:
            name, found = target["id"], candidates.get(target["id"], [])
            if len(found) != 1:
                results[name] = {"why": why or "which_log"}
                continue
            reader, reading, slug = found[0]
            if not reader.understood and (reader.lines or not reading.joined):
                results[name] = {"why": "format" if reader.lines else "empty"}
                continue
            one = self._store.network(name)
            if not reader.first and not (reading.joined and one.cover):
                results[name] = {"why": "undated"}
                continue
            complete = not reading.problem and not reading.full
            one.add(reader, now, reading.joined, complete, target["started"])
            if target["level"] == "error" or reader.undated:
                one.restart(now)
            elif not reading.joined and reading.heads:
                begin, _, events = reader.moments(now)
                if one.cover[-1][0] == begin > now - radio.YELLOW_WINDOW.total_seconds():
                    firmware = next(([k[3:], t] for t, k, _ in events if k[:3] == "fw:"), None)
                    back.setdefault(slug, {})[name] = {"from": begin, "fw": firmware}
            read.setdefault(slug, (reading, []))[1].append(name)
            results[name] = {"why": "", "cut": reading.problem, "undated": reader.undated,
                             "rates": self._rates(name, reader)}
        for app in apps:
            if app["slug"] in read:
                reading, names = read[app["slug"]]
                older = places.get(app["slug"], {}).get("back") if reading.joined else None
                if found := back.get(app["slug"]):
                    older = {"cursor": reading.place["cursor"], "heads": reading.heads, "networks": found}
                places[app["slug"]] = {**reading.place, "networks": names, "back": older}
            elif app["slug"] not in silent:  # what was not understood is not covered: next time, from the beginning
                places.pop(app["slug"], None)
        self._logs, self._read = results, time.monotonic()
        self._store.save(now)
        for slug, make in makers.items():
            await self._read_back(slug, make)

    def _rates(self, name: str, reader: radio.LogReader) -> dict[str, float]:
        """Messages per second, added up over the readings."""
        counts, seconds = self._talk.get(name, ({}, 0.0))
        counts, seconds = Counter(counts) + reader.published, seconds + reader.seconds
        if seconds > TALK_SECONDS:
            counts, seconds = Counter({k: n / 2 for k, n in counts.items()}), seconds / 2
        self._talk[name] = counts, seconds
        return radio.rates(counts, seconds)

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
        self._found = radio.anonymous(radio.networks(measures))
        self._measured, self._scan_why = len(measures), "" if measures else why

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
        kept = self._store.networks.get(item["id"])
        errors = (kept.result(radio.epoch(clock()), devices.show) if kept and kept.cover else None)
        if item["system"] == "ZHA":
            if errors:  # what it does not tell cannot be excluded
                errors |= {"settled": False, "partial": True}
            return {"errors": errors, "why": "" if errors else "no_answer",
                    "talk": None, "talk_why": "zha", "talk_from": ""}
        if not item["system"]:
            return {"errors": None, "why": "no_network", "talk": None,
                    "talk_why": "no_network", "talk_from": ""}
        log = self._logs.get(item["id"], {"why": "not_yet"})
        coordinators = {d["ieee"] for d in item["devices"] if d["coordinator"]}
        rates = {devices.show(i): r for i, r in (item["rates"] or {}).items()
                 if i not in coordinators}
        source = "health" if rates else "log"
        talk = radio.talkers(
            rates or {devices.show(n): r for n, r in (log.get("rates") or {}).items()})
        if errors:
            errors["undated"] = log.get("undated", 0)
        return {
            "errors": errors, "why": "" if errors else log["why"], "talk": talk,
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
        kept, show = self._store.networks.get(item["id"]), radio.Devices(item["devices"]).show
        return [(when, kind, show(name) if name else "", times)
                for when, kind, name, times in (kept.failures if kept else [])]

    def _status(self, item: dict, alone: bool, now: datetime) -> dict:
        """The colour of a network. alone: no other network is known here."""
        online, problem, partial = item["online"], "", ""
        kept, seconds = self._store.networks.get(item["id"]), radio.epoch(now)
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
            if not problem and log["undated"]:
                problem = "undated"
            partial = "low_level" if item["level"] == "error" else ""
            if online is False and not alone and not self._bridges():
                online = None  # an app installed but not used: another network works here
        show = radio.Devices(item["devices"]).show
        gone = tuple(show(d["name"] or d["ieee"]) for d in item["devices"] if not d["reachable"])
        holes = kept.holes(seconds) if kept else []
        found = radio.status(
            radio.utc(seconds), online, self._failures(item), kept.since(seconds) if kept else None,
            problem, partial, gone, tuple((radio.utc(a), radio.utc(b)) for a, b in holes))
        if found["level"] == "green" and not item["watched"]:
            found["say"].append(["w_unwatched"])
        return found

    def _coloured(self, errors: dict | None, failures: list[tuple], now: datetime) -> dict | None:
        """The errors, with the colour of each hour and which devices failed just now."""
        if not errors:
            return errors
        recent = {f[2] for f in radio.within(failures, radio.RED_WINDOW, radio.utc(radio.epoch(now)))}

        def devices(part: dict) -> dict:
            return {**part, "devices": [{**d, "level": "red" if d["name"] in recent else "yellow"}
                                        for d in part["devices"]]}

        return {
            **devices(errors), "before": devices(errors["before"]),
            "early": not errors["settled"],
            "hours": [{**h, "level": radio.hour_level(sum(h["kinds"].values()))}
                      for h in errors["hours"]],
        }

    def _worst(self) -> str:
        radios, now = self._radios(), clock()
        return max((self._status(r, len(radios) == 1, now)["level"] for r in radios), key=radio.LEVELS.index)

    def last(self) -> dict:
        """The last complete analysis, as saved: for the list, that starts nothing."""
        if not self._unlocked():
            return {"locked": True}
        return {"locked": False, "finished": self._finished, "level": self._level}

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
        if self._measured:
            networks, source = self._found, "scan"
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
            show = radio.Devices(item["devices"]).show
            unreachable = [{"name": show(d["name"] or d["ieee"]), "seen": d.get("seen", "")}
                           for d in item["devices"] if not d.get("reachable", True)]
            result = self._errors_of(item)
            shown.append(
                {
                    **{k: item[k] for k in ("id", "system", "name", "version", "online",
                                            "firmware_type", "firmware", "level")},
                    "chip": chip, "chip_later": not chip and self._chip_later(dongle),
                    "family": family,
                    "experimental": family not in radio.TESTED,
                    "antenna": dongle, "connection": connection,
                    "channel": channel, "ask_channel": manual,
                    "suspect": radio.suspect(networks, channel) if networks and channel else None,
                    "unreachable": unreachable,
                    **result,
                    "errors": self._coloured(result["errors"], self._failures(item), now),
                    "status": self._status(item, len(radios) == 1, now),
                    "diagnosis": radio.diagnose(
                        channel, networks, self._measured, result["errors"], result["talk"],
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
                 "chip_later": not self._chips.get(d.id) and self._chip_later(d.id),
                 **users.get(d.id, nobody)}
                for d in self._registry.listed()
            ],
            "radios": shown,
            "own": own, "close": radio.neighbours([n["channel"] for n in own]),
            "ask_thread": not (self._home or {}).get("thread"),
            "thread_channel": self._channels.get("thread"),
            "wifi": {
                "source": source, "measured": self._measured, "why": self._scan_why,
                "networks": [
                    {k: n[k] for k in ("name", "channel", "width", "signal", "seen")}
                    for n in networks or []
                ],
                "channels": radio.channel_table(networks or []),
            },
        }
