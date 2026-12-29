"""Trial and licence. The keys used here are made on the spot, never real ones."""

import asyncio
import base64
import html
import json
import re
from datetime import date
from urllib.parse import parse_qs, unquote, urlsplit

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from test_panel import INGRESS, FakeDongle, House, echo, first, loopback, needs_nginx  # noqa: F401

import discovery
import licensing
import pages

DAY = licensing.DAY
NOW = licensing.CLOCK_START + 100 * DAY
PRIVATE = Ed25519PrivateKey.generate()
CODE, OTHER = "0123-4567-89AS", "5EWG-BF94-D5B7"
GOOD = {"v": 2, "id": "T-1", "name": "Ada", "iat": "2027-01-05", "inst": CODE}
ISSUED = date(2027, 1, 5)


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def sign(payload, private=PRIVATE, kind="DP2") -> str:
    raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    text = f"{kind}." + b64(raw)
    return f"{text}.{b64(private.sign(text.encode()))}"


@pytest.fixture(autouse=True)
def public_key(monkeypatch):
    monkeypatch.setattr(licensing, "new_code", lambda: CODE)
    monkeypatch.setattr(pages, "LICENSE_EMAIL", "keys+test@example.org")
    raw = PRIVATE.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    monkeypatch.setattr(licensing, "PUBLIC_KEY", b64(raw))


class Clock:
    def __init__(self, now=NOW):
        self.now, self.steady = now, 0.0

    def wait(self, seconds):
        self.now += seconds
        self.steady += seconds


@pytest.fixture
def folders(tmp_path):
    made = [tmp_path / "data", tmp_path / "config"]
    for folder in made:
        folder.mkdir()
    return made


def keeper(folders, clock):
    return licensing.Keeper(folders, lambda: clock.now, lambda: clock.steady)


def reason(key):
    with pytest.raises(licensing.InvalidKey) as caught:
        licensing.verify(key)
    return str(caught.value)


def test_published_settings(monkeypatch):
    monkeypatch.undo()
    assert licensing.ENFORCED is False  # until version 1.0.0
    if licensing.PUBLIC_KEY:
        assert len(licensing._decode(licensing.PUBLIC_KEY)) == 32


def test_good_keys():
    key = sign(GOOD)
    assert licensing.verify(key) == licensing.License("T-1", "Ada", ISSUED, CODE)
    broken = "\r\n ".join(key[i:i + 20] for i in range(0, len(key), 20))
    assert licensing.verify(f"\ufeff {broken}\u200b\n").name == "Ada"
    raw = json.dumps({**GOOD, "name": "Zoë 李"}, ensure_ascii=False).encode()
    assert licensing.verify(sign(raw)).name == "Zoë 李"
    assert licensing.verify(sign({**GOOD, "name": "A\u202eb\x00\n"})).name == "Ab"


def test_bad_keys(monkeypatch):
    key = sign(GOOD)
    head, payload, signature = key.split(".")
    other = b64(json.dumps({**GOOD, "name": "Eve"}).encode())
    bad = [
        "", "DP2", "DP2..", "x" * 5000, f"DP3.{payload}.{signature}", f"DP1.{payload}.{signature}",
        sign(GOOD, kind="DP1"), sign({**GOOD, "v": 1}, kind="DP1"), key + ".x", key + "=",
        f"{head}.{other}.{signature}", f"{head}.{payload}.{b64(bytes(64))}",
        f"{head}.{payload}.{signature[:-4]}", f"{head}.{payload}.é", key.lower(),
        sign(GOOD, Ed25519PrivateKey.generate()),
        sign(b"[]"), sign(b"{"), sign(b"\xff"), sign(b"[" * 2000),
        *(sign({k: v for k, v in GOOD.items() if k != gone}) for gone in GOOD),
        *(sign({**GOOD, **change}) for change in (
            {"v": 1}, {"v": 2.0}, {"v": "2"}, {"inst": None}, {"inst": "0123-4567-89AB"},
            {"inst": CODE.lower()}, {"inst": CODE.replace("-", "")}, {"id": ""}, {"id": 7}, {"name": " "},
            {"name": "\u202e"}, {"name": None}, {"iat": "2027-02-30"}, {"iat": "20270105"},
            {"iat": 5})),
    ]
    assert {reason(key) for key in bad} == {"invalid"}
    monkeypatch.setattr(licensing, "REVOKED", frozenset({"T-1"}))
    assert reason(key) == "revoked"
    monkeypatch.setattr(licensing, "PUBLIC_KEY", "")
    assert reason(key) == "unavailable"


