"""Finds SONOFF dongles by reading what Home Assistant has already discovered."""

import asyncio
import hashlib
import ipaddress
import logging
import re
from dataclasses import dataclass

import aiohttp

LOG = logging.getLogger("panel")

HA_NETWORK = ipaddress.ip_network("172.30.32.0/23")
SERVICE_RE = re.compile(
    r"^SONOFF ((Dongle-(?:MP10|M))(?:_[^.]*)?)\._zigbee-coordinator\._tcp\.local\.?$"
)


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
    verified: bool = False
    present: bool = True

    @property
    def id(self) -> str:
        """Identifier for addresses: does not reveal the serial number."""
        return hashlib.sha256(self.key.encode()).hexdigest()[:12]


class Registry:
    """Dongles announced on the network."""

    def __init__(self) -> None:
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
        if not (match := SERVICE_RE.match(service)):
            return
        ip = next(filter(None, map(usable_ip, info.get("ip_addresses") or [])), None)
        if not ip:
            return
        key = (info.get("properties") or {}).get("serial_number") or service
        self._names[service] = key
        known = self._dongles.get(key)
        if known and known.ip == ip and known.name == match[1]:
            known.present = True
        else:
            # New dongle, name or address: it must be verified before use.
            self._dongles[key] = Dongle(key, match[1], ip)
        self.changed.set()

    def set_manual(self, host: str, ip: str) -> None:
        """The address written in the options is trusted as it is."""
        self._dongles = {"manual": Dongle("manual", host, ip, verified=True)}

    def connection_lost(self) -> None:
        for dongle in self._dongles.values():
            dongle.present = False

    def unverified(self) -> list[Dongle]:
        return [d for d in self._dongles.values() if not d.verified and d.present]

    def usable(self) -> list[Dongle]:
        """Verified dongles; those currently announced win over remembered ones."""
        verified = [d for d in self._dongles.values() if d.verified]
        chosen = [d for d in verified if d.present] or verified
        return sorted(chosen, key=lambda d: (d.name.lower(), d.key))

    def find(self, dongle_id: str) -> Dongle | None:
        return next(
            (d for d in self._dongles.values() if d.verified and d.id == dongle_id), None
        )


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
