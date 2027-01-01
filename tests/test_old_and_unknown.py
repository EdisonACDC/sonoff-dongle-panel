"""Consoles of older SONOFF firmware, and dongles whose page is not a known console.

The pages are small copies of what matters in the official firmware files. No real device
is contacted.
"""

import asyncio
import json
import time

import aiohttp
import pytest
from test_panel import (  # noqa: F401
    CONSOLE,
    DONGLE,
    INGRESS,
    PAGE_ID,
    FakeDongle,
    House,
    echo,
    first,
    loopback,
    needs_nginx,
    read,
    service,
    until,
)

import discovery
import pages
import panel
import radio
import relay
import sonoff

NEW_WS = "`${p}${window.location.host}/api/ws`"
OLD_WS = "`ws://${window.location.hostname}/api/ws`"
V109 = CONSOLE.replace(NEW_WS, OLD_WS)  # 1.0.9: only the address is different
V105 = V109.replace("<title>Dongle-M<", "<title>Zigbee Dongle-M<")  # 1.0.5 to 1.0.8
OTHER = "<html><head><title>Printer</title><script src='/js/app.js?k=1'></script></head></html>"
UNKNOWN = {"it": "Trovata, ma la sua console non è ancora supportata.",
           "en": "Found, but its console is not supported yet.",
           "de": "Gefunden, aber die Konsole wird noch nicht unterstützt."}


def answer(text=OTHER, status=200, server="", kind="text/html", whole=True):
    return sonoff.Answer(status, server, kind, text, len(text.encode()), whole)


@pytest.fixture(autouse=True)
def fast(monkeypatch, loopback):  # noqa: F811
    monkeypatch.setattr(panel, "RETRY_SECONDS", 0.2)
    monkeypatch.setattr(panel, "RECHECK_SECONDS", 0.5)
    monkeypatch.setattr(panel, "CHECK_SECONDS", 0.2)


# --------------------------------------------------------------------------- units


def test_old_consoles_are_adapted():
    assert OLD_WS in V105 and NEW_WS not in V105
    base = f"{INGRESS}/d/{DONGLE.id}"
    for console in (V105, V109):
        assert sonoff.failed_checks(answer(console)) == []
        assert sonoff.model_of(console) == "Dongle-M"
        page = sonoff.adapt(console, INGRESS, DONGLE, PAGE_ID)
        # The port is kept, and "wss" is used when Home Assistant is opened with https.
        assert ('`${window.location.protocol==="https:"?"wss":"ws"}://${window.location.host}'
                f"{base}/api/ws?page={PAGE_ID}`") in page
        assert OLD_WS not in page
        # Everything else is adapted as in 2.x.
        new = sonoff.adapt(CONSOLE, INGRESS, DONGLE, PAGE_ID)
        assert page.split("/api/ws")[1] == new.split("/api/ws")[1]


def test_new_console_is_adapted_as_before():
    page = sonoff.adapt(CONSOLE, INGRESS, DONGLE, PAGE_ID)
    assert f"`${{p}}${{window.location.host}}{INGRESS}/d/{DONGLE.id}/api/ws?page={PAGE_ID}`" in page
    assert "wss" not in page


@pytest.mark.parametrize(
    ("found", "failed"),
    [
        (answer(CONSOLE, 503), ["HTTP status 200"]),
        (answer("", 302), ["HTTP status 200"]),
        (answer(CONSOLE, whole=False), ["page size"]),
        (answer(" \n"), ["page not empty"]),
        (answer(OTHER), ["console title", "WebSocket address"]),
        (answer(CONSOLE.replace("Dongle-M<", "Router<")), ["console title"]),
        (answer(CONSOLE.replace("/api/ws", "/socket")), ["WebSocket address"]),
        (answer(CONSOLE.replace("<head>", "<head class=x>")), ["<head>"]),
    ],
)
def test_failed_checks(found, failed):
    assert sonoff.failed_checks(found) == failed
    if found.status == 200 and found.whole:
        with pytest.raises(sonoff.UnsupportedConsole):
            sonoff.adapt(found.text, INGRESS, DONGLE, PAGE_ID)


