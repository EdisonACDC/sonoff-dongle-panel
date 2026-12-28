"""Tests with a fake dongle and a fake Home Assistant. No real device is contacted.

Run: pip install aiohttp pytest && pytest
The end-to-end test needs nginx (in PATH, or its path in the NGINX variable).
"""

import asyncio
import gzip
import json
import logging
import os
import shutil
import socket
import sys
from pathlib import Path

import aiohttp
import pytest
from aiohttp import web

sys.path.insert(0, str(Path(__file__).parents[1] / "sonoff_dongle_panel" / "app"))
import panel  # noqa: E402

INGRESS = "/api/hassio_ingress/Test_Token-1"
TOKEN = "fake-supervisor-token"
CONSOLE = (
    "<!doctype html><title>Dongle-M</title><script>"
    "const u=`${p}${window.location.host}/api/ws`;"
    "const h=window.location.hostname.toLocaleLowerCase();"
    "a.click(),URL.revokeObjectURL(d.href);b(),URL.revokeObjectURL(n)</script>"
)
NGINX = os.environ.get("NGINX") or shutil.which("nginx")


def service(name="SONOFF Dongle-M_TEST", ips=("192.168.1.10",), serial="S1"):
    return {
        "name": f"{name}._zigbee-coordinator._tcp.local.",
        "type": "_zigbee-coordinator._tcp.local.",
        "port": 6638,
        "properties": {"serial_number": serial},
        "ip_addresses": list(ips),
    }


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
    ],
)
def test_bad_options(tmp_path, raw):
    path = tmp_path / "options.json"
    path.write_text(json.dumps(raw))
    with pytest.raises(ValueError):
        panel.load_options(path)


def test_good_options(tmp_path):
    path = tmp_path / "options.json"
    path.write_text(json.dumps({"host": "dongle-m.local", "port": 80}))
    assert panel.load_options(path).host == "dongle-m.local"
    assert panel.load_options(tmp_path / "missing") == panel.Options()


def test_usable_ip():
    assert panel.usable_ip("192.168.1.10") == "192.168.1.10"
    for bad in ("127.0.0.1", "172.30.32.2", "169.254.1.1", "fe80::1", "8.8.8.8", "x"):
        assert panel.usable_ip(bad) is None


def test_registry():
    async def check():
        reg = panel.Registry()
        reg.handle_event({"add": [service("SLZB-MR3"), service("tube_zb", serial="x")]})
        assert not reg.unverified()
        reg.handle_event({"add": [service(ips=("fe80::1", "192.168.1.10"))]})
        reg.handle_event({"add": [service("SONOFF Dongle-MP10_AB", ("192.168.1.11",), "S2")]})
        assert [(d.model, d.ip) for d in reg.unverified()] == [
            ("Dongle-M", "192.168.1.10"),
            ("Dongle-MP10", "192.168.1.11"),
        ]
        assert not reg.usable()
        for dongle in reg.unverified():
            dongle.verified = True
        assert len(reg.usable()) == 2
        # Gone from the network: the other one is used.
        reg.handle_event({"remove": [{"name": service("SONOFF Dongle-MP10_AB")["name"]}]})
        assert [d.ip for d in reg.usable()] == ["192.168.1.10"]
        # New address: verified again before use.
        reg.handle_event({"add": [service(ips=("192.168.1.99",))]})
        assert [d.ip for d in reg.unverified()] == ["192.168.1.99"]

    asyncio.run(check())


def test_adapt_console():
    page = panel.adapt_console(CONSOLE, INGRESS, "192.168.1.10")
    assert "${window.location.host}" + INGRESS + "/api/ws`" in page
    assert 'const h="192.168.1.10";' in page
    assert "setTimeout(()=>URL.revokeObjectURL(d.href),30000)" in page
    assert "setTimeout(()=>URL.revokeObjectURL(n),30000)" in page
    with pytest.raises(panel.UnsupportedConsole):
        panel.adapt_console("<title>Dongle-M</title>", INGRESS, "192.168.1.10")


def test_nginx_refuses_unsafe_targets():
    for target in (("192.168.1.10", 6638), ("127.0.0.1", 80), ("172.30.32.2", 80)):
        with pytest.raises(ValueError):
            panel.nginx_config(target)
    config = panel.nginx_config(("192.168.1.10", 80))
    assert "allow 172.30.32.2;" in config and "deny all;" in config


@pytest.mark.skipif(not NGINX, reason="nginx not available")
def test_reload_right_after_start(tmp_path):
    async def check():
        nginx = panel.Nginx(NGINX, tmp_path, listen=f"127.0.0.1:{free_port()}")
        await nginx.start()
        await nginx.set_target(("192.168.1.10", 80))
        assert nginx.process.returncode is None
        nginx.process.terminate()
        await nginx.process.wait()

    asyncio.run(check())


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


async def until(condition, seconds=20):
    for _ in range(seconds * 10):
        if condition():
            return
        await asyncio.sleep(0.1)
    raise AssertionError("timeout")


