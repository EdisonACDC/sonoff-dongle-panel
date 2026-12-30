"""The sums of the radio analysis: channels, errors, causes and advice. No network here.

Every value comes from a measure, a log or the user. What is not known stays None.
"""

import json
import re
from collections import Counter
from datetime import datetime, timedelta
from statistics import median

ZIGBEE = range(11, 27)
PREFERRED = (11, 15, 20, 25)  # never 26: many devices transmit weakly there
MEASURES = 5

# The colour of a network. These are the only thresholds: the pages receive the result.
RED_FAILURES = 3  # failed commands...
RED_WINDOW = timedelta(hours=1)  # ...in this time: "there is a problem"
YELLOW_WINDOW = timedelta(hours=24)  # one in this time: "to check". None: "all well"
LEVELS = ("green", "grey", "yellow", "red")  # from the best to the worst

STRONG = 50  # % of signal: enough to disturb
CLEAN = 30  # below this a channel is called clean
MARGIN = 30  # a change is only suggested with at least this advantage...
REPEATED = 4  # ...in at least this many measures
FARTHER = 5  # MHz: a Wi-Fi channel must be at least this much farther from Zigbee
MANY = 5  # errors per hour
MIN_ERRORS = 10
HOURS = 24
TALK_TIMES = 5  # talks this many times more than the typical device...
TALK_RATE = 0.1  # ...and at least this many messages per second
MIN_DEVICES = 5

# Families of chips tried on real hardware with this analysis: SLZB-06 (CC2652P),
# SLZB-MR3 and SONOFF Dongle-M (Silicon Labs).
TESTED = frozenset({"ti", "silabs"})
FAMILIES = (
    ("ti", re.compile(r"z-?stack|znp|cc\d{4}", re.I)),
    ("silabs", re.compile(r"ember|ezsp|efr32|bellows", re.I)),
    ("deconz", re.compile(r"deconz|conbee|raspbee", re.I)),
    ("zigate", re.compile(r"zigate", re.I)),
    ("nordic", re.compile(r"zboss|nrf", re.I)),
)


def family(text: str) -> str:
    return next((name for name, pattern in FAMILIES if pattern.search(text)), "")


# ------------------------------------------------------------------------- channels


def zigbee_mhz(channel: int) -> int:
    return 2405 + 5 * (channel - 11)


def wifi_mhz(channel: int) -> int:
    return 2484 if channel == 14 else 2407 + 5 * channel


def wifi_channel(frequency) -> int | None:
    """The 2.4 GHz channel, or None for any other band."""
    return next((c for c in range(1, 15) if wifi_mhz(c) == frequency), None)


def _touched(center: int, half: int) -> set[int]:
    # A Zigbee channel is 2 MHz wide: 1 on each side.
    return {z for z in ZIGBEE if abs(zigbee_mhz(z) - center) < half + 1}


def overlaps(channel: int, width: int | None) -> tuple[set[int], set[int]]:
    """(surely, maybe): the Zigbee channels covered by a Wi-Fi network.

    The scan does not tell the width, and with 40 MHz the second half may be above or
    below: what depends on this is only "maybe".
    """
    sure = _touched(wifi_mhz(channel), 10)
    if width == 20 or channel == 14:
        return sure, set()
    maybe = set()
    if channel + 4 <= 13:
        maybe |= _touched(wifi_mhz(channel) + 10, 20)
    if channel - 4 >= 1:
        maybe |= _touched(wifi_mhz(channel) - 10, 20)
    return sure, maybe - sure


