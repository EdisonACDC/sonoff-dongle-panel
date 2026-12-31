"""The line for Ko-fi in a real Chrome, with no internet: copied, and Ko-fi opened. Without Chrome it is skipped."""

import asyncio
import base64
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import aiohttp
import pytest
from aiohttp import web
from test_donation import CODE, GOOD, Clock, folders, keeper, public_key, sign  # noqa: F401

import pages

CHROME = next((p for p in (os.environ.get("CHROME"), shutil.which("google-chrome"),
                           "C:/Program Files/Google/Chrome/Application/chrome.exe") if p and Path(p).exists()), None)
PICTURES = os.environ.get("PICTURES")
NO_COPY = "document.execCommand=()=>false;navigator.clipboard.writeText=()=>Promise.reject(new Error('no'));"
FRAME = '<!doctype html><meta name="viewport" content="width=device-width"><style>body{margin:0}iframe{border:0;width:100vw;height:100vh}</style>' \
        '<iframe allow="clipboard-write" src="%s"></iframe>'


@pytest.mark.skipif(not CHROME, reason="Chrome is missing")
def test_the_line_is_copied_and_kofi_opens(folders):  # noqa: F811
    kept, asked = keeper(folders, Clock()), []

    async def page(request):
        return web.Response(text=pages.donation_page(request.query.get("lang", "it"), "", kept, "inside" in request.query), content_type="text/html")

    async def dongles(request):
        return web.Response(text=pages.list_page("it", "", []), content_type="text/html")

    async def status(request):
        return web.json_response({"wait": 0, "busy": False})

    async def frame(request):
        return web.Response(text=FRAME % f"/donation?lang={request.query['lang']}", content_type="text/html")

    async def post(request):
        asked.append(request.path)
        kept.start_wait()
        return web.json_response({"waiting": kept.waiting})

    async def run():
        server = web.Application()
        server.router.add_get("/donation", page)
        server.router.add_get("/frame", frame)
        server.router.add_get("/", dongles)
        server.router.add_get("/donation/status", status)
        server.router.add_post("/{any:.*}", post)
        runner = web.AppRunner(server)
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", 0).start()
        home, profile = f"http://127.0.0.1:{runner.addresses[0][1]}", tempfile.mkdtemp()
        chrome = subprocess.Popen(
            [CHROME, "--headless=new", "--no-first-run", "--remote-debugging-port=0", f"--user-data-dir={profile}",
             "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            async with aiohttp.ClientSession() as http, asyncio.timeout(60):
                file = Path(profile) / "DevToolsActivePort"
                while not file.exists() or not file.read_text().strip():
                    await asyncio.sleep(0.05)
                tools = f"http://127.0.0.1:{file.read_text().split()[0]}"

                async def tabs():
                    async with http.get(f"{tools}/json") as answer:
                        return [p for p in json.loads(await answer.text()) if p["type"] == "page"]

                first = (await tabs())[0]
                async with http.ws_connect(first["webSocketDebuggerUrl"], max_msg_size=0) as ws:
                    number = 0

                    async def ask(method, **params):
                        nonlocal number
                        number += 1
                        await ws.send_json({"id": number, "method": method, "params": params})
                        while (got := await ws.receive_json(timeout=20)).get("id") != number:
                            pass
                        assert "error" not in got, got
                        return got["result"]

                    async def js(script):
                        got = await ask("Runtime.evaluate", expression=script, returnByValue=True, awaitPromise=True)
                        assert "exceptionDetails" not in got, got
                        return got["result"].get("value")

                    async def until(script):
                        async with asyncio.timeout(10):
                            while not await js(script):
                                await asyncio.sleep(0.03)

                    async def click(view, name):
                        """A real click, or a finger on the phone."""
                        await js(f"{view}.getElementById('{name}').scrollIntoView({{block:'center'}})")
                        x, y, height = await js(f"(b=>[b.x+b.width/2,b.y+b.height/2,b.height])({view}.getElementById('{name}').getBoundingClientRect())")
                        assert height >= 44
                        for kind in ("mousePressed", "mouseReleased"):
                            await ask("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left", clickCount=1)

                    await ask("Browser.grantPermissions", origin=home, permissions=["clipboardReadWrite", "clipboardSanitizedWrite"])

                    await ask("Emulation.setFocusEmulationEnabled", enabled=True)

                    async def close_others():
                        others = [t for t in await tabs() if t["id"] != first["id"]]
                        for tab in others:
                            async with http.get(f"{tools}/json/close/{tab['id']}"):
                                pass
                        async with asyncio.timeout(10):  # really gone, or the next check would count them again
                            while len(await tabs()) > 1:
                                await asyncio.sleep(0.03)
                        await ask("Page.bringToFront")
                        return others

                    for lang, width, inside, works in (("it", 390, True, True), ("en", 1200, False, True), ("de", 360, True, False),
                                                       ("it", 1200, False, False)):
                        await ask("Emulation.setDeviceMetricsOverride", width=width, height=900, deviceScaleFactor=1, mobile=width < 500)
                        await ask("Page.navigate", url=f"{home}/{'frame' if inside else 'donation'}?lang={lang}")
                        view = "document.querySelector('iframe')?.contentDocument" if inside else "document"
                        await until(f"location.href.includes('lang={lang}')&&{view}?.readyState==='complete'&&!!{view}.getElementById('line')")
                        if not works:
                            await js(f"{view}.defaultView.eval({json.dumps(NO_COPY)})")
                        assert await js(f"{view}.documentElement.scrollWidth<={view}.defaultView.innerWidth")
                        value, said = f"{view}.getElementById('line').value", f"{view}.getElementById('line-copied').textContent"
                        for module, line, total in ((None, "messaggio", 5), ("router", "router", 10), ("radio", "radio, router", 15)):
                            if module:
                                await js(f"{view}.querySelector('[value={module}]').click()")
                            assert await js(value) == f"{CODE} {line}" and await js(said) == ""
                            words = await js(f"{view}.getElementById('paste').innerText")
                            assert pages.TEXTS[lang]["amount"].replace("{total}", pages.euros(lang, total)) in words
                            # The whole line can be read, without scrolling inside the box.
                            assert await js(f"(l=>l.scrollWidth<=l.clientWidth)({view}.getElementById('line'))")
                            for button in ("copy-line", "kofi"):
                                await js(f"(w=>{{w.focus();return w.navigator.clipboard.writeText('before')}})({view}.defaultView)" if works else "1")
                                await click(view, button)
                                await until(f"{said}==={json.dumps(pages.TEXTS[lang]['line_copied' if works else 'line_manual'])}")
                                if button == "copy-line" and module is None and lang == "it" and inside:
                                    assert not asked  # copying is not donating
                                if button == "kofi":
                                    await until(f"{view}.getElementById('offer').hidden&&!{view}.getElementById('waiting').hidden")
                                    async with asyncio.timeout(10):
                                        while not (opened := await close_others()):
                                            await asyncio.sleep(0.05)
                                    assert [t["url"].rstrip("/") for t in opened] == [pages.KOFI]
                                if works:
                                    await until("document.hasFocus()")
                                    await js(f"{view}.defaultView.focus()")
                                    assert await js(f"{view}.defaultView.navigator.clipboard.readText()") == f"{CODE} {line}"
                                else:  # selected: it can be copied by hand
                                    assert await js(f"(l=>l.value.slice(l.selectionStart,l.selectionEnd))({view}.getElementById('line'))") == f"{CODE} {line}"
                                assert await js(f"{view}.getElementById('line').offsetHeight>=40")
                        if PICTURES:
                            shot = await ask("Page.captureScreenshot")
                            Path(PICTURES, f"line-{lang}-{width}.png").write_bytes(base64.b64decode(shot["data"]))
                    assert asked == ["/donation/wait"]  # only once, and the line is not sent anywhere by the app

                    # The e-mail, kept for who already paid, is copied as before.
                    await ask("Page.navigate", url=f"{home}/donation?lang=en")
                    await until("location.href.includes('lang=en')&&document.readyState==='complete'&&!!document.getElementById('copy')")
                    await click("document", "copy")
                    await until(f"document.getElementById('copied').textContent==={json.dumps(pages.TEXTS['en']['mail_copied'])}")
                    assert f"Instance code: {CODE}" in await js("navigator.clipboard.readText()")
                    assert await js("document.getElementById('mail').hidden") and asked == ["/donation/wait"]

                    # The buttons of the list and of the message open this page, not Ko-fi.
                    for name in ("popup-donate", "popup-done"):
                        await ask("Page.navigate", url=f"{home}/?{name}")
                        await until(f"location.search==='?{name}'&&!!document.getElementById('popup')&&document.readyState==='complete'")
                        await js("localStorage.clear();document.getElementById('popup').open||document.getElementById('popup').showModal()")
                        await click("document", name)
                        await until("!!document.querySelector('#popup-page iframe')?.contentDocument?.getElementById('line')")
                        assert await js("document.querySelector('#popup-page iframe').contentDocument.getElementById('line').value") == f"{CODE} messaggio"
                        assert await js("document.getElementById('popup').open&&document.getElementById('popup-ask').hidden")
                        assert not await close_others()
                    await js("document.getElementById('popup').close()")
                    await js("document.querySelector('#donate .btn').click()")
                    await until("location.pathname==='/donation'&&!!document.getElementById('line')")
                    assert not await close_others()

                    # Something is already active: nothing to pay until something is chosen.
                    kept.enter(sign({**GOOD, "mod": ["radio"]}))
                    await ask("Page.navigate", url=f"{home}/donation?lang=it")
                    await until("document.readyState==='complete'&&document.getElementById('paste')?.hidden")
                    assert await js("document.getElementById('kofi').getAttribute('href')") is None
                    await js("document.querySelector('[value=router]').click()")
                    assert await js("[document.getElementById('line').value,document.getElementById('enter').textContent,"
                                    "document.getElementById('paste').hidden].join('|')") == f"{CODE} router|5 €|false"
        finally:
            chrome.kill()
            chrome.wait()
            shutil.rmtree(profile, ignore_errors=True)
            await runner.cleanup()

    asyncio.run(run())
