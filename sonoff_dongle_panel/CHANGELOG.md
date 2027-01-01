# Changelog

## 1.7.2

**Italiano**

- **SONOFF Dongle-M con firmware ESP32 dalla 1.0.5 alla 1.0.9:** la console ora viene riconosciuta e aperta. Ha un titolo e un indirizzo di collegamento diversi dalla 2.x, quindi l'antenna veniva ignorata
- **Nessuna antenna ignorata in silenzio:** se la console non è riconosciuta, l'antenna resta nell'elenco con un avviso. Stato della rete e analisi radio funzionano, e l'app ricontrolla da sola
- **Copia i dettagli tecnici**, su quell'antenna: un testo senza password, numero di serie, MAC, IP o contenuto della pagina. L'app non lo invia

**English**

- **SONOFF Dongle-M with ESP32 firmware 1.0.5 to 1.0.9:** the console is now recognised and opened. Its title and connection address differ from 2.x, so the dongle was ignored
- **No dongle is silently ignored:** if the console is not recognised, the dongle stays in the list with a notice. The state of the network and the radio analysis work, and the app checks again by itself
- **Copy the technical details**, on that dongle: a text without password, serial number, MAC, IP or content of the page. The app does not send it

**Deutsch**

- **SONOFF Dongle-M mit ESP32-Firmware 1.0.5 bis 1.0.9:** Die Konsole wird jetzt erkannt und geöffnet. Titel und Verbindungsadresse unterscheiden sich von 2.x, deshalb wurde der Dongle ignoriert
- **Kein Dongle wird stillschweigend ignoriert:** Wird die Konsole nicht erkannt, bleibt der Dongle mit einem Hinweis in der Liste. Netzstatus und Funkanalyse funktionieren, und die App prüft von selbst erneut
- **Technische Details kopieren**, bei diesem Dongle: ein Text ohne Passwort, Seriennummer, MAC, IP oder Seiteninhalt. Die App sendet ihn nicht

## 1.7.1

**Italiano**

- **Fai una donazione**, nell'elenco e nel messaggio, ora apre la pagina della donazione, con la riga da incollare su Ko-fi
- **I 3 giorni senza messaggio**, una volta sola, partono anche quando apri Ko-fi da quella pagina

**English**

- **Make a donation**, in the list and in the message, now opens the donation page, with the line to paste on Ko-fi
- **The 3 days without the message**, only once, also start when you open Ko-fi from that page

**Deutsch**

- **Jetzt spenden**, in der Liste und im Hinweis, öffnet jetzt die Spendenseite mit der Zeile für Ko-fi
- **Die 3 Tage ohne Hinweis**, einmalig, beginnen auch, wenn du Ko-fi von dieser Seite öffnest

## 1.7.0

**Italiano**

- **Pagina della donazione:** c'è una riga da incollare nel messaggio di Ko-fi, con codice istanza e componenti scelti. **Fai una donazione** la copia e apre Ko-fi, **Copia la riga** la copia soltanto
- **L'email** serve solo se hai già pagato senza incollare la riga

**English**

- **Donation page:** there is a line to paste into the message on Ko-fi, with the instance code and the chosen components. **Make a donation** copies it and opens Ko-fi, **Copy the line** only copies it
- **The e-mail** is only needed if you already paid without pasting the line

**Deutsch**

- **Spendenseite:** Es gibt eine Zeile für die Nachricht bei Ko-fi, mit Instanzcode und gewählten Komponenten. **Jetzt spenden** kopiert sie und öffnet Ko-fi, **Zeile kopieren** kopiert sie nur
- **Die E-Mail** brauchst du nur, wenn du schon bezahlt hast, ohne die Zeile einzufügen

## 1.6.0

**Italiano**

- **L'Analisi radio ora richiede una donazione di 5 €.** Resta visibile a tutti il colore della rete accanto a ogni antenna
- **Una donazione di 5 € per ogni componente:** Remote Dongle Mirror (spegne il messaggio), Analisi radio e Remote Router Mirror. Tutto: 15 €. Le console funzionano sempre
- **Pagina della donazione:** scegli i componenti, vedi il totale e quelli già attivi. L'email pronta contiene codice istanza, componenti e totale
- **Codici:** quello nuovo contiene tutti i tuoi componenti e sostituisce il precedente. Uno non valido, o con meno componenti, non toglie quello attivo

**English**

- **The Radio analysis now needs a donation of €5.** The colour of the network next to each dongle stays visible to everybody
- **A donation of €5 for each component:** Remote Dongle Mirror (turns off the message), Radio analysis and Remote Router Mirror. Everything: €15. The consoles always work
- **Donation page:** choose the components, see the total and those already active. The prepared e-mail contains instance code, components and total
- **Codes:** the new one contains all your components and replaces the previous one. An invalid one, or one with fewer components, does not remove the active one

**Deutsch**

- **Die Funkanalyse braucht jetzt eine Spende von 5 €.** Die Farbe des Netzes neben jedem Dongle bleibt für alle sichtbar
- **Eine Spende von 5 € für jede Komponente:** Remote Dongle Mirror (schaltet den Hinweis aus), Funkanalyse und Remote Router Mirror. Alles: 15 €. Die Konsolen funktionieren immer
- **Spendenseite:** Wähle die Komponenten und sieh die Summe und was schon aktiv ist. Die vorbereitete E-Mail enthält Instanzcode, Komponenten und Summe
- **Codes:** Der neue enthält alle deine Komponenten und ersetzt den vorherigen. Ein ungültiger oder einer mit weniger Komponenten entfernt den aktiven nicht

