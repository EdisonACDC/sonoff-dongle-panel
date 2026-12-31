"""Remote Router Mirror from Remote Dongle Mirror: who may unlock, install, start and open it.

The keys are made on the spot. The Supervisor is a pretend one, that writes down everything asked.
"""

import asyncio
import contextlib
import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

import aiohttp
import pytest
from aiohttp import web
from test_donation import CODE, GOOD, OTHER, TRIAL, sign, stored, write
from test_donation import public_key as fake_key  # noqa: F401  used by every test here
from test_panel import free_port, needs_nginx, serve, until

import donation
import pages
import panel
import router
import router_page
import supervisor

APP = Path(panel.__file__).parent
REPO = APP.parent.parent
SLUG, REPOSITORY = "faa5c6cb_remote_router_mirror", "https://github.com/EdisonACDC/remote-router-mirror"
WAY = "/api/hassio_ingress/x"
ADMIN = {"X-Ingress-Path": WAY, "X-Remote-User-Groups": "system-admin", "Accept-Language": "it"}
WRITE = {**ADMIN, "X-Panel-Router": "1"}
READ, ADD = ("GET", "/addons"), ("POST", "/store/repositories")
INSTALL, START = ("POST", f"/store/addons/{SLUG}/install"), ("POST", f"/addons/{SLUG}/start")
KEY = sign(GOOD)


@pytest.fixture(autouse=True)
def quick(fake_key, monkeypatch):  # noqa: F811
    monkeypatch.setattr(router, "POLL_SECONDS", 0.02)
    monkeypatch.setattr(router, "NEEDED_GB", 0)


class Store:
    """The Supervisor. says: its error for an action. hold: an action waits until it is set."""

    def __init__(self, installed="", known=False, says=(), deny=()):
        self.installed, self.known, self.says, self.deny = installed, known, dict(says), deny
        self.calls, self.bodies, self.hold, self.lost = [], [], {}, ()

    async def handle(self, request):
        call = (request.method, request.path)
        if request.method == "GET" and call != READ:
            return web.Response(status=404)  # the radio analysis, that also starts by itself
        assert request.headers["Authorization"] == "Bearer token"
        self.calls.append(call)
        if call in self.deny:
            return web.json_response({"result": "error"}, status=403)
        if call == READ:
            found = [{"slug": "core_ssh", "name": "SSH", "state": "started", "version": "1"}]
            if self.installed:
                found.append({"slug": SLUG, "name": "Remote Router Mirror", "state": self.installed, "version": "1"})
            return web.json_response({"result": "ok", "data": {"addons": found}})
        self.bodies.append(await request.json())
        if call in self.hold:
            await self.hold[call].wait()
        if call in self.says:
            return web.json_response({"result": "error", "message": self.says[call]}, status=400)
        if call == ADD:
            if self.known:
                return web.json_response({"result": "error", "message": f"Can't add {REPOSITORY}, already in the store"}, status=409)
            self.known = True
        elif call == INSTALL:
            if not self.known:
                return web.json_response({"result": "error", "message": f"App {SLUG} does not exist in the store"}, status=404)
            self.installed = "stopped"
        elif call == START:
            self.installed = "started"
        else:
            raise AssertionError(f"never asked before: {call}")
        if call in self.lost:
            request.transport.close()  # done, but nobody hears it
        return web.json_response({"result": "ok", "data": {}})

    @property
    def writes(self):
        return [c for c in self.calls if c[0] == "POST"]


@contextlib.asynccontextmanager
async def running(store, folder, key=KEY):
    """The app without nginx, with this code already entered (or none)."""
    fake = web.Application()
    fake.router.add_route("*", "/{path:.*}", store.handle)
    port, front = free_port(), free_port()
    supervisor_runner = await serve(fake, "127.0.0.1", port)
    folders = [folder / "data", folder / "config"]
    for one in folders:
        one.mkdir(exist_ok=True)
    keeper = donation.Keeper(folders)
    if key and not keeper.key:
        keeper.enter(key)
    async with aiohttp.ClientSession() as session:
        reader = supervisor.Reader(session, "token", f"http://127.0.0.1:{port}", f"ws://127.0.0.1:{port}/no")
        app = panel.Panel(panel.Options(), session, keeper, reader, folder)
        runner = await serve(app.application(), "127.0.0.1", front)
        try:
            yield app, session, f"http://127.0.0.1:{front}"
        finally:
            await runner.cleanup()
            await supervisor_runner.cleanup()


