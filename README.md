# Remote Dongle Mirror

**La console della tua antenna in Home Assistant, a casa e da remoto**<br>
**Your dongle's console in Home Assistant, at home and remotely**

[Italiano](#italiano) · [English](#english)

[![Add this repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_store.svg)](https://my.home-assistant.io/redirect/supervisor_store/?repository_url=https%3A%2F%2Fgithub.com%2FEdisonACDC%2Fsonoff-dongle-panel)

## Italiano

> **Prova e licenza.** L'app si prova per 10 giorni, poi serve una **licenza a prezzo
> libero, da 5 euro**. Si paga una volta sola. A prova finita vedi ancora l'elenco e lo stato delle antenne, ma
> per aprire una nuova console serve la licenza. **Il blocco parte dalla versione 1.0.0**,
> che darà a tutti 10 nuovi giorni: fino ad allora la console si apre sempre.
> L'antenna e la rete Zigbee non vengono mai toccate.

> ⚠️ **Versione sperimentale, in prova.** Non usarla su un'antenna che non puoi
> raggiungere di persona.

Raccoglie in un'unica pagina di Home Assistant le tue antenne Zigbee di rete e apre
la loro console web originale. Vedi i [modelli compatibili](#modelli-compatibili).

**Da fuori casa serve un accesso remoto a Home Assistant**, per esempio Nabu Casa. L'app non lo
fornisce: si apre dentro Home Assistant, quindi funziona da remoto se Home Assistant è già
raggiungibile da fuori. Non devi aprire porte verso l'antenna.

- **Le tue antenne**: marca, modello, nome, IP e stato. L'elenco si aggiorna da solo.
- Trova le antenne da sola, senza scrivere l'IP.
- Mostra la console originale: non cambia aspetto o funzioni. In alto aggiunge
  solo una barra con **← Antenne**, per tornare all'elenco.
- Il login si fa nella console. L'accesso automatico è facoltativo, spento
  all'inizio e solo per SONOFF.
- Tiene aperta una sola console per antenna: se la console è già aperta in un'altra
  finestra, puoi passare qui con **Usa qui**.

### Modelli compatibili

**Progetto non ufficiale, non affiliato a SONOFF o SMLIGHT.** I marchi sono dei
rispettivi proprietari e servono solo a indicare i modelli compatibili.

| Modello | Nell'elenco | Console qui | Stato |
|---|---|---|---|
| SONOFF Dongle-M (Dongle Max) | Sì | Sì | In prova |
| SONOFF Dongle-MP10 | Sì | Sì | Non ancora verificato |
| SMLIGHT SLZB con SLZB-OS 3.4 | Sì | Sì | Nuovo, in prova |
| SMLIGHT SLZB con altre versioni | Sì | No | Avviso con "Gestisci" e "Apri pagina" |

### Antenne SMLIGHT

- **Apri console** mostra la console originale, anche da fuori casa.
- **Gestisci** apre l'integrazione SMLIGHT di Home Assistant, che va aggiunta a parte.
- **Solo SLZB-OS 3.4.** La 3.5.0 cambia interfaccia: se aggiorni l'antenna, qui vedrai un
  avviso finché l'app non sarà adattata.
- **Ogni comando parte una volta sola.** Se manca la risposta, l'app non riprova e ti
  avvisa che il comando potrebbe essere già partito: controlla prima di ripeterlo.
- **Non disponibili qui**, con un avviso: OTBR (Thread), assistente AI, editor avanzato
  degli script e pagine delle app installate sull'antenna. Aprile da casa.
- **File fino a 16 MB**, il limite di Home Assistant.
- **Login separato** per ogni amministratore. Se l'antenna non distingue gli utenti, l'app
  permette un solo accesso alla volta e lo segnala. Non è ancora verificato quale dei due
  casi valga.

> L'app prima si chiamava *Zigbee Dongle Panel*, e all'inizio *SONOFF Dongle Panel*.
> L'indirizzo del repository è rimasto lo stesso: non serve reinstallarla, e licenza e codice
> restano validi.

### Prova e licenza

- Un riquadro sopra l'elenco dice se la prova è in corso, se è finita o se la licenza è
  attiva. **Ottieni la licenza** apre la pagina per acquistarla e inserirla, in 3 passi.
- **Ogni licenza vale per un solo Home Assistant**, riconosciuto da un codice casuale come
  `0123-4567-89AS`. Il codice non contiene dati della casa o della rete.
- Si acquista su <https://ko-fi.com/edisonacdc>, a prezzo libero da 5 euro, una volta sola. Poi l'app prepara un'email con il codice già
  scritto: aggiungi il tuo nome e la invii tu. L'app non invia nulla da sola. Se l'email non si
  apre, c'è **Copia il testo**.
- **Apri con Gmail** (dalla 0.5.5) prepara la stessa email in Gmail, nel browser. È pensato per
  il computer. Se lo premi, indirizzo, oggetto e testo con il codice passano a Google già
  all'apertura, prima dell'invio.
- La chiave arriva per email, di solito entro 24 ore.
- **Usa l'app per altri 3 giorni** compare a prova finita e si può usare una volta sola,
  mentre aspetti la chiave.
- Una console già aperta, un aggiornamento o un backup non vengono mai interrotti.
- **Nessun server e nessuna telemetria**: la chiave viene controllata nell'app, senza
  inviare dati.
- Il codice, la data della prova e la licenza sono salvati nei dati dell'app e nella sua cartella di
  configurazione, quindi finiscono anche nei backup di Home Assistant. Se disinstalli
  l'app, i dati vengono cancellati ma la cartella resta, a meno che tu scelga di eliminarla.
  Reinstallando, la prova quindi non riparte e codice e licenza non si perdono.
- Se elimini anche la cartella, il codice cambia e la chiave non vale più. Se passi a un
  computer nuovo, ripristina un backup di Home Assistant che comprende l'app: codice e
  licenza restano gli stessi.

### Installazione

Servono Home Assistant OS 2026.12 o più recente e un account amministratore.

1. Premi il pulsante in alto e conferma l'aggiunta del repository. In
   alternativa: **Impostazioni → App → App store → ⋮ → Repository** e incolla
   `https://github.com/EdisonACDC/sonoff-dongle-panel`.
2. Cerca **Remote Dongle Mirror** nello store e premi **Installa**. Home Assistant
   scarica l'app già pronta.
3. Premi **Avvia** e attiva **Mostra nella barra laterale**.
4. Apri **Remote Dongle Mirror** dalla barra laterale.

Se un'antenna SONOFF non viene trovata, puoi scriverne il nome o l'IP nell'opzione
`host`. Se la compili, l'app usa solo quell'indirizzo e nell'elenco vedi solo quella.

### Prima di usarla

- **Dalla console si può cambiare tutto**, compresi firmware e modalità. Un errore
  può fermare l'intera rete Zigbee.
- **Aggiorna il firmware solo da un PC con rete stabile e con qualcuno sul posto,
  mai dal telefono.** Il file passa dal tuo browser: se la connessione cade,
  l'aggiornamento si interrompe. Fai prima un backup. Il pulsante **← Antenne** non lo
  interrompe, ma chiudere la pagina o passare a un'altra voce di Home Assistant sì.
- **SONOFF: l'antenna accetta solo 4 collegamenti alla console**, compresi quelli aperti
  direttamente sul suo indirizzo. Chiudi le pagine che non usi.
- **SONOFF: login condiviso, non ancora verificato.** L'antenna vede tutti gli accessi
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
- **`app_config`** (dalla 0.5.0): l'app può scrivere nella propria cartella di
  configurazione, solo per codice, data della prova e licenza. Non vede quelle delle altre app.
- L'immagine dell'app si scarica da GitHub, che conta i download in modo anonimo.
- L'app contatta solo le antenne trovate, o quella scritta in `host`, sulla porta
  web. Non usa mai le porte 6638 e 7638, riservate alla rete Zigbee.
- Mentre l'elenco è aperto, controlla se le antenne rispondono, al massimo ogni 15
  secondi. Alle SMLIGHT non invia richieste: prova solo ad aprire e chiudere il
  collegamento.
- **SMLIGHT:** quando apri la console, l'app legge la pagina iniziale e tre file per
  riconoscere la versione. Poi inoltra solo ciò che fa la console aperta. Non passa
  all'antenna cookie, token o intestazioni di Home Assistant. La sessione dell'antenna
  resta nella memoria dell'app e si perde quando la riavvii.
- La console SONOFF scarica lingue e firmware da `dongle-ota.sonoff.co`. È il tuo
  browser a farlo, quindi quel server può vedere l'indirizzo da cui apri Home
  Assistant, compreso quello di Nabu Casa. Lo stesso vale per la console SMLIGHT, che
  usa `updates.smlight.tech`, `raw.githubusercontent.com` e `ipwho.is`.

### ☕ Offrimi un caffè

Se il progetto ti è utile: <https://ko-fi.com/edisonacdc>

---

## English

> **Trial and license.** You can try the app for 10 days, then you need a **pay what you
> want license, from 5 euros**. You pay only once. After the trial you still see the list and the status of
> your dongles, but opening a new console requires the license. **The lock starts with
> version 1.0.0**, which will give everyone 10 new days: until then the console always
> opens. The dongle and the Zigbee network are never touched.

> ⚠️ **Experimental version, under test.** Do not use it on a dongle you cannot
> physically reach.

Brings your network Zigbee dongles together on one Home Assistant page and opens the
their original web console. See the [compatible models](#compatible-models).

**Away from home you need remote access to Home Assistant**, for example Nabu Casa. The app does
not provide it: it opens inside Home Assistant, so it works remotely if Home Assistant can already
be reached from outside. You do not have to open any port to the dongle.

- **Your dongles**: brand, model, name, IP and status. The list updates by itself.
- Finds the dongles by itself, no IP address needed.
- Shows the original console: look and features are unchanged. It only adds a
  bar at the top with **← Dongles**, to return to the list.
- You log in on the console. Automatic login is optional, off by default and for
  SONOFF only.
- Keeps a single console open per dongle: if the console is already open in another
  window, you can switch with **Use here**.

### Compatible models

**Unofficial project, not affiliated with SONOFF or SMLIGHT.** Trademarks belong to
their respective owners and are only used to name the compatible models.

| Model | In the list | Console here | Status |
|---|---|---|---|
| SONOFF Dongle-M (Dongle Max) | Yes | Yes | Under test |
| SONOFF Dongle-MP10 | Yes | Yes | Not verified yet |
| SMLIGHT SLZB with SLZB-OS 3.4 | Yes | Yes | New, under test |
| SMLIGHT SLZB with other versions | Yes | No | Notice with "Manage" and "Open page" |

### SMLIGHT dongles

- **Open console** shows the original console, also away from home.
- **Manage** opens the SMLIGHT integration of Home Assistant, to be added separately.
- **SLZB-OS 3.4 only.** Version 3.5.0 changes the interface: if you update the dongle, you
  will see a notice here until the app is adapted.
- **Each command is sent once.** If the answer is missing, the app does not try again and
  warns you that the command may already have been carried out: check before repeating it.
- **Not available here**, with a notice: OTBR (Thread), AI assistant, advanced script
  editor and pages of apps installed on the dongle. Open them from home.
- **Files up to 16 MB**, the limit of Home Assistant.
- **Separate login** for each administrator. If the dongle cannot tell users apart, the app
  allows one login at a time and says so. It is not verified yet which case applies.

> The app was previously called *Zigbee Dongle Panel*, and at first *SONOFF Dongle Panel*.
> The repository address is unchanged: there is no need to reinstall it, and license and code
> stay valid.

### Trial and license

- A box above the list tells whether the trial is in progress, has ended or the license is
  active. **Get the license** opens the page to buy it and enter it, in 3 steps.
- **Each license is valid for one Home Assistant only**, recognised by a random code such as
  `0123-4567-89AS`. The code contains no data about your home or network.
- You can buy it at <https://ko-fi.com/edisonacdc>, pay what you want from 5 euros, only once. Then the app prepares an e-mail with the
  code already written: you add your name and send it. The app sends nothing by itself. If the
  e-mail does not open, use **Copy the text**.
- **Open with Gmail** (from 0.5.5) prepares the same e-mail in Gmail, in the browser. It is
  meant for computers. If you press it, address, subject and text with the code are passed to
  Google as soon as it opens, before sending.
- The key arrives by e-mail, usually within 24 hours.
- **Use the app for 3 more days** appears when the trial has ended and works only once,
  while you wait for the key.
- A console that is already open, an update or a backup is never interrupted.
- **No server and no telemetry**: the key is checked inside the app, without sending data.
- The code, the trial date and the license are stored in the app's data and in its configuration
  folder, so they are also included in Home Assistant backups. Uninstalling the app deletes
  the data but keeps the folder, unless you choose to delete it. Reinstalling therefore does
  not restart the trial and does not lose the code or the license.
- If you delete the folder too, the code changes and the key is no longer valid. If you move to
  a new computer, restore a Home Assistant backup that includes the app: code and license stay
  the same.

### Installation

You need Home Assistant OS 2026.12 or newer and an administrator account.

1. Press the button at the top and confirm adding the repository. Alternatively:
   **Settings → Apps → App store → ⋮ → Repositories** and paste
   `https://github.com/EdisonACDC/sonoff-dongle-panel`.
2. Find **Remote Dongle Mirror** in the store and press **Install**. Home Assistant
   downloads the app ready to use.
3. Press **Start** and enable **Show in sidebar**.
4. Open **Remote Dongle Mirror** from the sidebar.

If a SONOFF dongle is not found, you can enter its name or IP address in the `host`
option. When it is set, the app uses only that address and lists only that dongle.

### Before you use it

- **Everything can be changed from the console**, including firmware and mode. A
  mistake can stop your whole Zigbee network.
- **Update firmware only from a PC with a stable connection and someone on site,
  never from a phone.** The file goes through your browser: if the connection
  drops, the update is interrupted. Make a backup first. The **← Dongles** button does
  not interrupt it, but closing the page or opening another Home Assistant page does.
- **SONOFF: the dongle accepts only 4 console connections**, including those opened directly
  on its address. Close the pages you do not use.
- **SONOFF: shared login, not verified yet.** The dongle sees every access from the panel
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
- **`app_config`** (from 0.5.0): the app can write to its own configuration folder, only for
  the code, the trial date and the license. It cannot see those of other apps.
- The app's image is downloaded from GitHub, which counts downloads anonymously.
- The app only contacts the dongles it found, or the one set in `host`, on their web
  port. It never uses ports 6638 and 7638, which belong to the Zigbee network.
- While the list is open, it checks whether the dongles respond, at most every 15
  seconds. It sends no request to SMLIGHT dongles: it only tries to open and close a
  connection.
- **SMLIGHT:** when you open the console, the app reads the first page and three files to
  recognise the version. After that it only forwards what the open console does. It does
  not pass Home Assistant cookies, tokens or headers to the dongle. The dongle's session
  stays in the app's memory and is lost when you restart it.
- The SONOFF console downloads languages and firmware from `dongle-ota.sonoff.co`.
  Your browser does this, so that server can see the address you use to open Home
  Assistant, including a Nabu Casa one. The same applies to the SMLIGHT console, which
  uses `updates.smlight.tech`, `raw.githubusercontent.com` and `ipwho.is`.

### ☕ Buy me a coffee

If you find this project useful: <https://ko-fi.com/edisonacdc>

## Licenza del codice / Code license

**Italiano:** dalla versione 0.5.0 il codice è **proprietario**: puoi leggerlo, ma tutti i
diritti sono riservati ([LICENSE](LICENSE)). **Fino alla 0.4.0 resta MIT**
([testo](https://github.com/EdisonACDC/sonoff-dongle-panel/blob/c28619c/LICENSE)).

**English:** from version 0.5.0 the code is **proprietary**: you can read it, but all rights
are reserved ([LICENSE](LICENSE)). **Versions up to 0.4.0 stay under MIT**
([text](https://github.com/EdisonACDC/sonoff-dongle-panel/blob/c28619c/LICENSE)).
