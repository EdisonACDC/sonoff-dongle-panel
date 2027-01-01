"""Tests with a fake dongle and a fake Home Assistant. No real device is contacted.

Run: pip install aiohttp cryptography pytest pyyaml && pytest
The end-to-end tests need nginx (in PATH, or its path in the NGINX variable).
"""

import asyncio
import contextlib
import gzip
import hashlib
import html
import json
import logging
import os
import re
import shutil
import socket
import sys
import time
from pathlib import Path

import aiohttp
import pytest
import yaml
from aiohttp import web
from yarl import URL

ROOT = Path(__file__).parents[1] / "sonoff_dongle_panel"
sys.path.insert(0, str(ROOT / "app"))
import discovery
import donation  # noqa: E402
import pages  # noqa: E402
import panel  # noqa: E402
import relay  # noqa: E402
import smlight  # noqa: E402
import sonoff  # noqa: E402

INGRESS = "/api/hassio_ingress/Test_Token-1"
TOKEN = "fake-supervisor-token"
PASSWORD = "fake-pässword"
CONSOLE = (
    "<!doctype html><html><head><title>Dongle-M</title></head><script>"
    "const u=`${p}${window.location.host}/api/ws`;"
    "const h=window.location.hostname.toLocaleLowerCase();"
    "window.location.href=Ku.test(j)?j:`http://${j}`;"
    'else{if(oe("loggedIn",!0),oe("authParams",{nonce:t.nonce}),ac(),St.status)return;}'
    "a.click(),URL.revokeObjectURL(d.href);b(),URL.revokeObjectURL(n)</script></html>"
)
# Removed from the environment because nginx itself gives it another meaning.
NGINX = os.environ.pop("NGINX", None) or shutil.which("nginx")
needs_nginx = pytest.mark.skipif(not NGINX, reason="nginx not available")
DONGLE = discovery.Dongle("S1", "Dongle-M_TEST", "192.168.1.10", verified=True)
PAGE_ID = "0123456789abcdef"
REAL_USABLE_IP = discovery.usable_ip


def service(name="SONOFF Dongle-M_TEST", ips=("192.168.1.10",), serial="S1"):
    smlight = name.startswith("SLZB")
    kind = "_slzb-06._tcp.local." if smlight else "_zigbee-coordinator._tcp.local."
    return {
        "name": f"{name}.{kind}",
        "type": kind,
        "port": 6638,
        "properties": {"mac" if smlight else "serial_number": serial},
        "ip_addresses": list(ips),
    }


# --------------------------------------------------------------------------- units


@pytest.mark.parametrize(
    "raw",
    [
        {"host": "http://192.168.1.10"},
        {"host": "192.168.1.10/path"},
        {"host": "192.168.1.10:6638"},
        {"host": "a b"},
        {"host": "x;return 200"},
        {"port": 6638},
        {"port": 7638},
        {"port": 70000},
        {"auto_login": [{"dongle": "A", "password": "x"}, {"dongle": "sonoff a", "password": "y"}]},
    ],
)
def test_bad_options(tmp_path, raw):
    path = tmp_path / "options.json"
    path.write_text(json.dumps(raw))
    with pytest.raises(ValueError):
        panel.load_options(path)


def test_good_options(tmp_path):
    path = tmp_path / "options.json"
    login = [{"dongle": "SONOFF Dongle-M_TEST", "password": PASSWORD}]
    path.write_text(json.dumps({"host": "dongle-m.local", "port": 80, "auto_login": login}))
    options = panel.load_options(path)
    assert options.host == "dongle-m.local"
    assert options.logins["dongle-m_test"].password == PASSWORD
    assert PASSWORD not in repr(options)
    assert panel.load_options(tmp_path / "missing") == panel.Options()


def test_config_and_translations():
    config = yaml.safe_load((ROOT / "config.yaml").read_text("utf-8"))
    assert config["options"]["auto_login"] == []
    assert config["schema"]["auto_login"][0]["password"] == "password"
    assert panel.VERSION == config["version"]
    assert f"## {config['version']}" in (ROOT / "CHANGELOG.md").read_text("utf-8")
    for lang in ("it", "en", "de"):
        text = yaml.safe_load((ROOT / "translations" / f"{lang}.yaml").read_text("utf-8"))
        assert text["configuration"].keys() == config["schema"].keys()
        assert pages.TEXTS[lang].keys() == pages.TEXTS["en"].keys()


def test_update_path_is_unchanged():
    # Changing any of these would cut off the installed app from its updates.
    config = yaml.safe_load((ROOT / "config.yaml").read_text("utf-8"))
    assert config["slug"] == "sonoff_dongle_panel" and ROOT.name == "sonoff_dongle_panel"
    assert config["url"] == "https://github.com/EdisonACDC/sonoff-dongle-panel"
    # No new permissions without asking.
    allowed = {"name", "version", "slug", "description", "url", "stage", "arch", "init",
               "homeassistant", "startup", "boot", "ingress", "ingress_port", "panel_title",
               "panel_icon", "panel_admin", "homeassistant_api", "options", "schema", "map", "image",
               # Agreed for the radio analysis, read only: see test_analysis.py.
               "hassio_api", "hassio_role"}
    assert set(config) == allowed
    # Only the app's own configuration folder.
    assert config["map"] == [{"type": "app_config", "read_only": False, "path": "/config"}]


