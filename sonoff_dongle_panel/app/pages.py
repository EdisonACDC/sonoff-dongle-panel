"""The app's own pages, in Italian, English and German."""

import html
import itertools
import json
from pathlib import Path
from urllib.parse import quote

import donation
from discovery import Dongle

TEXTS = {
    "it": {
        "auto_unsupported": "Quando la riconosce, la console si apre da sola.",
        "unknown_note": "Trovata, ma la sua console non è ancora supportata. L'app ricontrolla da sola.",
        "copy_details": "Copia i dettagli tecnici",
        "details_copied": "Dettagli copiati. L'app non li invia a nessuno.",
        "light_red": "Rete Zigbee: c'è un problema", "light_yellow": "Rete Zigbee: da controllare",
        "light_green": "Rete Zigbee: tutto bene", "light_grey": "Rete Zigbee: dati insufficienti",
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
        "donate": "Donazione consigliata",
        "donate_text": "Se Remote Dongle Mirror ti è utile, ti consiglio di sostenere il progetto"
        " con una donazione di 5 €, che spegne questo messaggio.",
        "price": "{n} €",
        "gift": "Donazione di {price}",
        "first": "La prima volta si aggiungono {price} per Remote Dongle Mirror.",
        "unlock": "Sblocca con una donazione",
        "pick": "Scegli e dona",
        "pick_text": "Una donazione di {price} per ogni componente. Le console funzionano sempre.",
        "m_message": "Messaggio della donazione spento",
        "m_message_text": "Compreso in ogni codice.",
        "m_radio": "Analisi radio",
        "m_radio_text": "Cerca cosa può disturbare la rete Zigbee.",
        "m_router": "Remote Router Mirror",
        "m_router_text": "La pagina del modem in Home Assistant. Provata dal vero solo su FRITZ!Box 7590 AX.",
        "active": "Attivo",
        "total": "Totale",
        "amount": "Su Ko-fi scrivi {total} e incolla questa riga nel messaggio. Rendi privato il messaggio.",
        "line_label": "Riga da incollare su Ko-fi",
        "line_copy": "Copia la riga",
        "line_copied": "Riga copiata.",
        "line_manual": "Copia non riuscita. La riga è selezionata: copiala a mano.",
        "choose_one": "Scegli almeno un componente.",
        "replaces": "Il nuovo codice contiene anche i componenti già attivi e sostituisce quello di adesso.",
        "key_less": "Questo codice comprende meno componenti di quello già attivo. Ho tenuto quello attivo.",
        "donate_button": "Fai una donazione",
        "donated": "Ho già donato",
        "gift_page": "Donazione e codice",
        "later": "Più tardi",
        "close": "Chiudi",
        "step1": "Hai già pagato senza incollare la riga? Invia l'email.",
        "step1_text": "Oggetto e testo sono già pronti: aggiungi il tuo nome e l'email usata su Ko-fi, poi premi Invia. L'app non invia niente da sola.",
        "mail_gmail": "Gmail",
        "mail_open": "Altra app di posta",
        "mail_copy": "Copia il testo",
        "mail_help": "Gmail si apre nel browser: è pensato per il computer. Non si apre niente? Copia il testo e incollalo in una nuova email.",
        "mail_copied": "Testo copiato: indirizzo, oggetto e messaggio.",
        "mail_manual": "Copia non riuscita. Il testo è selezionato: copialo a mano.",
        "mail_to": "A",
        "mail_subject_label": "Oggetto",
        "mail_subject": "Remote Dongle Mirror: donazione {code}",
        "mail_body": "Codice istanza: {code}\n{parts}\nTotale: {total}\nIl mio nome: \nEmail usata su Ko-fi: ",
        "wait_offer": "Quando apri Ko-fi o prepari l'email, il messaggio della donazione resta spento per 3 giorni, una volta sola, mentre aspetti il codice.",
        "waiting": "Il messaggio della donazione è spento per 3 giorni, mentre aspetti il codice.",
        "step2": "Incolla il codice ricevuto",
        "key_label": "Incolla tutto il codice, da DP2 fino alla fine.",
        "activate": "Attiva",
        "key_offline": "Il codice si controlla nell'app, senza inviare dati.",
        "key_invalid": "Codice non valido. Copialo tutto, da DP2 fino alla fine.",
        "key_other": "Questo codice è per un altro Home Assistant. Chiedi il tuo con il passo 2.",
        "key_revoked": "Questo codice è stato annullato. Se pensi sia un errore, scrivimi.",
        "key_test": "Questo codice era di prova. Chiedi quello nuovo con il passo 1.",
        "key_unavailable": "Questa versione non può verificare i codici. Aggiorna l'app.",
        "thanks": "Grazie! Il messaggio della donazione è spento.",
        "instance": "Codice istanza: {code}",
        "unsaved": "L'app non riesce a salvare i suoi dati, quindi il messaggio della donazione non compare. Prova a riavviarla.",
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
        "auto_unsupported": "When it is recognised, the console opens by itself.",
        "unknown_note": "Found, but its console is not supported yet. The app checks again by itself.",
        "copy_details": "Copy the technical details",
        "details_copied": "Details copied. The app does not send them to anyone.",
        "light_red": "Zigbee network: there is a problem", "light_yellow": "Zigbee network: to check",
        "light_green": "Zigbee network: all well", "light_grey": "Zigbee network: not enough data",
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
        "donate": "Recommended donation",
        "donate_text": "If Remote Dongle Mirror is useful to you, I recommend supporting the project"
        " with a donation of €5, which turns this message off.",
        "price": "€{n}",
        "gift": "Donation of {price}",
        "first": "The first time, {price} is added for Remote Dongle Mirror.",
        "unlock": "Unlock with a donation",
        "pick": "Choose and donate",
        "pick_text": "A donation of {price} for each component. The consoles always work.",
        "m_message": "Donation message turned off",
        "m_message_text": "Included in every code.",
        "m_radio": "Radio analysis",
        "m_radio_text": "Looks for what may disturb the Zigbee network.",
        "m_router": "Remote Router Mirror",
        "m_router_text": "The modem's page in Home Assistant. Tried on real hardware only with FRITZ!Box 7590 AX.",
        "active": "Active",
        "total": "Total",
        "amount": "On Ko-fi enter {total} and paste this line into the message. Make the message private.",
        "line_label": "Line to paste on Ko-fi",
        "line_copy": "Copy the line",
        "line_copied": "Line copied.",
        "line_manual": "Could not copy. The line is selected: copy it by hand.",
        "choose_one": "Choose at least one component.",
        "replaces": "The new code also contains the components already active and replaces the current one.",
        "key_less": "This code includes fewer components than the active one. I kept the active one.",
        "donate_button": "Make a donation",
        "donated": "I already donated",
        "gift_page": "Donation and code",
        "later": "Later",
        "close": "Close",
        "step1": "Already paid without pasting the line? Send the e-mail.",
        "step1_text": "Subject and text are ready: add your name and the e-mail used on Ko-fi, then press Send. The app sends nothing by itself.",
        "mail_gmail": "Gmail",
        "mail_open": "Another mail app",
        "mail_copy": "Copy the text",
        "mail_help": "Gmail opens in the browser: it is meant for computers. Nothing opens? Copy the text and paste it into a new e-mail.",
        "mail_copied": "Text copied: address, subject and message.",
        "mail_manual": "Could not copy. The text is selected: copy it by hand.",
        "mail_to": "To",
        "mail_subject_label": "Subject",
        "mail_subject": "Remote Dongle Mirror: donation {code}",
        "mail_body": "Instance code: {code}\n{parts}\nTotal: {total}\nMy name: \nE-mail used on Ko-fi: ",
        "wait_offer": "When you open Ko-fi or prepare the e-mail, the donation message stays off for 3 days, only once, while you wait for the code.",
        "waiting": "The donation message is off for 3 days, while you wait for the code.",
        "step2": "Paste the code you received",
        "key_label": "Paste the whole code, from DP2 to the end.",
        "activate": "Activate",
        "key_offline": "The code is checked inside the app, without sending data.",
        "key_invalid": "The code is not valid. Copy all of it, from DP2 to the end.",
        "key_other": "This code is for another Home Assistant. Ask for yours with step 2.",
        "key_revoked": "This code has been revoked. If you think it is a mistake, write to me.",
        "key_test": "This was only a test code. Ask for the new one with step 1.",
        "key_unavailable": "This version cannot check codes. Update the app.",
        "thanks": "Thank you! The donation message is off.",
        "instance": "Instance code: {code}",
        "unsaved": "The app cannot save its data, so the donation message does not appear. Try restarting it.",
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
        "auto_unsupported": "Sobald sie erkannt wird, öffnet sich die Konsole von selbst.",
        "unknown_note": "Gefunden, aber die Konsole wird noch nicht unterstützt. Die App prüft es von selbst erneut.",
        "copy_details": "Technische Details kopieren",
        "details_copied": "Details kopiert. Die App sendet sie an niemanden.",
        "light_red": "Zigbee-Netz: es gibt ein Problem", "light_yellow": "Zigbee-Netz: zu prüfen",
        "light_green": "Zigbee-Netz: alles in Ordnung", "light_grey": "Zigbee-Netz: zu wenig Daten",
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
        "donate": "Empfohlene Spende",
        "donate_text": "Wenn Remote Dongle Mirror dir nützt, empfehle ich dir, das Projekt mit einer"
        " Spende von 5 € zu unterstützen. Sie schaltet diesen Hinweis aus.",
        "price": "{n} €",
        "gift": "Spende von {price}",
        "first": "Beim ersten Mal kommen {price} für Remote Dongle Mirror dazu.",
        "unlock": "Mit einer Spende freischalten",
        "pick": "Auswählen und spenden",
        "pick_text": "Eine Spende von {price} für jede Komponente. Die Konsolen funktionieren immer.",
        "m_message": "Spendenhinweis ausgeschaltet",
        "m_message_text": "In jedem Code enthalten.",
        "m_radio": "Funkanalyse",
        "m_radio_text": "Sucht, was das Zigbee-Netz stören kann.",
        "m_router": "Remote Router Mirror",
        "m_router_text": "Die Seite des Modems in Home Assistant. Wirklich getestet nur mit der FRITZ!Box 7590 AX.",
        "active": "Aktiv",
        "total": "Summe",
        "amount": "Gib bei Ko-fi {total} ein und füge diese Zeile in die Nachricht ein. Stelle die Nachricht auf privat.",
        "line_label": "Zeile für Ko-fi",
        "line_copy": "Zeile kopieren",
        "line_copied": "Zeile kopiert.",
        "line_manual": "Kopieren fehlgeschlagen. Die Zeile ist markiert: Kopiere sie von Hand.",
        "choose_one": "Wähle mindestens eine Komponente.",
        "replaces": "Der neue Code enthält auch die schon aktiven Komponenten und ersetzt den jetzigen.",
        "key_less": "Dieser Code enthält weniger Komponenten als der aktive. Ich habe den aktiven behalten.",
        "donate_button": "Jetzt spenden",
        "donated": "Ich habe schon gespendet",
        "gift_page": "Spende und Code",
        "later": "Später",
        "close": "Schließen",
        "step1": "Schon bezahlt, ohne die Zeile einzufügen? Sende die E-Mail.",
        "step1_text": "Betreff und Text sind fertig: Ergänze deinen Namen und die bei Ko-fi verwendete E-Mail-Adresse und tippe auf Senden. Die App sendet nichts von selbst.",
        "mail_gmail": "Gmail",
        "mail_open": "Andere Mail-App",
        "mail_copy": "Text kopieren",
        "mail_help": "Gmail öffnet sich im Browser: Das ist für Computer gedacht. Es öffnet sich nichts? Kopiere den Text und füge ihn in eine neue E-Mail ein.",
        "mail_copied": "Text kopiert: Adresse, Betreff und Nachricht.",
        "mail_manual": "Kopieren fehlgeschlagen. Der Text ist markiert: Kopiere ihn von Hand.",
        "mail_to": "An",
        "mail_subject_label": "Betreff",
        "mail_subject": "Remote Dongle Mirror: Spende {code}",
        "mail_body": "Instanzcode: {code}\n{parts}\nSumme: {total}\nMein Name: \nE-Mail bei Ko-fi: ",
        "wait_offer": "Wenn du Ko-fi öffnest oder die E-Mail vorbereitest, bleibt der Spendenhinweis einmalig 3 Tage aus, während du auf den Code wartest.",
        "waiting": "Der Spendenhinweis ist 3 Tage aus, während du auf den Code wartest.",
        "step2": "Erhaltenen Code einfügen",
        "key_label": "Füge den ganzen Code ein, von DP2 bis zum Ende.",
        "activate": "Aktivieren",
        "key_offline": "Der Code wird in der App geprüft, ohne Daten zu senden.",
        "key_invalid": "Der Code ist ungültig. Kopiere ihn ganz, von DP2 bis zum Ende.",
        "key_other": "Dieser Code gehört zu einem anderen Home Assistant. Fordere deinen mit Schritt 2 an.",
        "key_revoked": "Dieser Code wurde widerrufen. Falls das ein Irrtum ist, schreib mir.",
        "key_test": "Dieser Code war nur ein Testcode. Fordere den neuen mit Schritt 1 an.",
        "key_unavailable": "Diese Version kann keine Codes prüfen. Aktualisiere die App.",
        "thanks": "Danke! Der Spendenhinweis ist aus.",
        "instance": "Instanzcode: {code}",
        "unsaved": "Die App kann ihre Daten nicht speichern, deshalb erscheint der Spendenhinweis nicht. Starte sie neu.",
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
KOFI = "https://ko-fi.com/edisonacdc"
EMAIL = "edisonacdc88@gmail.com"  # where to ask for the key that turns the message off


def _read(name: str) -> str:
    return (UI / name).read_text("utf-8").strip()


# The look comes from the design model; everything is inlined, nothing is external.
STYLE = _read("model.css") + "\n" + _read("extra.css")
DRAWINGS = _read("drawings.svg") + "\n" + _read("mesh.svg")
PICTURES = {brand: _read(f"{brand}.svg") for brand in ("sonoff", "smlight")}
LIST_SCRIPT = _read("list.js")
POPUP_SCRIPT = _read("popup.js")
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


def _reopen(status_url: str) -> str:
    """Open the console as soon as the dongle is ready."""
    return (
        f"<script>const u={script_json(status_url)};setInterval(async()=>{{try{{"
        "const r=await fetch(u,{cache:'no-store'});"
        "if(r.ok&&(await r.json()).ready)location.reload()}catch{}},5000)</script>"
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
    if status_url and kind == "unsupported":
        body += f'<p class="note">{text["auto_unsupported"]}</p>' + _reopen(status_url)
    elif status_url:
        checks = "".join(
            f"<li>{text[key]}</li>" for key in ("check_power", "check_network", "check_wait")
        )
        body += (
            f"<div><strong>{text['checks']}</strong><ul>{checks}</ul></div>"
            f'<p class="note">{text["auto"]}</p><div class="act">'
            '<button class="btn" type="button" onclick="location.reload()">'
            f"{text['retry']}</button></div>{_reopen(status_url)}"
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
    lights: dict[str, str] | None = None,
    analysis: bool = True,
) -> list[dict]:
    """Data for list.js: (dongle, reachable or not checked yet) and colour of its network.

    analysis: whether the colour leads to the radio analysis, or to how to unlock it.
    """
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
                "light": (lights or {}).get(dongle.id, ""),
                "radio": f"{ingress_path}/radio" if analysis else unlock_url(ingress_path, "radio"),
                "photo": f"{ingress_path}/images/{photo}" if photo else "",
                "open": "" if dongle.details else f"{ingress_path}/d/{dongle.id}/",
                "manage": dongle.brand.manage,
                "details": dongle.details,
            }
        )
    return items


def popup(lang: str, ingress_path: str) -> str:
    """The message about donations: hidden, popup.js decides when to show it."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    settings = script_json(
        {
            "status": f"{ingress_path}/donation/status",
            "page": f"{ingress_path}/donation?inside",
            "every": donation.EVERY_SECONDS,
        }
    )
    return f"""<dialog id="popup" class="card" aria-labelledby="popup-title">
<div id="popup-ask"><h2 id="popup-title">{text["donate"]}</h2><p>{text["donate_text"]}</p>
<div class="act"><button class="btn" type="button" id="popup-donate">{text["donate_button"]}</button>
<button class="btn alt" type="button" id="popup-done">{text["donated"]}</button>
<button class="btn alt" type="button" data-close autofocus>{text["later"]}</button></div></div>
<div id="popup-page" hidden><button class="btn alt" type="button" data-close>{text["close"]}</button></div>
</dialog><script>const POPUP={settings};
{POPUP_SCRIPT}</script>"""


def euros(lang: str, amount: int) -> str:
    return TEXTS[lang]["price"].replace("{n}", str(amount))


def unlock_url(ingress_path: str, module: str) -> str:
    """The donation page with this component already chosen."""
    return f"{ingress_path}/donation?add={module}"


def locked_part(lang: str, ingress_path: str, module: str, donated: bool) -> tuple[str, str]:
    """What a box says without the donation, and its button. donated: the message is already off."""
    text = {key: html.escape(value.replace("{price}", euros(lang, donation.EUROS)))
            for key, value in TEXTS[lang].items() if key in ("gift", "first", "unlock")}
    return (f'<p>🔒 <b>{text["gift"]}</b><span data-first{" hidden" if donated else ""}>. {text["first"]}</span></p>',
            f'<a class="btn" href="{html.escape(unlock_url(ingress_path, module))}">{text["unlock"]}</a>')


def donation_mail(lang: str, code: str, modules=(), total: int = donation.EUROS) -> tuple[str, str, str]:
    """The e-mail that asks for the key: as a link, for Gmail in the browser, and as text.

    In it: the instance code, all the components the new key must have and what is donated now. The line of
    the components is the same in every language, because a program reads it. The user sends it: the app never does.
    """
    text = TEXTS[lang]
    subject = text["mail_subject"].replace("{code}", code)
    parts = "Componenti: " + (", ".join(m for m in donation.MODULES if m in modules) or "messaggio")
    body = text["mail_body"].replace("{code}", code).replace("{parts}", parts).replace("{total}", euros(lang, total))
    # RFC 6068: spaces as %20, new lines as %0D%0A. Gmail reads them the same way.
    address = quote(EMAIL, safe="@")
    subject_part = quote(subject, safe="")
    body_part = quote(body.replace("\n", "\r\n"), safe="")
    link = f"mailto:{address}?subject={subject_part}&body={body_part}"
    gmail = (
        f"https://mail.google.com/mail/?view=cm&fs=1&to={address}"
        f"&su={subject_part}&body={body_part}"
    )
    plain = f"{text['mail_to']}: {EMAIL}\n{text['mail_subject_label']}: {subject}\n\n{body}"
    return link, gmail, plain


def donation_line(code: str, modules=()) -> str:
    """What to paste into the message on Ko-fi: only what is paid now. A program reads it: the same in every language."""
    return f"{code} " + (", ".join(m for m in donation.MODULES if m in modules) or "messaggio")


DONATION_SCRIPT = """<script>const url=%s,errors=%s,copyTexts=%s,lineTexts=%s,mails=%s,note=document.getElementById("error");
// The e-mail and the total of what is ticked: all the possible ones are already in the page.
function pick(){const chosen=[...document.querySelectorAll("[data-module]:checked")].map(b=>b.value).join(",");
const mail=mails[chosen];if(!mail)return;
for(const id of ["total","enter"])document.getElementById(id).textContent=mail.total;
document.getElementById("line").value=mail.line||"";document.getElementById("paste").hidden=!mail.line;
document.getElementById("line-copied").textContent="";
for(const [id,address] of [["kofi",mail.kofi],["gmail",mail.gmail],["write",mail.link]]){
const button=document.getElementById(id);if(address){button.href=address;button.removeAttribute("aria-disabled")}
else{button.removeAttribute("href");button.setAttribute("aria-disabled","true")}}
document.getElementById("mail").value=mail.plain;document.getElementById("copy").disabled=!mail.link;
document.getElementById("none").hidden=Boolean(mail.link);
document.getElementById("mail").hidden=true;document.getElementById("copied").textContent=""}
document.getElementById("parts")?.addEventListener("change",pick);
if(document.getElementById("parts"))pick();
let busy=false;const send=(path,body)=>fetch(url+path,{method:"POST",cache:"no-store",body,keepalive:true,
headers:{"X-Panel-Donation":"1","Content-Type":"text/plain;charset=utf-8"}});
function say(error){note.textContent=errors[error]||errors.no_answer;note.hidden=false}
document.getElementById("form")?.addEventListener("submit",async event=>{event.preventDefault();
if(busy)return;busy=true;note.hidden=true;try{const r=await send("",document.getElementById("key").value);
const error=r.status===413?"invalid":r.ok?(await r.json()).error:"no_answer";
if(!error){parent.panelRefresh?.();return location.reload()}say(error)}catch{say("no_answer")}finally{busy=false}});
// Donating or asking for the key gives some days of silence, once: while it is still offered.
async function wait(){if(document.getElementById("offer").hidden)return;try{const r=await send("/wait","");if(!r.ok||!(await r.json()).waiting)return;
document.getElementById("offer").hidden=true;document.getElementById("waiting").hidden=false}catch{}}
for(const id of ["kofi","gmail","write","copy"])document.getElementById(id)?.addEventListener("click",event=>{
if(event.currentTarget.getAttribute("aria-disabled")!=="true")wait()});
// The old way first: it also works without https and inside the phone app.
async function copy(field,said,texts,button,after){
const select=()=>{field.hidden=false;field.focus();field.select();field.setSelectionRange(0,field.value.length)};
let done=false;said.textContent="";select();
try{done=document.execCommand("copy")}catch{}
if(!done)try{await navigator.clipboard.writeText(field.value);done=true}catch{}
if(done){after?.();button.focus({preventScroll:true})}else select();
said.textContent=texts[done?0:1]}
const mail=document.getElementById("mail"),line=document.getElementById("line");
document.getElementById("copy")?.addEventListener("click",event=>
copy(mail,document.getElementById("copied"),copyTexts,event.currentTarget,()=>{mail.hidden=true}));
// Ko-fi opens in any case: it is a link, and the line stays on the page.
for(const id of ["kofi","copy-line"])document.getElementById(id)?.addEventListener("click",event=>{
if(line.value)copy(line,document.getElementById("line-copied"),lineTexts,event.currentTarget)})</script>"""


def donation_page(
    lang: str, ingress_path: str, keeper: donation.Keeper, inside: bool = False, chosen=()
) -> str:
    """The components, what they need and what is already active; then the e-mail and the key.

    chosen: the components asked by the box with a lock.
    """
    price = euros(lang, donation.EUROS)
    text = {key: html.escape(value.replace("{price}", price)) for key, value in TEXTS[lang].items()}
    outside = 'target="_blank" rel="noopener noreferrer"'
    hidden = {True: "", False: " hidden"}
    missing = [m for m in donation.MODULES if not keeper.has(m)]
    body, mails = "", {}
    if keeper.key:
        body = (
            f'<p class="card thanks">{text["thanks"]}</p>'
            f'<p class="note">{text["instance"].replace("{code}", html.escape(keeper.code))}</p>'
        )
    if keeper.key and not missing:
        body += '<ul class="card parts">' + "".join(
            f'<li class="piece"><span aria-hidden="true">✓</span><span>{text["m_" + m]}</span><b>{text["active"]}</b></li>'
            for m in ("message", *donation.MODULES)) + "</ul>"
    elif not keeper.reliable:
        # The code could change: a key asked for now could stop working.
        body += f'<p class="warn">{text["unsaved"]}</p>'
    else:
        has = [m for m in donation.MODULES if m not in missing]
        for count in range(len(missing) + 1):
            for some in itertools.combinations(missing, count):
                total = donation.EUROS * (len(some) + (not keeper.key))
                link, gmail, plain = donation_mail(lang, keeper.code, (*has, *some), total)
                mails[",".join(some)] = {"total": euros(lang, total), "plain": plain,
                                         **({"link": link, "gmail": gmail, "kofi": KOFI,
                                             "line": donation_line(keeper.code, some)} if total else {})}
        now = mails[",".join(m for m in missing if m in chosen)]

        def piece(module: str) -> str:
            active = keeper.key is not None if module == "message" else module not in missing
            state = " checked" * (active or module == "message" or module in chosen)
            state += " disabled" if active or module == "message" else " data-module"
            return (
                f'<label class="piece"><input type="checkbox" value="{module}" autocomplete="off"{state}>'
                f'<span>{text["m_" + module]}<small>{text[f"m_{module}_text"]}</small></span>'
                f'<b>{"✓ " + text["active"] if active else html.escape(price)}</b></label>'
            )

        def link_to(address: str) -> str:
            return f'href="{html.escape(now[address])}"' if address in now else 'aria-disabled="true"'

        off = " disabled" if "link" not in now else ""
        error = text["key_" + keeper.problem] if keeper.problem else ""
        body += (
            f'<ol class="steps"><li class="card"><h2>{text["pick"]}</h2><p>{text["pick_text"]}</p>'
            f'<div class="parts" id="parts">{"".join(map(piece, ("message", *donation.MODULES)))}</div>'
            f'<p role="status">{text["total"]}: <b id="total">{html.escape(now["total"])}</b></p>'
            f'<p id="none" class="note"{hidden[bool(off)]}>{text["choose_one"]}</p>'
            f'<div id="paste" class="paste"{hidden[not off]}>'
            f'<p>{text["amount"].replace("{total}", f"""<b id="enter">{html.escape(now["total"])}</b>""")}</p>'
            f'<input id="line" readonly aria-label="{text["line_label"]}" autocomplete="off"'
            f' value="{html.escape(now.get("line", ""))}">'
            f'<button class="btn alt" type="button" id="copy-line">{text["line_copy"]}</button>'
            '<p id="line-copied" class="note" role="status"></p></div>'
            f'<div class="act"><a class="btn" id="kofi" {link_to("kofi")} {outside}>{text["donate_button"]}</a></div>'
            f'<p id="offer" class="note"{hidden[keeper.can_wait]}>{text["wait_offer"]}</p>'
            f'<p id="waiting" role="status"{hidden[keeper.waiting and not keeper.key]}>{text["waiting"]}</p>'
            + (f'<p class="note">{text["replaces"]}</p>' if keeper.key else "") +
            f'</li><li class="card"><h2>{text["step1"]}</h2>'
            f'<p>{text["step1_text"]}</p>'
            # New windows: the phone apps hand them over to the system, also from Ingress.
            f'<div class="act"><a class="btn" id="gmail" {link_to("gmail")} {outside}>'
            f'{text["mail_gmail"]}</a>'
            f'<a class="btn alt" id="write" {link_to("link")} {outside}>'
            f'{text["mail_open"]}</a>'
            f'<button class="btn alt" type="button" id="copy"{off}>{text["mail_copy"]}</button></div>'
            f'<textarea id="mail" rows="9" readonly hidden aria-label="{text["mail_copy"]}">'
            f'{html.escape(now["plain"])}</textarea><p id="copied" class="note" role="status"></p>'
            f'<p class="note">{text["mail_help"]}</p>'
            '</li>'
            f'<li class="card"><h2>{text["step2"]}</h2>'
            f'<form id="form"><label for="key">{text["key_label"]}</label>'
            '<textarea id="key" rows="4" maxlength="4096" required spellcheck="false"'
            ' autocomplete="off" autocapitalize="off" placeholder="DP2."'
            ' aria-describedby="error"></textarea>'
            f'<p id="error" class="warn" role="alert"{hidden[bool(error)]}>{error}</p>'
            f'<button class="btn" type="submit">{text["activate"]}</button>'
            f'<p class="note">{text["key_offline"]}</p></form></li></ol>'
        )
    if not inside:
        body += (
            f'<div class="act"><a class="btn alt" href="{html.escape(ingress_path)}/">'
            f'← {text["back"]}</a></div>'
        )
    errors = {k: TEXTS[lang]["key_" + k] for k in ("invalid", "revoked", "unavailable", "other", "less", "test")}
    errors["no_answer"] = TEXTS[lang]["no_answer"]
    script = DONATION_SCRIPT % (
        script_json(f"{ingress_path}/donation"), script_json(errors),
        script_json([TEXTS[lang]["mail_copied"], TEXTS[lang]["mail_manual"]]),
        script_json([TEXTS[lang]["line_copied"], TEXTS[lang]["line_manual"]]), script_json(mails),
    )
    return _document(
        lang,
        TEXTS[lang]["gift_page"],
        f'<main class="one donation"><h1>{text["gift_page"]}</h1>{body}</main>{script}',
    )


def list_page(
    lang: str, ingress_path: str, items: list[dict], donated: bool = False, boxes: str = ""
) -> str:
    """Home page, always shown first. list.js fills and updates it.

    boxes: under the dongles, see radio_page.box and router_page.box.
    """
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
<a class="net" data-part="net"><span class="light" data-part="light"></span></a>
<p class="note" data-part="note"></p>
<div class="act"><a class="btn" data-part="open">{text["open"]}</a>
<a class="btn alt" data-part="manage" target="_top">{text["manage"]}</a>
<button class="btn alt" type="button" data-part="copy" hidden>{text["copy_details"]}</button></div>
<textarea class="details" data-part="details" rows="9" readonly hidden aria-label="{text["copy_details"]}"></textarea>
<p class="note" data-part="copied" role="status"></p>
</div></li></template>
<main><header><h1>{NAME}</h1><p>{text["tagline"]}</p></header>
<section class="card donate" id="donate"{" hidden" if donated else ""}><div><h2>{text["donate"]}</h2>
<p>{text["donate_text"]}</p></div><div class="act"><a class="btn" href="{ingress_path}/donation">{text["donate_button"]}</a>
<a class="btn alt" href="{ingress_path}/donation">{text["donated"]}</a></div></section>
<div class="found"><div><h2>{text["list"]}</h2><p id="count" role="status"></p></div></div>
<ul class="list" id="list"></ul>
<section class="card sonoff" id="searching" hidden>
<div class="pic" aria-hidden="true">{PICTURES["sonoff"]}</div>
<div class="body"><h2>{text["searching"]}</h2><p class="note">{text["searching_text"]}</p>
<ul class="note"><li>{text["check_power"]}</li><li>{text["check_network"]}</li></ul></div></section>
{boxes}
<footer><span>{text["remote"]} {text["unofficial"]}</span>
<a id="donated" href="{ingress_path}/donation"{"" if donated else " hidden"}>{text["donated"]}</a></footer></main>
<script>const DATA={script_json({"items": items, "donated": donated})},TEXT={script_json(TEXTS[lang])},
LIST_URL={script_json(ingress_path + "/list")};
{LIST_SCRIPT}</script>{popup(lang, ingress_path)}"""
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
        f' allow="clipboard-write; fullscreen"></iframe>{script}{popup(lang, ingress_path)}'
    )
    return _document(lang, name or TEXTS[lang]["console"], body, "framed")
