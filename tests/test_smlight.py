"""Tests of the SMLIGHT mirror with a fake dongle. No real device is contacted."""

import asyncio
import json
import re
import secrets

import aiohttp
import pytest
from aiohttp import web
from yarl import URL

from test_panel import INGRESS, FakeDongle, House, first, free_port, loopback, needs_nginx, until

import pages
import panel
import smlight
import sonoff

# The Zigbee ports are fixed: a different address keeps parallel runs apart.
IP = "127.{}.{}.{}".format(*(1 + secrets.randbelow(250) for _ in range(3)))
INDEX = (
    '<!DOCTYPE html><html lang="en"> <head> <link href="/css/merged.css?v=x" rel="stylesheet"/>'
    '</head><body><a class="nav-link" href="/mode">Mode</a><use xlink:href="/icons.svg#a"/>'
    '<script type="module" src="/js/functions.js?v=x"></script></body></html>'
)
FUNCTIONS = (
    'fetch("https://updates.smlight.tech/x.php?os=v3.4.8&f=1");'
    'events=new EventSource("/events");window.history.pushState("",document.title,e);'
    'loadPage(document.location.pathname);window.location="/logout";'
    'if("/mode"==window.location.pathname){location.reload()}'
    "const a=window.location.host,b=`tcp://${window.location.hostname}:1`;"
    'localStorage.getItem("x");await(import("https://updates.smlight.tech/a.js"));'
)
FILES = {
    "functions.js": FUNCTIONS,
    "httpApi.js": 'const apiLink="/api2?action=";$.post(`/fileUpload?customName=${e}`)',
    "webAuth.js": 'fetch("/auth/challenge");r.headers.get("X-Auth-Challenge");'
    'document.cookie="SLZB_UI=1; Path=/";location.replace("/")',
}


class FakeSlzb:
    """Records every request. The session is told by a cookie, or by address."""

    def __init__(self, by_address=False):
        self.by_address, self.files, self.seen = by_address, dict(FILES), []
        self.sessions, self.address_open, self.drop = set(), False, False
        self.streams, self.partial = [], 0

    def app(self):
        app = web.Application(client_max_size=64 * 1024 * 1024)
        app.router.add_route("*", "/{path:.*}", self.handle)
        return app

    def logged(self, request):
        return self.address_open if self.by_address else request.cookies.get("SID") in self.sessions

    async def handle(self, request):
        self.partial += 1
        body = await request.read()
        self.partial -= 1
        self.seen.append((request.method, request.path_qs, dict(request.headers), body))
        path = request.path
        if self.drop and path == "/api2":
            request.transport.abort()
            return web.Response()
        if path == "/":
            return web.Response(text=INDEX, content_type="text/html")
        if path.startswith("/js/"):
            text = self.files.get(path[4:], "export const x=1;")
            return web.Response(text=text, content_type="application/javascript")
        if path == "/auth/challenge":
            return web.Response(
                status=401,
                headers={"X-Auth-Challenge": 'Digest nonce="n"', "WWW-Authenticate": "Digest"},
            )
        if path == "/login" and request.method == "POST":
            if request.headers.get("Authorization") != "Digest good":
                return web.Response(status=401)
            response = web.Response(text="ok")
            if self.by_address:
                self.address_open = True
            else:
                sid = secrets.token_hex(4)
                self.sessions.add(sid)
                response.set_cookie("SID", sid)
            return response
        if path == "/logout":
            self.address_open = False
            self.sessions.discard(request.cookies.get("SID"))
            raise web.HTTPFound("/login")
        if path == "/events":
            response = web.StreamResponse(headers={"Content-Type": "text/event-stream"})
            await response.prepare(request)
            self.streams.append(response)
            try:
                while request.transport and not request.transport.is_closing():
                    await asyncio.sleep(0.05)
            finally:
                self.streams.remove(response)
            return response
        if path == "/api2":
            if not self.logged(request):
                raise web.HTTPFound("/login?next=/")
            if request.query["action"] == "20":
                name = {"Content-Disposition": "attachment; filename=b.enc"}
                return web.Response(body=b"B" * 3_000_000, headers=name)
            headers = {"respValuesArr": '{"a":1}', "Auth": "1", "Server": "x"}
            text = '<a href="/mode">m</a><script>window.location="/mode"</script>'
            return web.Response(text=text, content_type="text/html", headers=headers)
        if path == "/away":
            raise web.HTTPFound("http://evil.example/x")
        return web.Response(text="saved")

    def actions(self):
        return [path for _, path, *_ in self.seen if path.startswith("/api2")]


