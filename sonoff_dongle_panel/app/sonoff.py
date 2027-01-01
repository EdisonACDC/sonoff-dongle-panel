"""Mirror of the SONOFF console: a single page that talks over one WebSocket.

Firmware 1.0.5 to 1.0.9 of the Dongle-M writes the address of the WebSocket in another
way, and up to 1.0.8 has another title. Login and commands are the same as in 2.x.

Its live connection is handled by relay.py. The SMLIGHT one is in smlight.py.
"""

import html
import json
import re
from dataclasses import dataclass

import aiohttp

from discovery import Dongle

MAX_PAGE_BYTES = 8 * 1024 * 1024

TITLE_RE = re.compile(r"<title>\s*(?:Zigbee\s+)?(Dongle-[^<]*?)\s*</title>", re.I)

WS_URL_RE = re.compile(r"(\$\{window\.location\.host\})(/api/ws)")
# Firmware 1.0.5 to 1.0.9: always "ws", which a page opened with https cannot use, no port.
OLD_WS_URL_RE = re.compile(r"ws://\$\{window\.location\.hostname\}(/api/ws)")
WS_ORIGIN = '${window.location.protocol==="https:"?"wss":"ws"}://${window.location.host}'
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


@dataclass
class Answer:
    status: int
    server: str
    content_type: str
    text: str
    size: int
    whole: bool = True  # False: larger than MAX_PAGE_BYTES, not read to the end


async def read(
    session: aiohttp.ClientSession, ip: str, port: int, path: str = "/"
) -> Answer:
    """Read whatever is at an address. No client header is ever forwarded."""
    try:
        async with session.get(
            f"http://{ip}:{port}{path}",
            allow_redirects=False,
            timeout=aiohttp.ClientTimeout(total=20, connect=5),
        ) as response:
            body, whole = bytearray(), True
            async for chunk in response.content.iter_chunked(65536):
                body += chunk
                if len(body) > MAX_PAGE_BYTES:
                    whole = False
                    break
            return Answer(
                response.status,
                response.headers.get("Server", ""),
                response.headers.get("Content-Type", ""),
                body.decode("utf-8", "replace"),
                len(body),
                whole,
            )
    except (aiohttp.ClientError, OSError, TimeoutError) as err:
        raise ConsoleError(type(err).__name__) from None


async def fetch(
    session: aiohttp.ClientSession, ip: str, port: int, path: str = "/"
) -> str:
    """Read a page or a static file of the console."""
    answer = await read(session, ip, port, path)
    if answer.status != 200:
        raise ConsoleError(f"HTTP status {answer.status}")
    if not answer.whole:
        raise UnsupportedConsole("page too large")
    return answer.text


def model_of(page: str) -> str | None:
    """Return the model if this really is a SONOFF console."""
    match = TITLE_RE.search(page)
    return match[1] if match else None


def failed_checks(answer: Answer) -> list[str]:
    """What makes this page different from a console we can adapt. Empty: it is one."""
    if answer.status != 200:
        return ["HTTP status 200"]
    if not answer.whole:
        return ["page size"]
    if not answer.text.strip():
        return ["page not empty"]
    checks = {
        "console title": model_of(answer.text),
        "WebSocket address": WS_URL_RE.search(answer.text) or OLD_WS_URL_RE.search(answer.text),
        "<head>": "<head>" in answer.text,
    }
    return [name for name, passed in checks.items() if not passed]


PAGE_TITLE_RE = re.compile(r"<title[^>]*>([^<]*)", re.I)
SCRIPT_RE = re.compile(r"<script\b([^>]*)>", re.I)
SRC_RE = re.compile(r"""\bsrc\s*=\s*["']?([^"'\s>]+)""", re.I)
# Addresses, hardware addresses, serial numbers and the end of names such as Dongle-M_1A2B.
PRIVATE_RE = re.compile(
    r"\d{1,3}(?:\.\d{1,3}){3}"
    r"|(?:[0-9a-f]{0,4}:){2,}[0-9a-f]{0,4}"
    r"|[0-9a-f]{2}(?:[-.][0-9a-f]{2}){5}"
    r"|[0-9a-f]{4}\.[0-9a-f]{4}\.[0-9a-f]{4}"
    r"|(?<=_)[0-9a-f]{4}(?![0-9a-z])"
    r"|[0-9a-f]{12,}|\d{6,}"
    r"|(?<=[-_ ])(?=[a-f]*\d)[0-9a-f]{4,11}(?![0-9a-z])",
    re.I,
)
HIDDEN = "[...]"


def _public(text: str, dongle: Dongle, limit: int = 80) -> str:
    """One short line, without what identifies the dongle or its network."""
    text = " ".join("".join(c if c.isprintable() else " " for c in text).split())
    serial = dongle.key.partition(":")[2]
    known = {serial, serial.partition(".")[0], dongle.ip, dongle.name.partition("_")[2]}
    for value in sorted(known, key=len, reverse=True):
        if len(value) >= 3:
            text = re.sub(re.escape(value), HIDDEN, text, flags=re.I)
    return PRIVATE_RE.sub(HIDDEN, text)[:limit] or "-"


def details(answer: Answer, failed: list[str], dongle: Dongle, version: str) -> str:
    """Technical details to copy. Always in English and never with the page itself."""
    title = PAGE_TITLE_RE.search(answer.text)
    scripts = SCRIPT_RE.findall(answer.text)
    files = [html.unescape(m[1]) for m in map(SRC_RE.search, scripts) if m]
    # Only the name of a file: an address could say more.
    names = ["(data)" if f.startswith(("data:", "blob:")) else
             re.split(r"[?#]", f)[0].rstrip("/").rpartition("/")[2] for f in files]
    shown = ", ".join(_public(name, dongle, 60) for name in names[:12]) or "-"
    return "\n".join(
        [
            f"Remote Dongle Mirror {version}",
            f"HTTP status: {answer.status}",
            f"Server: {_public(answer.server, dongle)}",
            f"Content-Type: {_public(answer.content_type, dongle)}",
            f"Page size: {'' if answer.whole else 'more than '}{answer.size} bytes",
            f"Title: {_public(html.unescape(title[1]) if title else '', dongle)}",
            f"Script files: {shown}",
            f"Scripts inside the page: {len(scripts) - len(files)}",
            f"Failed checks: {', '.join(failed)}",
        ]
    )


def adapt(page: str, ingress_path: str, dongle: Dongle, page_id: str) -> str:
    """Adapt addresses to Ingress. Look and features are left untouched."""
    base = f"{ingress_path}/d/{dongle.id}"
    page, count = WS_URL_RE.subn(lambda m: f"{m[1]}{base}{m[2]}?page={page_id}", page)
    page, old = OLD_WS_URL_RE.subn(
        lambda m: f"{WS_ORIGIN}{base}{m[1]}?page={page_id}", page
    )
    if not count + old or "<head>" not in page or not model_of(page):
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
