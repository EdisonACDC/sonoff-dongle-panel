"""Relays one open SONOFF console to its dongle and, only if configured, signs in.

The dongle accepts very few connections, so a dead browser is noticed quickly and
the old connection is always closed before a new one is opened.

The password never leaves this process: the dongle uses a challenge, so only the
computed answer is sent, and only to the dongle the password was written for.
"""

import asyncio
import hashlib
import json
import logging
import secrets
import socket
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

import aiohttp
from aiohttp import WSMsgType, web

LOG = logging.getLogger("panel")

MAX_MESSAGE = 16 * 1024 * 1024  # same limit as Home Assistant Ingress
PING_SECONDS = 15
DEAD_SECONDS = 30  # no sign of life from the browser: free the dongle
PROBE_SECONDS = 4  # someone else is waiting: check faster
CLOSE_SECONDS = 3
SIGN_IN_SECONDS = 10
UPLOAD_SECONDS = 60  # an upload is considered in progress this long after a part
FLASH_SECONDS = 300  # same, after the dongle reported that it is writing
CHALLENGE = "Sys.AuthRequiredNotify"
FIRMWARE = {"Device.UploadEsp32Firmware", "Device.UploadMg24Firmware"}
BACKUP = {"Device.UploadBackup", "Device.DownloadBackup"}
SAVE_SECONDS = 5  # time for the browser to save a downloaded backup

Connect = Callable[[], Awaitable[aiohttp.ClientWebSocketResponse]]


@dataclass
class AutoLogin:
    """Password of one single dongle."""

    password: str = field(repr=False)
    rejected: bool = False  # after one refusal it is not tried until a restart
    renewed: float | None = None  # last automatic login after a disconnection


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def sign_in_request(password: str, challenge: dict, seq: int) -> dict:
    """Answer the dongle's challenge exactly as its own console does."""
    realm, nonce, qop = (challenge[key] for key in ("realm", "nonce", "qop"))
    cnonce = secrets.token_hex(4)
    secret = _sha256(f"admin:{realm}:{password}")
    method = _sha256("dummy_method:dummy_uri")
    return {
        "method": "Sys.SetLoginState",
        "seq": seq,
        "data": {
            "username": "admin",
            "realm": realm,
            "nonce": nonce,
            "cnonce": cnonce,
            "qop": qop,
            "response": _sha256(f"{secret}:{nonce}:{cnonce}:{qop}:{method}"),
            "algorithm": challenge["algorithm"],
        },
    }


def _parse(message: aiohttp.WSMessage) -> dict:
    try:
        data = json.loads(message.data)
    except (ValueError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _can_answer(challenge: dict) -> bool:
    return (
        challenge.get("passwordRequired") is True
        and str(challenge.get("algorithm")).lower().replace("-", "") == "sha256"
        and all(isinstance(challenge.get(k), str) for k in ("realm", "nonce", "qop"))
    )


async def connect(
    session: aiohttp.ClientSession, ip: str, port: int
) -> aiohttp.ClientWebSocketResponse:
    """Open the console's WebSocket. Nothing from the browser is forwarded."""
    host = ip if port == 80 else f"{ip}:{port}"
    async with asyncio.timeout(8):
        ws = await session.ws_connect(
            f"http://{ip}:{port}/api/ws",
            origin=f"http://{host}",
            max_msg_size=MAX_MESSAGE,
        )
    # Let TCP notice when the dongle restarts or disappears.
    sock = ws.get_extra_info("socket")
    if sock is not None and hasattr(socket, "TCP_KEEPIDLE"):
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE, 20)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, 5)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPCNT, 4)
    return ws


async def close(ws) -> None:
    """Close politely, but never wait long for the other side."""
    try:
        async with asyncio.timeout(CLOSE_SECONDS):
            await ws.close()
    except (TimeoutError, OSError, RuntimeError, aiohttp.ClientError):
        pass


async def notify(browser: web.WebSocketResponse, page: str) -> None:
    """Ask our small script in the console page to show one of the app's pages."""
    try:
        async with asyncio.timeout(CLOSE_SECONDS):
            await browser.send_str(json.dumps({"panel": page}))
    except (TimeoutError, OSError, RuntimeError, aiohttp.ClientError):
        pass