class Slzb(House):
    """The app with one fake SMLIGHT dongle, already announced."""

    def __init__(self, tmp_path, slzb, dongles=None):
        super().__init__(tmp_path, dongles or {})
        self.slzb = slzb

    async def __aenter__(self):
        smlight.PORT = free_port()
        self.zigbee = 0

        async def touched(_, writer):
            self.zigbee += 1
            writer.close()

        await super().__aenter__()
        runner = web.AppRunner(self.slzb.app(), shutdown_timeout=0.1)
        await runner.setup()
        await web.TCPSite(runner, IP, smlight.PORT).start()
        self.stack.push_async_callback(runner.cleanup)
        for port in panel.ZIGBEE_PORTS:
            server = await asyncio.start_server(touched, IP, port)
            self.stack.callback(server.close)
        await self.announce("SLZB-MR3", IP, "M1")
        return self

    async def ask(self, path, *, method="GET", code=True, user=None, **kwargs):
        headers = kwargs.pop("headers", {})
        if code:
            headers["X-Panel-Once"] = code if isinstance(code, str) else secrets.token_hex(16)
        if user:
            headers["X-Remote-User-Id"] = user
        kwargs.setdefault("allow_redirects", False)
        url = URL(self.front + path, encoded=True)
        async with self.browser.request(method, url, headers=headers, **kwargs) as response:
            return response.status, response.headers, await response.read()

    async def console(self, query="", user=None):
        """Open the console and return its address inside the app."""
        _, headers, body = await self.ask(
            self.base("SLZB-MR3") + "console" + query, code=False, user=user
        )
        return headers.get("Location", body.decode()).removeprefix(INGRESS)

    async def login(self, console, user=None):
        status, headers, _ = await self.ask(
            console + "login", method="POST", user=user,
            headers={"X-Panel-Authorization": "Digest good"},
        )
        assert status == 200 and "Set-Cookie" not in headers


@pytest.fixture(autouse=True)
def restore(monkeypatch):
    monkeypatch.setattr(smlight, "PORT", smlight.PORT)
    monkeypatch.setattr(smlight, "RELOAD_SECONDS", 0.3)


# --------------------------------------------------------------------------- units


def test_only_known_versions():
    smlight.recognise(INDEX, FILES)
    for change in (("os=v3.4.8", "os=v3.5.0"), ("os=v3.4.8", "os=v3.40.1"), ("os=v3.4.8", ""),
                   ("pushState", "push")):
        with pytest.raises(sonoff.UnsupportedConsole):
            smlight.recognise(INDEX, {**FILES, "functions.js": FUNCTIONS.replace(*change)})
    with pytest.raises(sonoff.UnsupportedConsole):
        smlight.recognise("<html><head></head></html>", FILES)


def test_adapted_script():
    text = smlight.adapt_script(FUNCTIONS + FILES["webAuth.js"])
    assert not re.search(r"(?<!panelL)(?<!\w)(window|document)?\.?location\b", text)
    assert 'panelLocation.href="/logout"' in text and '"/mode"==panelLocation.pathname' in text
    assert "document.cookie" not in text and "localStorage" not in text
    assert 'panelImport("https://' in text
    # Commands written inside the page, as in the real log out button.
    button = '<button onclick="window.location=&quot;/logout&quot;" data-load="location=\'/a\'">'
    assert smlight.adapt_fragment(button) == (
        '<button onclick="panelLocation.href=&quot;/logout&quot;"'
        ' data-load="panelLocation.href=\'/a\'">'
    )
    # Words in a text are left alone.
    plain = 'let location="a";x="Detect location";y.location;import("./a.js")'
    assert smlight.adapt_script(plain) == plain


def test_adapted_page():
    page = smlight.adapt_page(INDEX, "/base", "OURS")
    assert page.index("<script>OURS</script>") < page.index("merged.css")
    assert 'href="/base/css/' in page and 'src="/base/js/' in page
    assert 'xlink:href="/base/icons.svg#a"' in page
    assert '<a class="nav-link" href="/mode">' in page  # the console reads it


