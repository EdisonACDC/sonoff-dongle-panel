"""The page of the radio analysis, in Italian, English and German. radio.js fills it."""

import html

import pages

# {0}, {1}... are filled by radio.js, always as text.
TEXTS = {
    "it": {
        "title": "Analisi radio",
        "intro": "Cerca cosa può disturbare la tua rete Zigbee. Legge soltanto: non ferma Zigbee, non"
        " contatta le antenne e non cambia niente.",
        "start": "Avvia l'analisi", "again": "Ripeti l'analisi",
        "time": "Dura circa un minuto. Se Home Assistant è collegato in Wi-Fi, può rallentare un momento.",
        "step_detect": "Guardo cosa c'è qui", "step_logs": "Leggo gli errori",
        "step_wifi": "Misura Wi-Fi {0} di {1}", "finished": "Ultima analisi: {0}",
        "lost": "L'app non risponde. Riprovo da solo.", "refused": "Accesso riservato agli amministratori.",
        "can": "Cosa posso analizzare qui", "yes": "Disponibile", "no": "Non disponibile",
        "can_antennas": "Antenne di rete", "can_network": "Rete Zigbee",
        "can_channel": "Canale Zigbee", "can_wifi": "Reti Wi-Fi", "can_errors": "Errori Zigbee",
        "can_talk": "Chi trasmette troppo", "can_scan": "Rumore Zigbee e prova delle cause",
        "why_wait": "Sto ancora controllando.", "why_denied": "Home Assistant non ha dato il permesso.",
        "why_no_answer": "Nessuna risposta. Riprova tra poco.",
        "why_no_card": "Home Assistant non ha una scheda Wi-Fi. Puoi scrivere le reti a mano.",
        "why_no_antenna": "Nessuna antenna di rete trovata. Con un'antenna USB il resto funziona.",
        "why_nobody": "Non trovo Zigbee2MQTT o ZHA.",
        "why_no_mqtt": "Home Assistant non ha l'integrazione MQTT e non trovo ZHA.",
        "why_write_channel": "Non riesco a leggerlo: scrivilo tu qui sotto.",
        "why_no_app": "Zigbee2MQTT non è un'app di questo Home Assistant: il suo registro non si può leggere.",
        "why_zha": "ZHA non dice quanti messaggi manda ogni dispositivo.",
        "why_version2": "Richiede una scansione che ferma Zigbee. Non è in questa versione.",
        "why_not_yet": "Avvia l'analisi per leggerli.", "why_format": "Il registro ha un formato che non riconosco.",
        "why_empty": "Il registro è vuoto.", "why_which_log": "Non capisco quale registro è di questa rete.",
        "why_no_network": "Non trovo Zigbee2MQTT o ZHA.", "why_few": "Dati insufficienti per un confronto.",
        "computer": "Sistema: {0}", "used_by": "Usata da {0}", "unused": "Non so chi la usa",
        "chip": "Chip", "firmware": "Firmware", "unknown_value": "non rilevato", "connection": "Antenna",
        "usb": "USB", "network": "di rete", "zigbee_channel": "Canale Zigbee", "system": "Gestita da",
        "experimental": "Sperimentale", "experimental_text": "L'analisi non è ancora stata provata dal vero"
        " con questo chip.", "offline": "Zigbee2MQTT risulta spento: il canale è l'ultimo conosciuto.",
        "choose": "Rete Zigbee", "unnamed": "Rete Zigbee",
        "diagnosis": "Diagnosi", "s_missing": "Mancano i dati. Avvia l'analisi o scrivi canale e reti a mano.",
        "s_partial": "Dati parziali: non basta per una diagnosi.",
        "s_fine": "Nessun problema trovato in questa misura.",
        "s_few": "Pochi errori e canale pulito: niente di preoccupante.", "s_causes": "Possibili cause",
        "level_confirmed": "Confermata", "level_probable": "Probabile", "level_unknown": "Sconosciuta",
        "levels": "\"Confermata\" richiede di misurare il rumore a fonte spenta e accesa, due volte."
        " Questa versione non può farlo.",
        "c_wifi": "Disturbo da una rete Wi-Fi", "c_noise": "Canale radio occupato",
        "c_traffic": "Troppo traffico Zigbee", "c_distance": "Un dispositivo lontano o con problemi",
        "c_antenna": "Posizione o portata dell'antenna", "c_firmware": "Risposte lente: antenna o firmware",
        "p_wifi": "{0} (canale {1}) copre il tuo canale con segnale {2}%.",
        "p_wifi40": "{0} (canale {1}, segnale {2}%) copre il tuo canale solo se usa 40 MHz.",
        "p_access": "Canale trovato occupato {0} volte.", "p_many": "{0} errori su {1} dispositivi.",
        "p_no_harm": "Gli errori non mostrano un danno chiaro.", "p_buffer": "Memoria dell'antenna piena {0} volte.",
        "p_loud": "Trasmettono molto più degli altri: {0}.", "p_lost": "{0} messaggi persi o senza strada.",
        "p_one": "La maggior parte riguarda {0} ({1}).", "p_clean": "Il canale è pulito: segnale Wi-Fi massimo {0}%.",
        "p_timeout": "{0} risposte non arrivate in tempo.",
        "advice": "Consigli, in ordine", "own": "Le modifiche al Wi-Fi valgono solo per le reti tue."
        " L'app non cambia niente da sola.",
        "a_width": "Imposta il Wi-Fi a 2,4 GHz su 20 MHz.", "a_wifi": "Sposta quella rete Wi-Fi sul canale {0}.",
        "a_wifi_any": "Cambia il canale di quella rete Wi-Fi.",
        "a_position": "Allontana l'antenna da router, dischi e porte USB 3. Se è USB usa una prolunga.",
        "a_zigbee": "Solo se non basta: canale Zigbee {0}, più libero in quasi tutte le misure.",
        "a_traffic": "Riduci gli invii di: {0}.", "a_firmware": "Controlla collegamento e firmware dell'antenna.",
        "repair": "Dopo un cambio di canale Zigbee alcuni dispositivi possono richiedere la riassociazione.",
        "n_clean_errors": "I canali sono puliti ma ci sono errori: guarda antenna, distanza, traffico o firmware,"
        " non le interferenze.", "n_strength": "La forza delle reti scritte a mano non è nota: vedi solo le"
        " sovrapposizioni.", "n_26": "Sul canale 26 molti dispositivi trasmettono più debole.",
        "channels": "Canali Zigbee e Wi-Fi", "chart": "Segnale Wi-Fi più forte su ogni canale Zigbee",
        "chart_count": "Reti Wi-Fi su ogni canale Zigbee", "sure": "Con Wi-Fi a 20 MHz",
        "maybe": "In più, se a 40 MHz", "yours": "Il tuo canale", "worst": "Rete più sospetta: {0}, canale {1}, segnale {2}",
        "none_worst": "Nessuna rete forte copre il tuo canale.",
        "width_note": "La scansione non dice la larghezza delle reti, quindi calcolo sia 20 sia 40 MHz.",
        "place": "La misura è fatta dove si trova Home Assistant, non dove si trova l'antenna.",
        "wifi_list": "Reti Wi-Fi a 2,4 GHz", "no_wifi": "Nessuna rete a 2,4 GHz trovata.", "hidden": "Rete nascosta",
        "manual_name": "Rete scritta a mano", "col_network": "Rete", "col_channel": "Canale",
        "col_signal": "Segnale", "col_seen": "Vista", "col_width": "Larghezza", "col_over": "Sul tuo canale",
        "over_yes": "Sì", "over_maybe": "Solo a 40 MHz", "over_no": "No", "unknown_signal": "non nota",
        "manual": "Scrivi a mano", "manual_text": "Servono solo se l'app non li può leggere. Li trovi nella pagina del router.",
        "add": "Aggiungi una rete Wi-Fi", "remove": "Togli", "save": "Usa questi dati",
        "choose_channel": "Scegli", "saved": "Dati aggiornati.", "not_saved": "Non riuscito. Controlla i numeri e riprova.",
        "errors": "Errori Zigbee", "hours": "Errori per ora, ultime 24 ore al massimo",
        "period": "Il registro copre dal {0} al {1}.",
        "short": "Il registro è corto: pochi errori qui non vogliono dire che va tutto bene.",
        "undated": "{0} errori senza data non sono nel grafico.",
        "no_errors": "Nessun errore radio nel periodo.", "zha_hours": "ZHA unisce gli errori ripetuti: manca il"
        " dettaglio per ora.", "low_level": "Zigbee2MQTT scrive solo gli errori gravi: alcuni potrebbero mancare.",
        "total": "Totale", "kind": "Errore", "device": "Dispositivo", "hour": "Ora",
        "k_no_route": "Senza strada", "k_buffer": "Memoria piena", "k_timeout": "Tempo scaduto",
        "k_no_ack": "Non consegnato", "k_channel": "Canale occupato",
        "k_no_route_code": "NWK_NO_ROUTE", "k_buffer_code": "BUFFER_FULL", "k_timeout_code": "timeout",
        "k_no_ack_code": "MAC_NO_ACK", "k_channel_code": "CHANNEL_ACCESS_FAILURE",
        "talk": "Chi trasmette di più", "rate": "Messaggi al minuto", "much": "Troppo rispetto agli altri",
        "typical": "Valore tipico: {0} al minuto.", "from_health": "Dati di Zigbee2MQTT dal suo avvio.",
        "from_log": "Contati nel registro.", "table": "Mostra i numeri",
        "coffee": "Ti è stata utile?", "coffee_button": "Offrimi un caffè",
    },
    "en": {
        "title": "Radio analysis",
        "intro": "Looks for what may disturb your Zigbee network. It only reads: it does not stop Zigbee,"
        " contact the dongles or change anything.",
        "start": "Start the analysis", "again": "Repeat the analysis",
        "time": "It takes about a minute. If Home Assistant uses Wi-Fi, it may slow down for a moment.",
        "step_detect": "Looking at what is here", "step_logs": "Reading the errors",
        "step_wifi": "Wi-Fi measure {0} of {1}", "finished": "Last analysis: {0}",
        "lost": "The app does not answer. Trying again.", "refused": "Only for administrators.",
        "can": "What I can analyse here", "yes": "Available", "no": "Not available",
        "can_antennas": "Network dongles", "can_network": "Zigbee network",
        "can_channel": "Zigbee channel", "can_wifi": "Wi-Fi networks", "can_errors": "Zigbee errors",
        "can_talk": "Who transmits too much", "can_scan": "Zigbee noise and proof of the causes",
        "why_wait": "Still checking.", "why_denied": "Home Assistant did not give the permission.",
        "why_no_answer": "No answer. Try again soon.",
        "why_no_card": "Home Assistant has no Wi-Fi card. You can enter the networks by hand.",
        "why_no_antenna": "No network dongle found. With a USB dongle the rest still works.",
        "why_nobody": "I cannot find Zigbee2MQTT or ZHA.",
        "why_no_mqtt": "Home Assistant has no MQTT integration and I cannot find ZHA.",
        "why_write_channel": "I cannot read it: enter it below.",
        "why_no_app": "Zigbee2MQTT is not an app of this Home Assistant: its log cannot be read.",
        "why_zha": "ZHA does not tell how many messages each device sends.",
        "why_version2": "It needs a scan that stops Zigbee. Not in this version.",
        "why_not_yet": "Start the analysis to read them.", "why_format": "The log has a format I do not know.",
        "why_empty": "The log is empty.", "why_which_log": "I cannot tell which log belongs to this network.",
        "why_no_network": "I cannot find Zigbee2MQTT or ZHA.", "why_few": "Not enough data to compare.",
        "computer": "System: {0}", "used_by": "Used by {0}", "unused": "I do not know who uses it",
        "chip": "Chip", "firmware": "Firmware", "unknown_value": "not detected", "connection": "Dongle",
        "usb": "USB", "network": "network", "zigbee_channel": "Zigbee channel", "system": "Managed by",
        "experimental": "Experimental", "experimental_text": "The analysis has not been tried on real"
        " hardware with this chip yet.", "offline": "Zigbee2MQTT appears to be off: this is the last known channel.",
        "choose": "Zigbee network", "unnamed": "Zigbee network",
        "diagnosis": "Diagnosis", "s_missing": "Data is missing. Start the analysis or enter channel and networks by hand.",
        "s_partial": "Partial data: not enough for a diagnosis.",
        "s_fine": "No problem found in this measure.",
        "s_few": "Few errors and a clean channel: nothing to worry about.", "s_causes": "Possible causes",
        "level_confirmed": "Confirmed", "level_probable": "Probable", "level_unknown": "Unknown",
        "levels": "\"Confirmed\" needs the noise measured with the source off and on, twice."
        " This version cannot do that.",
        "c_wifi": "Interference from a Wi-Fi network", "c_noise": "Busy radio channel",
        "c_traffic": "Too much Zigbee traffic", "c_distance": "A device far away or with problems",
        "c_antenna": "Position or range of the dongle", "c_firmware": "Slow answers: dongle or firmware",
        "p_wifi": "{0} (channel {1}) covers your channel with a signal of {2}%.",
        "p_wifi40": "{0} (channel {1}, signal {2}%) covers your channel only if it uses 40 MHz.",
        "p_access": "Channel found busy {0} times.", "p_many": "{0} errors on {1} devices.",
        "p_no_harm": "The errors do not show clear harm.", "p_buffer": "Memory of the dongle full {0} times.",
        "p_loud": "They transmit much more than the others: {0}.", "p_lost": "{0} messages lost or without a route.",
        "p_one": "Most of them are about {0} ({1}).", "p_clean": "The channel is clean: strongest Wi-Fi signal {0}%.",
        "p_timeout": "{0} answers did not arrive in time.",
        "advice": "Advice, in order", "own": "Wi-Fi changes only apply to your own networks."
        " The app changes nothing by itself.",
        "a_width": "Set the 2.4 GHz Wi-Fi to 20 MHz.", "a_wifi": "Move that Wi-Fi network to channel {0}.",
        "a_wifi_any": "Change the channel of that Wi-Fi network.",
        "a_position": "Move the dongle away from routers, disks and USB 3 ports. If it is USB, use an extension cable.",
        "a_zigbee": "Only if that is not enough: Zigbee channel {0}, clearer in almost every measure.",
        "a_traffic": "Reduce the reports of: {0}.", "a_firmware": "Check the connection and firmware of the dongle.",
        "repair": "After changing the Zigbee channel some devices may need to be paired again.",
        "n_clean_errors": "The channels are clean but there are errors: look at dongle, distance, traffic or"
        " firmware, not at interference.", "n_strength": "The strength of networks entered by hand is not known:"
        " you only see the overlaps.", "n_26": "On channel 26 many devices transmit more weakly.",
        "channels": "Zigbee and Wi-Fi channels", "chart": "Strongest Wi-Fi signal on each Zigbee channel",
        "chart_count": "Wi-Fi networks on each Zigbee channel", "sure": "With 20 MHz Wi-Fi",
        "maybe": "Also, if 40 MHz", "yours": "Your channel", "worst": "Most suspicious network: {0}, channel {1}, signal {2}",
        "none_worst": "No strong network covers your channel.",
        "width_note": "The scan does not tell the width of the networks, so I calculate both 20 and 40 MHz.",
        "place": "The measure is made where Home Assistant is, not where the dongle is.",
        "wifi_list": "2.4 GHz Wi-Fi networks", "no_wifi": "No 2.4 GHz network found.", "hidden": "Hidden network",
        "manual_name": "Network entered by hand", "col_network": "Network", "col_channel": "Channel",
        "col_signal": "Signal", "col_seen": "Seen", "col_width": "Width", "col_over": "On your channel",
        "over_yes": "Yes", "over_maybe": "Only at 40 MHz", "over_no": "No", "unknown_signal": "not known",
        "manual": "Enter by hand", "manual_text": "Only needed if the app cannot read them. You find them in your router's page.",
        "add": "Add a Wi-Fi network", "remove": "Remove", "save": "Use this data",
        "choose_channel": "Choose", "saved": "Data updated.", "not_saved": "It did not work. Check the numbers and try again.",
        "errors": "Zigbee errors", "hours": "Errors per hour, at most the last 24 hours",
        "period": "The log goes from {0} to {1}.",
        "short": "The log is short: few errors here do not mean that all is well.",
        "undated": "{0} errors without a date are not in the chart.",
        "no_errors": "No radio error in this period.", "zha_hours": "ZHA joins repeated errors: there is no"
        " detail per hour.", "low_level": "Zigbee2MQTT only writes serious errors: some may be missing.",
        "total": "Total", "kind": "Error", "device": "Device", "hour": "Hour",
        "k_no_route": "No route", "k_buffer": "Memory full", "k_timeout": "Timed out",
        "k_no_ack": "Not delivered", "k_channel": "Channel busy",
        "k_no_route_code": "NWK_NO_ROUTE", "k_buffer_code": "BUFFER_FULL", "k_timeout_code": "timeout",
        "k_no_ack_code": "MAC_NO_ACK", "k_channel_code": "CHANNEL_ACCESS_FAILURE",
        "talk": "Who transmits the most", "rate": "Messages per minute", "much": "Too much compared with the others",
        "typical": "Typical value: {0} per minute.", "from_health": "Data from Zigbee2MQTT since it started.",
        "from_log": "Counted in the log.", "table": "Show the numbers",
        "coffee": "Was it useful?", "coffee_button": "Buy me a coffee",
    },
    "de": {
        "title": "Funkanalyse",
        "intro": "Sucht, was dein Zigbee-Netz stören kann. Sie liest nur: Zigbee wird nicht angehalten, die"
        " Dongles werden nicht kontaktiert und nichts wird geändert.",
        "start": "Analyse starten", "again": "Analyse wiederholen",
        "time": "Dauert etwa eine Minute. Ist Home Assistant per WLAN verbunden, kann es kurz langsamer werden.",
        "step_detect": "Ich sehe nach, was es hier gibt", "step_logs": "Ich lese die Fehler",
        "step_wifi": "WLAN-Messung {0} von {1}", "finished": "Letzte Analyse: {0}",
        "lost": "Die App antwortet nicht. Ich versuche es erneut.", "refused": "Nur für Administratoren.",
        "can": "Was ich hier analysieren kann", "yes": "Verfügbar", "no": "Nicht verfügbar",
        "can_antennas": "Netzwerk-Dongles", "can_network": "Zigbee-Netz",
        "can_channel": "Zigbee-Kanal", "can_wifi": "WLAN-Netze", "can_errors": "Zigbee-Fehler",
        "can_talk": "Wer zu viel sendet", "can_scan": "Zigbee-Rauschen und Nachweis der Ursachen",
        "why_wait": "Ich prüfe noch.", "why_denied": "Home Assistant hat die Berechtigung nicht erteilt.",
        "why_no_answer": "Keine Antwort. Versuche es gleich noch einmal.",
        "why_no_card": "Home Assistant hat keine WLAN-Karte. Du kannst die Netze von Hand eintragen.",
        "why_no_antenna": "Kein Netzwerk-Dongle gefunden. Mit einem USB-Dongle funktioniert der Rest trotzdem.",
        "why_nobody": "Ich finde weder Zigbee2MQTT noch ZHA.",
        "why_no_mqtt": "Home Assistant hat keine MQTT-Integration und ich finde ZHA nicht.",
        "why_write_channel": "Ich kann ihn nicht lesen: Trage ihn unten ein.",
        "why_no_app": "Zigbee2MQTT ist keine App dieses Home Assistant: Sein Protokoll ist nicht lesbar.",
        "why_zha": "ZHA sagt nicht, wie viele Nachrichten jedes Gerät sendet.",
        "why_version2": "Braucht einen Scan, der Zigbee anhält. Nicht in dieser Version.",
        "why_not_yet": "Starte die Analyse, um sie zu lesen.", "why_format": "Das Protokoll hat ein unbekanntes Format.",
        "why_empty": "Das Protokoll ist leer.", "why_which_log": "Ich erkenne nicht, welches Protokoll zu diesem Netz gehört.",
        "why_no_network": "Ich finde weder Zigbee2MQTT noch ZHA.", "why_few": "Zu wenig Daten für einen Vergleich.",
        "computer": "System: {0}", "used_by": "Genutzt von {0}", "unused": "Ich weiß nicht, wer ihn nutzt",
        "chip": "Chip", "firmware": "Firmware", "unknown_value": "nicht erkannt", "connection": "Dongle",
        "usb": "USB", "network": "Netzwerk", "zigbee_channel": "Zigbee-Kanal", "system": "Verwaltet von",
        "experimental": "Experimentell", "experimental_text": "Die Analyse wurde mit diesem Chip noch nicht"
        " auf echter Hardware erprobt.", "offline": "Zigbee2MQTT scheint aus zu sein: Das ist der letzte bekannte Kanal.",
        "choose": "Zigbee-Netz", "unnamed": "Zigbee-Netz",
        "diagnosis": "Diagnose", "s_missing": "Es fehlen Daten. Starte die Analyse oder trage Kanal und Netze von Hand ein.",
        "s_partial": "Unvollständige Daten: nicht genug für eine Diagnose.",
        "s_fine": "Kein Problem in dieser Messung gefunden.",
        "s_few": "Wenige Fehler und ein sauberer Kanal: kein Grund zur Sorge.", "s_causes": "Mögliche Ursachen",
        "level_confirmed": "Bestätigt", "level_probable": "Wahrscheinlich", "level_unknown": "Unbekannt",
        "levels": "\"Bestätigt\" erfordert eine Messung des Rauschens bei aus- und eingeschalteter Quelle,"
        " zweimal. Diese Version kann das nicht.",
        "c_wifi": "Störung durch ein WLAN-Netz", "c_noise": "Belegter Funkkanal",
        "c_traffic": "Zu viel Zigbee-Verkehr", "c_distance": "Ein weit entferntes oder gestörtes Gerät",
        "c_antenna": "Standort oder Reichweite des Dongles", "c_firmware": "Langsame Antworten: Dongle oder Firmware",
        "p_wifi": "{0} (Kanal {1}) überdeckt deinen Kanal mit einem Signal von {2}%.",
        "p_wifi40": "{0} (Kanal {1}, Signal {2}%) überdeckt deinen Kanal nur bei 40 MHz.",
        "p_access": "Kanal {0}-mal belegt gefunden.", "p_many": "{0} Fehler bei {1} Geräten.",
        "p_no_harm": "Die Fehler zeigen keinen klaren Schaden.", "p_buffer": "Speicher des Dongles {0}-mal voll.",
        "p_loud": "Sie senden viel mehr als die anderen: {0}.", "p_lost": "{0} Nachrichten verloren oder ohne Route.",
        "p_one": "Die meisten betreffen {0} ({1}).", "p_clean": "Der Kanal ist sauber: stärkstes WLAN-Signal {0}%.",
        "p_timeout": "{0} Antworten kamen nicht rechtzeitig an.",
        "advice": "Empfehlungen, der Reihe nach", "own": "WLAN-Änderungen gelten nur für deine eigenen Netze."
        " Die App ändert nichts von selbst.",
        "a_width": "Stelle das 2,4-GHz-WLAN auf 20 MHz.", "a_wifi": "Lege dieses WLAN-Netz auf Kanal {0}.",
        "a_wifi_any": "Ändere den Kanal dieses WLAN-Netzes.",
        "a_position": "Stelle den Dongle weiter weg von Router, Festplatten und USB-3-Anschlüssen. Bei USB hilft ein Verlängerungskabel.",
        "a_zigbee": "Nur wenn das nicht reicht: Zigbee-Kanal {0}, in fast allen Messungen freier.",
        "a_traffic": "Reduziere die Meldungen von: {0}.", "a_firmware": "Prüfe Verbindung und Firmware des Dongles.",
        "repair": "Nach einem Wechsel des Zigbee-Kanals müssen manche Geräte eventuell neu angelernt werden.",
        "n_clean_errors": "Die Kanäle sind sauber, aber es gibt Fehler: Prüfe Dongle, Entfernung, Verkehr oder"
        " Firmware, nicht Störungen.", "n_strength": "Die Stärke der von Hand eingetragenen Netze ist unbekannt:"
        " Du siehst nur die Überschneidungen.", "n_26": "Auf Kanal 26 senden viele Geräte schwächer.",
        "channels": "Zigbee- und WLAN-Kanäle", "chart": "Stärkstes WLAN-Signal auf jedem Zigbee-Kanal",
        "chart_count": "WLAN-Netze auf jedem Zigbee-Kanal", "sure": "Mit 20-MHz-WLAN",
        "maybe": "Zusätzlich bei 40 MHz", "yours": "Dein Kanal", "worst": "Verdächtigstes Netz: {0}, Kanal {1}, Signal {2}",
        "none_worst": "Kein starkes Netz überdeckt deinen Kanal.",
        "width_note": "Der Scan nennt die Breite der Netze nicht, deshalb berechne ich 20 und 40 MHz.",
        "place": "Gemessen wird dort, wo Home Assistant steht, nicht am Standort des Dongles.",
        "wifi_list": "WLAN-Netze mit 2,4 GHz", "no_wifi": "Kein 2,4-GHz-Netz gefunden.", "hidden": "Verstecktes Netz",
        "manual_name": "Von Hand eingetragen", "col_network": "Netz", "col_channel": "Kanal",
        "col_signal": "Signal", "col_seen": "Gesehen", "col_width": "Breite", "col_over": "Auf deinem Kanal",
        "over_yes": "Ja", "over_maybe": "Nur bei 40 MHz", "over_no": "Nein", "unknown_signal": "unbekannt",
        "manual": "Von Hand eintragen", "manual_text": "Nur nötig, wenn die App sie nicht lesen kann. Du findest sie auf der Seite deines Routers.",
        "add": "WLAN-Netz hinzufügen", "remove": "Entfernen", "save": "Diese Daten verwenden",
        "choose_channel": "Wählen", "saved": "Daten aktualisiert.", "not_saved": "Das hat nicht geklappt. Prüfe die Zahlen und versuche es erneut.",
        "errors": "Zigbee-Fehler", "hours": "Fehler pro Stunde, höchstens die letzten 24 Stunden",
        "period": "Das Protokoll reicht von {0} bis {1}.",
        "short": "Das Protokoll ist kurz: Wenige Fehler hier heißen nicht, dass alles in Ordnung ist.",
        "undated": "{0} Fehler ohne Datum fehlen im Diagramm.",
        "no_errors": "Kein Funkfehler in diesem Zeitraum.", "zha_hours": "ZHA fasst wiederholte Fehler zusammen:"
        " Es gibt keine Angabe pro Stunde.", "low_level": "Zigbee2MQTT schreibt nur schwere Fehler: Einige können fehlen.",
        "total": "Gesamt", "kind": "Fehler", "device": "Gerät", "hour": "Stunde",
        "k_no_route": "Keine Route", "k_buffer": "Speicher voll", "k_timeout": "Zeit abgelaufen",
        "k_no_ack": "Nicht zugestellt", "k_channel": "Kanal belegt",
        "k_no_route_code": "NWK_NO_ROUTE", "k_buffer_code": "BUFFER_FULL", "k_timeout_code": "timeout",
        "k_no_ack_code": "MAC_NO_ACK", "k_channel_code": "CHANNEL_ACCESS_FAILURE",
        "talk": "Wer am meisten sendet", "rate": "Nachrichten pro Minute", "much": "Zu viel im Vergleich zu den anderen",
        "typical": "Typischer Wert: {0} pro Minute.", "from_health": "Daten von Zigbee2MQTT seit dessen Start.",
        "from_log": "Im Protokoll gezählt.", "table": "Zahlen anzeigen",
        "coffee": "War es nützlich?", "coffee_button": "Spendier mir einen Kaffee",
    },
}

