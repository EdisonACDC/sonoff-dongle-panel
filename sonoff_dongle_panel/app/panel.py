"""SONOFF Dongle Panel: mirror a SONOFF network dongle's web console via Ingress.

- Home Assistant is used for one thing only: `zeroconf/subscribe_discovery`.
- nginx is the only listener reachable from outside the container; it relays the
  console's WebSocket. This process serves the console page with its WebSocket
  address adapted to Ingress.
- Only GET / and the console's own WebSocket ever reach the dongle's web port.
"""

import asyncio
import html
import ipaddress
import json
import logging
import os
import re
import signal
import socket
import sys
from dataclasses import dataclass
from pathlib import Path

import aiohttp
from aiohttp import web

LOG = logging.getLogger("panel")

OPTIONS_FILE = Path("/data/options.json")
RUN_DIR = Path("/tmp/panel")
HA_WS_URL = "ws://supervisor/core/websocket"
PAGE_PORT = 8098
ZIGBEE_PORT = 6638  # single-client port used by the Zigbee network: never touch it
MAX_PAGE_BYTES = 8 * 1024 * 1024
RETRY_SECONDS = 15

SERVICE_RE = re.compile(
    r"^SONOFF (Dongle-(?:MP10|M))(?:_[^.]*)?\._zigbee-coordinator\._tcp\.local\.?$"
)
HOST_RE = re.compile(
    r"^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$"
)
INGRESS_RE = re.compile(r"^/api/hassio_ingress/[A-Za-z0-9_-]+$")
TITLE_RE = re.compile(r"<title>\s*Dongle-[^<]*</title>", re.I)

WS_URL_RE = re.compile(r"(\$\{window\.location\.host\})(/api/ws)")
HOSTNAME_RE = re.compile(r"window\.location\.hostname\.toLocaleLowerCase\(\)")
REVOKE_RE = re.compile(r"URL\.revokeObjectURL\(([\w$.]+)\)")

HA_NETWORK = ipaddress.ip_network("172.30.32.0/23")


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
    return Options(host, port, str(raw.get("log_level") or "info"))


def usable_ip(value: str, *, private_only: bool = True) -> str | None:
    """Return a normalized IPv4 address the proxy may contact, or None."""
    try:
        ip = ipaddress.IPv4Address(value)
    except ValueError:
        return None
    if ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_unspecified:
        return None
    if ip.is_reserved or ip in HA_NETWORK or (private_only and not ip.is_private):
        return None
    return str(ip)


# ------------------------------------------------------------------------- discovery


@dataclass
class Dongle:
    key: str
    model: str
    ip: str
    verified: bool = False
    present: bool = True


class Registry:
    """Dongles announced on the network, as reported by Home Assistant."""

    def __init__(self) -> None:
        self._dongles: dict[str, Dongle] = {}
        self._names: dict[str, str] = {}
        self.changed = asyncio.Event()

    def handle_event(self, event: dict) -> None:
        for info in event.get("add", []):
            self._add(info)
        for info in event.get("remove", []):
            dongle = self._dongles.get(self._names.get(info.get("name"), ""))
            if dongle:
                dongle.present = False
                self.changed.set()

    def _add(self, info: dict) -> None:
        name = info.get("name") or ""
        if not (match := SERVICE_RE.match(name)):
            return
        ip = next(filter(None, map(usable_ip, info.get("ip_addresses") or [])), None)
        if not ip:
            return
        key = (info.get("properties") or {}).get("serial_number") or name
        self._names[name] = key
        known = self._dongles.get(key)
        if known and known.ip == ip:
            known.present = True
        else:
            # New dongle or new address: it must be verified before use.
            self._dongles[key] = Dongle(key, match[1], ip)
        self.changed.set()

    def connection_lost(self) -> None:
        for dongle in self._dongles.values():
            dongle.present = False

    def unverified(self) -> list[Dongle]:
        return [d for d in self._dongles.values() if not d.verified and d.present]

    def usable(self) -> list[Dongle]:
        """Verified dongles; those currently announced win over remembered ones."""
        verified = [d for d in self._dongles.values() if d.verified]
        return [d for d in verified if d.present] or verified