## 1.5.3

**Italiano**

- **Analisi radio:** ora ha un suo riquadro sotto le antenne, con la data e l'esito dell'ultima analisi. Il pulsante in alto non c'è più. Resta gratuita e senza codice

**English**

- **Radio analysis:** it now has its own box under the dongles, with the date and the result of the last analysis. The button at the top is gone. It is still free and needs no code

**Deutsch**

- **Funkanalyse:** Sie hat jetzt ein eigenes Feld unter den Dongles, mit Datum und Ergebnis der letzten Analyse. Der Knopf oben ist weg. Sie bleibt kostenlos und braucht keinen Code

## 1.5.2

**Italiano**

- **Analisi radio, falso allarme corretto:** una ZHA ignorata o disattivata in Home Assistant non è una rete e non viene più mostrata come "scollegata". Una ZHA configurata ma non caricata resta in rosso

**English**

- **Radio analysis, false alarm fixed:** a ZHA ignored or disabled in Home Assistant is not a network and is no longer shown as "disconnected". A ZHA that is set up but not loaded stays red

**Deutsch**

- **Funkanalyse, Fehlalarm behoben:** Ein in Home Assistant ignoriertes oder deaktiviertes ZHA ist kein Netz und wird nicht mehr als "getrennt" angezeigt. Ein eingerichtetes, aber nicht geladenes ZHA bleibt rot

## 1.5.1

**Italiano**

- **Remote Router Mirror:** nuova app separata e facoltativa, la pagina del tuo modem o router dentro Home Assistant, anche da remoto. **Si sblocca con una donazione:** serve il codice di "Ho già donato", lo stesso che spegne il messaggio. Chi ce l'ha già la trova sbloccata
- **Si installa solo da qui:** il riquadro sotto le antenne la installa, la avvia e la apre, dopo la conferma di un amministratore. Scarica circa 200 MB e ne occupa circa 730. Chi non la vuole non scarica niente in più
- **Attenzione:** una modifica sbagliata nel modem può togliere internet e l'accesso da remoto. Senza internet non funziona da remoto. È sperimentale, con il modem provato dal vero solo su FRITZ!Box 7590 AX
- **Permessi:** nessuno nuovo. L'app può ora aggiungere, installare e avviare Remote Router Mirror, e nessun'altra: nome e indirizzo sono scritti nel codice. Il resto è sempre in sola lettura

**English**

- **Remote Router Mirror:** new separate, optional app, your modem or router's page inside Home Assistant, also remotely. **It unlocks with a donation:** it needs the code of "I already donated", the same that turns off the message. Who already has it finds it unlocked
- **Installed only from here:** the box under the dongles installs, starts and opens it, after an administrator confirms. It downloads about 200 MB and takes about 730. Who does not want it downloads nothing more
- **Warning:** a wrong change in the modem can take away your internet and your remote access. Without internet it does not work remotely. It is experimental, with the modem tried on real hardware only with FRITZ!Box 7590 AX
- **Permissions:** no new one. The app can now add, install and start Remote Router Mirror, and no other: name and address are written in the code. Everything else is still read only

**Deutsch**

- **Remote Router Mirror:** neue eigene, freiwillige App, die Seite deines Modems oder Routers in Home Assistant, auch aus der Ferne. **Sie wird mit einer Spende freigeschaltet:** Nötig ist der Code von "Ich habe schon gespendet", derselbe, der die Nachricht abschaltet. Wer ihn schon hat, findet sie freigeschaltet
- **Nur von hier installiert:** Das Feld unter den Dongles installiert, startet und öffnet sie, nachdem ein Administrator bestätigt hat. Sie lädt etwa 200 MB und belegt etwa 730. Wer sie nicht will, lädt nichts zusätzlich
- **Achtung:** Eine falsche Änderung im Modem kann das Internet und den Fernzugriff trennen. Ohne Internet funktioniert es nicht aus der Ferne. Sie ist experimentell, nur mit der FRITZ!Box 7590 AX wirklich getestet
- **Berechtigungen:** keine neue. Die App kann jetzt Remote Router Mirror hinzufügen, installieren und starten, und keine andere: Name und Adresse stehen im Code. Alles andere wird weiterhin nur gelesen

## 1.4.1

**Italiano**

- **Primo avvio:** l'app legge il registro all'indietro, a blocchi, fino a 24 ore o alla prima riga disponibile. Se viene interrotta, riprende da dove era arrivata
- **Ultima analisi:** data e risultato restano anche dopo un riavvio, compresi i canali scritti a mano. Delle reti Wi-Fi vicine salva nome, canale e segnale, mai l'indirizzo MAC. Questi dati sono anche nei backup di Home Assistant

**English**

- **First start:** the app reads the log backwards, a part at a time, up to 24 hours or to the first line available. If it is interrupted, it goes on from there
- **Last analysis:** date and result are still there after a restart, with the channels entered by hand. Of the nearby Wi-Fi networks it saves name, channel and signal, never the MAC address. This data is also in Home Assistant's backups

