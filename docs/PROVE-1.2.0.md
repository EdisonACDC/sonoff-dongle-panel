# Prove a mano della 1.2.0 (Analisi radio)

Da fare su almeno due Home Assistant diversi, prima di pubblicare. L'analisi legge soltanto: non ferma
Zigbee e non contatta le antenne.

## Installare la copia di prova

1. Copia la cartella `prova-locale/sonoff_dongle_panel` in `addons` di Home Assistant, con Samba.
2. **Impostazioni > App > Installa app**, menu ⋮, **Controlla aggiornamenti**. Apri **Remote Dongle
   Mirror (prova)** tra le app locali e installala. Si affianca a quella ufficiale.
3. Nella scheda dell'app controlla che il ruolo richiesto sia `manager`.
4. Non aprire la stessa console nelle due app insieme.

## Prove

1. **Cosa posso analizzare qui:** antenne, chi le usa, canale e scheda Wi-Fi sono giusti. Ciò che manca
   ha un motivo vero.
2. **Canale Zigbee, chip e firmware** sono uguali a quelli di Zigbee2MQTT o ZHA.
3. **Avvia l'analisi:** finisce in circa un minuto. Intanto comanda una luce Zigbee: risponde.
4. **Reti Wi-Fi:** nomi e canali corrispondono a quelli del router o di un'app sul telefono.
5. **Errori:** il periodo indicato corrisponde al registro di Zigbee2MQTT. Cerca a mano `NO_ROUTE` nel
   registro e confronta il numero.
6. **Senza scheda Wi-Fi:** la pagina lo dice e accetta canale e larghezza scritti a mano.
7. **Telefono e remoto:** apri la pagina dall'app di Home Assistant, anche fuori casa.
8. **Utente non amministratore:** non entra.
9. **Registro dell'app:** nessun nome di rete, dispositivo, token o password.
10. **Console:** SONOFF e SMLIGHT si aprono come prima.

Annota qui sotto, per ogni istanza: architettura, chi usa la radio, chip, scheda Wi-Fi sì/no, esito.
Dopo una prova riuscita la famiglia del chip si può aggiungere a `TESTED` in `radio.py`, e sparisce
"Sperimentale".

| Istanza | Architettura | Radio | Chip | Wi-Fi | Esito |
|---|---|---|---|---|---|
| | | | | | |
