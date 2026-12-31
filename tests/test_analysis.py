"""The radio analysis on simulated Home Assistants. No real device or Supervisor is contacted."""

import ast
import asyncio
import contextlib
import html
import json
import logging
import re
import shutil
import subprocess
import zoneinfo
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
import history
import pages
import panel
import radio
import radio_page
import smlight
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
    # "available" and "last_seen" as in Home Assistant's own code.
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
        # Lines sent in each answer, how many the log has already forgotten, are there cursors?
        self.sent, self.lost, self.cursors = [], 0, True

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
            return self.journal(request)
        else:
            return web.Response(status=404)
        return web.json_response({"result": "ok", "data": data})

    def journal(self, request):
        """As the Supervisor: the last lines, or those from a cursor on. What is lost is lost."""
        lines = self.logs.split("\n") if self.logs else []
        if asked := request.headers.get("Range"):
            cursor, skip, most = re.fullmatch(r"entries=s=x;i=(\d+):(-?\d+):(\d+)", asked).groups()
            start = max(max(int(cursor) - self.lost, 0) + int(skip), 0)
            assert int(most) == supervisor.LOG_LINES and not request.query
        else:
            assert request.query == {"lines": str(supervisor.LOG_LINES)}
            start = max(len(lines) - supervisor.LOG_LINES, 0)
        part = lines[start:start + supervisor.LOG_LINES]
        self.sent.append(len(part))
        headers = {"X-First-Cursor": f"s=x;i={self.lost + start}"} if part and self.cursors else {}
        return web.Response(text="".join(p + "\n" for p in part), content_type="text/plain", headers=headers)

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


async def unreachable(*_):
    raise smlight.ConsoleError("simulated")


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    monkeypatch.setattr(analysis, "PAUSE_SECONDS", 0)
    monkeypatch.setattr(analysis, "clock", lambda: DAY + timedelta(hours=5))
    monkeypatch.setattr(supervisor, "QUIET_SECONDS", 0.1)
    # The simulated dongles have addresses of a home network: never really contact them.
    monkeypatch.setattr(smlight, "fetch", unreachable)


@contextlib.asynccontextmanager
async def running(instance, folder=None, donated=True):
    """The real app (without nginx) on a simulated instance. donated: the code includes the analysis."""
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

            def has(self, module):
                return donated and module == "radio"

            def close(self):
                pass

        app = panel.Panel(panel.Options(), session, Keeper(), reader, folder)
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
    return {c["id"]: c["why"] if c["state"] != "yes" else "ok" for c in view["can"]}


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
                                   "system_log/list", "thread/list_datasets", "config_entries/get"}
    assert supervisor.ONLY_ZHA == {"domain": "zha"}
    assert all(re.fullmatch(r"\+(/\+)?/bridge/(info|state|devices|health)|\+/\+(/\+)?/availability", t) for t in supervisor.TOPICS)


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
                          ("zha/devices", {"topic": "+/bridge/info"}), ("zha/devices", {"ieee": "x"}), ("config_entries/get", {}),
                          ("config_entries/get", {"domain": "mqtt"}), ("config_entries/subscribe", {})):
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
    assert sorted(c.func.attr for c in calls) == ["request", "request", "ws_connect"]
    # Reading always uses METHOD, the other one only sends the fixed ACTIONS: see test_router.py.
    assert sorted(ast.unparse(c.args[0]) for c in calls if c.func.attr == "request") == ["'POST'", "METHOD"]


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
                         "thread": "no_thread",
                         "errors": "ok", "talk": "ok", "scan": "version2"}
    one, = view["radios"]
    assert (one["channel"], one["firmware_type"], one["family"], one["firmware"]) == (
        11, "ZStack3x0", "ti", "20240710")
    assert not one["experimental"] and one["antenna"] == view["antennas"][0]["id"]
    assert view["antennas"][0]["system"] == "Zigbee2MQTT"
    assert [n["name"] for n in view["wifi"]["networks"]] == ["Casa", "Ospiti"]
    assert one["suspect"] == {"index": 0, "signal": 80, "sure": True}
    assert one["errors"]["kinds"] == {"channel": 40} and len(one["errors"]["hours"]) == 24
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
    assert one["errors"]["kinds"] == {"no_route": 12} and one["errors"]["partial"]
    assert one["errors"]["devices"][0]["name"] == "Presa cucina"
    assert one["talk_why"] == "zha" and can(view)["errors"] == "zha_errors"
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


def test_dongles_are_only_asked_for_the_chip(monkeypatch):
    # Never at the start of the app, never a SONOFF, and with nothing but this address.
    asked = []

    async def fetch(_, ip, port, path="/"):
        asked.append((ip, port, path))
        raise smlight.ConsoleError("HTTP status 401")  # a panel with a password

    monkeypatch.setattr(smlight, "fetch", fetch)
    dongles = [service("SLZB-06", ("192.168.1.12",), "S1"), service("SONOFF Dongle-M_A", ("192.168.1.13",), "S2")]

    async def scenario():
        async with running(Instance(topics=bridge(), dongles=dongles)) as (app, _, __):
            app.session = type("Never", (), {"__getattr__": lambda *_: 1 / 0})()
            for dongle in app.registry.listed():
                dongle.verified = True
            assert len(app.registry.usable()) == 2
            app.analysis.start()
            await until(lambda: not app.analysis._step)
            assert not asked
            app.analysis._launch(app.analysis._everything())
            await until(lambda: not app.analysis._step)
            assert asked == [("192.168.1.12", 80, "/ha_info")]
            assert app.analysis.view()["radios"][0]["chip"] == ""  # "not detected" in the page
            # Not even that while a firmware is being written.
            monkeypatch.setattr(app.smlight, "active", lambda _: type("W", (), {"updating": True}))
            assert await app.smlight.chips(app.registry.usable()[-1]) == [] and len(asked) == 1

    asyncio.run(scenario())


# The five corrections of 1.2.1


def restarted(before=8, after=0, firmware=("20240710", "20240710"), hours=3.0):
    """A log with a restart of Zigbee2MQTT at 11:00."""
    start = lambda minutes, version: [
        line("z2m: Starting Zigbee2MQTT version 2.7.0 (commit #x)", "info", minutes),
        line(f"z2m: Coordinator firmware version: '{{\"meta\":{{\"revision\":{version}}}}}'", "info", minutes)]
    return "\n".join([
        *start(0, firmware[0]), *(failed("Luce 1", minutes=1 + n) for n in range(before)),
        *start(60, firmware[1]), *(failed("Luce 2", "BUFFER_FULL", 61 + n) for n in range(after)),
        line("z2m: x", "info", 60 + hours * 60)])


def test_1_errors_are_split_at_the_last_restart():
    split = result(read(*restarted(8, 3).splitlines()))
    assert split["kinds"] == {"buffer": 3} and split["before"]["kinds"] == {"no_route": 8}
    assert [d["name"] for d in split["devices"]] == ["Luce 2"]
    assert (split["since"], split["why"], split["seconds"]) == ("2026-12-30T11:00:00", "restart", 10800)
    assert [(h["before"], sum(h["kinds"].values())) for h in split["hours"]][-5:-3] == [(8, 8), (0, 3)]
    changed = result(read(*restarted(firmware=("20230507", "20240710")).splitlines()))
    assert changed["why"] == "firmware" and changed["total"] == 0
    # The log without the start: Zigbee2MQTT itself tells since when it runs, also if it is quiet.
    lines = [failed("Luce 1", minutes=n) for n in (0, 5, 90)]
    started = result(read(*lines), DAY + timedelta(minutes=60), DAY + timedelta(hours=20))
    assert (started["total"], started["before"]["total"], started["seconds"]) == (1, 2, 19 * 3600)
    quiet = result(read(*lines), DAY + timedelta(hours=2), DAY + timedelta(hours=4))
    assert (quiet["total"], quiet["before"]["total"], quiet["seconds"]) == (0, 3, 7200)
    # Without a known start, everything counts.
    assert result(read(*lines))["total"] == 3 and result(read(*lines))["why"] == "log"

    # The diagnosis only looks at the recent ones.
    clean = radio.networks([[ap(channel=11, signal=10)]] * 5)
    old = result(read(*restarted(40, 0).splitlines()))
    diagnosis = radio.diagnose(11, clean, 5, old, None)
    assert diagnosis["causes"] == [] and diagnosis["summary"] == "s_early"
    old = result(read(*restarted(40, 0, hours=25).splitlines()))
    assert radio.diagnose(11, clean, 5, old, None)["summary"] == "s_fine"
    view = analyse(Instance(points=[ap(channel=11, signal=10)], topics=bridge(), logs=restarted(40)))
    assert view["radios"][0]["errors"]["before"]["total"] == 40
    script = (APP / "ui/radio.js").read_text("utf-8")
    assert "e.early" in script


def test_2_probable_causes_come_first():
    strong = radio.networks([[ap()]] * 5)
    talk = {"devices": [{"name": "Luce 7", "much": True}]}
    # Wi-Fi without proof: its advice is only for later, and never repeats the other.
    lonely = result(read(*(failed("Luce 1", "BUFFER_FULL", n) for n in range(20)),
                         *(failed("Luce 1", minutes=n) for n in range(6))))
    one = radio.diagnose(11, strong, 5, lonely, talk)
    assert [(c["cause"], c["level"]) for c in one["causes"]] == [
        ("traffic", "probable"), ("antenna", "unknown"), ("wifi", "unknown")]
    assert [a[0] for a in one["advice"]] == ["a_traffic", "a_position"]
    assert [a[0] for a in one["later"]] == ["a_width", "a_wifi", "a_zigbee"]
    # Wi-Fi with proof: first.
    busy = result(read(*(failed(f"Luce {1 + n % 6}", "MAC_CHANNEL_ACCESS_FAILURE", n) for n in range(40))))
    two = radio.diagnose(11, strong, 5, busy, talk)
    assert two["causes"][0]["cause"] == "wifi" and two["causes"][0]["level"] == "probable"
    assert two["advice"][0] == ["a_width"] and two["later"] == []
    # No recent errors: nothing to do now about Wi-Fi.
    three = radio.diagnose(11, strong, 5, result(read(*restarted().splitlines())), None)
    assert three["advice"] == [] and three["later"][0] == ["a_width"]