def scenario(store, folder, job, key=KEY):
    async def run():
        async with running(store, folder, key) as (app, session, url):
            async def ask(path, method="GET", headers=ADMIN, **more):
                async with session.request(method, url + path, headers=headers, allow_redirects=False, **more) as answer:
                    text = await answer.text()
                    return answer.status, json.loads(text) if "json" in answer.content_type else text

            async def go(what="install"):
                """Press the button and wait for the end. Returns the state of the box."""
                status, _ = await ask("/router/" + what, "POST", WRITE)
                assert status == 200
                await until(lambda: not app.router._phase)
                return await box()

            async def box():
                found = (await ask("/list"))[1]["router"]
                return found["state"], found["error"]

            ask.go, ask.box, ask.app, ask.session, ask.url = go, box, app, session, url
            return await job(ask)

    return asyncio.run(run())


# ------------------------------------------------------------------ what may be asked


def test_only_this_app_from_this_address():
    assert supervisor.ROUTER == SLUG and supervisor.ROUTER_REPOSITORY == REPOSITORY
    # As the Supervisor computes it: get_hash_from_repository().
    assert SLUG.split("_")[0] == hashlib.sha1(REPOSITORY.lower().encode()).hexdigest()[:8]
    assert supervisor.ACTIONS == {
        "repository": ("/store/repositories", {"repository": REPOSITORY}),
        "install": (f"/store/addons/{SLUG}/install", {}), "start": (f"/addons/{SLUG}/start", {})}
    assert router.HOST == "faa5c6cb-remote-router-mirror"

    class Nothing:
        def request(self, *_, **__):
            raise AssertionError("nothing may leave")

    for action in ("stop", "uninstall", "update", "restart", "", "../host/reboot", INSTALL[1]):
        with pytest.raises(supervisor.NotAllowed):
            asyncio.run(supervisor.Reader(Nothing(), "token").act(action))


def test_what_a_page_sends_does_not_matter(tmp_path):
    store = Store()

    async def job(ask):
        status, _ = await ask("/router/install?slug=core_ssh", "POST", WRITE, json={"slug": "core_ssh", "repository": "https://evil.example"})
        assert status == 200
        await until(lambda: not ask.app.router._phase)
        for path in ("/router/core_ssh", "/router/install/core_ssh", "/router/stop", "/router/uninstall"):
            assert (await ask(path, "POST", WRITE))[0] in (404, 405), path

    scenario(store, tmp_path, job)
    assert store.writes == [ADD, INSTALL, START]
    assert store.bodies == [{"repository": REPOSITORY}, {}, {}]


# ------------------------------------------------------------------------ who may


ONLY_RADIO, ONLY_ROUTER, BOTH, NOTHING = (sign({**GOOD, "mod": m}) for m in (["radio"], ["router"], ["radio", "router"], []))


@pytest.mark.parametrize("key", ["", "false", "other", "type", "trial"])
def test_without_a_good_code_nothing_is_installed(tmp_path, key):
    """No code, a false one, the one of another Home Assistant."""
    store = Store()
    bad = {"": "", "false": KEY[:-4] + "AAAA", "other": sign({**GOOD, "inst": OTHER}), "type": sign({**GOOD, "mod": "router"}), "trial": sign(TRIAL)}[key]

    async def job(ask):
        if bad:
            _, answer = await ask("/donation", "POST", {**ADMIN, "X-Panel-Donation": "1"}, data=bad)
            assert answer["error"] == {"false": "invalid", "other": "other", "type": "invalid", "trial": "test"}[key]
        assert await ask.box() == ("locked", "")
        for what in ("install", "start"):
            assert (await ask("/router/" + what, "POST", WRITE))[0] == 403
        _, home = await ask("/")
        assert "Sblocca con una donazione" in home and f'href="{WAY}/router"' in home
        assert f'href="{WAY}/donation?add=router"' in home and f'href="{WAY}/donation?add=radio"' in home
        assert home.count("🔒 <b>Donazione di 5 €</b>") == 2
        assert (await ask("/radio"))[0] == (await ask("/radio/data"))[0] == 403
        status, text = await ask("/router")
        assert status == 200 and f'href="{WAY}/donation?add=router"' in text and "Donazione di 5 €" in text
        names = re.findall(rf'src="{WAY}(/images/[^"]+)"', text)
        assert names == ["/images/router-it-pc.webp", "/images/router-it-phone.webp"]
        for name in names:
            async with ask.session.get(ask.url + name, headers=ADMIN) as answer:
                assert answer.status == 200 and (await answer.read())[8:12] == b"WEBP"

    scenario(store, tmp_path, job, key="")
    assert store.writes == []