def test_name_and_donation():
    repo = ROOT.parent
    config = yaml.safe_load((ROOT / "config.yaml").read_text("utf-8"))
    names = (config["name"], config["panel_title"], pages.NAME,
             yaml.safe_load((repo / "repository.yaml").read_text("utf-8"))["name"])
    assert set(names) == {"Remote Dongle Mirror"}
    assert config["stage"] == "stable"
    # What must not change with the name: the updates depend on it.
    assert config["image"] == "ghcr.io/edisonacdc/sonoff-dongle-panel"
    assert pages.KOFI == "https://ko-fi.com/edisonacdc"
    texts = {
        path: path.read_text("utf-8")
        for path in (ROOT / "config.yaml", ROOT / "DOCS.md", ROOT / "Dockerfile", ROOT / "app/pages.py",
                     repo / "README.md", repo / "LICENSE", repo / "assets/icon.svg")
    }
    for path, text in texts.items():
        # The README says once per language how the app was called before.
        assert text.count("Zigbee Dongle Panel") == (2 if path.name == "README.md" else 0), path
        assert "Antenne Zigbee" not in text
        # No trial, and no word that says it costs nothing.
        gone = r"gratis|gratuit|kostenlos|\bfree\b|ko-fi\.com/s/|\btrial|10 giorni|Testphase|speriment"
        # Only Remote Router Mirror is experimental, and it is said.
        rest = "\n".join(r for r in text.splitlines() if "modem" not in r.lower())
        assert not re.search(gone, rest, re.I), path
        assert not re.search(gone.replace("|speriment", ""), text, re.I), path
        if path.name in ("config.yaml", "DOCS.md", "README.md"):
            assert "https://ko-fi.com/edisonacdc" in text and "donation" in text, path
    for lang, text in pages.TEXTS.items():
        assert "Nabu Casa" in text["remote"]
        page = pages.list_page(lang, INGRESS, [])
        assert "<h1>Remote Dongle Mirror</h1>" in page and "<title>Remote Dongle Mirror</title>" in page
        assert html.escape(text["tagline"]) in page and html.escape(text["unofficial"]) in page
        # One box above the list and one message, each with one link.
        assert pages.KOFI not in page and page.count('class="card donate"') == 1
        assert page.index(html.escape(text["donate_text"])) < page.index('id="list"')
        assert page.count(f'href="{INGRESS}/donation"') == 3  # to donate, already donated, and at the bottom
        assert "window.open" not in page


def test_language():
    assert pages.language("de-DE,de;q=0.9,en;q=0.8") == "de"
    assert pages.language("fr-FR,it;q=0.5") == "it"
    assert pages.language("") == "en"


def test_usable_ip():
    assert REAL_USABLE_IP("192.168.1.10") == "192.168.1.10"
    for bad in ("127.0.0.1", "172.30.32.2", "169.254.1.1", "fe80::1", "8.8.8.8", "x"):
        assert REAL_USABLE_IP(bad) is None


def test_registry():
    async def check():
        reg = panel.Registry(panel.MIRRORS)
        reg.handle_event({"add": [service("tube_zb", serial="x")]})
        assert not reg.listed()
        reg.handle_event({"add": [service(ips=("fe80::1", "192.168.1.10"))]})
        reg.handle_event({"add": [service("SONOFF Dongle-MP10_AB", ("192.168.1.11",), "S2")]})
        reg.handle_event({"add": [service("SLZB-MR3", ("192.168.1.12",), "S1")]})
        assert [(d.brand.name, d.model, d.name, d.ip) for d in reg.listed()] == [
            ("SONOFF", "Dongle-M", "Dongle-M_TEST", "192.168.1.10"),
            ("SONOFF", "Dongle-MP10", "Dongle-MP10_AB", "192.168.1.11"),
            ("SMLIGHT", "SLZB-MR3", "SLZB-MR3", "192.168.1.12"),
        ]
        # SMLIGHT is not contacted before somebody opens its console.
        assert [d.model for d in reg.unverified()] == ["Dongle-M", "Dongle-MP10"]
        assert [d.model for d in reg.usable()] == ["SLZB-MR3"]
        for dongle in reg.unverified():
            dongle.verified = True
        assert len(reg.usable()) == 3
        # Gone from the network: still listed.
        reg.handle_event({"remove": [{"name": service("SONOFF Dongle-MP10_AB")["name"]}]})
        assert len(reg.listed()) == 3
        # New address: same dongle, verified again before use.
        reg.handle_event({"add": [service(ips=("192.168.1.99",))]})
        assert [d.ip for d in reg.unverified()] == ["192.168.1.99"]
        # Another dongle took the address of the missing one.
        reg.handle_event({"add": [service("SONOFF Dongle-M_NEW", ("192.168.1.11",), "S3")]})
        assert [d.name for d in reg.listed()][:2] == ["Dongle-M_NEW", "Dongle-M_TEST"]

    asyncio.run(check())


def test_adapt_console():
    page = sonoff.adapt(CONSOLE, INGRESS, DONGLE, PAGE_ID)
    base = f"{INGRESS}/d/{DONGLE.id}"
    assert "S1" not in DONGLE.id
    assert f"${{window.location.host}}{base}/api/ws?page={PAGE_ID}`" in page
    assert 'const h="192.168.1.10";' in page
    assert "window.parent.openAntenna(j);" in page
    assert f'window.panelPage="{PAGE_ID}"' in page
    assert ',t.keepPage&&!location.hash.startsWith("#/mqtt"))return;if(ac(),St.status)' in page
    assert "setTimeout(()=>URL.revokeObjectURL(d.href),30000)" in page
    assert page.index("window.WebSocket=class") < page.index("api/ws")
    for broken in ("<head><title>Dongle-M</title>", CONSOLE.replace("<head>", "")):
        with pytest.raises(sonoff.UnsupportedConsole):
            sonoff.adapt(broken, INGRESS, DONGLE, PAGE_ID)


