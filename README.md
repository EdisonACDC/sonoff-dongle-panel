# Zigbee Dongle Panel

[Italiano](#italiano) · [English](#english)

[![Add this repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_store.svg)](https://my.home-assistant.io/redirect/supervisor_store/?repository_url=https%3A%2F%2Fgithub.com%2FEdisonACDC%2Fsonoff-dongle-panel)

## Italiano

> ⚠️ **Versione sperimentale, in prova.** Non usarla su un'antenna che non puoi
> raggiungere di persona.

Raccoglie in un'unica pagina di Home Assistant le tue antenne Zigbee di rete e apre
la console web originale di quelle SONOFF. Funziona tramite Ingress, quindi è pensata
per l'uso sia in casa sia da fuori con Nabu Casa, senza VPN e senza aprire porte.

- **Le tue antenne**: marca, modello, nome, IP e stato. L'elenco si aggiorna da solo.
- Trova le antenne da sola, senza scrivere l'IP.
- Mostra la console SONOFF originale: non cambia aspetto o funzioni. In alto aggiunge
  solo una barra con **← Antenne**, per tornare all'elenco.
- Il login si fa nella console. L'accesso automatico è facoltativo e spento
  all'inizio.
- Usa un solo collegamento per antenna: se la console è già aperta in un'altra
  finestra, puoi passare qui con **Usa qui**.

| Modello | Nell'elenco | Console qui | Stato |
|---|---|---|---|
| SONOFF Dongle-M (Dongle Max) | Sì | Sì | In prova |
| SONOFF Dongle-MP10 | Sì | Sì | Non ancora verificato |
| SMLIGHT SLZB | Sì | Non ancora | In prova |

Per le SMLIGHT l'elenco offre due pulsanti:

- **Gestisci in Home Assistant** apre l'integrazione SMLIGHT, con riavvio e
  aggiornamenti. L'integrazione va aggiunta a parte.
- **Apri pagina** apre la pagina dell'antenna in una nuova scheda, solo da casa o con
  VPN.

**Progetto non ufficiale, non affiliato a SONOFF o SMLIGHT.** I marchi sono dei
rispettivi proprietari.

> L'app prima si chiamava *SONOFF Dongle Panel*. L'indirizzo del repository è rimasto
> lo stesso, quindi non serve reinstallarla.

### Installazione

Servono Home Assistant OS 2026.12 o più recente e un account amministratore.

1. Premi il pulsante in alto e conferma l'aggiunta del repository. In
   alternativa: **Impostazioni → App → App store → ⋮ → Repository** e incolla
   `https://github.com/EdisonACDC/sonoff-dongle-panel`.
2. Cerca **Zigbee Dongle Panel** nello store e premi **Installa**. Home Assistant
   costruisce l'app sul posto: può richiedere qualche minuto.
3. Premi **Avvia** e attiva **Mostra nella barra laterale**.
4. Apri **Antenne Zigbee** dalla barra laterale.

Se un'antenna SONOFF non viene trovata, puoi scriverne il nome o l'IP nell'opzione
`host`. Se la compili, l'app usa solo quell'indirizzo e nell'elenco vedi solo quella.

### Prima di usarla

- **Dalla console si può cambiare tutto**, compresi firmware e modalità. Un errore
  può fermare l'intera rete Zigbee.
- **Aggiorna il firmware solo da un PC con rete stabile e con qualcuno sul posto,
  mai dal telefono.** Il file passa dal tuo browser: se la connessione cade,
  l'aggiornamento si interrompe. Fai prima un backup. Il pulsante **← Antenne** non lo
  interrompe, ma chiudere la pagina o passare a un'altra voce di Home Assistant sì.
- **L'antenna accetta solo 4 collegamenti alla console**, compresi quelli aperti
  direttamente sul suo indirizzo. Chiudi le pagine che non usi.
- **Login condiviso, non ancora verificato.** L'antenna vede tutti gli accessi
  dal pannello come provenienti da Home Assistant. Se ricordasse il login in base
  all'IP, un altro amministratore potrebbe trovare la console già aperta. Il
  pannello è visibile solo agli amministratori.

### Accesso automatico (facoltativo)

Vale solo per le antenne SONOFF. Se la console torna spesso alla pagina della password, l'app può rifare il login
da sola. Nell'opzione **Accesso automatico** aggiungi una voce con:

- `dongle`: il nome dell'antenna come appare nel registro dell'app, per esempio
  `Dongle-M_1A2B`. Se usi l'opzione `host`, scrivi lo stesso valore di `host`.
- `password`: la password della console.

Prima di attivarlo, considera che:

- **ogni amministratore di Home Assistant entrerà nella console senza password**;
- **la password è salvata nelle opzioni dell'app e finisce nei backup di Home
  Assistant**. Proteggi i backup;
- Home Assistant può controllare se la password è tra quelle rubate, inviando a
  haveibeenpwned.com solo i primi 5 caratteri della sua impronta;
- l'antenna è riconosciuta dal nome che annuncia nella rete di casa.

La password resta nell'app: non arriva al browser, ai log o ad altre antenne. Non
viene inviata nemmeno all'antenna, che riceve solo la risposta calcolata. Se due
antenne hanno lo stesso nome, l'accesso automatico non parte.

L'app fa **un solo tentativo** ogni volta che apri la console. Se l'antenna
scollega, rifà il login una volta; se succede di nuovo entro 10 minuti, mostra la
pagina della password. Una password rifiutata non viene più provata fino al riavvio
dell'app.

### Permessi e privacy

- **Perché serve `homeassistant_api`:** Home Assistant conosce già i dispositivi
  annunciati in rete. L'app gli chiede solo questo elenco, con il comando
  `zeroconf/subscribe_discovery`. Così non serve l'accesso diretto alla rete
  (`host_network`). Il permesso tecnicamente consente molto di più, ma l'app non
  fa altre richieste. Il token resta nell'app: non viene inviato al browser o
  all'antenna, né scritto nei log.
- L'app contatta solo le antenne trovate, o quella scritta in `host`, sulla porta
  web. Non usa mai le porte 6638 e 7638, riservate alla rete Zigbee.
- Mentre l'elenco è aperto, controlla se le antenne rispondono, al massimo ogni 15
  secondi. Alle SMLIGHT non invia alcuna richiesta: prova solo ad aprire e chiudere il
  collegamento.
- La console SONOFF scarica lingue e firmware da `dongle-ota.sonoff.co`. È il tuo
  browser a farlo, quindi quel server può vedere l'indirizzo da cui apri Home
  Assistant, compreso quello di Nabu Casa.

### ☕ Offrimi un caffè

Se il progetto ti è utile: <https://ko-fi.com/edisonacdc>

---

## English

> ⚠️ **Experimental version, under test.** Do not use it on a dongle you cannot
> physically reach.

Brings your network Zigbee dongles together on one Home Assistant page and opens the
original web console of the SONOFF ones. It works through Ingress, so it is meant for
use both at home and remotely with Nabu Casa, with no VPN and no open ports.

- **Your dongles**: brand, model, name, IP and status. The list updates by itself.
- Finds the dongles by itself, no IP address needed.
- Shows the original SONOFF console: look and features are unchanged. It only adds a
  bar at the top with **← Dongles**, to return to the list.
- You log in on the console. Automatic login is optional and off by default.
- Uses a single connection per dongle: if the console is already open in another
  window, you can switch with **Use here**.

| Model | In the list | Console here | Status |
|---|---|---|---|
| SONOFF Dongle-M (Dongle Max) | Yes | Yes | Under test |
| SONOFF Dongle-MP10 | Yes | Yes | Not verified yet |
| SMLIGHT SLZB | Yes | Not yet | Under test |

For SMLIGHT dongles the list offers two buttons:

- **Manage in Home Assistant** opens the SMLIGHT integration, with restart and updates.
  The integration must be added separately.
- **Open page** opens the dongle's page in a new tab, only from home or with a VPN.

**Unofficial project, not affiliated with SONOFF or SMLIGHT.** Trademarks belong to
their respective owners.

> The app was previously called *SONOFF Dongle Panel*. The repository address is
> unchanged, so there is no need to reinstall it.

### Installation

You need Home Assistant OS 2026.12 or newer and an administrator account.

1. Press the button at the top and confirm adding the repository. Alternatively:
   **Settings → Apps → App store → ⋮ → Repositories** and paste
   `https://github.com/EdisonACDC/sonoff-dongle-panel`.
2. Find **Zigbee Dongle Panel** in the store and press **Install**. Home Assistant
   builds the app locally, which can take a few minutes.
3. Press **Start** and enable **Show in sidebar**.
4. Open **Antenne Zigbee** from the sidebar.

If a SONOFF dongle is not found, you can enter its name or IP address in the `host`
option. When it is set, the app uses only that address and lists only that dongle.

### Before you use it

- **Everything can be changed from the console**, including firmware and mode. A
  mistake can stop your whole Zigbee network.
- **Update firmware only from a PC with a stable connection and someone on site,
  never from a phone.** The file goes through your browser: if the connection
  drops, the update is interrupted. Make a backup first. The **← Dongles** button does
  not interrupt it, but closing the page or opening another Home Assistant page does.
- **The dongle accepts only 4 console connections**, including those opened directly
  on its address. Close the pages you do not use.
- **Shared login, not verified yet.** The dongle sees every access from the panel
  as coming from Home Assistant. If it remembered logins by IP address, another
  administrator could find the console already open. The panel is only shown to
  administrators.

### Automatic login (optional)

SONOFF dongles only. If the console often returns to the password page, the app can log in again by
itself. In the **Automatic login** option add an entry with:

- `dongle`: the dongle's name as shown in the app's log, for example
  `Dongle-M_1A2B`. If you use the `host` option, enter the same value as `host`.
- `password`: the console password.

Before enabling it, consider that:

- **every Home Assistant administrator will enter the console without a password**;
- **the password is stored in the app's options and is included in Home Assistant
  backups**. Protect your backups;
- Home Assistant may check whether the password is a leaked one, sending only the
  first 5 characters of its hash to haveibeenpwned.com;
- the dongle is recognised by the name it announces on your home network.

The password stays in the app: it never reaches the browser, the logs or other
dongles. It is not even sent to the dongle, which only receives the computed answer.
If two dongles have the same name, automatic login does not start.

The app makes **one single attempt** each time you open the console. If the dongle
disconnects, it logs in again once; if that happens again within 10 minutes, it
shows the password page. A refused password is not tried again until the app is
restarted.

### Permissions and privacy

- **Why `homeassistant_api` is needed:** Home Assistant already knows the devices
  announced on the network. The app only asks for that list, using the
  `zeroconf/subscribe_discovery` command, which avoids direct network access
  (`host_network`). The permission technically allows much more, but the app makes
  no other request. The token stays in the app: it is never sent to the browser or
  the dongle, nor written to the logs.
- The app only contacts the dongles it found, or the one set in `host`, on their web
  port. It never uses ports 6638 and 7638, which belong to the Zigbee network.
- While the list is open, it checks whether the dongles respond, at most every 15
  seconds. It sends no request to SMLIGHT dongles: it only tries to open and close a
  connection.
- The SONOFF console downloads languages and firmware from `dongle-ota.sonoff.co`.
  Your browser does this, so that server can see the address you use to open Home
  Assistant, including a Nabu Casa one.

### ☕ Buy me a coffee

If you find this project useful: <https://ko-fi.com/edisonacdc>

## License

[MIT](LICENSE)
