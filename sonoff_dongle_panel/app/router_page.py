"""Remote Router Mirror: its box under the dongles and the page that explains it, in three languages."""

import html

import pages
import supervisor

NAME = "Remote Router Mirror"
TEXTS = {
    "it": {
        "unlock": "Sblocca con una donazione",
        "unlocked": "È sbloccata.",
        "e_gone": "L'app non è più installata.",
        "locked": "Si sblocca con una donazione",
        "what": "La pagina del tuo modem o router dentro Home Assistant, anche da remoto.",
        "point_safe": "In un browser isolato, che raggiunge solo il modem.",
        "point_phone": "Dal computer e dal telefono, solo per gli amministratori.",
        "point_forget": "Password e cronologia cancellate a ogni chiusura.",
        "tried": "Sperimentale. Modem provato dal vero: solo FRITZ!Box 7590 AX.",
        "pc": "Esempio su computer", "phone": "Esempio su telefono",
        "donate": "Fai una donazione", "donated": "Ho già donato",
        "same": "Il codice che ricevi sblocca l'app e spegne anche il messaggio delle donazioni.",
        "install": "Installa Remote Router Mirror",
        "size": "È un'app separata. Scarica circa 200 MB, ne occupa circa 730 e ci mette qualche minuto.",
        "before": "Prima di installare",
        "risk": "Una modifica sbagliata nel modem può togliere internet e l'accesso da remoto.",
        "offline": "Senza internet non funziona da remoto: se la linea di casa è caduta, da fuori non puoi ripararla.",
        "off": "Non parte mai da sola all'avvio di Home Assistant.",
        "yes": "Ho capito, installa", "no": "Annulla",
        "installing": "Scarico e preparo l'app. Di solito bastano pochi minuti. Puoi chiudere questa pagina.",
        "starting": "Avvio l'app...", "elapsed": "Tempo passato: {0}",
        "stopped": "È installata ma spenta.", "start": "Avvia e apri",
        "ready": "È accesa e pronta.", "open": "Apri il modem",
        "unknown": "Home Assistant non risponde. Riprova tra poco.",
        "e_space": "Spazio insufficiente: servono almeno 2,5 GB disponibili. Libera spazio e riprova.",
        "e_network": "Home Assistant non raggiunge internet. Controlla la connessione e riprova.",
        "e_store": "Il negozio delle app non trova ancora Remote Router Mirror. Aprilo, premi ⋮ e Controlla aggiornamenti, poi riprova.",
        "e_image": "Lo spazio e internet vanno bene, ma l'immagine dell'app non è accessibile su GitHub. Non dipende da te: riprova più tardi o scrivimi.",
        "e_unsupported": "L'app non è adatta a questo dispositivo o a questa versione di Home Assistant.",
        "e_updating": "Il Supervisor va aggiornato, oppure si sta aggiornando. Riprova più tardi.",
        "e_refused": "Home Assistant non permette l'installazione da qui. Riavvia Remote Dongle Mirror e riprova.",
        "e_no_answer": "Home Assistant non risponde. Riprova tra poco.",
        "e_start": "L'app è installata ma non si è avviata. Riprova, oppure guarda il suo registro.",
        "e_failed": "Installazione non riuscita. Controlla internet e spazio, poi riprova. I dettagli sono nel registro del Supervisor.",
    },
    "en": {
        "unlock": "Unlock with a donation",
        "unlocked": "It is unlocked.",
        "e_gone": "The app is no longer installed.",
        "locked": "Unlocks with a donation",
        "what": "Your modem or router's page inside Home Assistant, also remotely.",
        "point_safe": "In an isolated browser, that only reaches the modem.",
        "point_phone": "On a computer and on a phone, only for administrators.",
        "point_forget": "Passwords and history deleted every time it closes.",
        "tried": "Experimental. Modem tried on real hardware: only FRITZ!Box 7590 AX.",
        "pc": "Example on a computer", "phone": "Example on a phone",
        "donate": "Make a donation", "donated": "I already donated",
        "same": "The code you receive unlocks the app and also turns off the message about donations.",
        "install": "Install Remote Router Mirror",
        "size": "It is a separate app. It downloads about 200 MB, takes about 730 and needs a few minutes.",
        "before": "Before installing",
        "risk": "A wrong change in the modem can take away your internet and your remote access.",
        "offline": "Without internet it does not work remotely: if your home line is down, you cannot repair it from outside.",
        "off": "It never starts by itself when Home Assistant starts.",
        "yes": "I understand, install", "no": "Cancel",
        "installing": "Downloading and preparing the app. It usually takes a few minutes. You can close this page.",
        "starting": "Starting the app...", "elapsed": "Time passed: {0}",
        "stopped": "It is installed but off.", "start": "Start and open",
        "ready": "It is on and ready.", "open": "Open the modem",
        "unknown": "Home Assistant does not answer. Try again soon.",
        "e_space": "Not enough space: at least 2.5 GB must be available. Make room and try again.",
        "e_network": "Home Assistant cannot reach the internet. Check the connection and try again.",
        "e_store": "The app store does not find Remote Router Mirror yet. Open it, press ⋮ and Check for updates, then try again.",
        "e_image": "Space and internet are fine, but the app's image is not accessible on GitHub. It is not your fault: try later or write to me.",
        "e_unsupported": "The app does not suit this device or this version of Home Assistant.",
        "e_updating": "The Supervisor must be updated, or is updating now. Try again later.",
        "e_refused": "Home Assistant does not allow installing from here. Restart Remote Dongle Mirror and try again.",
        "e_no_answer": "Home Assistant does not answer. Try again soon.",
        "e_start": "The app is installed but did not start. Try again, or look at its log.",
        "e_failed": "The installation did not work. Check internet and space, then try again. Details are in the log of the Supervisor.",
    },
    "de": {
        "unlock": "Mit einer Spende freischalten",
        "unlocked": "Sie ist freigeschaltet.",
        "e_gone": "Die App ist nicht mehr installiert.",
        "locked": "Wird mit einer Spende freigeschaltet",
        "what": "Die Seite deines Modems oder Routers in Home Assistant, auch aus der Ferne.",
        "point_safe": "In einem isolierten Browser, der nur das Modem erreicht.",
        "point_phone": "Am Computer und auf dem Handy, nur für Administratoren.",
        "point_forget": "Passwörter und Verlauf werden bei jedem Schließen gelöscht.",
        "tried": "Experimentell. Wirklich getestetes Modem: nur FRITZ!Box 7590 AX.",
        "pc": "Beispiel am Computer", "phone": "Beispiel auf dem Handy",
        "donate": "Jetzt spenden", "donated": "Ich habe schon gespendet",
        "same": "Der Code, den du erhältst, schaltet die App frei und auch die Spendennachricht ab.",
        "install": "Remote Router Mirror installieren",
        "size": "Es ist eine eigene App. Sie lädt etwa 200 MB, belegt etwa 730 und braucht einige Minuten.",
        "before": "Vor der Installation",
        "risk": "Eine falsche Änderung im Modem kann das Internet und den Fernzugriff trennen.",
        "offline": "Ohne Internet funktioniert es nicht aus der Ferne: Ist der Anschluss zu Hause ausgefallen, kannst du ihn nicht von außen reparieren.",
        "off": "Sie startet nie von selbst mit Home Assistant.",
        "yes": "Verstanden, installieren", "no": "Abbrechen",
        "installing": "Die App wird geladen und vorbereitet. Meist dauert es einige Minuten. Du kannst diese Seite schließen.",
        "starting": "Die App startet...", "elapsed": "Vergangene Zeit: {0}",
        "stopped": "Sie ist installiert, aber aus.", "start": "Starten und öffnen",
        "ready": "Sie läuft und ist bereit.", "open": "Modem öffnen",
        "unknown": "Home Assistant antwortet nicht. Versuche es gleich noch einmal.",
        "e_space": "Zu wenig Platz: Mindestens 2,5 GB müssen verfügbar sein. Schaffe Platz und versuche es erneut.",
        "e_network": "Home Assistant erreicht das Internet nicht. Prüfe die Verbindung und versuche es erneut.",
        "e_store": "Der App-Store findet Remote Router Mirror noch nicht. Öffne ihn, drücke ⋮ und Nach Updates suchen, dann versuche es erneut.",
        "e_image": "Platz und Internet sind in Ordnung, aber das Image der App ist auf GitHub nicht zugänglich. Es liegt nicht an dir: Versuche es später oder schreib mir.",
        "e_unsupported": "Die App passt nicht zu diesem Gerät oder dieser Version von Home Assistant.",
        "e_updating": "Der Supervisor muss aktualisiert werden oder wird gerade aktualisiert. Versuche es später.",
        "e_refused": "Home Assistant erlaubt die Installation von hier nicht. Starte Remote Dongle Mirror neu und versuche es erneut.",
        "e_no_answer": "Home Assistant antwortet nicht. Versuche es gleich noch einmal.",
        "e_start": "Die App ist installiert, aber nicht gestartet. Versuche es erneut oder sieh in ihr Protokoll.",
        "e_failed": "Die Installation hat nicht geklappt. Prüfe Internet und Platz, dann versuche es erneut. Details stehen im Protokoll des Supervisors.",
    },
}
SCRIPT = pages._read("router.js")
ICON = pages._read("router.svg")