def test_only_reading_needs_no_code():
    for path in ("/", "/mode", "/settings/ota", "/js/a.js", "/events", "/icons.svg"):
        assert smlight.FREE_RE.match(path)
    for path in ("/api2", "/logout", "/ha_info", "/settings/saveParams", "/fileUpload",
                 "/esp32update", "/auth/challenge", "/mode/x", "/reboot"):
        assert not smlight.FREE_RE.match(path)


# ---------------------------------------------------------------------- end to end


@needs_nginx
def test_nothing_leaves_or_leaks(tmp_path, caplog):
    slzb = FakeSlzb()

    async def scenario():
        async with Slzb(tmp_path, slzb) as house:
            await house.list()
            await house.get(house.base("SLZB-MR3"))
            assert slzb.seen == []  # nothing before the console is opened
            console = await house.console()
            assert re.fullmatch(r"/d/[0-9a-f]{12}/c/[0-9a-f]{32}/", console)
            opened = [(method, path) for method, path, *_ in slzb.seen]
            assert set(opened) == {("GET", "/")} | {("GET", f"/js/{name}") for name in FILES}
            status, headers, body = await house.ask(console, code=False)
            page = body.decode()
            assert status == 200 and headers["Cache-Control"] == "no-store"
            addresses = re.findall(r'<(?!a )[^<>]*(?:src|href)="(/[^"]*)"', page)
            assert addresses and all(a.startswith(INGRESS + console) for a in addresses)
            _, _, body = await house.ask(console + "js/functions.js?v=x", code=False)
            assert b"window.location" not in body and b"panelLocation" in body

            await house.login(console)
            status, headers, body = await house.ask(console + "api2?action=0&page=2&x=a%20b+c")
            assert status == 200 and headers["respValuesArr"] == '{"a":1}'
            assert b'panelLocation.href="/mode"' in body and headers["Server"] != "x"
            assert slzb.actions() == ["/api2?action=0&page=2&x=a%20b+c"]
            status, _, body = await house.ask(
                console + "settings/saveParams?_once=" + secrets.token_hex(16),
                method="POST", code=False, data={"pageId": "1", "v": "é&="},
            )
            assert slzb.seen[-1][1] == "/settings/saveParams"
            assert slzb.seen[-1][3] == b"pageId=1&v=%C3%A9%26%3D"
            # Redirects stay inside, or go nowhere.
            _, headers, _ = await house.ask(console + "logout")
            assert headers["Location"] == INGRESS + console + "login"
            status, headers, _ = await house.ask(console + "away")
            assert status == 502 and "Location" not in headers
            count = len(slzb.seen)
            for bad in ("%2e%2e/x", "a//b", "a%5cb", "a%3fb", "_blocked"):
                assert (await house.ask(console + bad))[0] in (400, 403, 404)
            assert (await house.ask(console, method="DELETE"))[0] in (403, 405)
            assert len(slzb.seen) == count and house.zigbee == 0

    asyncio.run(scenario())
    sent = json.dumps([[path, headers] for _, path, headers, _ in slzb.seen])
    for private in ("secret", "ingress", "nabu", "_once", "X-Panel", "X-Remote", "Bearer"):
        assert private.lower() not in sent.lower()
    assert "secret" not in caplog.text


@needs_nginx
def test_commands_only_from_the_open_console_and_once(tmp_path):
    slzb = FakeSlzb()

    async def scenario():
        async with Slzb(tmp_path, slzb) as house:
            console = await house.console()
            await house.login(console)
            restart = console + "api2?action=4&cmd=3"
            before = len(slzb.seen)
            wrong = restart.replace(console.split("/")[4], "0" * 32)
            assert (await house.ask(wrong))[0] == 409
            assert (await house.ask(restart, code=False))[0] == 403
            assert (await house.ask(restart, code="x"))[0] == 403
            assert (await house.ask(restart, user="secret-user-2"))[0] == 403
            for site in ("cross-site", "same-site"):
                assert (await house.ask(restart, headers={"Sec-Fetch-Site": site}))[0] == 403
            assert (await house.ask(console + "settings/saveParams", method="POST", code=False))[0] == 403
            assert len(slzb.seen) == before
            code = secrets.token_hex(16)
            assert (await house.ask(restart, code=code))[0] == 200
            answers = await asyncio.gather(*(house.ask(restart, code=code) for _ in range(5)))
            assert {(s, h["X-Panel-Notice"]) for s, h, _ in answers} == {(409, "maybe")}
            assert slzb.actions() == ["/api2?action=4&cmd=3"]

    asyncio.run(scenario())