def test_3_wifi_channel_only_if_really_farther():
    def better(used, *points):
        return radio.better_wifi(radio.networks([list(points)] * 5), used, 0)

    assert (radio.distance(1, 11, 20), radio.distance(1, 11, 40)) == (-4, -4)
    assert (radio.distance(11, 11, 20), radio.distance(11, 11, 40)) == (46, 26)
    assert better(11, ap(channel=1)) == 11
    # Zigbee 25 is above every Wi-Fi channel: from 1 no other is farther, from 11 yes.
    assert better(25, ap(channel=1)) is None and better(25, ap(channel=11)) == 1
    # Zigbee 15 between 1 and 6: only 11 is really farther.
    assert better(15, ap(channel=6)) == 11
    for used in radio.ZIGBEE:
        for now in range(1, 14):
            if new := better(used, ap(channel=now)):
                assert all(radio.distance(new, used, w) >= radio.distance(now, used, w) + radio.FARTHER
                           for w in (20, 40))
    other = "11:22:33:44:55:66"
    # From 9, channel 6 is farther from Zigbee 20 only at 20 MHz: never suggested.
    assert radio.distance(6, 20, 20) > radio.distance(9, 20, 20) + radio.FARTHER
    assert radio.distance(6, 20, 40) < radio.distance(9, 20, 40)
    assert better(20, ap(channel=9), ap("B", 1, 10, other)) == 1
    # The good channel is taken by a strong neighbour.
    assert better(11, ap(), ap("B", 11, 79, other), ap("C", 6, 79, "22:33:44:55:66:77")) is None
    # Another strong network stays on the Zigbee channel: moving this one is useless...
    assert better(11, ap(), ap("B", 1, 70, other)) is None
    # ...unless it belongs to the same router, and moves too.
    assert better(11, ap(), ap("Ospiti", 1, 70, "a2:bb:cc:00:00:07")) == 11
    # With no better channel, the page says it.
    found = radio.networks([[ap(), ap("B", 1, 70, other)]] * 5)
    later = radio.diagnose(11, found, 5, None, None)["later"]
    assert ["a_wifi_none"] in later and "a_wifi" not in [a[0] for a in later]


@pytest.mark.parametrize("info, chip", [
    ({"model": "SLZB-06", "zb_hw": "CC2652P", "zb_version": 20240710}, "CC2652P"),
    ({"radios": [{"zb_hw": "EFR32MG21", "zb_version": "9"}, {"zb_hw": "CC2674P10", "zb_version": 20240710}]},
     "CC2674P10"),
    ({"radios": [{"zb_hw": "EFR32MG21", "zb_version": "1"}, {"zb_hw": "CC2674P10", "zb_version": "2"}]}, "CC2674P10"),
    ({"radios": [{"zb_hw": "CC2652P", "zb_version": "1"}, {"zb_hw": "CC2674P10", "zb_version": "2"}]}, ""),
    ({"model": "SLZB-06"}, ""), ({"zb_hw": "<img src=x>"}, ""), ({"zb_hw": None}, ""), ([], ""), (None, ""),
])
def test_4_real_chip_and_type_of_firmware(monkeypatch, info, chip):
    async def fetch(*_):
        return "not json" if info is None else json.dumps({"Info": info})

    monkeypatch.setattr(smlight, "fetch", fetch)
    view = analyse(Instance(topics=bridge(), dongles=[service("SLZB-06", ("192.168.1.12",), "S1")]))
    one, = view["radios"]
    assert one["chip"] == chip and one["firmware_type"] == "ZStack3x0"
    assert one["family"] == "ti" and not one["experimental"]
    assert radio_page.TEXTS["it"]["firmware_type"] == "Tipo di firmware"
    assert radio_page.TEXTS["it"]["unknown_value"] == "non rilevato"


def test_5_words_for_40_mhz():
    script = (APP / "ui/radio.js").read_text("utf-8")
    assert radio_page.TEXTS["it"]["only40"] == "solo se usa 40 MHz"
    assert "(40 MHz" not in script and ", 40 MHz" not in script and script.count('t("only40")') == 3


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


def result(reader, started=None, now=None):
    """What the page shows of a log, kept in the history of the app."""
    end, one = radio.epoch(now or reader.last or DAY), history.History()
    one.add(reader, end, False, started=started and radio.epoch(started))
    return one.result(end)


@pytest.mark.parametrize("text, kind, name", [
    (failed("Luce 1"), "no_route", "Luce 1"),
    (failed("Luce 1/left", "BUFFER_FULL"), "buffer", "Luce 1"),
    (failed("Luce dell'ingresso", "MAC_NO_ACK"), "no_ack", "Luce dell'ingresso"),
    (failed("Luce 2", "TIMEOUT"), "timeout", "Luce 2"),
    (line("z2m: Failed to ping 'Luce 3' (attempt 1/2, x failed (Timeout - 1 - 2))", "warning"), "timeout", "Luce 3"),
    (line("zh: 0x0000000000000005 delivery failed"), "no_ack", "Luce 5"),
    ("Zigbee2MQTT:error 2026-12-30 10:00:00: Publish 'set' 'x' to 'Luce 1' failed: 'timeout'", "timeout", "Luce 1"),
    (json.dumps({"level": "error", "timestamp": "2026-12-30 10:00:00",
                 "message": "z2m: Publish 'set' 'x' to 'Luce 1' failed: 'BUFFER_FULL'"}), "buffer", "Luce 1"),
])
def test_log_formats(text, kind, name):
    found = result(read(text))
    assert found["kinds"] == {kind: 1} and found["devices"][0]["name"] == name
    assert found["first"] == "2026-12-30T10:00:00"


def test_what_is_not_an_error():
    reader = read(
        line("z2m:mqtt: MQTT publish: topic 'zigbee2mqtt/Luce 1', payload '{\"timeout\":90,\"x\":\"NO_ROUTE\"}'", "info"),
        line("z2m: Publish 'set' to 'Luce 1' failed: '{\"timeout\":10000} UNSUPPORTED'"),
        line("z2m: Received MQTT message on 'x' with data 'NO_ROUTE timeout'", "warning"),
        line("zh: retry after BUFFER_FULL", "debug"), "a stack trace with timeout", "{broken", "",
    )
    assert not reader.errors and reader.understood == 4


def test_short_missing_and_unknown_logs():
    undated = read("[10:00] error: Publish 'x' 'y' to 'Luce 1' failed: 'timeout'")
    assert undated.undated == 1 and not undated.errors
    for logs, why in (("", "empty"), ("boh\nboh", "format"), ("[10:00] info: ok", "undated"), (line("z2m: ok", "info"), "")):
        one = analyse(Instance(topics=bridge(), logs=logs))["radios"][0]
        assert one["why"] == why and (one["errors"] is None) == bool(why)
    one = analyse(Instance(topics=bridge(), apps=()))["radios"][0]
    assert one["why"] == "no_app" and one["channel"] == 11


def test_talkers_from_the_log():
    def rates_of(*lines):
        reader = read(*lines)
        return radio.rates(reader.published, reader.seconds)

    lines = [line(f"z2m:mqtt: MQTT publish: topic 'zigbee2mqtt/Luce {1 + n % 6}', payload ''", "info", n / 60)
             for n in range(60)]
    lines += [line("z2m:mqtt: MQTT publish: topic 'zigbee2mqtt/Luce 7', payload ''", "info", n / 60)
              for n in range(1200)]
    rates = rates_of(*lines)
    assert [d["name"] for d in radio.talkers(rates)["devices"] if d["much"]] == ["Luce 7"]
    assert radio.talkers({"a": 5.0, "b": 0.1}) is None
    assert rates_of(*lines[:30]) == {}


def test_diagnosis_levels():
    def errors(**kinds):
        lines = [failed(f"Luce {1 + n % 6}", s, n) for s, count in kinds.items() for n in range(count)]
        return result(read(*lines))

    strong = radio.networks([[ap()]] * 5)
    clean = radio.networks([[ap(channel=11, signal=10)]] * 5)
    none = errors()
    assert radio.diagnose(11, clean, 5, none, None)["summary"] == "s_early"
    assert radio.diagnose(None, None, 0, None, None)["summary"] == "s_missing"
    # A strong network alone proves nothing.
    assert radio.diagnose(11, strong, 5, none, None)["causes"][0]["level"] == "unknown"
    busy = radio.diagnose(11, clean, 5, errors(NWK_NO_ROUTE=40), None)
    assert [(c["cause"], c["level"]) for c in busy["causes"]] == [("antenna", "probable")]
    assert ["n_clean_errors"] in busy["notes"] and [a[0] for a in busy["advice"]] == ["a_position"]
    lonely = result(read(*(failed("Luce 1", minutes=n) for n in range(20)), failed("Luce 2")))
    assert radio.diagnose(11, clean, 5, lonely, None)["causes"][0]["cause"] == "distance"
    results = [radio.diagnose(c, f, 5, e, None) for c in (11, 26) for f in (strong, clean)
               for e in (none, errors(MAC_CHANNEL_ACCESS_FAILURE=99, BUFFER_FULL=99), lonely)]
    levels = {c["level"] for r in results for c in r["causes"]}
    assert levels <= {"probable", "unknown"}  # never "confirmed" without the test