def test_ten_full_days(folders):
    clock = Clock()
    kept = keeper(folders, clock)
    assert kept.status == licensing.Status("trial", 10)
    clock.wait(DAY + 1)
    assert kept.status.days == 9
    clock.wait(9 * DAY - 2)
    assert kept.status == licensing.Status("trial", 1)
    clock.wait(1)
    assert kept.status.kind == "ended"
    assert kept.allowed  # not enforced yet


def test_reinstalling_does_not_restart_the_trial(folders):
    clock = Clock()
    keeper(folders, clock).close()
    clock.wait(4 * DAY)
    (folders[0] / licensing.FILE_NAME).unlink()  # what uninstalling does
    assert keeper(folders, clock).status.days == 6
    assert (folders[0] / licensing.FILE_NAME).exists()  # written again


def test_oldest_date_wins_and_damage_is_harmless(folders):
    clock = Clock()
    for folder, days in zip(folders, (2, 7)):
        times = {"start": NOW - days * DAY, "seen": NOW, "grace": None}
        (folder / licensing.FILE_NAME).write_text(json.dumps({"preview": times}))
    assert keeper(folders, clock).status.days == 3
    for text in ("", "[]", "{", '{"preview": 3}', '{"preview": {"start": "x", "seen": true}}',
                 '{"preview": {"start": NaN, "seen": 1e999}}', "[" * 5000):
        (folders[0] / licensing.FILE_NAME).write_text(text)
        assert keeper(folders, clock).status.days == 3


def test_clock_going_back_never_gives_more_days(folders):
    clock = Clock()
    kept = keeper(folders, clock)
    clock.wait(6 * DAY)
    kept.close()
    clock.now = NOW - 30 * DAY
    kept = keeper(folders, clock)
    assert kept.status.days == 4
    for _ in range(4):  # the days pass anyway while the app runs
        clock.wait(DAY)
        kept.tick()
    assert kept.status.kind == "ended"
    kept.close()
    assert keeper(folders, clock).status.kind == "ended"


def test_clock_not_set_yet(folders):
    clock = Clock(1000.0)
    kept = keeper(folders, clock)
    stored = json.loads((folders[0] / licensing.FILE_NAME).read_text())
    assert kept.status.days == 10 and stored["preview"]["start"] is None
    assert stored["instance"] == CODE  # the code does not need the clock
    clock.now = NOW
    assert kept.status.days == 10
    clock.wait(10 * DAY)
    assert kept.status.kind == "ended"


def test_already_paid_works_once(folders):
    clock = Clock()
    kept = keeper(folders, clock)
    assert not kept.start_grace()  # not needed during the trial
    clock.wait(10 * DAY)
    assert kept.start_grace()
    assert kept.status == licensing.Status("grace", 3)
    clock.wait(3 * DAY)
    kept.tick()
    assert kept.status.kind == "ended" and not kept.start_grace()
    kept.close()
    (folders[0] / licensing.FILE_NAME).unlink()
    assert not keeper(folders, clock).start_grace()


def test_licence_is_kept(folders, monkeypatch):
    clock = Clock()
    kept = keeper(folders, clock)
    with pytest.raises(licensing.InvalidKey):
        kept.enter("DP2.x.y")
    assert kept.license is None
    kept.enter(" " + sign(GOOD) + "\n")
    clock.wait(400 * DAY)
    for gone in folders:
        (gone / licensing.FILE_NAME).unlink()
        assert keeper(folders, clock).status == licensing.Status("licensed", name="Ada", issued=ISSUED)
    monkeypatch.setattr(licensing, "REVOKED", frozenset({"T-1"}))
    kept = keeper(folders, clock)
    assert kept.problem == "revoked" and kept.status.kind == "ended"


def write(folder, code, key="", **times):
    data = {"preview": {"start": NOW, "seen": NOW, "grace": None, **times}, "license": key}
    if code:
        data["instance"] = code
    (folder / licensing.FILE_NAME).write_text(json.dumps(data))


def stored(folder):
    return json.loads((folder / licensing.FILE_NAME).read_text())


def test_instance_code(monkeypatch):
    for code in (CODE, "ZZZZ-ZZZZ-ZZZ7", OTHER):
        assert licensing.valid_code(code)
    for code in ("0123-4567-89AT", "1023-4567-89AS", "0123-4567-89as", "0123456789AS", "", None, 7,
                 "OIL0-4567-89AS", CODE + "\n"):
        assert not licensing.valid_code(code)
    monkeypatch.undo()
    made = {licensing.new_code() for _ in range(500)}
    assert len(made) == 500 and all(map(licensing.valid_code, made))


