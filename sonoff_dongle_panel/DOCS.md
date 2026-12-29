# Zigbee Dongle Panel

⚠️ Versione sperimentale, in prova / Experimental version, under test.

**Italiano**

- Avvia l'app e apri **Antenne Zigbee** dalla barra laterale: vedi l'elenco
  delle antenne trovate.
- **← Antenne**, sopra la console, chiude il collegamento e torna all'elenco.
- `host`: facoltativo. Compilalo solo se l'antenna non viene trovata da sola.
- `port`: porta web dell'antenna, normalmente 80.
- `auto_login`: facoltativo, accesso automatico alle SONOFF. **Ogni amministratore di Home
  Assistant entrerà senza password, e la password finisce nei backup di Home
  Assistant.** In `dongle` scrivi il nome che vedi nel registro, per esempio
  `Dongle-M_1A2B`.
- L'antenna accetta solo 4 collegamenti: chiudi le console che non usi.
- Aggiorna il firmware solo da un PC con rete stabile e con qualcuno sul posto,
  mai dal telefono.
- Non è ancora verificato se l'antenna ricorda il login in base all'IP: un altro
  amministratore potrebbe trovare la console già aperta.

**English**

- Start the app and open **Antenne Zigbee** from the sidebar to see the dongles
  found.
- **← Dongles**, above the console, closes the connection and returns to the list.
- `host`: optional. Fill it in only if the dongle is not found automatically.
- `port`: the dongle's web port, normally 80.
- `auto_login`: optional, automatic login to SONOFF dongles. **Every Home Assistant administrator will
  enter without a password, and the password is included in Home Assistant
  backups.** In `dongle` enter the name shown in the log, for example
  `Dongle-M_1A2B`.
- The dongle accepts only 4 connections: close the consoles you do not use.
- Update firmware only from a PC with a stable connection and someone on site,
  never from a phone.
- It is not verified yet whether the dongle remembers logins by IP address:
  another administrator could find the console already open.

[Documentazione completa / Full documentation](https://github.com/EdisonACDC/sonoff-dongle-panel)
