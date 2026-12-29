"""The app's own pages, in Italian, English and German."""

import html
import json
from pathlib import Path

import licensing
from discovery import Dongle

TEXTS = {
    "it": {
        "license": "Licenza",
        "license_of": "Licenza di {name}",
        "trial_days": "Prova: {n} giorni rimasti.",
        "trial_last": "Prova: ultimo giorno.",
        "grace_days": "Sblocco temporaneo: {n} giorni rimasti.",
        "grace_last": "Sblocco temporaneo: ultimo giorno.",
        "ended": "Prova finita",
        "ended_open": "Prova finita. La console si apre lo stesso: la licenza servirà dalla versione 1.0.0.",
        "ended_closed": "Prova finita. Per aprire la console serve una licenza.",
        "license_preview": "In questa versione la console si apre sempre. Il blocco arriverà con la 1.0.0, che darà a tutti 10 nuovi giorni di prova.",
        "license_safe": "L'antenna e la rete Zigbee continuano a funzionare anche senza licenza.",
        "license_price": "Licenza a prezzo libero, da 3 euro",
        "license_buy": "Acquista la licenza",
        "license_wait": "La chiave arriva per email, di solito entro 24 ore.",
        "license_label": "Inserisci licenza",
        "license_save": "Attiva",
        "license_offline": "Il controllo avviene qui, senza inviare dati.",
        "license_paid": "Ho già pagato",
        "license_paid_text": "Sblocca l'app per 3 giorni, una volta sola, mentre aspetti la chiave. Non invia dati a nessuno.",
        "license_help": "Serve aiuto? Scrivimi su Ko-fi",
        "license_thanks": "Grazie! La licenza è attiva.",
        "license_invalid": "Chiave non valida. Copiala tutta, da DP1 fino alla fine.",
        "license_revoked": "Questa licenza è stata annullata. Se pensi sia un errore, scrivimi.",
        "license_unavailable": "Questa versione non può ancora verificare le licenze. Aggiorna l'app.",
        "license_visit": "Per aprire la pagina dell'antenna senza l'app, solo da casa:",
        "manage_note": "Riavvio e aggiornamenti si trovano anche in Home Assistant.",
        "unsupported_smlight": "Versione non supportata",
        "unsupported_smlight_text": "Questa console non è una versione 3.4 riconosciuta,"
        " quindi non viene adattata. Puoi gestire l'antenna in Home Assistant o aprire la sua"
        " pagina, solo da casa o con VPN.",
        "shared": "L'antenna ha già un accesso attivo",
        "shared_text": "L'antenna non distingue gli utenti di Home Assistant e risulta già"
        " aperta con l'accesso di un altro. Per continuare devi chiudere quell'accesso e"
        " inserire la password.",
        "shared_button": "Esci e accedi",
        "device_apps": "Pagina non disponibile qui",
        "device_apps_text": "Le pagine delle app installate sull'antenna non funzionano"
        " attraverso Home Assistant. Apri la pagina dell'antenna da casa.",
        "say_assistant": "Questa funzione (assistente AI o editor avanzato) non è "
        "disponibile qui: caricherebbe codice da internet.",
        "say_blocked": "Una richiesta della console è stata bloccata perché usciva da questa "
        "pagina.",
        "say_maybe": "Nessuna risposta dall'antenna. Il comando potrebbe essere già partito: "
        "controlla prima di ripeterlo.",
        "say_moved": "La console ha cambiato indirizzo. Torna all'elenco e riaprila.",
        "say_offline": "L'antenna non risponde.",
        "say_other_port": "Questa funzione (OTBR) usa un'altra porta dell'antenna e non è "
        "disponibile qui. Aprila da casa.",
        "say_too_large": "Il file supera il limite di 16 MB di Home Assistant.",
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
        "off_note": "Controlla che sia accesa e collegata alla rete. Quando torna, il pulsante"
        " si riattiva da solo.",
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
        "license": "License",
        "license_of": "License of {name}",
        "trial_days": "Trial: {n} days left.",
        "trial_last": "Trial: last day.",
        "grace_days": "Temporary unlock: {n} days left.",
        "grace_last": "Temporary unlock: last day.",
        "ended": "Trial ended",
        "ended_open": "Trial ended. The console still opens: the license will be needed from version 1.0.0.",
        "ended_closed": "Trial ended. A license is needed to open the console.",
        "license_preview": "In this version the console always opens. The lock comes with 1.0.0, which will give everyone 10 new trial days.",
        "license_safe": "The dongle and the Zigbee network keep working without a license too.",
        "license_price": "Pay what you want license, from 3 euros",
        "license_buy": "Buy the license",
        "license_wait": "The key arrives by e-mail, usually within 24 hours.",
        "license_label": "Enter license",
        "license_save": "Activate",
        "license_offline": "The check is done here, without sending any data.",
        "license_paid": "I have already paid",
        "license_paid_text": "Unlocks the app for 3 days, only once, while you wait for the key. It sends no data to anyone.",
        "license_help": "Need help? Write to me on Ko-fi",
        "license_thanks": "Thank you! The license is active.",
        "license_invalid": "Key not valid. Copy all of it, from DP1 to the end.",
        "license_revoked": "This license has been revoked. If you think it is a mistake, write to me.",
        "license_unavailable": "This version cannot verify licenses yet. Update the app.",
        "license_visit": "To open the dongle's page without the app, only from home:",
        "manage_note": "Restart and updates are also in Home Assistant.",
        "unsupported_smlight": "Version not supported",
        "unsupported_smlight_text": "This console is not a recognised 3.4 version, so it is"
        " not adapted. You can manage the dongle in Home Assistant or open its page, only"
        " from home or with a VPN.",
        "shared": "The dongle already has an active login",
        "shared_text": "The dongle cannot tell Home Assistant users apart and is already open"
        " with somebody else's login. To continue, close that login and enter the password.",
        "shared_button": "Log out and log in",
        "device_apps": "Page not available here",
        "device_apps_text": "Pages of apps installed on the dongle do not work through Home"
        " Assistant. Open the dongle's page from home.",
        "say_assistant": "This feature (AI assistant or advanced editor) is not "
        "available here: it would load code from the Internet.",
        "say_blocked": "A request of the console was blocked because it would leave this "
        "page.",
        "say_maybe": "No answer from the dongle. The command may already have been carried "
        "out: check before repeating it.",
        "say_moved": "The console has changed address. Go back to the list and open it again.",
        "say_offline": "The dongle is not responding.",
        "say_other_port": "This feature (OTBR) uses another port of the dongle and is not "
        "available here. Open it from home.",
        "say_too_large": "The file exceeds Home Assistant's 16 MB limit.",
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
        "off_note": "Check that it is powered on and connected to the network. When it is back,"
        " the button works again by itself.",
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
        "license": "Lizenz",
        "license_of": "Lizenz von {name}",
        "trial_days": "Testphase: noch {n} Tage.",
        "trial_last": "Testphase: letzter Tag.",
        "grace_days": "Vorübergehend freigeschaltet: noch {n} Tage.",
        "grace_last": "Vorübergehend freigeschaltet: letzter Tag.",
        "ended": "Testphase beendet",
        "ended_open": "Testphase beendet. Die Konsole öffnet sich trotzdem: Die Lizenz ist erst ab Version 1.0.0 nötig.",
        "ended_closed": "Testphase beendet. Zum Öffnen der Konsole ist eine Lizenz nötig.",
        "license_preview": "In dieser Version öffnet sich die Konsole immer. Die Sperre kommt mit 1.0.0, die allen 10 neue Testtage gibt.",
        "license_safe": "Der Dongle und das Zigbee-Netzwerk funktionieren auch ohne Lizenz weiter.",
        "license_price": "Lizenz zum freien Preis, ab 3 Euro",
        "license_buy": "Lizenz kaufen",
        "license_wait": "Der Schlüssel kommt per E-Mail, normalerweise innerhalb von 24 Stunden.",
        "license_label": "Lizenz eingeben",
        "license_save": "Aktivieren",
        "license_offline": "Die Prüfung erfolgt hier, ohne Daten zu senden.",
        "license_paid": "Ich habe bereits bezahlt",
        "license_paid_text": "Schaltet die App einmalig für 3 Tage frei, während du auf den Schlüssel wartest. Sendet keine Daten.",
        "license_help": "Brauchst du Hilfe? Schreib mir auf Ko-fi",
        "license_thanks": "Danke! Die Lizenz ist aktiv.",
        "license_invalid": "Schlüssel ungültig. Kopiere ihn vollständig, von DP1 bis zum Ende.",
        "license_revoked": "Diese Lizenz wurde widerrufen. Falls das ein Irrtum ist, schreib mir.",
        "license_unavailable": "Diese Version kann noch keine Lizenzen prüfen. Aktualisiere die App.",
        "license_visit": "So öffnest du die Seite des Dongles ohne die App, nur zu Hause:",
        "manage_note": "Neustart und Updates findest du auch in Home Assistant.",
        "unsupported_smlight": "Version nicht unterstützt",
        "unsupported_smlight_text": "Diese Konsole ist keine erkannte Version 3.4 und wird"
        " daher nicht angepasst. Du kannst den Dongle in Home Assistant verwalten oder seine"
        " Seite öffnen, nur zu Hause oder per VPN.",
        "shared": "Der Dongle hat bereits eine aktive Anmeldung",
        "shared_text": "Der Dongle unterscheidet die Benutzer von Home Assistant nicht und"
        " ist bereits mit einer anderen Anmeldung geöffnet. Beende sie zuerst und gib dann"
        " das Passwort ein.",
        "shared_button": "Abmelden und anmelden",
        "device_apps": "Seite hier nicht verfügbar",
        "device_apps_text": "Seiten von Apps, die auf dem Dongle installiert sind,"
        " funktionieren nicht über Home Assistant. Öffne die Seite des Dongles zu Hause.",
        "say_assistant": "Diese Funktion (KI-Assistent oder erweiterter Editor) ist hier "
        "nicht verfügbar: Sie würde Code aus dem Internet laden.",
        "say_blocked": "Eine Anfrage der Konsole wurde blockiert, weil sie diese Seite "
        "verlassen hätte.",
        "say_maybe": "Keine Antwort vom Dongle. Der Befehl wurde vielleicht schon "
        "ausgeführt: Prüfe das, bevor du ihn wiederholst.",
        "say_moved": "Die Konsole hat ihre Adresse geändert. Öffne sie erneut über die Liste.",
        "say_offline": "Der Dongle antwortet nicht.",
        "say_other_port": "Diese Funktion (OTBR) nutzt einen anderen Port des Dongles und "
        "ist hier nicht verfügbar. Öffne sie zu Hause.",
        "say_too_large": "Die Datei überschreitet das Limit von 16 MB von Home Assistant.",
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
        "off_note": "Prüfe, ob er eingeschaltet und mit dem Netzwerk verbunden ist. Sobald er"
        " zurück ist, funktioniert die Schaltfläche wieder.",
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
KOFI = "https://ko-fi.com/edisonacdc"  # also where to buy a licence, for now


def _read(name: str) -> str:
    return (UI / name).read_text("utf-8").strip()


# The look comes from the design model; everything is inlined, nothing is external.
STYLE = _read("model.css") + "\n" + _read("extra.css")
DRAWINGS = _read("drawings.svg") + "\n" + _read("mesh.svg")
PICTURES = {brand: _read(f"{brand}.svg") for brand in ("sonoff", "smlight")}
LIST_SCRIPT = _read("list.js")
SMLIGHT_SCRIPT = _read("smlight.js")


def language(accept: str) -> str:
    """Pick the first supported language the browser asks for."""
    for item in accept.lower().split(","):
        code = item.split(";")[0].strip()[:2]
        if code in TEXTS:
            return code
    return "en"


def script_json(value) -> str:
    """JSON that can safely be placed inside a <script> element."""
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")


def _document(lang: str, title: str, body: str, body_class: str = "") -> str:
    return (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(title)}</title><style>{STYLE}</style></head>"
        f'<body class="{body_class}">{DRAWINGS}{body}</body></html>'
    )


def _message(
    lang: str, kind: str, body: str, *, off: bool = False, brand: str = "sonoff"
) -> str:
    """A single card with a drawing, a title and what to do."""
    title = html.escape(TEXTS[lang][kind])
    return _document(
        lang,
        TEXTS[lang][kind],
        f'<main class="one"><section class="card {brand}{" off" if off else ""}">'
        f'<div class="pic" aria-hidden="true">{PICTURES[brand]}</div>'
        f'<div class="body"><h1>{title}</h1>{body}</div></section></main>',
    )


def message_page(
    lang: str,
    kind: str,
    status_url: str = "",
    *,
    brand: str = "sonoff",
    dongle: Dongle | None = None,
) -> str:
    """Page shown instead of the console. With status_url it reopens by itself.

    With a dongle, it offers the other ways to manage it.
    """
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
            f"<script>const u={script_json(status_url)};setInterval(async()=>{{try{{"
            "const r=await fetch(u,{cache:'no-store'});"
            "if(r.ok&&(await r.json()).ready)location.reload()}catch{}},5000)</script>"
        )
    if dongle:
        path = html.escape(dongle.brand.manage)
        body += (
            f'<div class="act"><a class="btn" href="{path}" target="_top"'
            ' onclick="if(parent.panelManage){event.preventDefault();'
            "parent.panelManage(this.getAttribute('href'))}\">"
            f'{text["manage"]}</a><a class="btn alt" href="http://{dongle.ip}/"'
            f' target="_blank" rel="noopener noreferrer">{text["visit"]}</a></div>'
        )
    return _message(lang, kind, body, off=kind != "forbidden", brand=brand)


