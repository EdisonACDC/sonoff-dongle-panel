"""The app's own pages, in Italian, English and German."""

import html
import json

from discovery import Dongle

TEXTS = {
    "it": {
        "searching": "Sto cercando le antenne",
        "searching_text": "Nessuna antenna trovata finora. L'elenco si aggiorna da solo.",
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
        "model": "Modello",
        "name": "Nome",
        "address": "IP",
        "online": "In rete",
        "not_online": "Non raggiungibile",
        "checking": "Verifica in corso…",
        "open": "Apri console",
        "manage": "Gestisci in Home Assistant",
        "manage_note": "Riavvio e aggiornamenti si trovano nell'integrazione.",
        "visit": "Apri pagina",
        "visit_note": "solo da casa o con VPN.",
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
        "searching": "Looking for dongles",
        "searching_text": "No dongle found yet. The list updates by itself.",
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
        "model": "Model",
        "name": "Name",
        "address": "IP",
        "online": "On the network",
        "not_online": "Not reachable",
        "checking": "Checking…",
        "open": "Open console",
        "manage": "Manage in Home Assistant",
        "manage_note": "Restart and updates are in the integration.",
        "visit": "Open page",
        "visit_note": "only from home or with a VPN.",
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
        "searching": "Dongles werden gesucht",
        "searching_text": "Bisher kein Dongle gefunden. Die Liste aktualisiert sich"
        " selbst.",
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
        "model": "Modell",
        "name": "Name",
        "address": "IP",
        "online": "Im Netzwerk",
        "not_online": "Nicht erreichbar",
        "checking": "Wird geprüft…",
        "open": "Konsole öffnen",
        "manage": "In Home Assistant verwalten",
        "manage_note": "Neustart und Updates findest du in der Integration.",
        "visit": "Seite öffnen",
        "visit_note": "nur zu Hause oder per VPN.",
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

STYLE = """:root{color-scheme:light dark}*{box-sizing:border-box}
body{font:1rem/1.5 system-ui,sans-serif;max-width:34rem;margin:12vh auto 2rem;
padding:0 1.25rem}h1{font-size:1.4rem;text-wrap:balance}h2{font-size:1rem;
margin:1.75rem 0 .25rem}ul{margin:0;padding-left:1.25rem}
button,.button{font:inherit;border:1px solid #8888;border-radius:.6rem;
background:#8881;color:inherit;cursor:pointer}button,.button{display:inline-block;
text-decoration:none;margin-top:1.5rem;
padding:.65rem 1.4rem}button:hover,.button:hover{background:#8883}
:focus-visible{outline:3px solid #1a9bb5;outline-offset:2px}"""


def language(accept: str) -> str:
    """Pick the first supported language the browser asks for."""
    for item in accept.lower().split(","):
        code = item.split(";")[0].strip()[:2]
        if code in TEXTS:
            return code
    return "en"


def _document(lang: str, title: str, body: str) -> str:
    return (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(title)}</title><style>{STYLE}</style></head>"
        f"<body><main><h1>{html.escape(title)}</h1>{body}</main></body></html>"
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
            f"<h2>{text['checks']}</h2><ul>{checks}</ul><p>{text['auto']}</p>"
            f'<button type="button" onclick="location.reload()">{text["retry"]}</button>'
            f"<script>const u={json.dumps(status_url)};setInterval(async()=>{{try{{"
            "const r=await fetch(u,{cache:'no-store'});"
            "if(r.ok&&(await r.json()).ready)location.reload()}catch{}},5000)</script>"
        )
    return _document(lang, TEXTS[lang][kind], body)


def action_page(lang: str, kind: str, console_url: str) -> str:
    """Page with one button that opens the console again, only when pressed."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    # Taking over is refused by the app itself while an update is running.
    url = html.escape(console_url + ("?take=1" if kind == "elsewhere" else ""))
    body = (
        f"<p>{text[kind + '_text']}</p>"
        f'<a class="button" href="{url}">{text[kind + "_button"]}</a>'
    )
    return _document(lang, TEXTS[lang][kind], body)


CARD_STYLE = """.card{border:1px solid #8886;border-radius:.9rem;padding:1.1rem;
margin:1rem 0}.card h2{margin:0;font-size:1.1rem;overflow-wrap:anywhere}
.state{margin:.15rem 0 .75rem}.state::before{content:"";display:inline-block;
width:.65rem;height:.65rem;border-radius:50%;margin-right:.45rem;background:#8a8a8a}
.state.online::before{background:#1f9d55}.state.not_online::before{background:#d64545}
dl{display:grid;grid-template-columns:auto 1fr;gap:.15rem 1rem;margin:0}
dt{opacity:.75}dd{margin:0;overflow-wrap:anywhere}.card .button{margin-top:1rem;
margin-right:.5rem}.card small{display:block;margin-top:.75rem;opacity:.8}"""

LIST_SCRIPT = """<script>const box=document.getElementById("list");let last="";
async function update(){if(document.hidden)return;try{
const r=await fetch(%s,{cache:"no-store"});if(!r.ok)return;const t=await r.text();
if(t===last)return;last=t;const id=document.activeElement&&document.activeElement.id;
box.innerHTML=t;const f=id&&document.getElementById(id);if(f)f.focus()}catch{}}
box.addEventListener("click",e=>{const a=e.target.closest("[data-ha]");
if(!a||window.parent===window)return;e.preventDefault();window.parent.postMessage(
{type:"home-assistant/navigate",path:a.dataset.ha},location.origin)});
document.addEventListener("visibilitychange",update);
(async()=>{for(;;){await update();await new Promise(r=>setTimeout(r,5000))}})()
</script>"""


def _card(lang: str, ingress_path: str, dongle: Dongle, online: bool | None) -> str:
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    state = {True: "online", False: "not_online", None: "checking"}[online]
    rows = [("model", dongle.model or "—"), ("name", dongle.name), ("address", dongle.ip)]
    details = "".join(
        f"<dt>{text[key]}</dt><dd>{html.escape(value)}</dd>" for key, value in rows
    )
    if dongle.brand.manage:
        path = html.escape(dongle.brand.manage)
        actions = (
            f'<a class="button" id="m{dongle.id}" href="{path}" data-ha="{path}"'
            f' target="_top">{text["manage"]}</a>'
            f'<a class="button" id="v{dongle.id}" href="http://{dongle.ip}/"'
            f' target="_blank" rel="noopener noreferrer">{text["visit"]}</a>'
            f"<small>{text['manage_note']} {text['visit']}: {text['visit_note']}</small>"
        )
    else:
        actions = (
            f'<a class="button" id="o{dongle.id}"'
            f' href="{ingress_path}/d/{dongle.id}/">{text["open"]}</a>'
        )
    title = html.escape(f"{dongle.brand.name} {dongle.model or dongle.name}")
    return (
        f'<article class="card"><h2>{title}</h2>'
        f'<p class="state {state}">{text[state]}</p><dl>{details}</dl>{actions}</article>'
    )


def cards(
    lang: str, ingress_path: str, dongles: list[tuple[Dongle, bool | None]]
) -> str:
    """The changing part of the list: (dongle, reachable or not checked yet)."""
    if dongles:
        return "".join(_card(lang, ingress_path, d, online) for d, online in dongles)
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    return (
        f"<h2>{text['searching']}</h2><p>{text['searching_text']}</p>"
        f"<ul><li>{text['check_power']}</li><li>{text['check_network']}</li></ul>"
    )


def list_page(
    lang: str, ingress_path: str, dongles: list[tuple[Dongle, bool | None]]
) -> str:
    """Home page, always shown first."""
    body = (
        f"<style>{CARD_STYLE}body{{margin-top:2rem}}</style>"
        f'<div id="list">{cards(lang, ingress_path, dongles)}</div>'
        + LIST_SCRIPT % json.dumps(f"{ingress_path}/list")
    )
    return _document(lang, TEXTS[lang]["list"], body)


FRAME_STYLE = """:root{color-scheme:light dark}*{box-sizing:border-box}
html,body{margin:0;height:100%}body{display:flex;flex-direction:column;
height:100dvh;font:1rem/1.4 system-ui,sans-serif}header{display:flex;flex:none;
align-items:center;gap:.75rem;padding:0 .5rem;border-bottom:1px solid #8886}
button{font:inherit;font-weight:600;min-height:44px;padding:0 .75rem;border:0;
border-radius:.5rem;background:none;color:inherit;cursor:pointer;flex:none}
button:hover{background:#8883}:focus-visible{outline:3px solid #1a9bb5;
outline-offset:-3px}header span{overflow:hidden;text-overflow:ellipsis;
white-space:nowrap;opacity:.8}#note{flex:none;margin:0;padding:.6rem 1rem;
background:#ffe2a8;color:#3d2a00}iframe{flex:1;min-height:0;width:100%;border:0}"""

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
        json.dumps(value)
        for value in (
            f"{ingress_path}/", base, TEXTS[lang]["stay"], TEXTS[lang]["no_answer"]
        )
    )
    return (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(name) or text['console']}</title>"
        f"<style>{FRAME_STYLE}</style></head><body>"
        f'<header><button type="button">← {text["back"]}</button>'
        f'<span>{html.escape(name)}</span></header><p id="note" role="alert" hidden></p>'
        f'<iframe src="{base}/console" title="{text["console"]}"'
        ' allow="clipboard-write; fullscreen"></iframe>'
        f"{script}</body></html>"
    )
