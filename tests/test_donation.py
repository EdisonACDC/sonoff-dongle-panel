"""The message about donations. The keys used here are made on the spot, never real ones."""

import asyncio
import base64
import html
import itertools
import json
import re
from datetime import date
from urllib.parse import parse_qs, unquote, urlsplit

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from test_panel import INGRESS, FakeDongle, House, echo, first, loopback, needs_nginx  # noqa: F401

import discovery
import donation
import pages
import panel

DAY = donation.DAY
NOW = donation.CLOCK_START + 100 * DAY
PRIVATE = Ed25519PrivateKey.generate()
CODE, OTHER = "0123-4567-89AS", "5EWG-BF94-D5B7"
GOOD = {"v": 2, "id": "T-1", "name": "Ada", "iat": "2027-01-05", "inst": CODE, "mod": ["radio", "router"]}
TRIAL = {k: v for k, v in GOOD.items() if k != "mod"}  # as the first keys
ISSUED = date(2027, 1, 5)


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def sign(payload, private=PRIVATE, kind="DP2") -> str:
    raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    text = f"{kind}." + b64(raw)
    return f"{text}.{b64(private.sign(text.encode()))}"


@pytest.fixture(autouse=True)
def public_key(monkeypatch):
    monkeypatch.setattr(donation, "new_code", lambda: CODE)
    monkeypatch.setattr(pages, "EMAIL", "keys+test@example.org")
    raw = PRIVATE.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    monkeypatch.setattr(donation, "PUBLIC_KEY", b64(raw))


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
    return donation.Keeper(folders, lambda: clock.now, lambda: clock.steady)


def reason(key):
    with pytest.raises(donation.InvalidKey) as caught:
        donation.verify(key)
    return str(caught.value)


def test_published_settings(monkeypatch):
    monkeypatch.undo()
    assert (donation.FIRST_SECONDS, donation.EVERY_SECONDS, donation.WAIT_DAYS) == (3600, 120, 3)
    # The keys already given to somebody depend on it.
    assert donation.PUBLIC_KEY == "lRFyF99IXhZGLmNE8G2MfwEDrm55d9siUnYILFjZM7g"
    assert "e909a55baf" in donation.REVOKED  # the test key
    assert pages.EMAIL == "edisonacdc88@gmail.com"


def test_good_keys():
    key = sign(GOOD)
    assert donation.verify(key) == donation.Key("T-1", "Ada", ISSUED, CODE, frozenset(donation.MODULES))
    broken = "\r\n ".join(key[i:i + 20] for i in range(0, len(key), 20))
    assert donation.verify(f"\ufeff {broken}\u200b\n").name == "Ada"
    raw = json.dumps({**GOOD, "name": "Zoë 李"}, ensure_ascii=False).encode()
    assert donation.verify(sign(raw)).name == "Zoë 李"
    assert donation.verify(sign({**GOOD, "name": "A\u202eb\x00\n"})).name == "Ab"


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
        *(sign({k: v for k, v in GOOD.items() if k != gone}) for gone in TRIAL),
        *(sign({**GOOD, **change}) for change in (
            {"v": 1}, {"v": 2.0}, {"v": "2"}, {"inst": None}, {"inst": "0123-4567-89AB"},
            {"inst": CODE.lower()}, {"inst": CODE.replace("-", "")}, {"id": ""}, {"id": 7}, {"name": " "},
            {"name": "\u202e"}, {"name": None}, {"iat": "2027-02-30"}, {"iat": "20270105"},
            {"iat": 5})),
    ]
    assert {reason(key) for key in bad} == {"invalid"}
    monkeypatch.setattr(donation, "REVOKED", frozenset({"T-1"}))
    assert reason(key) == "revoked"
    monkeypatch.setattr(donation, "PUBLIC_KEY", "")
    assert reason(key) == "unavailable"


def test_one_hour_then_silence_only_with_a_key(folders):
    clock = Clock()
    kept = keeper(folders, clock)
    assert kept.silence == 3600
    clock.wait(3000)
    kept.close()
    assert keeper(folders, clock).silence == 600  # a restart does not start again
    (folders[0] / donation.FILE_NAME).unlink()  # nor does a reinstallation
    kept = keeper(folders, clock)
    clock.wait(601)
    assert kept.silence == 0
    clock.wait(50 * DAY)
    assert kept.silence == 0 and not kept.waiting
    kept.enter(sign(GOOD))
    assert kept.silence is None and keeper(folders, clock).silence is None