def action_page(lang: str, kind: str, console_url: str, *, brand: str = "sonoff") -> str:
    """Page with one button that opens the console again, only when pressed."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    # Taking over is refused by the app itself while an update is running.
    query = {"elsewhere": "?take=1", "shared": "?logout=1"}.get(kind, "")
    url = html.escape(console_url + query)
    body = (
        f"<p>{text[kind + '_text']}</p>"
        f'<div class="act"><a class="btn" href="{url}">{text[kind + "_button"]}</a></div>'
    )
    return _message(lang, kind, body, brand=brand)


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
                "open": f"{ingress_path}/d/{dongle.id}/",
                "manage": dongle.brand.manage,
            }
        )
    return items


def license_line(lang: str, status: licensing.Status) -> str:
    """The state of trial and licence, as plain text."""
    text = TEXTS[lang]
    if status.kind == "licensed":
        return text["license_of"].replace("{name}", status.name)
    if status.kind == "ended":
        return text["ended_closed" if licensing.ENFORCED else "ended_open"]
    if status.days == 1:
        return text[status.kind + "_last"]
    return text[status.kind + "_days"].replace("{n}", str(status.days))


LICENSE_SCRIPT = """<script>const url=%s,errors=%s,note=document.getElementById("error");
let busy=false;async function send(path,body){if(busy)return;busy=true;note.hidden=true;try{
const r=await fetch(url+path,{method:"POST",cache:"no-store",body,
headers:{"X-Panel-License":"1","Content-Type":"text/plain;charset=utf-8"}});
const error=r.status===413?"invalid":r.ok?(await r.json()).error:"no_answer";
if(!error)return location.reload();say(error)}catch{say("no_answer")}finally{busy=false}}
function say(error){note.textContent=errors[error]||errors.no_answer;note.hidden=false}
document.getElementById("form")?.addEventListener("submit",event=>{event.preventDefault();
send("",document.getElementById("key").value)});
document.getElementById("paid")?.addEventListener("click",()=>send("/grace",""))</script>"""


def license_page(
    lang: str, ingress_path: str, keeper: licensing.Keeper, dongle: Dongle | None
) -> str:
    """Trial, purchase and key. Shown instead of a console once the trial has ended."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    status = keeper.status
    line = html.escape(license_line(lang, status))
    outside = 'target="_blank" rel="noopener noreferrer"'
    if status.kind == "licensed":
        title, body = line, f"<p>{text['license_thanks']}</p>"
    else:
        ended = status.kind == "ended"
        title = text["ended"] if ended else text["license"]
        body = f"<p>{line.removeprefix(title + '. ')}</p>"
        if not licensing.ENFORCED:
            body += f'<p class="note">{text["license_preview"]}</p>'
        body += (
            f'<p class="note">{text["license_safe"]}</p>'
            f'<h2>{text["license_price"]}</h2>'
            f'<div class="act"><a class="btn" href="{KOFI}" {outside}>'
            f'{text["license_buy"]}</a></div>'
            f'<p>{text["license_wait"]}</p>'
        )
        if ended and keeper.grace_available:
            body += (
                '<div class="act"><button class="btn alt" type="button" id="paid">'
                f'{text["license_paid"]}</button></div>'
                f'<p class="note">{text["license_paid_text"]}</p>'
            )
        warning = text["license_revoked"] if keeper.revoked else ""
        body += (
            f'<form id="form"><label for="key">{text["license_label"]}</label>'
            '<textarea id="key" rows="4" maxlength="4096" required spellcheck="false"'
            ' autocomplete="off" autocapitalize="off" placeholder="DP1."></textarea>'
            f'<p id="error" class="warn" role="alert"{"" if warning else " hidden"}>{warning}</p>'
            f'<div class="act"><button class="btn" type="submit">{text["license_save"]}'
            f'</button></div><p class="note">{text["license_offline"]}</p></form>'
        )
        body += f'<p><a href="{KOFI}" {outside}>{text["license_help"]}</a></p>'
    links = f'<a class="btn alt" href="{html.escape(ingress_path)}/">← {text["back"]}</a>'
    if dongle and keeper.allowed:
        url = html.escape(f"{ingress_path}/d/{dongle.id}/")
        links = f'<a class="btn" href="{url}">{text["open"]}</a>{links}'
    elif dongle:
        body += f'<p class="note">{text["license_visit"]}</p>'
        links += f'<a class="btn alt" href="http://{dongle.ip}/" {outside}>{text["visit"]}</a>'
    body += f'<div class="act">{links}</div>'
    errors = {k: TEXTS[lang]["license_" + k] for k in ("invalid", "revoked", "unavailable")}
    errors["no_answer"] = TEXTS[lang]["no_answer"]
    script = LICENSE_SCRIPT % (
        script_json(f"{ingress_path}/license"), script_json(errors)
    )
    return _document(
        lang,
        TEXTS[lang]["license"],
        '<main class="one"><section class="card license"><div class="body">'
        f"<h1>{title}</h1>{body}</div></section></main>{script}",
    )


