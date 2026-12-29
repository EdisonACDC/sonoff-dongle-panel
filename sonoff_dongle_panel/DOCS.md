# Zigbee Dongle Panel

⚠️ Versione sperimentale, in prova / Experimental version, under test.

**Italiano**

- **Prova di 10 giorni, poi licenza a prezzo libero, da 3 euro.** Il blocco parte dalla
  versione 1.0.0: fino ad allora la console si apre sempre. **Ottieni la licenza**, sopra
  l'elenco, mostra come acquistarla e inserirla.
- **Ogni licenza vale per un solo Home Assistant.** Dopo l'acquisto la pagina prepara
  l'email per chiedere la chiave: la invii tu. Il codice resta se reinstalli l'app, a meno che tu elimini anche la
  sua cartella di configurazione.
- La chiave si controlla in locale. L'app scarica da GitHub solo la lista delle licenze
  annullate, all'avvio e circa ogni 24 ore, senza inviare dati della licenza.
- Avvia l'app e apri **Antenne Zigbee** dalla barra laterale: vedi l'elenco
  delle antenne trovate.
- **← Antenne**, sopra la console, chiude il collegamento e torna all'elenco.
- `host`: facoltativo. Compilalo solo se l'antenna non viene trovata da sola.
- `port`: porta web delle SONOFF, normalmente 80.
- `auto_login`: facoltativo, accesso automatico alle SONOFF. **Ogni amministratore di Home
  Assistant entrerà senza password, e la password finisce nei backup di Home
  Assistant.** In `dongle` scrivi il nome che vedi nel registro, per esempio
  `Dongle-M_1A2B`.
- SMLIGHT: la console si apre solo con SLZB-OS 3.4. Ogni comando parte una volta sola: se
  compare "Nessuna risposta", controlla prima di ripeterlo.
- Le SONOFF accettano solo 4 collegamenti: chiudi le console che non usi.
- Aggiorna il firmware solo da un PC con rete stabile e con qualcuno sul posto,
  mai dal telefono.
- Non è ancora verificato se la SONOFF ricorda il login in base all'IP: un altro
  amministratore potrebbe trovare la console già aperta.

**English**

- **10-day trial, then a pay what you want license, from 3 euros.** The lock starts with
  version 1.0.0: until then the console always opens. **Get the license**, above the
  list, shows how to buy it and enter it.
- **Each license is valid for one Home Assistant only.** After buying, the page
  prepares the e-mail that asks for the key: you send it. The code stays if you reinstall the app, unless you also delete
  its configuration folder.
- The key is checked locally. The app only downloads the list of revoked licenses from
  GitHub, when it starts and about every 24 hours, without sending any license data.
- Start the app and open **Antenne Zigbee** from the sidebar to see the dongles
  found.
- **← Dongles**, above the console, closes the connection and returns to the list.
- `host`: optional. Fill it in only if the dongle is not found automatically.
- `port`: web port of SONOFF dongles, normally 80.
- `auto_login`: optional, automatic login to SONOFF dongles. **Every Home Assistant administrator will
  enter without a password, and the password is included in Home Assistant
  backups.** In `dongle` enter the name shown in the log, for example
  `Dongle-M_1A2B`.
- SMLIGHT: the console only opens with SLZB-OS 3.4. Each command is sent once: if "No
  answer" appears, check before repeating it.
- SONOFF dongles accept only 4 connections: close the consoles you do not use.
- Update firmware only from a PC with a stable connection and someone on site,
  never from a phone.
- It is not verified yet whether SONOFF dongles remember logins by IP address:
  another administrator could find the console already open.

[Documentazione completa / Full documentation](https://github.com/EdisonACDC/sonoff-dongle-panel)