def test_three_days_only_once(folders):
    clock = Clock()
    kept = keeper(folders, clock)
    clock.wait(5000)
    assert kept.can_wait and kept.start_wait() and kept.waiting
    assert kept.silence == 3 * DAY
    kept.close()
    (folders[0] / donation.FILE_NAME).unlink()
    kept = keeper(folders, clock)
    clock.wait(3 * DAY - 10)
    assert kept.silence == 10 and not kept.start_wait()
    clock.wait(10)
    assert kept.silence == 0 and not kept.waiting and not kept.start_wait()
    # Asking during the first hour is never worse than not asking.
    for folder in folders:
        (folder / donation.FILE_NAME).unlink()
    kept = keeper(folders, clock)
    assert kept.start_wait() and kept.silence == 3 * DAY


def test_clock(folders):
    clock = Clock(1000.0)  # not set yet
    kept = keeper(folders, clock)
    assert kept.silence == 3600 and stored(folders[0])["instance"] == CODE and not kept.start_wait()
    clock.now = NOW
    assert kept.silence == 3600
    clock.wait(3600)
    clock.now = NOW - 30 * DAY  # going back changes nothing
    assert kept.silence == 0
    kept.close()
    assert keeper(folders, clock).silence == 0


def write(folder, code, key="", **times):
    data = {"donation": {"start": NOW, "seen": NOW, "wait": None, **times}, "license": key}
    if code:
        data["instance"] = code
    (folder / donation.FILE_NAME).write_text(json.dumps(data))


def stored(folder):
    return json.loads((folder / donation.FILE_NAME).read_text())


def test_instance_code(monkeypatch):
    for code in (CODE, "ZZZZ-ZZZZ-ZZZ7", OTHER):
        assert donation.valid_code(code)
    for code in ("0123-4567-89AT", "1023-4567-89AS", "0123-4567-89as", "0123456789AS", "", None, 7,
                 "OIL0-4567-89AS", CODE + "\n"):
        assert not donation.valid_code(code)
    monkeypatch.undo()
    made = {donation.new_code() for _ in range(500)}
    assert len(made) == 500 and all(map(donation.valid_code, made))


def test_code_survives_restart_and_reinstall(folders, monkeypatch):
    monkeypatch.undo()  # real random codes
    clock = Clock()
    code = keeper(folders, clock).code
    assert donation.valid_code(code)
    assert [stored(f)["instance"] for f in folders] == [code] * 2
    assert keeper(folders, clock).code == code
    (folders[0] / donation.FILE_NAME).unlink()
    assert keeper(folders, clock).code == code == stored(folders[0])["instance"]
    for folder in folders:
        (folder / donation.FILE_NAME).unlink()
    assert keeper(folders, clock).code != code  # everything deleted: a new instance


def test_key_of_another_instance(folders):
    clock = Clock()
    kept = keeper(folders, clock)
    with pytest.raises(donation.InvalidKey, match="other"):
        kept.enter(sign({**GOOD, "inst": OTHER}))
    assert kept.key is None and kept.silence is not None
    kept.enter(sign(GOOD))
    # The file of this instance copied to another one: checked again when starting.
    key = stored(folders[0])["license"]
    for folder in folders:
        write(folder, OTHER, key)
    kept = keeper(folders, clock)
    assert kept.key is None and kept.problem == "other" and kept.code == OTHER
    page = pages.donation_page("it", INGRESS, kept)
    assert "Questo codice è per un altro Home Assistant. Chiedi il tuo con il passo 2." in page
    kept.enter(sign({**GOOD, "inst": OTHER}))
    assert kept.silence is None and not kept.problem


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
            assert kept.code == OTHER and kept.silence is None
        write(one, OTHER)  # code and key apart
        write(two, CODE, sign({**GOOD, "inst": OTHER}))
        assert keeper(folders, clock).silence is None
        write(one, OTHER, sign({**GOOD, "inst": OTHER, "id": "T-2"}))  # both valid
        write(two, CODE, sign(GOOD))
        assert keeper(folders, clock).code == CODE