def list_page(lang: str, ingress_path: str, items: list[dict], line: str) -> str:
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
<a class="btn alt" data-part="manage" target="_top">{text["manage"]}</a></div>
</div></li></template>
<main><header><h1>{text["list"]}</h1><p id="count" role="status"></p>
<p class="trial"><span id="license"></span> <a href="{html.escape(ingress_path)}/license">{text["license"]}</a></p></header>
<ul class="list" id="list"></ul>
<section class="card sonoff" id="searching" hidden>
<div class="pic" aria-hidden="true">{PICTURES["sonoff"]}</div>
<div class="body"><h2>{text["searching"]}</h2><p class="note">{text["searching_text"]}</p>
<ul class="note"><li>{text["check_power"]}</li><li>{text["check_network"]}</li></ul></div></section>
<footer><span>{text["unofficial"]}</span><a href="{KOFI}" target="_blank"
 rel="noopener noreferrer">☕ {text["coffee"]}</a></footer></main>
<script>const DATA={script_json({"items": items, "license": line})},TEXT={script_json(TEXTS[lang])},
LIST_URL={script_json(ingress_path + "/list")};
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
window.panelSay=say;window.panelManage=path=>window.parent===window?location.assign(path):
window.parent.postMessage({type:"home-assistant/navigate",path},location.origin);
function openAntenna(host){leave(home+"open?host="+encodeURIComponent(host))}
document.querySelector("button").addEventListener("click",()=>leave(home))</script>"""


def frame_page(lang: str, ingress_path: str, dongle_id: str, name: str) -> str:
    """The console in a frame, so that the bar above can never cover it."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    base = f"{ingress_path}/d/{dongle_id}"
    script = FRAME_SCRIPT % tuple(
        script_json(value)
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
