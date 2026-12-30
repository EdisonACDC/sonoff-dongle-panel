"""The radio analysis on simulated Home Assistants. No real device or Supervisor is contacted."""

import ast
import asyncio
import contextlib
import json
import logging
import re
from datetime import datetime, timedelta
from pathlib import Path

import aiohttp
import pytest
import yaml
from aiohttp import web
from test_panel import (  # noqa: F401
    INGRESS, ROOT, TOKEN, free_port, loopback, needs_nginx, serve, service, until,
)

import analysis
import pages
import panel
import radio
import radio_page
import supervisor

APP = ROOT / "app"
ADMIN = {"X-Ingress-Path": INGRESS, "X-Remote-User-Groups": "system-admin", "Accept-Language": "it"}
WRITE = {**ADMIN, "X-Panel-Radio": "1", "Sec-Fetch-Site": "same-origin"}
SECRETS = ("network-key-secret", "mqtt-password-secret", "aa:bb:cc", TOKEN)
Z2M = {"slug": "45df7312_zigbee2mqtt", "name": "Zigbee2MQTT", "version": "2.7.0", "state": "started"}
DAY = datetime(2026, 12, 30, 10)


def ap(ssid="Casa", channel=1, signal=80, mac="aa:bb:cc:00:00:01"):
    return {"mode": "infrastructure", "ssid": ssid, "mac": mac,
            "frequency": radio.wifi_mhz(channel), "signal": signal}


def device(number, name):
    return {"ieee_address": f"0x{number:016x}", "friendly_name": name, "type": "EndDevice",
            "network_address": 4096 + number}


DEVICES = [{**device(0, "Coordinator"), "type": "Coordinator", "network_address": 0},
           *(device(n, f"Luce {n}") for n in range(1, 8))]


def bridge(base="zigbee2mqtt", channel=11, chip="ZStack3x0", port="tcp://192.168.1.12:6638", rates=None):
    info = {
        "version": "2.7.0", "log_level": "info", "network": {"channel": channel, "pan_id": 1},
        "coordinator": {"type": chip, "ieee_address": "0x0", "meta": {"revision": 20240710}},
        "config": {"serial": {"port": port}, "mqtt": {"password": SECRETS[1]},
                   "advanced": {"network_key": SECRETS[0]}},
    }
    topics = {"info": info, "state": {"state": "online"}, "devices": DEVICES}
    if rates:
        topics["health"] = {"process": {"uptime_sec": 9000}, "devices": {
            f"0x{n:016x}": {"messages": 1, "messages_per_sec": r} for n, r in rates.items()}}
    return {f"{base}/bridge/{k}": json.dumps(v) for k, v in topics.items()}


def zha(channel=15, log=()):
    return {
        "zha/network/settings": {
            "radio_type": "ezsp", "device": {"path": "/dev/serial/by-id/usb-SECRET"},
            "settings": {"network_info": {"channel": channel, "network_key": {"key": SECRETS[0]}},
                         "node_info": {"version": "7.4.4"}},
        },
        "zha/devices": [{"ieee": "00:11:22:33:44:55:66:77", "nwk": 0x1A2B, "name": "Presa",
                         "user_given_name": "Presa cucina", "device_type": "Router"}],
        "system_log/list": list(log),
    }


def line(text, level="error", minutes=0):
    return f"[{DAY + timedelta(minutes=minutes):%Y-%m-%d %H:%M:%S}] \x1b[31m{level}\x1b[39m: \t{text}"


def failed(name, status="NWK_NO_ROUTE", minutes=0):
    return line(f"z2m: Publish 'set' 'state' to '{name}' failed: 'ZCL command 0x1/1 genOnOff.on({{}}, "
                f"{{\"timeout\":10000}}) failed (Data request failed with error: '{status}' (0xcd))'",
                minutes=minutes)