def test_updates_from_every_version(folders, caplog):
    """The files of 0.5, 0.6 and 1.0.0, with and without a key, also damaged."""
    clock = Clock()
    old = {"start": NOW - 20 * DAY, "seen": NOW, "grace": NOW - DAY}
    for section in ("preview", "trial"):
        for key in ("", sign(GOOD)):
            for folder in folders:
                (folder / donation.FILE_NAME).write_text(json.dumps(
                    {section: old, "instance": CODE, "license": key, "future": [1]}))
            kept = keeper(folders, clock)
            assert kept.code == CODE and not kept.problem
            assert kept.silence == (None if key else 3600)  # the hour starts now
            now = stored(folders[0])
            assert now[section] == old and now["future"] == [1] and now["license"] == key
    # Version 0.5.1 had neither the code nor this kind of key.
    dp1 = sign({k: v for k, v in {**GOOD, "v": 1}.items() if k != "inst"}, kind="DP1")
    for folder in folders:
        write(folder, "", dp1)
    kept = keeper(folders, clock)
    assert kept.code == CODE and kept.silence == 3600 and not kept.problem
    assert not caplog.records
    for text in ("", "[]", "{", '{"donation": 3}', '{"donation": {"start": "x", "seen": true}}',
                 '{"donation": {"start": NaN, "seen": 1e999}}', "[" * 5000):
        for folder in folders:
            (folder / donation.FILE_NAME).write_text(text)
        assert keeper(folders, clock).silence == 3600


def test_no_message_if_nothing_can_be_kept(folders, tmp_path, monkeypatch):
    clock = Clock()
    kept = keeper([tmp_path / "missing", tmp_path / "gone"], clock)
    clock.wait(DAY)
    assert kept.silence is None  # nobody could turn it off
    page = pages.donation_page("it", INGRESS, kept)
    assert "mailto:" not in page and 'id="key"' not in page and "non riesce a salvare" in page
    keeper(folders, clock).enter(sign(GOOD))
    before = [(f / donation.FILE_NAME).read_text() for f in folders]
    with monkeypatch.context() as broken:
        def refuse(*_, **__):
            raise PermissionError
        broken.setattr(donation.Path, "read_text", refuse)
        kept = keeper(folders, clock)
        clock.wait(DAY)
        assert kept.silence is None
        kept.close()
    assert [(f / donation.FILE_NAME).read_text() for f in folders] == before


def test_mail(folders):
    kept = keeper(folders, Clock())
    expected = {
        "it": ("Remote Dongle Mirror: donazione " + CODE,
               ["Codice istanza: " + CODE, "Componenti: messaggio", "Totale: 5 €", "Il mio nome: ", "Email usata su Ko-fi: "]),
        "en": ("Remote Dongle Mirror: donation " + CODE,
               ["Instance code: " + CODE, "Componenti: messaggio", "Total: €5", "My name: ", "E-mail used on Ko-fi: "]),
        "de": ("Remote Dongle Mirror: Spende " + CODE,
               ["Instanzcode: " + CODE, "Componenti: messaggio", "Summe: 5 €", "Mein Name: ", "E-Mail bei Ko-fi: "]),
    }
    for lang, (subject, lines) in expected.items():
        page = pages.donation_page(lang, INGRESS, kept)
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
        assert page.split("<script>")[0].count("mail.google.com") == 1


NEW = {"radio": ["radio"], "router": ["router"], "both": ["radio", "router"], "nothing": []}


def test_components_of_a_key():
    for key in (TRIAL, {**TRIAL, "inst": OTHER}):
        assert reason(sign(key)) == "test"
    assert reason(sign({**TRIAL, "id": "e909a55baf"})) == "revoked"
    assert reason(sign(TRIAL, Ed25519PrivateKey.generate())) == "invalid"
    for modules in NEW.values():
        key = donation.verify(sign({**GOOD, "mod": modules}))
        assert key.modules == set(modules)
    assert donation.verify(sign({**GOOD, "mod": ["router", "of a later version", "Radio", "router"]})).modules == {"router"}
    for bad in (None, "radio", "", {"radio": True}, {}, True, 0, 1, ["radio", 1], [None], [["radio"]]):
        assert reason(sign({**GOOD, "mod": bad})) == "invalid", bad
    # Changed by hand: "router" added, or "mod" taken away to look like a key of before.
    head, _, signature = sign({**GOOD, "mod": ["radio"]}).split(".")
    for payload in ({**GOOD, "mod": ["radio", "router"]}, TRIAL):
        assert reason(f"{head}.{b64(json.dumps(payload).encode())}.{signature}") == "invalid"


