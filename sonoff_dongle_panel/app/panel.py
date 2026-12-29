"""SONOFF Dongle Panel: mirror SONOFF network dongles' web console via Ingress.

- Home Assistant is used for one thing only: `zeroconf/subscribe_discovery`.
- nginx is the only listener reachable from outside the container.
- Only GET / and the console's own WebSocket ever reach a dongle's web port.
- Each dongle gets at most one WebSocket from this app at any time.
"""

import asyncio
import json
import logging
import os
import re
import secrets
import signal
import socket
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import aiohttp
from aiohttp import web

import discovery
import pages
import relay
from discovery import Dongle, Registry, follow_discovery

LOG = logging.getLogger("panel")

OPTIONS_FILE = Path("/data/options.json")
RUN_DIR = Path("/tmp/panel")
HA_WS_URL = "ws://supervisor/core/websocket"
PAGE_PORT = 8098
ZIGBEE_PORT = 6638  # single-client port used by the Zigbee network: never touch it
MAX_PAGE_BYTES = 8 * 1024 * 1024
RETRY_SECONDS = 15
RENEW_SECONDS = 600  # at most one automatic login after a disconnection in this time
MAX_PAGES = 200

HOST_RE = re.compile(
    r"^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$"
)
PAGE_RE = re.compile(r"^[0-9a-f]{16}$")
INGRESS_RE = re.compile(r"^/api/hassio_ingress/[A-Za-z0-9_-]+$")
TITLE_RE = re.compile(r"<title>\s*Dongle-[^<]*</title>", re.I)

WS_URL_RE = re.compile(r"(\$\{window\.location\.host\})(/api/ws)")
HOSTNAME_RE = re.compile(r"window\.location\.hostname\.toLocaleLowerCase\(\)")
REVOKE_RE = re.compile(r"URL\.revokeObjectURL\(([\w$.]+)\)")
SWITCH_RE = re.compile(
    r"window\.location\.href=[\w$]+\.test\(([\w$]+)\)\?\1:`http://\$\{\1\}`"
)
RESUME_RE = re.compile(
    r'([\w$]+\("authParams",\{nonce:([\w$]+)\.nonce\}\)),([\w$]+\(\),[\w$]+\.status\)return;)'
)

# Lets the app replace the console with one of its own pages, see relay.notify().
SCRIPT = """<script>(()=>{const base=%s,Native=window.WebSocket;
window.WebSocket=class extends Native{constructor(...a){super(...a);
this.addEventListener("message",e=>{if(typeof e.data!=="string"||
!e.data.startsWith('{"panel"'))return;e.stopImmediatePropagation();
location.replace(base+"/"+JSON.parse(e.data).panel)})}}})()</script>"""


class ConsoleError(Exception):
    """The dongle's page cannot be shown."""


class UnsupportedConsole(ConsoleError):
    """The page was read but does not look like a console we can adapt."""


# --------------------------------------------------------------------------- options


@dataclass(frozen=True)
class Options:
    host: str = ""
    port: int = 80
    log_level: str = "info"
    logins: dict[str, relay.AutoLogin] = field(default_factory=dict)


def login_name(name: str) -> str:
    """Normalize a dongle name, with or without the brand in front."""
    return re.sub(r"^sonoff\s+", "", name.strip().lower())


def load_options(path: Path) -> Options:
    raw = json.loads(path.read_text("utf-8")) if path.exists() else {}
    host = str(raw.get("host") or "").strip()
    port = int(raw.get("port") or 80)
    if host and not HOST_RE.match(host):
        raise ValueError("'host' must be a host name or an IPv4 address only")
    if port == ZIGBEE_PORT:
        raise ValueError(f"port {ZIGBEE_PORT} belongs to the Zigbee network")
    if not 1 <= port <= 65535:
        raise ValueError("'port' must be between 1 and 65535")
    logins = {}
    for entry in raw.get("auto_login") or []:
        name, password = login_name(str(entry.get("dongle") or "")), entry.get("password")
        if not name or not password:
            continue
        if name in logins:
            raise ValueError("'auto_login' contains the same dongle twice")
        logins[name] = relay.AutoLogin(str(password))
    return Options(host, port, str(raw.get("log_level") or "info"), logins)


# --------------------------------------------------------------------------- console