**Deutsch**

- **Erster Start:** Die App liest das Protokoll abschnittsweise rückwärts, bis zu 24 Stunden oder bis zur ersten verfügbaren Zeile. Wird sie unterbrochen, macht sie dort weiter
- **Letzte Analyse:** Datum und Ergebnis bleiben auch nach einem Neustart erhalten, auch die von Hand eingegebenen Kanäle. Von den WLAN-Netzen in der Nähe speichert sie Name, Kanal und Signal, nie die MAC-Adresse. Diese Daten sind auch in den Backups von Home Assistant

## 1.4.0

**Italiano**

- **Memoria degli errori:** ogni 10 minuti l'app legge solo le righe nuove del registro, anche a pagina chiusa. Conserva gli errori per 7 giorni, anche se la riavvii, senza contarli due volte
- Salva solo ora, rete, dispositivo e tipo di errore, al massimo 3 MB nei dati dell'app. Questi dati sono anche nei backup di Home Assistant
- Colori, grafico e tabelle usano questa memoria. Le tabelle mostrano le ultime 24 ore, gli errori più vecchi stanno a parte
- **Dati mancanti:** se l'app era spenta o il registro era già sovrascritto lo dice, e segna quelle ore nel grafico. Mai verde con dati mancanti
- Finché non ci sono 24 ore scrive "Raccolgo dati da X ore"
- **Chip:** prima dell'analisi scrive "avvia l'analisi per rilevarlo", poi ricorda il valore trovato
- Dispositivi senza nome: accanto all'indirizzo c'è il modello. Tolti gli spazi prima delle virgole nei nomi

**English**

- **Memory of the errors:** every 10 minutes the app reads only the new lines of the log, also with the page closed. It keeps the errors for 7 days, also if you restart it, without counting them twice
- It saves only time, network, device and kind of error, at most 3 MB in the data of the app. This data is also in Home Assistant's backups
- Colours, chart and tables use this memory. The tables show the last 24 hours, the older errors are apart
- **Missing data:** if the app was off or the log had already been overwritten it says so, and marks those hours in the chart. Never green with missing data
- Until there are 24 hours it says "I have been collecting data for X hours"
- **Chip:** before the analysis it says "start the analysis to detect it", then it remembers the value found
- Devices without a name: the model is next to the address. No more spaces before the commas in names

**Deutsch**

- **Fehlerspeicher:** Alle 10 Minuten liest die App nur die neuen Zeilen des Protokolls, auch bei geschlossener Seite. Sie behält die Fehler 7 Tage lang, auch nach einem Neustart, ohne sie doppelt zu zählen
- Sie speichert nur Zeit, Netz, Gerät und Art des Fehlers, höchstens 3 MB in den Daten der App. Diese Daten sind auch in den Backups von Home Assistant
- Farben, Diagramm und Tabellen nutzen diesen Speicher. Die Tabellen zeigen die letzten 24 Stunden, ältere Fehler stehen getrennt
- **Fehlende Daten:** War die App aus oder das Protokoll schon überschrieben, sagt sie es und markiert diese Stunden im Diagramm. Nie grün bei fehlenden Daten
- Solange keine 24 Stunden vorliegen, steht dort "Ich sammle Daten seit: X Stunden"
- **Chip:** Vor der Analyse steht dort "starte die Analyse, um ihn zu erkennen", danach merkt sich die App den Wert
- Geräte ohne Namen: Neben der Adresse steht das Modell. Keine Leerzeichen mehr vor Kommas in Namen

## 1.3.0

**Italiano**

- **Stato a colori:** in cima ad **Analisi radio** c'è un riquadro per ogni rete Zigbee. Dice cosa succede, quale dispositivo, a che ora e cosa fare. Toccalo per il dettaglio
  - **Rosso, "C'è un problema":** rete scollegata o almeno 3 comandi falliti nell'ultima ora
  - **Giallo, "Da controllare":** comandi falliti nelle ultime 24 ore o dispositivi non raggiungibili
  - **Verde, "Tutto bene":** nessun comando fallito da almeno 24 ore
  - **Grigio, "Dati insufficienti":** meno di 24 ore di dati, o dati parziali. Con ZHA non è mai verde, perché ZHA non racconta tutti gli errori
- Stesso colore su ogni antenna dell'elenco, solo per gli amministratori. Icona e testo ci sono sempre
- Colori anche su dispositivi, ore del grafico e chi trasmette troppo
- **Lettura automatica:** ogni 15 minuti l'app rilegge da sola lo stato e gli errori, per coprire 24 ore anche con registri fitti. Legge soltanto e tiene tutto in memoria
- **Nuove letture in Home Assistant:** stato dell'integrazione ZHA e disponibilità dei dispositivi di Zigbee2MQTT, se è attiva

**English**

- **State in colours:** at the top of **Radio analysis** there is a box for each Zigbee network. It tells what happens, which device, when and what to do. Tap it for the details
  - **Red, "There is a problem":** network disconnected or at least 3 failed commands in the last hour
  - **Yellow, "To check":** failed commands in the last 24 hours or unreachable devices
  - **Green, "All well":** no failed command for at least 24 hours
  - **Grey, "Not enough data":** less than 24 hours of data, or partial data. With ZHA it is never green, because ZHA does not tell every error