def test_what_each_key_opens(folders, monkeypatch):
    kept = keeper(folders, Clock())
    assert not kept.has("radio") and not kept.has("router")
    for bad in (sign({**GOOD, "mod": "radio"}), sign({**GOOD, "mod": ["radio"], "inst": OTHER}), KEY_OF_A_THIEF):
        with pytest.raises(donation.InvalidKey):
            kept.enter(bad)
    monkeypatch.setattr(donation, "REVOKED", frozenset({"T-9"}))
    with pytest.raises(donation.InvalidKey, match="revoked"):
        kept.enter(sign({**GOOD, "id": "T-9", "mod": ["radio"]}))
    assert kept.key is None and kept.silence is not None
    for modules in NEW.values():
        for folder in folders:
            (folder / donation.FILE_NAME).unlink()
        kept = keeper(folders, Clock())
        kept.enter(sign({**GOOD, "mod": modules}))
        for one in (kept, keeper(folders, Clock())):  # also after a restart
            assert one.silence is None  # every good key turns the message off
            assert [m for m in donation.MODULES if one.has(m)] == modules


KEY_OF_A_THIEF = sign({**GOOD, "mod": ["radio", "router"]}, Ed25519PrivateKey.generate())


def test_a_worse_key_never_takes_the_place_of_the_good_one(folders):
    names = list(NEW)
    keys = {n: sign({**GOOD, "id": f"T-{n}", "mod": NEW[n]}) for n in names}
    better = {"nothing": ["radio", "router", "both"], "radio": ["both"], "router": ["both"], "both": []}
    for first_one, second in itertools.product(names, names):
        for folder in folders:
            (folder / donation.FILE_NAME).unlink(missing_ok=True)
        kept = keeper(folders, Clock())
        kept.enter(keys[first_one])
        if second in better[first_one] or second == first_one:
            kept.enter(keys[second])
            assert kept.kept == keys[second]
        else:
            with pytest.raises(donation.InvalidKey, match="less"):
                kept.enter(keys[second])
            assert kept.kept == keys[first_one]
        for bad in ("", "DP2.a.b", KEY_OF_A_THIEF, sign(TRIAL), sign({**GOOD, "inst": OTHER}), sign({**GOOD, "mod": 5})):
            before = kept.kept
            with pytest.raises(donation.InvalidKey):
                kept.enter(bad)
            assert kept.kept == before == clean_of(folders)
    # The two files differ, because one could not be written: the one that opens more is taken.
    for one, two in (folders, folders[::-1]):
        for less, more in (("radio", "both"), ("nothing", "router")):
            write(one, CODE, keys[less])
            write(two, CODE, keys[more])
            assert keeper(folders, Clock()).kept == keys[more]


def clean_of(folders):
    found = {stored(f)["license"] for f in folders}
    assert len(found) == 1
    return found.pop()


@pytest.mark.parametrize("where", [(0, 1), (0,), (1,)])
def test_updated_with_a_trial_key(folders, where):
    """It opens nothing, the message is back and says what to do, and the instance code is the same."""
    for n, folder in enumerate(folders):
        # Also with another code in the other file: until now the one of the key was used.
        write(folder, CODE if n in where else "0000-0000-000" + donation._check_character("0" * 11), sign(TRIAL) if n in where else "")
    for _ in range(2):  # and after a restart
        kept = keeper(folders, Clock())
        assert kept.code == CODE and kept.key is None and kept.problem == "test" and kept.silence is not None
        assert not any(map(kept.has, donation.MODULES))
        for lang, words in (("it", "Questo codice era di prova. Chiedi quello nuovo con il passo 1."),
                            ("en", "This was only a test code. Ask for the new one with step 1."),
                            ("de", "Dieser Code war nur ein Testcode. Fordere den neuen mit Schritt 1 an.")):
            page = pages.donation_page(lang, INGRESS, kept)
            assert f'role="alert">{words}</p>' in page and CODE in page and page.count(words) == 2
        with pytest.raises(donation.InvalidKey, match="test"):
            kept.enter(sign(TRIAL))
    kept.enter(sign(GOOD))
    assert not kept.problem and kept.silence is None and all(map(kept.has, donation.MODULES))
    assert keeper(folders, Clock()).kept == sign(GOOD)


