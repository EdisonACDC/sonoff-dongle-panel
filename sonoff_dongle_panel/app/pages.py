"""The app's own pages, in Italian, English and German."""

import html
import json
from pathlib import Path
from urllib.parse import quote

import licensing
from discovery import Dongle

TEXTS = {
    "it": {
        "plan_code": "Codice di questo Home Assistant: {code}",
        "code_unsaved": "Per ora non acquistare: l'app non riesce a salvare i dati della licenza. Riavviala o scrivimi. Intanto le console si aprono.",
        "step1": "Acquista la licenza",
        "step1_text": "Prezzo libero, da 5 euro. Si paga una volta sola.",
        "step2": "Prepara l'email",
        "step2_text": "Oggetto e testo sono già pronti: aggiungi il tuo nome e premi Invia. L'app non invia nulla da sola.",
        "mail_open": "Apri l'email",
        "mail_gmail": "Apri con Gmail",
        "mail_copy": "Copia il testo",
        "mail_help": "Gmail si apre nel browser: è pensato per il computer. Non si apre? Copia il testo e incollalo in una nuova email.",
        "mail_copied": "Testo copiato: indirizzo, oggetto e messaggio.",
        "mail_manual": "Copia non riuscita. Il testo è selezionato: copialo a mano.",
        "mail_wait": "La chiave arriva per email, di solito entro 24 ore.",
        "mail_to": "A",
        "mail_subject_label": "Oggetto",
        "mail_subject": "Remote Dongle Mirror: richiesta licenza {code}",
        "mail_body": "Codice: {code}\nIl mio nome: \nEmail usata su Ko-fi (se diversa): ",
        "step3": "Inserisci la chiave",
        "license_other": "Questa chiave è per un altro Home Assistant. Chiedi la tua al passo 2.",
        "license_label": "Incolla qui tutta la chiave, da DP2 fino alla fine.",
        "license_invalid": "Chiave non valida. Copiala tutta, da DP2 fino alla fine.",
        "license": "Licenza",
        "plan_licensed": "Licenza attiva",
        "plan_licensed_text": "Licenza di {name}, rilasciata il {date}.",
        "plan_trial": "Prova in corso",
        "plan_trial_text": "Restano {n} giorni su {total}.",
        "plan_trial_last": "Ultimo giorno: la prova finisce entro 24 ore.",
        "plan_grace": "Prova finita",
        "plan_grace_text": "Sblocco attivo: restano {n} giorni.",
        "plan_grace_last": "Ultimo giorno: lo sblocco finisce entro 24 ore.",
        "plan_ended": "Prova finita",
        "plan_ended_text": "Per aprire la console serve una licenza.",
        "plan_ended_open": "I {total} giorni di prova sono passati.",
        "plan_preview": "Versione di prova: per ora non si blocca niente.",
        "plan_button": "Ottieni la licenza",
        "plan_button_licensed": "Vedi licenza",
        "license_safe": "Antenna e rete Zigbee funzionano sempre, anche senza licenza.",
        "license_buy": "Acquista su Ko-fi",
        "license_paid": "Usa l'app per altri 3 giorni",
        "license_paid_text": "Hai già pagato? Continua mentre aspetti la chiave. Vale una volta sola e non invia dati a nessuno.",
        "license_save": "Attiva licenza",
        "license_offline": "Il controllo avviene nell'app, senza inviare dati.",
        "license_help": "Serve aiuto? Scrivimi su Ko-fi",
        "license_thanks": "Grazie! Puoi usare tutte le console.",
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
        "tagline": "La console della tua antenna in Home Assistant, a casa e da remoto",
        "remote": "Da fuori casa serve un accesso remoto a Home Assistant, per esempio Nabu Casa.",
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
        "plan_code": "Code of this Home Assistant: {code}",
        "code_unsaved": "Do not buy for now: the app cannot save the license data. Restart it or write to me. Meanwhile the consoles open.",
        "step1": "Buy the license",
        "step1_text": "Pay what you want, from 5 euros. You pay only once.",
        "step2": "Prepare the e-mail",
        "step2_text": "Subject and text are ready: add your name and press Send. The app sends nothing by itself.",
        "mail_open": "Open the e-mail",
        "mail_gmail": "Open with Gmail",
        "mail_copy": "Copy the text",
        "mail_help": "Gmail opens in the browser: it is meant for computers. Does it not open? Copy the text and paste it into a new e-mail.",
        "mail_copied": "Text copied: address, subject and message.",
        "mail_manual": "Could not copy. The text is selected: copy it by hand.",
        "mail_wait": "The key arrives by e-mail, usually within 24 hours.",
        "mail_to": "To",
        "mail_subject_label": "Subject",
        "mail_subject": "Remote Dongle Mirror: license request {code}",
        "mail_body": "Code: {code}\nMy name: \nE-mail used on Ko-fi (if different): ",
        "step3": "Enter the key",
        "license_other": "This key is for another Home Assistant. Ask for yours in step 2.",
        "license_label": "Paste the whole key here, from DP2 to the end.",
        "license_invalid": "Key not valid. Copy all of it, from DP2 to the end.",
        "license": "License",
        "plan_licensed": "License active",
        "plan_licensed_text": "License of {name}, issued on {date}.",
        "plan_trial": "Trial in progress",
        "plan_trial_text": "{n} days left out of {total}.",
        "plan_trial_last": "Last day: the trial ends within 24 hours.",
        "plan_grace": "Trial ended",
        "plan_grace_text": "Unlocked: {n} days left.",
        "plan_grace_last": "Last day: the unlock ends within 24 hours.",
        "plan_ended": "Trial ended",
        "plan_ended_text": "A license is needed to open the console.",
        "plan_ended_open": "The {total} trial days have passed.",
        "plan_preview": "Trial version: nothing is locked for now.",
        "plan_button": "Get the license",
        "plan_button_licensed": "View license",
        "license_safe": "The dongle and the Zigbee network always work, even without a license.",
        "license_buy": "Buy on Ko-fi",
        "license_paid": "Use the app for 3 more days",
        "license_paid_text": "Already paid? Carry on while you wait for the key. It works only once and sends no data to anyone.",
        "license_save": "Activate license",
        "license_offline": "The check is done inside the app, without sending any data.",
        "license_help": "Need help? Write to me on Ko-fi",
        "license_thanks": "Thank you! You can use all the consoles.",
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
        "tagline": "Your dongle's console in Home Assistant, at home and remotely",
        "remote": "Away from home you need remote access to Home Assistant, for example Nabu Casa.",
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
        "plan_code": "Code dieses Home Assistant: {code}",
        "code_unsaved": "Kaufe vorerst nicht: Die App kann die Lizenzdaten nicht speichern. Starte sie neu oder schreib mir. Die Konsolen öffnen sich trotzdem.",
        "step1": "Lizenz kaufen",
        "step1_text": "Freier Preis, ab 5 Euro. Du zahlst nur einmal.",
        "step2": "E-Mail vorbereiten",
        "step2_text": "Betreff und Text sind fertig: Ergänze deinen Namen und tippe auf Senden. Die App sendet nichts von selbst.",
        "mail_open": "E-Mail öffnen",
        "mail_gmail": "Mit Gmail öffnen",
        "mail_copy": "Text kopieren",
        "mail_help": "Gmail öffnet sich im Browser: Das ist für Computer gedacht. Sie öffnet sich nicht? Kopiere den Text und füge ihn in eine neue E-Mail ein.",
        "mail_copied": "Text kopiert: Adresse, Betreff und Nachricht.",
        "mail_manual": "Kopieren fehlgeschlagen. Der Text ist markiert: Kopiere ihn von Hand.",
        "mail_wait": "Der Schlüssel kommt per E-Mail, normalerweise innerhalb von 24 Stunden.",
        "mail_to": "An",
        "mail_subject_label": "Betreff",
        "mail_subject": "Remote Dongle Mirror: Lizenzanfrage {code}",
        "mail_body": "Code: {code}\nMein Name: \nE-Mail bei Ko-fi (falls abweichend): ",
        "step3": "Schlüssel eingeben",
        "license_other": "Dieser Schlüssel ist für ein anderes Home Assistant. Fordere deinen in Schritt 2 an.",
        "license_label": "Füge hier den ganzen Schlüssel ein, von DP2 bis zum Ende.",
        "license_invalid": "Schlüssel ungültig. Kopiere ihn vollständig, von DP2 bis zum Ende.",
        "license": "Lizenz",
        "plan_licensed": "Lizenz aktiv",
        "plan_licensed_text": "Lizenz von {name}, ausgestellt am {date}.",
        "plan_trial": "Testphase läuft",
        "plan_trial_text": "Noch {n} von {total} Tagen.",
        "plan_trial_last": "Letzter Tag: Die Testphase endet innerhalb von 24 Stunden.",
        "plan_grace": "Testphase beendet",
        "plan_grace_text": "Freigeschaltet: noch {n} Tage.",
        "plan_grace_last": "Letzter Tag: Die Freischaltung endet innerhalb von 24 Stunden.",
        "plan_ended": "Testphase beendet",
        "plan_ended_text": "Zum Öffnen der Konsole ist eine Lizenz nötig.",
        "plan_ended_open": "Die {total} Testtage sind vorbei.",
        "plan_preview": "Testversion: Vorerst wird nichts gesperrt.",
        "plan_button": "Lizenz holen",
        "plan_button_licensed": "Lizenz ansehen",
        "license_safe": "Der Dongle und das Zigbee-Netzwerk funktionieren immer, auch ohne Lizenz.",
        "license_buy": "Auf Ko-fi kaufen",
        "license_paid": "App weitere 3 Tage nutzen",
        "license_paid_text": "Schon bezahlt? Mach weiter, während du auf den Schlüssel wartest. Das geht nur einmal und sendet keine Daten.",
        "license_save": "Lizenz aktivieren",
        "license_offline": "Die Prüfung erfolgt in der App, ohne Daten zu senden.",
        "license_help": "Brauchst du Hilfe? Schreib mir auf Ko-fi",
        "license_thanks": "Danke! Du kannst alle Konsolen nutzen.",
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
        "tagline": "Die Konsole deines Dongles in Home Assistant, zu Hause und unterwegs",
        "remote": "Unterwegs brauchst du einen Fernzugriff auf Home Assistant, zum Beispiel Nabu Casa.",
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
NAME = "Remote Dongle Mirror"  # the same in every language
KOFI = "https://ko-fi.com/edisonacdc"  # also where to buy a licence, for now
LICENSE_EMAIL = "edisonacdc88@gmail.com"  # where customers ask for their key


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
        f"<title>{html.escape(title if title == NAME else f'{title} - {NAME}')}</title><style>{STYLE}</style></head>"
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


DATES = {"it": "%d/%m/%Y", "en": "%Y-%m-%d", "de": "%d.%m.%Y"}


def license_plan(lang: str, status: licensing.Status) -> dict:
    """What the licence box shows. Everything is plain text; list.js updates it."""
    text, kind = TEXTS[lang], status.kind
    key = f"plan_{kind}_text"
    if kind in ("trial", "grace") and status.days == 1:
        key = f"plan_{kind}_last"
    elif kind == "ended" and not licensing.ENFORCED:
        key = "plan_ended_open"
    line = text[key].replace("{n}", str(status.days))
    line = line.replace("{total}", str(licensing.TRIAL_DAYS))
    if kind == "licensed":
        # The name comes last: whatever it contains is not replaced again.
        line = line.replace("{date}", status.issued.strftime(DATES[lang]))
        line = line.replace("{name}", status.name)
    return {
        "kind": kind,
        "badge": {"licensed": "✓", "ended": "!"}.get(kind, str(status.days)),
        "title": text[f"plan_{kind}"],
        "text": line,
        "note": "" if licensing.ENFORCED or kind == "licensed" else text["plan_preview"],
        "button": text["plan_button_licensed" if kind == "licensed" else "plan_button"],
        # Only the trial has a bar: days left, out of ten.
        "left": status.days if kind == "trial" else 0,
    }


def license_box(plan: dict, url: str = "") -> str:
    """The only box about the licence, the same in the list and in its page."""
    text = {key: html.escape(str(value)) for key, value in plan.items()}
    total = licensing.TRIAL_DAYS
    hidden = {True: "", False: " hidden"}
    button = f'<a class="btn" data-plan="button" href="{html.escape(url)}">{text["button"]}</a>'
    return (
        f'<section class="card plan {text["kind"]}" id="plan">'
        f'<span class="badge" data-plan="badge" aria-hidden="true">{text["badge"]}</span>'
        f'<div class="about"><h2 data-plan="title">{text["title"]}</h2>'
        f'<p data-plan="text">{text["text"]}</p>'
        f'<div class="days" data-plan="bar" aria-hidden="true"{hidden[bool(plan["left"])]}>'
        f'<i style="width:{plan["left"] * 100 // total}%"></i></div>'
        f'<p class="note" data-plan="note"{hidden[bool(plan["note"])]}>{text["note"]}</p></div>'
        f'{button if url else ""}</section>'
    )


def license_mail(lang: str, code: str) -> tuple[str, str, str]:
    """The e-mail that asks for a key: as a link, for Gmail in the browser, and as text.

    The code is the only data in it. The customer sends it: the app never does.
    """
    text = TEXTS[lang]
    subject = text["mail_subject"].replace("{code}", code)
    body = text["mail_body"].replace("{code}", code)
    # RFC 6068: spaces as %20, new lines as %0D%0A. Gmail reads them the same way.
    address = quote(LICENSE_EMAIL, safe="@")
    subject_part = quote(subject, safe="")
    body_part = quote(body.replace("\n", "\r\n"), safe="")
    link = f"mailto:{address}?subject={subject_part}&body={body_part}"
    gmail = (
        f"https://mail.google.com/mail/?view=cm&fs=1&to={address}"
        f"&su={subject_part}&body={body_part}"
    )
    plain = (
        f"{text['mail_to']}: {LICENSE_EMAIL}\n{text['mail_subject_label']}: {subject}\n\n{body}"
    )
    return link, gmail, plain


LICENSE_SCRIPT = """<script>const url=%s,errors=%s,copyTexts=%s,note=document.getElementById("error");
let busy=false;async function send(path,body){if(busy)return;busy=true;note.hidden=true;try{
const r=await fetch(url+path,{method:"POST",cache:"no-store",body,
headers:{"X-Panel-License":"1","Content-Type":"text/plain;charset=utf-8"}});
const error=r.status===413?"invalid":r.ok?(await r.json()).error:"no_answer";
if(!error)return location.reload();say(error)}catch{say("no_answer")}finally{busy=false}}
function say(error){note.textContent=errors[error]||errors.no_answer;note.hidden=false}
document.getElementById("form")?.addEventListener("submit",event=>{event.preventDefault();
send("",document.getElementById("key").value)});
document.getElementById("paid")?.addEventListener("click",()=>send("/grace",""));
// The old way first: it also works without https and inside the phone app.
document.getElementById("copy")?.addEventListener("click",async event=>{
const mail=document.getElementById("mail"),said=document.getElementById("copied");
const select=()=>{mail.hidden=false;mail.focus();mail.select();mail.setSelectionRange(0,mail.value.length)};
let done=false;said.textContent="";select();
try{done=document.execCommand("copy")}catch{}
if(!done)try{await navigator.clipboard.writeText(mail.value);done=true}catch{}
if(done){mail.hidden=true;event.target.focus({preventScroll:true})}else select();
said.textContent=copyTexts[done?0:1]})</script>"""


def license_page(
    lang: str, ingress_path: str, keeper: licensing.Keeper, dongle: Dongle | None
) -> str:
    """Trial, purchase and key. Shown instead of a console once the trial has ended."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    status = keeper.status
    outside = 'target="_blank" rel="noopener noreferrer"'
    box = license_box(license_plan(lang, status))
    steps = ""
    if status.kind == "licensed":
        body = (
            f"<p>{text['license_thanks']}</p>"
            f'<p class="note">{text["plan_code"].replace("{code}", html.escape(keeper.code))}</p>'
        )
    else:
        body = f'<p class="note">{text["license_safe"]}</p>'
        more = ""
        if keeper.grace_available:
            more = (
                f'<p class="note">{text["license_paid_text"]}</p>'
                '<button class="btn alt" type="button" id="paid">'
                f'{text["license_paid"]}</button>'
            )
        link, gmail, plain = license_mail(lang, keeper.code)
        warning = text["license_" + keeper.problem] if keeper.problem else ""
        steps = (
            f'<ol class="steps"><li class="card"><h2>{text["step1"]}</h2>'
            f'<p>{text["step1_text"]}</p>'
            f'<a class="btn" href="{KOFI}" {outside}>{text["license_buy"]}</a></li>'
            f'<li class="card"><h2>{text["step2"]}</h2><p>{text["step2_text"]}</p>'
            # A new window: the phone apps hand it over to the system, also from Ingress.
            f'<div class="act"><a class="btn" id="write" href="{html.escape(link)}" {outside}>'
            f'{text["mail_open"]}</a>'
            f'<a class="btn alt" id="gmail" href="{html.escape(gmail)}" {outside}>'
            f'{text["mail_gmail"]}</a>'
            f'<button class="btn alt" type="button" id="copy">{text["mail_copy"]}</button></div>'
            f'<p class="note">{text["mail_help"]}</p>'
            f'<textarea id="mail" rows="7" readonly hidden aria-label="{text["mail_copy"]}">'
            f'{html.escape(plain)}</textarea><p id="copied" class="note" role="status"></p>'
            f'<p>{text["mail_wait"]}</p>{more}</li>'
            f'<li class="card"><h2>{text["step3"]}</h2>'
            f'<form id="form"><label for="key">{text["license_label"]}</label>'
            '<textarea id="key" rows="4" maxlength="4096" required spellcheck="false"'
            ' autocomplete="off" autocapitalize="off" placeholder="DP2."'
            ' aria-describedby="error"></textarea>'
            f'<p id="error" class="warn" role="alert"{"" if warning else " hidden"}>{warning}</p>'
            f'<button class="btn" type="submit">{text["license_save"]}</button>'
            f'<p class="note">{text["license_offline"]}</p></form></li></ol>'
        )
        if not keeper.reliable:
            # The code could change: a licence bought now could stop working.
            steps = f'<p class="warn">{text["code_unsaved"]}</p>'
        steps += f'<p class="help"><a href="{KOFI}" {outside}>{text["license_help"]}</a></p>'
    links = f'<a class="btn alt" href="{html.escape(ingress_path)}/">← {text["back"]}</a>'
    if dongle and keeper.allowed:
        url = html.escape(f"{ingress_path}/d/{dongle.id}/")
        links = f'<a class="btn" href="{url}">{text["open"]}</a>{links}'
    elif dongle:
        steps += f'<p class="note">{text["license_visit"]}</p>'
        links += f'<a class="btn alt" href="http://{dongle.ip}/" {outside}>{text["visit"]}</a>'
    errors = {k: TEXTS[lang]["license_" + k] for k in ("invalid", "revoked", "unavailable", "other")}
    errors["no_answer"] = TEXTS[lang]["no_answer"]
    script = LICENSE_SCRIPT % (
        script_json(f"{ingress_path}/license"), script_json(errors),
        script_json([TEXTS[lang]["mail_copied"], TEXTS[lang]["mail_manual"]]),
    )
    return _document(
        lang,
        TEXTS[lang]["license"],
        f'<main class="one license"><h1>{text["license"]}</h1>{box}{body}{steps}'
        f'<div class="act">{links}</div></main>{script}',
    )


def list_page(lang: str, ingress_path: str, items: list[dict], plan: dict) -> str:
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
<main><header><h1>{NAME}</h1><p>{text["tagline"]}</p></header>
{license_box(plan, ingress_path + "/license")}
<div class="found"><h2>{text["list"]}</h2><p id="count" role="status"></p></div>
<ul class="list" id="list"></ul>
<section class="card sonoff" id="searching" hidden>
<div class="pic" aria-hidden="true">{PICTURES["sonoff"]}</div>
<div class="body"><h2>{text["searching"]}</h2><p class="note">{text["searching_text"]}</p>
<ul class="note"><li>{text["check_power"]}</li><li>{text["check_network"]}</li></ul></div></section>
<footer><span>{text["remote"]} {text["unofficial"]}</span><a href="{KOFI}" target="_blank"
 rel="noopener noreferrer">☕ {text["coffee"]}</a></footer></main>
<script>const DATA={script_json({"items": items, "license": plan})},TEXT={script_json(TEXTS[lang])},
TRIAL_DAYS={licensing.TRIAL_DAYS},LIST_URL={script_json(ingress_path + "/list")};
{LIST_SCRIPT}</script>"""
    return _document(lang, NAME, body)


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
