"""When to show the message about donations, and the key that turns it off and opens the components.

The consoles never depend on it. The components are the radio analysis (analysis.py) and the separate app
(router.py). Keys are checked here, offline: nothing is sent.

A key is "DP2.<payload>.<signature>", in base64url without "=". The signature is
Ed25519 over the ASCII bytes of "DP2.<payload>". It is valid for one instance of the
app, recognised by a random code. "mod" lists the components it opens; the keys given
before it existed do not have it, and open everything, forever.
"""

import base64
import binascii
import json
import logging
import math
import os
import re
import secrets
import tempfile
import time
import unicodedata
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

LOG = logging.getLogger("panel")

# The two times of the message: the first one after the first start of the app, then how
# often it comes back while a page of the app is open.
FIRST_SECONDS = 60 * 60
EVERY_SECONDS = 2 * 60

# Public key that verifies the keys: 32 bytes in base64url. It is not a secret.
PUBLIC_KEY = "lRFyF99IXhZGLmNE8G2MfwEDrm55d9siUnYILFjZM7g"
# IDs of the keys that are no longer valid. The first one was only a test.
REVOKED: frozenset[str] = frozenset({"e909a55baf"})

MODULES = ("radio", "router")  # what a key may open, besides turning the message off
EUROS = 5  # for the message, and for each component

DAY = 86400
WAIT_DAYS = 3  # silence for who has written and is waiting for the key, only once
SAVE_SECONDS = 3600  # how often the time seen is written, to spare the disk
TICK_SECONDS = 600
CLOCK_START = 1_798_502_400  # 2026-12-29: an earlier clock is certainly wrong
MAX_KEY = 4096
FILE_NAME = "license.json"  # the name and the format of versions 0.5 and 0.6
SECTION = "donation"  # our times in that file
# /data is deleted when the app is uninstalled, its configuration folder is not.
FOLDERS = (Path("/data"), Path("/config"))

BASE64URL_RE = re.compile(r"[A-Za-z0-9_-]+")
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # of the instance codes: no I, L, O, U
CODE_RE = re.compile(f"[{ALPHABET}]{{4}}(-[{ALPHABET}]{{4}}){{2}}")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)
INVISIBLE = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"))


class InvalidKey(Exception):
    """The reason is one of: unavailable, invalid, revoked, other, less."""


@dataclass(frozen=True)
class Key:
    id: str
    name: str
    issued: date
    instance: str
    modules: frozenset[str] = frozenset(MODULES)
    everything: bool = True  # given before the components: also what does not exist yet

    def covers(self, other: "Key") -> bool:
        """Whether nothing is lost by replacing the other one with this."""
        return self.everything or (not other.everything and self.modules >= other.modules)


def _check_character(random_part: str) -> str:
    total = sum((2 * i + 1) * ALPHABET.index(c) for i, c in enumerate(random_part))
    return ALPHABET[total % 32]


def new_code() -> str:
    """A random code: it says nothing about the house or the network."""
    code = "".join(secrets.choice(ALPHABET) for _ in range(11))
    code += _check_character(code)
    return "-".join((code[:4], code[4:8], code[8:]))


def valid_code(code) -> bool:
    if not isinstance(code, str) or not CODE_RE.fullmatch(code):
        return False
    plain = code.replace("-", "")
    return _check_character(plain[:11]) == plain[11]


def _decode(text: str) -> bytes:
    if not BASE64URL_RE.fullmatch(text):
        raise InvalidKey("invalid")
    try:
        raw = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except (binascii.Error, ValueError):
        raise InvalidKey("invalid") from None
    if base64.urlsafe_b64encode(raw).rstrip(b"=").decode() != text:
        raise InvalidKey("invalid")
    return raw


def clean(key: str) -> str:
    """Remove the spaces and new lines that an e-mail may add."""
    return "".join(key.translate(INVISIBLE).split())