def networks(measures: list[list[dict]]) -> list[dict]:
    """Join the measures. Same name on several channels: one entry for each channel."""
    seen: dict[tuple[str, int], list[int]] = {}
    names: dict[tuple[str, int], str] = {}
    routers: dict[tuple[str, int], set[str]] = {}
    for index, measure in enumerate(measures):
        for point in measure:
            channel, signal = wifi_channel(point["frequency"]), point["signal"]
            if channel is None or signal is None:
                continue
            name = "".join(c for c in point["ssid"] if c.isprintable()).strip()
            # Hidden networks have no name: the card's address tells them apart.
            key = (f"n:{name}" if name else f"m:{point['mac']}", channel)
            names[key] = name
            # The networks of one router have almost the same address.
            routers.setdefault(key, set())
            if len(point["mac"]) == 17:
                routers[key].add(point["mac"].lower()[2:14])
            values = seen.setdefault(key, [0] * len(measures))
            values[index] = max(values[index], round(min(max(signal, 0), 100)))
    found = []
    for key, values in seen.items():
        present = [v for v in values if v]
        if present:
            found.append(
                {
                    "name": names[key],
                    "channel": key[1],
                    "width": None,
                    "signal": round(median(present)),
                    "seen": len(present),
                    "values": values,
                    "routers": routers[key],
                }
            )
    return sorted(found, key=lambda n: (-n["signal"], n["channel"], n["name"]))


def manual_networks(items: list[tuple[int, int]]) -> list[dict]:
    """Networks written by the user: their strength is not known."""
    return [
        {"name": "", "channel": c, "width": w, "signal": None, "seen": 0, "values": []}
        for c, w in items
    ]


def channel_table(found: list[dict]) -> list[dict]:
    """For each Zigbee channel, the strongest network on it (or how many, if unknown)."""
    rows = {z: {"channel": z, "sure": 0, "maybe": 0, "networks": []} for z in ZIGBEE}
    for index, network in enumerate(found):
        sure, maybe = overlaps(network["channel"], network["width"])
        for z in sure | maybe:
            row, kind = rows[z], "sure" if z in sure else "maybe"
            row["networks"].append([index, z in sure])
            if network["signal"] is None:
                row[kind] += 1
            else:
                row[kind] = max(row[kind], network["signal"])
    return list(rows.values())


def suspect(found: list[dict], used: int) -> dict | None:
    """The strongest network on the channel in use, first the sure ones."""
    sure, maybe = [], []
    for index, network in enumerate(found):
        if network["signal"] is None or network["signal"] < CLEAN:
            continue
        on, perhaps = overlaps(network["channel"], network["width"])
        if used in on:
            sure.append((network["signal"], -index))
        elif used in perhaps:
            maybe.append((network["signal"], -index))
    best = max(sure or maybe, default=None)
    if best is None:
        return None
    return {"index": -best[1], "signal": best[0], "sure": bool(sure)}


def neighbours(channels: list[int]) -> list[dict]:
    """Pairs of the user's own networks (Zigbee, Thread) on the same channel or on the next one."""
    return [
        {"a": a, "b": b, "same": channels[a] == channels[b]}
        for a in range(len(channels)) for b in range(a + 1, len(channels))
        if abs(channels[a] - channels[b]) <= 1
    ]


def better_channel(
    found: list[dict], used: int, measures: int, taken: tuple[int, ...] = ()
) -> int | None:
    """A Zigbee channel clearly better in almost every measure, or None.

    taken: channels of the other Zigbee and Thread networks of the user, to stay away from.
    """

    def load(channel: int, measure: int, cautious: bool) -> int:
        strongest = 0
        for network in found:
            sure, maybe = overlaps(network["channel"], network["width"])
            if channel in sure or (cautious and channel in maybe):
                strongest = max(strongest, network["values"][measure])
        return strongest

    if measures < REPEATED or any(n["signal"] is None for n in found):
        return None
    best = None
    for channel in PREFERRED:
        if channel == used or any(abs(channel - t) <= 1 for t in taken):
            continue
        # The channel in use gets the benefit of the doubt, the new one does not.
        gains = sorted(load(used, m, False) - load(channel, m, True) for m in range(measures))
        gain = gains[measures - REPEATED]  # reached in at least REPEATED measures
        if gain >= MARGIN and (best is None or gain > best[0]):
            best = gain, channel
    return best[1] if best else None


def _centers(channel: int, width: int) -> list[int]:
    center = wifi_mhz(channel)
    if width == 20 or channel == 14:
        return [center]
    above = [center + 10] if channel + 4 <= 13 else []
    return above + ([center - 10] if channel - 4 >= 1 else [])


