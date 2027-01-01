"""Remote Dongle Mirror: lists network Zigbee dongles and mirrors their console.

- Home Assistant finds the dongles, with `zeroconf/subscribe_discovery`. The radio analysis
  reads from it and from the Supervisor, only through supervisor.py.
- nginx is the only listener reachable from outside the container.
- Only GET / and the console's own WebSocket ever reach a SONOFF dongle's web port.
- SMLIGHT dongles only receive what their open console asks, see smlight.py.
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

import analysis
import discovery
import donation
import pages
import radio_page
import relay
import router
import router_page
import smlight
import sonoff
import supervisor
from discovery import Dongle, Registry, follow_discovery

LOG = logging.getLogger("panel")

OPTIONS_FILE = Path("/data/options.json")
RUN_DIR = Path("/tmp/panel")
IMAGES = Path(__file__).with_name("images")  # optional photos, e.g. dongle-m.webp
HA_WS_URL = "ws://supervisor/core/websocket"
PAGE_PORT = 8098
ZIGBEE_PORTS = (6638, 7638)  # used by the Zigbee network: never touch them
CHECK_SECONDS = 15  # a dongle is checked at most this often, and only if listed
RETRY_SECONDS = 15
RECHECK_SECONDS = 60  # an unknown console, maybe updated meanwhile
RENEW_SECONDS = 600  # at most one automatic login after a disconnection in this time
MAX_PAGES = 200
CALM_SECONDS = 120  # no message about donations this long after a firmware or a backup

HOST_RE = re.compile(
    r"^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$"
)
PAGE_RE = re.compile(r"^[0-9a-f]{16}$")
INGRESS_RE = re.compile(r"^/api/hassio_ingress/[A-Za-z0-9_-]+$")



# Brands whose console can be opened here, by discovery.Brand.id.
VERSION = "1.7.2"  # as in config.yaml
MIRRORS = (discovery.SONOFF.id, discovery.SMLIGHT.id)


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
    if port in ZIGBEE_PORTS:
        raise ValueError(f"port {port} belongs to the Zigbee network")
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


async def reachable(ip: str, port: int, *, page_needed: bool = True) -> bool:
    """Check the web port without sending anything."""
    try:
        async with asyncio.timeout(3):
            _, writer = await asyncio.open_connection(ip, port)
    except ConnectionRefusedError:
        return not page_needed  # it is there, but its web page is turned off
    except (OSError, TimeoutError):
        return False
    writer.close()
    return True


# ----------------------------------------------------------------------------- nginx


def nginx_config(
    *,
    run_dir: Path = RUN_DIR,
    allow: str = "172.30.32.2",
    apps: str = "172.30.32.0/23",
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
      proxy_set_header X-Remote-User-Id $http_x_remote_user_id;
      proxy_read_timeout 40s;
    }}
    # The donation page.
    location ~ "^/donation(/wait)?$" {{
      limit_except GET POST {{ deny all; }}
      client_max_body_size 8k;
      proxy_pass http://127.0.0.1:{page_port};
      proxy_http_version 1.1;
      proxy_pass_request_headers off;
      proxy_set_header Connection "";
      proxy_set_header Accept-Language $http_accept_language;
      proxy_set_header Content-Type $http_content_type;
      proxy_set_header Sec-Fetch-Site $http_sec_fetch_site;
      proxy_set_header X-Panel-Donation $http_x_panel_donation;
      proxy_set_header X-Ingress-Path $http_x_ingress_path;
      proxy_set_header X-Remote-User-Groups $http_x_remote_user_groups;
    }}
    # Remote Router Mirror: one request, without parameters or body.
    location ~ "^/router/(install|start)$" {{
      limit_except POST {{ deny all; }}
      proxy_pass http://127.0.0.1:{page_port};
      proxy_http_version 1.1;
      proxy_pass_request_headers off;
      proxy_pass_request_body off;
      proxy_set_header Content-Length "";
      proxy_set_header Connection "";
      proxy_set_header Sec-Fetch-Site $http_sec_fetch_site;
      proxy_set_header X-Panel-Router $http_x_panel_router;
      proxy_set_header X-Ingress-Path $http_x_ingress_path;
      proxy_set_header X-Remote-User-Groups $http_x_remote_user_groups;
    }}
    # That app asks for the donation code: router.py answers only to it.
    location = /unlock {{
      allow {apps};
      deny all;
      limit_except GET {{ deny all; }}
      proxy_pass http://127.0.0.1:{page_port};
      proxy_http_version 1.1;
      proxy_pass_request_headers off;
      proxy_pass_request_body off;
      proxy_set_header Connection "";
      proxy_set_header X-Panel-Peer $remote_addr;
    }}
    # The radio analysis: a start without parameters, and channel numbers.
    location ~ "^/radio/(start|manual)$" {{
      limit_except POST {{ deny all; }}
      client_max_body_size 8k;
      proxy_pass http://127.0.0.1:{page_port};
      proxy_http_version 1.1;
      proxy_pass_request_headers off;
      proxy_set_header Connection "";
      proxy_set_header Content-Type $http_content_type;
      proxy_set_header Sec-Fetch-Site $http_sec_fetch_site;
      proxy_set_header X-Panel-Radio $http_x_panel_radio;
      proxy_set_header X-Ingress-Path $http_x_ingress_path;
      proxy_set_header X-Remote-User-Groups $http_x_remote_user_groups;
    }}
    # An open SMLIGHT console: see smlight.py for what goes on to the dongle.
    location ~ "^/d/[0-9a-f]{{12}}/c/[0-9a-f]{{32}}/" {{
      limit_except GET POST {{ deny all; }}
      client_max_body_size 17m;
      proxy_pass http://127.0.0.1:{page_port};
      proxy_http_version 1.1;
      proxy_next_upstream off;
      proxy_pass_request_headers off;
      proxy_set_header Connection "";
      proxy_set_header Accept $http_accept;
      proxy_set_header Accept-Language $http_accept_language;
      proxy_set_header Content-Type $http_content_type;
      proxy_set_header Sec-Fetch-Mode $http_sec_fetch_mode;
      proxy_set_header Sec-Fetch-Site $http_sec_fetch_site;
      proxy_set_header X-Requested-With $http_x_requested_with;
      proxy_set_header X-Panel-Authorization $http_x_panel_authorization;
      proxy_set_header X-Panel-Once $http_x_panel_once;
      proxy_set_header X-Ingress-Path $http_x_ingress_path;
      proxy_set_header X-Remote-User-Groups $http_x_remote_user_groups;
      proxy_set_header X-Remote-User-Id $http_x_remote_user_id;
      proxy_buffering off;
      proxy_read_timeout 180s;
      proxy_send_timeout 180s;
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
    if request.method not in ("GET", "POST"):
        raise web.HTTPMethodNotAllowed(request.method, ["GET", "POST"])
    if request.path == "/unlock":  # the other app, not a person: see router.py
        return await handler(request)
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
    def __init__(
        self,
        options: Options,
        session: aiohttp.ClientSession,
        keeper: donation.Keeper,
        reader: supervisor.Reader | None = None,
        folder: Path | None = None,
    ) -> None:
        self.options = options
        self.session = session
        self.registry = Registry(MIRRORS)
        self.keeper = keeper
        self.smlight = smlight.Mirror()
        self.analysis = (
            analysis.Analysis(reader, self.registry, self.smlight.chips, folder,
                              lambda: keeper.has("radio"), lambda: keeper.key is not None)
            if reader else None
        )
        self.router = router.Router(keeper, reader, folder, session)
        self.smlight.on_end = self._note_end
        self._calm_at = 0.0  # as calm_at(), for the consoles already closed
        self._relays: dict[str, relay.Relay] = {}
        self._locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._new_pages: dict[str, None] = {}  # served, not connected yet
        self._left: dict[str, None] = {}  # closed with the button, must not return
        self._takeovers: dict[str, str] = {}  # dongle id -> page allowed to take over
        self._photos = {p.stem.lower(): p for p in IMAGES.glob("*.webp")}
        self._checks: set[asyncio.Task] = set()
        self._online: dict[tuple[str, str], tuple[float, bool]] = {}

    def application(self) -> web.Application:
        app = web.Application(middlewares=[guard], client_max_size=smlight.MAX_BODY)
        app.router.add_get("/", self.handle_home)
        app.router.add_get("/list", self.handle_list)
        app.router.add_get("/license", self.handle_old_page)
        app.router.add_get("/donation", self.handle_donation)
        app.router.add_post("/donation", self.handle_key)
        app.router.add_post("/donation/wait", self.handle_wait)
        app.router.add_get("/donation/status", self.handle_donation_status)
        app.router.add_get("/images/{name}", self.handle_image)
        app.router.add_get("/open", self.handle_open)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/", self.handle_frame)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/console", self.handle_console)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/leave", self.handle_leave)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/status", self.handle_status)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/elsewhere", self.handle_elsewhere)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/full", self.handle_full)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/shared", self.handle_shared)
        app.router.add_get("/d/{id:[0-9a-f]{12}}/api/ws", self.handle_websocket)
        console = "/d/{id:[0-9a-f]{12}}/c/{key:[0-9a-f]{32}}/{path:.*}"
        app.router.add_route("*", console, self.smlight.handle)
        if self.analysis:
            self.analysis.routes(app)
        self.router.routes(app)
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
            answer = await sonoff.read(self.session, dongle.ip, self.options.port)
        except sonoff.ConsoleError as err:
            LOG.info("%s at %s is not ready (%s)", dongle.name, dongle.ip, err)
            return
        if failed := sonoff.failed_checks(answer):
            self._unsupported(dongle, answer, failed)
        else:
            dongle.verified, dongle.details = True, ""
            dongle.model = dongle.model or sonoff.model_of(answer.text)
            LOG.info("Found %s at %s", dongle.name, dongle.ip)

    @staticmethod
    def _unsupported(dongle: Dongle, answer: sonoff.Answer, failed: list[str]) -> None:
        """Keep it in the list, without its console, and look again later."""
        found = sonoff.details(answer, failed, dongle, VERSION)
        if found != dongle.details:
            LOG.warning(
                "%s at %s is listed, but its console is not supported (%s)",
                dongle.name, dongle.ip, ", ".join(failed),
            )
        dongle.verified, dongle.details = False, found
        dongle.retry_at = time.monotonic() + RECHECK_SECONDS

    async def track(self) -> None:
        """Verify announced dongles, or follow the address in the options."""
        while True:
            self.registry.changed.clear()
            if self.options.host:
                if ip := await self._resolve(self.options.host):
                    self.registry.set_manual(self.options.host, ip)
            await asyncio.gather(*map(self._verify, self.registry.unverified()))
            try:
                await asyncio.wait_for(self.registry.changed.wait(), RETRY_SECONDS)
            except TimeoutError:
                pass

    def _port(self, dongle: Dongle) -> int:
        """The web port. The option is only meant for SONOFF dongles."""
        return self.options.port if dongle.brand is discovery.SONOFF else smlight.PORT

    async def _check(self, dongle: Dongle) -> bool:
        """Tell whether a dongle is on the network, disturbing it as little as possible."""
        current = self._relays.get(dongle.id)
        if current and not current.finished.is_set():
            return True
        async with self._locks[f"check {dongle.id}"]:
            key = dongle.id, dongle.ip
            checked, online = self._online.get(key, (float("-inf"), False))
            if time.monotonic() - checked >= CHECK_SECONDS:
                # An SMLIGHT dongle can be told to turn its web page off.
                needed = dongle.brand is discovery.SONOFF
                online = await reachable(dongle.ip, self._port(dongle), page_needed=needed)
                self._online[key] = time.monotonic(), online
            return online

    def login_for(
        self, dongle: Dongle, request: web.Request, returning: bool
    ) -> relay.AutoLogin | None:
        """Password for this very dongle, if it may be tried now."""
        if dongle.brand is not discovery.SONOFF:
            return None
        name = login_name(dongle.name)
        login = self.options.logins.get(name)
        if not login or login.rejected:
            return None
        if "X-Remote-User-Groups" not in request.headers:
            LOG.warning("Automatic login is off: please update the Supervisor")
            return None
        same = [d for d in self.registry.usable() if login_name(d.name) == name]
        if sum(d.brand is discovery.SONOFF for d in same) > 1:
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

    async def _items(self, request: web.Request, patience: float | None) -> list[dict]:
        """Data for the list. Slow checks go on alone and are shown when ready."""
        dongles = self.registry.listed()
        checks = [asyncio.create_task(self._check(d)) for d in dongles]
        self._checks.update(checks)
        for check in checks:
            check.add_done_callback(self._checks.discard)
        if checks:
            await asyncio.wait(checks, timeout=patience)
        states = [c.result() if c.done() else None for c in checks]
        photos = {
            model: f"{path.name}?v={path.stat().st_mtime_ns:x}"
            for model, path in self._photos.items()
        }
        # The state of the networks is only for administrators, as in the radio analysis.
        lights = self.analysis.lights() if self.analysis and self.analysis.is_admin(request) else {}
        return pages.list_items(
            request.headers["X-Ingress-Path"], list(zip(dongles, states)), photos, lights,
            self.keeper.has("radio"),
        )

    async def handle_home(self, request: web.Request) -> web.Response:
        """List of the dongles. It appears at once, then keeps itself updated."""
        ingress_path, lang = self._context(request)
        items = await self._items(request, 0.7)
        donated = self.keeper.key is not None
        boxes = ""
        if self.analysis and self.analysis.is_admin(request):
            boxes = radio_page.box(lang, ingress_path, self.analysis.last(), donated) + "\n"
        if self.router.is_admin(request):
            boxes += router_page.box(lang, ingress_path, await self.router.state(1), donated)
        return self._html(pages.list_page(lang, ingress_path, items, donated, boxes))

    async def handle_list(self, request: web.Request) -> web.Response:
        items = await self._items(request, None)
        data = {"items": items, "donated": self.keeper.key is not None}
        if self.analysis and self.analysis.is_admin(request):
            data["analysis"] = self.analysis.last()
        if self.router.is_admin(request):
            data["router"] = await self.router.state()
        return web.json_response(
            data,
            headers={"Cache-Control": "no-store"},
        )

    async def handle_old_page(self, request: web.Request) -> web.Response:
        """A page of the earlier versions, maybe still open somewhere: back to the list."""
        ingress_path, _ = self._context(request)
        raise web.HTTPFound(f"{ingress_path}/")

    # ------------------------------------------------------------------ donation

    def _note_end(self, console: relay.Relay | smlight.Window) -> None:
        limit = time.monotonic() + smlight.WRITE_SECONDS
        self._calm_at = max(self._calm_at, min(limit, console.calm_at(CALM_SECONDS)))

    @property
    def transferring(self) -> bool:
        """Tell whether a firmware or a backup of any dongle is, or was just, moving."""
        consoles = [*self._relays.values(), *self.smlight.windows]
        ends = [self._calm_at, *(c.calm_at(CALM_SECONDS) for c in consoles)]
        return time.monotonic() < max(ends)

    async def handle_donation(self, request: web.Request) -> web.Response:
        ingress_path, lang = self._context(request)
        inside = "inside" in request.query  # shown by the message, above a console
        chosen = request.query.getall("add", [])  # from the boxes with a lock
        return self._html(pages.donation_page(lang, ingress_path, self.keeper, inside, chosen))

    async def handle_donation_status(self, request: web.Request) -> web.Response:
        return web.json_response(
            {"wait": self.keeper.silence, "busy": self.transferring},
            headers={"Cache-Control": "no-store"},
        )

    @staticmethod
    def _own_page_only(request: web.Request) -> None:
        """Refuse other sites: they cannot add this header."""
        site = request.headers.get("Sec-Fetch-Site", "same-origin")
        if request.headers.get("X-Panel-Donation") != "1" or site != "same-origin":
            raise web.HTTPForbidden

    async def handle_key(self, request: web.Request) -> web.Response:
        self._own_page_only(request)
        error = ""
        try:
            self.keeper.enter(await request.text())
        except donation.InvalidKey as err:
            error = str(err)
        except UnicodeDecodeError:
            error = "invalid"
        return web.json_response({"error": error}, headers={"Cache-Control": "no-store"})

    async def handle_wait(self, request: web.Request) -> web.Response:
        self._own_page_only(request)
        self.keeper.start_wait()
        return web.json_response(
            {"waiting": self.keeper.waiting}, headers={"Cache-Control": "no-store"}
        )

    async def keep_time(self) -> None:
        while True:
            self.keeper.tick()
            await asyncio.sleep(donation.TICK_SECONDS)

    async def handle_image(self, request: web.Request) -> web.StreamResponse:
        name = request.match_info["name"]
        path = next((p for p in self._photos.values() if p.name == name), None)
        if not path:
            raise web.HTTPNotFound
        headers = {
            "Content-Type": "image/webp",
            "Cache-Control": "private, max-age=86400",
            "X-Content-Type-Options": "nosniff",
        }
        return web.FileResponse(path, headers=headers)

    async def handle_open(self, request: web.Request) -> web.Response:
        """The console's own selector: match its host name to a known dongle."""
        ingress_path, _ = self._context(request)
        host = re.sub(r"^https?://", "", request.query.get("host", "")).strip("/")
        ip = await self._resolve(host) if HOST_RE.match(host) else None
        match = next((d for d in self.registry.usable() if ip and d.ip == ip), None)
        raise web.HTTPFound(f"{ingress_path}/d/{match.id}/" if match else f"{ingress_path}/")

    async def handle_status(self, request: web.Request) -> web.Response:
        dongle = self.registry.find(request.match_info["id"])
        ready = bool(dongle) and await reachable(dongle.ip, self._port(dongle))
        return web.json_response({"ready": ready}, headers={"Cache-Control": "no-store"})

    async def handle_frame(self, request: web.Request) -> web.Response:
        """The console below a bar with the button to go back to the list."""
        ingress_path, lang = self._context(request)
        dongle_id = request.match_info["id"]
        dongle = next((d for d in self.registry.listed() if d.id == dongle_id), None)
        name = f"{dongle.brand.name} {dongle.name}" if dongle else ""
        return self._html(pages.frame_page(lang, ingress_path, dongle_id, name))

    async def handle_leave(self, request: web.Request) -> web.Response:
        """Close this window's console, unless an update is running."""
        dongle_id, page_id = request.match_info["id"], request.query.get("page", "")
        if smlight.CODE_RE.match(page_id):
            updating = not await self.smlight.leave(dongle_id, page_id)
            return web.json_response(
                {"updating": updating}, headers={"Cache-Control": "no-store"}
            )
        updating = False
        async with self._locks[dongle_id]:
            current = self._relays.get(dongle_id)
            if current and current.page == page_id and not current.finished.is_set():
                updating = current.updating
                if not updating:
                    await current.stop()
            if not updating and PAGE_RE.match(page_id):
                self._new_pages.pop(page_id, None)
                self._remember(self._left, page_id)
        return web.json_response(
            {"updating": updating}, headers={"Cache-Control": "no-store"}
        )

    @staticmethod
    def _remember(pages_seen: dict[str, None], page_id: str) -> None:
        pages_seen[page_id] = None
        while len(pages_seen) > MAX_PAGES:
            del pages_seen[next(iter(pages_seen))]

    async def handle_console(self, request: web.Request) -> web.Response:
        ingress_path, lang = self._context(request)
        dongle_id = request.match_info["id"]
        if dongle := self.registry.find(dongle_id):
            return await self._console(request, dongle)
        url = f"{ingress_path}/d/{dongle_id}/status"
        if any(d.id == dongle_id and d.details for d in self.registry.listed()):
            return self._html(pages.message_page(lang, "unsupported", url))
        return self._html(pages.message_page(lang, "offline", url))

    async def _console(self, request: web.Request, dongle: Dongle) -> web.Response:
        ingress_path, lang = self._context(request)
        if dongle.brand is discovery.SMLIGHT:
            return await self._smlight_console(request, dongle)
        take_over = "take" in request.query
        current = self._relays.get(dongle.id)
        if take_over and current and current.updating:
            raise web.HTTPFound(f"{ingress_path}/d/{dongle.id}/elsewhere")
        page_id = secrets.token_hex(8)
        try:
            answer = await sonoff.read(self.session, dongle.ip, self.options.port)
            if answer.status != 200:
                raise sonoff.ConsoleError(f"HTTP status {answer.status}")
            if failed := sonoff.failed_checks(answer):
                # It changed since it was verified: the list must say so too.
                self._unsupported(dongle, answer, failed)
                url = f"{ingress_path}/d/{dongle.id}/status"
                return self._html(pages.message_page(lang, "unsupported", url))
            page = sonoff.adapt(answer.text, ingress_path, dongle, page_id)
        except sonoff.ConsoleError as err:
            LOG.info("The dongle did not respond (%s)", err)
            url = f"{ingress_path}/d/{dongle.id}/status"
            return self._html(pages.message_page(lang, "offline", url))
        self._remember(self._new_pages, page_id)
        if take_over:
            self._takeovers[dongle.id] = page_id
        return self._html(page)

    async def _smlight_console(
        self, request: web.Request, dongle: Dongle
    ) -> web.StreamResponse:
        ingress_path, lang = self._context(request)
        try:
            return await self.smlight.open(request, dongle)
        except sonoff.UnsupportedConsole as err:
            LOG.warning("SMLIGHT console not supported: %s", err)
            return self._html(
                pages.message_page(lang, "unsupported_smlight", brand="smlight", dongle=dongle)
            )
        except sonoff.ConsoleError as err:
            LOG.info("The dongle did not respond (%s)", err)
            url = f"{ingress_path}/d/{dongle.id}/status"
            return self._html(pages.message_page(lang, "offline", url, brand="smlight"))

    async def handle_shared(self, request: web.Request) -> web.Response:
        """Shown when an SMLIGHT dongle takes this user for another one."""
        ingress_path, lang = self._context(request)
        url = f"{ingress_path}/d/{request.match_info['id']}/console"
        return self._html(pages.action_page(lang, "shared", url, brand="smlight"))

    async def handle_elsewhere(self, request: web.Request) -> web.Response:
        """Shown instead of the console while another window is using it."""
        ingress_path, lang = self._context(request)
        dongle_id = request.match_info["id"]
        current = self._relays.get(dongle_id) or self.smlight.active(dongle_id)
        kind = "updating" if current and current.updating else "elsewhere"
        url = f"{ingress_path}/d/{dongle_id}/console"
        dongle = self.registry.find(dongle_id)
        brand = dongle.brand.id if dongle else "sonoff"
        return self._html(pages.action_page(lang, kind, url, brand=brand))

    async def handle_full(self, request: web.Request) -> web.Response:
        """Shown when the dongle itself has no free connections."""
        ingress_path, lang = self._context(request)
        url = f"{ingress_path}/d/{request.match_info['id']}/console"
        return self._html(pages.action_page(lang, "full", url))

    # ----------------------------------------------------------------- websocket

    async def _close_all(self, _: web.Application) -> None:
        self.keeper.close()
        if self.analysis:
            await self.analysis.close()
        await self.router.close()
        await self.smlight.close()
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
        if not PAGE_RE.match(page_id) or page_id in self._left:
            raise web.HTTPBadRequest
        dongle = self.registry.find(dongle_id)
        if not dongle or dongle.brand is not discovery.SONOFF:
            raise web.HTTPBadGateway

        async def open_dongle() -> aiohttp.ClientWebSocketResponse:
            if not (dongle := self.registry.find(dongle_id)):
                raise ConnectionError("dongle not available")
            return await relay.connect(self.session, dongle.ip, self.options.port)

        browser = web.WebSocketResponse(autoping=False, max_msg_size=relay.MAX_MESSAGE)
        await browser.prepare(request)
        async with self._locks[dongle_id]:
            if page_id in self._left:
                await relay.close(browser)
                return browser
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
            self._note_end(current)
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
        reader = supervisor.Reader(ha_session, token)
        panel = Panel(options, dongle_session, donation.Keeper(), reader, OPTIONS_FILE.parent)
        runner = web.AppRunner(panel.application(), access_log=None, shutdown_timeout=3)
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", PAGE_PORT).start()
        nginx = await start_nginx()
        tasks = [
            asyncio.create_task(stop.wait(), name="stop"),
            asyncio.create_task(nginx.wait(), name="nginx"),
            asyncio.create_task(panel.track(), name="tracker"),
            asyncio.create_task(panel.keep_time(), name="donation"),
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
        panel.analysis.start()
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