def verify(key: str) -> Key:
    """Return the key's data, or raise InvalidKey. The instance is checked by the caller."""
    if not PUBLIC_KEY:
        raise InvalidKey("unavailable")
    if len(key) > MAX_KEY:
        raise InvalidKey("invalid")
    parts = clean(key).split(".")
    if len(parts) != 3 or parts[0] != "DP2":
        raise InvalidKey("invalid")
    payload, signature = _decode(parts[1]), _decode(parts[2])
    try:
        signed = f"DP2.{parts[1]}".encode("ascii")
        Ed25519PublicKey.from_public_bytes(_decode(PUBLIC_KEY)).verify(signature, signed)
        data = json.loads(payload.decode("utf-8"))
        issued = data["iat"]
        if type(data["v"]) is not int or data["v"] != 2 or not DATE_RE.fullmatch(issued):
            raise ValueError
        issued = date.fromisoformat(issued)
        key_id, name, instance = data["id"], data["name"], data["inst"]
        if not valid_code(instance):
            raise ValueError
        if not isinstance(key_id, str) or not isinstance(name, str):
            raise ValueError
        modules = data.get("mod", [])
        if not isinstance(modules, list) or not all(isinstance(m, str) for m in modules):
            raise ValueError
    except (InvalidSignature, ValueError, KeyError, TypeError, RecursionError):
        raise InvalidKey("invalid") from None
    # Control characters could disguise the name on the page.
    name = "".join(c for c in name if unicodedata.category(c)[0] != "C").strip()
    if not key_id.strip() or not name:
        raise InvalidKey("invalid")
    if key_id in REVOKED:
        raise InvalidKey("revoked")
    if "mod" not in data:
        return Key(key_id, name[:200], issued, instance)
    return Key(key_id, name[:200], issued, instance, frozenset(modules) & set(MODULES), False)


def _time(value) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        value = float(value)
    except OverflowError:
        return None
    return value if math.isfinite(value) and value >= CLOCK_START else None