def distance(wifi: int, zigbee: int, width: int) -> int:
    """Free MHz between a Wi-Fi and a Zigbee channel, in the worst case. Negative: covered."""
    half = 20 if width == 40 and wifi != 14 else 10
    return min(abs(c - zigbee_mhz(zigbee)) for c in _centers(wifi, width)) - half - 1


def better_wifi(found: list[dict], used: int, index: int) -> int | None:
    """Among 1, 6 and 11, a channel really better for that network, or None.

    It must be farther from Zigbee both at 20 and at 40 MHz, leave the Zigbee channel free
    of it, and not be more crowded. It is useless if another strong network stays there.
    """
    network = found[index]
    now = network["channel"]
    # The other networks of the same router move with it.
    others = [n for n in found if not (n["channel"] == now and n["routers"] & network["routers"])]
    staying = [n["signal"] for n in others if used in overlaps(n["channel"], 20)[0]]
    if max(staying, default=0) > network["signal"] - MARGIN:
        return None

    def crowd(channel: int) -> int:
        return max((n["signal"] for n in others if abs(n["channel"] - channel) < 5), default=0)

    options = []
    for channel in (1, 6, 11):
        gains = [distance(channel, used, w) - distance(now, used, w) for w in (20, 40)]
        if min(gains) < FARTHER or distance(channel, used, 20) < 0:
            continue
        if crowd(channel) >= STRONG and crowd(channel) >= crowd(now):
            continue
        options.append((crowd(channel), -distance(channel, used, 40), channel))
    return min(options)[2] if options else None


# --------------------------------------------------------------------------- errors

ANSI = re.compile(r"\x1b\[[0-9;]*m")
LOG_LEVELS = r"(error|warning|warn|info|debug)"
STAMP = r"(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d:\d\d)"
HEADS = (
    re.compile(rf"\[{STAMP}[^\]]*\]\s+{LOG_LEVELS}:\s*(.*)"),
    re.compile(rf"\[()()[^\]]*\]\s+{LOG_LEVELS}:\s*(.*)"),  # a date written in another way
)
OLD_HEAD = re.compile(rf"Zigbee2MQTT:{LOG_LEVELS}\s+{STAMP}[^ ]*\s*(.*)")
PUBLISH = re.compile(r"MQTT publish: topic '([^']+)'")
# The payload of a message, or an option such as "timeout":10000, is not an error.
NOISE = re.compile(r"MQTT publish:|Received MQTT message")
OPTION = re.compile(r"\"?\w*timeout\w*\"?\s*[:=]\s*(?:\d+|null|undefined)", re.I)
KINDS = (
    ("channel", re.compile(r"CHANNEL_ACCESS_FAILURE|CCA_FAIL")),
    ("buffer", re.compile(r"BUFFER_FULL|NO_BUFFERS|MAX_MESSAGE_LIMIT_REACHED|NETWORK_BUSY")),
    ("no_route", re.compile(r"NO_ROUTE|ROUTE_ERROR_|ROUTE_DISCOVERY_FAILED")),
    ("no_ack", re.compile(r"NO_ACK|DELIVERY_FAILED|delivery failed|TRANSACTION_EXPIRED", re.I)),
    ("timeout", re.compile(r"timeout|timed out", re.I)),
)
# Network notices of Silicon Labs dongles, written as "info". The network often repairs
# itself: they are not commands that failed, so they are counted apart.
NOTICE = re.compile(r"Received network/route error (?:ROUTE_ERROR_)?(\w+)")
NOTICES = {
    "INDIRECT_TRANSACTION_EXPIRY": "r_expired",
    "MANY_TO_ONE_ROUTE_FAILURE": "r_return",
    "NON_TREE_LINK_FAILURE": "r_direct",
    "SOURCE_ROUTE_FAILURE": "r_source",
    "NO_ROUTE_AVAILABLE": "r_none",
}
DEVICE = tuple(
    re.compile(p)
    for p in (
        r"\bto '(.+?)' failed",
        r"\bping '(.+?)' \(",
        r"\b[Dd]evice '(.+?)'(?: |$|,|\.)",
        r"\b(?:for|of|from|with|configure) '(.+?)'(?: |$|,|\.|:|E)",
    )
)
IEEE = re.compile(r"0x[0-9a-f]{16}\b|\b(?:[0-9a-f]{2}:){7}[0-9a-f]{2}\b", re.I)
TARGET = re.compile(r'\bfor "(\d{1,5})"')
# Written at every start. After a new firmware of the dongle, Zigbee2MQTT starts again.
START = re.compile(r"Starting Zigbee2MQTT version ")
FIRMWARE = re.compile(r"Coordinator firmware version: (.{1,1000})")
SHORT = re.compile(r"\[0x([0-9a-f]{4})[\]:(]", re.I)