def test_details_say_nothing_private():
    dongle = discovery.Dongle("sonoff:SN99ABZZ77", "Dongle-M_3A7F", "192.168.1.77")
    text = (
        "<html><head><title>Dongle-M_3A7F 192.168.1.77 AA:BB:CC:DD:EE:0F &lt;SN99abzz77&gt;\n"
        "aabbccddee0f 10.1.2.3 fe80::1:2 AA-BB-CC-DD-EE-0F</title>"
        '<script src="http://192.168.1.77/js/main_3A7F.js?token=secret"></script>'
        "<script type=module src=/a/vendor.js></script><script>password='secret'</script>"
        "</head><body>secret page</body></html>"
    )
    found = answer(text, server="ESP32 (192.168.1.77)", kind="text/html; charset=utf-8")
    details = sonoff.details(found, sonoff.failed_checks(found), dongle, "1.7.2")
    for private in ("3A7F", "192.168", "10.1.2.3", "SN99", "AA:BB", "AA-BB", "aabbcc", "fe80",
                    "secret", "token"):
        assert private.lower() not in details.lower(), private
    assert details.splitlines()[0] == "Remote Dongle Mirror 1.7.2"
    for line in ("HTTP status: 200", "Content-Type: text/html; charset=utf-8",
                 f"Page size: {len(text)} bytes", "Scripts inside the page: 1"):
        assert line in details.splitlines()
    assert "vendor.js" in details and "Server: ESP32" in details
    assert "Failed checks: WebSocket address" in details
    # Without a serial number the whole announced name is the key.
    nameless = discovery.Dongle("sonoff:SONOFF Dongle-M_Attic._zigbee", "Dongle-M_Attic", "10.0.0.2")
    found = answer("<title>Dongle-M_Attic</title>")
    assert "attic" not in sonoff.details(found, ["x"], nameless, "1").lower()
    # Nothing at all, and a page that tries to be long or to add lines.
    empty = sonoff.details(answer("", 404, kind=""), ["HTTP status 200"], dongle, "1")
    assert "Title: -" in empty and "Script files: -" in empty and "HTTP status: 404" in empty
    long = sonoff.details(answer("<title>" + "x\n" * 9999 + "</title>" + "<script src=/b.js>" * 99),
                          ["x"], dongle, "1")
    assert len(long) < 900 and len(long.splitlines()) == 9


def test_registry_keeps_and_checks_again():
    registry = panel.Registry(panel.MIRRORS)
    registry.handle_event({"add": [service()]})
    (dongle,) = registry.unverified()
    dongle.details, dongle.retry_at = "x", time.monotonic() + 60
    assert registry.listed() == [dongle] and not registry.unverified() and not registry.usable()
    # Announced again, for example after a restart: looked at now.
    registry.handle_event({"add": [service()]})
    assert registry.unverified() == [dongle]
    registry.set_manual("dongle.local", "192.168.1.5")
    assert [d.name for d in registry.unverified()] == ["dongle.local"] and not registry.usable()


def test_pages_in_every_language():
    dongle = discovery.Dongle("S1", "Dongle-M_X", "192.168.1.10", details="</script><b>x")
    (item,) = pages.list_items(INGRESS, [(dongle, True)], {}, {dongle.id: "green"})
    assert item["open"] == "" and item["light"] == "green" and item["state"] == "online"
    for lang, text in pages.TEXTS.items():
        page = pages.list_page(lang, INGRESS, [item])
        assert text["unknown_note"].startswith(UNKNOWN[lang]) and text["copy_details"] in page
        assert "<b>x" not in page
        assert text["auto_unsupported"] in pages.message_page(lang, "unsupported", "/s")
    (known,) = pages.list_items(INGRESS, [(DONGLE, True)], {})
    assert known["details"] == "" and known["open"] == f"{INGRESS}/d/{DONGLE.id}/"