def box(lang: str, ingress_path: str, state: dict) -> str:
    """Under the dongles. All the states are in it: router.js shows the right one and keeps it updated."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}

    def part(name: str, inside: str) -> str:
        return f'<div class="part" data-part="{name}"{"" if state["state"] == name else " hidden"}>{inside}</div>'

    def button(name: str, more: str = "") -> str:
        return f'<div class="act"><button class="btn{more}" type="button" data-do="{name}">{text[name]}</button></div>'

    parts = (
        part("locked", f'<p>🔒 {text["locked"]}</p><div class="act"><a class="btn" href="{html.escape(ingress_path)}/router">'
                       f'{text["unlock"]}</a></div>')
        + part("missing", f'<p>{text["unlocked"]} {text["size"]}</p>{button("install")}')
        + part("installing", f'<p role="status">{text["installing"]}</p><progress></progress><p data-time></p>')
        + part("starting", f'<p role="status">{text["starting"]}</p><progress></progress>')
        + part("stopped", f'<p>{text["stopped"]}</p>{button("start")}')
        + part("ready", f'<p>{text["ready"]}</p>{button("open")}')
        + part("unknown", f'<p role="status">{text["unknown"]}</p>'))
    warnings = "".join(f"<li>{text[w]}</li>" for w in ("risk", "offline", "off", "tried"))
    data = {"base": ingress_path + "/router", "now": state, "app": "/app/" + supervisor.ROUTER,
            "text": {k: v for k, v in TEXTS[lang].items() if k.startswith("e_") or k == "elapsed"}}
    return f"""<section class="card" id="router" aria-labelledby="router-name"><div class="icon" aria-hidden="true">{ICON}</div>