class Keeper:
    """Remembers instance code, key and times in two places.

    If they cannot be kept, the message never appears: nobody could turn it off.
    """

    def __init__(self, folders=FOLDERS, clock=time.time, steady=time.monotonic) -> None:
        self._files = [Path(folder) / FILE_NAME for folder in folders]
        self._clock, self._steady = clock, steady
        self._others: dict = {}  # what other versions wrote, kept as it is
        self._start: float | None = None
        self._seen: float | None = None  # the latest time known: it never goes back
        self._wait: float | None = None  # when the days of silence started
        self._key = ""
        self.code = ""  # of this instance
        self.key: Key | None = None  # valid: the message is off
        self.problem = ""  # why the key kept is not accepted: revoked or other
        self._hands_off = False  # the files exist but cannot be read: do not replace them
        self.reliable = True
        self._ticked = steady()
        self._saved = float("-inf")
        self._load()
        self._save()  # the code must be kept from the first start
        self.tick()

    def _load(self) -> None:
        codes: set[str] = set()
        keys: list[str] = []
        found = unreadable = False
        for file in self._files:
            try:
                if not file.is_file():
                    continue
                data = json.loads(file.read_text("utf-8")[:65536])
                if not isinstance(data, dict):
                    raise ValueError
            except (OSError, ValueError, RecursionError) as err:
                LOG.warning("Cannot read %s (%s)", file, type(err).__name__)
                unreadable = unreadable or isinstance(err, OSError)
                continue
            found = True
            for name, value in data.items():
                if name not in (SECTION, "instance", "license"):
                    self._others.setdefault(name, value)
            times = data.get(SECTION)
            if isinstance(times, dict):
                start, seen, wait = (_time(times.get(k)) for k in ("start", "seen", "wait"))
                self._start = min(filter(None, (self._start, start)), default=None)
                self._seen = max(filter(None, (self._seen, seen)), default=None)
                self._wait = min(filter(None, (self._wait, wait)), default=None)
            if valid_code(data.get("instance")):
                codes.add(data["instance"])
            if isinstance(data.get("license"), str):
                keys.append(data["license"])
        self._hands_off = unreadable and not found
        self._choose(sorted(codes), keys)

    def _choose(self, codes: list[str], keys: list[str]) -> None:
        """Pick code and key, always the same ones whatever the order of the files.

        If the codes differ, the one with a valid key wins. Of two keys, the one that opens more.
        """
        good = []
        for key in keys:
            if not clean(key).startswith("DP2."):
                continue  # nothing, or a key of the old kind
            try:
                good.append((verify(key), key))
            except InvalidKey as err:
                self._key = self._key or key  # a later version may accept it
                if str(err) == "revoked":
                    self.problem = "revoked"
        good.sort(key=lambda pair: (pair[0].instance, not pair[0].everything, -len(pair[0].modules),
                                    -pair[0].issued.toordinal(), pair[0].id))
        for found, key in good:
            if found.instance in codes:
                self.key, self._key, self.code = found, key, found.instance
                self.problem = ""
                return
        if good:
            self._key, self.problem = good[0][1], "other"
        self.code = codes[0] if codes else new_code()

    def _save(self) -> bool:
        if self._hands_off:
            self.reliable = False
            return False
        times = {"start": self._start, "seen": self._seen, "wait": self._wait}
        data = {
            **self._others, SECTION: times,
            "instance": self.code, "license": self._key,
        }
        text = json.dumps(data, indent=1)
        written = 0
        for file in self._files:
            temporary = None
            try:
                # A new file put in place at once: never half written.
                handle, temporary = tempfile.mkstemp(dir=file.parent, prefix=".license-")
                with os.fdopen(handle, "w", encoding="utf-8") as out:
                    out.write(text)
                    out.flush()
                    os.fsync(out.fileno())
                os.replace(temporary, file)
                written += 1
            except OSError as err:
                LOG.warning("Cannot write %s (%s)", file, type(err).__name__)
                if temporary:
                    Path(temporary).unlink(missing_ok=True)
        self.reliable = written > 0
        self._saved = self._steady()
        return self.reliable

    def tick(self) -> None:
        """Move the time forward, also if the clock goes back."""
        steady, clock = self._steady(), self._clock()
        passed, self._ticked = max(0.0, steady - self._ticked), steady
        if self._seen is None:
            if clock < CLOCK_START:
                return  # the clock is not set yet
            self._seen = clock
        else:
            self._seen = max(clock, self._seen + passed)
        new = self._start is None
        if new:
            self._start = self._seen
        self._start = min(self._start, self._seen)
        if new or steady - self._saved >= SAVE_SECONDS:
            self._save()

    def close(self) -> None:
        self.tick()
        if self._seen is not None:
            self._save()

    @property
    def silence(self) -> float | None:
        """Seconds before the message may appear. None: never."""
        self.tick()
        if self.key or not self.reliable:
            return None
        if self._start is None:
            return FIRST_SECONDS
        until = self._start + FIRST_SECONDS
        if self._wait is not None:
            until = max(until, self._wait + WAIT_DAYS * DAY)
        return max(0.0, until - self._seen)

    def has(self, module: str) -> bool:
        """Whether this component is open."""
        return self.key is not None and module in self.key.modules

    @property
    def kept(self) -> str:
        """The key as it is written, only for router.py."""
        return clean(self._key)

    @property
    def can_wait(self) -> bool:
        return not self.key and self._wait is None and self._seen is not None

    @property
    def waiting(self) -> bool:
        self.tick()
        return self._wait is not None and self._seen < self._wait + WAIT_DAYS * DAY

    def enter(self, key: str) -> Key:
        """Keep a valid key, or raise InvalidKey and change nothing."""
        found = verify(key)
        if found.instance != self.code:
            raise InvalidKey("other")
        if self.key and not found.covers(self.key):
            if found.modules >= self.key.modules:
                return self.key  # the same components: the old key, that opens everything, stays
            raise InvalidKey("less")
        self.key, self._key, self.problem = found, clean(key), ""
        self._save()
        LOG.info("Key accepted: %s", ", ".join(sorted(found.modules)) or "only the message about donations")
        return found

    def start_wait(self) -> bool:
        """Some days of silence while the key arrives. Only once."""
        self.tick()
        if not self.can_wait:
            return False
        self._wait = self._seen
        self._save()
        return True
