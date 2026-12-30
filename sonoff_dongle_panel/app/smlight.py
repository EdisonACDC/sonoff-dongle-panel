"""Mirror of the SMLIGHT console of SLZB-OS 3.4: many pages and an HTTP API.

Some GET requests act on the dongle, a restart included. For this reason the app never
repeats, prefetches or stores a request: it forwards what the open console asks, once. By
itself it only asks INFO, when the user starts the radio analysis: it just reads, and Home
Assistant's own integration asks it too. In detail:

- the address of each open console contains a random key, tied to one user;
- each request that may act carries a code that is accepted a single time;
- aiohttp must not repeat a GET when the connection drops, as it normally does;
- only a few known headers are forwarded, and never those of Home Assistant.
"""

import asyncio
import json
import logging
import re
import secrets
import time
from collections import defaultdict
from dataclasses import dataclass, field
from urllib.parse import unquote

import aiohttp
from aiohttp import web
from yarl import URL

import pages
from discovery import Dongle
from sonoff import ConsoleError, UnsupportedConsole, fetch

LOG = logging.getLogger("panel")

INFO = "/ha_info"
CHIP_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._-]{1,39}")
PORT = 80  # never the announced one, which may belong to the Zigbee network
MAX_BODY = 16 * 1024 * 1024  # same limit as Home Assistant Ingress
MAX_TEXT = 8 * 1024 * 1024
MAX_CODES = 20000
ALIVE_SECONDS = 30  # the console reports every 10 seconds
RELOAD_SECONDS = 1.5  # a page being reloaded takes a moment to say goodbye
ANSWER_SECONDS = 120
PING_SECONDS = 15
WRITE_SECONDS = 300  # a firmware may still be written this long after the request
PROGRESS_SECONDS = 60
SAVE_SECONDS = 5

USER = "X-Remote-User-Id"
NOTICE = "X-Panel-Notice"

# What a browser may load without a code: pages and files, which only read.
PAGES = (
    "about|ai|ambilight|apps|audio|ble|ddns|feedback|ir_rec_trans|login|lte|mode|mqtt"
    "|network|obd|otbr|rf|rr_zb|script|script_integrations|security|usb|vpn|z2m_zha"
    "|settings/(?:backup_restore|general|led|ota|system_log|time)"
    "|zhub/(?:backup_restore|config|dashboard|devices|groups|mqtt|nwk_map|zcn_builder)"
)
FREE = rf"^/(?:(?:{PAGES})?|js/[\w.\-]+|css/[\w.\-]+|icons\.svg|favicon\.ico|events|beapp)$"
FREE_RE = re.compile(FREE)
UNSAFE_RE = re.compile(r"\.\.|//|[\\\x00-\x1f#?]")
CODE_RE = re.compile(r"^[0-9a-f]{32}$")
VENDOR_RE = re.compile(r"[.\-]min\.js$")
# Services that the original console contacts from the browser.
CONNECT = [
    "https://updates.smlight.tech",
    "https://raw.githubusercontent.com",
    "https://ipwho.is",
]
FORWARDED = ("Accept", "Content-Type", "X-Requested-With")
DROPPED = {
    "access-control-allow-credentials", "access-control-allow-headers",
    "access-control-allow-methods", "access-control-allow-origin", "cache-control",
    "connection", "content-encoding", "content-length", "content-security-policy",
    "content-type", "date", "etag", "expires", "keep-alive", "last-modified", "location",
    "refresh", "server", "set-cookie", "transfer-encoding", "www-authenticate",
}

DONE_RE = re.compile(rb"event: ?(?:ZB_FW_(?:done|err)|FW_UPD_done|ESP_UPD_done)\b")
VERSION_RE = re.compile(r"\bos=v(\d+\.\d+)(?:\.\d+)?\b")
# Parts of the console this module relies on: (file, text).
EXPECTED = (
    ("functions.js", 'new EventSource("/events")'),
    ("functions.js", "window.history.pushState("),
    ("functions.js", "document.location.pathname"),
    ("httpApi.js", 'apiLink="/api2?action="'),
    ("httpApi.js", "/fileUpload?customName="),
    ("webAuth.js", '"/auth/challenge"'),
    ("webAuth.js", "X-Auth-Challenge"),
)