def mails_of(page):
    return json.loads(re.search(r"mails=(\{.*\}),note=", page)[1])


def test_choosing_the_components(folders):
    """What is ticked, the total and the e-mail, for who has nothing, something or everything."""
    def ticked(page):
        return re.findall(r'<input type="checkbox" value="(\w+)"[^>]* checked', page)

    def active(page):
        return re.findall(r'value="(\w+)"[^>]*>(?:(?!</label>).)*<b>✓', page, re.S)

    kept = keeper(folders, Clock())
    for chosen, total in (((), 5), (("radio",), 10), (("router",), 10), (("radio", "router"), 15), (("evil", "<b>"), 5)):
        page = pages.donation_page("it", INGRESS, kept, False, chosen)
        right = [m for m in donation.MODULES if m in chosen]
        assert ticked(page) == ["message", *right] and active(page) == []
        assert f'<b id="total">{total} €</b>' in page and "<b>&lt;" not in page
        line = "Componenti: " + (", ".join(right) or "messaggio")
        assert mails_of(page)[",".join(right)]["plain"].count(line + f"\nTotale: {total} €\n") == 1
        assert line in re.search(r'<textarea id="mail".*?</textarea>', page, re.S)[0]
    assert set(mails_of(page)) == {"", "radio", "router", "radio,router"}
    for lang in pages.TEXTS:  # read by a program: the same in every language
        assert "\nComponenti: radio, router\n" in mails_of(pages.donation_page(lang, INGRESS, kept))["radio,router"]["plain"]

    kept.enter(sign({**GOOD, "mod": ["radio"]}))
    page = pages.donation_page("it", INGRESS, kept, False, ["radio"])  # it is already active
    assert active(page) == ["message", "radio"] and '<b id="total">0 €</b>' in page
    assert "Grazie!" in page and 'id="key"' in page and "mailto:" not in page.split("<script>")[0]
    page = pages.donation_page("it", INGRESS, kept, False, ["router"])
    # Only the new one is paid, but the new code must have them all.
    assert '<b id="total">5 €</b>' in page and "Componenti: radio, router\nTotale: 5 €" in page
    assert set(mails_of(page)) == {"", "router"} and "sostituisce quello di adesso" in page
    kept.enter(sign({**GOOD, "mod": ["radio", "router"]}))
    page = pages.donation_page("it", INGRESS, kept)
    assert page.count("<b>Attivo</b>") == 3 and "<form" not in page and pages.KOFI not in page


def test_line_for_kofi(folders):
    """Only what is paid now, the same in every language: Codici Donazioni reads it."""
    lines = {"": "messaggio", "radio": "radio", "router": "router", "radio,router": "radio, router"}
    kept = keeper(folders, Clock())
    for lang in pages.TEXTS:
        page = pages.donation_page(lang, INGRESS, kept, False, ["router"])
        assert {k: m["line"] for k, m in mails_of(page).items()} == {k: f"{CODE} {v}" for k, v in lines.items()}
        assert re.search(r'<input id="line" readonly [^>]*value="([^"]*)"', page)[1] == f"{CODE} router"
        assert page.index('id="line"') < page.index('id="kofi"') < page.index('id="gmail"')
        assert f'href="{pages.KOFI}" target="_blank"' in page  # the address alone, without the line
    kept.enter(sign({**GOOD, "mod": ["radio"]}))
    page = pages.donation_page("it", INGRESS, kept)
    assert {k: m.get("line") for k, m in mails_of(page).items()} == {"": None, "router": f"{CODE} router"}
    assert '<div id="paste" class="paste" hidden>' in page and pages.KOFI not in page.split("<script>")[0]


