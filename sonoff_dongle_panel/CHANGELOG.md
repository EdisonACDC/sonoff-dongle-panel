# Changelog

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
