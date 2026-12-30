# Prove a mano della 1.2.1 (Analisi radio)

La copia da installare si prepara come nella [guida della 1.2.0](PROVE-1.2.0.md). L'analisi legge
soltanto: non ferma Zigbee. Alle antenne SMLIGHT chiede solo il nome del chip (`/ha_info`).

1. **Chip:** con SLZB-06 la pagina mostra `CC2652P`, e `ZStack3x0` come tipo di firmware. Se compare
   "non rilevato", controlla se la console dell'antenna ha una password.
2. **Riavvio:** la data indicata è quella dell'ultimo avvio nel registro di Zigbee2MQTT.
3. **Senza errori nuovi:** compare "Nessun errore da ..." con la durata. Sotto le 24 ore c'è anche
   "Troppo presto per dire che è risolto". Gli errori vecchi sono in **Storico**.
4. **Dopo 24 ore:** l'avviso scompare.
5. **Wi-Fi "Sconosciuta":** i suoi consigli sono sotto "Da provare se gli errori tornano".
6. **Avvisi ember:** con SLZB-MR3 le righe "Received network/route error" sono in **Avvisi di rete**, non
   tra gli errori.
7. **Le tue reti:** il grafico mostra ogni Zigbee e Thread sul canale giusto. Con canali uguali o vicini
   c'è un avviso.
8. **ZHA:** i dispositivi non raggiungibili sono gli stessi che vedi in ZHA. "Errori" è parziale.
9. **Chip:** con ZHA e Dongle-M compare "non rilevato", e `ezsp` come tipo di firmware.
10. **Wi-Fi a mano, senza scheda Wi-Fi:** con larghezza "Non lo so" la tabella indica "20 o 40 MHz".
11. **Console:** SONOFF e SMLIGHT si aprono come prima.