# The corrections 6-10 of 1.2.1. The lines come from the log of a real SLZB-MR3 with ember: only
# names and addresses are changed. INDIRECT_TRANSACTION_EXPIRY was not in it: same format, from
# the source of zigbee-herdsman.
EMBER = """\
[2026-10-25 13:38:40] info: \tzh:ember:ezsp: Received network/route error ROUTE_ERROR_SOURCE_ROUTE_FAILURE for "4097".
[2026-10-25 13:44:59] info: \tzh:ember:ezsp: Received network/route error ROUTE_ERROR_NO_ROUTE_AVAILABLE for "4098".
[2026-10-25 13:49:33] warning: \tz2m: Failed to ping 'Luce 3' (attempt 1/1, ZCL command 0x0000000000000003/1 genBasic.read(["zclVersion"], {"timeout":10000,"disableResponse":false,"disableRecovery":true}) failed ({"target":4099,"apsFrame":{}} timed out after 10000ms))
[2026-10-25 13:51:01] info: \tzh:ember:ezsp: Received network/route error ROUTE_ERROR_NON_TREE_LINK_FAILURE for "4097".
[2026-10-25 14:13:46] info: \tzh:ember:ezsp: Received network/route error ROUTE_ERROR_MANY_TO_ONE_ROUTE_FAILURE for "4097".
[2026-10-25 14:14:02] info: \tzh:ember:ezsp: Received network/route error ROUTE_ERROR_INDIRECT_TRANSACTION_EXPIRY for "4100"."""


def test_6_ember_notices_are_not_failed_commands():
    found = result(read(*EMBER.splitlines()))
    assert found["kinds"] == {"timeout": 1} and found["devices"][0]["name"] == "Luce 3"
    assert found["notices"]["kinds"] == {
        "r_source": 1, "r_none": 1, "r_direct": 1, "r_return": 1, "r_expired": 1}
    assert found["notices"]["devices"][0] == {
        "name": "Luce 1", "total": 3, "kinds": {"r_source": 1, "r_direct": 1, "r_return": 1}}
    assert sum(sum(h["kinds"].values()) for h in found["hours"]) == 1
    italian = radio_page.TEXTS["it"]
    assert italian["r_expired"].lower() == "messaggio scaduto, dispositivo addormentato o assente"
    assert italian["r_return"].lower() == "percorso di ritorno perso"
    assert italian["r_direct"].lower() == "collegamento diretto fallito"

    # Even very many notices alone are no proof; the same number of failed commands is.
    clean = radio.networks([[ap(channel=11, signal=10)]] * 5)
    notice = 'zh:ember:ezsp: Received network/route error ROUTE_ERROR_{} for "{}".'
    many = [line(notice.format("MANY_TO_ONE_ROUTE_FAILURE", 4097 + n % 6), "info", n / 60) for n in range(500)]
    one = radio.diagnose(11, clean, 5, result(read(*many)), None)
    assert [(c["cause"], c["level"], c["proof"]) for c in one["causes"]] == [
        ("antenna", "unknown", [["p_notices", 500]])]
    few = radio.diagnose(11, clean, 5, result(read(*many[:9])), None)
    assert few["causes"] == []
    broken = result(read(*(failed(f"Luce {1 + n % 6}", minutes=n / 60) for n in range(500))))
    assert radio.diagnose(11, clean, 5, broken, None)["causes"][0]["level"] == "probable"
    # Those before a restart go to the history too.
    split = result(read(*many[:3], line("z2m: Starting Zigbee2MQTT version 2.7.0 (commit #x)", "info", 5)))
    assert split["notices"]["total"] == 0 and split["before"]["notices"]["total"] == 3


def datasets(*items):
    return {"thread/list_datasets": {"datasets": [
        {"channel": c, "network_name": n, "preferred": p, "dataset_id": "x", "pan_id": "1234",
         "extended_pan_id": "aa:bb:cc", "source": "Google"} for n, c, p in items]}}


def test_7_every_network_on_the_same_chart():
    view = analyse(Instance(points=[ap(channel=11)], topics=bridge(channel=20), dongles=[
        service("SLZB-MR3", ("192.168.1.12",), "S1")],
        zha=zha(channel=14) | datasets(("altra", 25, False), ("ha-thread", 15, True), ("ha-thread", 15, True))))
    assert [(n["kind"], n["name"], n["channel"]) for n in view["own"]] == [
        ("zigbee", "Zigbee2MQTT", 20), ("zigbee", "ZHA", 14), ("thread", "ha-thread", 15), ("thread", "altra", 25)]
    assert can(view)["thread"] == "ok" and not view["ask_thread"]
    assert view["close"] == [{"a": 1, "b": 2, "same": False}]
    assert radio.neighbours([15, 20, 15, 21, 25]) == [
        {"a": 0, "b": 2, "same": True}, {"a": 1, "b": 3, "same": False}]
    # A channel next to another own network is never suggested.
    found = radio.networks([[ap(channel=1, signal=90)]] * 5)
    assert radio.better_channel(found, 11, 5) == 20
    assert radio.better_channel(found, 11, 5, (20,)) == 25
    assert radio.better_channel(found, 11, 5, (21, 25)) is None
    # Without a known Thread network, the user can write its channel.
    view = analyse(Instance(topics=bridge()), lambda _: {"channels": {"thread": 11}, "networks": []})
    assert view["own"][1]["kind"] == "thread" and view["close"][0]["same"]
    assert view["ask_thread"] and view["thread_channel"] == 11


def test_8_zha_unreachable_devices_and_what_is_missing():
    home = zha()
    common = {"device_type": "EndDevice", "nwk": 1, "last_seen": "2026-12-29T08:15:00"}
    home["zha/devices"] += [
        {**common, "ieee": "00:11", "name": "x", "user_given_name": "Sensore porta", "available": False},
        {**common, "ieee": "00:22", "name": "Termometro", "available": True}]
    view = analyse(Instance(points=[ap(channel=11, signal=10)], apps=(), mqtt=False, zha=home))
    one, = view["radios"]
    assert one["unreachable"] == [{"name": "Sensore porta", "seen": "2026-12-29T08:15:00"}]
    assert one["diagnosis"]["summary"] == "s_unreachable"
    states = {c["id"]: (c["state"], c["why"]) for c in view["can"]}
    assert states["talk"] == ("no", "zha") and states["errors"] == ("partial", "zha_errors")
    both = analyse(Instance(topics=bridge(), zha=home, logs=failed("Luce 1")))
    states = {c["id"]: (c["state"], c["why"]) for c in both["can"]}
    assert states["talk"] == ("partial", "zha_talk") and states["errors"] == ("partial", "zha_errors")
    only = analyse(Instance(topics=bridge(), logs=failed("Luce 1")))
    states = {c["id"]: c["state"] for c in only["can"]}
    assert states["talk"] == states["errors"] == "yes" and only["radios"][0]["unreachable"] == []


def test_9_ezsp_and_ember_are_not_chips(monkeypatch):
    radios = [{"zb_hw": "CC2674P10", "zb_version": 20250220}, {"zb_hw": "EFR32MG24", "zb_version": 20250220}]

    async def fetch(*_):
        return json.dumps({"Info": {"model": "SLZB-MR3", "radios": radios}})

    monkeypatch.setattr(smlight, "fetch", fetch)
    view = analyse(Instance(topics=bridge(chip="EmberZNet"), zha=zha(),
                            dongles=[service("SLZB-MR3", ("192.168.1.12",), "S1")]))
    assert [(r["system"], r["chip"], r["firmware_type"]) for r in view["radios"]] == [
        ("Zigbee2MQTT", "EFR32MG24", "EmberZNet"), ("ZHA", "", "ezsp")]
    antenna, = view["antennas"]
    assert antenna["chip"] == "CC2674P10 + EFR32MG24" and antenna["firmware_type"] == "EmberZNet"
    # Dongles that do not tell it: "not detected", never the type of firmware.
    monkeypatch.setattr(smlight, "fetch", unreachable)
    view = analyse(Instance(topics=bridge(chip="EmberZNet"), zha=zha()))
    assert {r["chip"] for r in view["radios"]} == {""}
    assert not any(r["experimental"] for r in view["radios"])


def test_10_unknown_width_by_hand():
    def rows(width):
        view = analyse(Instance(cards=(), topics=bridge()),
                       lambda _: {"channels": {}, "networks": [{"channel": 1, "width": width}]})
        assert view["wifi"]["networks"][0]["width"] == width
        return {r["channel"]: (r["sure"], r["maybe"]) for r in view["wifi"]["channels"]}

    unknown, narrow = rows(None), rows(20)
    assert unknown[11] == narrow[11] == (1, 0)
    assert unknown[17] == (0, 1) and narrow[17] == (0, 0)
    assert radio_page.TEXTS["it"]["dont_know"] == "Non lo so"


# ------------------------------------------------------------------------- colours (1.3.0)

NOW = datetime(2026, 12, 30, 12)
LONG = NOW - timedelta(days=3)


def failures(*minutes, name="PRESA", kind="no_ack"):
    return [(NOW - timedelta(minutes=m), kind, name, 1) for m in minutes]


def colour(found=(), since=LONG, online=True, **more):
    return radio.status(NOW, online, list(found), since, **more)


def test_colour_red():
    assert colour(online=False)["level"] == "red" and colour(online=False)["say"] == [["w_off"]]
    one = colour(failures(5, 10, 261))
    assert one["level"] == "yellow"
    one = colour(failures(5, 10, 20))
    assert one["level"] == "red" and one["to"] == "errors"
    assert one["say"] == [["w_answer", "PRESA", {"at": "2026-12-30T11:55:00"}], ["w_hour", 3]]
    assert one["do"] == [["d_red"]]
    # Red also if the rest cannot be read: what is known is enough.
    assert colour(failures(5, 10, 20), None, problem="no_answer")["level"] == "red"