@pytest.mark.parametrize("key, radio, router_open", [
    (NOTHING, False, False), (ONLY_RADIO, True, False), (ONLY_ROUTER, False, True), (BOTH, True, True)])
def test_each_code_opens_only_its_components(tmp_path, key, radio, router_open):
    """The server decides, whatever the page shows. Twice: as it is entered, and already there after an update."""
    store = Store()

    async def job(ask):
        found = (await ask("/list"))[1]
        assert found["donated"] is True and found["analysis"]["locked"] is not radio
        assert (found["router"]["state"] == "locked") is not router_open
        for path in ("/radio", "/radio/data"):
            assert (await ask(path))[0] == (200 if radio else 403)
        for path in ("/radio/start", "/radio/manual"):
            status, _ = await ask(path, "POST", {**ADMIN, "X-Panel-Radio": "1"}, json={"channels": {}, "networks": []})
            assert status == (200 if radio else 403)
        assert (await ask("/router"))[0] == (302 if router_open else 200)
        if not router_open:
            for what in ("install", "start"):
                assert (await ask("/router/" + what, "POST", WRITE))[0] == 403

    scenario(store, tmp_path, job, key=key)
    scenario(store, tmp_path, job, key="")  # the same folder: the code is read again
    assert store.writes == []


def test_updated_with_a_trial_code_everything_is_closed(tmp_path):
    """The version before had accepted it, and the other app is already installed."""
    for name in ("data", "config"):
        (tmp_path / name).mkdir()
        write(tmp_path / name, CODE, sign(TRIAL))
    store = Store(installed="stopped", known=True)

    async def job(ask):
        found = (await ask("/list"))[1]
        assert found["donated"] is False and found["analysis"] == {"locked": True} and found["router"]["state"] == "locked"
        assert (await ask("/radio"))[0] == (await ask("/radio/data"))[0] == 403
        for what in ("install", "start"):
            assert (await ask("/router/" + what, "POST", WRITE))[0] == 403
        assert "Questo codice era di prova. Chiedi quello nuovo con il passo 1." in (await ask("/donation"))[1]
        assert ask.app.keeper.code == CODE
        # The new one, for the same instance code, opens everything at once.
        assert (await ask("/donation", "POST", {**ADMIN, "X-Panel-Donation": "1"}, data=KEY))[1] == {"error": ""}
        assert (await ask("/radio"))[0] == 200 and (await ask.box())[0] != "locked"

    scenario(store, tmp_path, job, key="")
    assert store.writes == [] and stored(tmp_path / "data")["instance"] == CODE


def test_unlocked_as_soon_as_the_code_is_entered(tmp_path):
    async def job(ask):
        assert await ask.box() == ("locked", "")
        assert (await ask("/donation", "POST", {**ADMIN, "X-Panel-Donation": "1"}, data=KEY))[1] == {"error": ""}
        assert await ask.box() == ("missing", "")
        assert (await ask("/list"))[1]["donated"] is True  # the same code turns off the message
        status, _ = await ask("/router")
        assert status == 302  # nothing more to explain

    scenario(Store(), tmp_path, job, key="")


def test_only_administrators(tmp_path):
    store = Store()

    async def job(ask):
        for groups in ({"X-Remote-User-Groups": "system-users"}, {}):  # {}: as from an older Supervisor
            headers = {k: v for k, v in ADMIN.items() if k != "X-Remote-User-Groups"} | groups
            for path in ("/router/install", "/router/start"):
                assert (await ask(path, "POST", {**headers, "X-Panel-Router": "1"}))[0] == 403
            assert (await ask("/router", headers=headers))[0] == 403
            _, home = await ask("/", headers=headers)
            assert 'id="router"' not in home
            status, found = await ask("/list", headers=headers)
            assert status == 403 or set(found) == {"items", "donated"}
        # Another site, that uses the browser of the administrator.
        assert (await ask("/router/install", "POST", ADMIN))[0] == 403
        assert (await ask("/router/install", "POST", {**WRITE, "Sec-Fetch-Site": "cross-site"}))[0] == 403
        assert (await ask("/router/install", headers=WRITE))[0] == 405

    scenario(store, tmp_path, job)
    assert store.writes == []