# ------------------------------------------------------------------------- adapting


def recognise(index: str, files: dict[str, str]) -> None:
    """Raise UnsupportedConsole unless this is a console we know how to adapt."""
    version = VERSION_RE.search(files["functions.js"])
    if not version:
        raise UnsupportedConsole("version not found")
    if version[1] != "3.4":
        raise UnsupportedConsole(f"version {version[1]}")
    if "/js/functions.js" not in index:
        raise UnsupportedConsole("the first page has an unexpected structure")
    for name, text in EXPECTED:
        if text not in files[name]:
            raise UnsupportedConsole(f"{name} has an unexpected structure")


def adapt_script(text: str) -> str:
    """Send the console's use of its own address through ui/smlight.js."""
    text = re.sub(r"\b(?:window|document)\.location\s*=(?!=)", "panelLocation.href=", text)
    text = re.sub(r"\b(?:window|document)\.location\b", "panelLocation", text)
    text = re.sub(
        r"(?<![\w$.\-\"'`])(?<!var )(?<!let )(?<!const )location\s*=\s*(?=[\"'`]|&quot;|&#39;)",
        "panelLocation.href=",
        text,
    )
    text = re.sub(
        r"(?<![\w$.\-\"'`])location(?=\.(?:assign|hash|host|hostname|href|origin|pathname"
        r"|reload|replace|search)\b)",
        "panelLocation",
        text,
    )
    text = re.sub(r"(?<![\w$.])(?:window\.)?localStorage\b", "panelStorage", text)
    text = re.sub(r"\bdocument\.cookie\s*=(?!=)", "panelLocation.ignored=", text)
    return re.sub(r"\bimport\(\s*(?=[\"'`]https?:)", "panelImport(", text)


SCRIPT_RE = re.compile(r"(<script\b[^>]*>)(.*?)(</script>)", re.S | re.I)
HANDLER_RE = re.compile(r"(\s(?:on[a-z]+|data-load)\s*=\s*)(\"[^\"]*\"|'[^']*')", re.I)
TAG_RE = re.compile(r"<(?!a[\s>])[a-z][^<>]*>", re.I)
ADDRESS_RE = re.compile(r"(\s(?:src|href|xlink:href|poster)\s*=\s*[\"']?)/(?!/)", re.I)
HEAD_RE = re.compile(r"<head\b[^>]*>", re.I)


def adapt_fragment(text: str) -> str:
    """Part of a page: the addresses are fixed when it is inserted."""
    text = SCRIPT_RE.sub(lambda m: m[1] + adapt_script(m[2]) + m[3], text)
    return HANDLER_RE.sub(lambda m: m[1] + m[2][0] + adapt_script(m[2][1:-1]) + m[2][0], text)


def adapt_page(text: str, base: str, script: str) -> str:
    """A whole page, with our script before everything else."""
    text = adapt_fragment(text)
    text = TAG_RE.sub(lambda m: ADDRESS_RE.sub(rf"\g<1>{base}/", m[0]), text)
    head = HEAD_RE.search(text)
    if not head:
        raise UnsupportedConsole("the page has no head")
    return f"{text[:head.end()]}<script>{script}</script>{text[head.end():]}"


# -------------------------------------------------------------------------- windows


@dataclass
class Window:
    """One open console."""

    dongle: Dongle
    user: str
    key: str = field(default_factory=lambda: secrets.token_hex(16), repr=False)
    seen: float = field(default_factory=time.monotonic)
    away: bool = False
    closed: str = ""  # why, once closed
    transfers: int = 0
    updating_until: float = 0.0
    transferred: float = float("-inf")  # when something was last transferred
    codes: dict[str, None] = field(default_factory=dict, repr=False)
    stream: asyncio.Event | None = None  # set to end the live events

    @property
    def updating(self) -> bool:
        """Tell whether a firmware or backup is being transferred or written."""
        return self.transfers > 0 or time.monotonic() < self.updating_until

    @property
    def in_use(self) -> bool:
        return not self.away and time.monotonic() - self.seen < ALIVE_SECONDS

    def extend(self, seconds: float) -> None:
        self.transferred = time.monotonic()
        self.updating_until = self.transferred + seconds

    def calm_at(self, after: float) -> float:
        """When a transfer and its consequences, such as a restart, are surely over."""
        if self.transfers > 0:
            return float("inf")
        return max(self.updating_until, self.transferred + after)

    def spend(self, code: str) -> bool:
        """Accept each code a single time."""
        if code in self.codes:
            return False
        self.codes[code] = None
        if len(self.codes) > MAX_CODES:
            del self.codes[next(iter(self.codes))]
        return True

    def close(self, reason: str) -> None:
        self.closed = reason
        if self.stream:
            self.stream.set()