async def fetch_console(session: aiohttp.ClientSession, ip: str, port: int) -> str:
    """Read the console page. No client header is ever forwarded."""
    try:
        async with session.get(
            f"http://{ip}:{port}/",
            allow_redirects=False,
            timeout=aiohttp.ClientTimeout(total=20, connect=5),
        ) as response:
            if response.status != 200:
                raise ConsoleError(f"HTTP status {response.status}")
            body = bytearray()
            async for chunk in response.content.iter_chunked(65536):
                body += chunk
                if len(body) > MAX_PAGE_BYTES:
                    raise UnsupportedConsole("page too large")
            return body.decode("utf-8", "replace")
    except (aiohttp.ClientError, OSError, TimeoutError) as err:
        raise ConsoleError(type(err).__name__) from None


async def reachable(ip: str, port: int) -> bool:
    """Check the web port without sending anything."""
    try:
        async with asyncio.timeout(3):
            _, writer = await asyncio.open_connection(ip, port)
    except (OSError, TimeoutError):
        return False
    writer.close()
    return True


def adapt_console(page: str, ingress_path: str, dongle: Dongle, page_id: str) -> str:
    """Adapt addresses to Ingress. Look and features are left untouched."""
    base = f"{ingress_path}/d/{dongle.id}"
    page, count = WS_URL_RE.subn(lambda m: f"{m[1]}{base}{m[2]}?page={page_id}", page)
    if not count or "<head>" not in page:
        raise UnsupportedConsole("the page has an unexpected structure")
    page = page.replace("<head>", "<head>" + SCRIPT % json.dumps(base), 1)
    # Lets the console recognise which dongle is open...
    page = HOSTNAME_RE.sub(lambda _: json.dumps(dongle.ip), page)
    # ...and switch to another one without leaving Home Assistant.
    page = SWITCH_RE.sub(
        lambda m: f'window.location.href="{ingress_path}/open?host="+encodeURIComponent({m[1]})',
        page,
    )
    # The Android app reads a download after the click: keep the file a bit longer.
    page = REVOKE_RE.sub(
        lambda m: f"setTimeout(()=>URL.revokeObjectURL({m[1]}),30000)", page
    )
    # When the app renews the login, stay on the same page. MQTT is left out: there
    # the console may hold a key encrypted with the previous one-time code.
    return RESUME_RE.sub(
        lambda m: f'{m[1]},{m[2]}.keepPage&&!location.hash.startsWith("#/mqtt"))return;'
        f"if({m[3]}",
        page,
    )


# ----------------------------------------------------------------------------- nginx


def nginx_config(
    *,
    run_dir: Path = RUN_DIR,
    allow: str = "172.30.32.2",
    listen: str = "8099",
    page_port: int = PAGE_PORT,
) -> str:
    tmp = run_dir.as_posix()
    return f"""worker_processes 1;
pid {tmp}/nginx.pid;
error_log stderr crit;
events {{ worker_connections 256; }}
http {{
  access_log off;
  server_tokens off;
  client_max_body_size 1k;
  client_body_temp_path {tmp}/body;
  proxy_temp_path {tmp}/proxy;
  fastcgi_temp_path {tmp}/fastcgi;
  uwsgi_temp_path {tmp}/uwsgi;
  scgi_temp_path {tmp}/scgi;
  server {{
    listen {listen};
    allow {allow};
    deny all;
    location / {{
      limit_except GET {{ deny all; }}
      proxy_pass http://127.0.0.1:{page_port};
      proxy_http_version 1.1;
      # Only what the app needs: no cookies, no authorization, no user names.
      proxy_pass_request_headers off;
      proxy_pass_request_body off;
      proxy_set_header Connection "";
      proxy_set_header Accept-Language $http_accept_language;
      proxy_set_header X-Ingress-Path $http_x_ingress_path;
      proxy_set_header X-Remote-User-Groups $http_x_remote_user_groups;
      proxy_read_timeout 40s;
    }}
    location ~ "^/d/[0-9a-f]{{12}}/api/ws$" {{
      if ($http_upgrade !~* "^websocket$") {{ return 400; }}
      proxy_pass http://127.0.0.1:{page_port};
      proxy_http_version 1.1;
      proxy_pass_request_headers off;
      proxy_pass_request_body off;
      proxy_set_header Upgrade websocket;
      proxy_set_header Connection upgrade;
      proxy_set_header Sec-WebSocket-Key $http_sec_websocket_key;
      proxy_set_header Sec-WebSocket-Version $http_sec_websocket_version;
      proxy_set_header X-Ingress-Path $http_x_ingress_path;
      proxy_set_header X-Remote-User-Groups $http_x_remote_user_groups;
      proxy_buffering off;
      # The app pings the browser every 15 seconds, so silence means trouble.
      proxy_read_timeout 90s;
      proxy_send_timeout 90s;
    }}
  }}
}}
"""


