"""Tests with a fake dongle and a fake Home Assistant. No real device is contacted.

Run: pip install aiohttp pytest pyyaml && pytest
The end-to-end tests need nginx (in PATH, or its path in the NGINX variable).
"""

import asyncio
import contextlib
import gzip
import hashlib
import json
import logging
import os
import re
import shutil
import socket
import sys
from pathlib import Path

import aiohttp
import pytest
import yaml
from aiohttp import web

ROOT = Path(__file__).parents[1] / "sonoff_dongle_panel"
sys.path.insert(0, str(ROOT / "app"))
import discovery  # noqa: E402
import pages  # noqa: E402
import panel  # noqa: E402
import relay  # noqa: E402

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
    return {
        "name": f"{name}._zigbee-coordinator._tcp.local.",
        "type": "_zigbee-coordinator._tcp.local.",
        "port": 6638,
        "properties": {"serial_number": serial},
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
    assert f"## {config['version']}" in (ROOT / "CHANGELOG.md").read_text("utf-8")
    for lang in ("it", "en", "de"):
        text = yaml.safe_load((ROOT / "translations" / f"{lang}.yaml").read_text("utf-8"))
        assert text["configuration"].keys() == config["schema"].keys()
        assert pages.TEXTS[lang].keys() == pages.TEXTS["en"].keys()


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
        reg = panel.Registry()
        reg.handle_event({"add": [service("SLZB-MR3"), service("tube_zb", serial="x")]})
        assert not reg.unverified()
        reg.handle_event({"add": [service(ips=("fe80::1", "192.168.1.10"))]})
        reg.handle_event({"add": [service("SONOFF Dongle-MP10_AB", ("192.168.1.11",), "S2")]})
        assert [(d.name, d.ip) for d in reg.unverified()] == [
            ("Dongle-M_TEST", "192.168.1.10"),
            ("Dongle-MP10_AB", "192.168.1.11"),
        ]
        assert not reg.usable()
        for dongle in reg.unverified():
            dongle.verified = True
        assert len(reg.usable()) == 2
        reg.handle_event({"remove": [{"name": service("SONOFF Dongle-MP10_AB")["name"]}]})
        assert [d.ip for d in reg.usable()] == ["192.168.1.10"]
        # New address: verified again before use.
        reg.handle_event({"add": [service(ips=("192.168.1.99",))]})
        assert [d.ip for d in reg.unverified()] == ["192.168.1.99"]

    asyncio.run(check())


def test_adapt_console():
    page = panel.adapt_console(CONSOLE, INGRESS, DONGLE, PAGE_ID)
    base = f"{INGRESS}/d/{DONGLE.id}"
    assert "S1" not in DONGLE.id
    assert f"${{window.location.host}}{base}/api/ws?page={PAGE_ID}`" in page
    assert 'const h="192.168.1.10";' in page
    assert f'window.location.href="{INGRESS}/open?host="+encodeURIComponent(j);' in page
    assert ',t.keepPage&&!location.hash.startsWith("#/mqtt"))return;if(ac(),St.status)' in page
    assert "setTimeout(()=>URL.revokeObjectURL(d.href),30000)" in page
    assert page.index("window.WebSocket=class") < page.index("api/ws")
    for broken in ("<head><title>Dongle-M</title>", CONSOLE.replace("<head>", "")):
        with pytest.raises(panel.UnsupportedConsole):
            panel.adapt_console(broken, INGRESS, DONGLE, PAGE_ID)


def test_password_goes_to_one_dongle_only():
    class Request:
        headers = {"X-Remote-User-Groups": "system-admin"}

    class OldSupervisor:
        headers = {}

    login = relay.AutoLogin(PASSWORD)
    app = panel.Panel(panel.Options(logins={"dongle-m_test": login}), None)
    other = discovery.Dongle("S2", "Dongle-M_OTHER", "192.168.1.11", verified=True)
    app.registry._dongles = {"S1": DONGLE, "S2": other}
    assert app.login_for(DONGLE, Request, False) is login
    assert app.login_for(other, Request, False) is None
    assert app.login_for(DONGLE, OldSupervisor, False) is None
    other.name = "Dongle-M_TEST"  # same name: impossible to tell which one is meant
    assert app.login_for(DONGLE, Request, False) is None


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

    def __init__(self, password=""):
        self.password = password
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
            body=gzip.compress(CONSOLE.encode()),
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

    def __init__(self, tmp_path, dongles, logins=None):
        self.tmp_path, self.dongles, self.logins = tmp_path, dongles, logins or {}
        self.commands, self.ha_clients = [], []
        self.headers = {
            "X-Ingress-Path": INGRESS,
            "X-Remote-User-Groups": "system-admin",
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
        await until(lambda: any(d.ip == ip for d in self.app.registry.usable()))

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
        self.app = panel.Panel(panel.Options(port=self.port, logins=self.logins), out)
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

    async def load(self, path="/"):
        """Load the console and return its WebSocket path, as the browser sees it."""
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
            base = f"/d/{house.app.registry.usable()[0].id}/"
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
            assert "Usa qui" in page and base + "?take=1" in page

            # "Use here": the first window is told, not just disconnected.
            path = await house.load(base + "?take=1")
            three = await house.open(path)
            await first(three)
            await reader
            assert got_one == [{"panel": "elsewhere"}]

            # The right to take over is valid once: the first window can take it back,
            # and the third does not steal it again when it reconnects.
            reader = asyncio.create_task(keep_reading(three, []))
            four = await house.open(await house.load(base + "?take=1"))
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
            base = f"/d/{house.app.registry.usable()[0].id}/"
            stale = await house.load(base + "?take=1")  # asked before the update began
            ws = await house.open()
            await first(ws)
            await ws.send_json({"method": "Device.UploadMg24Firmware", "chunk": 1})
            assert (await read(ws))["chunk"] == 1
            house.app._takeovers[base.split("/")[2]] = stale.split("page=")[1]
            reader = asyncio.create_task(asyncio.wait_for(ws.receive(), 20))
            assert await read(await house.open(stale)) == {"panel": "elsewhere"}
            async with house.browser.get(
                house.front + base + "?take=1", allow_redirects=False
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
            path = await house.load(f"/d/{house.app.registry.usable()[0].id}/?take=1")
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
            _, page = await house.get(f"/d/{house.app.registry.usable()[0].id}/full")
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


@needs_nginx
def test_several_dongles_and_offline(tmp_path):
    first_one, second = FakeDongle(PASSWORD), FakeDongle(PASSWORD)
    logins = {"dongle-m_test": relay.AutoLogin(PASSWORD)}

    async def scenario():
        dongles = {"127.0.0.1": first_one, "127.0.0.2": second}
        async with House(tmp_path, dongles, logins) as house:
            await house.announce()
            await house.announce("SONOFF Dongle-MP10_AB", "127.0.0.2", "S2")
            _, page = await house.get("/")
            assert "Quale antenna" in page and "Dongle-MP10_AB" in page
            assert page.count("raggiungibile") == 2
            ids = {d.name: d.id for d in house.app.registry.usable()}
            # The password reaches only the dongle it was written for.
            one = await house.open(await house.load(f"/d/{ids['Dongle-M_TEST']}/"))
            assert (await first(one))["passwordRequired"] is False
            two = await house.open(await house.load(f"/d/{ids['Dongle-MP10_AB']}/"))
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
            # Dongle off: a page that waits for it.
            dongle = house.app.registry.find(ids["Dongle-M_TEST"])
            assert json.loads((await house.get(f"/d/{dongle.id}/status"))[1])["ready"] is True
            dongle.ip = "127.0.0.3"
            _, page = await house.get(f"/d/{dongle.id}/")
            assert "non risponde" in page and "setInterval" in page
            assert json.loads((await house.get(f"/d/{dongle.id}/status"))[1])["ready"] is False

    asyncio.run(scenario())