def _refuse(status: int, notice: str) -> web.Response:
    return web.Response(
        status=status,
        text=notice,
        headers={NOTICE: notice, "Cache-Control": "no-store"},
    )


class Mirror:
    """Forwards the open console's requests to its dongle."""

    def __init__(self) -> None:
        self._windows: dict[str, Window] = {}  # by dongle: one console at a time
        self._closed: dict[str, str] = {}  # key -> reason
        self._cookies: defaultdict[tuple[str, str, str], dict[str, str]]
        self._cookies = defaultdict(dict)  # by user, dongle and address
        self._logged: set[tuple[str, str]] = set()  # (dongle, user)
        self._owner: dict[str, str] = {}  # dongle that does not tell users apart
        self._locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._sessions: list[aiohttp.ClientSession] = []
        self.on_end = lambda window: None  # called with each window that closes

    def _session(self, live: bool = False) -> aiohttp.ClientSession:
        if not self._sessions:
            for limit in (4, 2):  # few at a time, the dongle is small
                session = aiohttp.ClientSession(
                    connector=aiohttp.TCPConnector(limit_per_host=limit, force_close=True),
                    cookie_jar=aiohttp.DummyCookieJar(),
                    headers={"User-Agent": "sonoff-dongle-panel"},
                )
                # There is no public option. A test checks that this keeps working.
                session._retry_connection = False
                self._sessions.append(session)
        return self._sessions[live]

    async def close(self) -> None:
        for window in list(self._windows.values()):
            self._end(window, "console")
        for session in self._sessions:
            await session.close()

    def _end(self, window: Window, reason: str) -> None:
        window.close(reason)
        self.on_end(window)
        if self._windows.get(window.dongle.id) is window:
            del self._windows[window.dongle.id]
        self._closed[window.key] = reason
        while len(self._closed) > 200:
            del self._closed[next(iter(self._closed))]

    @property
    def windows(self) -> list[Window]:
        return list(self._windows.values())

    def active(self, dongle_id: str) -> Window | None:
        return self._windows.get(dongle_id)

    async def chips(self, dongle: Dongle) -> list[dict]:
        """Chip and firmware of each radio, as the dongle tells them. Empty if it does not."""
        window = self.active(dongle.id)
        if window and window.updating:
            return []  # never disturb a firmware being written
        try:
            info = json.loads(await fetch(self._session(), dongle.ip, PORT, INFO))["Info"]
            radios = [r for r in info.get("radios") or [info] if isinstance(r, dict)]
        except (ConsoleError, UnsupportedConsole, ValueError, KeyError, TypeError,
                AttributeError, RecursionError):
            return []
        return [
            {"chip": chip, "firmware": str(r.get("zb_version") or "")[:60]}
            for r in radios[:4]
            if isinstance(chip := r.get("zb_hw"), str) and CHIP_RE.fullmatch(chip)
        ]

    # ------------------------------------------------------------------- opening

    async def open(self, request: web.Request, dongle: Dongle) -> web.Response:
        """Check the version, then send the browser to a new private address."""
        home = f"{request.headers['X-Ingress-Path']}/d/{dongle.id}"
        user = request.headers.get(USER, "")
        if not user:
            LOG.warning("SMLIGHT console: please update the Supervisor")
            raise web.HTTPForbidden(text="User not known")
        async with self._locks[dongle.id]:
            if not await self._may_enter(dongle.id, "take" in request.query):
                raise web.HTTPFound(f"{home}/elsewhere")
            log_out = "logout" in request.query
            if self._owner.get(dongle.id, user) != user and not log_out:
                raise web.HTTPFound(f"{home}/shared")
            session = self._session()
            index = await fetch(session, dongle.ip, PORT)
            files = {
                name: await fetch(session, dongle.ip, PORT, f"/js/{name}")
                for name in dict(EXPECTED)
            }
            recognise(index, files)
            window = Window(dongle, user)
            self._windows[dongle.id] = window
        LOG.info("Console of %s opened", dongle.name)
        address = f"{home}/c/{window.key}/"
        if log_out:
            address += f"logout?_once={secrets.token_hex(16)}"
        raise web.HTTPFound(address)

    async def _may_enter(self, dongle_id: str, take: bool) -> bool:
        current = self._windows.get(dongle_id)
        if not current:
            return True
        if current.updating:
            return False
        if not take:
            limit = time.monotonic() + RELOAD_SECONDS
            while current.in_use and time.monotonic() < limit:
                await asyncio.sleep(0.1)
            if current.in_use:
                return False
        self._end(current, "elsewhere")
        return True

    async def leave(self, dongle_id: str, key: str) -> bool:
        """Close this window's console. False: an update is running."""
        window = self._windows.get(dongle_id)
        if window and secrets.compare_digest(window.key, key):
            if window.updating:
                return False
            self._end(window, "console")
        return True

    # ---------------------------------------------------------------- forwarding

    async def handle(self, request: web.Request) -> web.StreamResponse:
        dongle_id, key = request.match_info["id"], request.match_info["key"]
        window = self._windows.get(dongle_id)
        if not window or not secrets.compare_digest(window.key, key):
            reason = self._closed.get(key, "console")
            if request.headers.get("Sec-Fetch-Mode") == "navigate":
                ingress_path = request.headers["X-Ingress-Path"]
                raise web.HTTPFound(f"{ingress_path}/d/{dongle_id}/{reason}")
            return _refuse(409, reason)
        if request.headers.get(USER) != window.user:
            return _refuse(403, "blocked")
        if request.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
            return _refuse(403, "blocked")

        path = "/" + request.rel_url.raw_path.split(f"/c/{key}/", 1)[1]
        window.seen, window.away = time.monotonic(), path == "/_bye"
        if path in ("/_alive", "/_bye"):
            return web.Response(status=204)
        plain = unquote(path)
        if path == "/_blocked" or UNSAFE_RE.search(plain):
            return _refuse(403, "blocked")

        query = request.rel_url.query.copy()
        code = query.pop("_once", None) or request.headers.get("X-Panel-Once", "")
        if request.method != "GET" or not FREE_RE.match(path):
            if not CODE_RE.match(code):
                return _refuse(403, "blocked")
            if not window.spend(code):
                LOG.warning("A repeated request was not sent to the dongle again")
                return _refuse(409, "maybe")
        # Keep the text exactly as the console wrote it.
        raw = "&".join(
            part for part in request.rel_url.raw_query_string.split("&")
            if part and not part.startswith("_once=")
        )
        if path == "/beapp" and query.get("file", "").lower().endswith((".html", ".htm")):
            lang = pages.language(request.headers.get("Accept-Language", ""))
            text = pages.message_page(lang, "device_apps", brand="smlight")
            return web.Response(text=text, content_type="text/html")
        if path == "/events":
            return await self._events(request, window, raw)

        # The whole file arrives here first: a lost connection cannot cut it in half.
        try:
            body = await request.read() if request.method == "POST" else None
        except web.HTTPRequestEntityTooLarge:
            return _refuse(413, "too_large")
        return await self._forward(request, window, path, raw, query, body)

    def _headers(self, request: web.Request, window: Window, path: str) -> dict[str, str]:
        headers = {k: request.headers[k] for k in FORWARDED if k in request.headers}
        cookies = {"SLZB_UI": "1", **self._cookies[self._jar(window)]}
        headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in cookies.items())
        login = request.headers.get("X-Panel-Authorization", "")
        if path == "/login" and login.startswith("Digest "):
            headers["Authorization"] = login
        if request.method == "POST":
            headers["Origin"] = f"http://{window.dongle.ip}"
        return headers

    @staticmethod
    def _jar(window: Window) -> tuple[str, str, str]:
        return window.user, window.dongle.id, window.dongle.ip

    @staticmethod
    def _address(window: Window, path: str, raw_query: str) -> URL:
        query = f"?{raw_query}" if raw_query else ""
        return URL(f"http://{window.dongle.ip}:{PORT}{path}{query}", encoded=True)

    async def _forward(
        self, request: web.Request, window: Window, path: str, raw: str, query, body
    ) -> web.StreamResponse:
        action = query.get("action") if path == "/api2" else None
        flashing = action in ("6", "8")
        transfer = (
            flashing
            or path in ("/fileUpload", "/esp32update")
            or action == "20"
            or (action == "14" and query.get("param") == "1")
        )
        window.transfers += transfer
        sent = False
        try:
            async with self._session().request(
                request.method,
                self._address(window, path, raw),
                data=body,
                headers=self._headers(request, window, path),
                skip_auto_headers=("Content-Type", "Accept"),
                allow_redirects=False,
                timeout=aiohttp.ClientTimeout(sock_connect=5, sock_read=ANSWER_SECONDS),
            ) as answer:
                sent = True
                if transfer:
                    writing = flashing or path == "/esp32update"
                    window.extend(
                        WRITE_SECONDS if writing and answer.status < 400 else SAVE_SECONDS
                    )
                return await self._answer(request, window, path, action, answer)
        except aiohttp.ClientConnectorError:
            return _refuse(502, "offline")  # nothing was sent
        except UnsupportedConsole as err:
            LOG.error("Console not supported: %s", err)
            return _refuse(502, "blocked")
        except (aiohttp.ClientError, OSError, TimeoutError) as err:
            LOG.info("The dongle interrupted an answer (%s)", type(err).__name__)
            if sent:
                raise
            return _refuse(504, "offline" if FREE_RE.match(path) else "maybe")
        finally:
            window.transfers -= transfer

    def _remember_login(self, window: Window, path: str, method: str, answer) -> None:
        """Keep each user's session apart, also if the dongle does not."""
        jar = self._cookies[self._jar(window)]
        received = False
        for header in answer.headers.getall("Set-Cookie", []):
            pair, *rest = header.split(";")
            name, _, value = pair.strip().partition("=")
            expired = any(p.strip().lower() == "max-age=0" for p in rest)
            if value and not expired:
                jar[name], received = value, True
            else:
                jar.pop(name, None)
        who = window.dongle.id, window.user
        if path == "/login" and method == "POST" and answer.status == 200:
            self._logged.add(who)
            if not received and not jar:
                LOG.warning("The dongle does not tell users apart: one at a time")
                self._owner[window.dongle.id] = window.user
        elif path == "/logout" and answer.status < 400:
            jar.clear()
            self._logged = {known for known in self._logged if known[0] != window.dongle.id}
            self._owner.pop(window.dongle.id, None)

    async def _answer(
        self, request: web.Request, window: Window, path: str, action, answer
    ) -> web.StreamResponse:
        self._remember_login(window, path, request.method, answer)
        who = window.dongle.id, window.user
        if (
            path == "/api2"
            and answer.status == 200
            and "Auth" in answer.headers
            and who not in self._logged
            and not self._cookies[self._jar(window)]
        ):
            # A password is set, this user never entered it, and yet the door is open:
            # the dongle has taken this user for somebody else.
            LOG.warning("The dongle does not tell users apart: access refused")
            return _refuse(409, "shared")

        base = f"{request.headers['X-Ingress-Path']}/d/{window.dongle.id}/c/{window.key}"
        headers = {
            name: value for name, value in answer.headers.items() if name.lower() not in DROPPED
        }
        headers["Cache-Control"] = "no-store"
        headers["Referrer-Policy"] = "no-referrer"
        headers["X-Content-Type-Options"] = "nosniff"
        if location := answer.headers.get("Location"):
            target = URL(location)
            if target.is_absolute() and (target.host, target.port) != (window.dongle.ip, PORT):
                return _refuse(502, "blocked")
            if not target.raw_path.startswith("/"):
                return _refuse(502, "blocked")
            headers["Location"] = base + target.raw_path_qs
        kind = answer.headers.get("Content-Type", "application/octet-stream")
        headers["Content-Type"] = kind
        media = kind.partition(";")[0].strip().lower()
        script = path.startswith("/js/") and not VENDOR_RE.search(path)
        page = media == "text/html" and path != "/api2"
        if script or media == "text/html":
            data = await answer.content.read(MAX_TEXT + 1)
            while chunk := await answer.content.read(MAX_TEXT + 1):
                data += chunk
                if len(data) > MAX_TEXT:
                    raise UnsupportedConsole("page too large")
            text = data.decode("utf-8", "replace")
            if script:
                text = adapt_script(text)
            elif page and re.search(r"<html\b", text, re.I):
                text = adapt_page(text, base, self._script(request, window, base))
            else:
                text = adapt_fragment(text)
            headers["Content-Type"] = f"{media}; charset=utf-8"
            return web.Response(status=answer.status, body=text.encode(), headers=headers)

        if answer.content_length is not None and answer.content_length < 1024 * 1024:
            return web.Response(
                status=answer.status, body=await answer.read(), headers=headers
            )
        response = web.StreamResponse(status=answer.status, headers=headers)
        await response.prepare(request)
        async for chunk in answer.content.iter_any():
            await response.write(chunk)
        await response.write_eof()
        return response

    def _script(self, request: web.Request, window: Window, base: str) -> str:
        text = pages.TEXTS[pages.language(request.headers.get("Accept-Language", ""))]
        kinds = (
            "assistant", "blocked", "maybe", "moved", "offline", "other_port", "too_large"
        )
        config = {
            "base": base,
            "home": f"{request.headers['X-Ingress-Path']}/d/{window.dongle.id}/",
            "ip": window.dongle.ip,
            "page": window.key,
            "store": f"panel-{window.dongle.id}-",
            "free": FREE,
            "connect": CONNECT,
            "text": {kind: text[f"say_{kind}"] for kind in kinds},
        }
        return f"{{const CONFIG={pages.script_json(config)};{pages.SMLIGHT_SCRIPT}}}"

    # --------------------------------------------------------------- live events

    async def _events(
        self, request: web.Request, window: Window, raw: str
    ) -> web.StreamResponse:
        if window.stream:
            window.stream.set()  # the page was reloaded
        stop = window.stream = asyncio.Event()
        stopped = asyncio.create_task(stop.wait())
        try:
            async with self._session(live=True).get(
                self._address(window, "/events", raw),
                headers={
                    **self._headers(request, window, "/events"),
                    "Accept": "text/event-stream",
                },
                allow_redirects=False,
                timeout=aiohttp.ClientTimeout(total=None, sock_connect=5),
            ) as answer:
                if answer.status != 200 or answer.content_type != "text/event-stream":
                    return web.Response(status=204 if answer.status == 200 else answer.status)
                response = web.StreamResponse(
                    headers={"Content-Type": "text/event-stream", "Cache-Control": "no-store"}
                )
                await response.prepare(request)
                await self._relay_events(window, answer, response, stopped)
                return response
        except (aiohttp.ClientError, OSError, TimeoutError) as err:
            LOG.info("Live events interrupted (%s)", type(err).__name__)
            return web.Response(status=502)
        finally:
            stopped.cancel()

    @staticmethod
    async def _relay_events(window: Window, answer, response, stopped) -> None:
        tail = b"\n\n"
        reading = asyncio.create_task(answer.content.readany())
        try:
            while True:
                await asyncio.wait(
                    {reading, stopped},
                    timeout=PING_SECONDS,
                    return_when=asyncio.FIRST_COMPLETED,
                )
                if stopped.done():
                    return
                if not reading.done():
                    # Shows that somebody is still listening. Never inside an event.
                    if tail.endswith((b"\n\n", b"\r\n\r\n")):
                        await response.write(b": ping\n\n")
                    continue
                if not (data := reading.result()):
                    return
                if re.search(rb"event: ?ZB_FW_(?:prgs|info)\b", data):
                    window.extend(PROGRESS_SECONDS)
                if DONE_RE.search(data):
                    window.extend(SAVE_SECONDS)
                await response.write(data)
                tail = (tail + data)[-4:]
                reading = asyncio.create_task(answer.content.readany())
        finally:
            reading.cancel()
            await asyncio.gather(reading, return_exceptions=True)