def kind_of(level: str, text: str) -> str:
    """The kind of radio error or notice (r_...) in a line, or "" if it is neither."""
    if NOISE.search(text):
        return ""
    if match := NOTICE.search(text):
        return NOTICES.get(match[1], "r_other") if level != "debug" else ""
    if level not in ("error", "warning", "warn", "critical"):
        return ""
    text = OPTION.sub("", text)
    return next((kind for kind, pattern in KINDS if pattern.search(text)), "")


class Devices:
    """Finds the name of the device a line talks about."""

    def __init__(self, items: list[dict]) -> None:
        self.coordinators = {d["name"] for d in items if d["coordinator"]}
        self.names = {d["name"] for d in items if d["name"]}
        self._ieee = {d["ieee"].lower(): d["name"] or d["ieee"] for d in items if d["ieee"]}
        self._address = {d["address"]: d["name"] or d["ieee"] for d in items if d["address"]}

    def by_ieee(self, ieee: str) -> str:
        return self._ieee.get(ieee.lower(), ieee)

    def find(self, text: str) -> str:
        for pattern in DEVICE:
            if match := pattern.search(text):
                name = match[1]
                if name in self.names:
                    return name
                base = name.rpartition("/")[0]  # "lamp/left" is an endpoint of "lamp"
                name = base if base in self.names else name
                return self.by_ieee(name)[:100]
        if match := IEEE.search(text):
            return self.by_ieee(match[0])
        for pattern, base in ((TARGET, 10), (SHORT, 16)):
            if match := pattern.search(text):
                address = int(match[1], base)
                return self._address.get(address, f"0x{address:04x}")
        return ""