async def start_nginx(
    binary: str = "nginx", run_dir: Path = RUN_DIR, **config
) -> asyncio.subprocess.Process:
    """Start nginx without giving it the Supervisor token."""
    run_dir.mkdir(parents=True, exist_ok=True)
    conf = run_dir / "nginx.conf"
    conf.write_text(nginx_config(run_dir=run_dir, **config), "utf-8")
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT") if k in os.environ}
    return await asyncio.create_subprocess_exec(
        binary, "-e", "stderr", "-c", conf.as_posix(), "-g", "daemon off;", env=env
    )


# ------------------------------------------------------------------------------- app


@web.middleware
async def guard(request: web.Request, handler) -> web.StreamResponse:
    """Accept only administrators arriving through Ingress."""
    # Older Supervisors do not send the groups: the console still opens, because it
    # has its own login, but the automatic one stays off (see login_for).
    if not INGRESS_RE.match(request.headers.get("X-Ingress-Path", "")):
        raise web.HTTPBadRequest(text="Open this page from Home Assistant")
    groups = request.headers.get("X-Remote-User-Groups")
    if groups is not None and "system-admin" not in groups.split(","):
        lang = pages.language(request.headers.get("Accept-Language", ""))
        return web.Response(
            status=403,
            text=pages.message_page(lang, "forbidden"),
            content_type="text/html",
        )
    return await handler(request)