- The same colour on each dongle of the list, only for administrators. Icon and words are always there
- Colours also on devices, hours of the chart and who transmits too much
- **Automatic reading:** every 15 minutes the app reads the state and the errors again by itself, to cover 24 hours also with busy logs. It only reads and keeps everything in memory
- **New readings in Home Assistant:** state of the ZHA integration and availability of the Zigbee2MQTT devices, if it is on

**Deutsch**

- **Zustand in Farben:** Oben in der **Funkanalyse** steht ein Feld für jedes Zigbee-Netz. Es sagt, was passiert, welches Gerät, wann und was zu tun ist. Tippe darauf für die Details
  - **Rot, "Es gibt ein Problem":** Netz getrennt oder mindestens 3 fehlgeschlagene Befehle in der letzten Stunde
  - **Gelb, "Zu prüfen":** fehlgeschlagene Befehle in den letzten 24 Stunden oder nicht erreichbare Geräte
  - **Grün, "Alles in Ordnung":** kein fehlgeschlagener Befehl seit mindestens 24 Stunden
  - **Grau, "Zu wenig Daten":** weniger als 24 Stunden Daten oder unvollständige Daten. Mit ZHA nie grün, weil ZHA nicht alle Fehler nennt
- Dieselbe Farbe an jedem Dongle der Liste, nur für Administratoren. Symbol und Text sind immer dabei
- Farben auch bei Geräten, Stunden im Diagramm und wer zu viel sendet
- **Automatisches Lesen:** Alle 15 Minuten liest die App Zustand und Fehler selbst neu, um auch bei vollen Protokollen 24 Stunden abzudecken. Sie liest nur und behält alles im Speicher
- **Neue Lesezugriffe in Home Assistant:** Zustand der ZHA-Integration und Verfügbarkeit der Zigbee2MQTT-Geräte, falls aktiv

## 1.2.1

**Italiano**

- **Analisi radio, errori:** quelli dopo l'ultimo riavvio di Zigbee2MQTT o cambio firmware sono separati dai precedenti. La diagnosi usa solo i primi, gli altri restano come storico. Senza errori l'app dice da quanto tempo, e sotto le 24 ore avvisa che è presto per dire che è risolto
- **Consigli:** prima quelli delle cause probabili. Se il disturbo del Wi-Fi non è provato, i consigli Wi-Fi sono in fondo, "da provare se gli errori tornano"
- **Canale Wi-Fi:** consigliato solo se è davvero più lontano dallo Zigbee, a 20 e a 40 MHz, e se le altre reti lo permettono. Se nessuno è migliore, l'app lo dice
- **Chip:** ora è quello vero, se l'antenna lo comunica. "ZStack3x0" è il tipo di firmware e si chiama così. Per saperlo, quando avvii l'analisi l'app legge l'indirizzo `/ha_info` delle antenne SMLIGHT
- **Avvisi di rete:** con le antenne Silicon Labs le righe "Received network/route error" sono contate a parte, con il loro significato. Non sono comandi falliti e da sole non rendono probabile una causa
- **Tutte le tue reti nel grafico:** ogni rete Zigbee e Thread, con un avviso se due hanno canali uguali o vicini. I nomi e i canali Thread arrivano da Home Assistant (`thread/list_datasets`), senza chiavi. Se mancano, scrivi il canale a mano
- **ZHA:** mostra i dispositivi non raggiungibili. "Errori" ora risulta parziale e "Chi trasmette troppo" non disponibile
- **Wi-Fi a mano:** la larghezza può essere "Non lo so", e l'app calcola 20 e 40 MHz
- I chip Texas Instruments e Silicon Labs non sono più segnati come da provare: verificati su SLZB-06, SLZB-MR3 e SONOFF Dongle-M
- "Solo se usa 40 MHz" al posto di "(40 MHz)"

**English**

- **Radio analysis, errors:** those after the last Zigbee2MQTT restart or firmware change are separate from the earlier ones. The diagnosis only uses the former, the others stay as history. Without errors the app tells for how long, and below 24 hours it warns that it is too early to call it solved
- **Advice:** probable causes first. If Wi-Fi interference is not proven, its advice is at the end, "to try if the errors come back"
- **Wi-Fi channel:** suggested only if it is really farther from Zigbee, at 20 and at 40 MHz, and if the other networks allow it. If none is better, the app says so
- **Chip:** now it is the real one, if the dongle tells it. "ZStack3x0" is the firmware type and is called so. To know it, when you start the analysis the app reads the `/ha_info` address of SMLIGHT dongles
- **Network notices:** with Silicon Labs dongles the lines "Received network/route error" are counted apart, with their meaning. They are not failed commands and alone they never make a cause probable
- **All your networks in the chart:** every Zigbee and Thread network, with a warning if two have the same or neighbouring channels. Thread names and channels come from Home Assistant (`thread/list_datasets`), without keys. If they are missing, you enter the channel
- **ZHA:** it shows the unreachable devices. "Errors" is now partial and "Who transmits too much" not available
- **Wi-Fi by hand:** the width can be "I do not know", and the app calculates 20 and 40 MHz
- Texas Instruments and Silicon Labs chips are no longer marked as untested: verified on SLZB-06, SLZB-MR3 and SONOFF Dongle-M
- "Only if it uses 40 MHz" instead of "(40 MHz)"

