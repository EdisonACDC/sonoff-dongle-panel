# Remote Dongle Mirror

**La console della tua antenna in Home Assistant, a casa e da remoto**<br>
**Your dongle's console in Home Assistant, at home and remotely**

[Italiano](#italiano) · [English](#english) · [Deutsch](#deutsch-funkanalyse-und-berechtigungen)

[![Add this repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_store.svg)](https://my.home-assistant.io/redirect/supervisor_store/?repository_url=https%3A%2F%2Fgithub.com%2FEdisonACDC%2Fsonoff-dongle-panel)

## Italiano

> **Donazione consigliata.** Se Remote Dongle Mirror ti è utile, ti consiglio di sostenere il
> progetto con una [donazione di 5 €](#donazioni): <https://ko-fi.com/edisonacdc>. Spegne il messaggio che la ricorda. L'**Analisi radio** e
> **Remote Router Mirror** si sbloccano con altri 5 € ciascuna. Le console funzionano sempre.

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
| SONOFF Dongle-M (Dongle Max) | Sì | Sì | Compatibile, vedi [firmware](#firmware-della-dongle-m) |
| SONOFF Dongle-M con altre console | Sì | No | Avviso con "Copia i dettagli tecnici" |
| SONOFF Dongle-MP10 | Sì | Sì | Non ancora verificata |
| SMLIGHT SLZB con SLZB-OS 3.4 | Sì | Sì | Compatibile |
| SMLIGHT SLZB con altre versioni | Sì | No | Avviso con "Gestisci" e "Apri pagina" |

### Firmware della Dongle-M

Conta la versione del firmware **ESP32**, quella della console.

| Firmware ESP32 | Verifica |
|---|---|
| 2.0.0 | Console provata su un'antenna vera |
| 1.0.5, 1.0.7, 1.0.10 e beta 1.0.6, 1.0.8, 1.0.9, 2.1.0 | Console ufficiale estratta dal firmware SONOFF e riconosciuta dall'app, **non provata su un'antenna vera** |
| 1.0.4 e precedenti | Non verificate: SONOFF non ne pubblica più i file |

Se la console non è riconosciuta, l'antenna resta nell'elenco con "Trovata, ma la sua console non è ancora
supportata". Lo stato della rete e l'analisi radio funzionano lo stesso, e l'app ricontrolla da sola circa ogni minuto.
**Copia i dettagli tecnici** copia un breve testo in inglese: versione dell'app, stato HTTP, `Server`, `Content-Type`,
dimensione, titolo, nomi dei file script e controlli falliti. Niente password, numero di serie, MAC, IP o contenuto
della pagina. L'app lo copia soltanto: se vuoi, lo mandi tu.

### Antenne SMLIGHT

- **Apri console** mostra la console originale, anche da fuori casa.
- **Gestisci** apre l'integrazione SMLIGHT di Home Assistant, che va aggiunta a parte.
- **Solo SLZB-OS 3.4.** La 3.5 ha un'altra interfaccia e non è ancora supportata. Se aggiorni l'antenna, qui vedrai un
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
> L'indirizzo del repository è rimasto lo stesso: non serve reinstallarla, e le
> impostazioni restano.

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

### Analisi radio

> **Dalla versione 1.6.0 richiede una [donazione](#donazioni) di 5 €.** Il
> colore della rete accanto a ogni antenna resta visibile senza donazione.

**Analisi radio**, nel riquadro sotto le antenne, cerca cosa può disturbare la rete Zigbee. Non ferma Zigbee e
non cambia niente. Alle antenne SMLIGHT chiede solo il nome del chip. Funziona con Zigbee2MQTT, con ZHA o con entrambi.

- **Stato a colori**: in cima un riquadro per ogni rete, rosso, giallo, verde o grigio, con cosa succede e
  cosa fare. Lo stesso colore è su ogni antenna dell'elenco. Ogni 10 minuti l'app legge le righe nuove
  del registro e conserva gli errori per 7 giorni. La prima volta legge il registro all'indietro, fino a 24
  ore o alla prima riga disponibile. Se mancano dei dati lo dice, e non mostra mai il verde.
- **Cosa posso analizzare qui** dice cosa è disponibile nel tuo Home Assistant e perché manca il resto.
- **Reti Wi-Fi a 2,4 GHz**: 5 misure con la scheda Wi-Fi di Home Assistant, anche se non è collegata.
  Senza scheda puoi scrivere canale e larghezza a mano.
- **Le tue reti**: tutte le reti Zigbee e Thread sullo stesso grafico, con un avviso se due hanno canali
  uguali o vicini.
- **Canali**: quali reti coprono il tuo canale Zigbee, con Wi-Fi a 20 e a 40 MHz, perché la scansione
  non dice la larghezza.
- **Errori** per ora e per dispositivo, e chi trasmette molto più degli altri (non con ZHA). Quelli
  prima dell'ultimo riavvio di Zigbee2MQTT restano solo come storico.
- **Diagnosi**: ogni causa ha le sue prove e un livello. I consigli partono dalle cause probabili. Questa versione non dice mai "Confermata".

La misura è fatta dove si trova Home Assistant, non dove si trova l'antenna. Provata dal vero
con SLZB-06, SLZB-MR3 e SONOFF Dongle-M. Con gli altri tipi di chip la pagina segnala che manca la prova.

### Remote Router Mirror (facoltativa)

**La pagina del tuo modem o router dentro Home Assistant, anche da remoto.**

> **Serve una donazione di 5 €, prima di installarla.** L'app scarica circa 200 MB e ne occupa circa 730, ma senza codice
> si apre bloccata. Dona, chiedi il codice e poi installala: vedi [Donazioni](#donazioni).

<img src="sonoff_dongle_panel/app/images/router-it-pc.webp" width="560" alt="Esempio su computer, con un modem inventato"> <img src="sonoff_dongle_panel/app/images/router-it-phone.webp" width="208" alt="Esempio su telefono, con un modem inventato">

**Sperimentale. Il modem è provato dal vero solo su FRITZ!Box 7590 AX.**

- **Una modifica sbagliata nel modem può togliere internet e l'accesso da remoto.**
- **Senza internet non funziona da remoto:** se la linea di casa è caduta, da fuori non puoi usarla per ripararla.
- **È un'app separata**, [Remote Router Mirror](https://github.com/EdisonACDC/remote-router-mirror), in un repository suo che viene aggiunto da qui. Chi non la
  vuole non scarica niente in più.
- **Isolata:** un piccolo browser che raggiunge solo il modem, non internet, altri dispositivi o Home Assistant. Non
  chiede permessi e non parte mai da sola.
- **Password, cookie e cronologia** vengono cancellati a ogni chiusura.

**Come si installa.** Il riquadro è sotto le antenne, solo per gli amministratori:

1. Senza codice mostra un lucchetto e **Sblocca con una donazione**, che apre la pagina con questa app già scelta. **Come
   funziona** la spiega prima.
2. Con il codice diventa **Installa Remote Router Mirror**: leggi l'avviso e conferma. L'app viene installata, avviata
   e aperta, e vedi l'avanzamento.
3. Poi è **Apri il modem**. Dopo un riavvio di Home Assistant l'app è spenta: **Avvia e apri** la accende e la apre.

Si installa e si sblocca **solo da qui**: installata a mano resta bloccata. Una volta sbloccata funziona anche senza
internet in casa, dopo riavvii e aggiornamenti e se togli Remote Dongle Mirror.

### Permessi e privacy

- **Perché serve `homeassistant_api`:** Home Assistant conosce già i dispositivi
  annunciati in rete. L'app gli chiede questo elenco con il comando
  `zeroconf/subscribe_discovery`. Così non serve l'accesso diretto alla rete
  (`host_network`). Per l'analisi radio legge anche, da Zigbee2MQTT e ZHA, canale, chip,
  firmware, dispositivi ed errori, e il nome e il canale delle reti Thread (non le chiavi),
  e se ZHA funziona e quali dispositivi non sono raggiungibili. Il permesso tecnicamente consente molto di più, ma l'app
  non fa altre richieste. Il token resta nell'app: non viene inviato al browser o
  all'antenna, né scritto nei log.
- **Perché serve `hassio_role: manager`:** è il ruolo più basso con cui il Supervisor lascia
  leggere le reti Wi-Fi vicine e il registro di Zigbee2MQTT. Il ruolo permetterebbe anche di
  gestire le altre app, ma questa **legge soltanto**, da una lista fissa, con una sola eccezione:

  | Lettura (sempre `GET`) | A cosa serve |
  |---|---|
  | `/network/info` | Trovare la scheda Wi-Fi |
  | `/network/interface/<scheda>/accesspoints` | Reti Wi-Fi: nome, canale, segnale |
  | `/addons` | Trovare Zigbee2MQTT e Remote Router Mirror tra le app installate |
  | `/addons/<zigbee2mqtt>/logs` | Contare gli errori Zigbee |

  | Azione (`POST`), solo se un amministratore conferma | A cosa serve |
  |---|---|
  | `/store/repositories` | Aggiungere il suo repository, e nessun altro |
  | `/store/addons/faa5c6cb_remote_router_mirror/install` | Installare Remote Router Mirror |
  | `/addons/faa5c6cb_remote_router_mirror/start` | Avviarla |

  Queste tre valgono solo per Remote Router Mirror: nome e indirizzo sono scritti nel codice e nessuna pagina può cambiarli.

  Queste chiamate sono tutte in [supervisor.py](sonoff_dongle_panel/app/supervisor.py). Ogni altro
  indirizzo è bloccato, e un test lo controlla. La pagina non può passare indirizzi. Senza il
  permesso il resto dell'app funziona lo stesso.
- **Analisi radio:** solo per gli amministratori e con il codice della donazione. Senza, l'app rifiuta pagina e dati e
  mostra solo il colore delle reti. In `/data` l'app salva per 7 giorni solo ora, rete,
  dispositivo e tipo di ogni errore. Salva anche il punto raggiunto nel registro, il chip delle antenne,
  quanto trasmette ogni dispositivo e l'ultima analisi: data, nomi, canali e segnale delle reti Wi-Fi vicine
  (senza MAC) e i canali scritti a mano. Questi dati finiscono anche nei backup di Home Assistant. Il resto rimane in memoria. Password e chiave di rete Zigbee vengono scartate appena lette. Reti,
  MAC e registri non escono da Home Assistant.
- **`app_config`:** l'app può scrivere nella propria cartella di configurazione, solo per codice istanza,
  codice ricevuto e orari del messaggio. Non vede quelle delle altre app.
- **Codice della donazione:** l'app lo dà solo a Remote Router Mirror, nella rete interna di Home Assistant, per sbloccarla, e
  solo se la comprende.
- **Se l'installazione di Remote Router Mirror non riesce,** l'app chiede a `ghcr.io` se la sua immagine si può scaricare,
  per dirti il motivo. Non invia dati tuoi.
- **Nessuna telemetria:** l'app non invia dati a chi l'ha creata.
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

### Donazioni

Una donazione di 5 € per ogni componente, su <https://ko-fi.com/edisonacdc>:

| Componente | Donazione |
|---|---|
| Remote Dongle Mirror: spegne il messaggio della donazione | 5 € |
| [Analisi radio](#analisi-radio) | altri 5 € |
| [Remote Router Mirror](#remote-router-mirror-facoltativa) | altri 5 € |
| Tutto | 15 € |

Elenco delle antenne, console e colore delle reti funzionano sempre, anche senza donazione.

**Il messaggio.** Un'ora dopo il primo avvio compare un messaggio con questo invito, nell'elenco e
sopra la console. Finché una pagina dell'app è aperta, torna ogni 2 minuti. **Più tardi** o il tasto
Esc lo chiudono subito. Non ricarica e non interrompe la console, e aspetta se stai scrivendo o se
sono in corso un aggiornamento firmware, un backup o un ripristino fatti dall'app.

**Come si fa.** Premi **Fai una donazione**, **Ho già donato** o **Sblocca con una donazione**: aprono la stessa pagina.

1. **Scegli e dona:** spunta i componenti. La pagina mostra il totale, quelli già attivi e una riga con codice istanza
   e componenti. **Fai una donazione** copia la riga e apre Ko-fi: scrivi il totale, incolla la riga nel messaggio e rendilo
   privato. Se la copia non riesce, la riga resta nella pagina.
2. **Hai già pagato senza incollare la riga?** Invia l'email già pronta, con Gmail, un'altra app di posta o **Copia il testo**. Contiene
   solo codice istanza, componenti e totale: nome ed email usata su Ko-fi li aggiungi tu. L'app non invia niente da
   sola.

   Quando apri Ko-fi o prepari l'email, il messaggio resta spento per 3 giorni, una volta sola.
3. **Incolla il codice ricevuto** e premi **Attiva**.

- Per aggiungere un componente più avanti ripeti i passi: il codice nuovo contiene anche quelli già attivi e
  sostituisce il precedente. Un codice non valido, o con meno componenti, non toglie quello attivo.
- Il codice ricevuto vale per un solo Home Assistant, riconosciuto da un codice istanza casuale come
  `0123-4567-89AS`, che non contiene dati della casa o della rete. Si controlla nell'app, senza
  inviare dati.
- Codice istanza e codice ricevuto sono salvati nei dati dell'app e nella sua cartella di
  configurazione, e finiscono nei backup di Home Assistant. Restano anche se reinstalli l'app, a meno
  che tu elimini quella cartella.
- Se premi **Gmail**, indirizzo, oggetto e testo passano a Google già all'apertura.

---

## English

> **Recommended donation.** If Remote Dongle Mirror is useful to you, I recommend supporting
> the project with a [donation of €5](#donations): <https://ko-fi.com/edisonacdc>. It turns off the message about it. The **Radio analysis** and
> **Remote Router Mirror** unlock with €5 more each. The consoles always work.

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
| SONOFF Dongle-M (Dongle Max) | Yes | Yes | Compatible, see [firmware](#dongle-m-firmware) |
| SONOFF Dongle-M with other consoles | Yes | No | Notice with "Copy the technical details" |
| SONOFF Dongle-MP10 | Yes | Yes | Not verified yet |
| SMLIGHT SLZB with SLZB-OS 3.4 | Yes | Yes | Compatible |
| SMLIGHT SLZB with other versions | Yes | No | Notice with "Manage" and "Open page" |

### Dongle-M firmware

What matters is the version of the **ESP32** firmware, the one of the console.

| ESP32 firmware | Check |
|---|---|
| 2.0.0 | Console tried on a real dongle |
| 1.0.5, 1.0.7, 1.0.10 and betas 1.0.6, 1.0.8, 1.0.9, 2.1.0 | Official console extracted from the SONOFF firmware and recognised by the app, **not tried on a real dongle** |
| 1.0.4 and earlier | Not verified: SONOFF no longer publishes the files |

If the console is not recognised, the dongle stays in the list with "Found, but its console is not supported yet". The
state of the network and the radio analysis still work, and the app checks again by itself about every minute. **Copy the
technical details** copies a short text in English: app version, HTTP status, `Server`, `Content-Type`, size, title,
names of the script files and failed checks. No password, serial number, MAC, IP or content of the page. The app only
copies it: you send it, if you want.

### SMLIGHT dongles

- **Open console** shows the original console, also away from home.
- **Manage** opens the SMLIGHT integration of Home Assistant, to be added separately.
- **SLZB-OS 3.4 only.** Version 3.5 has another interface and is not supported yet. If you update the dongle, you
  will see a notice here until the app is adapted.
- **Each command is sent once.** If the answer is missing, the app does not try again and
  warns you that the command may already have been carried out: check before repeating it.
- **Not available here**, with a notice: OTBR (Thread), AI assistant, advanced script
  editor and pages of apps installed on the dongle. Open them from home.
- **Files up to 16 MB**, the limit of Home Assistant.
- **Separate login** for each administrator. If the dongle cannot tell users apart, the app
  allows one login at a time and says so. It is not verified yet which case applies.

> The app was previously called *Zigbee Dongle Panel*, and at first *SONOFF Dongle Panel*.
> The repository address is unchanged: there is no need to reinstall it, and your
> settings stay.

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

### Radio analysis

> **From version 1.6.0 it needs a [donation](#donations) of €5.** The colour of the
> network next to each dongle stays visible without a donation.

**Radio analysis**, in the box under the dongles, looks for what may disturb the Zigbee network. It does not stop
Zigbee or change anything. It asks SMLIGHT dongles only for the name of their chip. It works with Zigbee2MQTT, with ZHA or with both.

- **State in colours**: at the top a box for each network, red, yellow, green or grey, with what happens
  and what to do. The same colour is on each dongle of the list. Every 10 minutes the app reads the new
  lines of the log and keeps the errors for 7 days. The first time it reads the log backwards, up to 24
  hours or to the first line available. If data is missing it says so, and never shows green.
- **What I can analyse here** tells what is available in your Home Assistant and why the rest is missing.
- **2.4 GHz Wi-Fi networks**: 5 measures with Home Assistant's Wi-Fi card, even if it is not connected.
  Without a card you can enter channel and width by hand.
- **Your networks**: every Zigbee and Thread network on the same chart, with a warning if two have the
  same or neighbouring channels.
- **Channels**: which networks cover your Zigbee channel, with 20 and with 40 MHz Wi-Fi, because the
  scan does not tell the width.
- **Errors** per hour and per device, and who transmits much more than the others (not with ZHA). Those
  before the last restart of Zigbee2MQTT only stay as history.
- **Diagnosis**: every cause has its proof and a level. Advice starts from the probable causes. This version never says "Confirmed".

The measure is made where Home Assistant is, not where the dongle is. Tried on real
hardware with SLZB-06, SLZB-MR3 and SONOFF Dongle-M. With other kinds of chip the page says that it is
untested.

### Remote Router Mirror (optional)

**Your modem or router's page inside Home Assistant, also remotely.**

> **A donation of €5 is required, before installing it.** The app downloads about 200 MB and takes about 730, but without the
> code it opens locked. Donate, ask for the code, then install it: see [Donations](#donations).

<img src="sonoff_dongle_panel/app/images/router-en-pc.webp" width="560" alt="Example on a computer, with an invented modem"> <img src="sonoff_dongle_panel/app/images/router-en-phone.webp" width="208" alt="Example on a phone, with an invented modem">

**Experimental. The modem was tried on real hardware only with FRITZ!Box 7590 AX.**

- **A wrong change in the modem can take away your internet and your remote access.**
- **Without internet it does not work remotely:** if your home line is down, you cannot use it from outside to repair it.
- **It is a separate app**, [Remote Router Mirror](https://github.com/EdisonACDC/remote-router-mirror), in its own repository, added from here. Who does not
  want it downloads nothing more.
- **Isolated:** a small browser that only reaches the modem, not the internet, other devices or Home Assistant. It asks
  for no permission and never starts by itself.
- **Passwords, cookies and history** are deleted every time it closes.

**How to install it.** The box is under the dongles, only for administrators:

1. Without the code it shows a lock and **Unlock with a donation**, which opens the page with this app already chosen. **How
   it works** explains it first.
2. With the code it becomes **Install Remote Router Mirror**: read the warning and confirm. The app is installed, started
   and opened, and you see the progress.
3. Then it is **Open the modem**. After a restart of Home Assistant the app is off: **Start and open** does both.

You install it and unlock it **only from here**: installed by hand it stays locked. Once unlocked it also works without
internet at home, after restarts and updates, and if you remove Remote Dongle Mirror.

### Permissions and privacy

- **Why `homeassistant_api` is needed:** Home Assistant already knows the devices
  announced on the network. The app asks for that list using the
  `zeroconf/subscribe_discovery` command, which avoids direct network access
  (`host_network`). For the radio analysis it also reads channel, chip, firmware, devices and
  errors from Zigbee2MQTT and ZHA, the name and channel of Thread networks (not the keys), and
  whether ZHA works and which devices are unreachable. The permission technically allows much more, but the app makes
  no other request. The token stays in the app: it is never sent to the browser or
  the dongle, nor written to the logs.
- **Why `hassio_role: manager` is needed:** it is the lowest role with which the Supervisor lets an
  app read the nearby Wi-Fi networks and the log of Zigbee2MQTT. The role would also allow managing
  the other apps, but this one **only reads**, from a fixed list, with one exception:

  | Read (always `GET`) | What it is for |
  |---|---|
  | `/network/info` | Finding the Wi-Fi card |
  | `/network/interface/<card>/accesspoints` | Wi-Fi networks: name, channel, signal |
  | `/addons` | Finding Zigbee2MQTT and Remote Router Mirror among the installed apps |
  | `/addons/<zigbee2mqtt>/logs` | Counting the Zigbee errors |

  | Action (`POST`), only if an administrator confirms | What it is for |
  |---|---|
  | `/store/repositories` | Adding its repository, and no other |
  | `/store/addons/faa5c6cb_remote_router_mirror/install` | Installing Remote Router Mirror |
  | `/addons/faa5c6cb_remote_router_mirror/start` | Starting it |

  These three are only for Remote Router Mirror: name and address are written in the code and no page can change them.

  These calls are all in [supervisor.py](sonoff_dongle_panel/app/supervisor.py). Every other address
  is blocked, and a test checks it. The page cannot pass addresses. Without the permission the
  rest of the app still works.
- **Radio analysis:** administrators only, and with the donation code. Without it, the app refuses page and data and
  only shows the colour of the networks. In `/data` the app saves for 7 days only the time, network, device
  and kind of each error. It also saves the point reached in the log, the chip of the dongles, how much each
  device transmits and the last analysis: date, names, channels and signal of the nearby Wi-Fi networks
  (without MAC addresses) and the channels entered by hand. This data is also in Home Assistant's backups. The rest stays in memory. Passwords and the Zigbee network key are dropped as soon as they are read. Networks, MAC
  addresses and logs never leave Home Assistant.
- **`app_config`:** the app can write to its own configuration folder, only for the instance code, the
  code you received and the times of the message. It cannot see those of other apps.
- **Donation code:** the app gives it only to Remote Router Mirror, on Home Assistant's internal network, to unlock it,
  and only if it includes it.
- **If installing Remote Router Mirror does not work,** the app asks `ghcr.io` whether its image can be downloaded, to tell
  you why. It sends none of your data.
- **No telemetry:** the app sends no data to its author.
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

### Donations

A donation of €5 for each component, at <https://ko-fi.com/edisonacdc>:

| Component | Donation |
|---|---|
| Remote Dongle Mirror: turns off the message about donations | €5 |
| [Radio analysis](#radio-analysis) | €5 more |
| [Remote Router Mirror](#remote-router-mirror-optional) | €5 more |
| Everything | €15 |

The list of the dongles, the consoles and the colour of the networks always work, also without a donation.

**The message.** One hour after the first start a message with this invitation appears, in the list
and above the console. While a page of the app is open, it comes back every 2 minutes. **Later** or
the Esc key close it at once. It does not reload or interrupt the console, and it waits if you are
typing or if a firmware update, a backup or a restore made through the app is running.

**How to do it.** Press **Make a donation**, **I already donated** or **Unlock with a donation**: they open the same page.

1. **Choose and donate:** tick the components. The page shows the total, those already active and a line with the instance
   code and the components. **Make a donation** copies the line and opens Ko-fi: enter the total, paste the line into the
   message and make it private. If it cannot be copied, the line stays on the page.
2. **Already paid without pasting the line?** Send the e-mail that is already prepared, with Gmail, another mail app or **Copy the text**. It
   only contains instance code, components and total: you add your name and the e-mail used on Ko-fi. The app sends
   nothing by itself.

   When you open Ko-fi or prepare the e-mail, the message stays off for 3 days, only once.
3. **Paste the code you received** and press **Activate**.

- To add a component later, repeat the steps: the new code also contains those already active and replaces the previous
  one. An invalid code, or one with fewer components, does not remove the active one.
- The code you receive is valid for one Home Assistant only, recognised by a random instance code such
  as `0123-4567-89AS`, which contains no data about your home or network. It is checked inside the
  app, without sending data.
- The instance code and the code you received are stored in the app's data and in its configuration
  folder, and are included in Home Assistant backups. They also stay if you reinstall the app, unless
  you delete that folder.
- If you press **Gmail**, address, subject and text are passed to Google as soon as it opens.

## Deutsch: Spenden

Eine Spende von 5 € für jede Komponente, auf <https://ko-fi.com/edisonacdc>:

| Komponente | Spende |
|---|---|
| Remote Dongle Mirror: schaltet den Spendenhinweis aus | 5 € |
| Funkanalyse | weitere 5 € |
| Remote Router Mirror | weitere 5 € |
| Alles | 15 € |

Die Liste der Dongles, die Konsolen und die Farbe der Netze funktionieren immer, auch ohne Spende.

Drücke **Jetzt spenden**, **Ich habe schon gespendet** oder **Mit einer Spende freischalten**, wähle die Komponenten, spende die angezeigte
Summe und füge bei Ko-fi die vorbereitete Zeile in die Nachricht ein, die du auf privat stellst. **Jetzt spenden** kopiert sie. Füge
dann den erhaltenen Code in die App ein. Schon ohne die Zeile bezahlt? Sende die vorbereitete E-Mail. Ein neuer Code enthält auch die schon aktiven
Komponenten. Ein ungültiger Code oder einer mit weniger Komponenten entfernt den aktiven nicht. Die E-Mail enthält nur
Instanzcode, Komponenten und Summe: Namen und E-Mail-Adresse ergänzt du selbst, und die App sendet nichts von selbst.

## Deutsch: Firmware der Dongle-M

Es zählt die Version der **ESP32**-Firmware. 2.0.0 wurde an einem echten Dongle getestet. Bei 1.0.5, 1.0.7, 1.0.10 und den
Betas 1.0.6, 1.0.8, 1.0.9 und 2.1.0 wurde die offizielle Konsole aus der SONOFF-Firmware geprüft, **nicht an einem echten
Dongle**. 1.0.4 und älter sind nicht geprüft: SONOFF veröffentlicht die Dateien nicht mehr.

Wird die Konsole nicht erkannt, bleibt der Dongle in der Liste. Netzstatus und Funkanalyse funktionieren trotzdem, und die
App prüft etwa jede Minute erneut. **Technische Details kopieren** kopiert einen kurzen Text ohne Passwort, Seriennummer,
MAC, IP oder Seiteninhalt. Die App sendet ihn nicht.

## Deutsch: Funkanalyse und Berechtigungen

> **Ab Version 1.6.0 braucht die Funkanalyse eine Spende von 5 €.** Die
> Farbe des Netzes neben jedem Dongle bleibt ohne Spende sichtbar.

Die **Funkanalyse** sucht, was das Zigbee-Netz stören kann. Sie hält Zigbee nicht an und
ändert nichts. SMLIGHT-Dongles fragt sie nur nach dem Namen ihres Chips (`/ha_info`).

**Warum `hassio_role: manager` nötig ist:** Es ist die niedrigste Rolle, mit der der Supervisor die
WLAN-Netze der Umgebung und das Protokoll von Zigbee2MQTT lesen lässt. Die Rolle würde auch erlauben,
andere Apps zu verwalten, aber diese App **liest nur**, nach einer festen Liste, mit einer Ausnahme:

| Lesezugriff (immer `GET`) | Wofür |
|---|---|
| `/network/info` | Die WLAN-Karte finden |
| `/network/interface/<Karte>/accesspoints` | WLAN-Netze: Name, Kanal, Signal |
| `/addons` | Zigbee2MQTT und Remote Router Mirror unter den installierten Apps finden |
| `/addons/<zigbee2mqtt>/logs` | Die Zigbee-Fehler zählen |

| Aktion (`POST`), nur wenn ein Administrator bestätigt | Wofür |
|---|---|
| `/store/repositories` | Ihr Repository hinzufügen, und kein anderes |
| `/store/addons/faa5c6cb_remote_router_mirror/install` | Remote Router Mirror installieren |
| `/addons/faa5c6cb_remote_router_mirror/start` | Sie starten |

Diese drei gelten nur für Remote Router Mirror: Name und Adresse stehen im Code und keine Seite kann sie ändern. Der
Spendencode wird im internen Netz von Home Assistant nur dieser App gegeben, und nur, wenn er sie enthält.
Klappt die Installation nicht, fragt die App bei `ghcr.io` nach, ob sich das Image laden lässt, um dir den Grund zu nennen.
Deine Daten sendet sie nicht.

Über `homeassistant_api` liest sie außerdem Kanal, Chip, Firmware, Geräte und Fehler von Zigbee2MQTT und
ZHA sowie Namen und Kanal der Thread-Netze (nicht die Schlüssel), den Zustand von ZHA und die nicht
erreichbaren Geräte. Für den Zustand in Farben liest sie alle
10 Minuten die neuen Zeilen des Protokolls. In `/data` speichert sie höchstens 7 Tage lang nur Zeit, Netz,
Gerät und Art des Fehlers. Beim ersten Mal liest sie das Protokoll rückwärts, bis zu 24 Stunden oder bis zur
ersten verfügbaren Zeile. Sie speichert auch die Stelle im Protokoll, den Chip der Dongles, wie viel jedes Gerät
sendet und die letzte Analyse: Datum, Namen, Kanäle und Signal der WLAN-Netze in der Nähe (ohne MAC-Adressen)
und die von Hand eingegebenen Kanäle. Diese Daten sind auch in
den Backups von Home Assistant. Alle anderen Adressen sind gesperrt, und ein Test prüft das. Die Seite ist nur für Administratoren
und kann keine Adressen übergeben. Passwörter und der Zigbee-Netzwerkschlüssel werden sofort nach dem
Lesen verworfen. Netze, MAC-Adressen und Protokolle verlassen Home Assistant nicht. Ohne die
Berechtigung funktioniert der Rest der App weiterhin.

## Deutsch: Remote Router Mirror (freiwillig)

**Die Seite deines Modems oder Routers in Home Assistant, auch aus der Ferne.**

> **Eine Spende von 5 € ist nötig, vor der Installation.** Die App lädt etwa 200 MB und belegt etwa 730, öffnet sich ohne Code
> aber gesperrt. Spende, fordere den Code an und installiere sie dann: siehe [Spenden](#deutsch-spenden).

<img src="sonoff_dongle_panel/app/images/router-de-pc.webp" width="560" alt="Beispiel am Computer, mit einem erfundenen Modem"> <img src="sonoff_dongle_panel/app/images/router-de-phone.webp" width="208" alt="Beispiel auf dem Handy, mit einem erfundenen Modem">

**Experimentell. Nur mit der FRITZ!Box 7590 AX wirklich getestet.**

- **Eine falsche Änderung im Modem kann das Internet und den Fernzugriff trennen.**
- **Ohne Internet funktioniert es nicht aus der Ferne:** Ist der Anschluss zu Hause ausgefallen, kannst du ihn damit
  nicht von außen reparieren.
- **Es ist eine eigene App**, [Remote Router Mirror](https://github.com/EdisonACDC/remote-router-mirror), in einem eigenen Repository, das von hier hinzugefügt wird. Wer sie nicht
  will, lädt nichts zusätzlich.
- **Isoliert:** ein kleiner Browser, der nur das Modem erreicht, nicht das Internet, andere Geräte oder Home Assistant.
  Sie braucht keine Berechtigung und startet nie von selbst.
- **Passwörter, Cookies und Verlauf** werden bei jedem Schließen gelöscht.

**So wird sie installiert.** Das Feld ist unter den Dongles, nur für Administratoren:

1. Ohne Code zeigt sie ein Schloss und **Mit einer Spende freischalten**: Das öffnet die Seite mit dieser App schon
   ausgewählt. **So funktioniert es** erklärt sie vorher.
2. Mit dem Code heißt sie **Remote Router Mirror installieren**: Lies die Warnung und bestätige. Die App wird installiert,
   gestartet und geöffnet, und du siehst den Fortschritt.
3. Danach heißt sie **Modem öffnen**. Nach einem Neustart von Home Assistant ist die App aus: **Starten und öffnen** macht beides.

Sie wird **nur von hier** installiert und freigeschaltet: Von Hand installiert bleibt sie gesperrt. Einmal freigeschaltet
funktioniert sie auch ohne Internet zu Hause, nach Neustarts und Updates und wenn du Remote Dongle Mirror entfernst.

## Licenza del codice / Code license

**Italiano:** dalla versione 0.5.0 il codice è **proprietario**: puoi leggerlo e
chiunque può installare e usare le versioni ufficiali dell'app, ma tutti i diritti sono riservati ([LICENSE](LICENSE)). **Fino alla 0.4.0 resta MIT**
([testo](https://github.com/EdisonACDC/sonoff-dongle-panel/blob/c28619c/LICENSE)).

**English:** from version 0.5.0 the code is **proprietary**: you can read it and
anyone can install and use the official versions of the app, but all rights are reserved ([LICENSE](LICENSE)). **Versions up to 0.4.0 stay under MIT**
([text](https://github.com/EdisonACDC/sonoff-dongle-panel/blob/c28619c/LICENSE)).
