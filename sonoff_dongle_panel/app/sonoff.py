"""Mirror of the SONOFF console: a single page that talks over one WebSocket.

Another brand gets its own module with the same three functions (fetch, model_of,
adapt), listed in panel.MIRRORS, plus a relay for its own protocol.
"""

import json
import re

import aiohttp

from discovery import Dongle

MAX_PAGE_BYTES = 8 * 1024 * 1024

TITLE_RE = re.compile(r"<title>\s*(Dongle-[^<]*?)\s*</title>", re.I)

WS_URL_RE = re.compile(r"(\$\{window\.location\.host\})(/api/ws)")
HOSTNAME_RE = re.compile(r"window\.location\.hostname\.toLocaleLowerCase\(\)")
REVOKE_RE = re.compile(r"URL\.revokeObjectURL\(([\w$.]+)\)")
SWITCH_RE = re.compile(
    r"window\.location\.href=[\w$]+\.test\(([\w$]+)\)\?\1:`http://\$\{\1\}`"
)
RESUME_RE = re.compile(
    r'([\w$]+\("authParams",\{nonce:([\w$]+)\.nonce\}\)),([\w$]+\(\),[\w$]+\.status\)return;)'
)

# Lets the app replace the console with one of its own pages, see relay.notify().
SCRIPT = """<script>(()=>{const base=%s;window.panelPage=%s;const Native=window.WebSocket;
window.WebSocket=class extends Native{constructor(...a){super(...a);
this.addEventListener("message",e=>{if(typeof e.data!=="string"||
!e.data.startsWith('{"panel"'))return;e.stopImmediatePropagation();
location.replace(base+"/"+JSON.parse(e.data).panel)})}}})()</script>"""


class ConsoleError(Exception):
    """The dongle's page cannot be shown."""


class UnsupportedConsole(ConsoleError):
    """The page was read but does not look like a console we can adapt."""


async def fetch(session: aiohttp.ClientSession, ip: str, port: int) -> str:
    """Read the console page. No client header is ever forwarded."""
    try:
        async with session.get(
            f"http://{ip}:{port}/",
            allow_redirects=False,
            timeout=aiohttp.ClientTimeout(total=20, connect=5),
        ) as response:
            if response.status != 200:
                raise ConsoleError(f"HTTP status {response.status}")
            body = bytearray()
            async for chunk in response.content.iter_chunked(65536):
                body += chunk
                if len(body) > MAX_PAGE_BYTES:
                    raise UnsupportedConsole("page too large")
            return body.decode("utf-8", "replace")
    except (aiohttp.ClientError, OSError, TimeoutError) as err:
        raise ConsoleError(type(err).__name__) from None


def model_of(page: str) -> str | None:
    """Return the model if this really is a SONOFF console."""
    match = TITLE_RE.search(page)
    return match[1] if match else None


def adapt(page: str, ingress_path: str, dongle: Dongle, page_id: str) -> str:
    """Adapt addresses to Ingress. Look and features are left untouched."""
    base = f"{ingress_path}/d/{dongle.id}"
    page, count = WS_URL_RE.subn(lambda m: f"{m[1]}{base}{m[2]}?page={page_id}", page)
    if not count or "<head>" not in page:
        raise UnsupportedConsole("the page has an unexpected structure")
    script = SCRIPT % (json.dumps(base), json.dumps(page_id))
    page = page.replace("<head>", "<head>" + script, 1)
    # Lets the console recognise which dongle is open...
    page = HOSTNAME_RE.sub(lambda _: json.dumps(dongle.ip), page)
    # ...and switch to another one, through the bar around it (pages.frame_page).
    page = SWITCH_RE.sub(lambda m: f"window.parent.openAntenna({m[1]})", page)
    # The Android app reads a download after the click: keep the file a bit longer.
    page = REVOKE_RE.sub(
        lambda m: f"setTimeout(()=>URL.revokeObjectURL({m[1]}),30000)", page
    )
    # When the app renews the login, stay on the same page. MQTT is left out: there
    # the console may hold a key encrypted with the previous one-time code.
    return RESUME_RE.sub(
        lambda m: f'{m[1]},{m[2]}.keepPage&&!location.hash.startsWith("#/mqtt"))return;'
        f"if({m[3]}",
        page,
    )
