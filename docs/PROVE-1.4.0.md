# Prove a mano della 1.4.0 (Memoria degli errori)

La copia da installare si prepara come nella [guida della 1.2.0](PROVE-1.2.0.md). L'app legge soltanto.

1. **Primo avvio:** il riquadro dice "Raccolgo dati da X ore", con le ore che il registro copre già.
2. **Pagina chiusa:** dopo qualche ora riaprila. Le ore sono aumentate e non ci sono "Dati mancanti".
3. **Riavvio dell'app:** ore ed errori restano gli stessi. Nessun errore è contato due volte.
4. **App spenta mezz'ora:** alla riapertura recupera le righe che sono ancora nel registro. Se non ci sono
   più, dice "Mancano dei dati" e il riquadro non è verde.
5. **Verde:** dopo 24 ore senza errori e senza interruzioni, con Zigbee2MQTT. Con ZHA resta grigio.
6. **Chip:** prima dell'analisi dice "avvia l'analisi per rilevarlo". Dopo l'analisi e un riavvio dell'app
   il chip c'è ancora.
7. **Dispositivi senza nome:** accanto a 0x... c'è il modello, per esempio TRVZB.
8. **Carico:** Home Assistant non rallenta.