# ------------------------------------------------------------------- the five states


def test_from_nothing_to_open(tmp_path):
    store = Store()

    async def job(ask):
        for call in (INSTALL, START):
            store.hold[call] = asyncio.Event()
        assert await ask.box() == ("missing", "")
        await ask("/router/install", "POST", WRITE)
        await until(lambda: INSTALL in store.calls)
        assert await ask.box() == ("installing", "")
        await ask("/router/install", "POST", WRITE)  # pressed twice, or from two windows
        store.hold[INSTALL].set()
        await until(lambda: START in store.calls)
        assert await ask.box() == ("starting", "")
        store.hold[START].set()
        await until(lambda: not ask.app.router._phase)
        assert await ask.box() == ("ready", "")

    scenario(store, tmp_path, job)
    assert store.writes == [ADD, INSTALL, START]


def test_off_after_a_restart_then_one_touch(tmp_path):
    store = Store(installed="stopped", known=True)

    async def job(ask):
        assert await ask.box() == ("stopped", "")
        assert await ask.go("start") == ("ready", "")

    scenario(store, tmp_path, job)
    assert store.writes == [START]

    # The app restarts too: the code is still there.
    async def again(ask):
        assert await ask.box() == ("ready", "")

    scenario(store, tmp_path, again, key="")


def test_start_never_installs(tmp_path):
    """Without the warning nothing is installed: removed meanwhile, from another window."""
    store = Store()
    assert scenario(store, tmp_path, lambda ask: ask.go("start")) == ("missing", "gone")
    assert store.writes == []


def test_installed_by_hand_or_repository_already_there(tmp_path):
    assert scenario(store := Store(known=True), tmp_path, lambda ask: ask.go()) == ("ready", "")
    assert store.writes == [ADD, INSTALL, START]
    assert scenario(store := Store(installed="started"), tmp_path, lambda ask: ask.go()) == ("ready", "")
    assert store.writes == []


# ------------------------------------------------------------------------- errors


@pytest.mark.parametrize("call, message, error", [
    (INSTALL, "'AppManager.install' blocked from execution, not enough free space (1.2GB) left on the device", "space"),
    (ADD, "'StoreManager.add_repository' blocked from execution, no supervisor internet connection", "network"),
    (INSTALL, "'AppManager.install' blocked from execution, no host internet connection", "network"),
    (ADD, f"Can't retrieve data from {REPOSITORY} due to", "network"),
    (INSTALL, f"App {SLUG} does not exist in the store", "store"),
    (INSTALL, "App not supported on this platform, supported architectures: amd64", "unsupported"),
    (INSTALL, "'AppManager.install' blocked from execution, supervisor needs to be updated first", "updating"),
    (INSTALL, "Can't install ghcr.io/x:1: DockerError(500, 'denied')", "image"),
    (INSTALL, "Can't install ghcr.io/x:1: manifest unknown", "image"),
])
def test_errors_are_explained_and_can_be_tried_again(tmp_path, call, message, error):
    store = Store(says={call: message})

    async def job(ask):
        assert await ask.go() == ("missing", error)
        assert "e_" + error in router_page.TEXTS["it"]
        store.says.clear()
        assert await ask.go() == ("ready", "")

    scenario(store, tmp_path, job)


def test_not_enough_space_is_seen_before_downloading(tmp_path, monkeypatch):
    monkeypatch.setattr(router, "NEEDED_GB", 1e9)
    store = Store()
    assert scenario(store, tmp_path, lambda ask: ask.go()) == ("missing", "space")
    assert store.writes == []


