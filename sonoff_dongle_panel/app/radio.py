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

STRONG = 50  # % of signal: enough to disturb
CLEAN = 30  # below this a channel is called clean
MARGIN = 30  # a change is only suggested with at least this advantage...
REPEATED = 4  # ...in at least this many measures
MANY = 5  # errors per hour
MIN_ERRORS = 10
HOURS = 24
TALK_TIMES = 5  # talks this many times more than the typical device...
TALK_RATE = 0.1  # ...and at least this many messages per second
MIN_DEVICES = 5

# Families of chips. None has been tried on real hardware yet with this analysis.
TESTED: frozenset[str] = frozenset()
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
    for index, measure in enumerate(measures):
        for point in measure:
            channel, signal = wifi_channel(point["frequency"]), point["signal"]
            if channel is None or signal is None:
                continue
            name = "".join(c for c in point["ssid"] if c.isprintable()).strip()
            # Hidden networks have no name: the card's address tells them apart.
            key = (f"n:{name}" if name else f"m:{point['mac']}", channel)
            names[key] = name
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


def better_channel(found: list[dict], used: int, measures: int) -> int | None:
    """A Zigbee channel clearly better in almost every measure, or None."""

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
        if channel == used:
            continue
        # The channel in use gets the benefit of the doubt, the new one does not.
        gains = sorted(load(used, m, False) - load(channel, m, True) for m in range(measures))
        gain = gains[measures - REPEATED]  # reached in at least REPEATED measures
        if gain >= MARGIN and (best is None or gain > best[0]):
            best = gain, channel
    return best[1] if best else None


def better_wifi(found: list[dict], used: int, skip: int) -> int | None:
    """Among 1, 6 and 11, the least crowded that leaves the Zigbee channel alone."""
    options = []
    for channel in (1, 6, 11):
        sure, _ = overlaps(channel, 20)
        if used in sure or channel == found[skip]["channel"]:
            continue
        others = [n["signal"] or 0 for i, n in enumerate(found)
                  if i != skip and abs(n["channel"] - channel) < 5]
        options.append((max(others, default=0), channel))
    return min(options)[1] if options else None


# --------------------------------------------------------------------------- errors

ANSI = re.compile(r"\x1b\[[0-9;]*m")
LEVELS = r"(error|warning|warn|info|debug)"
STAMP = r"(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d:\d\d)"
HEADS = (
    re.compile(rf"\[{STAMP}[^\]]*\]\s+{LEVELS}:\s*(.*)"),
    re.compile(rf"\[()()[^\]]*\]\s+{LEVELS}:\s*(.*)"),  # a date written in another way
)
OLD_HEAD = re.compile(rf"Zigbee2MQTT:{LEVELS}\s+{STAMP}[^ ]*\s*(.*)")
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
ROUTE_INFO = re.compile(r"Received network/route error ROUTE_ERROR_")  # written as "info"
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
SHORT = re.compile(r"\[0x([0-9a-f]{4})[\]:(]", re.I)


def kind_of(level: str, text: str) -> str:
    """The kind of radio error in a line, or "" if it is not one."""
    if NOISE.search(text):
        return ""
    if level not in ("error", "warning", "warn", "critical"):
        return "no_route" if ROUTE_INFO.search(text) else ""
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
    """Counts the errors of a Zigbee2MQTT log, line by line, without keeping the lines."""

    def __init__(self, devices: Devices, base: str) -> None:
        self._devices, self._base = devices, base + "/"
        self.lines = self.understood = self.ours = 0
        self.first: datetime | None = None
        self.last: datetime | None = None
        self.hours: Counter[tuple[datetime, str]] = Counter()
        self.kinds: Counter[str] = Counter()
        self.by_device: Counter[tuple[str, str]] = Counter()
        self.published: Counter[str] = Counter()
        self.undated = 0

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
        if not (kind := kind_of(level, text)):
            return
        self.kinds[kind] += 1
        if when:
            self.hours[when.replace(minute=0, second=0), kind] += 1
        else:
            self.undated += 1
        if name := self._devices.find(text):
            self.by_device[name, kind] += 1

    @property
    def seconds(self) -> float:
        return (self.last - self.first).total_seconds() if self.first and self.last else 0

    def rates(self) -> dict[str, float]:
        """Messages per second from the log, if it covers at least ten minutes."""
        if self.seconds < 600:
            return {}
        return {name: count / self.seconds for name, count in self.published.items()}

    def result(self) -> dict:
        hours = []
        if self.last and self.first:
            hour = self.last.replace(minute=0, second=0)
            start = max(self.first.replace(minute=0, second=0), hour - timedelta(hours=HOURS - 1))
            while start <= hour:
                kinds = {k: n for (h, k), n in self.hours.items() if h == start}
                hours.append({"hour": start.isoformat(), "kinds": kinds})
                start += timedelta(hours=1)
        return _errors(
            self.kinds, self.by_device, hours,
            self.first.isoformat() if self.first else "",
            self.last.isoformat() if self.last else "",
            self.seconds, self.undated,
        )


