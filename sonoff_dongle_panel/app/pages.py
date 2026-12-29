"""The app's own pages, in Italian, English and German."""

import html
import json
from pathlib import Path

from discovery import Dongle

TEXTS = {
    "it": {
        "searching_text": "Nessuna antenna trovata finora. Appena ne trovo una, compare qui.",
        "address": "Indirizzo IP",
        "last_address": "Ultimo IP",
        "state_online": "In rete",
        "state_off": "Non raggiungibile",
        "state_wait": "Verifica in corso",
        "found_one": "{n} trovata",
        "found": "{n} trovate",
        "found_online": "{n} in rete",
        "auto_list": "L'elenco si aggiorna da solo.",
        "manage": "Gestisci",
        "manage_note": "Riavvio e aggiornamenti sono in Home Assistant. La pagina dell'antenna"
        " si apre solo da casa o con VPN.",
        "off_note": "Controlla che sia accesa e collegata alla rete. Quando torna, il pulsante"
        " si riattiva da solo.",
        "off_note_page": 'Controlla che sia accesa e collegata alla rete. Quando torna, "Apri'
        ' pagina" si riattiva da solo.',
        "unofficial": "Progetto non ufficiale, non affiliato a SONOFF o SMLIGHT.",
        "coffee": "Offrimi un caffè",
        "searching": "Sto cercando le antenne",
        "offline": "L'antenna non risponde",
        "offline_text": "Potrebbe essere spenta o in riavvio.",
        "unsupported": "Console non riconosciuta",
        "unsupported_text": "L'antenna risponde, ma la sua console è diversa da quella"
        " prevista. Aprila direttamente dalla rete di casa.",
        "elsewhere": "La console è già aperta altrove",
        "elsewhere_text": "È in uso in un'altra finestra o su un altro dispositivo."
        " Se continui qui, l'altra si scollega.",
        "elsewhere_button": "Usa qui",
        "updating": "Aggiornamento in corso",
        "updating_text": "Un'altra finestra sta trasferendo un firmware o un backup."
        " Per non interromperlo, la console non si può aprire qui.",
        "updating_button": "Controlla di nuovo",
        "full": "Troppe console aperte",
        "full_text": "L'antenna accetta solo 4 collegamenti e sono tutti occupati."
        " Chiudi le console aperte direttamente sull'antenna, attendi un minuto e"
        " riprova.",
        "full_button": "Riprova",
        "forbidden": "Accesso riservato",
        "forbidden_text": "Solo gli amministratori di Home Assistant possono aprire"
        " questa pagina.",
        "list": "Le tue antenne",
        "name": "Nome",
        "open": "Apri console",
        "visit": "Apri pagina",
        "back": "Antenne",
        "console": "Console",
        "stay": "È in corso un aggiornamento o un backup. Attendi che finisca, poi"
        " riprova.",
        "no_answer": "L'app non risponde. Controlla la connessione e riprova.",
        "checks": "Cosa controllare",
        "check_power": "L'antenna è accesa?",
        "check_network": "È collegata alla stessa rete di Home Assistant?",
        "check_wait": "Se si sta riavviando, attendi un minuto.",
        "auto": "La console si apre da sola appena l'antenna risponde.",
        "retry": "Riprova",
    },
    "en": {
        "searching_text": "No dongle found yet. As soon as one is found, it appears here.",
        "address": "IP address",
        "last_address": "Last IP",
        "state_online": "Online",
        "state_off": "Not reachable",
        "state_wait": "Checking",
        "found_one": "{n} found",
        "found": "{n} found",
        "found_online": "{n} online",
        "auto_list": "The list updates by itself.",
        "manage": "Manage",
        "manage_note": "Restart and updates are in Home Assistant. The dongle's page opens only"
        " from home or with a VPN.",
        "off_note": "Check that it is powered on and connected to the network. When it is back,"
        " the button works again by itself.",
        "off_note_page": "Check that it is powered on and connected to the network. When it is"
        ' back, "Open page" works again by itself.',
        "unofficial": "Unofficial project, not affiliated with SONOFF or SMLIGHT.",
        "coffee": "Buy me a coffee",
        "searching": "Looking for dongles",
        "offline": "The dongle is not responding",
        "offline_text": "It may be powered off or restarting.",
        "unsupported": "Console not recognised",
        "unsupported_text": "The dongle responds, but its console differs from the"
        " expected one. Open it directly from your home network.",
        "elsewhere": "The console is already open elsewhere",
        "elsewhere_text": "It is in use in another window or on another device."
        " If you continue here, the other one is disconnected.",
        "elsewhere_button": "Use here",
        "updating": "Update in progress",
        "updating_text": "Another window is transferring a firmware or a backup."
        " To avoid interrupting it, the console cannot be opened here.",
        "updating_button": "Check again",
        "full": "Too many open consoles",
        "full_text": "The dongle accepts only 4 connections and all are taken."
        " Close the consoles opened directly on the dongle, wait a minute and try"
        " again.",
        "full_button": "Retry",
        "forbidden": "Restricted access",
        "forbidden_text": "Only Home Assistant administrators can open this page.",
        "list": "Your dongles",
        "name": "Name",
        "open": "Open console",
        "visit": "Open page",
        "back": "Dongles",
        "console": "Console",
        "stay": "An update or a backup is running. Wait until it finishes, then try again.",
        "no_answer": "The app is not responding. Check your connection and try again.",
        "checks": "What to check",
        "check_power": "Is the dongle powered on?",
        "check_network": "Is it on the same network as Home Assistant?",
        "check_wait": "If it is restarting, wait a minute.",
        "auto": "The console opens by itself as soon as the dongle responds.",
        "retry": "Retry",
    },
    "de": {
        "searching_text": "Bisher kein Dongle gefunden. Sobald einer gefunden wird, erscheint"
        " er hier.",
        "address": "IP-Adresse",
        "last_address": "Letzte IP",
        "state_online": "Online",
        "state_off": "Nicht erreichbar",
        "state_wait": "Wird geprüft",
        "found_one": "{n} gefunden",
        "found": "{n} gefunden",
        "found_online": "{n} online",
        "auto_list": "Die Liste aktualisiert sich selbst.",
        "manage": "Verwalten",
        "manage_note": "Neustart und Updates findest du in Home Assistant. Die Seite des"
        " Dongles öffnet sich nur zu Hause oder per VPN.",
        "off_note": "Prüfe, ob er eingeschaltet und mit dem Netzwerk verbunden ist. Sobald er"
        " zurück ist, funktioniert die Schaltfläche wieder.",
        "off_note_page": "Prüfe, ob er eingeschaltet und mit dem Netzwerk verbunden ist. Sobald"
        ' er zurück ist, funktioniert "Seite öffnen" wieder.',
        "unofficial": "Inoffizielles Projekt, nicht mit SONOFF oder SMLIGHT verbunden.",
        "coffee": "Spendier mir einen Kaffee",
        "searching": "Dongles werden gesucht",
        "offline": "Der Dongle antwortet nicht",
        "offline_text": "Er ist möglicherweise ausgeschaltet oder startet neu.",
        "unsupported": "Konsole nicht erkannt",
        "unsupported_text": "Der Dongle antwortet, aber seine Konsole weicht von der"
        " erwarteten ab. Öffne sie direkt im Heimnetz.",
        "elsewhere": "Die Konsole ist bereits anderswo geöffnet",
        "elsewhere_text": "Sie wird in einem anderen Fenster oder auf einem anderen"
        " Gerät verwendet. Wenn du hier fortfährst, wird die andere getrennt.",
        "elsewhere_button": "Hier verwenden",
        "updating": "Aktualisierung läuft",
        "updating_text": "Ein anderes Fenster überträgt gerade eine Firmware oder ein"
        " Backup. Um es nicht zu unterbrechen, kann die Konsole hier nicht geöffnet"
        " werden.",
        "updating_button": "Erneut prüfen",
        "full": "Zu viele offene Konsolen",
        "full_text": "Der Dongle akzeptiert nur 4 Verbindungen und alle sind belegt."
        " Schließe die direkt am Dongle geöffneten Konsolen, warte eine Minute und"
        " versuche es erneut.",
        "full_button": "Erneut versuchen",
        "forbidden": "Zugriff eingeschränkt",
        "forbidden_text": "Nur Administratoren von Home Assistant können diese Seite"
        " öffnen.",
        "list": "Deine Dongles",
        "name": "Name",
        "open": "Konsole öffnen",
        "visit": "Seite öffnen",
        "back": "Dongles",
        "console": "Konsole",
        "stay": "Eine Aktualisierung oder ein Backup läuft. Warte, bis es fertig ist,"
        " und versuche es erneut.",
        "no_answer": "Die App antwortet nicht. Prüfe die Verbindung und versuche es"
        " erneut.",
        "checks": "Was du prüfen kannst",
        "check_power": "Ist der Dongle eingeschaltet?",
        "check_network": "Ist er im selben Netzwerk wie Home Assistant?",
        "check_wait": "Falls er neu startet, warte eine Minute.",
        "auto": "Die Konsole öffnet sich von selbst, sobald der Dongle antwortet.",
        "retry": "Erneut versuchen",
    },
}