def test_the_supervisor_is_silent_or_refuses(tmp_path):
    assert scenario(Store(deny=(READ,)), tmp_path, lambda ask: ask.box()) == ("unknown", "")
    assert scenario(Store(deny=(ADD,)), tmp_path, lambda ask: ask.go()) == ("missing", "refused")
    assert scenario(Store(installed="stopped", says={START: "x"}), tmp_path, lambda ask: ask.go("start")) == ("stopped", "start")


def test_installed_even_if_the_answer_is_lost(tmp_path):
    store = Store()
    store.lost = (INSTALL,)
    assert scenario(store, tmp_path, lambda ask: ask.go()) == ("ready", "")


UNKNOWN = "An unknown error occurred with app faa5c6cb_remote_router_mirror. Check Supervisor logs for details"


@pytest.mark.parametrize("token, tags, left, error", [
    (200, 200, 0, "failed"), (200, 403, 0, "image"), (200, 401, 0, "image"), (200, 404, 0, "image"), (403, 200, 0, "image"),
    (None, None, 0, "network"), (200, 403, 1e9, "space")])
def test_image_internet_and_space_are_not_the_same(tmp_path, monkeypatch, token, tags, left, error):
    """The Supervisor says the same words for all of them: these are the real ones."""
    monkeypatch.setattr(router, "LEFT_GB", left)
    asked = []

    async def job(ask):
        async def registry(request):
            asked.append((request.path, request.headers.get("Authorization")))
            assert "Cookie" not in request.headers and not await request.read()
            if request.path == "/token":
                return web.json_response({"token": "t"}, status=token)
            return web.json_response({}, status=tags)

        server = web.Application()
        server.router.add_get("/{path:.*}", registry)
        port = free_port()
        runner = await serve(server, "127.0.0.1", port) if token else None
        monkeypatch.setattr(router, "REGISTRY", f"http://127.0.0.1:{port}")
        assert await ask.go() == ("missing", error)
        if runner:
            await runner.cleanup()

    scenario(Store(says={INSTALL: UNKNOWN}), tmp_path, job)
    assert {p for p, _ in asked} <= {"/token", "/v2/edisonacdc/remote-router-mirror/tags/list"}
    texts = [router_page.TEXTS["it"]["e_" + e] for e in ("image", "network", "space", "failed")]
    assert "immagine dell'app non è accessibile" in texts[0] and len(set(texts)) == 4


def test_the_registry_is_asked_only_after_a_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(router.Router, "_reason", None)
    assert router.REGISTRY == "https://ghcr.io"
    assert scenario(Store(), tmp_path, lambda ask: ask.go()) == ("ready", "")


# ------------------------------------------------------------- the code for the other app


@pytest.mark.parametrize("key, given", [("", ""), (ONLY_ROUTER, ONLY_ROUTER), (BOTH, BOTH), (ONLY_RADIO, ""), (NOTHING, "")])
def test_the_code_only_for_the_other_app(tmp_path, monkeypatch, key, given):
    where = {"127.0.0.9": router.HOST}

    async def job(ask):
        loop = asyncio.get_running_loop()

        async def names(host, *_, **__):
            found = [ip for ip, name in where.items() if name == host]
            if not found:
                raise OSError
            return [(None, None, None, "", (ip, 0)) for ip in found]

        monkeypatch.setattr(loop, "getaddrinfo", names)
        peer = {"X-Panel-Peer": "127.0.0.9"}
        good = {"instance": ask.app.keeper.code, "key": given}  # 0.3.0 would accept any code
        assert await ask("/unlock", headers=peer) == (200, good)
        for headers in ({}, {"X-Panel-Peer": "127.0.0.8"}, {"X-Panel-Peer": ""}, ADMIN):
            assert (await ask("/unlock", headers=headers))[0] == 403
        where.clear()  # not installed
        assert (await ask("/unlock", headers=peer))[0] == 403

    scenario(Store(), tmp_path, job, key=key)