# ---------------------------------------------------------------------- end to end


async def announce(house, name="SONOFF Dongle-M_TEST", ip="127.0.0.1", serial="S1"):
    """Like House.announce, for dongles that will not be verified."""
    await until(lambda: house.ha_clients)
    event = {"add": [service(name, [ip], serial)]}
    await house.ha_clients[0].send_json({"id": 1, "type": "event", "event": event})
    await until(lambda: any(d.ip == ip and (d.verified or d.details)
                            for d in house.app.registry.listed()))


async def refused(house, item):
    """Nothing of an unknown page reaches the browser, and no WebSocket is opened."""
    assert item["open"] == "" and item["details"]
    base = f"/d/{item['id']}/"
    status, page = await house.get(base + "console")
    assert status == 200 and "Console non riconosciuta" in page
    assert "Printer" not in page and "app.js" not in page
    async with house.browser.get(
        f"{house.front}{base}api/ws?page={PAGE_ID}",
        headers={"Connection": "Upgrade", "Upgrade": "websocket", "Sec-WebSocket-Version": "13",
                 "Sec-WebSocket-Key": "AAAAAAAAAAAAAAAAAAAAAA=="},
    ) as response:
        assert response.status != 101


@needs_nginx
@pytest.mark.parametrize("version", ["1.0.5", "1.0.7", "1.0.9", "2.0.0"])
def test_console_of_every_firmware(tmp_path, version):
    console = {"1.0.5": V105, "1.0.7": V105, "1.0.9": V109, "2.0.0": CONSOLE}[version]
    dongle = FakeDongle("pw", console, text_frames=version == "1.0.5")
    wanted = aiohttp.WSMsgType.TEXT if version == "1.0.5" else aiohttp.WSMsgType.BINARY

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}) as house:
            await announce(house)
            item = (await house.list())["Dongle-M_TEST"]
            assert item["model"] == "Dongle-M" and item["open"] and not item["details"]
            ws = await house.open()
            assert (await first(ws))["passwordRequired"] is True  # its own login
            # Restart, update and backup reach the dongle as the console sent them.
            for method in ("Device.Reboot", "Device.UploadEsp32Firmware", "Device.DownloadBackup"):
                await ws.send_json({"method": method, "seq": 7, "chunk": 1, "chunkTotal": 2})
                assert (await read(ws))["method"] == method
            assert next(iter(house.app._relays.values())).updating
            await ws.close()
            await until(lambda: not dongle.open)
            # Automatic login: each firmware only understands its own kind of message.
            house.app.options.logins["dongle-m_test"] = relay.AutoLogin("pw")
            ws = await house.open()
            message = await asyncio.wait_for(ws.receive(), 12)
            assert message.type is wanted
            assert json.loads(message.data)["data"]["passwordRequired"] is False
            assert dongle.logins == [True]
            await echo_after_greeting(ws)
            await ws.close()

    asyncio.run(scenario())


async def echo_after_greeting(ws):
    assert (await read(ws))["method"] == "Device.InfoNotify"
    await echo(ws)


