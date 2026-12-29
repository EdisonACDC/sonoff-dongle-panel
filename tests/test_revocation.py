"""The public list of the revoked licences, served here by a fake GitHub."""

import asyncio
import contextlib
import html
import json
from pathlib import Path

import pytest
from aiohttp import web
from test_licensing import (  # noqa: F401
    CODE, DAY, GOOD, INGRESS, OTHER, Clock, folders, keeper, public_key, sign, stored, write,
)
from test_panel import free_port, serve

import licensing
import pages
import revocation

ID, ID2 = "0a1b2c3d4e", "ffff000011"
KEY = {**GOOD, "id": ID, "name": "Secret Name"}


class GitHub:
    def __init__(self):
        self.text, self.status, self.headers, self.delay = "", 200, {}, 0
        self.requests = []

    async def answer(self, request):
        self.requests.append((request.method, request.path_qs, dict(request.headers), await request.read()))
        await asyncio.sleep(self.delay)
        body = self.text if isinstance(self.text, bytes) else self.text.encode()
        return web.Response(body=body, status=self.status, headers=self.headers)


@contextlib.asynccontextmanager
async def fake_github(monkeypatch):
    github, port = GitHub(), free_port()
    app = web.Application()
    app.router.add_route("*", "/{path:.*}", github.answer)
    runner = await serve(app, "127.0.0.1", port)
    monkeypatch.setattr(revocation, "URL", f"http://127.0.0.1:{port}/list.txt")
    try:
        yield github
    finally:
        await runner.cleanup()


def licensed(folders, clock):  # noqa: F811
    kept = keeper(folders, clock)
    kept.enter(sign(KEY))
    return kept


def test_published_list():
    assert revocation.URL == (
        "https://raw.githubusercontent.com/EdisonACDC/sonoff-dongle-panel/main/licenze-annullate.txt"
    )
    file = Path(__file__).parents[1] / "licenze-annullate.txt"
    assert file.stat().st_size <= revocation.MAX_BYTES
    licensing.parse_revoked(file.read_text("utf-8-sig"))  # only IDs


def test_format():
    assert licensing.parse_revoked(" \r\n,") == frozenset()
    text = f"{ID}, {ID2}\r\n{ID.upper()}\n\n1234567890,"
    assert licensing.parse_revoked(text) == {ID, ID2, "1234567890"}
    for wrong in ("404: Not Found", "<html>", "Ada", "ada@example.org", ID[:-1], ID + "0",
                  f"{ID};{ID2}", f"{ID}\nAda", "0a1b2c3d4g", sign(KEY), "\x00"):
        with pytest.raises(ValueError):
            licensing.parse_revoked(wrong)


def test_revoked_restarted_and_activated_again(folders, monkeypatch):  # noqa: F811
    clock = Clock()

    async def scenario():
        async with fake_github(monkeypatch) as github:
            kept = licensed(folders, clock)
            assert await revocation.check(kept) and kept.license
            github.text = f"\ufeff{ID2},\r\n{ID}\r\n"
            assert await revocation.check(kept)
            assert kept.license is None and kept.problem == "revoked"
            assert kept.status == licensing.Status("trial", 10, revoked=True)
            with pytest.raises(licensing.InvalidKey, match="revoked"):
                kept.enter(sign(KEY))
            kept.close()

            github.status = 503  # restart without GitHub, also after a reinstallation
            for gone in (None, *folders):
                if gone:
                    (gone / licensing.FILE_NAME).unlink()
                kept = keeper(folders, clock)
                assert not await revocation.check(kept)
                assert kept.problem == "revoked" and kept.license is None

            github.status, github.text = 200, ID2
            assert await revocation.check(kept)
            assert kept.license.id == ID and not kept.problem
            assert keeper(folders, clock).status.kind == "licensed"

    asyncio.run(scenario())


def test_nothing_changes_if_the_download_fails(folders, monkeypatch, caplog):  # noqa: F811
    async def scenario():
        async with fake_github(monkeypatch) as github:
            for revoked in (False, True):
                kept = licensed(folders, Clock())
                github.text, github.status, github.headers = ID if revoked else ID2, 200, {}
                assert await revocation.check(kept)
                before = stored(folders[0])
                bad = [
                    *((ID, code, {}) for code in (204, 206, 403, 404, 500)),
                    (ID, 302, {"Location": "/other"}),
                    ("<html>login</html>", 200, {}), (f"{ID} Ada", 200, {}), (b"\xff\xfe", 200, {}),
                    ((ID + "\n") * 4000, 200, {}),  # too long
                    (b"\x1f\x8b\x08", 200, {"Content-Encoding": "gzip"}),
                ]
                for github.text, github.status, github.headers in bad:
                    assert not await revocation.check(kept), github.text[:20]
                    assert (kept.license is None) == revoked
                github.text, github.status, github.headers, github.delay = "", 200, {}, 5
                with monkeypatch.context() as short:
                    short.setattr(revocation, "TIMEOUT", revocation.aiohttp.ClientTimeout(total=0.2))
                    assert not await revocation.check(kept)
                github.delay = 0
                assert stored(folders[0]) == before
        assert not await revocation.check(kept)  # GitHub is not there at all
        assert (kept.license is None) == revoked
        # Without a new list, a damaged one on the disk never blocks who has paid.
        for wrong in (None, 3, [], {"turn": "9", "ids": ID}, {"turn": 9, "ids": f"{ID} Ada"}, {"turn": 9}):
            for folder in folders:
                data = {**stored(folder), "revoked": wrong}
                (folder / licensing.FILE_NAME).write_text(json.dumps(data))
            assert keeper(folders, Clock()).status.kind == "licensed"

    asyncio.run(scenario())
    assert ID not in caplog.text and "127.0.0.1" not in caplog.text