**Deutsch**

- **Funkanalyse, Fehler:** Die Fehler nach dem letzten Neustart von Zigbee2MQTT oder Firmware-Wechsel sind von den früheren getrennt. Die Diagnose nutzt nur die neuen, die anderen bleiben als Verlauf. Ohne Fehler sagt die App, seit wann, und unter 24 Stunden, dass es für eine Entwarnung zu früh ist
- **Empfehlungen:** wahrscheinliche Ursachen zuerst. Ist eine WLAN-Störung nicht belegt, stehen die WLAN-Empfehlungen am Ende
- **WLAN-Kanal:** nur empfohlen, wenn er bei 20 und bei 40 MHz wirklich weiter von Zigbee entfernt ist und die anderen Netze es zulassen. Ist keiner besser, sagt die App das
- **Chip:** jetzt der echte, wenn der Dongle ihn nennt. "ZStack3x0" ist der Firmware-Typ und heißt jetzt so. Dafür liest die App beim Start der Analyse die Adresse `/ha_info` der SMLIGHT-Dongles
- **Netzhinweise:** Bei Dongles von Silicon Labs werden die Zeilen "Received network/route error" getrennt gezählt und erklärt. Sie sind keine fehlgeschlagenen Befehle und machen allein keine Ursache wahrscheinlich
- **Alle deine Netze im Diagramm:** jedes Zigbee- und Thread-Netz, mit einem Hinweis bei gleichen oder benachbarten Kanälen. Namen und Kanäle von Thread kommen aus Home Assistant (`thread/list_datasets`), ohne Schlüssel. Fehlen sie, trägst du den Kanal ein
- **ZHA:** zeigt die nicht erreichbaren Geräte. "Fehler" gilt jetzt als teilweise und "Wer zu viel sendet" als nicht verfügbar
- **WLAN von Hand:** Die Breite kann "Weiß ich nicht" sein, dann rechnet die App mit 20 und 40 MHz
- Chips von Texas Instruments und Silicon Labs gelten nicht mehr als unerprobt: geprüft mit SLZB-06, SLZB-MR3 und SONOFF Dongle-M
- "Nur bei 40 MHz" statt "(40 MHz)"

## 1.2.0

**Italiano**

- **Analisi radio:** cerca cosa può disturbare la rete Zigbee, senza fermarla e senza contattare le antenne. Reti Wi-Fi a 2,4 GHz, canali sovrapposti, errori per ora e per dispositivo, chi trasmette troppo, diagnosi con prove e consigli
- Funziona con Zigbee2MQTT e ZHA. "Cosa posso analizzare qui" spiega cosa manca. Se l'app non può leggere canale o reti, li scrivi tu
- **Nuovo permesso, `hassio_role: manager`:** è il ruolo minimo per leggere le reti Wi-Fi vicine e il registro di Zigbee2MQTT. L'app legge soltanto: scheda Wi-Fi, reti, elenco delle app installate e registro di Zigbee2MQTT. Non ferma, riavvia o modifica niente. Senza il permesso il resto funziona lo stesso
- L'analisi è solo per gli amministratori. Tutto resta in Home Assistant
- L'analisi non è ancora stata provata dal vero con nessun chip: la pagina lo segnala

**English**

- **Radio analysis:** looks for what may disturb the Zigbee network, without stopping it or contacting the dongles. 2.4 GHz Wi-Fi networks, overlapping channels, errors per hour and per device, who transmits too much, a diagnosis with proof, and advice
- It works with Zigbee2MQTT and ZHA. "What I can analyse here" explains what is missing. If the app cannot read channel or networks, you enter them
- **New permission, `hassio_role: manager`:** it is the lowest role that can read the nearby Wi-Fi networks and the log of Zigbee2MQTT. The app only reads: Wi-Fi card, networks, list of the installed apps and log of Zigbee2MQTT. It does not stop, restart or change anything. Without the permission the rest still works
- The analysis is for administrators only. Everything stays in Home Assistant
- The analysis has not been tried on real hardware with any chip yet: the page says so

**Deutsch**

- **Funkanalyse:** sucht, was das Zigbee-Netz stören kann, ohne es anzuhalten und ohne die Dongles zu kontaktieren. WLAN-Netze mit 2,4 GHz, überlappende Kanäle, Fehler pro Stunde und Gerät, wer zu viel sendet, Diagnose mit Belegen und Empfehlungen
- Funktioniert mit Zigbee2MQTT und ZHA. "Was ich hier analysieren kann" erklärt, was fehlt. Kann die App Kanal oder Netze nicht lesen, trägst du sie ein
- **Neue Berechtigung, `hassio_role: manager`:** die niedrigste Rolle, die WLAN-Netze der Umgebung und das Protokoll von Zigbee2MQTT lesen darf. Die App liest nur: WLAN-Karte, Netze, Liste der installierten Apps und Protokoll von Zigbee2MQTT. Sie hält nichts an, startet nichts neu und ändert nichts. Ohne die Berechtigung funktioniert der Rest weiterhin
- Die Analyse ist nur für Administratoren. Alles bleibt in Home Assistant
- Die Analyse wurde noch mit keinem Chip auf echter Hardware erprobt: Die Seite weist darauf hin

## 1.1.0

**Italiano**