def test_nothing_of_before_is_promised():
    repo = panel.Path(panel.__file__).parents[2]
    texts = [json.dumps(pages.TEXTS, ensure_ascii=False), (repo / "README.md").read_text("utf-8"),
             (repo / "sonoff_dongle_panel/DOCS.md").read_text("utf-8")]
    for text in texts:
        assert not re.search(r"lo scegli tu:|L'importo lo scegli tu|choose the amount|Betrag bestimmst du|Non puoi donare|cannot donate"
                             r"|nicht spenden\?", text)
        assert "ko-fi.com/edisonacdc" in text or text is texts[0]
    log = (repo / "sonoff_dongle_panel/CHANGELOG.md").read_text("utf-8").split("## 1.5.3")[0]
    for words in ("Analisi radio ora richiede una donazione di 5 €", "Radio analysis now needs a donation of €5",
                  "Funkanalyse braucht jetzt eine Spende von 5 €"):
        assert words in log
    for text in (*texts, log):
        assert not re.search(r"per sempre|forever|für immer|già un codice|already ha[sd] a code|schon einen Code", text)


def test_mail_says_nothing_about_the_house(folders):
    dongle = discovery.Dongle("S1", "Secret-name", "192.168.1.10", brand=discovery.SMLIGHT)
    page = pages.donation_page("it", INGRESS, keeper(folders, Clock()))
    link, gmail, plain = pages.donation_mail("it", CODE)
    assert all(html.escape(part) in page for part in (link, gmail, plain))
    for secret in ("Secret-name", "192.168", "ingress", INGRESS):
        assert secret not in link + gmail + plain


def test_page_in_every_language(folders):
    clock = Clock()
    kept = keeper(folders, clock)
    for lang, text in pages.TEXTS.items():
        page = pages.donation_page(lang, INGRESS, kept)
        for key in ("step1", "step1_text", "pick", "step2", "activate", "wait_offer", "m_radio_text", "m_router_text"):
            assert html.escape(text[key]) in page
        said = re.sub("<[^>]+>", "", re.search(r'<div id="paste"[^>]*>(<p>.*?</p>)', page)[1])
        assert html.unescape(said) == text["amount"].replace("{total}", pages.euros(lang, 5))
        assert f'href="{INGRESS}/"' in page  # back to the list, but not above a console
        assert f'href="{INGRESS}/"' not in pages.donation_page(lang, INGRESS, kept, True)
    kept.start_wait()
    page = pages.donation_page("it", INGRESS, kept)
    assert 'id="offer" class="note" hidden' in page and 'id="waiting" role="status">' in page
    clock.wait(4 * DAY)
    page = pages.donation_page("it", INGRESS, kept)
    assert 'id="offer" class="note" hidden' in page and 'id="waiting" role="status" hidden' in page
    kept.enter(sign({**GOOD, "name": "<img src=x>"}))
    for lang, text in pages.TEXTS.items():
        page = pages.donation_page(lang, INGRESS, kept)
        assert html.escape(text["thanks"]) in page and CODE in page
        assert "<img" not in page and "mailto:" not in page and "<form" not in page
    assert pages.TEXTS["it"]["thanks"] == "Grazie! Il messaggio della donazione è spento."


def test_message_is_in_the_list_and_above_the_console():
    for lang, text in pages.TEXTS.items():
        for page in (pages.list_page(lang, INGRESS, []), pages.frame_page(lang, INGRESS, "a", "b")):
            box = re.search(r"<dialog.*?</dialog>", page, re.S)[0]
            assert " open" not in box.split(">")[0]  # it is popup.js that shows it
            for key in ("donate", "donate_text", "donate_button", "donated", "later"):
                assert html.escape(text[key]) in box
            assert 'id="popup-donate"' in box and pages.KOFI not in box  # first the page with the line
            assert '"every": 120' in page
    page = pages.list_page("it", INGRESS, [], True)
    assert 'id="donate" hidden' in page and f'id="donated" href="{INGRESS}/donation">' in page