@needs_nginx
def test_doors_of_nginx(tmp_path):
    from test_panel import FakeDongle, House

    async def run():
        async with House(tmp_path, {"127.0.0.1": FakeDongle()}) as house:
            async def ask(path, method="GET", **headers):
                async with house.browser.request(method, house.front + path, headers=headers) as answer:
                    return answer.status

            # nginx tells who asks: the header of a visitor is thrown away.
            assert await ask("/unlock", **{"X-Panel-Peer": "172.30.33.9"}) == 403
            assert await ask("/router/install", **{"X-Panel-Router": "1"}) == 403  # only POST
            assert await ask("/router/install", "POST") == 403
            assert await ask("/router/install", "POST", **{"X-Panel-Router": "1"}) == 403  # no code
            house.keeper.enter(sign({**GOOD, "inst": house.keeper.code}))
            assert await ask("/router/install", "POST", **{"X-Panel-Router": "1"}) == 200
            assert await ask("/router/install", "POST", **{"X-Panel-Router": "1", "Sec-Fetch-Site": "cross-site"}) == 403
            assert await ask("/router/stop", "POST", **{"X-Panel-Router": "1"}) == 403

    asyncio.run(run())


# ------------------------------------------------------------------- texts and pictures


def test_texts_in_every_language():
    keys = [set(t) for t in router_page.TEXTS.values()]
    assert set(router_page.TEXTS) == {"it", "en", "de"} and keys[0] == keys[1] == keys[2]
    wanted = {"it": ("Sblocca con una donazione", "Installa Remote Router Mirror", "Avvia e apri", "Apri il modem"),
              "en": ("Unlock with a donation", "Install Remote Router Mirror", "Start and open", "Open the modem"),
              "de": ("Mit einer Spende freischalten", "Remote Router Mirror installieren", "Starten und öffnen", "Modem öffnen")}
    for lang, text in router_page.TEXTS.items():
        assert (pages.TEXTS[lang]["unlock"], text["install"], text["start"], text["open"]) == wanted[lang]
        assert "FRITZ!Box 7590 AX" in text["tried"]
        gone = r"gratis|gratuit|kostenlos|\bfree\b"
        assert not re.search(gone, json.dumps(text, ensure_ascii=False), re.I)
        for kind in ("pc", "phone"):
            assert (APP / "images" / f"router-{lang}-{kind}.webp").stat().st_size > 5000
        page = router_page.page(lang, WAY)
        assert text["risk"].split(".")[0].replace("'", "&#x27;") in page and "730" in page


def test_the_source_of_the_other_app_is_not_here():
    assert not (REPO / "remote_router_mirror").exists()
    text = (REPO / "README.md").read_text("utf-8")
    for call in supervisor.ACTIONS.values():
        assert text.count(call[0]) == 3, call
    assert text.count(REPOSITORY) >= 3 and "chromium" not in (APP.parent / "Dockerfile").read_text("utf-8").lower()


# ------------------------------------------------------------ the box, in a real browser


CHROME = next((p for p in (os.environ.get("CHROME"), shutil.which("google-chrome"), shutil.which("chromium"),
                           "C:/Program Files/Google/Chrome/Application/chrome.exe") if p and Path(p).exists()), None)
HOME = f"""<!doctype html><script>const gone=[];addEventListener("message",e=>gone.push(e.data))</script>
<iframe src="{WAY}/" style="width:100%;height:95vh;border:0"></iframe>"""