def test_password_goes_to_one_dongle_only():
    class Request:
        headers = {"X-Remote-User-Groups": "system-admin"}

    class OldSupervisor:
        headers = {}

    login = relay.AutoLogin(PASSWORD)
    app = panel.Panel(panel.Options(logins={"dongle-m_test": login}), None, None)
    other = discovery.Dongle("S2", "Dongle-M_OTHER", "192.168.1.11", verified=True)
    app.registry._dongles = {"S1": DONGLE, "S2": other}
    assert app.login_for(DONGLE, Request, False) is login
    assert app.login_for(other, Request, False) is None
    assert app.login_for(DONGLE, OldSupervisor, False) is None
    # Not even an SMLIGHT dongle with the very same name.
    slzb = discovery.Dongle("S3", "Dongle-M_TEST", "192.168.1.12", True, brand=discovery.SMLIGHT)
    app.registry._dongles["S3"] = slzb
    assert app.login_for(slzb, Request, False) is None
    assert app.login_for(DONGLE, Request, False) is login
    other.name = "Dongle-M_TEST"  # same name: impossible to tell which one is meant
    assert app.login_for(DONGLE, Request, False) is None


def test_list_items():
    slzb = discovery.Dongle(
        "S3", "x</script><b>", "192.168.1.12", brand=discovery.SMLIGHT, model="SLZB-MR3"
    )
    photos = {"slzb-mr3": "slzb-mr3.webp?v=1"}
    one, two, three = pages.list_items(
        INGRESS, [(DONGLE, True), (slzb, False), (slzb, None)], photos
    )
    assert one["state"] == "online" and one["open"] == f"{INGRESS}/d/{DONGLE.id}/"
    assert not one["photo"] and not one["manage"]
    assert two["state"] == "off" and three["state"] == "wait"
    assert two["manage"] == "/config/integrations/integration/smlight"
    assert three["open"] == f"{INGRESS}/d/{slzb.id}/"
    assert two["photo"] == INGRESS + "/images/slzb-mr3.webp?v=1"
    # Names from the network can neither close the script nor add elements.
    page = pages.list_page("it", INGRESS, [two])
    assert "<b>" not in page and "<img" not in page and page.count("</script>") == 2
    assert "innerHTML" not in page and "insertAdjacentHTML" not in page


def test_nothing_external():
    made = [pages.list_page(lang, INGRESS, []) for lang in pages.TEXTS]
    made += [pages.message_page("it", "offline", "/s"), pages.frame_page("it", INGRESS, "a", "b")]
    made += [pages.action_page("it", kind, "/c") for kind in ("elsewhere", "updating", "full")]
    for page in made:
        links = set(re.findall(r"https?://[^\"'<> ]+", page))
        assert links <= {"https://ko-fi.com/edisonacdc"}
        assert "@import" not in page and not re.search(r"url\((?!#)", page)


def test_transfers():
    link = relay.Relay(None, PAGE_ID, None)

    def ask(method, seq, chunk=None, total=None):
        link._note_request({"method": method, "seq": seq, "chunk": chunk, "chunkTotal": total})

    ask("Device.GetTimeZone", 1)
    assert not link.updating
    ask("Device.DownloadBackup", 2)
    link._note_answer({"seq": 1, "error": 0})
    assert link.updating
    link._note_answer({"seq": 2, "error": 0})
    left = link._updating_until - time.monotonic()
    assert 0 < left <= relay.SAVE_SECONDS
    ask("Device.UploadMg24Firmware", 3, 5, 5)  # sent, but still to be written
    link._note_answer({"seq": 3, "error": 0})
    assert link._updating_until - time.monotonic() > 30
    ask("Device.UploadBackup", 4, 1, 2)
    link._note_answer({"seq": 4, "error": 0})
    assert link._updating_until - time.monotonic() > 30
    link._note_answer({"seq": 4, "error": 9})
    assert not link.updating


def test_updating_page_has_no_take_over():
    assert "take=1" in pages.action_page("it", "elsewhere", "/x/")
    assert "Usa qui" in pages.action_page("it", "elsewhere", "/x/")
    assert "take=1" not in pages.action_page("it", "updating", "/x/")


# ---------------------------------------------------------------------- end to end


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


async def until(condition, seconds=10):
    for _ in range(seconds * 20):
        if condition():
            return
        await asyncio.sleep(0.05)
    raise AssertionError("timeout")


async def serve(app, ip, port):
    runner = web.AppRunner(app, shutdown_timeout=0.1)
    await runner.setup()
    await web.TCPSite(runner, ip, port).start()
    return runner