class Instance:
    """A Home Assistant with its Supervisor. Everything asked is written down."""

    def __init__(self, cards=("wlp1s0",), points=(), apps=(Z2M,), logs="", topics=None, zha=None,
                 mqtt=True, deny=(), broken=(), dongles=()):
        self.cards, self.apps, self.logs = cards, apps, logs
        self.points = points if callable(points) else lambda _: list(points)
        self.topics, self.zha, self.mqtt = topics or {}, zha or {}, mqtt
        self.deny, self.broken, self.dongles = deny, broken, dongles
        self.calls, self.commands, self.scans = [], [], 0

    async def http(self, request):
        assert request.headers["Authorization"] == f"Bearer {TOKEN}"
        path = request.path
        self.calls.append((request.method, path))
        if any(re.search(p, path) for p in self.deny):
            return web.json_response({"result": "error"}, status=403)
        if any(re.search(p, path) for p in self.broken):
            return web.json_response({"result": "error", "message": "x"}, status=400)
        if path == "/network/info":
            data = {"interfaces": [
                {"interface": "enp2s0", "type": "ethernet"},
                *({"interface": c, "type": "wireless", "enabled": False} for c in self.cards)]}
        elif path.endswith("/accesspoints"):
            self.scans += 1
            data = {"accesspoints": self.points(self.scans)}
        elif path == "/addons":
            data = {"addons": [{**a, "options": {"password": SECRETS[1]}} for a in self.apps]}
        elif path.endswith("/logs"):
            assert request.query == {"lines": str(supervisor.LOG_LINES)}
            return web.Response(text=self.logs, content_type="text/plain")
        else:
            return web.Response(status=404)
        return web.json_response({"result": "ok", "data": data})

    async def home(self, request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        await ws.send_json({"type": "auth_required"})
        assert (await ws.receive_json())["access_token"] == TOKEN
        await ws.send_json({"type": "auth_ok"})
        async for message in ws:
            command = message.json()
            self.commands.append(command)
            number, kind = command["id"], command["type"]
            known = self.mqtt if kind == "mqtt/subscribe" else (
                kind in self.zha or kind == "system_log/list")
            if not known:
                await ws.send_json({"id": number, "type": "result", "success": False,
                                    "error": {"code": "unknown_command"}})
                continue
            await ws.send_json({"id": number, "type": "result", "success": True,
                                "result": self.zha.get(kind, [] if kind == "system_log/list" else None)})
            if kind == "mqtt/subscribe":
                pattern = command["topic"].replace("+", "[^/]+")
                for topic, payload in self.topics.items():
                    if re.fullmatch(pattern, topic):
                        await ws.send_json({"id": number, "type": "event", "event": {
                            "topic": topic, "payload": payload, "qos": 0, "retain": True}})
        return ws


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    monkeypatch.setattr(analysis, "PAUSE_SECONDS", 0)
    monkeypatch.setattr(supervisor, "QUIET_SECONDS", 0.1)


@contextlib.asynccontextmanager
async def running(instance):
    """The real app (without nginx) on a simulated instance."""
    fake = web.Application()
    fake.router.add_get("/core/websocket", instance.home)
    fake.router.add_route("*", "/{path:.*}", instance.http)
    port, front = free_port(), free_port()
    fake_runner = await serve(fake, "127.0.0.1", port)
    async with aiohttp.ClientSession() as session:
        reader = supervisor.Reader(session, TOKEN, f"http://127.0.0.1:{port}",
                                   f"ws://127.0.0.1:{port}/core/websocket")

        class Keeper:
            key = None

            def close(self):
                pass

        app = panel.Panel(panel.Options(), session, Keeper(), reader)
        app.registry.handle_event({"add": list(instance.dongles)})
        runner = await serve(app.application(), "127.0.0.1", front)
        try:
            yield app, session, f"http://127.0.0.1:{front}"
        finally:
            await runner.cleanup()
            await fake_runner.cleanup()


def analyse(instance, manual=None):
    """Run the complete analysis and return what the page receives."""

    async def scenario():
        async with running(instance) as (app, session, url):
            async with session.post(url + "/radio/start", headers=WRITE) as answer:
                assert answer.status == 200 and (await answer.json())["step"]
            await until(lambda: not app.analysis._step, 20)
            if manual:
                body = manual(app.analysis.view())
                async with session.post(url + "/radio/manual", headers=WRITE, json=body) as answer:
                    assert answer.status == 200
            async with session.get(url + "/radio/data", headers=ADMIN) as answer:
                text = await answer.text()
            # The rest of the app always works.
            async with session.get(url + "/", headers=ADMIN) as answer:
                assert answer.status == 200
            for secret in SECRETS:
                assert secret not in text
            return json.loads(text)

    return asyncio.run(scenario())


def can(view):
    return {c["id"]: c["why"] if not c["ok"] else "ok" for c in view["can"]}


# --------------------------------------------------------------- limits of the permission


def test_only_these_calls_exist():
    assert supervisor.METHOD == "GET"
    assert supervisor.CALLS == {
        "network": "/network/info",
        "accesspoints": "/network/interface/{name}/accesspoints",
        "addons": "/addons",
        "logs": "/addons/{name}/logs",
    }
    assert supervisor.COMMANDS == {"mqtt/subscribe", "zha/network/settings", "zha/devices",
                                   "system_log/list"}
    assert all(re.fullmatch(r"\+(/\+)?/bridge/(info|state|devices|health)", t) for t in supervisor.TOPICS)


def test_everything_else_is_blocked():
    class Session:
        def request(self, *_, **__):
            raise AssertionError("a request left")

    reader = supervisor.Reader(Session(), TOKEN)
    reader._names = {"accesspoints": {"wlan0", "../../addons/x/stop"}, "logs": {"a_zigbee2mqtt"}}

    async def check():
        for call, name in (
            ("stop", ""), ("/addons/x/stop", ""), ("backups", ""), ("network", "x"), ("addons", "x"),
            ("accesspoints", ""), ("accesspoints", "wlan1"), ("accesspoints", "../../addons/x/stop"),
            ("logs", "core_ssh"), ("logs", "a_zigbee2mqtt/../../../host/reboot"), ("logs", "self"),
        ):
            with pytest.raises(supervisor.NotAllowed):
                await reader._get(call, name)
        with pytest.raises(supervisor.NotAllowed):
            await reader.log("core_ssh", print)
        with pytest.raises(supervisor.NotAllowed):
            await reader.scan("eth0")

    asyncio.run(check())
    for command, data in (("call_service", {}), ("mqtt/publish", {}), ("supervisor/api", {}),
                          ("mqtt/subscribe", {}), ("mqtt/subscribe", {"topic": "#"}),
                          ("zha/devices", {"topic": "+/bridge/info"}), ("zha/devices", {"ieee": "x"})):
        with pytest.raises(supervisor.NotAllowed):
            reader._command(1, command, **data)


def test_logs_only_of_zigbee2mqtt():
    # Other apps are in the list of the Supervisor, but their logs cannot be read.
    async def scenario():
        others = [{**Z2M, "slug": s} for s in ("core_ssh", "x_zigbee2mqtt_proxy", "core_mosquitto")]
        instance = Instance(apps=(Z2M, *others))
        async with running(instance) as (app, _, __):
            reader = app.analysis._reader
            assert len(await reader.apps()) == 4
            await reader.log(Z2M["slug"], str)
            for other in others:
                with pytest.raises(supervisor.NotAllowed):
                    await reader.log(other["slug"], str)
            assert [p for _, p in instance.calls if p.endswith("/logs")] == [f"/addons/{Z2M['slug']}/logs"]

    asyncio.run(scenario())


def test_one_module_talks_to_the_supervisor():
    for path in APP.glob("*.py"):
        text = path.read_text("utf-8")
        if path.name != "supervisor.py":
            assert "http://supervisor" not in text, path
        # The only other address is Home Assistant's own, for the discovery of the dongles.
        assert set(re.findall(r"ws://supervisor[^\"]*", text)) <= {"ws://supervisor/core/websocket"}
    # In that module, one place sends requests and it always uses METHOD.
    calls = [n for n in ast.walk(ast.parse((APP / "supervisor.py").read_text("utf-8")))
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
             and ast.unparse(n.func.value) == "self._session"]
    assert sorted(c.func.attr for c in calls) == ["request", "ws_connect"]
    request = next(c for c in calls if c.func.attr == "request")
    assert ast.unparse(request.args[0]) == "METHOD"


def test_no_more_privileges():
    config = yaml.safe_load((ROOT / "config.yaml").read_text("utf-8"))
    assert config["hassio_api"] is True and config["hassio_role"] == "manager"
    for key in ("full_access", "docker_api", "host_network", "host_dbus", "privileged", "apparmor",
                "devices", "host_pid", "auth_api", "ports"):
        assert key not in config


def test_requests_really_sent(caplog):
    instance = Instance(points=[ap()], topics=bridge(), logs=failed("Luce 1"),
                        apps=(Z2M, {**Z2M, "slug": "core_ssh"}, {**Z2M, "slug": "x_zigbee2mqtt_proxy"}))
    analyse(instance)
    assert set(instance.calls) == {
        ("GET", "/network/info"), ("GET", "/network/interface/wlp1s0/accesspoints"),
        ("GET", "/addons"), ("GET", "/addons/45df7312_zigbee2mqtt/logs"),
    }
    assert instance.scans == 5
    assert {c["type"] for c in instance.commands} == supervisor.COMMANDS
    assert {c["topic"] for c in instance.commands if "topic" in c} == set(supervisor.TOPICS)
    for secret in (*SECRETS, "Casa", "Luce 1"):
        assert secret not in caplog.text


def test_only_administrators_and_no_free_values():
    async def scenario():
        instance = Instance()
        async with running(instance) as (app, session, url):
            async def status(method, path, headers, **more):
                async with session.request(method, url + path, headers=headers, **more) as answer:
                    return answer.status

            user = {**WRITE, "X-Remote-User-Groups": "system-users"}
            nobody = {k: v for k, v in WRITE.items() if k != "X-Remote-User-Groups"}
            for headers in (user, nobody):
                assert await status("GET", "/radio", headers) == 403
                assert await status("GET", "/radio/data", headers) == 403
                assert await status("POST", "/radio/start", headers) == 403
                assert await status("POST", "/radio/manual", headers, json={}) == 403
            assert not instance.calls
            assert await status("GET", "/radio", ADMIN) == 200
            assert await status("POST", "/radio/start", ADMIN) == 403  # without our header
            assert await status("POST", "/radio/start", {**WRITE, "Sec-Fetch-Site": "cross-site"}) == 403
            await until(lambda: not app.analysis._step)
            name = app.analysis.view()["radios"][0]["id"]
            for body in ({}, [], {"channels": {}, "networks": [{"channel": 0, "width": 20}]},
                         {"channels": {"/addons": 15}, "networks": []}, {"channels": {name: 27}, "networks": []},
                         {"channels": {name: "15"}, "networks": []}, {"channels": {name: True}, "networks": []},
                         {"channels": {}, "networks": [{"channel": 1, "width": 80}]},
                         {"channels": {}, "networks": [{"channel": 1, "width": 20}] * 31}):
                assert await status("POST", "/radio/manual", WRITE, json=body) == 400
            # Anything in the address or in the body of a start is ignored.
            instance.calls.clear()
            await status("POST", "/radio/start?path=/addons/x/stop", WRITE, data="/host/reboot")
            await until(lambda: not app.analysis._step)
            assert not any("stop" in p or "reboot" in p for _, p in instance.calls)

    asyncio.run(scenario())


@needs_nginx
def test_through_nginx(tmp_path):
    async def scenario():
        async with running(Instance(points=[ap()], topics=bridge())) as (app, session, url):
            front = free_port()
            nginx = await panel.start_nginx(
                panel_nginx(), tmp_path / "run", allow="127.0.0.1", listen=f"127.0.0.1:{front}",
                page_port=int(url.rsplit(":", 1)[1]))
            url = f"http://127.0.0.1:{front}"
            try:
                await until(lambda: True)
                for _ in range(100):
                    with contextlib.suppress(aiohttp.ClientError):
                        async with session.get(url + "/radio", headers=ADMIN) as answer:
                            assert answer.status == 200
                            break
                    await asyncio.sleep(0.05)
                async with session.post(url + "/radio/start", headers=WRITE) as answer:
                    assert answer.status == 200
                async with session.get(url + "/radio/start", headers=ADMIN) as answer:
                    assert answer.status == 403
                async with session.post(url + "/radio/data", headers=WRITE) as answer:
                    assert answer.status == 403
                body = {"channels": {}, "networks": [{"channel": 6, "width": 20}]}
                async with session.post(url + "/radio/manual", headers=WRITE, json=body) as answer:
                    assert answer.status == 200
            finally:
                nginx.terminate()
                await nginx.wait()

    asyncio.run(scenario())


def panel_nginx():
    import test_panel
    return test_panel.NGINX


# ------------------------------------------------------------------- simulated instances


def test_zigbee2mqtt_with_wifi():
    logs = "\n".join([line("z2m: start", "info"),
                      *(failed(f"Luce {1 + n % 4}", "MAC_CHANNEL_ACCESS_FAILURE", n) for n in range(40)),
                      line("z2m: end", "info", 120)])
    rates = {n: 0.01 for n in range(1, 7)} | {7: 0.5, 0: 9}
    view = analyse(Instance(
        points=[ap(), ap("Ospiti", 11, 40, "aa:bb:cc:00:00:02"), ap("5G", 1) | {"frequency": 5180}],
        topics=bridge(rates=rates), logs=logs, dongles=[service("SLZB-06", ("192.168.1.12",), "S1")]))
    assert can(view) == {"antennas": "ok", "network": "ok", "channel": "ok", "wifi": "ok",
                         "errors": "ok", "talk": "ok", "scan": "version2"}
    one, = view["radios"]
    assert (one["channel"], one["chip"], one["family"], one["firmware"]) == (11, "ZStack3x0", "ti", "20240710")
    assert one["experimental"] and one["antenna"] == view["antennas"][0]["id"]
    assert view["antennas"][0]["system"] == "Zigbee2MQTT"
    assert [n["name"] for n in view["wifi"]["networks"]] == ["Casa", "Ospiti"]
    assert one["suspect"] == {"index": 0, "signal": 80, "sure": True}
    assert one["errors"]["kinds"] == {"channel": 40} and len(one["errors"]["hours"]) == 3
    assert [d["name"] for d in one["talk"]["devices"] if d["much"]] == ["Luce 7"]
    assert one["talk_from"] == "health"
    causes = {c["cause"]: c["level"] for c in one["diagnosis"]["causes"]}
    assert causes == {"wifi": "probable", "traffic": "unknown"}
    advice = [a[0] for a in one["diagnosis"]["advice"]]
    assert advice == ["a_width", "a_wifi", "a_position", "a_zigbee", "a_traffic"]
    assert dict(a for a in one["diagnosis"]["advice"] if len(a) == 2)["a_zigbee"] in (15, 20, 25)


def test_without_wifi_card_and_by_hand():
    def manual(view):
        return {"channels": {}, "networks": [{"channel": 1, "width": 20}, {"channel": 6, "width": 40}]}

    view = analyse(Instance(cards=(), topics=bridge()), manual)
    assert can(view)["wifi"] == "no_card" and view["wifi"]["source"] == "manual"
    rows = {r["channel"]: r for r in view["wifi"]["channels"]}
    assert (rows[11]["sure"], rows[17]["sure"], rows[26]["sure"]) == (1, 1, 0)
    # The strength is not known: no suspicion and no advice on the channel.
    assert view["radios"][0]["suspect"] is None and not view["radios"][0]["diagnosis"]["advice"]


def test_zha():
    text = "[0x1A2B:1:0x0006]: Failed to send request: TXStatus.NWK_NO_ROUTE"
    log = [{"name": "homeassistant.components.zha.helpers", "message": [text], "level": "WARNING",
            "timestamp": 1798620000.0, "first_occurred": 1798610000.0, "count": 12},
           {"name": "homeassistant.components.mqtt", "message": ["timeout"], "level": "ERROR",
            "timestamp": 1, "first_occurred": 1, "count": 99}]
    view = analyse(Instance(points=[ap(channel=11, signal=20)], apps=(), mqtt=False, zha=zha(log=log)))
    one, = view["radios"]
    assert (one["system"], one["channel"], one["family"], one["connection"]) == ("ZHA", 15, "silabs", "usb")
    assert one["errors"]["kinds"] == {"no_route": 12} and not one["errors"]["hours"]
    assert one["errors"]["devices"][0]["name"] == "Presa cucina"
    assert one["talk_why"] == "zha" and can(view)["errors"] == "ok"
    assert ["n_clean_errors"] in one["diagnosis"]["notes"]


def test_both_and_two_zigbee2mqtt():
    topics = bridge() | bridge("casa/secondo", 20, "EmberZNet", "/dev/ttyUSB0")
    logs = "\n".join([line("z2m:mqtt: MQTT publish: topic 'casa/secondo/Luce 1', payload '{}'", "info"),
                      failed("Luce 1")])
    view = analyse(Instance(topics=topics, zha=zha(), logs=logs))
    assert [(r["system"], r["name"], r["channel"]) for r in view["radios"]] == [
        ("Zigbee2MQTT", "casa/secondo", 20), ("Zigbee2MQTT", "zigbee2mqtt", 11), ("ZHA", "", 15)]
    # The log is given only to the network it belongs to.
    assert view["radios"][0]["errors"]["total"] == 1
    assert view["radios"][1]["errors"] is None and view["radios"][1]["why"] == "which_log"


def test_nobody_uses_the_radio():
    view = analyse(Instance(apps=(), mqtt=False, points=[ap()]),
                   lambda v: {"channels": {v["radios"][0]["id"]: 11}, "networks": []})
    assert can(view)["network"] == "no_mqtt" and can(view)["antennas"] == "no_antenna"
    one, = view["radios"]
    assert one["ask_channel"] and one["channel"] == 11 and one["suspect"]["signal"] == 80
    assert one["errors"] is None and one["diagnosis"]["causes"][0]["level"] == "unknown"


def test_app_without_mqtt_asks_the_channel():
    view = analyse(Instance(mqtt=False, logs=failed("Luce 1")))
    one, = view["radios"]
    assert one["ask_channel"] and one["errors"]["devices"][0]["name"] == "Luce 1"
    assert can(view)["channel"] == "write_channel"


@pytest.mark.parametrize("count", [0, 1, 3])
def test_dongles_and_unknown_chip(count):
    names = ("SONOFF Dongle-M_A", "SLZB-06", "SLZB-MR3")
    dongles = [service(n, (f"192.168.1.{10 + i}",), f"S{i}") for i, n in enumerate(names[:count])]
    view = analyse(Instance(topics=bridge(chip="Nuovo", port="tcp://slzb-06.local:6638"), dongles=dongles))
    assert len(view["antennas"]) == count
    assert view["radios"][0]["family"] == "" and view["radios"][0]["experimental"]
    assert [a["model"] for a in view["antennas"] if a["system"]] == (["SLZB-06"] if count > 1 else [])


def test_dongles_are_never_contacted():
    # Also a panel with a password: the analysis does not open it at all.
    async def scenario():
        async with running(Instance(topics=bridge(), dongles=[service("SLZB-06", ("192.168.1.12",))])) as (
            app, session, _):
            used = []
            app.session = type("Never", (), {"__getattr__": lambda *_: used.append(1)})()
            app.analysis._launch(app.analysis._everything())
            await until(lambda: not app.analysis._step)
            assert not used

    asyncio.run(scenario())


@pytest.mark.parametrize("deny, lost", [
    ((r"accesspoints",), {"wifi": "denied"}),
    ((r"^/addons",), {"errors": "denied"}),
    ((r".",), {"wifi": "denied", "errors": "denied"}),
])
def test_refused_permission(deny, lost, caplog):
    view = analyse(Instance(points=[ap()], topics=bridge(), logs=failed("Luce 1"), deny=deny))
    assert view["radios"][0]["channel"] == 11 and not view["step"]
    if "wifi" in lost:
        assert view["wifi"]["why"] == "denied" and not view["wifi"]["measured"]
    if "errors" in lost:
        assert view["radios"][0]["why"] == "denied" and can(view)["errors"] == "denied"
    assert "does not allow" in caplog.text and TOKEN not in caplog.text


def test_supervisor_and_home_assistant_do_not_answer():
    instance = Instance(broken=(r".",))

    async def closed(request):
        return web.Response(status=502)

    instance.home = closed
    view = analyse(instance)
    assert can(view)["network"] == "no_answer" and can(view)["wifi"] == "no_answer"
    assert view["radios"][0]["diagnosis"]["summary"] == "s_missing"


def test_scan_fails_in_the_middle():
    def points(number):
        return [ap()] if number != 2 else "broken"

    view = analyse(Instance(points=points, topics=bridge()))
    assert view["wifi"]["networks"][0]["seen"] == 4


def test_slow_scan_stops(monkeypatch):
    monkeypatch.setattr(supervisor, "CALL_SECONDS", 0.2)
    monkeypatch.setattr(supervisor.Reader._request, "__defaults__", ("", 0.2))
    instance = Instance(topics=bridge())
    http = instance.http

    async def slow(request):
        if request.path.endswith("accesspoints"):
            instance.calls.append(("GET", request.path))
            await asyncio.sleep(1)
        return await http(request)

    instance.http = slow
    view = analyse(instance)
    assert view["wifi"]["why"] == "no_answer" and not view["step"]
    assert view["radios"][0]["channel"] == 11


@pytest.mark.parametrize("points, names", [
    ((), []),
    ((ap("", 1, 80, "aa:bb:cc:00:00:01"), ap("", 1, 60, "aa:bb:cc:00:00:02")), ["", ""]),
    ((ap("Casa", 1, 80), ap("Casa", 6, 60), ap("Casa", 1, 50, "aa:bb:cc:00:00:09")), ["Casa", "Casa"]),
    ((ap("<img src=x>\u0007", 1, 150),), ["<img src=x>"]),
])
def test_kinds_of_networks(points, names):
    view = analyse(Instance(points=points, topics=bridge()))
    assert [n["name"] for n in view["wifi"]["networks"]] == names
    assert view["wifi"]["source"] == "scan" and len(view["wifi"]["channels"]) == 16
    assert all(0 < n["signal"] <= 100 for n in view["wifi"]["networks"])
    if not points:
        assert view["radios"][0]["suspect"] is None


@pytest.mark.parametrize("machine, arch", [("x86_64", "amd64"), ("aarch64", "aarch64")])
def test_architectures(monkeypatch, machine, arch):
    monkeypatch.setattr(analysis.platform, "machine", lambda: machine)
    assert analyse(Instance(topics=bridge()))["arch"] == arch


# --------------------------------------------------------------------------------- sums


def test_frequencies_and_overlaps():
    assert (radio.zigbee_mhz(11), radio.zigbee_mhz(26)) == (2405, 2480)
    assert (radio.wifi_mhz(1), radio.wifi_mhz(13), radio.wifi_mhz(14)) == (2412, 2472, 2484)
    assert radio.wifi_channel(2437) == 6 and radio.wifi_channel(5180) is None
    assert radio.overlaps(1, 20) == ({11, 12, 13, 14}, set())
    assert radio.overlaps(6, 20) == ({16, 17, 18, 19}, set())
    assert radio.overlaps(11, 20) == ({21, 22, 23, 24}, set())
    sure, maybe = radio.overlaps(1, None)
    assert sure == {11, 12, 13, 14} and maybe == {15, 16, 17, 18}
    assert radio.overlaps(6, 40)[1] == {12, 13, 14, 15, 20, 21, 22, 23}
    assert radio.overlaps(14, None)[1] == set()


def test_channel_change_only_if_clear_and_repeated():
    def found(*values):
        return radio.networks([[ap(channel=1, signal=v)] for v in values])

    assert radio.better_channel(found(80, 80, 80, 80, 5), 11, 5) in (20, 25)
    assert radio.better_channel(found(80, 80, 80, 5, 5), 11, 5) is None
    assert radio.better_channel(found(35, 25, 25, 25, 25), 11, 5) is None
    assert radio.better_channel(found(80, 80, 80), 11, 3) is None
    assert 26 not in radio.PREFERRED


def read(*lines, devices=DEVICES):
    items = [{"ieee": d["ieee_address"], "name": d["friendly_name"], "address": d["network_address"],
              "coordinator": d["type"] == "Coordinator"} for d in devices]
    reader = radio.LogReader(radio.Devices(items), "zigbee2mqtt")
    for text in lines:
        reader.feed(text)
    return reader


@pytest.mark.parametrize("text, kind, name", [
    (failed("Luce 1"), "no_route", "Luce 1"),
    (failed("Luce 1/left", "BUFFER_FULL"), "buffer", "Luce 1"),
    (failed("Luce dell'ingresso", "MAC_NO_ACK"), "no_ack", "Luce dell'ingresso"),
    (failed("Luce 2", "TIMEOUT"), "timeout", "Luce 2"),
    (line("z2m: Failed to ping 'Luce 3' (attempt 1/2, x failed (Timeout - 1 - 2))", "warning"), "timeout", "Luce 3"),
    (line('zh:ember:ezsp: Received network/route error ROUTE_ERROR_NO_ROUTE_AVAILABLE for "4100".', "info"),
     "no_route", "Luce 4"),
    (line("zh: 0x0000000000000005 delivery failed"), "no_ack", "Luce 5"),
    ("Zigbee2MQTT:error 2026-12-30 10:00:00: Publish 'set' 'x' to 'Luce 1' failed: 'timeout'", "timeout", "Luce 1"),
    (json.dumps({"level": "error", "timestamp": "2026-12-30 10:00:00",
                 "message": "z2m: Publish 'set' 'x' to 'Luce 1' failed: 'BUFFER_FULL'"}), "buffer", "Luce 1"),
])
def test_log_formats(text, kind, name):
    result = read(text).result()
    assert result["kinds"] == {kind: 1} and result["devices"][0]["name"] == name
    assert result["first"] == "2026-12-30T10:00:00"


def test_what_is_not_an_error():
    reader = read(
        line("z2m:mqtt: MQTT publish: topic 'zigbee2mqtt/Luce 1', payload '{\"timeout\":90,\"x\":\"NO_ROUTE\"}'", "info"),
        line("z2m: Publish 'set' to 'Luce 1' failed: '{\"timeout\":10000} UNSUPPORTED'"),
        line("z2m: Received MQTT message on 'x' with data 'NO_ROUTE timeout'", "warning"),
        line("zh: retry after BUFFER_FULL", "debug"), "a stack trace with timeout", "{broken", "",
    )
    assert reader.result()["total"] == 0 and reader.understood == 4


def test_short_missing_and_unknown_logs():
    undated = read("[10:00] error: Publish 'x' 'y' to 'Luce 1' failed: 'timeout'").result()
    assert undated["total"] == undated["undated"] == 1 and not undated["hours"]
    for logs, why in (("", "empty"), ("boh\nboh", "format"), (line("z2m: ok", "info"), "")):
        one = analyse(Instance(topics=bridge(), logs=logs))["radios"][0]
        assert one["why"] == why and (one["errors"] is None) == bool(why)
    one = analyse(Instance(topics=bridge(), apps=()))["radios"][0]
    assert one["why"] == "no_app" and one["channel"] == 11


def test_talkers_from_the_log():
    lines = [line(f"z2m:mqtt: MQTT publish: topic 'zigbee2mqtt/Luce {1 + n % 6}', payload ''", "info", n / 60)
             for n in range(60)]
    lines += [line("z2m:mqtt: MQTT publish: topic 'zigbee2mqtt/Luce 7', payload ''", "info", n / 60)
              for n in range(1200)]
    rates = read(*lines).rates()
    assert [d["name"] for d in radio.talkers(rates)["devices"] if d["much"]] == ["Luce 7"]
    assert radio.talkers({"a": 5.0, "b": 0.1}) is None
    assert read(*lines[:30]).rates() == {}


def test_diagnosis_levels():
    def errors(**kinds):
        lines = [failed(f"Luce {1 + n % 6}", s, n) for s, count in kinds.items() for n in range(count)]
        return read(*lines).result()

    strong = radio.networks([[ap()]] * 5)
    clean = radio.networks([[ap(channel=11, signal=10)]] * 5)
    none = errors()
    assert radio.diagnose(11, clean, 5, none, None)["summary"] == "s_fine"
    assert radio.diagnose(None, None, 0, None, None)["summary"] == "s_missing"
    # A strong network alone proves nothing.
    assert radio.diagnose(11, strong, 5, none, None)["causes"][0]["level"] == "unknown"
    busy = radio.diagnose(11, clean, 5, errors(NWK_NO_ROUTE=40), None)
    assert [(c["cause"], c["level"]) for c in busy["causes"]] == [("antenna", "probable")]
    assert ["n_clean_errors"] in busy["notes"] and [a[0] for a in busy["advice"]] == ["a_position"]
    lonely = read(*(failed("Luce 1", minutes=n) for n in range(20)), failed("Luce 2")).result()
    assert radio.diagnose(11, clean, 5, lonely, None)["causes"][0]["cause"] == "distance"
    results = [radio.diagnose(c, f, 5, e, None) for c in (11, 26) for f in (strong, clean)
               for e in (none, errors(MAC_CHANNEL_ACCESS_FAILURE=99, BUFFER_FULL=99), lonely)]
    levels = {c["level"] for r in results for c in r["causes"]}
    assert levels <= {"probable", "unknown"}  # never "confirmed" without the test


# --------------------------------------------------------------------------------- page


def test_texts():
    english = radio_page.TEXTS["en"]
    script, python = (APP / "ui/radio.js").read_text("utf-8"), (APP / "radio.py").read_text("utf-8")
    whys = set(re.findall(r'"(no_\w+|denied|format|empty|which_log|few|zha|nobody|write_channel|not_yet|version2|wait)"',
                          (APP / "analysis.py").read_text("utf-8")))
    needed = {f"why_{w}" for w in whys} | set(re.findall(r'\bt\("(\w+[^_])"', script))
    needed |= set(re.findall(r'"([pasn]_\w+)"', python))
    needed |= {f"c_{c}" for c in re.findall(r'cause\("(\w+)"', python)}
    needed |= {f"k_{k}{e}" for k, _ in radio.KINDS for e in ("", "_code")}
    needed |= {f"level_{x}" for x in ("confirmed", "probable", "unknown")}
    assert needed - set(english) == set()
    for lang, text in radio_page.TEXTS.items():
        assert text.keys() == english.keys(), lang
        for key, value in text.items():
            holes = sorted(set(re.findall(r"\{\d\}", value)))
            assert value and holes == sorted(set(re.findall(r"\{\d\}", english[key]))), (lang, key)


@pytest.mark.parametrize("lang", ["it", "en", "de"])
def test_page(lang):
    page = radio_page.page(lang, INGRESS)
    assert set(re.findall(r"https?://[^\"'<> ]+", page)) == {pages.KOFI, "http://www.w3.org/2000/svg"}
    assert page.count(f'href="{pages.KOFI}"') == 1 and "☕" in page
    assert not re.search(r"innerHTML|insertAdjacentHTML|document\.write|eval\(", page)
    assert page.count("</script>") == 1
    home = pages.list_page(lang, INGRESS, [])
    assert f'href="{INGRESS}/radio"' in home