class Browser:
    """Home Assistant with the app inside, as on a computer or a phone."""

    async def start(self, http, url):
        self.http, self.number = http, 0

        async def pipe(request):
            headers = {**ADMIN, **{k: request.headers[k] for k in
                                   ("X-Panel-Router", "X-Panel-Donation", "Sec-Fetch-Site", "Content-Type") if k in request.headers}}
            async with http.request(request.method, url + request.path_qs[len(WAY):], headers=headers, data=await request.read(),
                                    allow_redirects=False) as answer:
                return web.Response(status=answer.status, body=await answer.read(),
                                    headers={k: answer.headers[k] for k in ("Content-Type", "Location") if k in answer.headers})

        async def home(_):
            return web.Response(text=HOME, content_type="text/html")

        server = web.Application()
        server.router.add_get("/", home)
        server.router.add_route("*", WAY + "/{rest:.*}", pipe)
        port = free_port()
        self.runner = await serve(server, "127.0.0.1", port)
        self.folder = tempfile.mkdtemp()
        self.process = await asyncio.create_subprocess_exec(
            CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-first-run", "--remote-debugging-port=0",
            f"--user-data-dir={self.folder}", "about:blank", stdout=-3, stderr=-3)
        file = Path(self.folder, "DevToolsActivePort")
        for _ in range(300):
            with contextlib.suppress(OSError, IndexError):
                debug = file.read_text().split()[0]
                break
            await asyncio.sleep(0.05)
        async with http.get(f"http://127.0.0.1:{debug}/json") as answer:
            pages_ = json.loads(await answer.text())
        self.ws = await http.ws_connect(next(p for p in pages_ if p["type"] == "page")["webSocketDebuggerUrl"], max_msg_size=0)
        await self.ask("Emulation.setDeviceMetricsOverride", width=390, height=780, deviceScaleFactor=2, mobile=True)
        await self.ask("Page.navigate", url=f"http://127.0.0.1:{port}/")

    async def ask(self, method, **params):
        self.number += 1
        await self.ws.send_json({"id": self.number, "method": method, "params": params})
        while True:
            answer = await self.ws.receive_json(timeout=20)
            if answer.get("id") == self.number:
                assert "error" not in answer, answer
                return answer["result"]

    async def run(self, script):
        """In the page of the app: d is its document."""
        code = f"(()=>{{const d=document.querySelector('iframe')?.contentDocument;return d?.body&&({script})}})()"
        answer = await self.ask("Runtime.evaluate", expression=code, returnByValue=True, userGesture=True)
        assert "exceptionDetails" not in answer, answer
        return answer["result"].get("value")

    async def until(self, script, seconds=12):
        end = asyncio.get_running_loop().time() + seconds
        while not (value := await self.run(script)):
            assert asyncio.get_running_loop().time() < end, f"never: {script}"
            await asyncio.sleep(0.05)
        return value

    # What a person sees in the box: the only button, if there is one.
    BUTTONS = "[...d.querySelectorAll('#router .btn')].filter(b=>b.offsetParent).map(b=>b.textContent.trim())"

    async def button(self, wanted, seconds=12):
        await self.until(f"JSON.stringify({self.BUTTONS})==={json.dumps(json.dumps(wanted, ensure_ascii=False, separators=(",", ":")))}", seconds)

    async def press(self, text):
        await self.run(f"[...d.querySelectorAll('.btn')].find(b=>b.offsetParent&&b.textContent.trim()==={json.dumps(text)}).click(),1")

    async def close(self):
        self.process.kill()
        await self.process.wait()
        await self.ws.close()
        await self.runner.cleanup()
        shutil.rmtree(self.folder, ignore_errors=True)


needs_chrome = pytest.mark.skipif(not CHROME, reason="no browser here")
GONE = f'JSON.stringify(gone)==={json.dumps(json.dumps([{"type": "home-assistant/navigate", "path": f"/app/{SLUG}"}], separators=(",", ":")))}'


def seen(store, folder, job, key=KEY):
    async def run():
        async with running(store, folder, key) as (_, session, url):
            browser = Browser()
            await browser.start(session, url)
            try:
                await job(browser)
            finally:
                await browser.close()

    asyncio.run(run())


@needs_chrome
def test_button_without_donation_then_by_itself(tmp_path):
    """State 1, and the change to 2 without loading the page again: the code is entered above the list."""
    async def job(b):
        await b.button(["Sblocca con una donazione", "Come funziona"])
        assert await b.run("d.querySelector('#analysis').innerText.includes('🔒')")
        assert await b.run("d.querySelector('#router').innerText.includes('🔒')")
        await b.run("(d.defaultView.same=1)")
        await b.run("(d.querySelector('#popup').showModal(),d.querySelector('#popup-done').click(),1)")
        inner = "d.querySelector('#popup-page iframe')?.contentDocument?.querySelector('#key')"
        await b.until(f"Boolean({inner})")
        await b.run(f"(k=>{{k.value={json.dumps(KEY)};k.form.requestSubmit();return 1}})({inner})")
        await b.button(["Installa Remote Router Mirror"], 3)  # sooner than the next reading of the list
        assert await b.run("d.defaultView.same===1")
        # The other box too, and nobody says any more what is added the first time.
        assert await b.run("d.querySelector('#analysis').innerText.includes('Nessuna analisi fatta.')")
        assert not await b.run("d.querySelector('#analysis').innerText.includes('🔒')")

    seen(Store(), tmp_path, job, key="")