def test_colour_yellow():
    one = colour(failures(261))
    assert one["level"] == "yellow" and one["do"] == [["d_yellow"]]
    assert one["say"] == [["w_answer", "PRESA", {"at": "2026-12-30T07:39:00"}]]
    gone = colour(unreachable=("Porta", "Garage"))
    assert gone["level"] == "yellow" and gone["say"] == [["w_unreachable", "Porta, Garage"]]
    assert colour(since=None, partial="w_zha", unreachable=("Porta",))["level"] == "yellow"


def test_colour_green():
    assert colour() == {"level": "green", "say": [["w_green"]], "do": [["d_nothing"]], "to": "diagnosis"}


def test_colour_grey_and_never_green_with_partial_data():
    for more in ({"since": None}, {"problem": "denied"}, {"problem": "which_log"}, {"partial": "w_zha"},
                 {"holes": ((NOW - timedelta(hours=3), NOW - timedelta(hours=2)),)},
                 {"partial": "low_level"}, {"online": None}, {"since": NOW - timedelta(hours=2)}):
        assert colour(**more)["level"] == "grey", more
    assert colour(since=NOW - timedelta(minutes=130))["say"] == [
        ["w_collect", {"for": 7200}], ["w_none_yet"]]


@pytest.mark.parametrize("count, level", [(0, "green"), (1, "yellow"), (2, "yellow"), (3, "red"), (4, "red")])
def test_border_2_and_3_errors(count, level):
    assert colour(failures(*range(1, count + 1)))["level"] == level
    assert radio.hour_level(count) == level.replace("green", "")


@pytest.mark.parametrize("minutes, level", [(59, "red"), (60, "red"), (61, "yellow")])
def test_border_59_and_61_minutes(minutes, level):
    assert colour(failures(1, 2, minutes))["level"] == level


@pytest.mark.parametrize("hours, error, clean", [
    (23, "yellow", "grey"), (24, "yellow", "green"), (25, "green", "green")])
def test_border_23_and_25_hours(hours, error, clean):
    assert colour(failures(hours * 60))["level"] == error
    assert colour(since=NOW - timedelta(hours=hours))["level"] == clean


def test_thresholds_are_in_one_place(monkeypatch):
    assert (radio.RED_FAILURES, radio.RED_WINDOW, radio.YELLOW_WINDOW) == (
        3, timedelta(hours=1), timedelta(hours=24))
    script = (APP / "ui/radio.js").read_text("utf-8")
    assert "e.seconds < 86400" not in script and 'data.red' in script
    # Changing them there changes everything.
    monkeypatch.setattr(radio, "RED_FAILURES", 5)
    monkeypatch.setattr(radio, "RED_WINDOW", timedelta(minutes=10))
    monkeypatch.setattr(radio, "YELLOW_WINDOW", timedelta(hours=2))
    assert colour(failures(1, 2, 3, 4))["level"] == radio.hour_level(4) == "yellow"
    assert colour(failures(1, 2, 3, 4, 11))["level"] == "yellow"
    assert colour(failures(121), NOW - timedelta(minutes=121))["level"] == "green"


def test_words_of_the_state():
    many = colour(failures(5, name="A") + failures(6, 7, name="B") + failures(8, name="C"))
    assert many["say"] == [["w_answer", "B", {"at": "2026-12-30T11:54:00"}], ["w_hour", 4], ["w_others", "A, C"]]
    assert many["do"] == [["d_many"]]
    assert colour(failures(5, kind="channel"))["do"] == [["d_busy"]]
    assert colour(failures(5, kind="buffer"))["say"][0][0] == "w_full"
    assert colour(unreachable=tuple("ABCDE"))["say"] == [["w_unreachable", "A, B, C (+2)"]]
    # Network notices never colour anything.
    kept, end = history.History(), radio.epoch(NOW)
    kept.cover, kept.events = [[radio.epoch(LONG), end]], [[end, "r_source", "A", 50]]
    assert colour(kept.failures)["level"] == "green"


def real_log(*minutes, hours=30.0):
    """A log that ends now, with the real line of a failed command (names changed)."""
    stamp = lambda m: f"{NOW - timedelta(minutes=m):%Y-%m-%d %H:%M:%S}"
    return "\n".join([
        f"[{stamp(hours * 60)}] info: \tz2m: x",
        *(f"[{stamp(m)}] warning: \tz2m: Failed to ping 'Luce 3' (attempt 1/1, ZCL command 0x0000000000000003/1 "
          'genBasic.read(["zclVersion"], {"timeout":10000}) failed ({"target":4099} timed out after 10000ms))'
          for m in sorted(minutes, reverse=True)),
        f"[{stamp(0)}] info: \tz2m: x"])


def seen(monkeypatch, **instance):
    monkeypatch.setattr(analysis, "clock", lambda: NOW)
    return analyse(Instance(**{"topics": bridge(), **instance}))


@pytest.mark.parametrize("minutes, hours, level", [
    ((1, 2, 59), 30, "red"), ((1, 2, 61), 30, "yellow"), ((), 30, "green"), ((), 23, "grey")])
def test_colours_from_a_log(monkeypatch, minutes, hours, level):
    one, = seen(monkeypatch, logs=real_log(*minutes, hours=hours))["radios"]
    assert one["status"]["level"] == level
    if minutes:
        assert one["errors"]["devices"][0]["level"] == "red"  # it failed in the last hour
        assert one["status"]["say"][0][1] == "Luce 3"
    if level == "green":  # Zigbee2MQTT does not check who is reachable: said, not hidden
        assert one["status"]["say"][1] == ["w_unwatched"]


def test_rows_and_bars(monkeypatch):
    errors = seen(monkeypatch, logs=real_log(200, 201, 202, 300))["radios"][0]["errors"]
    assert [d["level"] for d in errors["devices"]] == ["yellow"]  # older than an hour
    assert [h["level"] for h in errors["hours"] if h["level"]] == ["yellow", "red"]


def test_disconnected_and_unreachable(monkeypatch):
    topics = bridge()
    one, = seen(monkeypatch, logs=real_log(), topics={
        **topics, "zigbee2mqtt/bridge/state": '{"state":"offline"}'})["radios"]
    assert one["status"]["level"] == "red"
    away = {"zigbee2mqtt/Luce 2/availability": '{"state":"offline"}',
            "zigbee2mqtt/Luce 3/availability": '{"state":"online"}',
            "zigbee2mqtt/Tolta/availability": '{"state":"offline"}'}
    info = json.loads(topics["zigbee2mqtt/bridge/info"])
    info["config"]["availability"] = {"enabled": True}
    watched = {**topics, **away, "zigbee2mqtt/bridge/info": json.dumps(info)}
    one, = seen(monkeypatch, logs=real_log(), topics=watched)["radios"]
    assert one["status"]["level"] == "yellow" and one["status"]["say"] == [["w_unreachable", "Luce 2"]]
    # Turned off: the old answers are not trusted.
    one, = seen(monkeypatch, logs=real_log(), topics={**topics, **away})["radios"]
    assert one["status"]["level"] == "green"


@pytest.mark.parametrize("state, level", [
    ("setup_retry", "red"), ("not_loaded", "red"), ("setup_in_progress", "grey"), ("loaded", "grey")])
def test_zha_not_working(monkeypatch, state, level):
    entry = {"config_entries/get": [{"domain": "zha", "state": state, "disabled_by": None}]}
    one, = seen(monkeypatch, topics={}, apps=(), mqtt=False, zha=entry)["radios"]
    assert one["system"] == "ZHA" and one["status"]["level"] == level
    entry["config_entries/get"][0]["disabled_by"] = "user"
    assert seen(monkeypatch, topics={}, apps=(), mqtt=False, zha=entry)["radios"][0]["system"] == ""


IGNORED = {"domain": "zha", "source": "ignore", "state": "not_loaded", "disabled_by": None}
DISABLED = {"domain": "zha", "source": "user", "state": "not_loaded", "disabled_by": "user"}
BROKEN = {"domain": "zha", "source": "user", "state": "not_loaded", "disabled_by": None}


@pytest.mark.parametrize("entries", [[IGNORED], [DISABLED], [IGNORED, DISABLED]])
def test_zha_not_wanted_is_not_a_network(monkeypatch, entries):
    asked = {"config_entries/get": entries}
    both, without = (seen(monkeypatch, logs=real_log(), zha=z) for z in (asked, {}))
    assert [r["system"] for r in both["radios"]] == ["Zigbee2MQTT"]  # no box, no choice
    assert both["radios"][0]["status"]["level"] == "green"
    # Everything is as if ZHA were not there, also the rows of what can be analysed.
    assert both == without and "zha" not in json.dumps(both).lower()
    alone = seen(monkeypatch, topics={}, apps=(), mqtt=False, zha=asked)
    assert [r["system"] for r in alone["radios"]] == [""]
    assert alone["radios"][0]["status"]["level"] == "grey"


@pytest.mark.parametrize("entries", [[BROKEN], [IGNORED, BROKEN], [DISABLED, BROKEN]])
def test_zha_configured_but_broken_stays_red(monkeypatch, entries):
    view = seen(monkeypatch, logs=real_log(), zha={"config_entries/get": entries})
    assert [(r["system"], r["status"]["level"]) for r in view["radios"]] == [
        ("Zigbee2MQTT", "green"), ("ZHA", "red")]
    assert "zha_errors" in json.dumps(view)