@needs_nginx
def test_a_lost_answer_is_never_repeated(tmp_path):
    slzb = FakeSlzb()

    async def scenario():
        async with Slzb(tmp_path, slzb) as house:
            console = await house.console()
            slzb.drop = True
            status, headers, _ = await house.ask(console + "api2?action=4&cmd=3")
            assert status == 504 and headers["X-Panel-Notice"] == "maybe"
            await asyncio.sleep(1)
            assert slzb.actions() == ["/api2?action=4&cmd=3"]

    asyncio.run(scenario())


@needs_nginx
def test_each_user_has_a_separate_login(tmp_path):
    slzb = FakeSlzb()

    async def scenario():
        async with Slzb(tmp_path, slzb) as house:
            one = await house.console()
            await house.login(one)
            assert (await house.ask(one + "api2?action=0"))[0] == 200
            assert (await house.console(user="secret-user-2")).endswith("/elsewhere")
            two = await house.console("?take=1", user="secret-user-2")
            status, headers, _ = await house.ask(two + "api2?action=0", user="secret-user-2")
            assert status == 302 and headers["Location"].startswith(INGRESS + two + "login")
            # The first window is told, and its login is still valid when it returns.
            assert (await house.ask(one + "_alive", code=False))[1]["X-Panel-Notice"] == "elsewhere"
            again = await house.console("?take=1")
            assert (await house.ask(again + "api2?action=0"))[0] == 200

    asyncio.run(scenario())


@needs_nginx
def test_dongle_that_cannot_tell_users_apart(tmp_path):
    slzb = FakeSlzb(by_address=True)

    async def scenario():
        async with Slzb(tmp_path, slzb) as house:
            one = await house.console()
            await house.login(one)
            two = await house.console("?take=1", user="secret-user-2")
            assert two.endswith("/shared")
            _, page = await house.get(two)
            assert "Esci e accedi" in page and "?logout=1" in page
            # Also after a restart of the app, which has forgotten who logged in.
            house.app.smlight._owner.clear()
            house.app.smlight._logged.clear()
            two = await house.console("?take=1", user="secret-user-2")
            status, headers, body = await house.ask(two + "api2?action=0", user="secret-user-2")
            assert status == 409 and headers["X-Panel-Notice"] == "shared" and b"mode" not in body
            path = await house.console("?take=1&logout=1", user="secret-user-2")
            assert (await house.ask(path, code=False, user="secret-user-2"))[0] == 302
            assert not slzb.address_open

    asyncio.run(scenario())


@needs_nginx
def test_uploads_and_backup(tmp_path):
    slzb = FakeSlzb()

    async def scenario():
        async with Slzb(tmp_path, slzb) as house:
            console = await house.console()
            await house.login(console)
            firmware = secrets.token_bytes(5_000_000)
            path = console + "esp32update"
            status, *_ = await house.ask(path, method="POST", data=firmware)
            assert status == 200 and slzb.seen[-1][3] == firmware
            count = len(slzb.seen)
            status, headers, _ = await house.ask(path, method="POST", data=b"x" * (16 * 2**20 + 1))
            assert status == 413 and headers["X-Panel-Notice"] == "too_large"

            # The network drops half way: the dongle receives nothing at all.
            host, port = house.front.removeprefix("http://").split(":")
            _, writer = await asyncio.open_connection(host, int(port))
            lines = [f"POST {path} HTTP/1.1", "Host: x", "Content-Length: 1000000",
                     f"X-Panel-Once: {secrets.token_hex(16)}"]
            lines += [f"{k}: {v}" for k, v in house.headers.items()]
            writer.write("\r\n".join(lines).encode() + b"\r\n\r\n" + b"x" * 400_000)
            await writer.drain()
            await asyncio.sleep(0.5)
            writer.close()
            await asyncio.sleep(0.5)
            assert len(slzb.seen) == count and slzb.partial == 0

            # A firmware is being written: nobody can take the console away.
            assert (await house.console("?take=1")).endswith("/elsewhere")
            _, page = await house.get(house.base("SLZB-MR3") + "elsewhere")
            assert "Aggiornamento in corso" in page and "take=1" not in page
            key = console.split("/")[4]
            leave = f"{house.base('SLZB-MR3')}leave?page={key}"
            assert json.loads((await house.get(leave))[1])["updating"] is True
            house.app.smlight.active(console.split("/")[2]).updating_until = 0
            status, headers, body = await house.ask(
                f"{console}api2?action=20&_once={secrets.token_hex(16)}", code=False
            )
            assert status == 200 and len(body) == 3_000_000
            assert "b.enc" in headers["Content-Disposition"]
            house.app.smlight.active(console.split("/")[2]).updating_until = 0
            assert json.loads((await house.get(leave))[1])["updating"] is False
            assert (await house.ask(console + "api2?action=4&cmd=3"))[0] == 409

    asyncio.run(scenario())


