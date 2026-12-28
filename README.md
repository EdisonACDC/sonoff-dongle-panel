# SONOFF Dongle Panel

[Italiano](#italiano) · [English](#english)

[![Add this repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_store.svg)](https://my.home-assistant.io/redirect/supervisor_store/?repository_url=https%3A%2F%2Fgithub.com%2FEdisonACDC%2Fsonoff-dongle-panel)

## Italiano

> ⚠️ **Versione sperimentale, in prova.** Non usarla su un'antenna che non puoi
> raggiungere di persona.

Apre la console web originale dell'antenna SONOFF di rete dentro Home Assistant,
dalla barra laterale. Funziona tramite Ingress, quindi è pensata per l'uso sia in
casa sia da fuori con Nabu Casa, senza VPN e senza aprire porte.

- Trova l'antenna da sola, senza scrivere l'IP.
- Mostra la console originale: non cambia aspetto o funzioni.
- Il login si fa nella console: l'app non chiede e non salva la password.

| Modello | Stato |
|---|---|
| Dongle-M (Dongle Max) | In prova |
| Dongle-MP10 | Previsto, non ancora verificato |

**Progetto non ufficiale, non affiliato a SONOFF.** SONOFF è un marchio del
rispettivo proprietario.

### Installazione

Servono Home Assistant OS 2026.12 o più recente e un account amministratore.

1. Premi il pulsante in alto e conferma l'aggiunta del repository. In
   alternativa: **Impostazioni → App → App store → ⋮ → Repository** e incolla
   `https://github.com/EdisonACDC/sonoff-dongle-panel`.
2. Cerca **SONOFF Dongle Panel** nello store e premi **Installa**. Home Assistant
   costruisce l'app sul posto: può richiedere qualche minuto.
3. Premi **Avvia** e attiva **Mostra nella barra laterale**.
4. Apri **Antenna SONOFF** dalla barra laterale.

Se l'antenna non viene trovata, puoi scriverne il nome o l'IP nell'opzione
`host`. Se la compili, l'app usa solo quell'indirizzo.

### Prima di usarla

- **Dalla console si può cambiare tutto**, compresi firmware e modalità. Un errore
  può fermare l'intera rete Zigbee.
- **Aggiorna il firmware solo da un PC con rete stabile e con qualcuno sul posto,
  mai dal telefono.** Il file passa dal tuo browser: se la connessione cade,
  l'aggiornamento si interrompe. Fai prima un backup.
- **Login condiviso, non ancora verificato.** L'antenna vede tutti gli accessi
  dal pannello come provenienti da Home Assistant. Se ricordasse il login in base
  all'IP, un altro amministratore potrebbe trovare la console già aperta. Il
  pannello è visibile solo agli amministratori.

### Permessi e privacy

- **Perché serve `homeassistant_api`:** Home Assistant conosce già i dispositivi
  annunciati in rete. L'app gli chiede solo questo elenco, con il comando
  `zeroconf/subscribe_discovery`. Così non serve l'accesso diretto alla rete
  (`host_network`). Il permesso tecnicamente consente molto di più, ma l'app non
  fa altre richieste. Il token resta nell'app: non viene inviato al browser o
  all'antenna, né scritto nei log.
- L'app contatta solo l'antenna trovata, o quella scritta in `host`, sulla porta
  web. Non usa mai la porta 6638, riservata alla rete Zigbee.
- La console SONOFF scarica lingue e firmware da `dongle-ota.sonoff.co`. È il tuo
  browser a farlo, quindi quel server può vedere l'indirizzo da cui apri Home
  Assistant, compreso quello di Nabu Casa.

### ☕ Offrimi un caffè

Se il progetto ti è utile: <https://ko-fi.com/edisonacdc>

---

## English

> ⚠️ **Experimental version, under test.** Do not use it on a dongle you cannot
> physically reach.

Opens the original web console of a SONOFF network dongle inside Home Assistant,
from the sidebar. It works through Ingress, so it is meant for use both at home
and remotely with Nabu Casa, with no VPN and no open ports.

- Finds the dongle by itself, no IP address needed.
- Shows the original console: look and features are unchanged.
- You log in on the console: the app never asks for or stores the password.

| Model | Status |
|---|---|
| Dongle-M (Dongle Max) | Under test |
| Dongle-MP10 | Planned, not verified yet |

**Unofficial project, not affiliated with SONOFF.** SONOFF is a trademark of its
respective owner.

### Installation

You need Home Assistant OS 2026.12 or newer and an administrator account.

1. Press the button at the top and confirm adding the repository. Alternatively:
   **Settings → Apps → App store → ⋮ → Repositories** and paste
   `https://github.com/EdisonACDC/sonoff-dongle-panel`.
2. Find **SONOFF Dongle Panel** in the store and press **Install**. Home Assistant
   builds the app locally, which can take a few minutes.
3. Press **Start** and enable **Show in sidebar**.
4. Open **Antenna SONOFF** from the sidebar.

If the dongle is not found, you can enter its name or IP address in the `host`
option. When it is set, the app uses only that address.

### Before you use it

- **Everything can be changed from the console**, including firmware and mode. A
  mistake can stop your whole Zigbee network.
- **Update firmware only from a PC with a stable connection and someone on site,
  never from a phone.** The file goes through your browser: if the connection
  drops, the update is interrupted. Make a backup first.
- **Shared login, not verified yet.** The dongle sees every access from the panel
  as coming from Home Assistant. If it remembered logins by IP address, another
  administrator could find the console already open. The panel is only shown to
  administrators.

### Permissions and privacy

- **Why `homeassistant_api` is needed:** Home Assistant already knows the devices
  announced on the network. The app only asks for that list, using the
  `zeroconf/subscribe_discovery` command, which avoids direct network access
  (`host_network`). The permission technically allows much more, but the app makes
  no other request. The token stays in the app: it is never sent to the browser or
  the dongle, nor written to the logs.
- The app only contacts the dongle it found, or the one set in `host`, on its web
  port. It never uses port 6638, which belongs to the Zigbee network.
- The SONOFF console downloads languages and firmware from `dongle-ota.sonoff.co`.
  Your browser does this, so that server can see the address you use to open Home
  Assistant, including a Nabu Casa one.

### ☕ Buy me a coffee

If you find this project useful: <https://ko-fi.com/edisonacdc>

## License

[MIT](LICENSE)