def test_a_cut_answer_is_refused(folders, monkeypatch):  # noqa: F811
    async def cut(reader, writer):
        await reader.readuntil(b"\r\n\r\n")
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 50\r\n\r\n" + ID.encode())
        await writer.drain()
        writer.close()

    async def scenario():
        server = await asyncio.start_server(cut, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        monkeypatch.setattr(revocation, "URL", f"http://127.0.0.1:{port}/")
        kept = licensed(folders, Clock())
        assert not await revocation.check(kept) and kept.license
        server.close()

    asyncio.run(scenario())


def test_request_says_nothing_about_the_customer(folders, monkeypatch):  # noqa: F811
    async def scenario():
        async with fake_github(monkeypatch) as github:
            github.headers = {"Set-Cookie": "track=1"}
            kept = licensed(folders, Clock())
            await revocation.check(kept)
            await revocation.check(kept)
            assert github.requests[0] == github.requests[1]
            method, path, headers, body = github.requests[0]
            assert (method, path, body) == ("GET", "/list.txt", b"")
            assert set(headers) == {"Host", "User-Agent", "Accept", "Accept-Encoding"}
            sent = str(github.requests)
            for secret in (ID, CODE, "Secret", "DP2"):
                assert secret not in sent

    asyncio.run(scenario())


def test_when_it_checks(monkeypatch):
    waits, checks = [], []

    async def check(_):
        checks.append(1)

    async def sleep(seconds):
        assert len(checks) == len(waits) + 1  # the first one is at the start
        waits.append(seconds)
        if len(waits) == 50:
            raise asyncio.CancelledError

    monkeypatch.setattr(revocation, "check", check)
    monkeypatch.setattr(revocation.asyncio, "sleep", sleep)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(revocation.follow(None))
    assert all(22 * 3600 <= wait <= 26 * 3600 for wait in waits) and len(set(waits)) > 40


def test_newer_list_and_two_codes(folders):  # noqa: F811
    clock = Clock()
    kept = licensed(folders, clock)
    kept.set_revoked(frozenset({ID}))
    old = (folders[1] / licensing.FILE_NAME).read_text()
    kept.set_revoked(frozenset())
    (folders[1] / licensing.FILE_NAME).write_text(old)  # it could not be written
    for _ in range(2):
        assert keeper(folders, clock).status.kind == "licensed"
        for folder, text in zip(folders, [(f / licensing.FILE_NAME).read_text() for f in folders[::-1]]):
            (folder / licensing.FILE_NAME).write_text(text)
    # The code of a revoked licence is kept, so that it can come back.
    write(folders[0], CODE)
    write(folders[1], OTHER, sign({**KEY, "inst": OTHER}))
    data = {**stored(folders[1]), "revoked": {"turn": 1, "ids": ID}}
    (folders[1] / licensing.FILE_NAME).write_text(json.dumps(data))
    kept = keeper(folders, clock)
    assert kept.problem == "revoked" and kept.code == OTHER
    kept.set_revoked(frozenset())
    assert kept.status.kind == "licensed"


def test_long_list_and_a_new_key(folders):  # noqa: F811
    clock = Clock()
    kept = licensed(folders, clock)
    ids = {f"{n:010x}" for n in range(revocation.MAX_BYTES // 11)}
    kept.set_revoked(frozenset(ids | {ID}))
    kept = keeper(folders, clock)  # the file is still read whole
    assert kept.problem == "revoked" and len(kept._revoked) == len(ids) + 1
    kept.enter(sign({**KEY, "id": ID2}))
    assert keeper(folders, clock).status.kind == "licensed"


def test_codes_in_the_program_still_count(folders, monkeypatch):  # noqa: F811
    kept = licensed(folders, Clock())
    monkeypatch.setattr(licensing, "REVOKED", frozenset({ID}))
    kept.set_revoked(frozenset())
    assert kept.problem == "revoked" and keeper(folders, Clock()).problem == "revoked"


@pytest.mark.parametrize("enforced", [False, True])
def test_messages(folders, monkeypatch, enforced):  # noqa: F811
    monkeypatch.setattr(licensing, "ENFORCED", enforced)
    expected = {
        "it": "Questa licenza è stata annullata. Se pensi sia un errore, scrivimi.",
        "en": "This license has been revoked. If you think it is a mistake, write to me.",
        "de": "Diese Lizenz wurde widerrufen. Falls das ein Irrtum ist, schreib mir.",
    }
    clock = Clock()
    kept = licensed(folders, clock)
    kept.set_revoked(frozenset({ID}))
    clock.wait(20 * DAY)
    assert kept.allowed is not enforced
    for lang, message in expected.items():
        plan = pages.license_plan(lang, kept.status)
        assert plan["text"] == message and plan["title"] == pages.TEXTS[lang]["plan_revoked"]
        assert (pages.TEXTS[lang]["plan_preview"] in plan["note"]) is not enforced
        page = pages.license_page(lang, INGRESS, kept, None)
        shown = page.split("<script>")[0]
        assert shown.count(html.escape(message)) == 1 and "Secret Name" not in page
        assert html.escape(pages.TEXTS[lang]["license_offline"]) in shown
        assert "GitHub" in pages.TEXTS[lang]["license_offline"]
    kept.set_revoked(frozenset())
    assert kept.allowed