class Panel:
    def __init__(self, options: Options, session: aiohttp.ClientSession) -> None:
        self.options = options
        self.session = session
        self.registry = Registry()
        self._relays: dict[str, relay.Relay] = {}
        self._locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._new_pages: dict[str, None] = {}  # served, not connected yet
        self._takeovers: dict[str, str] = {}  # dongle id -> page allowed to take over

    def application(self) -> web.Application:
        app = web.Application(middlewares=[guard])
        app.router.add_get("/", self.handle_home)
        app.router.add_get("/open", self.handle_open)
        app.router.add_get("/status", self.handle_status)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/", self.handle_console)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/status", self.handle_status)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/elsewhere", self.handle_elsewhere)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/full", self.handle_full)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/api/ws", self.handle_websocket)
        app.on_shutdown.append(self._close_all)
        return app

    # ----------------------------------------------------------------- discovery

    async def _resolve(self, host: str) -> str | None:
        try:
            found = await asyncio.get_running_loop().getaddrinfo(
                host, None, family=socket.AF_INET, type=socket.SOCK_STREAM
            )
        except OSError:
            return None
        addresses = (discovery.usable_ip(e[4][0], private_only=False) for e in found)
        return next(filter(None, addresses), None)

    async def _verify(self, dongle: Dongle) -> None:
        try:
            page = await fetch_console(self.session, dongle.ip, self.options.port)
        except ConsoleError as err:
            LOG.info("%s at %s is not ready (%s)", dongle.name, dongle.ip, err)
            return
        if TITLE_RE.search(page):
            dongle.verified = True
            LOG.info("Found %s at %s", dongle.name, dongle.ip)
        else:
            LOG.warning("%s does not look like a SONOFF console, ignored", dongle.ip)

    async def track(self) -> None:
        """Verify announced dongles, or follow the address in the options."""
        while True:
            self.registry.changed.clear()
            if self.options.host:
                if ip := await self._resolve(self.options.host):
                    self.registry.set_manual(self.options.host, ip)
            else:
                await asyncio.gather(*map(self._verify, self.registry.unverified()))
            try:
                await asyncio.wait_for(self.registry.changed.wait(), RETRY_SECONDS)
            except TimeoutError:
                pass

    def login_for(
        self, dongle: Dongle, request: web.Request, returning: bool
    ) -> relay.AutoLogin | None:
        """Password for this very dongle, if it may be tried now."""
        name = login_name(dongle.name)
        login = self.options.logins.get(name)
        if not login or login.rejected:
            return None
        if "X-Remote-User-Groups" not in request.headers:
            LOG.warning("Automatic login is off: please update the Supervisor")
            return None
        if sum(login_name(d.name) == name for d in self.registry.usable()) > 1:
            LOG.warning("Automatic login is off: two dongles have the same name")
            return None
        if returning and login.renewed is not None:
            if time.monotonic() - login.renewed < RENEW_SECONDS:
                LOG.info("Automatic login paused: the dongle disconnected again too soon")
                return None
        return login

    # --------------------------------------------------------------------- pages

    @staticmethod
    def _html(text: str) -> web.Response:
        return web.Response(
            text=text,
            content_type="text/html",
            headers={
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
            },
        )

    @staticmethod
    def _context(request: web.Request) -> tuple[str, str]:
        lang = pages.language(request.headers.get("Accept-Language", ""))
        return request.headers["X-Ingress-Path"], lang

    async def handle_home(self, request: web.Request) -> web.Response:
        ingress_path, lang = self._context(request)
        dongles = self.registry.usable()
        if not dongles:
            kind = "offline" if self.options.host else "searching"
            return self._html(pages.message_page(lang, kind, f"{ingress_path}/status"))
        if len(dongles) == 1:
            return await self._console(request, dongles[0])
        online = await asyncio.gather(
            *(reachable(d.ip, self.options.port) for d in dongles)
        )
        rows = [(d.id, d.name, up) for d, up in zip(dongles, online)]
        return self._html(pages.choice_page(lang, ingress_path, rows))

    async def handle_open(self, request: web.Request) -> web.Response:
        """The console's own selector: match its host name to a known dongle."""
        ingress_path, _ = self._context(request)
        host = re.sub(r"^https?://", "", request.query.get("host", "")).strip("/")
        ip = await self._resolve(host) if HOST_RE.match(host) else None
        match = next((d for d in self.registry.usable() if ip and d.ip == ip), None)
        raise web.HTTPFound(f"{ingress_path}/d/{match.id}/" if match else f"{ingress_path}/")

    async def handle_status(self, request: web.Request) -> web.Response:
        if dongle_id := request.match_info.get("id"):
            dongle = self.registry.find(dongle_id)
            ready = bool(dongle) and await reachable(dongle.ip, self.options.port)
        else:
            ready = bool(self.registry.usable())
        return web.json_response({"ready": ready}, headers={"Cache-Control": "no-store"})

    async def handle_console(self, request: web.Request) -> web.Response:
        ingress_path, lang = self._context(request)
        dongle_id = request.match_info["id"]
        if dongle := self.registry.find(dongle_id):
            return await self._console(request, dongle)
        url = f"{ingress_path}/d/{dongle_id}/status"
        return self._html(pages.message_page(lang, "offline", url))

    async def _console(self, request: web.Request, dongle: Dongle) -> web.Response:
        ingress_path, lang = self._context(request)
        take_over = "take" in request.query
        current = self._relays.get(dongle.id)
        if take_over and current and current.updating:
            raise web.HTTPFound(f"{ingress_path}/d/{dongle.id}/elsewhere")
        page_id = secrets.token_hex(8)
        try:
            page = await fetch_console(self.session, dongle.ip, self.options.port)
            page = adapt_console(page, ingress_path, dongle, page_id)
        except UnsupportedConsole as err:
            LOG.error("Console not supported: %s", err)
            return self._html(pages.message_page(lang, "unsupported"))
        except ConsoleError as err:
            LOG.info("The dongle did not respond (%s)", err)
            url = f"{ingress_path}/d/{dongle.id}/status"
            return self._html(pages.message_page(lang, "offline", url))
        self._new_pages[page_id] = None
        while len(self._new_pages) > MAX_PAGES:
            del self._new_pages[next(iter(self._new_pages))]
        if take_over:
            self._takeovers[dongle.id] = page_id
        return self._html(page)

    async def handle_elsewhere(self, request: web.Request) -> web.Response:
        """Shown instead of the console while another window is using it."""
        ingress_path, lang = self._context(request)
        dongle_id = request.match_info["id"]
        current = self._relays.get(dongle_id)
        kind = "updating" if current and current.updating else "elsewhere"
        return self._html(
            pages.action_page(lang, kind, f"{ingress_path}/d/{dongle_id}/")
        )

    async def handle_full(self, request: web.Request) -> web.Response:
        """Shown when the dongle itself has no free connections."""
        ingress_path, lang = self._context(request)
        url = f"{ingress_path}/d/{request.match_info['id']}/"
        return self._html(pages.action_page(lang, "full", url))

    # ----------------------------------------------------------------- websocket

    async def _close_all(self, _: web.Application) -> None:
        await asyncio.gather(*(current.stop() for current in self._relays.values()))

    async def _may_enter(self, dongle_id: str, page_id: str) -> bool:
        """Free the dongle's only place, unless another window is really using it."""
        take_over = self._takeovers.get(dongle_id) == page_id
        if take_over:
            del self._takeovers[dongle_id]  # valid once
        current = self._relays.get(dongle_id)
        if not current or current.finished.is_set():
            return True
        if current.page == page_id:
            await current.stop()  # same window coming back after a network problem
        elif take_over and not current.updating:
            await current.stop("elsewhere")
        elif await current.in_use():
            return False
        else:
            await current.stop("elsewhere")
        return True

    async def handle_websocket(self, request: web.Request) -> web.StreamResponse:
        dongle_id, page_id = request.match_info["id"], request.query.get("page", "")
        if not PAGE_RE.match(page_id):
            raise web.HTTPBadRequest
        if not self.registry.find(dongle_id):
            raise web.HTTPBadGateway

        async def open_dongle() -> aiohttp.ClientWebSocketResponse:
            if not (dongle := self.registry.find(dongle_id)):
                raise ConnectionError("dongle not available")
            return await relay.connect(self.session, dongle.ip, self.options.port)

        browser = web.WebSocketResponse(autoping=False, max_msg_size=relay.MAX_MESSAGE)
        await browser.prepare(request)
        async with self._locks[dongle_id]:
            if not await self._may_enter(dongle_id, page_id):
                await relay.notify(browser, "elsewhere")
                await relay.close(browser)
                return browser
            returning = page_id not in self._new_pages
            self._new_pages.pop(page_id, None)
            dongle = self.registry.find(dongle_id)
            login = self.login_for(dongle, request, returning) if dongle else None
            current = relay.Relay(
                browser, page_id, open_dongle, login, returning=returning
            )
            self._relays[dongle_id] = current
        try:
            await current.run()
        finally:
            if self._relays.get(dongle_id) is current:
                del self._relays[dongle_id]
        return browser


