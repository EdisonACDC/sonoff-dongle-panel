"""Finds Zigbee dongles by reading what Home Assistant has already discovered."""

import asyncio
import hashlib
import ipaddress
import logging
import re
import time
from collections.abc import Collection
from dataclasses import dataclass

import aiohttp

LOG = logging.getLogger("panel")

HA_NETWORK = ipaddress.ip_network("172.30.32.0/23")


@dataclass(frozen=True)
class Brand:
    id: str
    name: str
    service: re.Pattern  # group 1: the name shown to the user
    model: re.Pattern
    manage: str = ""  # Home Assistant page that can manage it
    check_on_open: bool = False  # not contacted before somebody opens its console


SONOFF = Brand(
    "sonoff",
    "SONOFF",
    re.compile(
        r"^SONOFF (Dongle-(?:MP10|M)(?:_[^.]*)?)\._zigbee-coordinator\._tcp\.local\.?$"
    ),
    re.compile(r"^Dongle-(?:MP10|M)"),
)
SMLIGHT = Brand(
    "smlight",
    "SMLIGHT",
    re.compile(r"^(.+)\._slzb-06\._tcp\.local\.?$"),
    re.compile(r"SLZB-[A-Z0-9]+", re.I),
    manage="/config/integrations/integration/smlight",
    check_on_open=True,
)
BRANDS = (SONOFF, SMLIGHT)


def usable_ip(value: str, *, private_only: bool = True) -> str | None:
    """Return a normalized IPv4 address the app may contact, or None."""
    try:
        ip = ipaddress.IPv4Address(value)
    except ValueError:
        return None
    if ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_unspecified:
        return None
    if ip.is_reserved or ip in HA_NETWORK or (private_only and not ip.is_private):
        return None
    return str(ip)


@dataclass
class Dongle:
    key: str
    name: str
    ip: str
    verified: bool = False  # its web page is really the expected console
    present: bool = True
    brand: Brand = SONOFF
    model: str = ""
    details: str = ""  # it answered with a page that is not a known console: what it was
    retry_at: float = 0.0  # when to look at that page again

    @property
    def id(self) -> str:
        """Identifier for addresses: does not reveal the serial number."""
        return hashlib.sha256(self.key.encode()).hexdigest()[:12]


class Registry:
    """Dongles announced on the network. Those that disappear stay listed."""

    def __init__(self, mirrored: Collection[str] = (SONOFF.id,)) -> None:
        self._mirrored = mirrored  # brands whose console can be opened here
        self._dongles: dict[str, Dongle] = {}
        self._names: dict[str, str] = {}
        self.changed = asyncio.Event()

    def handle_event(self, event: dict) -> None:
        for info in event.get("add", []):
            self._add(info)
        for info in event.get("remove", []):
            dongle = self._dongles.get(self._names.get(info.get("name"), ""))
            if dongle:
                dongle.present = False
                self.changed.set()

    def _add(self, info: dict) -> None:
        service = info.get("name") or ""
        found = ((brand, brand.service.match(service)) for brand in BRANDS)
        brand, match = next((x for x in found if x[1]), (None, None))
        # The announced port is ignored: it may belong to the Zigbee network.
        ip = next(filter(None, map(usable_ip, info.get("ip_addresses") or [])), None)
        if not brand or not ip:
            return
        properties = info.get("properties") or {}
        serial = properties.get("serial_number") or properties.get("mac") or service
        key = f"{brand.id}:{serial}"
        self._names[service] = key
        known = self._dongles.get(key)
        if known and known.ip == ip and known.name == match[1]:
            known.present, known.retry_at = True, 0.0  # maybe restarted or updated
        else:
            # Whoever had this address before is no longer there.
            for old in [d for d in self._dongles.values() if d.ip == ip]:
                if not old.present:
                    del self._dongles[old.key]
            model = brand.model.search(match[1])
            # New dongle, name or address: it must be verified before use.
            self._dongles[key] = Dongle(
                key,
                match[1],
                ip,
                verified=brand.check_on_open,
                brand=brand,
                model=model[0] if model else "",
            )
        self.changed.set()

    def set_manual(self, host: str, ip: str) -> None:
        """The address written in the options: always listed, verified like the others."""
        known = self._dongles.get("manual")
        if not known or known.ip != ip:
            self._dongles = {"manual": Dongle("manual", host, ip)}

    def connection_lost(self) -> None:
        for dongle in self._dongles.values():
            dongle.present = False

    def _can_mirror(self, dongle: Dongle) -> bool:
        return dongle.brand.id in self._mirrored

    def unverified(self) -> list[Dongle]:
        """Dongles whose page must be looked at now."""
        now = time.monotonic()
        return [
            d
            for d in self._dongles.values()
            if not d.verified and d.present and d.retry_at <= now and self._can_mirror(d)
        ]

    def listed(self) -> list[Dongle]:
        """Everything worth showing, reachable or not."""
        return sorted(self._dongles.values(), key=lambda d: (BRANDS.index(d.brand), d.name.lower(), d.key))

    def usable(self) -> list[Dongle]:
        """Dongles whose console can be opened here."""
        return [d for d in self.listed() if d.verified and self._can_mirror(d)]

    def find(self, dongle_id: str) -> Dongle | None:
        return next((d for d in self.usable() if d.id == dongle_id), None)


async def follow_discovery(
    session: aiohttp.ClientSession, url: str, token: str, registry: Registry
) -> None:
    """Keep the registry updated. Sends exactly two messages: auth and subscribe."""
    delay = 2
    while True:
        try:
            async with session.ws_connect(url, heartbeat=30) as ws:
                await ws.receive_json(timeout=20)  # auth_required
                await ws.send_json({"type": "auth", "access_token": token})
                if (await ws.receive_json(timeout=20)).get("type") != "auth_ok":
                    raise ConnectionError("Home Assistant refused the connection")
                await ws.send_json({"id": 1, "type": "zeroconf/subscribe_discovery"})
                async for msg in ws:
                    if msg.type is not aiohttp.WSMsgType.TEXT:
                        break
                    data = msg.json()
                    if data.get("type") == "event":
                        registry.handle_event(data.get("event") or {})
                    elif data.get("type") == "result":
                        if not data.get("success"):
                            raise ConnectionError("discovery request was rejected")
                        LOG.info("Automatic discovery is active")
                        delay = 2
        except (aiohttp.ClientError, OSError, TimeoutError, TypeError, ValueError) as err:
            # Only the error type: messages could carry request details.
            reason = err if type(err) is ConnectionError else type(err).__name__
            LOG.warning("Discovery not available (%s), retrying", reason)
        registry.connection_lost()
        await asyncio.sleep(delay)
        delay = min(delay * 2, 60)
