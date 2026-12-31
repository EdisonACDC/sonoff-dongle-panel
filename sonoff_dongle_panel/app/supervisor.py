"""Everything this app asks to the Supervisor and to Home Assistant. It reads, with one exception:
it can add, install and start Remote Router Mirror, and no other app.

The `manager` role would allow much more: this is the only module that uses it, and it can
only make the calls in CALLS, ACTIONS and COMMANDS. There is no way to pass an address: callers
name a call, and the names of cards and apps must come from a previous answer of the
Supervisor. Secrets that may be in the answers (network key, passwords) are dropped here.
"""

import asyncio
import json
import logging
import re

import aiohttp

LOG = logging.getLogger("panel")

SUPERVISOR_URL = "http://supervisor"
HOME_URL = "ws://supervisor/core/websocket"
METHOD = "GET"  # for every call in CALLS
CALLS = {
    "network": "/network/info",
    "accesspoints": "/network/interface/{name}/accesspoints",
    "addons": "/addons",
    "logs": "/addons/{name}/logs",
}
# The only app that can be installed and started, only when an administrator asks: always this one,
# from its own repository. The number is how the Supervisor calls that address.
ROUTER_REPOSITORY = "https://github.com/EdisonACDC/remote-router-mirror"
ROUTER = "faa5c6cb_remote_router_mirror"
ACTIONS = {
    "repository": ("/store/repositories", {"repository": ROUTER_REPOSITORY}),
    "install": (f"/store/addons/{ROUTER}/install", {}),
    "start": (f"/addons/{ROUTER}/start", {}),
}
ACT_SECONDS = {"repository": 300, "install": 3600, "start": 180}  # a slow device or connection
# What the Supervisor says when it refuses, in its own words, and what it means.
REASONS = (("already", "already in the store|already installed"), ("space", "free space|no space left"),
           ("network", "internet connection|network|resolve|timed? ?out|retrieve data|clone"),
           ("updating", "needs to be updated|update is in progress|not up to date|up to date first"),
           ("image", "denied|unauthorized|forbidden|authentication|manifest"),
           ("store", "does not exist|not found"), ("unsupported", "not supported|unsupported|not available"))
# Read-only commands for Home Assistant. For MQTT, only these topics.
COMMANDS = frozenset({"mqtt/subscribe", "zha/network/settings", "zha/devices", "system_log/list",
                      "thread/list_datasets", "config_entries/get"})
ONLY_ZHA = {"domain": "zha"}  # the only thing asked about the integrations: is ZHA working?
PARTS = ("info", "state", "devices", "health")
TOPICS = tuple(f"{base}/bridge/{part}" for base in ("+", "+/+") for part in PARTS) + (
    "+/+/availability", "+/+/+/availability",  # is a device reachable?
)

NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
Z2M_RE = re.compile(r"(?:^|_)zigbee2mqtt(?:_(?!proxy)|$)")
ZHA_LOGGERS = ("homeassistant.components.zha", "zha", "zigpy", "zigpy_znp", "bellows",
               "zigpy_deconz", "zigpy_zigate", "zigpy_xbee")
CHIP_RE = re.compile(r"\b(?:CC\d{4}[A-Z0-9]*|EFR32[A-Z0-9]+)\b")
CURSOR_RE = re.compile(r"[A-Za-z0-9=;]{1,400}")
LOG_LINES = 20_000
OVERLAP = 10  # lines read twice, to join a part of the log with the one before it
MAX_LINE = 4_000
CALL_SECONDS = 40  # a Wi-Fi scan alone takes at least 5
LOG_SECONDS = 60
QUIET_SECONDS = 1.5  # after this silence the retained messages have all arrived
HOME_SECONDS = 15


class Refused(Exception):
    """The Supervisor does not give this permission."""


class Unavailable(Exception):
    """No useful answer."""

    cursor = ""  # of a log read only in part