def test_zha_colours(monkeypatch):
    def entry(first, last, count):
        return {"name": "zigpy", "message": ["[0x1A2B:1:0x0006]: TXStatus.NWK_NO_ROUTE"], "level": "WARNING",
                "timestamp": (NOW - timedelta(minutes=last)).timestamp(), "count": count,
                "first_occurred": (NOW - timedelta(minutes=first)).timestamp()}

    for log, level in (([], "grey"), ([entry(50, 5, 3)], "red"), ([entry(50, 5, 2)], "yellow"),
                       ([entry(300, 5, 9)], "yellow"),  # maybe only one of them is recent
                       ([entry(3000, 2000, 9)], "grey")):
        one, = seen(monkeypatch, topics={}, apps=(), mqtt=False, zha=zha(log=log))["radios"]
        assert one["status"]["level"] == level, log


def test_unreadable_or_old_data_are_grey(monkeypatch):
    for more in ({"deny": (r"/logs",)}, {"apps": ()}, {"logs": "boh"}, {"broken": (r"/logs",)}):
        one, = seen(monkeypatch, **{"logs": real_log(), **more})["radios"]
        assert one["status"]["level"] == "grey", more
    none = seen(monkeypatch, topics={}, apps=(), mqtt=False)["radios"][0]
    assert none["status"]["level"] == "grey"

    async def scenario():
        async with running(Instance(topics=bridge(), logs=real_log())) as (app, _, __):
            assert app.analysis.view()["radios"][0]["status"]["say"] == [["why_wait"]]
            app.analysis.start()
            await until(lambda: not app.analysis._step)
            assert app.analysis.view()["radios"][0]["status"]["level"] == "green"
            app.analysis._read -= analysis.STALE_SECONDS + 1
            assert app.analysis.view()["radios"][0]["status"]["level"] == "grey"

    asyncio.run(scenario())


def test_reading_in_the_background(monkeypatch):
    # It only reads the state and the errors, never measures the Wi-Fi, and gives way to the user.
    async def scenario():
        instance = Instance(topics=bridge(), logs=real_log(), points=[ap()])
        async with running(instance) as (app, session, url):
            app.analysis.start()
            assert app.analysis.view()["step"] == ""
            async with session.post(url + "/radio/start", headers=WRITE) as answer:
                assert (await answer.json())["step"] == "detect"
            await until(lambda: not app.analysis._step, 20)
            assert instance.scans == 5
            app.analysis._detected -= analysis.FRESH_SECONDS + 1
            instance.calls.clear()
            async with session.get(url + "/radio/data", headers=ADMIN) as answer:
                assert (await answer.json())["step"] == ""
            await until(lambda: not app.analysis._step)
            assert {p for _, p in instance.calls} == {
                "/network/info", "/addons", f"/addons/{Z2M['slug']}/logs"}

    asyncio.run(scenario())


def test_dots_in_the_list(monkeypatch):
    monkeypatch.setattr(analysis, "clock", lambda: NOW)
    dongles = [service("SLZB-06", ("192.168.1.12",), "S1"), service("SLZB-07", ("192.168.1.14",), "S2")]

    async def lights(headers, **instance):
        async with running(Instance(topics=bridge(), dongles=dongles, **instance)) as (app, session, url):
            app.analysis.start()
            await until(lambda: not app.analysis._step)
            async with session.get(url + "/list", headers=headers) as answer:
                return {i["ip"][-2:]: i["light"] for i in (await answer.json())["items"]}

    assert asyncio.run(lights(ADMIN, logs=real_log(1, 2, 3))) == {"12": "red", "14": "grey"}
    assert asyncio.run(lights(ADMIN, logs=real_log())) == {"12": "green", "14": "grey"}
    # Who is not surely an administrator sees no state.
    unknown = {k: v for k, v in ADMIN.items() if k != "X-Remote-User-Groups"}
    assert set(asyncio.run(lights(unknown, logs=real_log())).values()) == {""}
    # A dongle with two networks shows the worst one.
    assert max("green", "grey", "red", "yellow", key=radio.LEVELS.index) == "red"


# ------------------------------------------------------------------------ history (1.4.0)


def ping(name, when):
    return (f"[{when:%Y-%m-%d %H:%M:%S}] warning: \tz2m: Failed to ping '{name}' (attempt 1/1, x failed "
            "(Timeout - 1 - 2))")


def ok(when):
    return f"[{when:%Y-%m-%d %H:%M:%S}] info: \tz2m: x {when:%H:%M}"


def ago(hours):
    return NOW - timedelta(hours=hours)


class House:
    '''An instance and its app over time: at() moves the clock and reads what is new.'''

    def __init__(self, monkeypatch, folder, **more):
        self.lines, self.folder, self.patch = [], folder, monkeypatch
        self.instance = Instance(**{"topics": bridge(), **more})

    def at(self, *moments, view=True):
        '''Each moment: (time, new lines). The app is switched on, reads them all and stops.'''
        async def scenario():
            async with running(self.instance, self.folder) as (app, _, __):
                for now, lines in moments:
                    self.lines += lines
                    self.instance.logs = "\n".join(self.lines)
                    self.patch.setattr(analysis, "clock", lambda now=now: now)
                    await app.analysis._look()
                self.app = app.analysis
                return app.analysis.view()["radios"][0]

        return asyncio.run(scenario())

    def forget(self, count):
        '''The log rotates: its first lines are gone.'''
        del self.lines[:count]
        self.instance.lost += count

    def steady(self, start, end, minutes=10):
        found = []
        while start <= end:
            found.append((start, [ok(start)]))
            start += timedelta(minutes=minutes)
        return found


def test_only_new_lines_are_read(monkeypatch, tmp_path):
    house = House(monkeypatch, tmp_path)
    one = house.at((ago(2), [ok(ago(30)), *(ok(ago(2.5)) + str(n) for n in range(500)), ping("Luce 1", ago(2))]),
                   (ago(1), [ok(ago(1))]), (ago(0.8), []), (NOW, [ping("Luce 2", ago(0.5)), ok(NOW)]))
    assert house.instance.sent == [502, 6, 5, 7]  # the five known lines and the new ones
    assert one["errors"]["total"] == 2 and one["status"]["level"] == "yellow"


def test_the_log_rotates(monkeypatch, tmp_path):
    monkeypatch.setattr(supervisor, "LOG_LINES", 40)
    house = House(monkeypatch, tmp_path)
    lines = [ok(ago(30) + timedelta(seconds=n)) for n in range(39)]
    house.at((ago(1), [*lines, ping("Luce 1", ago(1.2))]))
    # The place of the first line is gone, the last lines read are still there: no hole.
    house.forget(30)
    one = house.at((ago(0.8), [ping("Luce 1", ago(0.9))]))
    assert one["errors"]["total"] == 2 and not one["errors"]["holes"]
    # Everything read is gone: a hole. What was seen stays, and it is said.
    house.forget(len(house.lines))
    one = house.at((NOW, [ok(ago(0.1)), ping("Luce 2", ago(0.05))]))
    assert one["errors"]["total"] == 3 and len(one["errors"]["holes"]) == 1
    assert [s[0] for s in one["status"]["say"]][-2:] == ["w_hole", "w_collect"]


def test_a_hole_is_never_green(monkeypatch, tmp_path):
    house = House(monkeypatch, tmp_path)
    assert house.at((ago(3), [ok(ago(40)), ok(ago(3))]))["status"]["level"] == "green"
    house.forget(2)
    one = house.at((NOW, [ok(ago(1)), ok(NOW)]))
    assert one["status"]["level"] == "grey" and not one["errors"]["settled"]
    assert one["status"]["say"] == [["w_collect", {"for": 3600}], ["w_none_yet"],
                                    ["w_hole", {"at": "2026-12-30T09:00:00"}, {"at": "2026-12-30T11:00:00"}]]
    assert [h["hour"][11:13] for h in one["errors"]["hours"] if h["missing"]] == ["09", "10"]
    # A day later, without other holes, it is green again.
    later = NOW + timedelta(hours=23, minutes=30)
    assert house.at(*house.steady(NOW, later))["status"]["level"] == "green"
    # The reading stopped working: the last known state does not stay green.
    house.instance.broken = (r"/logs",)
    one = house.at((later + timedelta(hours=1), []))
    assert one["status"]["level"] == "grey" and len(one["errors"]["holes"]) == 1


def test_the_app_restarts(monkeypatch, tmp_path):
    house = House(monkeypatch, tmp_path)
    before = house.at((ago(5), [ok(ago(30)), ping("Luce 1", ago(6)), ok(ago(5))]))
    assert before["errors"]["total"] == 1
    # Off for five hours: what was written meanwhile is still in the log.
    after = house.at((NOW, [ping("Luce 2", ago(2)), ok(NOW)]))
    assert after["errors"]["total"] == 2 and not after["errors"]["holes"]
    assert house.instance.sent == [3, 5]
    # Before the first reading, what was saved is already there, but the colour waits.
    async def scenario():
        async with running(house.instance, tmp_path) as (app, _, __):
            await app.analysis._detect()
            one, = app.analysis.view()["radios"]
            assert one["errors"]["total"] == 2 and one["status"]["say"] == [["why_wait"]]
    asyncio.run(scenario())
    # Without the saved file it would only know the log that is left.
    house.forget(3)
    assert House.at(house, (NOW, []))["errors"]["total"] == 2
    (tmp_path / history.FILE_NAME).unlink()
    assert house.at((NOW, []))["errors"]["total"] == 1