class FakeDongle:
    """Same login protocol as the real one, plus an echo."""

    def __init__(self, password="", console=CONSOLE, *, text_frames=False):
        self.password = password
        self.console, self.status = console, 200
        self.text_frames = text_frames  # as firmware 1.0.5
        self.open: list[web.WebSocketResponse] = []
        self.most_open = 0
        self.logins: list[bool] = []
        self.full = False
        self.seen = []

    def app(self):
        app = web.Application()
        app.router.add_get("/", self.page)
        app.router.add_get("/api/ws", self.websocket)
        return app

    async def page(self, request):
        self.seen.append((request.method, request.path_qs, dict(request.headers)))
        return web.Response(  # the real dongle always answers with gzip
            body=gzip.compress(self.console.encode()),
            status=self.status,
            headers={"Content-Type": "text/html", "Content-Encoding": "gzip"},
        )

    async def websocket(self, request):
        self.seen.append((request.method, request.path_qs, dict(request.headers)))
        ws = web.WebSocketResponse(max_msg_size=0)
        await ws.prepare(request)
        self.open.append(ws)
        self.most_open = max(self.most_open, len(self.open))
        nonce = os.urandom(8).hex()

        async def send(data):  # binary, like the real one
            if self.text_frames:
                return await ws.send_str(json.dumps(data))
            await ws.send_bytes(json.dumps(data).encode())

        try:
            if self.full:
                data = {"connectionLimitReached": True}
            else:
                data = {"passwordRequired": True, "nonce": nonce, "realm": "r",
                        "qop": "auth", "algorithm": "sha256"}
            await send({"method": relay.CHALLENGE, "data": data})
            await send({"method": "Device.InfoNotify", "data": {}})
            async for msg in ws:
                message = json.loads(msg.data)
                if message["method"] == "Sys.SetLoginState":
                    ok = message["data"]["response"] == self.expected(nonce, message["data"])
                    self.logins.append(ok)
                    await send({"method": "Rsp", "seq": message["seq"], "error": 0 if ok else 1})
                else:
                    await send(message)
        finally:
            self.open.remove(ws)
        return ws

    def expected(self, nonce, data):
        def sha(text):
            return hashlib.sha256(text.encode()).hexdigest()

        first, second = sha(f"admin:r:{self.password}"), sha("dummy_method:dummy_uri")
        return sha(f"{first}:{nonce}:{data['cnonce']}:auth:{second}")


