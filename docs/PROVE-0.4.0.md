# Prove della versione 0.4.0: console SMLIGHT

L'antenna gestisce la tua rete Zigbee. Fai le prove **nell'ordine**, da casa e con un
PC. Se qualcosa non torna, premi **← Antenne** e fermati.

- Segna solo **sì** o **no**.
- Non inviare password, chiavi di rete, valori dei cookie, backup o schermate con questi
  dati.
- **Non provare** aggiornamenti firmware, ripristino di backup, cambio di modalità,
  scansioni o reset.

## 0. Prima di iniziare

| Controllo | Esito |
|---|---|
| Ho un backup recente di Zigbee2MQTT | |
| I dispositivi Zigbee rispondono | |
| Nella console dell'antenna la versione è 3.4.x | |

## 1. Sola lettura, da PC in casa

| Prova | Esito |
|---|---|
| Sulla scheda SLZB ci sono **Apri console** e **Gestisci** | |
| **Gestisci** apre ancora l'integrazione SMLIGHT | |
| **Apri console** mostra la console, o la sua pagina di login | |
| Le pagine del menu si aprono (solo guardare, senza salvare) | |
| In "Z2M e ZHA" compare l'IP dell'antenna, non quello di Home Assistant | |
| L'uptime avanza e i dati si aggiornano da soli | |
| Ricaricando la pagina, la console torna | |
| **← Antenne** riporta all'elenco | |
| Se c'è la pagina OTBR, compare l'avviso in alto | |
| È comparso l'avviso "richiesta bloccata"? In quale pagina? | |
| I dispositivi Zigbee rispondono ancora | |

## 2. Da fuori casa

Ripeti con Nabu Casa, dal PC e poi dal telefono in rete mobile. Solo lettura.

| Prova | PC, Nabu Casa | Telefono, rete mobile |
|---|---|---|
| La console si apre | | |
| Cambio pagina | | |
| I dati si aggiornano da soli | | |
| **← Antenne** funziona | | |

## 3. Una sola console

| Prova | Esito |
|---|---|
| Con la console aperta sul PC, dal telefono compare **Usa qui** | |
| Premendo **Usa qui**, il PC mostra che la console è aperta altrove | |

## 4. Login e utenti separati

Solo se la console ha una password. Non sbagliarla più volte: l'antenna può bloccare i
tentativi.

| Prova | Esito |
|---|---|
| Il login funziona attraverso Home Assistant | |
| Tornando all'elenco e riaprendo, la password serve ancora? | |
| Un **altro amministratore** apre la console: gli viene chiesta la password? | |
| Oppure vede "L'antenna ha già un accesso attivo"? | |
| L'uscita dalla console riporta al login | |

Se l'altro amministratore entra **senza password e senza avviso**, fermati e scrivimelo:
è il punto più importante di queste prove.

## 5. Backup, solo download

| Prova | Esito |
|---|---|
| Il download del backup crea un file | |
| Il file ha circa la stessa dimensione di quello scaricato dalla pagina diretta | |

Il backup può contenere password e chiavi: non inviarlo a nessuno.

## 6. Una modifica innocua

Per esempio spegni e riaccendi i LED. Non toccare rete, modalità, radio o sicurezza.

| Prova | Esito |
|---|---|
| La modifica viene salvata | |
| Nel registro dell'antenna compare **una volta sola** | |
| Rimetto il valore di prima | |

## 7. Riavvio, per ultimo

La rete Zigbee si ferma per un momento. Fallo da casa e solo se tutto il resto è andato
bene.

| Prova | Esito |
|---|---|
| L'antenna si riavvia **una volta sola** | |
| La console torna dopo il riavvio | |
| Zigbee2MQTT si ricollega | |
| I dispositivi Zigbee rispondono | |

## Se qualcosa non funziona

Copia le ultime righe da **Impostazioni → App → Remote Dongle Mirror → Registro**.
Prima di inviarle, togli indirizzi IP e nomi che non vuoi mostrare.