@needs_nginx
def test_live_events(tmp_path, monkeypatch):
    monkeypatch.setattr(smlight, "PING_SECONDS", 0.5)
    slzb = FakeSlzb()

    async def scenario():
        async with Slzb(tmp_path, slzb) as house:
            console = await house.console()
            timeout = aiohttp.ClientTimeout(total=20)
            async with house.browser.get(house.front + console + "events", timeout=timeout) as live:
                assert live.content_type == "text/event-stream"
                await until(lambda: slzb.streams)
                window = house.app.smlight.active(console.split("/")[2])
                await slzb.streams[0].write(b"event: ZB_FW_prgs\ndata: 5\n\n")
                assert await live.content.readuntil(b"\n\n") == b"event: ZB_FW_prgs\ndata: 5\n\n"
                assert window.updating
                await slzb.streams[0].write(b"event: ZB_FW_done\ndata: 1\n\n")
                assert b"done" in await live.content.readuntil(b"\n\n")
                assert await live.content.readuntil(b"\n\n") == b": ping\n\n"
                window.updating_until = 0
                # "Use here": the old window's stream ends and the dongle is free.
                await house.console("?take=1")
                await live.content.read()
                await until(lambda: not slzb.streams)
            console = await house.console("?take=1")
            async with house.browser.get(house.front + console + "events"):
                await until(lambda: slzb.streams)
            await until(lambda: not slzb.streams)  # browser closed

    asyncio.run(scenario())


@needs_nginx
def test_unsupported_and_offline(tmp_path):
    slzb = FakeSlzb()
    slzb.files["functions.js"] = FUNCTIONS.replace("3.4.8", "3.5.0")

    async def scenario():
        async with Slzb(tmp_path, slzb) as house:
            page = await house.console()
            assert "Versione non supportata" in page and f'href="http://{IP}/"' in page
            assert "/config/integrations/integration/smlight" in page
            assert not house.app.smlight.active(house.base("SLZB-MR3").split("/")[2])
            house.app.registry.listed()[0].ip = "127.0.0.9"
            assert "non risponde" in await house.console()
            _, _, body = await house.ask(
                house.base("SLZB-MR3") + "console", code=False, headers={"X-Remote-User-Id": ""}
            )
            assert b"/c/" not in body

    asyncio.run(scenario())


@needs_nginx
def test_reload_and_sonoff_side_by_side(tmp_path):
    slzb, dongle = FakeSlzb(), FakeDongle()

    async def scenario():
        async with Slzb(tmp_path, slzb, {"127.0.0.1": dongle}) as house:
            await house.announce()
            console = await house.console()
            ws = await house.open()
            assert (await first(ws))["passwordRequired"] is True
            assert (await house.console()).endswith("/elsewhere")
            # Reloading the page says goodbye first, and gives the place back at once.
            await house.ask(console + "_bye", method="POST", code=False)
            assert re.search(r"/c/[0-9a-f]{32}/$", await house.console())
            old = {"Sec-Fetch-Mode": "navigate"}
            _, headers, _ = await house.ask(console, code=False, headers=old)
            assert headers["Location"].endswith("/elsewhere")
            await ws.send_json({"method": "Echo"})
            assert json.loads((await ws.receive()).data)["method"] == "Echo"
            await ws.close()
            assert not any("/api/ws" in path for _, path, *_ in slzb.seen)

    asyncio.run(scenario())


def test_our_script_is_complete():
    names = set(re.findall(r'(?:tell\(|: )"(\w+)"', pages.SMLIGHT_SCRIPT))
    for lang in pages.TEXTS.values():
        for kind in names & {"assistant", "blocked", "moved", "other_port"}:
            assert lang[f"say_{kind}"]