class LogReader:
    """Finds the errors in a Zigbee2MQTT log, line by line, without keeping the lines."""

    def __init__(self, devices: Devices, base: str) -> None:
        self._devices, self._base = devices, base + "/"
        self.lines = self.understood = self.ours = 0
        self.first: datetime | None = None
        self.last: datetime | None = None
        self.errors: list[tuple[datetime | None, str, str]] = []  # when, kind, device
        self.published: Counter[str] = Counter()
        # The last start of Zigbee2MQTT: how many errors came before, and when it was.
        self._start: tuple[int, datetime | None] | None = None
        self._firmware = self._firmware_before = ""

    @staticmethod
    def _split(line: str) -> tuple[datetime | None, str, str] | None:
        """(when, level, text) or None if the line has another format."""
        day = clock = ""
        if line.startswith("{"):
            try:
                data = json.loads(line)
                level, text, stamp = data["level"], data["message"], data.get("timestamp")
            except (ValueError, KeyError, TypeError, RecursionError):
                return None
            if not isinstance(level, str) or not isinstance(text, str):
                return None
            level = ANSI.sub("", level)
            if match := re.match(STAMP, stamp if isinstance(stamp, str) else ""):
                day, clock = match.groups()
        elif match := OLD_HEAD.match(line):
            level, day, clock, text = match.groups()
        elif match := next(filter(None, (head.match(line) for head in HEADS)), None):
            day, clock, level, text = match.groups()
        else:
            return None
        try:
            when = datetime.fromisoformat(f"{day} {clock}") if day else None
        except ValueError:
            when = None
        return when, level, text

    def feed(self, line: str) -> None:
        line = ANSI.sub("", line).strip()
        if not line:
            return
        self.lines += 1
        parts = self._split(line)
        if not parts:
            return
        when, level, text = parts
        self.understood += 1
        if when:
            self.first = min(self.first or when, when)
            self.last = max(self.last or when, when)
        if match := PUBLISH.search(text):
            topic = match[1]
            if topic.startswith(self._base):
                self.ours += 1
                name = topic[len(self._base):]
                if name in self._devices.names and name not in self._devices.coordinators:
                    self.published[name] += 1
            return
        if START.search(text):
            self._start = len(self.errors), when
            self._firmware_before = self._firmware
        elif match := FIRMWARE.search(text):
            self._firmware = match[1]
        elif kind := kind_of(level, text):
            self.errors.append((when, kind, self._devices.find(text)))

    @property
    def seconds(self) -> float:
        return (self.last - self.first).total_seconds() if self.first and self.last else 0

    def rates(self) -> dict[str, float]:
        """Messages per second from the log, if it covers at least ten minutes."""
        if self.seconds < 600:
            return {}
        return {name: count / self.seconds for name, count in self.published.items()}

    def _cut(self, started: datetime | None) -> tuple[int, datetime | None, str]:
        """(errors before it, when, why): the last start, or the beginning of the log."""
        if self._start:
            before = self._firmware_before
            changed = before and self._firmware and before != self._firmware
            return *self._start, "firmware" if changed else "restart"
        if started and self.first and started >= self.first:
            index = next((i for i, (when, _, __) in enumerate(self.errors)
                          if when and when >= started), len(self.errors))
            return index, started, "restart"
        return 0, self.first, "log"

    def result(self, started: datetime | None = None, now: datetime | None = None) -> dict:
        """The errors since the last start, and apart the older ones.

        started, from Zigbee2MQTT itself, helps if the log does not contain the start.
        """
        index, since, why = self._cut(started)
        seconds = (self.last - since).total_seconds() if since and self.last else 0
        # A quiet log ends early: the running time is right, if both speak of the same start.
        if started and now and since and abs((started - since).total_seconds()) < 600:
            seconds = max(seconds, (now - since).total_seconds())
        hours = []
        if self.last and self.first:
            hour = self.last.replace(minute=0, second=0)
            start = max(self.first.replace(minute=0, second=0), hour - timedelta(hours=HOURS - 1))
            while start <= hour:
                end = start + timedelta(hours=1)
                here = [i for i, (when, _, __) in enumerate(self.errors)
                        if when and start <= when < end and self.errors[i][1][:2] != "r_"]
                kinds = Counter(self.errors[i][1] for i in here)
                hours.append({"hour": start.isoformat(), "kinds": dict(kinds),
                              "before": sum(i < index for i in here)})
                start = end
        return {
            **_count(self.errors[index:]),
            "before": _count(self.errors[:index]),
            "since": since.isoformat() if since else "", "why": why,
            "seconds": round(max(seconds, 0)), "hours": hours,
            "first": self.first.isoformat() if self.first else "",
            "last": self.last.isoformat() if self.last else "",
            "undated": sum(when is None and kind[:2] != "r_"
                           for when, kind, _ in self.errors),
        }


def _count(errors: list[tuple]) -> dict:
    """The errors, and apart the notices."""
    return {
        **_totals([e for e in errors if e[1][:2] != "r_"]),
        "notices": _totals([e for e in errors if e[1][:2] == "r_"]),
    }


def _totals(errors: list[tuple]) -> dict:
    """Totals by kind and by device. An error may count more than once: (.., .., .., times)."""
    kinds: Counter[str] = Counter()
    devices: dict[str, dict] = {}
    for _, kind, name, *times in errors:
        count = times[0] if times else 1
        kinds[kind] += count
        if name:
            device = devices.setdefault(name, {"name": name, "kinds": Counter(), "total": 0})
            device["kinds"][kind] += count
            device["total"] += count
    ranked = sorted(devices.values(), key=lambda d: (-d["total"], d["name"]))
    return {"total": sum(kinds.values()), "kinds": dict(kinds), "devices": ranked[:20]}


