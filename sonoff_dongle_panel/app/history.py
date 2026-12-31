"""The errors of the last days, collected a little at a time and saved in the app's folder.

Of each error only the time, the network, the device and the kind are kept, never the line
of the log. Beside them: which periods are covered, so that a hole is never taken for
"no errors", and the point reached in each log, so that no line is counted twice.
"""

import json
import logging
import os
import tempfile
from collections import Counter, deque
from datetime import datetime, timedelta
from hashlib import blake2b
from pathlib import Path

import radio
import supervisor

LOG = logging.getLogger("panel")

FILE_NAME = "radio_history.json"
VERSION = 1
KEEP = timedelta(days=7)
MAX_EVENTS = 20_000  # for each network
MAX_BYTES = 3 * 1024 * 1024
MAX_NETWORKS = 12
LATE = 25 * 60  # seconds without a reading: more than this is a hole
TIPS = 5  # the last lines of a log, recognised by their print, tell where it was left
STARTS = ("start", "firmware")
DAY = 86400


def _time(value) -> float:
    if not 0 <= (value := float(value)) < 1e11:
        raise ValueError
    return value


def digest(line: str) -> str:
    return blake2b(radio.ANSI.sub("", line).strip().encode(), digest_size=8).hexdigest()


class Tail:
    """Finds, in the lines that arrive, the last ones already read."""

    def __init__(self, tips: list[str]) -> None:
        self._wanted = deque(tips)
        self._window: deque[str] = deque(maxlen=max(len(tips), 1))
        self.heads: list[str] = []  # the first lines, to join what comes before them
        self.tips: deque[str] = deque(maxlen=TIPS)
        self.count = 0
        self.found = False

    def feed(self, line: str) -> bool:
        """Is this line new, that is after the last ones already read?"""
        new, mark = self.found, digest(line)
        self.count += 1
        self.tips.append(mark)
        if len(self.heads) < TIPS:
            self.heads.append(mark)
        if not new and self._wanted:
            self._window.append(mark)
            self.found = self._window == self._wanted
        return new