def _errors(kinds, by_device, hours, first, last, seconds, undated) -> dict:
    devices: dict[str, dict] = {}
    for (name, kind), count in by_device.items():
        devices.setdefault(name, {"name": name, "kinds": {}, "total": 0})
        devices[name]["kinds"][kind] = count
        devices[name]["total"] += count
    ranked = sorted(devices.values(), key=lambda d: (-d["total"], d["name"]))
    return {
        "total": sum(kinds.values()), "kinds": dict(kinds), "devices": ranked[:20],
        "hours": hours, "first": first, "last": last, "seconds": round(seconds),
        "undated": undated,
    }


def zha_errors(entries: list[dict], devices: Devices) -> dict:
    """Errors from Home Assistant's list, which joins the repeated ones: no hours."""
    kinds: Counter[str] = Counter()
    by_device: Counter[tuple[str, str]] = Counter()
    times = []
    for entry in entries:
        text = next((m for m in entry["messages"] if kind_of(entry["level"], m)), "")
        if not text:
            continue
        kind, count = kind_of(entry["level"], text), entry["count"]
        kinds[kind] += count
        times += [t for t in (entry["first"], entry["last"]) if t]
        # The messages of one entry may be about different devices: only the sure ones.
        names = {devices.find(m) for m in entry["messages"]}
        if len(names) == 1 and (name := names.pop()):
            by_device[name, kind] += count
    first, last = (datetime.fromtimestamp(f(times)) if times else None for f in (min, max))
    return _errors(
        kinds, by_device, [], first.isoformat() if first else "",
        last.isoformat() if last else "", (last - first).total_seconds() if times else 0, 0,
    )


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
    errors: dict | None, talk: dict | None,
) -> dict:
    """Causes with proof and level, then advice in a fixed order.

    "confirmed" never appears: it needs the noise measured with the source off and on,
    twice, and this version does not touch the radio.
    """
    causes, advice, notes = [], [], []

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

    if source:
        network = found[source["index"]]
        proof = [("p_wifi" if source["sure"] else "p_wifi40", network["name"], network["channel"], signal)]
        if access:
            proof.append(("p_access", access))
        elif many:
            proof.append(("p_many", total, len(devices)))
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
            cause("distance", True, ("p_lost", lost), ("p_one", top["name"], top["total"]))
        else:
            cause("antenna", bool(clean and many), ("p_lost", lost), *([("p_clean", signal)] if clean else []))
    if (late := kinds.get("timeout", 0)) and not lost and not full:
        cause("firmware", False, ("p_timeout", late), *([("p_clean", signal)] if clean else []))

    near = source is not None and (signal >= STRONG or access > 0)
    if near:
        advice.append(["a_width"])
        wifi = better_wifi(found, channel, source["index"])
        advice.append(["a_wifi", wifi] if wifi else ["a_wifi_any"])
    if near or access or lost:
        advice.append(["a_position"])
    if near and (better := better_channel(found, channel, measures)):
        advice.append(["a_zigbee", better])
    if loud:
        advice.append(["a_traffic", ", ".join(loud)])
    if any(c["cause"] == "firmware" for c in causes):
        advice.append(["a_firmware"])

    if clean and total:
        notes.append(["n_clean_errors"])
    if known and not measured:
        notes.append(["n_strength"])
    if channel == 26:
        notes.append(["n_26"])
    if causes:
        summary = "s_causes"
    elif not known and errors is None:
        summary = "s_missing"
    elif known and errors is not None and measured:
        summary = "s_fine" if not total else "s_few"
    else:
        summary = "s_partial"
    return {"summary": summary, "causes": causes, "advice": advice, "notes": notes}