- **Messaggio "Donazione consigliata":** compare un'ora dopo il primo avvio di questa versione, poi ogni 2 minuti mentre l'app è aperta, nell'elenco e sopra la console. "Più tardi" o Esc lo chiudono subito
- La console si apre sempre, con tutte le funzioni. Il messaggio non la ricarica e non la interrompe
- Aspetta se stai scrivendo e durante aggiornamenti firmware, backup e ripristini fatti dall'app
- **Come si spegne:** "Ho già donato" prepara un'email da inviare, poi incolli il codice che ricevi. Mentre aspetti, il messaggio resta spento 3 giorni, una volta sola. Non puoi donare? Scrivimi lo stesso
- Le chiavi `DP2` inserite nelle versioni 0.5 e 0.6 sono ancora valide: il messaggio è già spento
- L'app non invia niente da sola. Usa di nuovo la propria cartella di configurazione, solo per conservare i codici e gli orari del messaggio

**English**

- **"Recommended donation" message:** it appears one hour after the first start of this version, then every 2 minutes while the app is open, in the list and above the console. "Later" or Esc close it at once
- The console always opens, with all its features. The message does not reload or interrupt it
- It waits while you type and during firmware updates, backups and restores made through the app
- **How to turn it off:** "I already donated" prepares an e-mail to send, then you paste the code you receive. While you wait, the message stays off for 3 days, only once. You cannot donate? Write to me anyway
- `DP2` keys entered in versions 0.5 and 0.6 are still valid: the message is already off
- The app sends nothing by itself. It uses its own configuration folder again, only to keep the codes and the times of the message

## 1.0.0

**Italiano**

- **Niente più licenza.** Quella annunciata nelle versioni 0.5 e 0.6 non ci sarà: tolti prova di 10 giorni, blocco, chiavi, codice istanza ed email
- La console si apre sempre, con o senza donazione
- **Donazione consigliata:** un riquadro sopra l'elenco invita a sostenere il progetto. L'importo lo scegli tu
- Chi aggiorna non deve fare niente: le impostazioni restano. Se avevi inserito una chiave, non serve più
- L'app non chiede più l'accesso alla propria cartella di configurazione
- L'app non è più segnata come sperimentale
- Compatibile con SONOFF Dongle-M e SMLIGHT SLZB con SLZB-OS 3.4. La 3.5 non è ancora supportata, la SONOFF Dongle-MP10 non è ancora verificata

**English**

- **No more license.** The one announced in versions 0.5 and 0.6 will not happen: 10-day trial, lock, keys, instance code and e-mail are gone
- The console always opens, with or without a donation
- **Recommended donation:** a box above the list invites you to support the project. You choose the amount
- If you update there is nothing to do: your settings stay. If you had entered a key, it is no longer needed
- The app no longer asks for access to its own configuration folder
- The app is no longer marked as experimental
- Compatible with SONOFF Dongle-M and SMLIGHT SLZB with SLZB-OS 3.4. Version 3.5 is not supported yet, the SONOFF Dongle-MP10 is not verified yet

## 0.6.0

Versione sperimentale / Experimental version

**Italiano**

- **Nuovo nome: Remote Dongle Mirror.** "La console della tua antenna in Home Assistant, a casa e da remoto". Cambia anche la voce nella barra laterale, prima "Antenne Zigbee"
- È la stessa app: non serve reinstallarla. Impostazioni, prova, licenza e codice restano validi
- **Licenza a prezzo libero, da 5 euro invece di 3.** Si paga una volta sola
- L'email per la licenza ha il nuovo nome nell'oggetto
- Spiegato meglio che da fuori casa serve un accesso remoto a Home Assistant, per esempio Nabu Casa
- Per ora non si blocca niente

**English**

- **New name: Remote Dongle Mirror.** "Your dongle's console in Home Assistant, at home and remotely". The sidebar entry changes too, it was "Antenne Zigbee"
- It is the same app: no need to reinstall it. Settings, trial, license and code stay valid
- **Pay what you want license, from 5 euros instead of 3.** You pay only once
- The license e-mail has the new name in its subject
- Clearer explanation that away from home you need remote access to Home Assistant, for example Nabu Casa
- Nothing is locked for now

## 0.5.5

Versione sperimentale / Experimental version

**Italiano**

- "Apri con Gmail" al passo 2 della pagina "Licenza": prepara la stessa email in Gmail, nel browser del computer. La invii tu
- Tolta la lista delle licenze annullate della 0.5.4: l'app non scarica più niente da GitHub per le licenze
- La licenza resta attiva e vale per un solo Home Assistant, come prima
- Per ora non si blocca niente

**English**

- "Open with Gmail" in step 2 of the "License" page: it prepares the same e-mail in Gmail, in the computer's browser. You send it
- Removed the list of revoked licenses added in 0.5.4: the app no longer downloads anything from GitHub for licenses
- Your license stays active and is valid for one Home Assistant only, as before
- Nothing is locked for now

## 0.5.4

Versione sperimentale / Experimental version

**Italiano**

- Una licenza può essere annullata, o riattivata, senza aggiornare l'app
- L'app scarica da GitHub solo la lista delle licenze annullate, all'avvio e poi circa ogni 24 ore. Non invia codice, ID, nome o altri dati. La chiave si controlla sempre in locale
- Se GitHub non risponde o la lista è rovinata non cambia niente: vale l'ultima lista buona
- Se la tua licenza è stata annullata, lo dice il riquadro sopra l'elenco
- Per ora non si blocca niente

