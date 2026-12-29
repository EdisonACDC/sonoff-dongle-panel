# Remote Dongle Mirror

*La console della tua antenna in Home Assistant, a casa e da remoto*

*Your dongle's console in Home Assistant, at home and remotely*

⚠️ Versione sperimentale, in prova / Experimental version, under test.

**Italiano**

- **Prova di 10 giorni, poi licenza a prezzo libero, da 5 euro.** Si paga una volta sola. Il
  blocco parte dalla versione 1.0.0: fino ad allora la console si apre sempre. **Ottieni la licenza**, sopra
  l'elenco, mostra come acquistarla e inserirla.
- **Ogni licenza vale per un solo Home Assistant.** Dopo l'acquisto la pagina prepara
  l'email per chiedere la chiave: la invii tu. Il codice resta se reinstalli l'app, a meno che tu elimini anche la
  sua cartella di configurazione.
- Compatibile con SONOFF Dongle-M e Dongle-MP10 (non ancora verificata) e con SMLIGHT SLZB con
  SLZB-OS 3.4. **Progetto non ufficiale**, non affiliato a SONOFF o SMLIGHT.
- Da fuori casa serve un accesso remoto a Home Assistant, per esempio Nabu Casa.
- Avvia l'app e apri **Remote Dongle Mirror** dalla barra laterale: vedi l'elenco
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

- **10-day trial, then a pay what you want license, from 5 euros.** You pay only once. The
  lock starts with version 1.0.0: until then the console always opens. **Get the license**, above the
  list, shows how to buy it and enter it.
- **Each license is valid for one Home Assistant only.** After buying, the page
  prepares the e-mail that asks for the key: you send it. The code stays if you reinstall the app, unless you also delete
  its configuration folder.
- Compatible with SONOFF Dongle-M and Dongle-MP10 (not verified yet) and with SMLIGHT SLZB with
  SLZB-OS 3.4. **Unofficial project**, not affiliated with SONOFF or SMLIGHT.
- Away from home you need remote access to Home Assistant, for example Nabu Casa.
- Start the app and open **Remote Dongle Mirror** from the sidebar to see the dongles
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

☕ [Offrimi un caffè / Buy me a coffee](https://ko-fi.com/edisonacdc)

[Documentazione completa / Full documentation](https://github.com/EdisonACDC/sonoff-dongle-panel)