UI = Path(__file__).with_name("ui")


def _read(name: str) -> str:
    return (UI / name).read_text("utf-8").strip()


# The look comes from the design model; everything is inlined, nothing is external.
STYLE = _read("model.css") + "\n" + _read("extra.css")
DRAWINGS = _read("drawings.svg") + "\n" + _read("mesh.svg")
PICTURES = {brand: _read(f"{brand}.svg") for brand in ("sonoff", "smlight")}
LIST_SCRIPT = _read("list.js")


def language(accept: str) -> str:
    """Pick the first supported language the browser asks for."""
    for item in accept.lower().split(","):
        code = item.split(";")[0].strip()[:2]
        if code in TEXTS:
            return code
    return "en"


def _script_json(value) -> str:
    """JSON that can safely be placed inside a <script> element."""
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")


def _document(lang: str, title: str, body: str, body_class: str = "") -> str:
    return (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(title)}</title><style>{STYLE}</style></head>"
        f'<body class="{body_class}">{DRAWINGS}{body}</body></html>'
    )


def _message(lang: str, kind: str, body: str, *, off: bool = False) -> str:
    """A single card with a drawing, a title and what to do."""
    title = html.escape(TEXTS[lang][kind])
    return _document(
        lang,
        TEXTS[lang][kind],
        f'<main class="one"><section class="card sonoff{" off" if off else ""}">'
        f'<div class="pic" aria-hidden="true">{PICTURES["sonoff"]}</div>'
        f'<div class="body"><h1>{title}</h1>{body}</div></section></main>',
    )