def test_code_survives_restart_and_reinstall(folders, monkeypatch):
    monkeypatch.undo()  # real random codes
    clock = Clock()
    code = keeper(folders, clock).code
    assert licensing.valid_code(code)
    assert [stored(f)["instance"] for f in folders] == [code] * 2
    assert keeper(folders, clock).code == code
    (folders[0] / licensing.FILE_NAME).unlink()
    assert keeper(folders, clock).code == code == stored(folders[0])["instance"]
    for folder in folders:
        (folder / licensing.FILE_NAME).unlink()
    assert keeper(folders, clock).code != code  # everything deleted: a new instance


def test_key_of_another_instance(folders):
    clock = Clock()
    kept = keeper(folders, clock)
    with pytest.raises(licensing.InvalidKey, match="other"):
        kept.enter(sign({**GOOD, "inst": OTHER}))
    assert kept.license is None and kept.status.kind == "trial"
    kept.enter(sign(GOOD))
    # The file of this instance copied to another one: checked again when starting.
    key = stored(folders[0])["license"]
    for folder in folders:
        write(folder, OTHER, key)
    kept = keeper(folders, clock)
    assert kept.license is None and kept.problem == "other" and kept.code == OTHER
    page = pages.license_page("it", INGRESS, kept, None)
    assert "Questa chiave è per un altro Home Assistant. Chiedi la tua al passo 2." in page
    kept.enter(sign({**GOOD, "inst": OTHER}))
    assert kept.status.kind == "licensed" and not kept.problem


def test_different_codes_in_the_two_files(folders):
    clock = Clock()
    for one, two in (folders, folders[::-1]):
        # Without a licence the choice does not depend on which file has which code.
        write(one, CODE)
        write(two, OTHER)
        assert keeper(folders, clock).code == CODE
        assert [stored(f)["instance"] for f in folders] == [CODE] * 2
        # A valid licence is never lost, wherever it is.
        for key_in, empty in ((one, two), (two, one)):
            write(key_in, OTHER, sign({**GOOD, "inst": OTHER}))
            write(empty, CODE)
            kept = keeper(folders, clock)
            assert kept.code == OTHER and kept.status.kind == "licensed"
        write(one, OTHER)  # code and key apart
        write(two, CODE, sign({**GOOD, "inst": OTHER}))
        assert keeper(folders, clock).status.kind == "licensed"
        write(one, OTHER, sign({**GOOD, "inst": OTHER, "id": "T-2"}))  # both valid
        write(two, CODE, sign(GOOD))
        assert keeper(folders, clock).code == CODE


def test_update_from_a_dp1_key(folders):
    """What 0.5.1 left on the disk: no code, and a key of the old kind."""
    clock = Clock()
    old = sign({k: v for k, v in {**GOOD, "v": 1}.items() if k != "inst"}, kind="DP1")
    for folder in folders:
        write(folder, "", old, start=NOW - 2 * DAY)
    kept = keeper(folders, clock)
    assert kept.status == licensing.Status("trial", 8) and not kept.problem
    page = pages.license_page("it", INGRESS, kept, None)
    assert 'role="alert" hidden' in page and CODE in page
    assert stored(folders[0])["license"] == "" and stored(folders[1])["instance"] == CODE


def test_unreadable_files_are_not_replaced(folders, monkeypatch):
    clock = Clock()
    keeper(folders, clock).enter(sign(GOOD))
    before = [(f / licensing.FILE_NAME).read_text() for f in folders]
    monkeypatch.setattr(licensing, "ENFORCED", True)
    with monkeypatch.context() as broken:
        def refuse(*_, **__):
            raise PermissionError
        broken.setattr(licensing.Path, "read_text", refuse)
        kept = keeper(folders, clock)
        clock.wait(30 * DAY)
        assert kept.status.kind == "ended" and kept.allowed
        kept.close()
        page = pages.license_page("it", INGRESS, kept, None)
        assert "Per ora non acquistare" in page and "mailto:" not in page and 'id="key"' not in page
    assert [(f / licensing.FILE_NAME).read_text() for f in folders] == before
    assert keeper(folders, clock).status.kind == "licensed"


def test_enforced_version(folders, monkeypatch):
    clock = Clock()
    keeper(folders, clock).close()
    clock.wait(50 * DAY)
    assert keeper(folders, clock).status.kind == "ended"
    monkeypatch.setattr(licensing, "ENFORCED", True)
    kept = keeper(folders, clock)
    assert kept.status.days == 10 and kept.allowed  # everybody starts again
    clock.wait(10 * DAY)
    assert not kept.allowed
    kept.close()
    assert not keeper(folders, clock).allowed
    assert "preview" in json.loads((folders[1] / licensing.FILE_NAME).read_text())