STYLE = pages._read("radio.css")
SCRIPT = pages._read("radio.js")


def page(lang: str, ingress_path: str) -> str:
    """An empty frame: the data arrives from /radio/data and is only set as text."""
    text = {key: html.escape(value) for key, value in TEXTS[lang].items()}
    back = html.escape(pages.TEXTS[lang]["back"])
    body = f"""<style>{STYLE}</style><main class="radio">
<header><a class="back" href="{html.escape(ingress_path)}/">← {back}</a><h1>{text["title"]}</h1>
<p>{text["intro"]}</p></header>
<section class="card box go"><div class="act"><button class="btn" type="button" id="start">{text["start"]}</button></div>
<progress id="progress" max="7" value="0" hidden></progress>
<p id="step" class="note" role="status">{text["time"]}</p></section>
<div id="pick" class="pick" hidden><label for="which">{text["choose"]}</label><select id="which"></select></div>
<section class="card box" id="diagnosis"></section>
<section class="card box" id="channels" hidden></section>
<section class="card box" id="errors" hidden></section>
<section class="card box" id="talk" hidden></section>
<section class="card box" id="can"></section>
<details class="card box" id="manual"><summary>{text["manual"]}</summary>
<p class="note">{text["manual_text"]}</p><form id="form"><div id="ask"></div><div id="rows"></div>
<button class="btn alt" type="button" id="add">{text["add"]}</button>
<button class="btn" type="submit">{text["save"]}</button><p id="said" class="note" role="status"></p></form></details>
<section class="coffee"><span>{text["coffee"]}</span><a class="btn alt" href="{pages.KOFI}" target="_blank"
 rel="noopener noreferrer">☕ {text["coffee_button"]}</a></section></main>
<div id="tip" class="tip" role="tooltip" hidden></div>
<script>const TEXT={pages.script_json(TEXTS[lang])},BASE={pages.script_json(ingress_path + "/radio")},
LANG={pages.script_json(lang)};
{SCRIPT}</script>"""
    return pages._document(lang, TEXTS[lang]["title"], body)