@needs_nginx
@pytest.mark.parametrize(
    ("console", "status", "failed"),
    [(OTHER, 200, "console title, WebSocket address"), ("", 200, "page not empty"),
     (CONSOLE, 500, "HTTP status 200"), ("", 302, "HTTP status 200")],
    ids=["unknown", "empty", "error", "redirect"],
)
def test_listed_and_recovers_by_itself(tmp_path, caplog, console, status, failed):
    dongle = FakeDongle(console=console)
    dongle.status = status

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}) as house:
            await announce(house)
            item = (await house.list())["Dongle-M_TEST"]
            assert item["state"] == "online" and item["ip"] == "127.0.0.1"
            assert f"Failed checks: {failed}" in item["details"]
            assert f"HTTP status: {status}" in item["details"]
            assert "127.0.0.1" not in item["details"] and "TEST" not in item["details"]
            await refused(house, item)
            await until(lambda: len(dongle.seen) >= 4)  # it keeps looking...
            assert caplog.text.count("console is not supported") == 1  # ...but says it once
            # After an update of the firmware its console is there.
            dongle.console, dongle.status = CONSOLE, 200
            await until(house.app.registry.usable)
            item = (await house.list())["Dongle-M_TEST"]
            assert item["open"] and item["details"] == ""
            await first(await house.open())

    asyncio.run(scenario())
    assert {(method, path.split("?")[0]) for method, path, _ in dongle.seen} == {
        ("GET", "/"), ("GET", "/api/ws")}


@needs_nginx
def test_another_device_takes_the_address(tmp_path):
    dongle = FakeDongle()

    async def scenario():
        async with House(tmp_path, {"127.0.0.1": dongle}) as house:
            await announce(house)
            assert (await house.list())["Dongle-M_TEST"]["open"]
            base = house.base()
            dongle.console = OTHER
            status, page = await house.get(base + "console")
            assert "Console non riconosciuta" in page and "Printer" not in page
            await refused(house, (await house.list())["Dongle-M_TEST"])
            # A dongle that only fails for a moment is not taken for another device.
            dongle.console = CONSOLE
            await until(house.app.registry.usable)
            dongle.status = 503
            assert "non risponde" in (await house.get(base + "console"))[1]
            assert (await house.list())["Dongle-M_TEST"]["open"]

    asyncio.run(scenario())


@needs_nginx
def test_two_dongles_one_unknown(tmp_path):
    async def scenario():
        fakes = {"127.0.0.1": FakeDongle(), "127.0.0.2": FakeDongle(console=OTHER)}
        async with House(tmp_path, fakes) as house:
            await announce(house)
            await announce(house, "SONOFF Dongle-M_3A7F", "127.0.0.2", "S2")
            items = await house.list()
            assert list(items) == ["Dongle-M_3A7F", "Dongle-M_TEST"]
            await refused(house, items["Dongle-M_3A7F"])
            ws = await house.open()
            await first(ws)
            await echo(ws)

    asyncio.run(scenario())


@needs_nginx
@pytest.mark.parametrize("console", [CONSOLE, V105, OTHER], ids=["2.x", "1.x", "unknown"])
def test_address_in_the_options(tmp_path, console):
    async def scenario():
        fake = {"127.0.0.1": FakeDongle(console=console)}
        async with House(tmp_path, fake, host="127.0.0.1") as house:
            registry = house.app.registry
            await until(lambda: any(d.verified or d.details for d in registry.listed()))
            (item,) = (await house.list()).values()
            if console == OTHER:
                assert item["state"] == "online"
                return await refused(house, item)
            assert item["model"] == "Dongle-M" and not item["details"]
            await first(await house.open(await house.load(f"/d/{item['id']}/console")))

    asyncio.run(scenario())


def test_state_of_the_network_works_for_it_too():
    """The radio analysis and the colours start from the list, not from the console."""
    import analysis

    registry = panel.Registry(panel.MIRRORS)
    registry.handle_event({"add": [service("SONOFF Dongle-M_3A7F", ["192.168.1.77"])]})
    (dongle,) = registry.listed()
    dongle.details = "x"
    found = analysis.Analysis.__new__(analysis.Analysis)
    found._registry = registry
    for port in ("tcp://192.168.1.77:6638", "tcp://Dongle-M_3A7F.local:6638"):
        assert found._antenna(port) == (dongle.id, "network")
    found.refresh = lambda: None
    found._radios = lambda: [{"port": "tcp://192.168.1.77:6638"}]
    found._status = lambda *_: {"level": "green"}
    assert "green" in radio.LEVELS and found.lights() == {dongle.id: "green"}