@pytest.mark.skipif(not NGINX, reason="nginx not available")
def test_end_to_end(tmp_path, monkeypatch, caplog):
    caplog.set_level(logging.INFO)
    # The fakes live on loopback, which the app rightly refuses in production.
    monkeypatch.setattr(panel, "usable_ip", lambda ip, **_: ip if ip[0].isdigit() else None)
    monkeypatch.setattr(panel, "RETRY_SECONDS", 1)
    seen, commands, ha_clients = [], [], []

    async def fake_console(request):
        seen.append((request.method, request.path, dict(request.headers)))
        # The real dongle always answers with gzip.
        return web.Response(
            body=gzip.compress(CONSOLE.encode()),
            headers={"Content-Type": "text/html", "Content-Encoding": "gzip"},
        )

    async def fake_console_ws(request):
        seen.append((request.method, request.path, dict(request.headers)))
        ws = web.WebSocketResponse(max_msg_size=0)
        await ws.prepare(request)
        async for msg in ws:
            await ws.send_str(msg.data)
        return ws

    async def fake_ha(request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        await ws.send_json({"type": "auth_required"})
        commands.append(await ws.receive_json())
        await ws.send_json({"type": "auth_ok"})
        commands.append(await ws.receive_json())
        await ws.send_json({"id": 1, "type": "result", "success": True, "result": None})
        await ws.send_json({"id": 1, "type": "event", "event": {"add": [service(ips=["127.0.0.1"])]}})
        ha_clients.append(ws)
        async for msg in ws:
            commands.append(msg.data)
        return ws

    async def serve(app, ip, port):
        runner = web.AppRunner(app, shutdown_timeout=0.1)
        await runner.setup()
        await web.TCPSite(runner, ip, port).start()
        return runner

    async def scenario():
        dongle_port, ha_port, page_port, front_port = (free_port() for _ in range(4))
        dongle_runners = []
        for ip in ("127.0.0.1", "127.0.0.2"):  # .2 = same dongle after an IP change
            app = web.Application()
            app.router.add_get("/", fake_console)
            app.router.add_get("/api/ws", fake_console_ws)
            dongle_runners.append(await serve(app, ip, dongle_port))
        ha_app = web.Application()
        ha_app.router.add_get("/ws", fake_ha)
        ha_runner = await serve(ha_app, "127.0.0.1", ha_port)

        nginx = panel.Nginx(
            NGINX, tmp_path, allow="127.0.0.1", listen=f"127.0.0.1:{front_port}", page_port=page_port
        )
        front = f"http://127.0.0.1:{front_port}"
        # What the Supervisor would send, including data that must not leak.
        headers = {
            "X-Ingress-Path": INGRESS,
            "Cookie": "ingress_session=secret-cookie",
            "Authorization": "Bearer secret-auth",
            "X-Remote-User-Name": "secret-user",
            "X-Forwarded-Host": "secret.ui.nabu.casa",
            "Origin": "https://secret.ui.nabu.casa",
        }
        async with aiohttp.ClientSession() as ha, aiohttp.ClientSession() as out, aiohttp.ClientSession(
            headers=headers
        ) as browser:
            app_panel = panel.Panel(panel.Options(port=dongle_port), out, nginx)
            page_app = web.Application()
            page_app.router.add_get("/", app_panel.handle_page)
            page_runner = await serve(page_app, "127.0.0.1", page_port)
            await nginx.start()

            # No dongle yet: message page, relay closed.
            async with browser.get(front + "/") as r:
                assert r.status == 200 and "Sto cercando" in await r.text()
            with pytest.raises(aiohttp.WSServerHandshakeError):
                await browser.ws_connect(front + "/api/ws")

            tasks = [
                asyncio.create_task(
                    panel.follow_discovery(ha, f"ws://127.0.0.1:{ha_port}/ws", TOKEN, app_panel.registry)
                ),
                asyncio.create_task(app_panel.track_target()),
            ]
            await until(lambda: nginx._target == ("127.0.0.1", dongle_port))
            await asyncio.sleep(1)

            async with browser.get(front + "/") as r:
                page = await r.text()
                assert INGRESS + "/api/ws" in page
                assert r.headers["Referrer-Policy"] == "no-referrer"
                assert TOKEN not in page + str(r.headers)
            async with browser.get(front + "/", headers={"X-Ingress-Path": '/x"><script>'}) as r:
                assert r.status == 400
            async with browser.post(front + "/", data="x") as r:
                assert r.status == 403
            async with browser.get(front + "/other") as r:
                assert r.status == 404
            async with browser.get(front + "/api/ws") as r:
                assert r.status == 400  # not a WebSocket

            old_ws = await browser.ws_connect(front + "/api/ws", max_msg_size=0)
            for size in (10, 10_240, 1_000_000):
                await old_ws.send_str("x" * size)
                assert len(await old_ws.receive_str(timeout=10)) == size

            # The dongle gets a new address: followed without cutting open consoles.
            await ha_clients[0].send_json(
                {"id": 1, "type": "event", "event": {"add": [service(ips=["127.0.0.2"])]}}
            )
            await until(lambda: nginx._target == ("127.0.0.2", dongle_port))
            await asyncio.sleep(1)
            await old_ws.send_str("still open")
            assert await old_ws.receive_str(timeout=10) == "still open"
            async with browser.get(front + "/") as r:
                assert '"127.0.0.2"' in await r.text()
            async with browser.ws_connect(front + "/api/ws") as new_ws:
                await new_ws.send_str("new")
                assert await new_ws.receive_str(timeout=10) == "new"
            await old_ws.close()

            # Dongle off.
            await dongle_runners[1].cleanup()
            async with browser.get(front + "/") as r:
                assert "non risponde" in await r.text()

            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            nginx.process.terminate()
            await nginx.process.wait()
            await page_runner.cleanup()
        await dongle_runners[0].cleanup()
        await ha_runner.cleanup()

    asyncio.run(scenario())

    # Home Assistant received the login and one single command.
    assert commands == [
        {"type": "auth", "access_token": TOKEN},
        {"id": 1, "type": "zeroconf/subscribe_discovery"},
    ]
    # The dongle received only the two known GETs, without any private data.
    assert {(method, path) for method, path, _ in seen} == {("GET", "/"), ("GET", "/api/ws")}
    text = json.dumps([h for *_, h in seen])
    assert "secret" not in text and TOKEN not in text and "ingress" not in text.lower()
    assert TOKEN not in caplog.text and "secret" not in caplog.text