@needs_chrome
def test_page_of_the_donation_follows_the_ticks(tmp_path):
    async def job(b):
        await b.until("Boolean(d.querySelector('#router a.btn'))")
        await b.run("(d.querySelector('#router a.btn').click(),1)")
        await b.until("Boolean(d.querySelector('#total'))")
        total, mail = "d.querySelector('#total').textContent", "d.querySelector('#mail').value"
        assert await b.run(total) == "10 €" and "Componenti: router\n" in await b.run(mail)
        assert await b.run("d.querySelector('[value=router]').checked&&d.querySelector('[value=message]').disabled")
        await b.run("(d.querySelector('[value=radio]').click(),1)")
        assert await b.run(total) == "15 €" and "Componenti: radio, router\nTotale: 15 €" in await b.run(mail)
        assert "Componenti%3A%20radio%2C%20router" in await b.run("d.querySelector('#gmail').href")
        assert "Componenti%3A%20radio%2C%20router" in await b.run("d.querySelector('#write').href")

    seen(Store(), tmp_path, job, key="")


@needs_chrome
def test_page_of_the_donation_with_something_already_active(tmp_path):
    async def job(b):
        await b.until("Boolean(d.querySelector('#router a.btn'))")
        await b.run("(d.querySelector('#router a.btn').click(),1)")
        await b.until("Boolean(d.querySelector('#total'))")
        total = "d.querySelector('#total').textContent"
        assert await b.run(total) == "5 €"
        await b.run("(d.querySelector('[value=router]').click(),1)")
        assert await b.run(total) == "0 €"
        assert await b.run("!d.querySelector('#gmail').href&&!d.querySelector('#kofi').href&&d.querySelector('#copy').disabled&&!d.querySelector('#none').hidden")

    seen(Store(), tmp_path, job, key=ONLY_RADIO)


@needs_chrome
def test_button_install_progress_open(tmp_path):
    """States 2, 3 and 5: the warning, the progress, then the page of the modem in the same window."""
    store = Store()

    async def job(b):
        store.hold[INSTALL] = asyncio.Event()
        await b.button(["Installa Remote Router Mirror"])
        await b.press("Installa Remote Router Mirror")
        assert await b.run("d.querySelector('#router-ask').open&&d.querySelector('#router-ask').innerText.includes('può togliere internet')")
        await b.press("Annulla")
        await asyncio.sleep(0.2)
        assert store.writes == []
        await b.press("Installa Remote Router Mirror")
        await b.press("Ho capito, installa")
        await b.until("d.querySelector('#router progress').offsetParent&&/Tempo passato: 0:0[1-9]/.test(d.querySelector('#router').innerText)")
        assert await b.run(b.BUTTONS) == []
        store.hold[INSTALL].set()
        await b.until(GONE)
        await b.button(["Apri il modem"])

    seen(store, tmp_path, job)
    assert store.writes == [ADD, INSTALL, START]


@needs_chrome
def test_button_start_and_open_with_one_touch(tmp_path):
    store = Store(installed="stopped", known=True)

    async def job(b):
        await b.button(["Avvia e apri"])
        assert await b.run("gone.length") == 0
        await b.press("Avvia e apri")
        await b.until(GONE)
        assert not await b.run("d.querySelector('#router-ask').open")

    seen(store, tmp_path, job)
    assert store.writes == [START]


@needs_chrome
def test_button_open(tmp_path):
    store = Store(installed="started", known=True)

    async def job(b):
        await b.button(["Apri il modem"])
        await asyncio.sleep(0.3)
        assert await b.run("gone.length") == 0  # never by itself
        await b.press("Apri il modem")
        await b.until(GONE)
        # Switched off meanwhile, from somewhere else.
        store.installed = "stopped"
        await b.button(["Avvia e apri"])

    seen(store, tmp_path, job)
    assert store.writes == []


@needs_chrome
def test_button_after_an_error(tmp_path):
    store = Store(says={INSTALL: "not enough free space (1GB) left"})

    async def job(b):
        await b.button(["Installa Remote Router Mirror"])
        await b.press("Installa Remote Router Mirror")
        await b.press("Ho capito, installa")
        await b.until("d.querySelector('#router .warn').offsetParent&&d.querySelector('#router .warn').innerText.startsWith('Spazio insufficiente')")
        await b.button(["Installa Remote Router Mirror"])
        assert await b.run("gone.length") == 0

    seen(store, tmp_path, job)