async def follow_discovery(
    session: aiohttp.ClientSession, url: str, token: str, registry: Registry
) -> None:
    """Keep the registry updated. Sends exactly two messages: auth and subscribe."""
    delay = 2
    while True:
        try:
            async with session.ws_connect(url, heartbeat=30) as ws:
                await ws.receive_json(timeout=20)  # auth_required
                await ws.send_json({"type": "auth", "access_token": token})
                if (await ws.receive_json(timeout=20)).get("type") != "auth_ok":
                    raise ConnectionError("Home Assistant refused the connection")
                await ws.send_json({"id": 1, "type": "zeroconf/subscribe_discovery"})
                async for msg in ws:
                    if msg.type is not aiohttp.WSMsgType.TEXT:
                        break
                    data = msg.json()
                    if data.get("type") == "event":
                        registry.handle_event(data.get("event") or {})
                    elif data.get("type") == "result":
                        if not data.get("success"):
                            raise ConnectionError("discovery request was rejected")
                        LOG.info("Automatic discovery is active")
                        delay = 2
        except (aiohttp.ClientError, OSError, TimeoutError, TypeError, ValueError) as err:
            # Only the error type: messages could carry request details.
            reason = err if type(err) is ConnectionError else type(err).__name__
            LOG.warning("Discovery not available (%s), retrying", reason)
        registry.connection_lost()
        await asyncio.sleep(delay)
        delay = min(delay * 2, 60)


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


def adapt_console(page: str, ingress_path: str, ip: str) -> str:
    """Adapt addresses to Ingress. Look and features are left untouched."""
    page, count = WS_URL_RE.subn(lambda m: m[1] + ingress_path + m[2], page)
    if not count:
        raise UnsupportedConsole("WebSocket address not found in the page")
    # Lets the console recognise which dongle is open.
    page = HOSTNAME_RE.sub(lambda _: json.dumps(ip), page)
    # The Android app reads a download after the click: keep the file a bit longer.
    return REVOKE_RE.sub(
        lambda m: f"setTimeout(()=>URL.revokeObjectURL({m[1]}),30000)", page
    )


MESSAGES = {
    "searching": (
        "Sto cercando l'antenna",
        "Nessuna antenna SONOFF trovata finora. Controlla che sia accesa e collegata"
        " alla stessa rete di Home Assistant.",
        "Looking for the dongle",
        "No SONOFF dongle found yet. Check that it is powered on and connected to the"
        " same network as Home Assistant.",
    ),
    "offline": (
        "L'antenna non risponde",
        "Potrebbe essere spenta o in riavvio.",
        "The dongle is not responding",
        "It may be powered off or restarting.",
    ),
    "several": (
        "Ho trovato più antenne",
        "Questa versione di prova ne apre una sola: scrivi l'indirizzo di quella"
        " desiderata nell'opzione «host» dell'app e riavvia l'app.",
        "Several dongles found",
        "This test version opens only one: enter its address in the app's “host”"
        " option and restart the app.",
    ),
    "unsupported": (
        "Console non riconosciuta",
        "L'antenna risponde, ma la sua console è diversa da quella prevista."
        " Aprila direttamente dalla rete di casa.",
        "Console not recognised",
        "The dongle responds, but its console differs from the expected one."
        " Open it directly from your home network.",
    ),
}


def message_page(kind: str) -> str:
    title_it, text_it, title_en, text_en = map(html.escape, MESSAGES[kind])
    return f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="5"><title>SONOFF Dongle Panel</title>