class House:
    """The app behind a real nginx, with fake dongles and a fake Home Assistant."""

    def __init__(self, tmp_path, dongles, logins=None, host=""):
        self.host = host
        self.tmp_path, self.dongles, self.logins = tmp_path, dongles, logins or {}
        self.commands, self.ha_clients = [], []
        self.headers = {
            "X-Ingress-Path": INGRESS,
            "X-Remote-User-Groups": "system-admin",
            "X-Remote-User-Id": "secret-user-1",
            "Accept-Language": "it",
            # What must never reach the dongle.
            "Cookie": "ingress_session=secret-cookie",
            "Authorization": "Bearer secret-auth",
            "X-Remote-User-Name": "secret-user",
            "X-Forwarded-Host": "secret.ui.nabu.casa",
            "Origin": "https://secret.ui.nabu.casa",
        }

    async def _home_assistant(self, request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        await ws.send_json({"type": "auth_required"})
        self.commands.append(await ws.receive_json())
        await ws.send_json({"type": "auth_ok"})
        self.commands.append(await ws.receive_json())
        await ws.send_json({"id": 1, "type": "result", "success": True, "result": None})
        self.ha_clients.append(ws)
        async for msg in ws:
            self.commands.append(msg.data)
        return ws

    async def announce(self, name="SONOFF Dongle-M_TEST", ip="127.0.0.1", serial="S1"):
        await until(lambda: self.ha_clients)
        event = {"add": [service(name, [ip], serial)]}
        await self.ha_clients[0].send_json({"id": 1, "type": "event", "event": event})
        await until(
            lambda: any(
                d.ip == ip and (d.verified or d.brand.manage) for d in self.app.registry.listed()
            )
        )

    async def __aenter__(self):
        self.stack = contextlib.AsyncExitStack()
        ports = [free_port() for _ in range(4)]
        self.port, ha_port, page_port, front_port = ports
        self.front = f"http://127.0.0.1:{front_port}"
        for ip, dongle in self.dongles.items():
            runner = await serve(dongle.app(), ip, self.port)
            self.stack.push_async_callback(runner.cleanup)
        ha_app = web.Application()
        ha_app.router.add_get("/ws", self._home_assistant)
        self.stack.push_async_callback((await serve(ha_app, "127.0.0.1", ha_port)).cleanup)

        self.browser = await self.stack.enter_async_context(
            aiohttp.ClientSession(headers=self.headers)
        )
        ha, out = [
            await self.stack.enter_async_context(aiohttp.ClientSession()) for _ in range(2)
        ]
        folders = [self.tmp_path / "data", self.tmp_path / "config"]
        for folder in folders:
            folder.mkdir(exist_ok=True)
        self.keeper = donation.Keeper(folders)
        self.app = panel.Panel(
            panel.Options(host=self.host, port=self.port, logins=self.logins), out, self.keeper
        )
        self.runner = await serve(self.app.application(), "127.0.0.1", page_port)
        self.stack.push_async_callback(self.runner.cleanup)
        self.nginx = await panel.start_nginx(
            NGINX, self.tmp_path, allow="127.0.0.1",
            listen=f"127.0.0.1:{front_port}", page_port=page_port,
        )

        async def stop_nginx():
            quit_command = [NGINX, "-e", "stderr", "-c", (self.tmp_path / "nginx.conf").as_posix()]
            await (await asyncio.create_subprocess_exec(*quit_command, "-s", "stop")).wait()
            await self.nginx.wait()

        self.stack.push_async_callback(stop_nginx)
        await until((self.tmp_path / "nginx.pid").exists)
        url = f"ws://127.0.0.1:{ha_port}/ws"
        tasks = [
            asyncio.create_task(panel.follow_discovery(ha, url, TOKEN, self.app.registry)),
            asyncio.create_task(self.app.track()),
        ]

        async def stop_tasks():
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

        self.stack.push_async_callback(stop_tasks)
        return self

    async def __aexit__(self, *exc):
        await self.stack.aclose()

    async def get(self, path, **kwargs):
        async with self.browser.get(self.front + path, **kwargs) as response:
            return response.status, await response.text()

    def base(self, name="Dongle-M_TEST"):
        return next(f"/d/{d.id}/" for d in self.app.registry.listed() if d.name == name)

    async def list(self):
        status, text = await self.get("/list")
        assert status == 200
        return {item["name"]: item for item in json.loads(text)["items"]}

    async def load(self, path=None):
        """Load the console and return its WebSocket path, as the browser sees it."""
        path = path or self.base() + "console"
        status, text = await self.get(path)
        assert status == 200
        found = re.search(re.escape("${window.location.host}" + INGRESS) + r"([^`]+)`", text)
        assert found, text
        return found[1]

    async def open(self, path=None, **kwargs):
        return await self.browser.ws_connect(
            self.front + (path or await self.load()), max_msg_size=0, **kwargs
        )


async def read(ws):
    msg = await asyncio.wait_for(ws.receive(), 12)
    if msg.type in (aiohttp.WSMsgType.TEXT, aiohttp.WSMsgType.BINARY):
        return json.loads(msg.data)
    return None


async def first(ws):
    """Return the first login message, skipping the greeting."""
    message = await read(ws)
    assert message["method"] == relay.CHALLENGE
    assert (await read(ws))["method"] == "Device.InfoNotify"
    return message["data"]


async def echo(ws, text="hello"):
    await ws.send_json({"method": "Echo", "text": text})
    assert (await read(ws))["text"] == text


@pytest.fixture(autouse=True)
def loopback(monkeypatch, caplog):
    # The fakes live on loopback, which the app rightly refuses in production.
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(discovery, "usable_ip", lambda ip, **_: ip if ip[0].isdigit() else None)
    monkeypatch.setattr(panel, "RETRY_SECONDS", 1)


@needs_nginx
def test_privacy_and_access(tmp_path, caplog):
    dongle = FakeDongle()

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}) as house:
            assert "Sto cercando" in (await house.get("/"))[1]
            assert await house.list() == {}
            await house.announce()
            status, page = await house.get("/")
            assert status == 200 and TOKEN not in page
            assert (await house.get("/", headers={"X-Ingress-Path": '/x"><script>'}))[0] == 400
            status, page = await house.get("/", headers={"X-Remote-User-Groups": "system-users"})
            assert status == 403 and "Accesso riservato" in page
            async with house.browser.post(house.front + "/", data="x") as response:
                assert response.status == 403
            assert (await house.get("/other"))[0] == 404
            path = await house.load()
            assert (await house.get(path))[0] == 400  # not a WebSocket
            ws = await house.open(path)
            assert (await first(ws))["passwordRequired"] is True
            for size in (10, 10_240, 1_000_000):
                await echo(ws, "x" * size)
            await ws.close()
            await until(lambda: not dongle.open)
        assert house.commands == [
            {"type": "auth", "access_token": TOKEN},
            {"id": 1, "type": "zeroconf/subscribe_discovery"},
        ]

    asyncio.run(scenario())
    # Only the two known GETs, without any private data.
    assert {(method, path) for method, path, _ in dongle.seen} == {("GET", "/"), ("GET", "/api/ws")}
    text = json.dumps([h for *_, h in dongle.seen])
    assert "secret" not in text and TOKEN not in text and "ingress" not in text.lower()
    assert TOKEN not in caplog.text and "secret" not in caplog.text


@needs_nginx
def test_one_connection_and_use_here(tmp_path):
    dongle = FakeDongle()

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}) as house:
            await house.announce()
            base = house.base()
            one = await house.open()
            await first(one)

            async def keep_reading(ws, found):  # answers pings, like a browser
                while (message := await read(ws)) is not None:
                    found.append(message)

            got_one = []
            reader = asyncio.create_task(keep_reading(one, got_one))
            two = await house.open()
            assert await read(two) == {"panel": "elsewhere"}
            assert await read(two) is None
            status, page = await house.get(base + "elsewhere")
            assert "Usa qui" in page and base + "console?take=1" in page

            # "Use here": the first window is told, not just disconnected.
            path = await house.load(base + "console?take=1")
            three = await house.open(path)
            await first(three)
            await reader
            assert got_one == [{"panel": "elsewhere"}]

            # The right to take over is valid once: the first window can take it back,
            # and the third does not steal it again when it reconnects.
            reader = asyncio.create_task(keep_reading(three, []))
            four = await house.open(await house.load(base + "console?take=1"))
            await first(four)
            await reader
            reader = asyncio.create_task(keep_reading(four, []))
            assert await read(await house.open(path)) == {"panel": "elsewhere"}
            await four.close()
            await reader
            assert dongle.most_open == 1

    asyncio.run(scenario())


