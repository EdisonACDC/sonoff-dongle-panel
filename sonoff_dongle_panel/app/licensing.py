"""Trial period and licence. Everything is checked here, offline: nothing is sent.

A key is "DP2.<payload>.<signature>", in base64url without "=". The signature is
Ed25519 over the ASCII bytes of "DP2.<payload>". It is valid for one instance of the
app, recognised by a random code.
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

# While this is False the console always opens. It becomes True with version 1.0.0,
# which counts its own days: those of the earlier versions are not used.
ENFORCED = False

# Public key that verifies the licences: 32 bytes in base64url. It is not a secret.
PUBLIC_KEY = "lRFyF99IXhZGLmNE8G2MfwEDrm55d9siUnYILFjZM7g"
# IDs of the licences that are no longer valid.
REVOKED: frozenset[str] = frozenset()

DAY = 86400
TRIAL_DAYS = 10
GRACE_DAYS = 3
SAVE_SECONDS = 3600  # how often the time seen is written, to spare the disk
TICK_SECONDS = 600
CLOCK_START = 1_798_502_400  # 2026-12-29: an earlier clock is certainly wrong
MAX_KEY = 4096
FILE_NAME = "license.json"
# /data is deleted when the app is uninstalled, its configuration folder is not.
FOLDERS = (Path("/data"), Path("/config"))

BASE64URL_RE = re.compile(r"[A-Za-z0-9_-]+")
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # of the instance codes: no I, L, O, U
CODE_RE = re.compile(f"[{ALPHABET}]{{4}}(-[{ALPHABET}]{{4}}){{2}}")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)
INVISIBLE = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"))


class InvalidKey(Exception):
    """The reason is one of: unavailable, invalid, revoked, other."""


@dataclass(frozen=True)
class License:
    id: str
    name: str
    issued: date
    instance: str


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


def verify(key: str) -> License:
    """Return the licence, or raise InvalidKey. The instance is checked by the caller."""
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
        license_id, name, instance = data["id"], data["name"], data["inst"]
        if not valid_code(instance):
            raise ValueError
        if not isinstance(license_id, str) or not isinstance(name, str):
            raise ValueError
    except (InvalidSignature, ValueError, KeyError, TypeError, RecursionError):
        raise InvalidKey("invalid") from None
    # Control characters could disguise the name on the page.
    name = "".join(c for c in name if unicodedata.category(c)[0] != "C").strip()
    if not license_id.strip() or not name:
        raise InvalidKey("invalid")
    if license_id in REVOKED:
        raise InvalidKey("revoked")
    return License(license_id, name[:200], issued, instance)


def _time(value) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        value = float(value)
    except OverflowError:
        return None
    return value if math.isfinite(value) and value >= CLOCK_START else None


@dataclass(frozen=True)
class Status:
    kind: str  # licensed, trial, grace or ended
    days: int = 0  # still available, the current one included
    name: str = ""
    issued: date | None = None
    code: str = ""


class Keeper:
    """Remembers code, trial and licence in two places, and answers what is allowed.

    If they cannot be kept, nobody is locked out.
    """

    def __init__(self, folders=FOLDERS, clock=time.time, steady=time.monotonic) -> None:
        self._files = [Path(folder) / FILE_NAME for folder in folders]
        self._clock, self._steady = clock, steady
        self._section = "trial" if ENFORCED else "preview"
        self._others: dict = {}  # days counted by other versions, kept as they are
        self._start: float | None = None
        self._seen: float | None = None  # the latest time known: it never goes back
        self._grace: float | None = None
        self._key = ""
        self.code = ""  # of this instance
        self.license: License | None = None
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
            for name in ("trial", "preview"):
                if name != self._section and isinstance(data.get(name), dict):
                    self._others.setdefault(name, data[name])
            times = data.get(self._section)
            if isinstance(times, dict):
                start, seen, grace = (_time(times.get(k)) for k in ("start", "seen", "grace"))
                self._start = min(filter(None, (self._start, start)), default=None)
                self._seen = max(filter(None, (self._seen, seen)), default=None)
                self._grace = min(filter(None, (self._grace, grace)), default=None)
            if valid_code(data.get("instance")):
                codes.add(data["instance"])
            if isinstance(data.get("license"), str):
                keys.append(data["license"])
        self._hands_off = unreadable and not found
        self._choose(sorted(codes), keys)

    def _choose(self, codes: list[str], keys: list[str]) -> None:
        """Pick code and licence, always the same ones whatever the order of the files.

        If the codes differ, the one with a valid licence wins.
        """
        good = []
        for key in keys:
            if not clean(key).startswith("DP2."):
                continue  # nothing, or a key of the old kind: back to the trial
            try:
                good.append((verify(key), key))
            except InvalidKey as err:
                self._key = self._key or key  # a later version may accept it
                if str(err) == "revoked":
                    self.problem = "revoked"
        good.sort(key=lambda pair: (pair[0].instance, pair[0].issued, pair[0].id))
        for found, key in good:
            if found.instance in codes:
                self.license, self._key, self.code = found, key, found.instance
                self.problem = ""
                return
        if good:
            self._key, self.problem = good[0][1], "other"
        self.code = codes[0] if codes else new_code()

    def _save(self) -> bool:
        if self._hands_off:
            self.reliable = False
            return False
        times = {"start": self._start, "seen": self._seen, "grace": self._grace}
        data = {
            **self._others, self._section: times,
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
        """Move the time forward. If the clock goes back, the days still pass."""
        steady, clock = self._steady(), self._clock()
        passed, self._ticked = max(0.0, steady - self._ticked), steady
        if self._seen is None:
            if clock < CLOCK_START:
                return  # the clock is not set yet: the trial has not started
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

    def _left(self, start: float | None, days: int) -> int:
        if start is None or self._seen is None:
            return days
        return max(0, math.ceil((start + days * DAY - self._seen) / DAY))

    @property
    def status(self) -> Status:
        self.tick()
        if self.license:
            found = self.license
            return Status("licensed", name=found.name, issued=found.issued, code=self.code)
        if days := self._left(self._start, TRIAL_DAYS):
            return Status("trial", min(days, TRIAL_DAYS))
        if self._grace is not None and (days := self._left(self._grace, GRACE_DAYS)):
            return Status("grace", min(days, GRACE_DAYS))
        return Status("ended")

    @property
    def grace_available(self) -> bool:
        return self._grace is None and self.status.kind == "ended"

    @property
    def allowed(self) -> bool:
        """Tell whether a new console may be opened."""
        return not ENFORCED or self.status.kind != "ended" or not self.reliable

    def enter(self, key: str) -> License:
        """Keep a valid key, or raise InvalidKey and change nothing."""
        found = verify(key)
        if found.instance != self.code:
            raise InvalidKey("other")
        self.license, self._key, self.problem = found, clean(key), ""
        self._save()
        LOG.info("Licence accepted")
        return found

    def start_grace(self) -> bool:
        """Three more days for who has paid and is waiting for the key. Only once."""
        if not self.grace_available:
            return False
        self._grace = self._seen
        self._save()
        return True