def test_a_long_absence_is_read_in_parts(monkeypatch, tmp_path):
    monkeypatch.setattr(supervisor, "LOG_LINES", 50)
    house = House(monkeypatch, tmp_path)
    house.at((ago(5), [ok(ago(30)), *(ok(ago(5)) + str(n) for n in range(9))]))
    many = [ok(ago(4) + timedelta(minutes=n)) for n in range(230)]
    many[30], many[120] = ping("Luce 1", ago(3.5)), ping("Luce 2", ago(2))
    one = house.at((NOW, many))
    assert one["errors"]["total"] == 2 and not one["errors"]["holes"] and len(house.instance.sent) >= 5
    # Too much for one reading: the rest at the next one, never green in the meantime.
    monkeypatch.setattr(analysis, "MAX_PARTS", 2)
    house = House(monkeypatch, tmp_path / "x")
    (tmp_path / "x").mkdir()
    house.at((ago(5), [ok(ago(30)), *(ok(ago(5)) + str(n) for n in range(9))]))
    one = house.at((NOW, many))
    assert one["status"]["level"] != "green" and one["errors"]["holes"]
    one = house.at((NOW, []), (NOW, []))
    assert one["errors"]["total"] == 2 and not one["errors"]["holes"]


@pytest.mark.parametrize("cursors", [True, False])
def test_the_same_error_is_counted_once(monkeypatch, tmp_path, cursors):
    house = House(monkeypatch, tmp_path)
    house.instance.cursors = cursors  # an older Supervisor does not tell the place
    lines = [ok(ago(30)), ping("Luce 1", ago(2)), ping("Luce 1", ago(2)), ping("Luce 1", ago(1.5))]
    for moment in (ago(1), ago(0.9), NOW):
        one = house.at((moment, lines), (moment, []))
        lines = []
        assert one["errors"]["total"] == 3
    # Also if the place is lost: the same lines are read again, not counted again.
    house.app._store.logs.clear()
    house.app._store.save(radio.epoch(NOW))
    assert house.at((NOW, []))["errors"]["total"] == 3


@pytest.mark.parametrize("hours, level, recent, older", [
    (23, "yellow", 1, 0), (25, "green", 0, 1), (24 * 7 - 1, "green", 0, 1), (24 * 7 + 1, "green", 0, 0)])
def test_errors_of_23_and_25_hours_ago(monkeypatch, tmp_path, hours, level, recent, older):
    house = House(monkeypatch, tmp_path)
    house.at((ago(hours - 0.2), [ok(ago(200)), ping("Luce 1", ago(hours)), ok(ago(hours - 0.1))]))
    one = house.at((NOW, [ok(ago(1))]))
    assert one["status"]["level"] == level
    assert (one["errors"]["total"], one["errors"]["before"]["total"]) == (recent, older)
    assert sum(sum(h["kinds"].values()) for h in one["errors"]["hours"]) == recent


@pytest.mark.parametrize("day, offsets", [("2026-10-25", (120, 60)), ("2026-03-29", (60, 120))])
def test_the_clock_changes(monkeypatch, day, offsets):
    rome = zoneinfo.ZoneInfo("Europe/Rome")
    monkeypatch.setattr(radio, "ZONE", rome)
    midnight = datetime.fromisoformat(day + "T00:00").replace(tzinfo=rome).timestamp()
    wall = lambda minutes: radio.local(midnight + minutes * 60)
    one, last = history.History(), None
    # One error every 20 minutes for 8 real hours, read every 40 minutes.
    for start in range(0, 480, 40):
        reader = read(*(ping("Luce 1", wall(m)) for m in (start, start + 20)))
        one.add(reader, midnight + (start + 30) * 60, bool(start))
    end = midnight + 470 * 60
    assert [round((e[0] - midnight) / 60) for e in one.events] == list(range(0, 480, 20))
    assert not one.holes(end)
    shown = one.result(end)
    assert shown["total"] == 24 and len(shown["hours"]) == 24
    assert [sum(h["kinds"].values()) for h in shown["hours"]][-8:] == [3] * 8
    names = [h["hour"][11:13] for h in shown["hours"]][-8:]
    assert names.count("02") == (2 if offsets[0] > offsets[1] else 0)
    # The whole log read again after the change, in one go: the same moments.
    again = history.History()
    again.add(read(*(ping("Luce 1", wall(m)) for m in range(0, 480, 20))), end, False)
    assert [e[0] for e in again.events] == [e[0] for e in one.events]


def test_what_is_saved(monkeypatch, tmp_path, caplog):
    house = House(monkeypatch, tmp_path)
    house.at((NOW, [ok(ago(30)), ping("Luce 1", ago(2)), ping("Luce 1", ago(1))]))
    text = (tmp_path / history.FILE_NAME).read_text("utf-8")
    data = json.loads(text)
    kept, = data["networks"].values()
    assert [e[1:] for e in kept["events"]] == [["timeout", "Luce 1", 1]] * 2
    assert "Failed to ping" not in text and "192.168" not in text
    assert not any(secret in text for secret in SECRETS)
    assert [p.name for p in tmp_path.iterdir()] == [history.FILE_NAME]  # no half files left
    # A broken file: it starts again, the app still works.
    for broken in ("{", "[]", '{"version":9}', text.replace('"timeout"', "7"),
                   text.replace(str(kept["cover"][0][0]), "1e400"), text.replace('"cover"', '"x"')):
        (tmp_path / history.FILE_NAME).write_text(broken, "utf-8")
        assert history.Store(tmp_path).networks == {}
    assert "cannot be read" in caplog.text
    assert history.Store(tmp_path / "missing").networks == {}
    history.Store(tmp_path / "missing").save(0)
    assert "cannot be saved" in caplog.text


def test_the_size_has_a_limit(tmp_path, monkeypatch):
    now, store = radio.epoch(NOW), history.Store(tmp_path)
    for name in range(history.MAX_NETWORKS + 3):
        one = store.network(str(name))
        one.cover, one.line = [[now - 6 * 86400, now]], now - name
    first = store.networks["0"]
    first.events = [[now - 500_000 + n * 10, "timeout", f"Luce {n}", 1] for n in range(50_000)]
    first.events += [[now, "r_none", "x", 1]] * 10
    store.save(now)
    assert len(store.networks) == history.MAX_NETWORKS and "14" not in store.networks
    assert len(first.events) == history.MAX_EVENTS and not any(e[1] == "r_none" for e in first.events)
    # What was thrown away is not covered any more.
    assert first.cover[0][0] == first.events[0][0]
    monkeypatch.setattr(history, "MAX_BYTES", 100_000)
    store.save(now)
    assert (tmp_path / history.FILE_NAME).stat().st_size <= 100_000
    assert history.Store(tmp_path).networks["0"].events[-1][2] == "Luce 49999"
    # Many notices weigh as one an hour.
    one = history.History()
    for n in range(300):
        one._put(now + n, "r_none", "x")
    assert one.events == [[now, "r_none", "x", 300]]


def test_zha_repetitions_are_added(monkeypatch):
    def entry(count, last):
        return [{"level": "warning", "messages": ["[0x1A2B:1:0x0006]: TXStatus.NWK_NO_ROUTE"], "count": count,
                 "first": radio.epoch(ago(5)), "last": radio.epoch(ago(last))}]

    one, devices = history.History(), radio.Devices([])
    for count, last, total in ((3, 4, 3), (3, 4, 3), (5, 1, 5), (1, 0.5, 6)):
        one.add_zha(entry(count, last), devices, radio.epoch(ago(last)), True)
        assert sum(e[3] for e in one.events) == total
    assert max(e[0] for e in one.events) == radio.epoch(ago(0.5))


def test_names_and_models(monkeypatch):
    unnamed = {**device(9, "0xa4c1380000000009"), "ieee_address": "0xa4c1380000000009",
               "definition": {"model": "TRVZB"}}
    comma = {**device(10, " Bagno , luce "), "model_id": "X"}
    topics = {**bridge(), "zigbee2mqtt/bridge/devices": json.dumps([*DEVICES, unnamed, comma])}
    logs = "\n".join([ok(ago(30)), ping("0xa4c1380000000009", ago(0.1)), ping(" Bagno , luce ", ago(0.2)), ok(NOW)])
    one, = seen(monkeypatch, topics=topics, logs=logs)["radios"]
    assert [d["name"] for d in one["errors"]["devices"]] == ["0xa4c1380000000009 (TRVZB)", "Bagno, luce"]
    assert one["status"]["say"][0][1] == "0xa4c1380000000009 (TRVZB)"
    assert {d["level"] for d in one["errors"]["devices"]} == {"red"}
    devices = radio.Devices([{"ieee": "00:11:22:33:44:55:66:77", "name": "", "address": 6699,
                              "coordinator": False, "model": "TRVZB"}])
    assert devices.show("0x1a2b") == "0x1a2b (TRVZB)" and devices.show("0x9999") == "0x9999"
    assert devices.show("00:11:22:33:44:55:66:77") == "00:11:22:33:44:55:66:77 (TRVZB)"


def test_the_chip_is_asked_or_remembered(monkeypatch, tmp_path):
    answer = {"text": json.dumps({"Info": {"model": "SLZB-06", "zb_hw": "CC2652P", "zb_version": 20240710}})}

    async def fetch(*_):
        if not answer["text"]:
            raise smlight.ConsoleError("simulated")
        return answer["text"]

    monkeypatch.setattr(smlight, "fetch", fetch)
    instance = Instance(topics=bridge(), dongles=[service("SLZB-06", ("192.168.1.12",), "S1")])

    async def chip(folder, ask):
        async with running(instance, folder) as (app, _, __):
            await app.analysis._look()
            if ask:
                await app.analysis._ask_chips()
            view = app.analysis.view()
            one, = view["radios"]
            assert (view["antennas"][0]["chip"], view["antennas"][0]["chip_later"]) == (one["chip"], one["chip_later"])
            return one["chip"], one["chip_later"]

    assert asyncio.run(chip(tmp_path, False)) == ("", True)
    assert asyncio.run(chip(tmp_path, True)) == ("CC2652P", False)
    assert asyncio.run(chip(tmp_path, False)) == ("CC2652P", False)  # after a restart
    answer["text"] = ""
    assert asyncio.run(chip(None, True)) == ("", False)  # asked, without an answer: not detected
    assert radio_page.TEXTS["it"]["chip_later"] == "avvia l'analisi per rilevarlo"