**English**

- A license can be revoked, or activated again, without updating the app
- The app only downloads the list of revoked licenses from GitHub, when it starts and then about every 24 hours. It sends no code, ID, name or other data. The key is always checked locally
- If GitHub does not answer or the list is damaged nothing changes: the last good list is used
- If your license was revoked, the box above the list says so
- Nothing is locked for now

## 0.5.3

Versione sperimentale / Experimental version

**Italiano**

- Il codice non si copia più a mano. Pagina "Licenza" in 3 passi: acquista, prepara l'email, inserisci la chiave
- "Apri l'email" prepara indirizzo, oggetto e testo con il codice già scritto. La invii tu: l'app non invia nulla da sola
- Nell'email c'è solo il codice: niente IP, nomi delle antenne o altri dati
- "Copia il testo" se l'email non si apre, anche senza https e nell'app del telefono
- Il codice si vede solo nella pagina della licenza attiva
- Per ora non si blocca niente

**English**

- The code is no longer copied by hand. "License" page in 3 steps: buy, prepare the e-mail, enter the key
- "Open the e-mail" prepares address, subject and text with the code already written. You send it: the app sends nothing by itself
- The e-mail only contains the code: no IP addresses, dongle names or other data
- "Copy the text" if the e-mail does not open, also without https and inside the phone app
- The code is only shown in the page of the active license
- Nothing is locked for now

## 0.5.2

Versione sperimentale / Experimental version

**Italiano**

- **Ogni licenza vale per un solo Home Assistant**, riconosciuto da un codice casuale. Il codice resta con riavvio, aggiornamento e reinstallazione, se non elimini la cartella di configurazione dell'app
- Pagina "Licenza" in 4 passi: copia il codice, acquista, aspetta la chiave, inseriscila
- Una chiave di un altro Home Assistant viene rifiutata con un messaggio chiaro
- Nuovo formato delle chiavi, `DP2`. Quelle `DP1` non sono più accettate: erano solo di prova
- La licenza attiva mostra anche il codice
- Per ora non si blocca niente

**English**

- **Each license is valid for one Home Assistant only**, recognised by a random code. The code stays after a restart, an update or a reinstallation, unless you delete the app's configuration folder
- "License" page in 4 steps: copy the code, buy, wait for the key, enter it
- A key of another Home Assistant is refused with a clear message
- New key format, `DP2`. `DP1` keys are no longer accepted: they were only for testing
- The active license also shows the code
- Nothing is locked for now

## 0.5.1

Versione sperimentale / Experimental version

**Italiano**

- Licenza più chiara: sopra le antenne c'è un solo riquadro, con licenza attiva, prova in corso o prova finita. Sostituisce la riga in piccolo
- Barra con i giorni di prova rimasti su 10
- Pagina "Licenza" in 3 passi: acquista, aspetta la chiave, inseriscila
- "Ho già pagato" ora si chiama "Usa l'app per altri 3 giorni". Compare solo a prova finita e il riquadro mostra i giorni rimasti
- La licenza attiva mostra nome e data
- Per ora non si blocca niente: il riquadro lo dice chiaramente

**English**

- Clearer license: a single box above the dongles, with license active, trial in progress or trial ended. It replaces the small line
- Bar with the trial days left out of 10
- "License" page in 3 steps: buy, wait for the key, enter it
- "I have already paid" is now "Use the app for 3 more days". It only appears after the trial, and the box shows the days left
- The active license shows name and date
- Nothing is locked for now: the box says so clearly

## 0.5.0

Versione sperimentale / Experimental version

**Italiano**

- **Novità importante: prova di 10 giorni, poi licenza a prezzo libero, da 3 euro.** A prova finita, per aprire una nuova console servirà la licenza; elenco e stato resteranno visibili
- **In questa versione non si blocca niente.** Il blocco parte dalla 1.0.0, che darà a tutti 10 nuovi giorni di prova
- Giorni rimasti sopra l'elenco e pagina "Licenza" per acquistare e inserire la chiave. Il controllo avviene nell'app, senza server né telemetria
- "Ho già pagato", a prova finita, sblocca l'app per 3 giorni, una volta sola
- Nuovo accesso: l'app può scrivere nella propria cartella di configurazione, per non perdere data della prova e licenza se la reinstalli
- **Il codice diventa proprietario, con codice visibile e tutti i diritti riservati. Fino alla 0.4.0 resta MIT**
- L'app si scarica già pronta da GitHub, invece di essere costruita sul tuo Home Assistant

**English**

- **Important change: 10-day trial, then a pay what you want license, from 3 euros.** After the trial, opening a new console will require the license; list and status will stay visible
- **Nothing is locked in this version.** The lock starts with 1.0.0, which will give everyone 10 new trial days
- Days left above the list and a "License" page to buy and enter the key. The check is done inside the app, with no server and no telemetry
- "I have already paid", once the trial has ended, unlocks the app for 3 days, only once
- New access: the app can write to its own configuration folder, to keep the trial date and the license if you reinstall it
- **The code becomes proprietary, source available, all rights reserved. Versions up to 0.4.0 stay under MIT**
- The app is downloaded ready to use from GitHub, instead of being built on your Home Assistant