@needs_nginx
def test_update_is_never_interrupted(tmp_path):
    dongle = FakeDongle()

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}) as house:
            await house.announce()
            base = house.base()
            stale = await house.load(base + "console?take=1")  # asked before the update began
            ws = await house.open()
            await first(ws)
            await ws.send_json({"method": "Device.UploadMg24Firmware", "chunk": 1})
            assert (await read(ws))["chunk"] == 1
            house.app._takeovers[base.split("/")[2]] = stale.split("page=")[1]
            reader = asyncio.create_task(asyncio.wait_for(ws.receive(), 20))
            assert await read(await house.open(stale)) == {"panel": "elsewhere"}
            async with house.browser.get(
                house.front + base + "console?take=1", allow_redirects=False
            ) as response:
                assert response.headers["Location"] == INGRESS + base + "elsewhere"
            _, page = await house.get(base + "elsewhere")
            assert "Aggiornamento in corso" in page and "take=1" not in page
            assert len(dongle.open) == 1
            await ws.send_json({"method": "Echo"})  # still working
            assert json.loads((await reader).data)["method"] == "Echo"
            await ws.close()

    asyncio.run(scenario())


@needs_nginx
def test_dead_browser_is_noticed(tmp_path, monkeypatch):
    monkeypatch.setattr(relay, "PING_SECONDS", 0.5)
    monkeypatch.setattr(relay, "DEAD_SECONDS", 2)
    dongle = FakeDongle()

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}) as house:
            await house.announce()
            # A browser that answers stays connected.
            alive = await house.open()
            await first(alive)
            with pytest.raises(asyncio.TimeoutError):
                await asyncio.wait_for(alive.receive(), 4)
            assert len(dongle.open) == 1
            await alive.close()
            await until(lambda: not dongle.open)
            # One that vanished without a word does not.
            path = await house.load()
            silent = await house.open(path, autoping=False)
            await until(lambda: dongle.open)
            await until(lambda: not dongle.open, 6)
            await silent.close()

            # Somebody else is waiting: no need for the full time.
            monkeypatch.setattr(relay, "DEAD_SECONDS", 60)
            monkeypatch.setattr(relay, "PROBE_SECONDS", 1.5)
            silent = await house.open(autoping=False)
            await until(lambda: dongle.open)
            other = await house.open()
            await first(other)
            assert dongle.most_open == 1
            # The same window coming back does not have to wait at all.
            path = await house.load(house.base() + "console?take=1")
            await until(lambda: dongle.open)
            again = await house.open(path)
            await first(again)
            await first(await house.open(path))
            assert dongle.most_open == 1

    asyncio.run(scenario())


@needs_nginx
def test_dongle_full(tmp_path):
    dongle = FakeDongle()
    dongle.full = True

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}) as house:
            await house.announce()
            assert await read(await house.open()) == {"panel": "full"}
            await until(lambda: not dongle.open)
            _, page = await house.get(house.base() + "full")
            assert "Troppe console aperte" in page
            await asyncio.sleep(1)
            sockets = [p for _, p, _ in dongle.seen if p == "/api/ws"]
            assert len(sockets) == 1  # no retry

    asyncio.run(scenario())


@needs_nginx
def test_automatic_login(tmp_path, caplog):
    dongle = FakeDongle(PASSWORD)
    login = relay.AutoLogin(PASSWORD)

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}, {"dongle-m_test": login}) as house:
            await house.announce()
            path = await house.load()
            ws = await house.open(path)
            answer = await first(ws)
            assert answer["passwordRequired"] is False and answer["keepPage"] is False
            assert answer.keys() == {"passwordRequired", "nonce", "keepPage"}
            await echo(ws)

            # The dongle disconnects: one automatic login, on the same page.
            await dongle.open[0].close()
            assert await read(ws) is None
            ws = await house.open(path)
            answer = await first(ws)
            assert answer["passwordRequired"] is False and answer["keepPage"] is True

            # Again too soon: login page, no further attempts.
            await dongle.open[0].close()
            assert await read(ws) is None
            ws = await house.open(path)
            assert (await first(ws))["passwordRequired"] is True
            assert dongle.logins == [True, True]

            # Later it is allowed again.
            login.renewed -= panel.RENEW_SECONDS
            await dongle.open[0].close()
            assert await read(ws) is None
            assert (await first(await house.open(path)))["passwordRequired"] is False
            assert dongle.most_open == 1

    asyncio.run(scenario())
    assert PASSWORD not in caplog.text


@needs_nginx
def test_wrong_password_is_tried_once(tmp_path, caplog):
    dongle = FakeDongle("another")
    logins = {"dongle-m_test": relay.AutoLogin(PASSWORD)}

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}, logins) as house:
            await house.announce()
            for _ in range(3):
                ws = await house.open()
                assert (await first(ws))["passwordRequired"] is True
                await echo(ws)
                await ws.close()
                await until(lambda: not dongle.open)
            assert dongle.logins == [False]
            assert dongle.most_open == 1

    asyncio.run(scenario())
    assert "Automatic login refused" in caplog.text and PASSWORD not in caplog.text


class FakeSmlight:
    """Counts connections and records anything sent to it."""

    def __init__(self):
        self.connections, self.received = 0, b""

    async def handle(self, reader, writer):
        self.connections += 1
        self.received += await reader.read()
        writer.close()