def zha_errors(entries: list[dict], devices: Devices) -> dict:
    """Errors from Home Assistant's list: it starts again with it and joins the repeated ones."""
    errors, times = [], []
    for entry in entries:
        text = next((m for m in entry["messages"] if kind_of(entry["level"], m)), "")
        if not text:
            continue
        times += [t for t in (entry["first"], entry["last"]) if t]
        # The messages of one entry may be about different devices: only the sure ones.
        names = {devices.find(m) for m in entry["messages"]}
        name = names.pop() if len(names) == 1 else ""
        errors.append((None, kind_of(entry["level"], text), name, entry["count"]))
    first, last = (datetime.fromtimestamp(f(times)) if times else None for f in (min, max))
    return {
        **_count(errors), "before": _count([]), "since": "", "why": "home", "hours": [],
        "seconds": round((last - first).total_seconds()) if times else 0,
        "first": first.isoformat() if first else "", "last": last.isoformat() if last else "",
        "undated": 0,
    }


def zha_failures(entries: list[dict], devices: Devices) -> list[tuple]:
    """(when, kind, device, times). Home Assistant only keeps the first and the last time."""
    found = []
    for entry in entries:
        kind = next(filter(None, (kind_of(entry["level"], m) for m in entry["messages"])), "")
        if not kind or kind[:2] == "r_" or not entry["last"]:
            continue
        names = {devices.find(m) for m in entry["messages"]}
        name = names.pop() if len(names) == 1 else ""
        found.append((datetime.fromtimestamp(entry["last"]), kind, name, 1))
        if entry["count"] > 1:  # the others happened after the first: never say they are newer
            first = datetime.fromtimestamp(entry["first"] or entry["last"])
            found.append((first, kind, name, entry["count"] - 1))
    return found


# --------------------------------------------------------------------------- status


class History:
    """The failed commands of a network, joined from many readings of its log.

    A busy log only covers an hour or two: read again and again, it covers a day.
    """

    def __init__(self) -> None:
        self.since: datetime | None = None  # from here on, without holes
        self.last: datetime | None = None
        self.failures: list[tuple] = []  # when, kind, device, times

    def add(self, first: datetime | None, last: datetime | None, errors: list[tuple],
            now: datetime) -> None:
        if not first or not last:
            return
        new = [(*e[:3], 1) for e in errors if e[0] and e[1][:2] != "r_"]
        if self.last and first <= self.last:
            # The first second of a log may be incomplete: trust what was already there.
            old = [f for f in self.failures if f[0] <= first]
            new = [f for f in new if f[0] > first or first < self.since]
            self.since = min(self.since, first)
        else:
            old, self.since = self.failures, first  # there is a hole: what was seen stays true
        keep = now - YELLOW_WINDOW - RED_WINDOW
        self.failures = [f for f in (*old, *new) if f[0] >= keep]
        self.last = max(self.last or last, last)


def within(failures: list[tuple], window: timedelta, now: datetime) -> list[tuple]:
    return [f for f in failures if now - f[0] <= window]


def hour_level(count: int) -> str:
    """The colour of a bar: failed commands in one hour."""
    return "red" if count >= RED_FAILURES else "yellow" if count else ""


def settled(errors: dict) -> bool:
    return errors["seconds"] >= YELLOW_WINDOW.total_seconds()


def _names(names: list[str]) -> str:
    return ", ".join(names[:3]) + (f" (+{len(names) - 3})" if len(names) > 3 else "")