def long_log(hours, start=False):
    """One line a minute, with an error every hour and a half. NOW is the end."""
    lines = [ok(ago(hours) + timedelta(minutes=n)) for n in range(int(hours * 60) + 1)]
    for n in range(45, len(lines), 90):
        lines[n] = ping(f"Luce {n // 90 % 7 + 1}", ago(hours) + timedelta(minutes=n))
    return lines


@pytest.mark.parametrize("hours, level, known", [
    (40, "yellow", 24), (9.5, "yellow", 9)])  # longer than a day, or shorter: up to its first line
def test_the_first_reading_goes_back(monkeypatch, tmp_path, hours, level, known):
    monkeypatch.setattr(supervisor, "LOG_LINES", 200)
    monkeypatch.setattr(analysis, "MAX_PARTS", 20)
    house, lines = House(monkeypatch, tmp_path), long_log(hours)
    one = house.at((NOW, lines))
    real = [n for n in range(45, len(lines), 90) if hours * 60 - n <= 24 * 60]
    assert one["errors"]["total"] == len(real) and one["status"]["level"] == level
    assert not one["errors"]["holes"]
    kept, = house.app._store.networks.values()
    begin, end = kept.cover[0]
    assert len(kept.cover) == 1 and end == radio.epoch(NOW)
    assert known <= (end - begin) / 3600 < known + 4  # no further than the part with the 24 hours
    moments = [e[0] for e in kept.events]
    assert moments == sorted(set(moments))  # none twice, in order
    assert all(h["missing"] is False for h in one["errors"]["hours"][-9:])
    # Only once: the next readings, also after a restart, only read the new lines.
    house.instance.sent.clear()
    assert house.at((NOW, []))["errors"]["total"] == len(real)
    assert house.instance.sent == [5]


def test_going_back_is_resumed(monkeypatch, tmp_path):
    monkeypatch.setattr(supervisor, "LOG_LINES", 200)
    monkeypatch.setattr(analysis, "MAX_PARTS", 2)  # then the app is closed
    house = House(monkeypatch, tmp_path)
    assert house.at((NOW, long_log(40)))["status"]["say"][-1][0] == "w_collect"
    kept, = json.loads((tmp_path / history.FILE_NAME).read_text("utf-8"))["networks"].values()
    assert len(kept["cover"]) == 1 and 9 < (kept["cover"][0][1] - kept["cover"][0][0]) / 3600 < 11
    for minutes in (10, 20, 30):
        one = house.at((NOW + timedelta(minutes=minutes), [ok(NOW + timedelta(minutes=minutes))]))
    assert one["errors"]["total"] == 16 and not one["errors"]["holes"] and one["errors"]["settled"]
    # What was not yet read is already overwritten: it stops there, and never says 24 hours.
    lost = House(monkeypatch, tmp_path / "x")
    (tmp_path / "x").mkdir()
    lost.at((NOW, long_log(40)))
    lost.forget(2300)
    one = lost.at((NOW + timedelta(minutes=10), [ok(NOW + timedelta(minutes=10))]))
    assert not one["errors"]["settled"] and one["errors"]["total"] == 7
    assert lost.app._store.logs[Z2M["slug"]]["back"] is None


def test_going_back_keeps_firmware_and_holes(monkeypatch, tmp_path):
    monkeypatch.setattr(supervisor, "LOG_LINES", 100)
    monkeypatch.setattr(analysis, "MAX_PARTS", 20)
    house = House(monkeypatch, tmp_path)
    house.at((ago(20), [ok(ago(21)), ping("Luce 1", ago(20.5))]))
    house.instance.cursors = True
    house.app._store.logs.clear()  # the place reached is lost, the old lines are still there
    house.app._store.save(radio.epoch(ago(20)))
    one = house.at((NOW, [ok(ago(20) + timedelta(minutes=n)) for n in range(1, 1201)]))
    assert one["errors"]["total"] == 1 and not one["errors"]["holes"]
    kept, = house.app._store.networks.values()
    assert len(kept.cover) == 1 and round((kept.cover[0][1] - kept.cover[0][0]) / 3600) == 21
    # The start is in a part of the log, the new firmware in the next one.
    now, one = radio.epoch(NOW), history.History()
    one.add(read(ok(ago(1)), ok(NOW)), now, False)
    one.firmware = "new"
    back = {"from": radio.epoch(ago(1)), "fw": ["new", radio.epoch(ago(1)) + 5]}
    start = f"[{ago(1.01):%Y-%m-%d %H:%M:%S}] info: \tz2m: Starting Zigbee2MQTT version 2.7.0 (commit #x)"
    coordinator = (f"[{ago(3):%Y-%m-%d %H:%M:%S}] info: \tz2m: Coordinator firmware version: "
                   '\'{"meta":{"revision":20230507},"type":"ZStack3x0"}\'')
    assert one.add_before(read(ok(ago(4)), coordinator, start), now, back)
    assert [e[1] for e in one.events] == ["firmware"] and one.cover == [[radio.epoch(ago(4)), now]]


def test_the_last_analysis_after_a_restart(monkeypatch, tmp_path):
    points = [ap("Casa", 6, 90), ap("Casa", 11, 40, "aa:bb:cc:00:00:02"), ap("", 1, 55, "12:34:56:78:9a:bc")]
    instance = Instance(points=points, topics=bridge(channel=17, rates={1: 0.5, 2: 0.1}),
                        logs="\n".join([ok(ago(30)), ping("Luce 1", ago(2)), ok(NOW)]))
    monkeypatch.setattr(analysis, "clock", lambda: NOW)

    async def scenario(start):
        async with running(instance, tmp_path) as (app, session, url):
            if start:
                async with session.post(url + "/radio/start", headers=WRITE) as answer:
                    assert answer.status == 200
                await until(lambda: not app.analysis._step, 20)
                # Saved as soon as it ends, before the user writes anything.
                assert history.Store(tmp_path).last["finished"] == radio.epoch(NOW)
                async with session.post(url + "/radio/manual", headers=WRITE, json={
                        "channels": {"thread": 25}, "networks": [{"channel": 3, "width": None}]}) as answer:
                    assert answer.status == 200
            else:
                await app.analysis._look()
            async with session.get(url + "/radio/data", headers=ADMIN) as answer:
                return await answer.json()

    before = asyncio.run(scenario(True))
    assert before["finished"] == radio.epoch(NOW) and before["wifi"]["measured"] == 5
    monkeypatch.setattr(analysis, "clock", lambda: NOW + timedelta(seconds=1))
    scans = instance.scans
    after = asyncio.run(scenario(False))
    assert instance.scans == scans  # remembered, not measured again
    for part in ("finished", "wifi", "own", "thread_channel", "antennas"):
        assert after[part] == before[part]
    for part in ("diagnosis", "suspect", "talk"):
        assert after["radios"][0][part] == before["radios"][0][part]
    file = tmp_path / history.FILE_NAME
    text = file.read_text("utf-8")
    for address in ("aa:bb", "a:bb:cc:00:00", "12:34:56", "2:34:56"):
        assert address not in text  # the names of the networks, never their addresses
    # A broken analysis does not lose the errors; the file of 1.4.0 has none.
    data = json.loads(text)
    for last in ({**data["last"], "measured": 99}, {**data["last"], "networks": [1]}, [], None):
        file.write_text(json.dumps({**data, "last": last}), "utf-8")
        store = history.Store(tmp_path)
        assert store.last == {} and len(store.networks) == 1
    del data["last"], data["talk"]
    file.write_text(json.dumps(data), "utf-8")
    after = asyncio.run(scenario(False))
    assert after["finished"] == 0 and after["radios"][0]["errors"]["total"] == 1


def test_only_places_given_by_the_supervisor():
    class Session:
        def request(self, *_, **__):
            raise AssertionError("a request left")

    reader = supervisor.Reader(Session(), TOKEN)
    reader._names = {"logs": {"a_zigbee2mqtt"}}
    for cursor in ("", "x:0:1", "a\r\nX: y", "s=1 "):
        with pytest.raises(supervisor.NotAllowed):
            asyncio.run(reader.log("a_zigbee2mqtt", print, (cursor, 0)))


def test_never_only_the_colour():
    css, script = ((APP / "ui" / n).read_text("utf-8") for n in ("extra.css", "radio.js"))
    marks = re.findall(r'\.light\.(\w+)::before\{content:"(.)"', css)
    assert {m[0] for m in marks} == set(radio.LEVELS) and len({m[1] for m in marks}) == 4
    for lang in pages.TEXTS:
        assert len({pages.TEXTS[lang][f"light_{x}"] for x in radio.LEVELS}) == 4
        assert len({radio_page.TEXTS[lang][f"l_{x}"] for x in radio.LEVELS}) == 4
    italian = radio_page.TEXTS["it"]
    assert [italian[f"l_{x}"] for x in ("red", "yellow", "green", "grey")] == [
        "C'è un problema", "Da controllare", "Tutto bene", "Dati insufficienti"]
    assert "light(s.level, t(" in script and 'class: "alarm"' in script


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_the_page_says_name_and_time():
    # The page's own function: a text also has a method called "at", as the times do.
    said = re.search(r"  const said = .*?\n.*?;\n", (APP / "ui/radio.js").read_text("utf-8"))[0]
    program = f"""const t = (key, ...values) => [key, ...values].join("|");
const moment = v => "T" + v, duration = v => "D" + v;
{said}
console.log([["w", "PRESA", {{at: "7:39"}}], ["w", "", 3], ["w", {{for: 0}}]].map(said).join(" "))"""
    done = subprocess.run(["node", "-e", program], capture_output=True, text=True, timeout=30)
    assert done.stdout.strip() == "w|PRESA|T7:39 w|some_device||3 w|D0".replace("||", "|"), done.stderr