@needs_nginx
def test_list_with_one_dongle(tmp_path):
    dongle = FakeDongle()

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}) as house:
            await house.announce()
            _, page = await house.get("/")
            assert "Le tue antenne" in page and '"state": "online"' in page
            items = await house.list()
            assert list(items) == ["Dongle-M_TEST"]
            assert items["Dongle-M_TEST"]["state"] == "online"
            assert not dongle.open  # the list alone opens no console
            _, page = await house.get(house.base())
            assert "← Antenne" in page and house.base() + "console" in page
            assert "SONOFF Dongle-M_TEST" in page

            # Many windows looking at the list do not disturb the dongle.
            checks = []
            real = panel.reachable

            async def counted(*args, **kwargs):
                checks.append(args)
                return await real(*args, **kwargs)

            panel.reachable = counted
            try:
                await asyncio.gather(*(house.get("/list") for _ in range(10)))
                assert not checks
                house.app._online.clear()
                await asyncio.gather(*(house.get("/list") for _ in range(10)))
                assert len(checks) == 1
                # An open console proves that the dongle is there.
                ws = await house.open()
                await first(ws)
                house.app._online.clear()
                assert (await house.list())["Dongle-M_TEST"]["state"] == "online"
                assert len(checks) == 1
                await ws.close()
            finally:
                panel.reachable = real

    asyncio.run(scenario())


@needs_nginx
def test_sonoff_and_smlight(tmp_path, monkeypatch):
    dongle, slzb = FakeDongle(PASSWORD), FakeSmlight()
    zigbee = FakeSmlight()
    monkeypatch.setattr(smlight, "PORT", free_port())
    logins = {name: relay.AutoLogin(PASSWORD) for name in ("dongle-m_test", "slzb-mr3")}

    async def scenario():
        servers = [await asyncio.start_server(slzb.handle, "127.0.0.3", smlight.PORT)]
        for ip in ("127.0.0.1", "127.0.0.3"):
            for port in panel.ZIGBEE_PORTS:
                servers.append(await asyncio.start_server(zigbee.handle, ip, port))
        async with House(tmp_path, {"127.0.0.1": dongle}, logins) as house:
            await house.announce()
            await house.announce("SLZB-MR3", "127.0.0.3", "M1")
            items = await house.list()
            assert list(items) == ["Dongle-M_TEST", "SLZB-MR3"]
            assert items["SLZB-MR3"]["state"] == "online" and items["SLZB-MR3"]["manage"]
            assert items["Dongle-M_TEST"]["open"]

            # The SONOFF protocol is never used with it.
            base = house.base("SLZB-MR3")
            with pytest.raises(aiohttp.WSServerHandshakeError):
                await house.open(f"{base}api/ws?page={PAGE_ID}")

            ws = await house.open()
            assert (await first(ws))["passwordRequired"] is False
            await ws.close()

            # Web page turned off (an SMLIGHT option): the dongle is still there.
            servers[0].close()
            house.app._online.clear()
            assert (await house.list())["SLZB-MR3"]["state"] == "online"
        for server in servers:
            server.close()

    asyncio.run(scenario())
    assert slzb.connections >= 1 and slzb.received == b""  # looked at, never spoken to
    assert zigbee.connections == 0


@needs_nginx
def test_dongle_disappears_and_returns(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "CHECK_SECONDS", 0)
    dongle = FakeDongle()

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}) as house:
            await house.announce()
            assert (await house.list())["Dongle-M_TEST"]["state"] == "online"
            name = service()["name"]
            await house.ha_clients[0].send_json(
                {"id": 1, "type": "event", "event": {"remove": [{"name": name}]}}
            )
            found = house.app.registry.listed()[0]
            await until(lambda: not found.present)
            found.ip = "127.0.0.9"  # nobody answers there
            assert (await house.list())["Dongle-M_TEST"]["state"] == "off"
            _, page = await house.get(house.base() + "console")
            assert "non risponde" in page and "setInterval" in page
            status = house.base() + "status"
            assert json.loads((await house.get(status))[1])["ready"] is False
            await house.announce()
            assert (await house.list())["Dongle-M_TEST"]["state"] == "online"
            assert json.loads((await house.get(status))[1])["ready"] is True

    asyncio.run(scenario())


@needs_nginx
def test_photos(tmp_path, monkeypatch):
    images = tmp_path / "images"
    images.mkdir()
    (images / "dongle-m.webp").write_bytes(b"RIFFfake")
    (tmp_path / "secret.webp").write_bytes(b"secret")
    monkeypatch.setattr(panel, "IMAGES", images)

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": FakeDongle()}) as house:
            await house.announce()
            photo = (await house.list())["Dongle-M_TEST"]["photo"]
            async with house.browser.get(house.front + photo.removeprefix(INGRESS)) as response:
                assert response.status == 200 and response.content_type == "image/webp"
                assert await response.read() == b"RIFFfake"
            for bad in ("dongle-mp10.webp", "..%2Fsecret.webp", "%2E%2E%2Fsecret.webp"):
                url = URL(f"{house.front}/images/{bad}", encoded=True)
                async with house.browser.get(url) as response:
                    assert response.status in (400, 404)

    asyncio.run(scenario())


async def leave(house, base, path):
    status, text = await house.get(f"{base}leave?page={path.split('page=')[1]}")
    assert status == 200
    return json.loads(text)["updating"]