<style>:root{{color-scheme:light dark}}body{{font:16px/1.5 system-ui,sans-serif;
max-width:34rem;margin:15vh auto 0;padding:0 1.25rem}}h1{{font-size:1.4rem}}
h2{{font-size:1.1rem;margin-top:2.5rem}}</style></head><body>
<h1>{title_it}</h1><p>{text_it}</p><p>La pagina riprova da sola ogni 5 secondi.</p>
<div lang="en"><h2>{title_en}</h2><p>{text_en}</p>
<p>This page retries by itself every 5 seconds.</p></div></body></html>"""


# ----------------------------------------------------------------------------- nginx


def nginx_config(
    target: tuple[str, int] | None,
    *,
    run_dir: Path = RUN_DIR,
    allow: str = "172.30.32.2",
    listen: str = "8099",
    page_port: int = PAGE_PORT,
) -> str:
    if target:
        ip, port = target
        if not usable_ip(ip, private_only=False) or port == ZIGBEE_PORT:
            raise ValueError("refusing unsafe target")
        relay = f"""
      if ($http_upgrade !~* "^websocket$") {{ return 400; }}
      proxy_pass http://{ip}:{port}/api/ws;
      proxy_http_version 1.1;
      # Nothing from the browser or Home Assistant reaches the dongle by default.
      proxy_pass_request_headers off;
      proxy_pass_request_body off;
      proxy_set_header Host {ip};
      proxy_set_header Origin http://{ip};
      proxy_set_header Upgrade websocket;
      proxy_set_header Connection upgrade;
      proxy_set_header Sec-WebSocket-Key $http_sec_websocket_key;
      proxy_set_header Sec-WebSocket-Version $http_sec_websocket_version;
      proxy_hide_header Set-Cookie;
      proxy_buffering off;
      proxy_socket_keepalive on;
      proxy_connect_timeout 5s;
      proxy_read_timeout 1d;
      proxy_send_timeout 1d;"""
    else:
        relay = "\n      return 503;"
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
    location = / {{
      limit_except GET {{ deny all; }}
      proxy_pass http://127.0.0.1:{page_port}/;
      proxy_pass_request_headers off;
      proxy_set_header X-Ingress-Path $http_x_ingress_path;
      proxy_read_timeout 40s;
    }}
    location = /api/ws {{{relay}
    }}
    location / {{ return 404; }}
  }}
}}
"""


class Nginx:
    """Runs nginx without giving it the Supervisor token."""

    def __init__(self, binary: str = "nginx", run_dir: Path = RUN_DIR, **config) -> None:
        self._binary = binary
        self._run_dir = run_dir
        self._config = config
        self._target: tuple[str, int] | None = None
        self.process: asyncio.subprocess.Process | None = None

    def _command(self, *extra: str) -> list[str]:
        conf = (self._run_dir / "nginx.conf").as_posix()
        return [self._binary, "-e", "stderr", "-c", conf, *extra]

    @staticmethod
    def _env() -> dict[str, str]:
        return {k: os.environ[k] for k in ("PATH", "SYSTEMROOT") if k in os.environ}

    def _write(self) -> None:
        self._run_dir.mkdir(parents=True, exist_ok=True)
        text = nginx_config(self._target, run_dir=self._run_dir, **self._config)
        (self._run_dir / "nginx.conf").write_text(text, "utf-8")

    async def start(self) -> None:
        self._write()
        pid_file = self._run_dir / "nginx.pid"
        pid_file.unlink(missing_ok=True)
        self.process = await asyncio.create_subprocess_exec(
            *self._command("-g", "daemon off;"), env=self._env()
        )
        # Reloading is only possible once nginx has written its pid file.
        for _ in range(100):
            if pid_file.exists() and pid_file.read_text().strip():
                return
            if self.process.returncode is not None:
                break
            await asyncio.sleep(0.1)
        raise RuntimeError("nginx did not start")

    async def set_target(self, target: tuple[str, int] | None) -> None:
        """Point the relay to a dongle. Open connections are not interrupted."""
        if target == self._target:
            return
        self._target = target
        self._write()
        reload = await asyncio.create_subprocess_exec(
            *self._command("-s", "reload"), env=self._env()
        )
        if await reload.wait():
            raise RuntimeError("nginx did not accept the new configuration")


# ------------------------------------------------------------------------------- app