<div class="about"><h2 id="router-name">{NAME}</h2><p>{text["what"]}</p></div><div class="now">
<p class="warn" data-error role="alert" hidden></p>{parts}</div></section>
<dialog id="router-ask" class="card" aria-labelledby="router-before"><h2 id="router-before">⚠ {text["before"]}</h2>
<ul>{warnings}</ul><div class="act"><button class="btn" type="button" data-do="yes">{text["yes"]}</button>
<button class="btn alt" type="button" data-do="no" autofocus>{text["no"]}</button></div></dialog>
<script>const ROUTER={pages.script_json(data)};
{SCRIPT}</script>"""


def page(lang: str, ingress_path: str) -> str:
    """What the app does and how to unlock it."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    base = html.escape(ingress_path)
    points = "".join(f"<li>{text['point_' + p]}</li>" for p in ("safe", "phone", "forget"))
    pictures = "".join(f'<img src="{base}/images/router-{lang}-{kind}.webp" alt="{text[kind]}">'
                       for kind in ("pc", "phone"))
    body = (f'<h1>🔒 {NAME}</h1><p><b>{text["locked"]}</b></p><p>{text["what"]}</p><ul>{points}</ul>'
            f'<p class="note">{text["tried"]}</p><div class="examples">{pictures}</div>'
            f'<p>⚠ {text["risk"]} {text["offline"]}</p><p class="note">{text["size"]}</p>'
            f'<div class="act"><a class="btn" href="{pages.KOFI}" target="_blank" rel="noopener noreferrer">'
            f'{text["donate"]}</a><a class="btn alt" href="{base}/donation">{text["donated"]}</a></div>'
            f'<p class="note">{text["same"]}</p><div class="act"><a class="btn alt" href="{base}/">'
            f'← {html.escape(pages.TEXTS[lang]["back"])}</a></div>')
    return pages._document(lang, NAME, f'<main class="one router"><section class="card"><div class="body">{body}'
                                       "</div></section></main>")
