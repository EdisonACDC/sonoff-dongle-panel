# Fase 1 – Fattibilità dello specchio

Analisi del 28 dicembre 2026 su una SONOFF Dongle-M reale, con Home Assistant
2026.12.3.

## Risposta

**A. Fattibile con proxy nginx e poche riscritture.**

Dal codice **non risulta nessuna funzione della console che non possa passare
dallo specchio**. Ogni comando verso l'antenna usa un solo WebSocket: se passa
quello, passa tutto.

Tre cose da sapere subito:

1. **Download nell'app Android:** backup e log rischiano di non essere salvati.
   Serve un piccolo adattamento, oppure si usa il browser.
2. **Login:** resta attivo finché la connessione è aperta. Ricaricando la pagina
   o dopo una caduta può essere richiesto, perché la console non lo salva.
3. **WebSocket reale:** il passaggio attraverso il proxy è provato solo con
   un'antenna finta. È la prima cosa da provare con l'app.

La risposta vale per la Dongle-M. Per la Dongle-MP10 è probabile, ma non
verificata.

## Funzione per funzione

"Passa" significa che lo dicono il codice o la prova con l'antenna finta, non che
è stato provato sull'antenna vera.

| Funzione | Passa? | Note |
|---|---|---|
| Login | Sì | Avviene dentro il WebSocket |
| Login che resta attivo | In parte | Vedi [Login](#login) |
| Stato in tempo reale | Sì | L'antenna invia gli aggiornamenti sul WebSocket. Provato con l'antenna finta |
| Impostazioni, rete, MQTT, webhook, WireGuard, whitelist | Sì | Comandi sul WebSocket |
| Riavvio | Sì | La connessione cade e la console si ricollega da sola |
| Aggiornamento firmware ufficiale | Sì | Vedi [Firmware](#firmware) |
| Firmware da file | Sì | Fino a 6 MB (`.bin`) e 512 KB (`.gbl`) |
| Ripristino del backup | Sì | File `.enc` fino a 40 KB |
| Certificati MQTT | Sì | Comandi sul WebSocket |
| Download del backup, da browser | Sì | Provato con l'antenna finta |
| Download di backup e log, app Android | **A rischio** | Vedi [Download da telefono](#download-da-telefono) |
| Download di backup e log, app iPhone | Non verificato | |
| Log e notifiche | Sì | Sul WebSocket |
| Cambio antenna dal menu della console | Solo con adattamento | Aprirebbe `http://<nome>.local`, fuori da Home Assistant |
| Collegamenti a guida, supporto e social | Sì | Aprono siti esterni, come nell'originale |

**Attenzione alle impostazioni di rete.** Come sul posto, un errore può rendere
l'antenna irraggiungibile. Da lontano però non puoi rimediare.

## Come è stata fatta l'analisi

- Ricerca mDNS nella rete locale.
- Cinque richieste `GET /` alla porta 80 dell'antenna, con header diversi.
- Lettura del codice della pagina scaricata.
- Prova della pagina in un finto percorso Ingress, con un'**antenna finta** su
  questo PC: panoramica, caduta e ritorno della connessione, download del backup,
  cambio antenna, schermo da telefono.
- Lettura dei sorgenti di Home Assistant, Supervisor, nginx, `hass_ingress` e
  app per telefono.
- Controllo dei file pubblici sul server dei firmware SONOFF.

Sull'antenna vera non sono stati fatti login, connessioni al WebSocket, riavvii,
aggiornamenti o modifiche, né collegamenti alla porta 6638. Il WebSocket si apre
con una GET, ma non è sicuramente di sola lettura: può occupare una delle
connessioni disponibili.

IP, MAC e numero di serie non sono riportati qui, perché il repository diventerà
pubblico.

## Antenna trovata

| Servizio mDNS | Nome | Porta | Dati |
|---|---|---|---|
| `_zigbee-coordinator._tcp` | `SONOFF Dongle-M_XXXX` | 6638 | `radio_type=ezsp`, `baud_rate=115200`, `serial_number` |
| `_http._tcp` | `SONOFF Dongle-M_XXXX` | 80 | `id`, `name=Dongle-M_XXXX` |

È una Dongle-M: lo confermano il nome mDNS, il tipo di radio `ezsp` (Silicon
Labs) e il titolo della pagina web, `Dongle-M`. È l'unica SONOFF trovata.

## Come funziona la console

- SPA in Svelte, tutta in un file HTML: 351 KB compressi, 1,25 MB in chiaro.
  Script, stili e icone sono dentro la pagina.
- Router basato su `#`: cambiare pagina o ricaricare non modifica il percorso
  richiesto al server. Nessun `<base href>`.
- Nessuna API HTTP verso l'antenna e nessun SSE: solo il WebSocket `/api/ws`.
- `ws` o `wss` segue il protocollo della pagina, quindi con Nabu Casa sceglie
  già quello giusto.
- Il browser contatta direttamente anche `dongle-ota.sonoff.co` per lingue e
  firmware. Questo traffico non passa dal proxy.

### Adattamenti necessari

Ogni testo da correggere compare nella pagina **una volta sola**:

| Cosa | Perché |
|---|---|
| `${window.location.host}/api/ws` → aggiungere il percorso di Ingress | Senza, il WebSocket esce da Ingress. **Indispensabile** |
| Riconoscimento dell'antenna aperta, basato sull'indirizzo della pagina | Senza, il menu non sa quale antenna stai guardando |
| Cambio antenna → pagina corrispondente dell'app | Senza, porta fuori da Home Assistant |

I tre adattamenti sono stati provati insieme con l'antenna finta. Aspetto e
funzioni non cambiano.

### Header e compressione

- La pagina non invia `X-Frame-Options` né `Content-Security-Policy`: niente
  blocca l'iframe.
- La risposta è **sempre** in gzip, anche quando il client chiede di no. Il
  proxy deve decomprimerla prima di correggerla.
- `gunzip on` di nginx da solo può non bastare: non decomprime se chi chiama
  accetta gzip, e il Supervisor potrebbe accettarlo. È il primo punto da provare
  nella Fase 2.

### Controlli su `Host`, `Origin` e `Referer`

Con valori esterni la pagina iniziale risponde in modo identico. Per il
WebSocket il controllo non è verificato; se servisse, nginx può inviare
all'antenna i valori che si aspetta.

## Punti chiesti in particolare

### Login

- Usa un meccanismo a sfida (SHA-256 e `nonce`): al login la password non viene
  inviata in chiaro.
- Nessun cookie o token. In `localStorage` c'è solo la versione del firmware.
- **Pagina aperta e connessione attiva:** nel codice non c'è una scadenza. Non è
  noto se ne applichi una l'antenna.
- **Connessione caduta:** la console si ricollega da sola. Se l'antenna chiede di
  nuovo il login, torna alla pagina della password. Può succedere dopo un riavvio
  o quando il telefono sospende l'app.

Lo specchio non peggiora questo comportamento, ma da remoto le cadute sono più
frequenti.

### Firmware

L'aggiornamento **non** viene scaricato dall'antenna, ma dal browser:

1. il browser scarica il file da `dongle-ota.sonoff.co`;
2. lo divide in blocchi da 7.680 byte e li invia uno alla volta all'antenna;
3. l'antenna scrive il firmware e comunica l'avanzamento.

- Il server SONOFF accetta richieste da qualsiasi pagina, quindi il passo 1
  funziona anche da un indirizzo Nabu Casa.
- Ingress accetta messaggi fino a 16 MB: i blocchi sono molto più piccoli.
- L'attuale firmware ESP32 è di circa 2 MB, cioè 262 blocchi. Da remoto ogni
  blocco attende la risposta, quindi serve più tempo che in casa.
- Se il telefono si blocca o la rete cade durante l'invio, l'aggiornamento si
  interrompe. Non è verificato come reagisca l'antenna.

**Consiglio:** aggiornare da un PC con connessione stabile, dopo un backup e
quando qualcuno può raggiungere l'antenna.

### Upload e download

Gli upload passano dal WebSocket. I limiti sono quelli controllati dalla console.

#### Download da telefono

La console crea il file nel browser e lo elimina subito dopo il clic (1
millisecondo nella prova). L'app Android legge il file **dopo** il clic e il suo
codice avvisa che deve essere ancora disponibile: il salvataggio può quindi
fallire.

Possibile rimedio: ritardare di qualche secondo quella eliminazione. Non cambia
aspetto o funzioni, ma va **un po' oltre** percorsi, WebSocket e header: serve il
tuo ok. In alternativa, da telefono si scarica usando il browser.

### Tempo reale

L'antenna invia gli aggiornamenti sul WebSocket. nginx va configurato senza
buffering e con timeout lunghi, perché la console non invia segnali periodici per
tenere viva la connessione.

## Avviso quando l'antenna non risponde

La console ha già un proprio avviso ("Disconnected, trying to reconnect...") e
riprova da sola, con attese da 5 a 60 secondi. Con l'antenna finta si è ricollegata
senza ricaricare la pagina.

L'app deve quindi gestire soprattutto l'altro caso, quando apri il pannello e
l'antenna è già spenta:

- mostra l'avviso e controlla ogni pochi secondi se la porta web risponde;
- quando risponde, apre la console;
- **non ricarica mai una console già aperta.** Durante un aggiornamento l'antenna
  può essere lenta a rispondere: ricaricare interromperebbe l'invio.

## Rilevamento automatico senza `host_network`

Il comando WebSocket `zeroconf/subscribe_discovery` esiste in Home Assistant
2026.12.3 e fa quello che serve:

- invia subito i dispositivi già noti, poi aggiunte, aggiornamenti e rimozioni;
- comprende `_zigbee-coordinator._tcp`, che ZHA registra per qualsiasi nome;
- fornisce nome, tipo, porta, proprietà e indirizzi IP;
- richiede un utente amministratore. Oggi le app con `homeassistant_api: true`
  si collegano con l'utente del Supervisor, che lo è.

**`host_network` non serve.** Un container isolato di norma non riceve il
traffico mDNS, ma qui lo riceve Home Assistant al posto suo.

### Funzionamento proposto

1. L'app si collega a `ws://supervisor/core/websocket` e si iscrive.
2. Tiene solo i servizi `_zigbee-coordinator._tcp` il cui nome inizia con
   `SONOFF Dongle-M_` o `SONOFF Dongle-MP10_`.
3. Usa l'IP annunciato con la porta web (80), **mai** la 6638 dell'annuncio.
4. Verifica con una `GET /` che il titolo sia quello del modello atteso.
5. Una antenna: la apre. Più di una: mostra la scelta. Nessuna: usa `host`, se
   compilato, altrimenti mostra l'avviso.
6. Riconosce l'antenna dal numero di serie, così la ritrova se cambia IP.

### Limiti da conoscere

- **Permesso ampio.** `homeassistant_api` dà all'app accesso amministrativo
  alle API di Home Assistant, non solo al rilevamento. Resta preferibile a
  `host_network`, ma l'app dovrà usare solo questo comando.
- **Può cambiare.** Il comando non risulta nella documentazione per
  sviluppatori che ho consultato. Inoltre il Supervisor sta preparando
  un'identità separata per ogni app: se non sarà amministratore, il comando
  verrà rifiutato. In quel caso resta l'opzione `host`.
- **La verifica non è una prova d'identità.** Un dispositivo ostile nella rete
  potrebbe imitare nome e titolo.

## Whitelist IP

- Al massimo 5 indirizzi.
- La console la descrive come elenco degli IP di Z2M e ZHA ammessi alla
  connessione TCP/Socket, cioè alla rete Zigbee. Non risulta che limiti anche la
  console web, ma non è verificato.
- Attraverso l'app l'antenna vede l'**IP di Home Assistant** per tutti. Se la
  whitelist è attiva, è prudente che quell'IP sia nell'elenco.

## `hass_ingress` basta già?

**Per una sola antenna, molto probabilmente sì.** La versione 1.4.0 decomprime
la pagina, la riscrive e inoltra il WebSocket:

```yaml
ingress:
  sonoff:
    title: Antenna SONOFF
    icon: mdi:zigbee
    require_admin: true
    url: http://dongle-m.local
    rewrite:
      - mode: body
        match: (window\.location\.host\})/api/ws
        replace: \1$http_x_ingress_path/api/ws
```

La regola è stata provata sulla copia della pagina, non dentro Home Assistant.

| La tua richiesta | `hass_ingress` | App dedicata |
|---|---|---|
| 1. Trovare l'antenna da sola | No, va scritto il nome `.local` | Sì |
| 2. Console completa | Sì, da provare | Sì, da provare |
| 3. Scegliere tra più antenne | No, un pannello per ciascuna | Sì |
| 4. Avviso e riapertura automatica | Solo quello della console già aperta | Sì |

**Consiglio:** per usare solo la tua Dongle-M, `hass_ingress` copre quasi tutto
ed è molto meno lavoro. Per avere anche i punti 1, 3 e 4, o per distribuire lo
strumento ad altri, serve l'app.

Provare prima `hass_ingress` è utile in ogni caso: verificherebbe il punto più
importante ancora aperto, cioè il WebSocket dell'antenna vera attraverso Nabu
Casa.

## Non verificato

| Punto | Perché | Quando |
|---|---|---|
| WebSocket dell'antenna vera attraverso il proxy, incluso il controllo su `Origin` | Non è sicuramente di sola lettura | Prima prova con l'app, login fatto da te |
| **Se l'antenna ricorda il login in base all'IP** | Richiede il login. Se fosse così, chi apre il pannello dopo di te potrebbe trovarsi già dentro, perché l'IP è lo stesso per tutti | Fase 3, **prima di pubblicare** |
| Durata del login decisa dall'antenna | Richiede il login | Fase 3 |
| Riavvio e aggiornamento attraverso lo specchio | Vietati in questa fase | Più avanti, uno alla volta e con il tuo ok |
| Aggiornamento interrotto a metà | Rischioso sull'antenna vera | Solo con l'antenna finta |
| Ripristino del backup | Modifica l'antenna | Solo con l'antenna finta |
| Download e upload nelle app Android e iPhone | Serve il telefono | Fase 3 |
| Numero massimo di connessioni | Andrebbe saturata un'antenna in uso | Solo se emerge un problema |
| Whitelist: blocca anche la console? | Richiede di cambiare un'impostazione | Decidi tu se provarlo |
| Rilevamento dal vivo dentro Home Assistant | Verificato solo nel codice | Fase 2 |
| Dongle-MP10: nome mDNS, titolo e testi da correggere | Antenna non accessibile | Verifica manuale tua |

## Indicazioni per la Fase 2

- Se un testo da correggere non si trova più, per esempio dopo un aggiornamento
  del firmware, l'app deve dirlo chiaramente invece di mostrare una pagina rotta.
- Un percorso separato per ogni antenna, scelto tra quelle rilevate.
- Inoltrare solo la pagina e `/api/ws`: nella Dongle-M non serve altro.
- Rimuovere comunque gli header anti-iframe: un firmware futuro potrebbe
  aggiungerli.

## Fonti

- [Console Dongle-MP10](https://dongle.sonoff.tech/guide/dongle-mp10/web-console-feature-introduction-mp10/)
  e [console Dongle-M](https://dongle.sonoff.tech/guide/dongle-m/web_console/)
- [Comando zeroconf di Home Assistant 2026.12.3](https://github.com/home-assistant/core/blob/2026.12.3/homeassistant/components/zeroconf/websocket_api.py)
- [Proxy](https://github.com/home-assistant/supervisor/blob/main/supervisor/api/proxy.py)
  e [Ingress](https://github.com/home-assistant/supervisor/blob/main/supervisor/api/ingress.py)
  del Supervisor
- [Comunicazione delle app](https://developers.home-assistant.io/docs/apps/communication/)
- [Gestione dei download nell'app Android](https://github.com/home-assistant/android/blob/main/app/src/main/kotlin/io/homeassistant/companion/android/frontend/download/FrontendDownloadManager.kt)
- [Elenco dei firmware della Dongle-M](https://dongle-ota.sonoff.co/dongle-m-v2/firmwares/release_latest.json)
- [hass_ingress](https://github.com/lovelylain/hass_ingress)