def message_page(lang: str, kind: str, status_url: str = "") -> str:
    """Page shown instead of the console. With status_url it reopens by itself."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    body = f"<p>{text[kind + '_text']}</p>"
    if status_url:
        checks = "".join(
            f"<li>{text[key]}</li>" for key in ("check_power", "check_network", "check_wait")
        )
        body += (
            f"<div><strong>{text['checks']}</strong><ul>{checks}</ul></div>"
            f'<p class="note">{text["auto"]}</p><div class="act">'
            '<button class="btn" type="button" onclick="location.reload()">'
            f"{text['retry']}</button></div>"
            f"<script>const u={_script_json(status_url)};setInterval(async()=>{{try{{"
            "const r=await fetch(u,{cache:'no-store'});"
            "if(r.ok&&(await r.json()).ready)location.reload()}catch{}},5000)</script>"
        )
    return _message(lang, kind, body, off=kind != "forbidden")


def action_page(lang: str, kind: str, console_url: str) -> str:
    """Page with one button that opens the console again, only when pressed."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    # Taking over is refused by the app itself while an update is running.
    url = html.escape(console_url + ("?take=1" if kind == "elsewhere" else ""))
    body = (
        f"<p>{text[kind + '_text']}</p>"
        f'<div class="act"><a class="btn" href="{url}">{text[kind + "_button"]}</a></div>'
    )
    return _message(lang, kind, body)