def test_nobody_is_locked_out_if_nothing_can_be_kept(tmp_path, monkeypatch):
    monkeypatch.setattr(licensing, "ENFORCED", True)
    clock = Clock()
    kept = keeper([tmp_path / "missing", tmp_path / "gone"], clock)
    clock.wait(30 * DAY)
    assert kept.status.kind == "ended" and kept.allowed


@needs_nginx
def test_licence_page(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(licensing, "ENFORCED", True)
    evil = sign({**GOOD, "name": "<img src=x onerror=alert(1)></script>"})

    async def scenario():
        dongle = FakeDongle()
        async with House(tmp_path, {"127.0.0.1": dongle}) as house:
            await house.announce()
            base, own = house.base(), {"X-Panel-License": "1"}

            async def post(path, body="", headers=own):
                async with house.browser.post(
                    house.front + path, data=body.encode(), headers=headers
                ) as r:
                    return r.status, (await r.json())["error"] if r.status == 200 else None

            assert "Restano 10 giorni su 10" in (await house.get("/"))[1]
            ws = await house.open()
            await first(ws)
            clock = Clock(house.keeper._seen + 11 * DAY)
            house.keeper._clock = lambda: clock.now

            # The list and the open console go on; a new console asks for the licence.
            assert (await house.list())["Dongle-M_TEST"]["state"] == "online"
            await echo(ws)
            await house.load(base + "console")  # the open window loads again
            async with house.browser.get(house.front + base, allow_redirects=False) as r:
                assert r.status == 302
                page_url = r.headers["Location"].removeprefix(INGRESS)
            _, page = await house.get(page_url)
            for text in ("Prova finita", "Prezzo libero, da 5 euro. Si paga una volta sola.", pages.KOFI,
                         "Prepara l'email", "Copia il testo", "Inserisci la chiave", "Usa l'app per altri 3 giorni", "http://127.0.0.1/",
                         "La chiave arriva per email, di solito entro 24 ore"):
                assert html.escape(text) in page
            assert "non si blocca" not in page  # from 1.0.0 it does
            assert page.count('id="error"') == 1 and 'role="alert" hidden' in page
            await echo(ws)

            # Another site cannot send anything, nor can who is not an administrator.
            assert (await post("/license", evil, {}))[0] == 403
            assert (await post("/license/grace", "", {**own, "Sec-Fetch-Site": "cross-site"}))[0] == 403
            assert (await post("/license/grace", "", {**own, "X-Remote-User-Groups": "x"}))[0] == 403
            assert (await house.get("/license/grace"))[0] == 405
            assert (await post("/license", "x" * 9000))[0] == 413
            assert (await post("/list", "x"))[0] == 403
            assert house.keeper.status.kind == "ended"

            assert await post("/license/grace") == (200, "")
            assert house.keeper.status.kind == "grace"
            assert (await house.get(base))[0] == 200
            clock.now += 4 * DAY
            assert "altri 3 giorni" not in (await house.get(page_url))[1]
            assert await post("/license", "DP2.a.b") == (200, "invalid")

            wrong = sign({**GOOD, "inst": OTHER})
            assert await post("/license", wrong) == (200, "other")
            assert house.keeper.license is None
            assert await post("/license", evil) == (200, "")
            for path in ("/", page_url):
                _, page = await house.get(path)
                assert "<img" not in page and "Licenza di" in page
                assert (CODE in page) == (path == page_url)  # not in the list
                assert page.count("</script>") == 1
            assert (await house.get(base))[0] == 200
            await echo(ws)

    asyncio.run(scenario())
    assert evil not in caplog.text and "DP2" not in caplog.text and CODE not in caplog.text


def test_mail(folders):
    kept = keeper(folders, Clock())
    expected = {
        "it": ("Remote Dongle Mirror: richiesta licenza " + CODE,
               ["Codice: " + CODE, "Il mio nome: ", "Email usata su Ko-fi (se diversa): "]),
        "en": ("Remote Dongle Mirror: license request " + CODE,
               ["Code: " + CODE, "My name: ", "E-mail used on Ko-fi (if different): "]),
        "de": ("Remote Dongle Mirror: Lizenzanfrage " + CODE,
               ["Code: " + CODE, "Mein Name: ", "E-Mail bei Ko-fi (falls abweichend): "]),
    }
    for lang, (subject, lines) in expected.items():
        page = pages.license_page(lang, INGRESS, kept, None)
        tag = re.search(r'<a [^>]*href="(mailto:[^"]+)"[^>]*>', page)
        link = html.unescape(tag[1])
        # Only plain characters: no spaces, accents, "+" or new lines left as they are.
        assert re.fullmatch(r"mailto:[A-Za-z0-9%@.&=?_~-]+", link)
        assert "%0D%0A" in link and "+" not in link
        # The phone apps open it only as a new window.
        assert 'target="_blank"' in tag[0]
        parts = urlsplit(link)
        assert unquote(parts.path) == "keys+test@example.org"
        fields = parse_qs(parts.query, strict_parsing=True, keep_blank_values=True)
        assert fields == {"subject": [subject], "body": ["\r\n".join(lines)]}
        text = html.unescape(re.search(r'<textarea id="mail"[^>]*hidden[^>]*>(.*?)</textarea>', page, re.S)[1])
        head, body = text.split("\n\n")
        assert "keys+test@example.org" in head and subject in head and body == "\n".join(lines)
        # The same e-mail, written in Gmail. It opens only with a click, in a new window
        # that is not told the address of this page.
        tag = re.search(r'<a [^>]*id="gmail"[^>]*>', page)[0]
        assert 'target="_blank"' in tag and "noopener noreferrer" in tag
        link = html.unescape(re.search(r'href="([^"]+)"', tag)[1])
        parts = urlsplit(link)
        assert parts[:3] == ("https", "mail.google.com", "/mail/")
        assert "+" not in link and "%0D%0A" in link and link.isascii()
        assert parse_qs(parts.query, strict_parsing=True, keep_blank_values=True) == {
            "view": ["cm"], "fs": ["1"], "to": ["keys+test@example.org"],
            "su": [subject], "body": ["\r\n".join(lines)],
        }
        assert page.count("mail.google.com") == 1
        # Outside the e-mail the code is not shown until the licence is active.
        rest = re.sub(r"<textarea id=.mail.*?</textarea>|href=\"(mailto:|https://mail.google)[^\"]+\"", "", page, flags=re.S)
        assert CODE not in rest
    # Accents and symbols of other texts would be encoded as well.
    assert pages.quote("è & à?", safe="") == "%C3%A8%20%26%20%C3%A0%3F"


def test_mail_says_nothing_about_the_house(folders):
    dongle = discovery.Dongle("S1", "Secret-name", "192.168.1.10", brand=discovery.SMLIGHT)
    page = pages.license_page("it", INGRESS, keeper(folders, Clock()), dongle)
    link, gmail, plain = pages.license_mail("it", CODE)
    assert all(html.escape(part) in page for part in (link, gmail, plain))
    for secret in ("Secret-name", "192.168", "ingress", INGRESS):
        assert secret not in link + gmail + plain


def test_pages_in_every_language(folders):
    clock = Clock()
    kept = keeper(folders, clock)
    seen = []
    for wait in (0, 8 * DAY, DAY, DAY, 0, 2 * DAY, DAY, 0):
        clock.wait(wait)
        for lang in pages.TEXTS:
            page = pages.license_page(lang, INGRESS, kept, None)
            box = pages.license_box(pages.license_plan(lang, kept.status), "/x")
            assert "{" not in box and page.count('id="plan"') == 1
            assert (pages.KOFI in page) == (kept.license is None)
            assert ('id="paid"' in page) == kept.grace_available
            assert (pages.TEXTS[lang]["plan_preview"] in page) == (kept.license is None)
            if lang == "it":
                plan = pages.license_plan(lang, kept.status)
                seen.append((plan["title"], plan["text"], plan["left"]))
        kept.start_grace()  # does something only once, after the end
        if len(seen) == 7:
            kept.enter(sign(GOOD))
    assert seen == [
        ("Prova in corso", "Restano 10 giorni su 10.", 10),
        ("Prova in corso", "Restano 2 giorni su 10.", 2),
        ("Prova in corso", "Ultimo giorno: la prova finisce entro 24 ore.", 1),
        ("Prova finita", "I 10 giorni di prova sono passati.", 0),
        ("Prova finita", "Sblocco attivo: restano 3 giorni.", 0),
        ("Prova finita", "Ultimo giorno: lo sblocco finisce entro 24 ore.", 0),
        ("Prova finita", "I 10 giorni di prova sono passati.", 0),
        ("Licenza attiva", "Licenza di Ada, rilasciata il 05/01/2027.", 0),
    ]