class Relay:
    """One open console: a browser on one side, the dongle on the other."""

    def __init__(
        self,
        browser: web.WebSocketResponse,
        page: str,
        open_dongle: Connect,
        login: AutoLogin | None = None,
        *,
        returning: bool = False,
    ) -> None:
        self.page = page
        self.finished = asyncio.Event()
        self._browser = browser
        self._open_dongle = open_dongle
        self._dongle: aiohttp.ClientWebSocketResponse | None = None
        self._login = login
        self._returning = returning  # the page was already open: stay where it was
        self._signed_in = False
        self._stop = asyncio.Event()
        self._notice = ""
        self._ended_by = "browser"
        self._started = time.monotonic()
        self._last_seen = self._started
        self._updating_until = 0.0
        self._transferred = float("-inf")  # when something was last transferred
        self._transfer: tuple[object, bool] | None = None  # request, is it the last?

    @property
    def updating(self) -> bool:
        """Tell whether a firmware or backup is being transferred or written."""
        return time.monotonic() < self._updating_until

    def calm_at(self, after: float) -> float:
        """When a transfer and its consequences, such as a restart, are surely over."""
        return max(self._updating_until, self._transferred + after)

    async def run(self) -> None:
        tasks: list[asyncio.Task] = []
        try:
            self._dongle = await self._open_dongle()
            tasks = [
                asyncio.create_task(self._from_browser()),
                asyncio.create_task(self._from_dongle()),
                asyncio.create_task(self._watch_browser()),
                asyncio.create_task(self._stop.wait()),
            ]
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        except (aiohttp.ClientError, OSError, TimeoutError) as err:
            LOG.info("The dongle did not accept a connection (%s)", type(err).__name__)
            self._ended_by = ""
        finally:
            for task in tasks:
                task.cancel()
            for result in await asyncio.gather(*tasks, return_exceptions=True):
                if isinstance(result, Exception):
                    LOG.info("Console interrupted (%s)", type(result).__name__)
            # The dongle first: its places are few and somebody may be waiting.
            if self._dongle:
                await close(self._dongle)
            self.finished.set()
            if self._ended_by:
                age = time.monotonic() - self._started
                LOG.info("Console closed by the %s after %.0f s", self._ended_by, age)
            if self._notice:
                await notify(self._browser, self._notice)
            await close(self._browser)

    async def stop(self, notice: str = "") -> None:
        """Close this console and wait until the dongle's place is free."""
        self._notice, self._ended_by = notice, "app"
        self._stop.set()
        await self.finished.wait()

    async def in_use(self) -> bool:
        """Check that somebody is really there, e.g. not a page being reloaded."""
        asked = time.monotonic()
        try:
            async with asyncio.timeout(1):
                await self._browser.ping(b"probe")
        except (TimeoutError, OSError, RuntimeError, aiohttp.ClientError):
            pass
        while (waited := time.monotonic() - asked) < PROBE_SECONDS:
            if self.finished.is_set():
                return False
            if waited >= 1 and self._last_seen > asked:
                return True
            await asyncio.sleep(0.1)
        return self.updating and not self.finished.is_set()

    # ------------------------------------------------------------------- browser

    async def _watch_browser(self) -> None:
        """Notice browsers that vanished without closing the connection."""
        while time.monotonic() - self._last_seen < DEAD_SECONDS:
            await self._browser.ping()
            await asyncio.sleep(PING_SECONDS)
        self._ended_by = "app (the browser no longer answers)"

    async def _from_browser(self) -> None:
        async for msg in self._browser:
            self._last_seen = time.monotonic()
            if msg.type is WSMsgType.PING:
                await self._browser.pong(msg.data)
            elif msg.type in (WSMsgType.TEXT, WSMsgType.BINARY):
                self._note_request(_parse(msg))
                await self._send(self._dongle, msg)
            elif msg.type is not WSMsgType.PONG:
                return

    def _note_request(self, message: dict) -> None:
        method = message.get("method")
        if method in FIRMWARE or method in BACKUP:
            self._transferred = time.monotonic()
            self._updating_until = self._transferred + UPLOAD_SECONDS
            last = message.get("chunk") == message.get("chunkTotal")
            # After a firmware is sent, the dongle still has to write it.
            self._transfer = message.get("seq"), last and method in BACKUP

    def _note_answer(self, message: dict) -> None:
        if not self._transfer or message.get("seq") != self._transfer[0]:
            return
        if message.get("error"):
            self._updating_until = 0.0
        elif self._transfer[1]:
            self._updating_until = time.monotonic() + SAVE_SECONDS

    @staticmethod
    async def _send(target, msg: aiohttp.WSMessage) -> None:
        if msg.type is WSMsgType.TEXT:
            await target.send_str(msg.data)
        else:
            await target.send_bytes(msg.data)

    # -------------------------------------------------------------------- dongle

    async def _from_dongle(self) -> None:
        if await self._pump():
            # Automatic login failed: start over once, for a fresh login page.
            await close(self._dongle)
            self._dongle = await self._open_dongle()
            await self._pump()

    async def _pump(self) -> bool:
        """Forward messages until the connection ends. True: automatic login failed."""
        asked_before = False
        async for msg in self._dongle:
            if msg.type not in (WSMsgType.TEXT, WSMsgType.BINARY):
                break
            message = _parse(msg)
            method, data = message.get("method"), message.get("data")
            if method == CHALLENGE and isinstance(data, dict):
                if data.get("connectionLimitReached"):
                    LOG.warning("The dongle has no free connections")
                    self._notice, self._ended_by = "full", "app"
                    return False
                if asked_before:
                    age = time.monotonic() - self._started
                    LOG.info("The dongle asked to log in again after %.0f s", age)
                asked_before = True
                if self._signed_in:
                    break  # the console reconnects by itself, then the rules apply
                if self._login and _can_answer(data):
                    if not await self._sign_in(data, msg.type):
                        self._login = None
                        return True
                    continue
            elif method == "Device.FlashNotify" and isinstance(data, dict):
                writing = data.get("status") == "processing"
                self._transferred = time.monotonic()
                self._updating_until = time.monotonic() + FLASH_SECONDS if writing else 0.0
            self._note_answer(message)
            await self._send(self._browser, msg)
        self._ended_by = "dongle"
        return False

    async def _sign_in(self, challenge: dict, kind: WSMsgType) -> bool:
        """Try the password once. The browser only learns that no login is needed."""
        login = self._login
        if self._returning:
            login.renewed = time.monotonic()
        held: list[aiohttp.WSMessage] = []
        seq = secrets.randbits(48)
        try:
            async with asyncio.timeout(SIGN_IN_SECONDS):
                await self._dongle.send_json(
                    sign_in_request(login.password, challenge, seq)
                )
                while True:
                    msg = await self._dongle.receive()
                    if msg.type not in (WSMsgType.TEXT, WSMsgType.BINARY):
                        LOG.warning("Automatic login: the dongle closed the connection")
                        return False
                    answer = _parse(msg)
                    if answer.get("seq") == seq:
                        break
                    held.append(msg)
        except TimeoutError:
            LOG.warning("Automatic login: the dongle did not answer")
            return False
        if answer.get("error") != 0:
            login.rejected = True
            LOG.warning(
                "Automatic login refused: check the password in the options and"
                " restart the app. It will not be tried again until then."
            )
            return False
        self._signed_in = True
        LOG.info("Automatic login done")
        welcome = json.dumps(
            {
                "method": CHALLENGE,
                "data": {
                    "passwordRequired": False,
                    "nonce": challenge["nonce"],
                    "keepPage": self._returning,
                },
            }
        )
        # As the dongle does: firmware 1.0.5 only reads text, 1.0.6 to 1.0.8 only binary.
        if kind is WSMsgType.TEXT:
            await self._browser.send_str(welcome)
        else:
            await self._browser.send_bytes(welcome.encode())
        for msg in held:
            await self._send(self._browser, msg)
        return True
