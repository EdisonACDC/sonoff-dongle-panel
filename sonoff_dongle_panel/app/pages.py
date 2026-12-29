"""The app's own pages, in Italian, English and German."""

import html
import json

TEXTS = {
    "it": {
        "searching": "Sto cercando l'antenna",
        "searching_text": "Nessuna antenna SONOFF trovata finora.",
        "offline": "L'antenna non risponde",
        "offline_text": "Potrebbe essere spenta o in riavvio.",
        "unsupported": "Console non riconosciuta",
        "unsupported_text": "L'antenna risponde, ma la sua console è diversa da quella"
        " prevista. Aprila direttamente dalla rete di casa.",
        "choose": "Quale antenna vuoi aprire?",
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
        "checks": "Cosa controllare",
        "check_power": "L'antenna è accesa?",
        "check_network": "È collegata alla stessa rete di Home Assistant?",
        "check_wait": "Se si sta riavviando, attendi un minuto.",
        "auto": "La console si apre da sola appena l'antenna risponde.",
        "retry": "Riprova",
        "online": "raggiungibile",
        "not_online": "non risponde",
    },
    "en": {
        "searching": "Looking for the dongle",
        "searching_text": "No SONOFF dongle found yet.",
        "offline": "The dongle is not responding",
        "offline_text": "It may be powered off or restarting.",
        "unsupported": "Console not recognised",
        "unsupported_text": "The dongle responds, but its console differs from the"
        " expected one. Open it directly from your home network.",
        "choose": "Which dongle do you want to open?",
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
        "checks": "What to check",
        "check_power": "Is the dongle powered on?",
        "check_network": "Is it on the same network as Home Assistant?",
        "check_wait": "If it is restarting, wait a minute.",
        "auto": "The console opens by itself as soon as the dongle responds.",
        "retry": "Retry",
        "online": "reachable",
        "not_online": "not responding",
    },
    "de": {
        "searching": "Der Dongle wird gesucht",
        "searching_text": "Bisher wurde kein SONOFF-Dongle gefunden.",
        "offline": "Der Dongle antwortet nicht",
        "offline_text": "Er ist möglicherweise ausgeschaltet oder startet neu.",
        "unsupported": "Konsole nicht erkannt",
        "unsupported_text": "Der Dongle antwortet, aber seine Konsole weicht von der"
        " erwarteten ab. Öffne sie direkt im Heimnetz.",
        "choose": "Welchen Dongle möchtest du öffnen?",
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
        "checks": "Was du prüfen kannst",
        "check_power": "Ist der Dongle eingeschaltet?",
        "check_network": "Ist er im selben Netzwerk wie Home Assistant?",
        "check_wait": "Falls er neu startet, warte eine Minute.",
        "auto": "Die Konsole öffnet sich von selbst, sobald der Dongle antwortet.",
        "retry": "Erneut versuchen",
        "online": "erreichbar",
        "not_online": "antwortet nicht",
    },
}

STYLE = """:root{color-scheme:light dark}*{box-sizing:border-box}
body{font:1rem/1.5 system-ui,sans-serif;max-width:34rem;margin:12vh auto 2rem;
padding:0 1.25rem}h1{font-size:1.4rem;text-wrap:balance}h2{font-size:1rem;
margin:1.75rem 0 .25rem}ul{margin:0;padding-left:1.25rem}
button,.button,.dongle{font:inherit;border:1px solid #8888;border-radius:.6rem;
background:#8881;color:inherit;cursor:pointer}button,.button{display:inline-block;
text-decoration:none;margin-top:1.5rem;
padding:.65rem 1.4rem}.dongle{display:flex;flex-wrap:wrap;gap:.25rem 1rem;
justify-content:space-between;padding:.9rem 1.1rem;margin:.75rem 0;
text-decoration:none}button:hover,.button:hover,.dongle:hover{background:#8883}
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


def choice_page(lang: str, ingress_path: str, dongles: list[tuple[str, str, bool]]) -> str:
    """Page to choose among (id, name, reachable)."""
    text = TEXTS[lang]
    rows = "".join(
        f'<a class="dongle" href="{ingress_path}/d/{dongle_id}/">'
        f"<strong>{html.escape(name)}</strong>"
        f"<span>{html.escape(text['online' if online else 'not_online'])}</span></a>"
        for dongle_id, name, online in dongles
    )
    return _document(lang, text["choose"], f"<nav>{rows}</nav>")