def _told(failures: list[tuple], urgent: bool) -> tuple[list, list]:
    """What happened, to whom, when and what to do."""
    total: Counter[str] = Counter()
    for _, _, name, times in failures:
        total[name] += times
    latest = {f[2]: f[0] for f in sorted(failures, key=lambda f: f[0])}
    names = sorted(total, key=lambda n: (-total[n], -latest[n].timestamp(), n))
    main = max((f for f in failures if f[2] == names[0]), key=lambda f: f[0])
    what = {"channel": "w_busy", "buffer": "w_full"}.get(main[1], "w_answer")
    say = [[what, main[2], {"at": main[0].isoformat()}]]
    if (count := sum(total.values())) > 1:
        say.append(["w_hour" if urgent else "w_day", count])
    if others := [n for n in names[1:] if n]:
        say.append(["w_others", _names(others)])
    if what != "w_answer":
        do = "d_busy" if what == "w_busy" else "d_full"
    elif len(names) >= 3:
        do = "d_many"
    else:
        do = "d_red" if urgent else "d_yellow"
    return say, [do]


def status(
    now: datetime, online: bool | None, failures: list[tuple], since: datetime | None,
    problem: str = "", partial: str = "", unreachable: tuple[str, ...] = (),
) -> dict:
    """The colour of a network, in plain words.

    since: from when the failures are known, without holes. problem: why they cannot be
    read now. partial: what makes the data incomplete. With either, it is never green.
    """
    recent, day = (within(failures, w, now) for w in (RED_WINDOW, YELLOW_WINDOW))
    gone = [["w_unreachable", _names(list(unreachable))]] if unreachable else []

    def answer(level: str, say: list, do: list, to: str) -> dict:
        return {"level": level, "say": say, "do": [[d] for d in do], "to": to}

    if online is False:
        return answer("red", [["w_off"]], ["d_off"], "diagnosis")
    if sum(f[3] for f in recent) >= RED_FAILURES:
        say, do = _told(recent, True)
        return answer("red", say + gone, do, "errors")
    if day or gone:
        say, do = _told(day, False) if day else ([], [])
        return answer("yellow", say + gone, do + ["d_unreachable"] * bool(gone), "errors")
    if problem or online is None:
        return answer("grey", [["w_unreadable"], ["why_" + (problem or "no_state")]], ["d_look"], "can")
    if partial:
        return answer("grey", [[partial]], ["d_partial"], "can")
    known = now - since if since else timedelta(0)
    if known < YELLOW_WINDOW:
        seconds = max(int(known.total_seconds()), 0)
        size = 3600 if seconds >= 3600 else 60  # rounded: the page must not change every moment
        return answer("grey", [["w_short", {"for": seconds // size * size}]], ["d_short"], "errors")
    return answer("green", [["w_green"]], ["d_nothing"], "diagnosis")


def talkers(rates: dict[str, float]) -> dict | None:
    """Who transmits too much compared with the others, or None with too few devices."""
    if len(rates) < MIN_DEVICES:
        return None
    typical = median(rates.values())
    ranked = sorted(rates.items(), key=lambda r: (-r[1], r[0]))
    return {
        "typical": typical,
        "devices": [
            {
                "name": name,
                "rate": rate,
                "much": rate >= TALK_RATE and rate >= TALK_TIMES * typical,
            }
            for name, rate in ranked[:10]
        ],
    }


# ------------------------------------------------------------------------ diagnosis


def diagnose(
    channel: int | None, found: list[dict] | None, measures: int,
    errors: dict | None, talk: dict | None, taken: tuple[int, ...] = (), unreachable: int = 0,
) -> dict:
    """Causes with proof and level, then advice: first what the probable causes suggest.

    Only the errors since the last start count. Without proof against Wi-Fi, its advice is
    "later": to try if the errors come back.

    The notices of the network weigh less: alone they never make a cause probable.

    "confirmed" never appears: it needs the noise measured with the source off and on,
    twice, and this version does not touch the radio.
    """
    causes, notes = [], []

    def cause(name: str, probable: bool, *proof) -> None:
        causes.append({"cause": name, "level": "probable" if probable else "unknown",
                       "proof": [list(p) for p in proof]})

    known = channel is not None and found is not None
    measured = known and not any(n["signal"] is None for n in found)
    source = suspect(found, channel) if measured else None
    signal = source["signal"] if source else 0
    clean = measured and signal < CLEAN
    kinds = errors["kinds"] if errors else {}
    total = errors["total"] if errors else 0
    hours = max(errors["seconds"] / 3600, 1) if errors else 1
    many = total >= MIN_ERRORS and total / hours >= MANY
    devices = errors["devices"] if errors else []
    access = kinds.get("channel", 0)
    lost = kinds.get("no_route", 0) + kinds.get("no_ack", 0)
    warned = errors["notices"]["total"] if errors else 0
    notice = [("p_notices", warned)] if warned else []

    if source:
        network = found[source["index"]]
        proof = [("p_wifi" if source["sure"] else "p_wifi40", network["name"], network["channel"], signal)]
        if access:
            proof.append(("p_access", access))
        elif many:
            proof.append(("p_many", total, len(devices)))
        elif errors and not total:
            proof.append(("p_no_errors",))
        elif errors:
            proof.append(("p_no_harm",))
        if signal >= STRONG or access:
            spread = access or (many and len(devices) >= 3)
            cause("wifi", bool(source["sure"] and signal >= STRONG and spread), *proof)
    elif access:
        cause("noise", False, ("p_access", access))

    loud = [d["name"] for d in talk["devices"] if d["much"]] if talk else []
    if full := kinds.get("buffer", 0):
        cause("traffic", bool(loud), ("p_buffer", full), *([("p_loud", ", ".join(loud))] if loud else []))
    elif loud:
        cause("traffic", False, ("p_loud", ", ".join(loud)))

    if lost:
        top = devices[0] if devices else None
        lonely = top and top["total"] >= 5 and top["total"] * 2 >= sum(d["total"] for d in devices)
        if lonely and len(devices) > 1:
            cause("distance", True, ("p_lost", lost), ("p_one", top["name"], top["total"]), *notice)
        else:
            cause("antenna", bool(clean and many), ("p_lost", lost), *([("p_clean", signal)] if clean else []), *notice)
    elif warned >= MIN_ERRORS and warned / hours >= MANY:
        cause("antenna", False, *notice)
    if (late := kinds.get("timeout", 0)) and not lost and not full:
        cause("firmware", False, ("p_timeout", late), *([("p_clean", signal)] if clean else []))

    loud_names = ", ".join(loud)
    suggested = {
        "noise": [["a_position"]], "traffic": [["a_traffic", loud_names]] if loud else [],
        "distance": [["a_position"]], "antenna": [["a_position"]], "firmware": [["a_firmware"]],
        "wifi": [],
    }
    if source:
        wifi = better_wifi(found, channel, source["index"])
        better = better_channel(found, channel, measures, taken)
        if wifi and better in overlaps(wifi, 20)[0]:
            better = None  # free now, but not after moving that network
        suggested["wifi"] = [
            ["a_width"], ["a_wifi", wifi] if wifi else ["a_wifi_none"], ["a_position"],
            *([["a_zigbee", better]] if better else []),
        ]
    # Probable first. Among the unknown ones, Wi-Fi goes last.
    causes.sort(key=lambda c: (c["level"] != "probable", c["cause"] == "wifi"))
    advice, later = [], []
    for item in causes:
        unproven = item["cause"] == "wifi" and item["level"] == "unknown"
        for one in suggested[item["cause"]]:
            if one not in advice:
                (later if unproven else advice).append(one)

    if clean and total:
        notes.append(["n_clean_errors"])
    if known and not measured:
        notes.append(["n_strength"])
    if unreachable and causes:
        notes.append(["n_unreachable", unreachable])
    if channel == 26:
        notes.append(["n_26"])
    if causes:
        summary = "s_causes"
    elif unreachable:
        summary = "s_unreachable"
    elif not known and errors is None:
        summary = "s_missing"
    elif known and errors is not None and measured:
        early = not total and not settled(errors)
        summary = "s_early" if early else "s_few" if total else "s_fine"
    else:
        summary = "s_partial"
    return {"summary": summary, "causes": causes, "advice": advice, "later": later,
            "notes": notes}