def test_contrast_in_both_themes():
    model, extra = ((APP / "ui" / n).read_text("utf-8") for n in ("model.css", "extra.css"))

    def light_of(colour):
        parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = (p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    def contrast(a, b):
        high, low = sorted((light_of(a), light_of(b)), reverse=True)
        return (high + 0.05) / (low + 0.05)

    ink = re.findall(r"--ink:(#\w{6})", model)[:2]
    for theme, card in enumerate(("#ffffff", "#142232")):
        colours = dict(re.findall(r"--([\w-]+):(#\w{6})", re.findall(r":root\{([^}]*--red:[^}]*)\}", extra)[theme]))
        for level in radio.LEVELS:
            assert contrast(colours[level], colours[f"{level}-bg"]) >= 4.5, (theme, level)
            assert contrast(ink[theme], colours[f"{level}-bg"]) >= 7, (theme, level)
            assert contrast(colours[level], card) >= 4.5, (theme, level)
        for bar in ("red-bar", "yellow-bar"):
            assert contrast(colours[bar], card) >= 3, (theme, bar)


# --------------------------------------------------------------------------------- page


def test_texts():
    english = radio_page.TEXTS["en"]
    script, python = (APP / "ui/radio.js").read_text("utf-8"), (APP / "radio.py").read_text("utf-8")
    whys = set(re.findall(r'"(no_\w+|denied|format|empty|which_log|few|zha|nobody|write_channel|not_yet|version2|wait)"',
                          (APP / "analysis.py").read_text("utf-8")))
    needed = {f"why_{w}" for w in whys} | set(re.findall(r'\bt\("(\w+[^_])"', script))
    needed |= set(re.findall(r'"([pasnrwd]_\w+)"', python))
    needed |= {f"l_{x}" for x in radio.LEVELS} | {"in_hour", "older"}
    needed |= {f"c_{c}" for c in re.findall(r'cause\("(\w+)"', python)}
    needed |= {f"since_{w}" for w in ("restart", "firmware", "log", "day")} | {"advice", "later"}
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
    assert radio_page.ICON.split(">", 1)[1] in page.split("<h1>")[1].split("</h1>")[0]


BOX_WORDS = {
    "it": ("Analisi radio", "Cerca cosa può disturbare la tua rete Zigbee. Legge soltanto, non cambia niente.",
           "Apri l'analisi", "Ultima analisi: {0}", "Nessuna analisi fatta."),
    "en": ("Radio analysis", "Looks for what may disturb your Zigbee network. It only reads, it changes nothing.",
           "Open the analysis", "Last analysis: {0}", "No analysis done yet."),
    "de": ("Funkanalyse", "Sucht, was dein Zigbee-Netz stören kann. Sie liest nur und ändert nichts.",
           "Analyse öffnen", "Letzte Analyse: {0}", "Noch keine Analyse gemacht."),
}


@pytest.mark.parametrize("lang", list(pages.TEXTS))
def test_box_in_the_list(lang):
    """Under the dongles and above the other app, with the same look: no button at the top any more."""
    async def scenario():
        async with running(Instance()) as (_, session, url):
            async with session.get(url + "/", headers={**ADMIN, "Accept-Language": lang}) as answer:
                return await answer.text()

    home = asyncio.run(scenario())
    places = [home.index(x) for x in ('id="list"', 'id="searching"', 'id="analysis"', 'id="router"', "<footer>")]
    assert places == sorted(places)
    assert home.count(f'href="{INGRESS}/radio"') == 1 and home.index(f'href="{INGRESS}/radio"') > places[2]
    box = home[places[2]:places[3]]
    for word in BOX_WORDS[lang][:3]:
        assert f">{html.escape(word)}</" in box
    said = json.loads(re.search(r"const ANALYSIS=(.*);", box)[1])
    assert (said["finished"], said["none"]) == BOX_WORDS[lang][3:]
    assert said["last"] == {"locked": False, "finished": 0.0, "level": ""}
    assert said["levels"] == {x: radio_page.TEXTS[lang][f"l_{x}"] for x in radio.LEVELS}
    assert radio_page.ICON in box and 'data-part="locked" hidden' in box and 'data-part="open">' in box
    assert not re.search(r"innerHTML|fetch\(|setInterval", radio_page.BOX_SCRIPT)
    css = (APP / "ui/extra.css").read_text("utf-8")  # one look for both: no rule only for this box
    assert "#router,#analysis" in css and "#analysis" not in css.replace(":is(#router,#analysis)", "")


def test_without_the_donation_only_the_colour(monkeypatch):
    """The page, its data and its commands are refused by the server, not only hidden."""
    monkeypatch.setattr(analysis, "clock", lambda: NOW)

    async def scenario():
        instance = Instance(topics=bridge(), logs=real_log(1, 2, 3), dongles=[service("SLZB-06", ("192.168.1.12",), "S1")])
        async with running(instance, donated=False) as (app, session, url):
            app.analysis.start()
            await until(lambda: not app.analysis._step)
            for method, path in (("GET", "/radio"), ("GET", "/radio/data"), ("POST", "/radio/start"), ("POST", "/radio/manual")):
                async with session.request(method, url + path, headers=WRITE, json=None if method == "GET" else {}) as answer:
                    text = await answer.text()
                    assert answer.status == 403, path
                    assert "Luce 3" not in text and "Zigbee2MQTT" not in text and "const TEXT" not in text
                    if path == "/radio":
                        assert "Donazione di 5 €" in text or "Donation of €5" in text
                        assert f'href="{INGRESS}/donation?add=radio"' in text
            assert instance.scans == 0 and app.analysis.last() == {"locked": True}
            async with session.get(url + "/list", headers=ADMIN) as answer:
                found = await answer.json()
            assert found["analysis"] == {"locked": True}
            one, = found["items"]
            assert one["light"] == "red" and one["radio"] == f"{INGRESS}/donation?add=radio"
            assert "Luce 3" not in json.dumps(found)
            async with session.get(url + "/", headers={**ADMIN, "Accept-Language": "it"}) as answer:
                home = await answer.text()
            box = home[home.index('id="analysis"'):home.index('id="router"')]
            assert '<div class="part" data-part="locked">' in box and '<div class="part" data-part="open" hidden>' in box
            assert "🔒 <b>Donazione di 5 €</b>" in box and "Sblocca con una donazione" in box
            assert f'href="{INGRESS}/donation?add=radio"' in box

    asyncio.run(scenario())


def test_box_shows_the_saved_result_and_starts_nothing(monkeypatch, tmp_path):
    monkeypatch.setattr(analysis, "clock", lambda: NOW)
    bad = Instance(topics=bridge(), logs=real_log(1, 2, 3), points=[ap()], zha={"config_entries/get": []})

    async def look(session, url, headers=ADMIN):
        async with session.get(url + "/", headers=headers) as answer:
            home = await answer.text()
        async with session.get(url + "/list", headers=headers) as answer:
            return home, (await answer.json()).get("analysis")

    async def scenario(instance, start=False):
        async with running(instance, tmp_path) as (app, session, url):
            if start:
                async with session.post(url + "/radio/start", headers=WRITE) as answer:
                    assert answer.status == 200
                await until(lambda: not app.analysis._step, 20)
            instance.scans = 0
            home, last = await look(session, url)
            assert json.loads(re.search(r"const ANALYSIS=(.*);", home)[1])["last"] == last
            await until(lambda: not app.analysis._step)
            assert instance.scans == 0 and app.analysis.last() == last
            for groups in ({}, {"X-Remote-User-Groups": ""}):  # not surely an administrator
                other = {k: v for k, v in ADMIN.items() if k != "X-Remote-User-Groups"} | groups
                async with session.get(url + "/list", headers=other) as answer:
                    assert answer.status == 403 or "analysis" not in await answer.json()
            return last

    assert asyncio.run(scenario(bad)) == {"locked": False, "finished": 0.0, "level": ""}  # opening the list is not an analysis
    done = {"locked": False, "finished": radio.epoch(NOW), "level": "red"}
    assert asyncio.run(scenario(bad, start=True)) == done
    # Restarted, and now all is well: until a new analysis it shows the saved one, with its date.
    monkeypatch.setattr(analysis, "clock", lambda: NOW + timedelta(days=3))
    assert asyncio.run(scenario(Instance(topics=bridge(), logs=real_log()))) == done
    # The files of the versions before have no result: only the date. A wrong one is refused.
    file = tmp_path / history.FILE_NAME
    data = json.loads(file.read_text("utf-8"))
    file.write_text(json.dumps({**data, "last": {**data["last"], "level": "<b>"}}), "utf-8")
    assert history.Store(tmp_path).last == {}
    del data["last"]["level"]
    file.write_text(json.dumps(data), "utf-8")
    assert asyncio.run(scenario(bad)) == {**done, "level": ""}


def test_box_has_the_worst_network(monkeypatch):
    monkeypatch.setattr(analysis, "clock", lambda: NOW)

    async def scenario(entries):
        instance = Instance(topics=bridge(), logs=real_log(), zha={"config_entries/get": entries})
        async with running(instance) as (app, session, url):
            async with session.post(url + "/radio/start", headers=WRITE):
                await until(lambda: not app.analysis._step, 20)
            return app.analysis.last()["level"], {r["status"]["level"] for r in app.analysis.view()["radios"]}

    assert asyncio.run(scenario([])) == ("green", {"green"})
    assert asyncio.run(scenario([IGNORED])) == ("green", {"green"})
    assert asyncio.run(scenario([BROKEN])) == ("red", {"green", "red"})
