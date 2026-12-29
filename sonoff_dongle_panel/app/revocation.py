"""Downloads the public list of the revoked licences. It only reads: nothing is sent.

The request is the same for everybody: no instance code, licence, name or cookie.
"""

import asyncio
import logging
import random

import aiohttp

import licensing

LOG = logging.getLogger("panel")

URL = "https://raw.githubusercontent.com/EdisonACDC/sonoff-dongle-panel/main/licenze-annullate.txt"
MAX_BYTES = 32 * 1024  # almost 3000 licences
TIMEOUT = aiohttp.ClientTimeout(total=30)
HOURS = (22, 26)  # about once a day, never at the same time for everybody


async def download() -> str:
    # A session of its own: it shares nothing with Home Assistant and the dongles.
    async with (
        aiohttp.ClientSession(
            cookie_jar=aiohttp.DummyCookieJar(),
            headers={"User-Agent": "zigbee-dongle-panel", "Accept-Encoding": "identity"},
            timeout=TIMEOUT,
            auto_decompress=False,
        ) as session,
        session.get(URL, allow_redirects=False) as answer,
    ):
        if answer.status != 200:
            raise ValueError("unexpected answer")
        raw = b""
        async for chunk in answer.content.iter_chunked(4096):
            raw += chunk
            if len(raw) > MAX_BYTES:
                raise ValueError("too long")
        return raw.decode("utf-8-sig")


async def check(keeper: licensing.Keeper) -> bool:
    """Update the list. If anything is wrong the last good one stays."""
    try:
        keeper.set_revoked(licensing.parse_revoked(await download()))
    except (aiohttp.ClientError, TimeoutError, OSError, ValueError) as err:
        LOG.warning(
            "List of revoked licences not updated (%s): the last good one stays",
            type(err).__name__,
        )
        return False
    return True


async def follow(keeper: licensing.Keeper) -> None:
    """Check when the app starts, then about every 24 hours."""
    while True:
        await check(keeper)
        await asyncio.sleep(random.uniform(*HOURS) * 3600)