## 0.4.0

Versione sperimentale / Experimental version

**Italiano**

- Console SMLIGHT dentro Home Assistant, anche da remoto: "Apri console" e "← Antenne" come per SONOFF. Riguarda solo SLZB-OS 3.4; con altre versioni compare un avviso
- "Gestisci" resta sulla scheda. "Apri pagina" compare solo quando la console non è supportata
- Ogni comando viene inviato all'antenna una volta sola e solo dalla console aperta. L'app non chiama mai le API da sola
- La sessione dell'antenna resta separata per ogni utente e per ogni antenna
- Non disponibili attraverso Home Assistant, con un avviso: OTBR, assistente AI, editor avanzato degli script e pagine delle app installate sull'antenna
- File fino a 16 MB, il limite di Home Assistant
- Nessun accesso automatico per SMLIGHT. Nessun nuovo permesso

**English**

- SMLIGHT console inside Home Assistant, also remotely: "Open console" and "← Dongles" as for SONOFF. Only for SLZB-OS 3.4; other versions show a notice
- "Manage" stays on the card. "Open page" only appears when the console is not supported
- Each command is sent to the dongle once, and only from the open console. The app never calls the API by itself
- The dongle's session is kept separate for each user and each dongle
- Not available through Home Assistant, with a notice: OTBR, AI assistant, advanced script editor and pages of apps installed on the dongle
- Files up to 16 MB, the limit of Home Assistant
- No automatic login for SMLIGHT. No new permissions

## 0.3.1

Versione sperimentale / Experimental version

**Italiano**

- Nuova grafica per l'elenco, la ricerca, gli avvisi e la barra **← Antenne**, con
  tema chiaro e scuro. Le console originali non cambiano.
- Un'antenna non raggiungibile diventa grigia e il suo pulsante si disattiva. Si
  riattiva da solo quando torna.
- Conteggio delle antenne trovate e in rete.
- L'elenco si aggiorna senza ricaricare la pagina e senza sfarfallii.

**English**

- New look for the list, the search, the notices and the **← Dongles** bar, with light
  and dark themes. The original consoles are unchanged.
- A dongle that cannot be reached turns grey and its button is disabled. It works
  again by itself when the dongle is back.
- Count of the dongles found and online.
- The list updates without reloading the page and without flickering.

## 0.3.0

Versione sperimentale / Experimental version

**Italiano**

- Nuovo nome: **Zigbee Dongle Panel**. Nella barra laterale: **Antenne Zigbee**.
  L'app installata si aggiorna normalmente.
- Pagina iniziale **Le tue antenne**: marca, modello, nome, IP e stato. Si aggiorna
  da sola.
- Pulsante **← Antenne** sopra la console: chiude il collegamento e torna
  all'elenco. Durante un aggiornamento o un backup avvisa e resta nella console.
- Le antenne **SMLIGHT SLZB** compaiono nell'elenco, con i pulsanti per gestirle in
  Home Assistant o aprirne la pagina. La loro console non è ancora disponibile qui.
- Nessun nuovo permesso.

**English**

- New name: **Zigbee Dongle Panel**. In the sidebar: **Antenne Zigbee**. The
  installed app updates as usual.
- **Your dongles** home page: brand, model, name, IP and status. It updates by itself.
- **← Dongles** button above the console: closes the connection and returns to the
  list. During an update or a backup it warns you and stays in the console.
- **SMLIGHT SLZB** dongles appear in the list, with buttons to manage them in Home
  Assistant or open their page. Their console is not available here yet.
- No new permissions.

## 0.2.0

Versione sperimentale / Experimental version

**Italiano**

- Lo specchio usa **un solo collegamento** per ogni antenna.
- Se perdi la rete, il collegamento si libera entro circa 30 secondi. Prima poteva
  restare occupato per ore.
- Se la console è già aperta altrove nello specchio, un avviso offre **Usa qui**.
  Durante un aggiornamento firmware o un backup il pulsante non è disponibile.
- Avviso chiaro quando l'antenna ha esaurito i suoi 4 collegamenti.
- Accesso automatico facoltativo, spento all'inizio. Leggi prima le avvertenze nel
  README.
- Scelta tra più antenne.
- Pagina "L'antenna non risponde", che riapre la console da sola.
- Italiano, inglese e tedesco. Nuova icona nella barra laterale.
- Il registro indica chi ha chiuso la console e dopo quanto tempo.

**English**

- The mirror uses **a single connection** per dongle.
- If you lose the network, the connection is freed within about 30 seconds. It could
  previously stay taken for hours.
- If the console is already open elsewhere in the mirror, a notice offers **Use
  here**. The button is not available during a firmware update or a backup.
- Clear notice when the dongle has run out of its 4 connections.
- Optional automatic login, off by default. Read the warnings in the README first.
- Choice among several dongles.
- "The dongle is not responding" page, which reopens the console by itself.
- Italian, English and German. New sidebar icon.
- The log tells who closed the console and after how long.

## 0.1.0

Prima versione sperimentale / First experimental version

- Rilevamento automatico dell'antenna / Automatic dongle discovery
- Specchio della console web tramite Ingress / Web console mirror through Ingress