def list_items(
    ingress_path: str,
    dongles: list[tuple[Dongle, bool | None]],
    photos: dict[str, str],
) -> list[dict]:
    """Data for list.js: (dongle, reachable or not checked yet)."""
    states = {True: "online", False: "off", None: "wait"}
    items = []
    for dongle, online in dongles:
        photo = photos.get(dongle.model.lower())
        manage = dongle.brand.manage
        items.append(
            {
                "id": dongle.id,
                "brand": dongle.brand.id,
                "brandName": dongle.brand.name,
                "model": dongle.model,
                "name": dongle.name,
                "ip": dongle.ip,
                "state": states[online],
                "photo": f"{ingress_path}/images/{photo}" if photo else "",
                "open": "" if manage else f"{ingress_path}/d/{dongle.id}/",
                "manage": manage,
                "visit": f"http://{dongle.ip}/" if manage else "",
            }
        )
    return items


def list_page(lang: str, ingress_path: str, items: list[dict]) -> str:
    """Home page, always shown first. list.js fills and updates it."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    pictures = "".join(
        f'<template id="drawing-{brand}">{picture}</template>'
        for brand, picture in PICTURES.items()
    )
    body = f"""{pictures}<template id="card"><li class="card">
<div class="pic" aria-hidden="true"></div><div class="body">
<div class="top"><div><h2 data-part="title"></h2><span class="brand" data-part="brand"></span></div>
<span class="state" data-part="state"></span></div>
<dl><dt data-part="name-label">{text["name"]}</dt><dd data-part="name"></dd>
<dt data-part="ip-label"></dt><dd data-part="ip"></dd></dl>
<p class="note" data-part="note"></p>
<div class="act"><a class="btn" data-part="open">{text["open"]}</a>
<a class="btn" data-part="manage" target="_top">{text["manage"]}</a>
<a class="btn alt" data-part="visit" target="_blank" rel="noopener noreferrer">{text["visit"]}</a></div>
</div></li></template>
<main><header><h1>{text["list"]}</h1><p id="count" role="status"></p></header>
<ul class="list" id="list"></ul>
<section class="card sonoff" id="searching" hidden>
<div class="pic" aria-hidden="true">{PICTURES["sonoff"]}</div>
<div class="body"><h2>{text["searching"]}</h2><p class="note">{text["searching_text"]}</p>
<ul class="note"><li>{text["check_power"]}</li><li>{text["check_network"]}</li></ul></div></section>
<footer><span>{text["unofficial"]}</span><a href="https://ko-fi.com/edisonacdc" target="_blank"
 rel="noopener noreferrer">☕ {text["coffee"]}</a></footer></main>
<script>const DATA={_script_json(items)},TEXT={_script_json(TEXTS[lang])},
LIST_URL={_script_json(ingress_path + "/list")};
{LIST_SCRIPT}</script>"""
    return _document(lang, TEXTS[lang]["list"], body)


FRAME_SCRIPT = """<script>const home=%s,base=%s,stay=%s,noAnswer=%s;
const frame=document.querySelector("iframe"),note=document.getElementById("note");
let busy=false,timer;function say(t){note.textContent=t;note.hidden=false;
clearTimeout(timer);timer=setTimeout(()=>note.hidden=true,10000)}
async function leave(url){if(busy)return;busy=true;note.hidden=true;try{
const page=frame.contentWindow.panelPage||"";
const r=await fetch(base+"/leave?page="+page,{cache:"no-store"});
if(!r.ok)throw 0;if((await r.json()).updating)return say(stay);
frame.remove();location.href=url}catch{say(noAnswer)}finally{busy=false}}
function openAntenna(host){leave(home+"open?host="+encodeURIComponent(host))}
document.querySelector("button").addEventListener("click",()=>leave(home))</script>"""


def frame_page(lang: str, ingress_path: str, dongle_id: str, name: str) -> str:
    """The console in a frame, so that the bar above can never cover it."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    base = f"{ingress_path}/d/{dongle_id}"
    script = FRAME_SCRIPT % tuple(
        _script_json(value)
        for value in (
            f"{ingress_path}/", base, TEXTS[lang]["stay"], TEXTS[lang]["no_answer"]
        )
    )
    body = (
        '<div class="bar"><button class="btn alt" type="button">'
        f'← {text["back"]}</button><span>{html.escape(name)}</span></div>'
        '<p id="note" class="warn" role="alert" hidden></p>'
        f'<iframe src="{base}/console" title="{text["console"]}"'
        f' allow="clipboard-write; fullscreen"></iframe>{script}'
    )
    return _document(lang, name or TEXTS[lang]["console"], body, "framed")