class Panel:
    def __init__(
        self, options: Options, session: aiohttp.ClientSession, nginx: Nginx
    ) -> None:
        self.options = options
        self.session = session
        self.nginx = nginx
        self.registry = Registry()
        self.manual_ip: str | None = None

    def current(self) -> tuple[str | None, str]:
        """Return the address to open, or None with the message to show."""
        if self.options.host:
            return self.manual_ip, "offline"
        dongles = self.registry.usable()
        if len(dongles) == 1:
            return dongles[0].ip, ""
        return None, "several" if dongles else "searching"

    async def _resolve_manual(self) -> None:
        try:
            found = await asyncio.get_running_loop().getaddrinfo(
                self.options.host, None, family=socket.AF_INET, type=socket.SOCK_STREAM
            )
        except OSError:
            return  # keep the last known address
        for entry in found:
            if ip := usable_ip(entry[4][0], private_only=False):
                self.manual_ip = ip
                return

    async def _verify(self, dongle: Dongle) -> None:
        try:
            page = await fetch_console(self.session, dongle.ip, self.options.port)
        except ConsoleError as err:
            LOG.info("%s at %s is not ready (%s)", dongle.model, dongle.ip, err)
            return
        if TITLE_RE.search(page):
            dongle.verified = True
            LOG.info("Found %s at %s", dongle.model, dongle.ip)
        else:
            LOG.warning("%s does not look like a SONOFF console, ignored", dongle.ip)

    async def track_target(self) -> None:
        """Verify announced dongles and keep nginx pointed to the current one."""
        while True:
            self.registry.changed.clear()
            if self.options.host:
                await self._resolve_manual()
            else:
                await asyncio.gather(*map(self._verify, self.registry.unverified()))
            ip, _ = self.current()
            await self.nginx.set_target((ip, self.options.port) if ip else None)
            try:
                await asyncio.wait_for(self.registry.changed.wait(), RETRY_SECONDS)
            except TimeoutError:
                pass

    async def handle_page(self, request: web.Request) -> web.Response:
        ingress_path = request.headers.get("X-Ingress-Path", "")
        if not INGRESS_RE.match(ingress_path):
            raise web.HTTPBadRequest(text="Open this page from Home Assistant")
        ip, kind = self.current()
        body = None
        if ip:
            try:
                page = await fetch_console(self.session, ip, self.options.port)
                body = adapt_console(page, ingress_path, ip)
            except UnsupportedConsole as err:
                LOG.error("Console not supported: %s", err)
                kind = "unsupported"
            except ConsoleError as err:
                LOG.info("The dongle did not respond (%s)", err)
                kind = "offline"
        return web.Response(
            text=body or message_page(kind),
            content_type="text/html",
            headers={
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
            },
        )


async def run() -> int:
    options = load_options(OPTIONS_FILE)
    level = {"debug": logging.DEBUG, "warning": logging.WARNING}
    LOG.setLevel(level.get(options.log_level, logging.INFO))
    # Taken out of the environment so that no child process can inherit it.
    token = os.environ.pop("SUPERVISOR_TOKEN", "")

    stop = asyncio.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(sig, stop.set)

    nginx = Nginx()
    async with (
        aiohttp.ClientSession() as ha_session,
        aiohttp.ClientSession(
            cookie_jar=aiohttp.DummyCookieJar(),
            headers={"User-Agent": "sonoff-dongle-panel"},
        ) as dongle_session,
    ):
        panel = Panel(options, dongle_session, nginx)
        app = web.Application()
        app.router.add_get("/", panel.handle_page)
        runner = web.AppRunner(app, access_log=None)
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", PAGE_PORT).start()
        await nginx.start()
        tasks = [
            asyncio.create_task(stop.wait(), name="stop"),
            asyncio.create_task(nginx.process.wait(), name="nginx"),
            asyncio.create_task(panel.track_target(), name="tracker"),
        ]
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
        if nginx.process.returncode is None:
            nginx.process.terminate()
            await nginx.process.wait()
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