class NotAllowed(Exception):
    """A call that is not in the list: a mistake of ours, never sent."""


def _text(value, limit: int = 100) -> str:
    return value[:limit] if isinstance(value, str) else ""


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _list(value) -> list:
    return value if isinstance(value, list) else []


def _number(value) -> float | None:
    good = isinstance(value, (int, float)) and not isinstance(value, bool)
    return value if good else None


def _channel(value) -> int | None:
    return value if type(value) is int and 11 <= value <= 26 else None


class Reader:
    def __init__(
        self,
        session: aiohttp.ClientSession,
        token: str,
        url: str = SUPERVISOR_URL,
        home_url: str = HOME_URL,
    ) -> None:
        self._session, self._token = session, token
        self._url, self._home_url = url, home_url
        self._names: dict[str, set[str]] = {"accesspoints": set(), "logs": set()}
        self._refused: set[str] = set()  # already written in the log

    # ---------------------------------------------------------------- Supervisor

    def _address(self, call: str, name: str) -> str:
        path = CALLS.get(call)
        if path is None:
            raise NotAllowed(call)
        if "{name}" in path:
            if name not in self._names[call] or not NAME_RE.fullmatch(name):
                raise NotAllowed(call)
            return path.format(name=name)
        if name:
            raise NotAllowed(call)
        return path

    def _request(self, call: str, name: str = "", seconds: float = CALL_SECONDS, *,
                 after: tuple[str, int] | None = None):
        path = self._address(call, name)
        logs = call == "logs"
        extra = {}
        if logs and after:
            # From a line already read, given by the Supervisor itself: what follows, or before it.
            if not CURSOR_RE.fullmatch(after[0]):
                raise NotAllowed(call)
            extra["Range"] = f"entries={after[0]}:{int(after[1])}:{LOG_LINES}"
        return self._session.request(
            METHOD,
            self._url + path,
            params={"lines": str(LOG_LINES)} if logs and not after else None,
            headers={
                "Authorization": f"Bearer {self._token}",
                "Accept": "text/plain" if logs else "application/json",
                **extra,
            },
            allow_redirects=False,
            timeout=aiohttp.ClientTimeout(total=seconds),
        )

    def _check(self, call: str, status: int) -> None:
        if status in (401, 403):
            if call not in self._refused:
                LOG.warning("The Supervisor does not allow this app to read: %s", call)
            self._refused.add(call)
            raise Refused(call)
        if status != 200:
            raise Unavailable(call)

    async def _get(self, call: str, name: str = "") -> dict:
        try:
            async with self._request(call, name) as response:
                self._check(call, response.status)
                answer = _dict(await response.json(content_type=None))
        except (aiohttp.ClientError, OSError, TimeoutError, ValueError) as err:
            LOG.info("No answer from the Supervisor for %s (%s)", call, type(err).__name__)
            raise Unavailable(call) from None
        if answer.get("result") != "ok":
            raise Unavailable(call)
        return _dict(answer.get("data"))

    async def act(self, action: str) -> str:
        """Add, install or start Remote Router Mirror. Returns why it did not work, or ""."""
        if action not in ACTIONS:
            raise NotAllowed(action)
        path, body = ACTIONS[action]
        try:
            async with self._session.request(
                "POST", self._url + path, json=body, headers={"Authorization": f"Bearer {self._token}"},
                allow_redirects=False, timeout=aiohttp.ClientTimeout(total=ACT_SECONDS[action]),
            ) as response:
                if response.status in (401, 403):
                    raise Refused(action)
                answer = _dict(await response.json(content_type=None))
        except (aiohttp.ClientError, OSError, TimeoutError, ValueError) as err:
            LOG.info("No answer from the Supervisor for %s (%s)", action, type(err).__name__)
            raise Unavailable(action) from None
        if answer.get("result") == "ok":
            return ""
        said = _text(answer.get("message"), 2000)
        why = next((why for why, words in REASONS if re.search(words, said, re.I)), "failed")
        return "" if why == "already" else why

    async def wifi_cards(self) -> list[str]:
        """Names of the Wi-Fi cards, found and never guessed."""
        found = _list((await self._get("network")).get("interfaces"))
        cards = [_text(i.get("interface")) for i in map(_dict, found) if i.get("type") == "wireless"]
        cards = [c for c in cards if NAME_RE.fullmatch(c)]
        self._names["accesspoints"] = set(cards)
        return cards

    async def scan(self, card: str) -> list[dict]:
        """The networks seen now by a card returned by wifi_cards()."""
        found = _list((await self._get("accesspoints", card)).get("accesspoints"))
        return [
            {
                "ssid": _text(a.get("ssid")),
                "mac": _text(a.get("mac")).lower(),
                "frequency": _number(a.get("frequency")),
                "signal": _number(a.get("signal")),
            }
            for a in map(_dict, found)
        ]

    async def apps(self) -> list[dict]:
        """The installed apps: only slug, name, version and state."""
        found = _list((await self._get("addons")).get("addons"))
        apps = [{k: _text(a.get(k)) for k in ("slug", "name", "version", "state")}
                for a in map(_dict, found)]
        # Logs can only be read for Zigbee2MQTT.
        self._names["logs"] = {
            a["slug"] for a in apps if Z2M_RE.search(a["slug"]) and NAME_RE.fullmatch(a["slug"])
        }
        return apps

    async def log(self, slug: str, feed, after: tuple[str, int] | None = None) -> str:
        """Pass the latest lines of a Zigbee2MQTT app to feed(), one at a time.

        after: (cursor, lines to skip), to read only what follows; if negative, how many
        lines before the cursor to start from. Returns the cursor of
        the first line passed, also if the reading stops halfway, or "". Nothing is kept: the lines may
        contain anything.
        """
        rest, cursor = b"", ""
        try:
            async with self._request("logs", slug, LOG_SECONDS, after=after) as response:
                self._check("logs", response.status)
                cursor = response.headers.get("X-First-Cursor", "")
                cursor = cursor if CURSOR_RE.fullmatch(cursor) else ""
                async for chunk in response.content.iter_chunked(65536):
                    *lines, rest = (rest + chunk).split(b"\n")
                    for line in lines:
                        feed(line[:MAX_LINE].decode("utf-8", "replace"))
                    rest = rest[:MAX_LINE]
                    await asyncio.sleep(0)  # a long log must not stop the consoles
        except (aiohttp.ClientError, OSError, TimeoutError) as err:
            LOG.info("Log not read completely (%s)", type(err).__name__)
            stopped = Unavailable("logs")
            stopped.cursor = cursor
            raise stopped from None
        if rest:
            feed(rest.decode("utf-8", "replace"))
        return cursor

    # ------------------------------------------------------------ Home Assistant

    @staticmethod
    def _command(number: int, command: str, **data) -> dict:
        if command == "mqtt/subscribe":
            good = data.keys() == {"topic"} and data["topic"] in TOPICS
        else:
            good = command in COMMANDS and data == (
                ONLY_ZHA if command == "config_entries/get" else {})
        if not good:
            raise NotAllowed(command)
        return {"id": number, "type": command, **data}

    async def home(self) -> dict:
        """What Zigbee2MQTT and ZHA say about their networks. Raises Unavailable."""
        try:
            async with asyncio.timeout(HOME_SECONDS + 15):
                async with self._session.ws_connect(
                    self._home_url, max_msg_size=32 * 1024 * 1024
                ) as ws:
                    await ws.receive_json(timeout=10)  # auth_required
                    await ws.send_json({"type": "auth", "access_token": self._token})
                    if (await ws.receive_json(timeout=10)).get("type") != "auth_ok":
                        raise Refused("home")
                    return await self._ask_home(ws)
        except (aiohttp.ClientError, OSError, TimeoutError, TypeError, ValueError,
                AttributeError) as err:
            LOG.info("Home Assistant did not answer (%s)", type(err).__name__)
            raise Unavailable("home") from None

    async def _ask_home(self, ws) -> dict:
        names = {1: "zha/network/settings", 2: "zha/devices", 3: "system_log/list",
                 4: "thread/list_datasets"}
        for number, name in names.items():
            await ws.send_json(self._command(number, name))
        await ws.send_json(self._command(5, "config_entries/get", **ONLY_ZHA))
        for number, topic in enumerate(TOPICS, 10):
            await ws.send_json(self._command(number, "mqtt/subscribe", topic=topic))
        waiting = {*names, 5, *range(10, 10 + len(TOPICS))}
        answers: dict[int, object] = {}
        errors: dict[int, str] = {}
        bridges: dict[str, dict] = {}
        away: set[str] = set()  # topics of the devices that cannot be reached
        loop = asyncio.get_running_loop()
        end = loop.time() + HOME_SECONDS
        while (left := end - loop.time()) > 0:
            try:
                message = await ws.receive(timeout=left if waiting else min(left, QUIET_SECONDS))
            except TimeoutError:
                break
            if message.type is not aiohttp.WSMsgType.TEXT:
                break
            data = _dict(message.json())
            number = data.get("id")
            if data.get("type") == "result":
                waiting.discard(number)
                if data.get("success"):
                    answers[number] = data.get("result")
                else:
                    errors[number] = _text(_dict(data.get("error")).get("code")) or "error"
            elif data.get("type") == "event":
                self._bridge(bridges, _dict(data.get("event")))
                self._availability(away, _dict(data.get("event")))
        for base, bridge in bridges.items():
            for device in bridge.get("devices", []):
                # If Zigbee2MQTT does not check it any more, an old answer is worth nothing.
                gone = f"{base}/{device['name']}/availability" in away
                device["reachable"] = not (gone and bridge.get("watched") and device["enabled"])
        mqtt = all(n in answers for n in range(10, 10 + len(TOPICS)))
        return {
            "mqtt": mqtt,
            "bridges": {base: b for base, b in bridges.items() if "version" in b},
            "zha": self._zha(*(answers.get(n) for n in (1, 2, 3, 5))),
            "thread": self._thread(answers.get(4)),
        }

    @staticmethod
    def _thread(answer) -> list[dict]:
        """Name and channel of the Thread networks. The list does not contain their keys."""
        found = {
            (_text(d.get("network_name"), 60), channel): bool(d.get("preferred"))
            for d in map(_dict, _list(_dict(answer).get("datasets")))
            if (channel := _channel(d.get("channel")))
        }
        return [{"name": name, "channel": channel}
                for name, channel in sorted(found, key=lambda k: (not found[k], k))]

    @staticmethod
    def _availability(away: set[str], event: dict) -> None:
        topic, payload = _text(event.get("topic"), 300), event.get("payload")
        if not topic.endswith("/availability") or not isinstance(payload, str):
            return
        # {"state": "offline"}, or only the word in older versions.
        if payload == "offline" or re.fullmatch(r'\{\s*"state"\s*:\s*"offline"\s*\}', payload[:100]):
            away.add(topic)
        else:
            away.discard(topic)

    @staticmethod
    def _bridge(bridges: dict[str, dict], event: dict) -> None:
        """Keep only what is needed: bridge/info also holds the whole configuration."""
        topic, payload = _text(event.get("topic"), 300), event.get("payload")
        base, _, part = topic.rpartition("/bridge/")
        if not base or part not in PARTS or not isinstance(payload, str):
            return
        try:
            data = json.loads(payload)
        except (ValueError, RecursionError):
            data = payload
        bridge = bridges.setdefault(base, {})
        if part == "state":
            state = data.get("state") if isinstance(data, dict) else data
            bridge["online"] = state == "online"
        elif part == "devices":
            bridge["devices"] = [
                {
                    "ieee": _text(d.get("ieee_address")),
                    "name": _text(d.get("friendly_name")),
                    "address": _number(d.get("network_address")),
                    "coordinator": d.get("type") == "Coordinator",
                    "enabled": d.get("disabled") is not True,
                    "model": _text(_dict(d.get("definition")).get("model")) or _text(d.get("model_id")),
                }
                for d in map(_dict, _list(data))
            ]
        elif part == "health":
            health = _dict(data)
            uptime = _number(_dict(health.get("process")).get("uptime_sec"))
            asked = _number(health.get("response_time"))  # milliseconds
            bridge["started"] = asked / 1000 - uptime if asked and uptime is not None else None
            bridge["rates"] = {
                _text(ieee): rate
                for ieee, d in _dict(health.get("devices")).items()
                if (rate := _number(_dict(d).get("messages_per_sec"))) is not None
            }
        elif isinstance(data, dict):
            config, coordinator = _dict(data.get("config")), _dict(data.get("coordinator"))
            serial = _dict(config.get("serial"))
            watched = config.get("availability")
            revision = _dict(coordinator.get("meta")).get("revision")
            bridge.update(
                version=_text(data.get("version")),
                channel=_channel(_dict(data.get("network")).get("channel")),
                firmware_type=_text(coordinator.get("type")),
                firmware=str(revision)[:60] if isinstance(revision, (int, str)) else "",
                port=_text(serial.get("port"), 200),
                level=_text(data.get("log_level")),
                watched=watched is True or _dict(watched).get("enabled") is True,
            )

    @staticmethod
    def _zha(settings, devices, logs, integrations) -> dict | None:
        # Ignored (a discovery the user did not want) or disabled: not a network, never loaded.
        states = [_text(e.get("state")) for e in map(_dict, _list(integrations))
                  if e.get("domain") == "zha" and e.get("source") != "ignore"
                  and not e.get("disabled_by")]
        works = isinstance(settings, dict)
        if not works and not states:
            return None
        settings = _dict(settings)
        # The network key is in here too: only these values go on.
        backup = _dict(settings.get("settings"))
        node = _dict(backup.get("node_info"))
        chips = set(CHIP_RE.findall(_text(node.get("model"))))
        entries = []
        for entry in map(_dict, _list(logs)):
            if not _text(entry.get("name")).startswith(ZHA_LOGGERS):
                continue
            count = entry.get("count")
            entries.append(
                {
                    "messages": [_text(m, MAX_LINE) for m in _list(entry.get("message"))],
                    "level": _text(entry.get("level")).lower(),
                    "count": count if type(count) is int and count > 0 else 1,
                    "first": _number(entry.get("first_occurred")),
                    "last": _number(entry.get("timestamp")),
                }
            )
        broken = ("setup_error", "setup_retry", "migration_error", "not_loaded", "failed_unload")
        return {
            # None: it is starting, or it does not say.
            "online": True if works else False if states[0] in broken else None,
            "channel": _channel(_dict(backup.get("network_info")).get("channel")),
            "firmware_type": _text(settings.get("radio_type")),
            # "CC1352/CC2652" is a family: only a single name is a chip.
            "chip": chips.pop() if len(chips) == 1 else "",
            "firmware": _text(node.get("version"), 60),
            "port": _text(_dict(settings.get("device")).get("path"), 200),
            "devices": [
                {
                    "ieee": _text(d.get("ieee")),
                    "name": _text(d.get("user_given_name")) or _text(d.get("name")),
                    "address": _number(d.get("nwk")),
                    "model": _text(d.get("model")),
                    "coordinator": d.get("device_type") == "Coordinator",
                    "reachable": d.get("available") is not False,
                    "seen": _text(d.get("last_seen"), 19),
                }
                for d in map(_dict, _list(devices))
            ],
            # None: the list could not be read, which is not the same as no errors.
            "log": entries if isinstance(logs, list) else None,
        }