class History:
    """What is known of one network. Times are seconds since 1970: no hour is ambiguous."""

    def __init__(self) -> None:
        self.cover: list[list[float]] = []  # periods without holes: from, to
        self.events: list[list] = []  # time, kind, device, times
        self.line = 0.0  # time of the last line read
        self.firmware = ""
        self.seen: dict[str, int] = {}  # ZHA: how many times each error was already counted

    # ------------------------------------------------------------------- collecting

    def _covered(self, begin: float, end: float, joined: bool) -> None:
        if self.cover and (joined or begin <= self.cover[-1][1]):
            self.cover[-1][1] = max(self.cover[-1][1], end)
        else:
            self.cover.append([begin, max(begin, end)])

    def _put(self, when: float, kind: str, name: str, times: int = 1) -> None:
        if kind[:2] == "r_":
            # Notices are many and weigh little: one entry an hour for each device.
            for event in reversed(self.events[-500:]):
                if event[1] in STARTS or when - event[0] > 3600:
                    break
                if event[1] == kind and event[2] == name:
                    event[3] += times
                    return
        self.events.append([when, kind, name, times])

    def add(self, reader: radio.LogReader, now: float, joined: bool, complete: bool = True,
            started: float | None = None) -> None:
        """Add what a reader found in new lines. joined: they follow the last ones read."""
        first, last, events = reader.moments(now)
        if first is None and not (joined and self.cover):
            return
        # After a hole, or if the point reached was lost: never count again what is older.
        after = self.line if not joined else 0
        for when, kind, name in events:
            if when <= after:
                continue
            if kind == "start":
                self._start(when)
            elif kind[:3] == "fw:":
                if self.firmware and self.firmware != kind[3:]:
                    self._changed(when)
                self.firmware = kind[3:]
            else:
                self._put(when, kind, name)
        # A log that stays silent is still a log that was read up to now.
        end = now if complete else last or 0
        self._covered(first if first is not None else now, end, joined)
        self.line = max(self.line, last or 0)
        if started and self.cover[0][0] <= started <= now:
            self._start(started)
        self.trim(now)

    def _start(self, when: float) -> None:
        # The log and Zigbee2MQTT itself may both tell the same start.
        if not any(e[1] in STARTS and abs(e[0] - when) < 600 for e in self.events[-2000:]):
            self.events.append([when, "start", "", 1])

    def add_before(self, reader: radio.LogReader, now: float, back: dict) -> bool:
        """Add an older part of the log. back: where the period that it completes begins, and the
        first firmware found in it. False if there is nothing more to look for."""
        index = next((i for i, c in enumerate(self.cover) if abs(c[0] - back["from"]) < 2), None)
        first, last, events = reader.moments(back["from"])
        if index is None or first is None or reader.undated or first > back["from"]:
            return False
        known = self.cover[index - 1][1] if index else 0  # what is older was already counted
        old = History()
        for when, kind, name in events:
            if when <= known:
                continue
            if kind == "start":
                old._start(when)
            elif kind[:3] == "fw:":
                if old.firmware and old.firmware != kind[3:]:
                    old._changed(when)
                old.firmware = kind[3:]
                back["old"] = back.get("old") or [old.firmware, when]
            else:
                old._put(when, kind, name)
        starts = [e[0] for e in self.events if e[1] in STARTS]
        self.events = sorted(
            [e for e in old.events if e[1] not in STARTS or all(abs(e[0] - s) >= 600 for s in starts)]
            + self.events, key=lambda e: e[0])
        if old.firmware and back["fw"] and old.firmware != back["fw"][0]:
            self._changed(back["fw"][1])
        back["fw"] = back.pop("old", None) or back["fw"]
        self.firmware = self.firmware or old.firmware
        if first <= known:  # the hole is closed
            self.cover[index - 1][1] = self.cover.pop(index)[1]
        else:
            self.cover[index][0] = back["from"] = first
        self.trim(now)
        return first > max(known, now - radio.YELLOW_WINDOW.total_seconds())

    def _changed(self, when: float) -> None:
        """The last start before this moment brought another firmware."""
        for event in reversed(self.events):
            if event[1] in STARTS and event[0] <= when:
                event[1] = "firmware"
                break

    def add_zha(self, entries: list[dict], devices: radio.Devices, now: float, joined: bool) -> None:
        """Home Assistant joins the repeated errors: only the new repetitions are added."""
        seen = {}
        for entry in entries:
            kind = next(filter(None, (radio.kind_of(entry["level"], m) for m in entry["messages"])), "")
            if not kind or not entry["last"]:
                continue
            first, last = entry["first"] or entry["last"], entry["last"]
            key, count = str(first), entry["count"]
            seen[key] = count
            names = {devices.find(m) for m in entry["messages"]}
            name = names.pop() if len(names) == 1 else ""
            before = self.seen.get(key, 0)
            if not 0 < before <= count:
                # The others happened after the first one: never say they are newer.
                self._put(last, kind, name)
                if count > 1:
                    self._put(first, kind, name, count - 1)
            elif count > before:
                self._put(last, kind, name, count - before)
        self.seen = seen
        self._covered(now, now, joined)
        self.trim(now)

    def restart(self, now: float) -> None:
        """What came before may be incomplete: the coverage starts again from here."""
        self.cover = [*([[self.cover[0][0], self.cover[0][0]]] if self.cover else []), [now, now]]

    def trim(self, now: float, most: int = MAX_EVENTS) -> None:
        """Forget what is old and, if there is too much, first the notices."""
        oldest = now - KEEP.total_seconds()
        if self.cover and self.cover[-1][1] > now + DAY:  # the clock was wrong: nothing is sure
            self.cover, self.line = [], min(self.line, now)
        # A second of difference is normal, tomorrow is not.
        self.events = sorted((e for e in self.events if oldest <= e[0] <= now + 3600), key=lambda e: e[0])
        if len(self.events) > most:
            self.events = [e for e in self.events if e[1][:2] != "r_"]
        if len(self.events) > most:
            self.events = self.events[-most:]
            oldest = max(oldest, self.events[0][0])  # before this, something is missing
        self.cover = [[max(a, oldest), b] for a, b in self.cover if b > oldest]

    # --------------------------------------------------------------------- results

    def since(self, now: float) -> datetime | None:
        """From when the data has no holes, up to now."""
        return radio.utc(self.cover[-1][0]) if self.cover and not self._late(now) else None

    def _late(self, now: float) -> bool:
        return now - self.cover[-1][1] > LATE

    @property
    def failures(self) -> list[tuple]:
        """(when, kind, device, times) of the failed commands: no notices, no starts."""
        return [(radio.utc(t), kind, name, times) for t, kind, name, times in self.events
                if kind not in STARTS and kind[:2] != "r_"]

    def holes(self, now: float) -> list[tuple[float, float]]:
        """Periods without data in the last day."""
        day = now - radio.YELLOW_WINDOW.total_seconds()
        found = [(a[1], b[0]) for a, b in zip(self.cover, self.cover[1:]) if b[0] > day]
        if self.cover and self._late(now):
            found.append((self.cover[-1][1], now))
        return found

    def result(self, now: float, rename=str) -> dict:
        """The errors since the last start, at most of the last day, and apart the older ones."""
        starts = [e for e in self.events if e[1] in STARTS]
        begin = self.cover[0][0] if self.cover else now
        since, why = (starts[-1][0], starts[-1][1]) if starts else (begin, "log")
        why = "restart" if why == "start" else why
        cut, day = since if starts else 0, now - radio.YELLOW_WINDOW.total_seconds()
        if since <= day:
            since, why = day, "day"
        cut = max(cut, day)
        found = [(t, kind, rename(name) if name else "", times)
                 for t, kind, name, times in self.events if kind not in STARTS]
        seconds = max(round(now - since), 0)
        known = round(now - self.cover[-1][0]) if self.cover else 0
        holes = self.holes(now)
        size = 3600 if seconds >= 3600 else 60  # rounded: the page must not change every moment
        return {
            **radio.count([e for e in found if e[0] >= cut]),
            "before": radio.count([e for e in found if e[0] < cut]),
            "since": "" if why == "day" else radio.local(since).isoformat(timespec="seconds"),
            "why": why,
            "seconds": seconds // size * size,
            "settled": min(seconds, known) >= radio.YELLOW_WINDOW.total_seconds() and not holes,
            "hours": self._hours(found, now, cut),
            "holes": [[radio.local(t).isoformat(timespec="seconds") for t in hole]
                      for hole in holes],
            "first": radio.local(begin).isoformat(timespec="seconds"),
            "last": radio.local(self.cover[-1][1] if self.cover else now).isoformat(timespec="seconds"),
        }

    def _hours(self, found: list[tuple], now: float, cut: float) -> list[dict]:
        """The last 24 hours, real ones also when the clock changes. missing: not all covered."""
        clock = radio.local(now)
        start = now - (clock.minute * 60 + clock.second + clock.microsecond / 1e6) - 23 * 3600
        kinds = [Counter() for _ in range(24)]
        before = [0] * 24
        for when, kind, _, times in found:
            index = int((when - start) // 3600)
            if kind[:2] != "r_" and 0 <= index:
                index = min(index, 23)
                kinds[index][kind] += times
                before[index] += times if when < cut else 0
        hours = []
        for index in range(24):
            a, b = start + index * 3600, min(start + (index + 1) * 3600, now)
            last = self.cover[-1][1] if self.cover else 0
            if now - last <= LATE:
                b = min(b, last)  # the last minutes will be read soon
            whole = any(x <= a + 1 and y >= b - 1 for x, y in self.cover)
            hours.append({"hour": radio.local(a).isoformat(timespec="seconds"),
                          "kinds": dict(kinds[index]), "before": before[index], "missing": not whole})
        return hours

    # ------------------------------------------------------------------------ file

    def dump(self) -> dict:
        return {"cover": [[round(t) for t in c] for c in self.cover],
                "events": [[round(t), *rest] for t, *rest in self.events],
                "line": self.line, "firmware": self.firmware, "seen": self.seen}

    @classmethod
    def load(cls, data: dict) -> "History":
        """Raises ValueError, KeyError or TypeError if the data is not good."""
        one = cls()
        one.cover = [[_time(a), _time(b)] for a, b in data["cover"]]
        for when, kind, name, times in data["events"]:
            if not isinstance(kind, str) or not isinstance(name, str) or type(times) is not int:
                raise ValueError
            one.events.append([_time(when), kind[:20], name[:100], times])
        one.line, one.firmware = _time(data["line"]), str(data["firmware"])[:32]
        one.seen = {str(k): int(v) for k, v in data["seen"].items()}
        return one


class Store:
    """Every network, the point reached in each log and the chips, in one small file."""

    def __init__(self, folder: Path | None = None) -> None:
        self._file = folder / FILE_NAME if folder else None
        self._failed = False
        self.networks: dict[str, History] = {}
        self.logs: dict[str, dict] = {}  # app -> cursor, count, tips, networks
        self.chips: dict[str, list[dict]] = {}  # dongle -> chip and firmware of its radios
        self.last: dict = {}  # the last analysis: when, and the Wi-Fi networks without their address
        self.talk: dict[str, list] = {}  # network -> messages of each device, in how many seconds
        if self._file:
            self._load()

    def _load(self) -> None:
        try:
            if self._file.stat().st_size > 2 * MAX_BYTES:
                raise ValueError
            data = json.loads(self._file.read_text("utf-8"))
            if data["version"] != VERSION:
                raise ValueError
            networks = {str(k): History.load(v) for k, v in data["networks"].items()}
            logs = {str(k): self._place(v) for k, v in data["logs"].items()}
            chips = {str(k): [{"chip": str(r["chip"])[:40], "firmware": str(r["firmware"])[:60]}
                              for r in v] for k, v in data["chips"].items()}
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as err:
            LOG.warning("The collected errors cannot be read, starting again (%s)", type(err).__name__)
            return
        self.networks, self.logs, self.chips = networks, logs, chips
        try:  # missing in the files of 1.4.0; if they are broken, the errors are still good
            self.last = self._analysis(data["last"]) if data.get("last") else {}
            self.talk = {str(k): [{str(n)[:100]: _time(c) for n, c in counts.items()}, _time(seconds)]
                         for k, (counts, seconds) in data.get("talk", {}).items()}
        except (ValueError, KeyError, TypeError, AttributeError) as err:
            LOG.warning("The last analysis cannot be read (%s)", type(err).__name__)

    @staticmethod
    def _analysis(data: dict) -> dict:
        def number(value, low: int, high: int) -> int:
            if type(value) is not int or not low <= value <= high:
                raise ValueError
            return value

        measured = number(data["measured"], 0, radio.MEASURES)
        level = data.get("level", "")  # missing in the files before 1.5.3
        if level not in ("", *radio.LEVELS):
            raise ValueError
        return {
            "finished": _time(data["finished"]), "level": level, "why": str(data["why"])[:20], "measured": measured,
            "asked": [str(d) for d in data["asked"]],
            "networks": [
                {"name": str(n["name"])[:100], "channel": number(n["channel"], 1, 200), "width": None,
                 "signal": number(n["signal"], 0, 100), "seen": number(n["seen"], 1, measured),
                 "values": [number(v, 0, 100) for v in n["values"]],
                 "routers": {number(r, 0, 10**6) for r in n["routers"]}}
                for n in data["networks"]
            ],
            "channels": {str(k): number(c, 11, 26) for k, c in data["channels"].items()},
            "manual": [(number(c, 1, 14), None if w is None else number(w, 20, 40))
                       for c, w in data["manual"]],
        }

    @staticmethod
    def _place(data: dict) -> dict:
        cursor, count = data["cursor"], data["count"]
        if type(count) is not int or cursor and not supervisor.CURSOR_RE.fullmatch(cursor):
            raise ValueError
        return {"cursor": cursor, "count": count, "tips": [str(t)[:16] for t in data["tips"]][-TIPS:],
                "networks": [str(n) for n in data["networks"]], "back": Store._back(data.get("back"))}

    @staticmethod
    def _back(data: dict | None) -> dict | None:
        if not data:
            return None
        if not supervisor.CURSOR_RE.fullmatch(data["cursor"]):
            raise ValueError
        return {"cursor": data["cursor"], "heads": [str(t)[:16] for t in data["heads"]][:TIPS],
                "networks": {str(k): {"from": _time(n["from"]),
                                      "fw": [str(n["fw"][0])[:32], _time(n["fw"][1])] if n["fw"] else None}
                             for k, n in data["networks"].items()}}

    def network(self, name: str) -> History:
        return self.networks.setdefault(name, History())

    def _text(self) -> bytes:
        data = {"version": VERSION, "networks": {k: h.dump() for k, h in self.networks.items()},
                "logs": self.logs, "chips": self.chips, "last": self.last, "talk": self.talk}
        return json.dumps(data, ensure_ascii=False, separators=(",", ":"), default=sorted).encode()

    def save(self, now: float) -> None:
        """Written whole and then put in place: a power cut never leaves half a file."""
        if not self._file:
            return
        for name, one in list(self.networks.items()):
            one.trim(now)
            if not one.cover and not one.events:
                del self.networks[name]
        recent = sorted(self.networks, key=lambda n: self.networks[n].line, reverse=True)
        for name in recent[MAX_NETWORKS:]:
            del self.networks[name]
        most, text = MAX_EVENTS, self._text()
        while len(text) > MAX_BYTES and most > 1:
            most //= 2
            for one in self.networks.values():
                one.trim(now, most)
            text = self._text()
        try:
            handle, temporary = tempfile.mkstemp(dir=self._file.parent, prefix=".radio-")
            try:
                with os.fdopen(handle, "wb") as file:
                    file.write(text)
                os.replace(temporary, self._file)
            except BaseException:
                os.unlink(temporary)
                raise
            self._failed = False
        except OSError as err:
            if not self._failed:
                LOG.warning("The collected errors cannot be saved (%s)", type(err).__name__)
            self._failed = True
