# Remote Dongle Mirror

*La console della tua antenna in Home Assistant, a casa e da remoto*

*Your dongle's console in Home Assistant, at home and remotely*

**Italiano**

- **Donazione consigliata.** Se Remote Dongle Mirror ti è utile, ti consiglio di sostenere il
  progetto con una donazione di 5 €: <https://ko-fi.com/edisonacdc>. Spegne il messaggio che la ricorda.
- **Analisi radio** e **Remote Router Mirror**: altri 5 € ciascuna, 15 € per tutto. I codici ricevuti prima della versione
  1.6.0 aprono tutto, per sempre. Le console funzionano sempre.
- Lo stesso invito compare come messaggio un'ora dopo il primo avvio, poi ogni 2 minuti mentre l'app è
  aperta. **Più tardi** lo chiude. Aspetta se stai scrivendo o durante aggiornamenti e backup.
- **Per spegnerlo:** premi **Ho già donato**, scegli i componenti, dona il totale indicato, invia l'email già
  pronta e incolla il codice che ricevi.
- Compatibile con SONOFF Dongle-M e con SMLIGHT SLZB con SLZB-OS 3.4 (la 3.5 non è ancora
  supportata). SONOFF Dongle-MP10: non ancora verificata.
  **Progetto non ufficiale**, non affiliato a SONOFF o SMLIGHT.
- Da fuori casa serve un accesso remoto a Home Assistant, per esempio Nabu Casa.
- Avvia l'app e apri **Remote Dongle Mirror** dalla barra laterale: vedi l'elenco
  delle antenne trovate.
- **← Antenne**, sopra la console, chiude il collegamento e torna all'elenco.
- **Analisi radio**, sotto le antenne, **con una donazione di 5 €**: cerca cosa disturba la rete Zigbee, senza fermarla. Solo per gli
  amministratori. Usa il permesso `manager` solo per leggere reti Wi-Fi e registro di Zigbee2MQTT.
- **Remote Router Mirror**, sotto le antenne: la pagina del tuo modem o router, con un'app separata e facoltativa. **Si
  sblocca con una donazione di 5 €**, poi si installa da lì. Sperimentale, modem provato dal vero solo su FRITZ!Box 7590 AX.
  Una modifica sbagliata nel modem può togliere internet; senza internet non funziona da remoto.
- `host`: facoltativo. Compilalo solo se l'antenna non viene trovata da sola.
- `port`: porta web delle SONOFF, normalmente 80.
- `auto_login`: facoltativo, accesso automatico alle SONOFF. **Ogni amministratore di Home
  Assistant entrerà senza password, e la password finisce nei backup di Home
  Assistant.** In `dongle` scrivi il nome che vedi nel registro, per esempio
  `Dongle-M_1A2B`.
- SMLIGHT: la console si apre solo con SLZB-OS 3.4. Ogni comando parte una volta sola: se
  compare "Nessuna risposta", controlla prima di ripeterlo.
- Le SONOFF accettano solo 4 collegamenti: chiudi le console che non usi.
- Fai un backup prima di aggiornare un'antenna. Aggiorna il firmware solo da un PC con rete stabile e con qualcuno sul posto,
  mai dal telefono.
- Non è ancora verificato se la SONOFF ricorda il login in base all'IP: un altro
  amministratore potrebbe trovare la console già aperta.

**English**

- **Recommended donation.** If Remote Dongle Mirror is useful to you, I recommend supporting
  the project with a donation of €5: <https://ko-fi.com/edisonacdc>. It turns off the message about it.
- **Radio analysis** and **Remote Router Mirror**: €5 more each, €15 for everything. The codes received before version
  1.6.0 open everything, forever. The consoles always work.
- The same invitation appears as a message one hour after the first start, then every 2 minutes while
  the app is open. **Later** closes it. It waits while you type and during updates and backups.
- **To turn it off:** press **I already donated**, choose the components, donate the total shown, send the prepared
  e-mail and paste the code you receive.
- Compatible with SONOFF Dongle-M and with SMLIGHT SLZB with SLZB-OS 3.4 (3.5 is not supported
  yet). SONOFF Dongle-MP10: not verified yet.
  **Unofficial project**, not affiliated with SONOFF or SMLIGHT.
- Away from home you need remote access to Home Assistant, for example Nabu Casa.
- Start the app and open **Remote Dongle Mirror** from the sidebar to see the dongles
  found.
- **← Dongles**, above the console, closes the connection and returns to the list.
- **Radio analysis**, under the dongles, **with a donation of €5**: looks for what disturbs the Zigbee network, without stopping it.
  Administrators only. It uses the `manager` permission only to read Wi-Fi networks and the log of
  Zigbee2MQTT.
- **Remote Router Mirror**, under the dongles: your modem or router's page, with a separate, optional app. **It unlocks with a
  donation of €5**, then you install it from there. Experimental, modem tried on real hardware only with FRITZ!Box 7590 AX.
  A wrong change in the modem can take away your internet; without internet it does not work remotely.
- `host`: optional. Fill it in only if the dongle is not found automatically.
- `port`: web port of SONOFF dongles, normally 80.
- `auto_login`: optional, automatic login to SONOFF dongles. **Every Home Assistant administrator will
  enter without a password, and the password is included in Home Assistant
  backups.** In `dongle` enter the name shown in the log, for example
  `Dongle-M_1A2B`.
- SMLIGHT: the console only opens with SLZB-OS 3.4. Each command is sent once: if "No
  answer" appears, check before repeating it.
- SONOFF dongles accept only 4 connections: close the consoles you do not use.
- Make a backup before updating a dongle. Update firmware only from a PC with a stable connection and someone on site,
  never from a phone.
- It is not verified yet whether SONOFF dongles remember logins by IP address:
  another administrator could find the console already open.

**Deutsch**

- **Spenden**, auf <https://ko-fi.com/edisonacdc>: 5 € schalten den Spendenhinweis aus, je weitere 5 € die **Funkanalyse** und
  **Remote Router Mirror** frei, 15 € alles. Codes aus der Zeit vor Version 1.6.0 schalten alles frei, für immer. Die
  Konsolen funktionieren immer.
- **Funkanalyse**, unter den Dongles, **mit einer Spende von 5 €**: sucht, was das Zigbee-Netz stört, ohne es anzuhalten. Nur für
  Administratoren. Sie nutzt die Berechtigung `manager` nur, um WLAN-Netze und das Protokoll von
  Zigbee2MQTT zu lesen.
- **Remote Router Mirror**, unter den Dongles: die Seite deines Modems oder Routers, mit einer eigenen, freiwilligen App.
  **Sie wird mit einer Spende von 5 € freigeschaltet** und dann von dort installiert. Experimentell, nur mit der FRITZ!Box 7590 AX
  wirklich getestet. Eine falsche Änderung im Modem kann das Internet trennen; ohne Internet funktioniert es nicht aus
  der Ferne.

[Documentazione completa / Full documentation](https://github.com/EdisonACDC/sonoff-dongle-panel)