async def run() -> int:
    options = load_options(OPTIONS_FILE)
    level = {"debug": logging.DEBUG, "warning": logging.WARNING}
    LOG.setLevel(level.get(options.log_level, logging.INFO))
    # Taken out of the environment so that no child process can inherit it.
    token = os.environ.pop("SUPERVISOR_TOKEN", "")

    stop = asyncio.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(sig, stop.set)

    async with (
        aiohttp.ClientSession() as ha_session,
        aiohttp.ClientSession(
            cookie_jar=aiohttp.DummyCookieJar(),
            headers={"User-Agent": "sonoff-dongle-panel"},
        ) as dongle_session,
    ):
        panel = Panel(options, dongle_session)
        runner = web.AppRunner(panel.application(), access_log=None, shutdown_timeout=3)
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", PAGE_PORT).start()
        nginx = await start_nginx()
        tasks = [
            asyncio.create_task(stop.wait(), name="stop"),
            asyncio.create_task(nginx.wait(), name="nginx"),
            asyncio.create_task(panel.track(), name="tracker"),
        ]
        if options.logins:
            LOG.warning("Automatic login is on: administrators enter without password")
        if options.host:
            LOG.info("Using the address written in the options, discovery is off")
        else:
            tasks.append(
                asyncio.create_task(
                    follow_discovery(ha_session, HA_WS_URL, token, panel.registry),
                    name="discovery",
                )
            )
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        failed = [t for t in done if t.get_name() != "stop"]
        for task in failed:
            error = None if task.cancelled() else task.exception()
            LOG.error("%s stopped (%s)", task.get_name(), type(error).__name__)
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
        if nginx.returncode is None:
            nginx.terminate()
            await nginx.wait()
        await runner.cleanup()
    return 1 if failed else 0


if __name__ == "__main__":
    # Libraries stay at WARNING: their debug output could include the token.
    logging.basicConfig(
        level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s"
    )
    try:
        sys.exit(asyncio.run(run()))
    except ValueError as config_error:
        LOG.error("Invalid configuration: %s", config_error)
        sys.exit(1)