@needs_nginx
def test_switching_many_times(tmp_path):
    one, two = FakeDongle(PASSWORD), FakeDongle("another")
    logins = {"dongle-m_test": relay.AutoLogin(PASSWORD)}

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": one, "127.0.0.2": two}, logins) as house:
            await house.announce()
            await house.announce("SONOFF Dongle-MP10_AB", "127.0.0.2", "S2")
            assert len(await house.list()) == 2
            bases = [house.base(), house.base("Dongle-MP10_AB")]
            for turn in range(40):
                base, dongle = bases[turn % 2], (one, two)[turn % 2]
                path = await house.load(base + "console")
                ws = await house.open(path)
                # Each dongle only sees its own password.
                assert (await first(ws))["passwordRequired"] is (dongle is two)
                assert await leave(house, base, path) is False
                # The place is already free when the list appears again.
                assert not house.app._relays or all(
                    r.finished.is_set() for r in house.app._relays.values()
                )
                assert await read(ws) is None
                # The page left behind cannot come back by itself.
                with pytest.raises(aiohttp.WSServerHandshakeError):
                    await house.open(path)
            await until(lambda: not one.open and not two.open)
            await until(lambda: not house.app._relays)
            assert one.most_open == two.most_open == 1
            assert one.logins == [True] * 20 and two.logins == []

    asyncio.run(scenario())


@needs_nginx
def test_leaving_never_interrupts_an_update(tmp_path):
    dongle = FakeDongle()

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}) as house:
            await house.announce()
            path = await house.load()
            ws = await house.open(path)
            await first(ws)
            await ws.send_json({"method": "Device.UploadMg24Firmware", "seq": 7, "chunk": 1, "chunkTotal": 9})
            assert (await read(ws))["chunk"] == 1
            assert await leave(house, house.base(), path) is True
            await echo(ws)  # still connected
            # The dongle says that it has finished.
            await ws.send_json({"method": "Device.FlashNotify", "data": {"status": "success"}})
            await read(ws)
            # Another window's button does not close this console.
            assert await leave(house, house.base(), "page=" + PAGE_ID) is False
            await echo(ws)
            assert await leave(house, house.base(), path) is False
            assert not dongle.open

    asyncio.run(scenario())


@needs_nginx
def test_two_consoles_and_selector(tmp_path):
    first_one, second = FakeDongle(PASSWORD), FakeDongle(PASSWORD)
    logins = {"dongle-m_test": relay.AutoLogin(PASSWORD)}

    async def scenario():
        dongles = {"127.0.0.1": first_one, "127.0.0.2": second}
        async with House(tmp_path, dongles, logins) as house:
            await house.announce()
            await house.announce("SONOFF Dongle-MP10_AB", "127.0.0.2", "S2")
            items = await house.list()
            assert [i["state"] for i in items.values()] == ["online"] * 2
            ids = {d.name: d.id for d in house.app.registry.usable()}
            # The password reaches only the dongle it was written for.
            one = await house.open(await house.load(f"/d/{ids['Dongle-M_TEST']}/console"))
            assert (await first(one))["passwordRequired"] is False
            two = await house.open(await house.load(f"/d/{ids['Dongle-MP10_AB']}/console"))
            assert (await first(two))["passwordRequired"] is True
            assert first_one.logins == [True] and second.logins == []
            # The console's own selector.
            async with house.browser.get(
                house.front + "/open?host=127.0.0.2", allow_redirects=False
            ) as response:
                assert response.headers["Location"].endswith(f"/d/{ids['Dongle-MP10_AB']}/")
            async with house.browser.get(
                house.front + "/open?host=evil.example/x", allow_redirects=False
            ) as response:
                assert response.headers["Location"] == INGRESS + "/"

    asyncio.run(scenario())


@needs_nginx
def test_update_from_a_version_with_licences(tmp_path, monkeypatch):
    """What 0.5 and 0.6 left on the disk is ignored, and their open pages go to the list."""
    saved = {"preview": {"start": 1, "seen": 9e9, "grace": 1}, "trial": {"start": 1, "seen": 9e9},
             "instance": "0123-4567-89AS", "license": "DP2.a.b"}
    options = {"host": "192.168.1.10", "port": 81, "log_level": "debug",
               "auto_login": [{"dongle": "Dongle-M_TEST", "password": PASSWORD}]}
    for text in (json.dumps(saved), json.dumps({**saved, "license": ""}), "{", None):
        file = tmp_path / "license.json"
        file.unlink(missing_ok=True)
        if text is not None:
            file.write_text(text)
        (tmp_path / "options.json").write_text(json.dumps(options))
        loaded = panel.load_options(tmp_path / "options.json")
        assert (loaded.host, loaded.port, loaded.log_level) == ("192.168.1.10", 81, "debug")
        assert loaded.logins["dongle-m_test"].password == PASSWORD

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": FakeDongle()}) as house:
            await house.announce()
            for path in ("/license", "/license?d=" + "0" * 12):
                async with house.browser.get(house.front + path, allow_redirects=False) as r:
                    assert r.status == 302 and r.headers["Location"] == INGRESS + "/"
            async with house.browser.post(house.front + "/license", data=b"DP2.a.b") as r:
                assert r.status == 403  # nothing receives keys any more
            status, page = await house.get("/")
            assert status == 200 and "Donazione consigliata" in page
            assert (await house.get(house.base()))[0] == 200  # the console opens
            ws = await house.open()
            await first(ws)
            await echo(ws)

    asyncio.run(scenario())