def test_never_during_a_transfer():
    app = panel.Panel(panel.Options(), None, None)
    assert not app.transferring
    now = panel.time.monotonic
    link = panel.relay.Relay(None, "a", None)
    app._relays["x"] = link
    assert not app.transferring
    for method in (*panel.relay.FIRMWARE, *panel.relay.BACKUP):
        link._transferred = float("-inf")
        link._updating_until = 0.0
        link._note_request({"method": method, "seq": 1, "chunk": 1, "chunkTotal": 1})
        link._updating_until = 0.0  # finished: the dongle may be restarting
        assert app.transferring, method
    link._transferred = now() - panel.CALM_SECONDS - 1
    assert not app.transferring
    link._updating_until = now() + 100  # still writing when the connection ends
    app._note_end(link)
    app._relays.clear()
    assert app.transferring
    app._calm_at = 0.0
    window = panel.smlight.Window(discovery.Dongle("S1", "x", "192.168.1.10"), "u")
    app.smlight._windows[window.dongle.id] = window
    assert not app.transferring
    window.transfers = 1
    assert app.transferring
    window.transfers = 0
    window.extend(5)
    app.smlight._end(window, "console")
    assert app.transferring and not app.smlight.windows


@needs_nginx
def test_from_the_browser(tmp_path, caplog):
    async def scenario():
        async with House(tmp_path, {"127.0.0.1": FakeDongle()}) as house:
            await house.announce()
            own = {"X-Panel-Donation": "1"}

            async def post(path, body="", headers=own):
                async with house.browser.post(
                    house.front + path, data=body.encode(), headers=headers
                ) as r:
                    return r.status, await r.json() if r.status == 200 else None

            async def status():
                return json.loads((await house.get("/donation/status"))[1])

            ws = await house.open()
            await first(ws)
            assert 0 < (await status())["wait"] <= 3600
            clock = Clock(house.keeper._seen + 3601)
            house.keeper._clock = lambda: clock.now
            assert await status() == {"wait": 0, "busy": False}

            # Everything goes on as before.
            assert (await house.list())["Dongle-M_TEST"]["state"] == "online"
            assert (await house.get(house.base()))[0] == 200
            await echo(ws)

            # A backup is being saved, in any window.
            relay = next(iter(house.app._relays.values()))
            relay._note_request({"method": "Device.DownloadBackup", "seq": 1})
            assert (await status())["busy"]
            relay._transferred, relay._updating_until = float("-inf"), 0.0

            assert (await post("/donation", sign(GOOD), {}))[0] == 403
            assert (await post("/donation/wait", "", {**own, "Sec-Fetch-Site": "cross-site"}))[0] == 403
            assert (await post("/donation/wait", "", {**own, "X-Remote-User-Groups": "x"}))[0] == 403
            assert (await house.get("/donation/wait"))[0] == 405
            assert (await post("/donation", "x" * 9000))[0] == 413
            assert (await post("/donation/status"))[0] == 403
            assert (await status())["wait"] == 0

            assert await post("/donation/wait") == (200, {"waiting": True})
            assert (await status())["wait"] == pytest.approx(3 * DAY, abs=5)
            clock.now += 3 * DAY + 1
            assert await post("/donation/wait") == (200, {"waiting": False})  # only once
            assert (await status())["wait"] == 0

            assert await post("/donation", "DP2.a.b") == (200, {"error": "invalid"})
            assert await post("/donation", sign(TRIAL)) == (200, {"error": "test"})
            assert await post("/donation", sign({**GOOD, "inst": OTHER})) == (200, {"error": "other"})
            assert 'id="donate">' in (await house.get("/"))[1]
            assert '<b id="total">10 €</b>' in (await house.get("/donation?add=router"))[1]
            assert await post("/donation", sign(GOOD)) == (200, {"error": ""})
            assert (await status())["wait"] is None
            assert 'id="donate" hidden' in (await house.get("/"))[1]
            # A component less is refused, and the parameter of the boxes arrives through nginx.
            assert await post("/donation", sign({**GOOD, "mod": ["radio"]})) == (200, {"error": "less"})
            for path in ("/donation", "/donation?inside", "/donation?add=router"):
                assert "Grazie! Il messaggio della donazione" in (await house.get(path))[1]
            await echo(ws)

    asyncio.run(scenario())
    assert "DP2" not in caplog.text and CODE not in caplog.text
