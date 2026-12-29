# Fattibilità: antenne SMLIGHT SLZB

> **Aggiornamento:** lo specchio per la serie 3.4 è stato realizzato nella versione
> 0.4.0, dopo questo studio. Le scelte fatte sono in fondo alla pagina.

Studio per mostrare la console SMLIGHT nell'app. Dalla versione 0.3.0 queste antenne
compaiono nell'elenco.

## In breve

**È possibile, ma richiede uno specchio diverso** da quello SONOFF, più grande e con
più rischi. Conviene aspettare che la nuova interfaccia 3.5.0 sia stabile, perché
sostituisce quella attuale.

## Come è stato verificato

- Su una SLZB-MR3 in uso ho letto solo la pagina iniziale e quattro file statici
  (`functions.js`, `webAuth.js`, `beApp.js`, `merged.css`), con richieste GET.
- Non ho chiamato le sue API, non ho fatto il login e non ho usato le porte Zigbee.
- La pagina letta appartiene alla serie 3.4. Le informazioni sulla 3.5.0 vengono dal
  manuale SMLIGHT e non sono state provate.

## Confronto

| | SONOFF Dongle-M | SMLIGHT serie 3.4 |
|---|---|---|
| Pagine | Una sola | Molte, caricate una alla volta |
| Percorsi | Uno da adattare | Decine, quasi tutti assoluti (`/api2`, `/settings/…`) |
| Dati in diretta | WebSocket | Eventi dal server (`/events`) |
| Modifiche | Nel WebSocket | Richieste HTTP POST e anche GET |
| Firmware | Nel WebSocket | Caricamento HTTP di file |
| Login | Sfida e risposta SHA-256 | Sfida e risposta MD5 (Digest), pagina `/login` |

## Rilevamento

L'antenna si annuncia come `_slzb-06._tcp`. Si può trovare con lo stesso metodo usato
per SONOFF, senza nuovi permessi.

## Difficoltà

1. **Percorsi assoluti.** Dentro Ingress porterebbero fuori dall'app. Vanno adattati
   in HTML, JavaScript, icone, moduli e navigazione. Ogni aggiornamento di SLZB-OS
   può romperli.
2. **Una GET può agire.** Per esempio `/api2` con `action=4` riavvia radio o
   dispositivo. Lo specchio non potrebbe quindi distinguere letture e modifiche dal
   solo tipo di richiesta.
3. **Login.** Funziona con pagine e intestazioni proprie. Resta da verificare come
   viene ricordata la sessione e se funziona attraverso Ingress.
4. **Pagina OTBR (Thread).** Contatta un'altra porta dell'antenna direttamente dal
   browser: da fuori casa non funzionerebbe senza un passaggio dedicato.
5. **Indirizzi mostrati.** Alcune pagine usano l'indirizzo del browser per creare la
   configurazione di Zigbee2MQTT o ZHA. Va sostituito con quello dell'antenna.
6. **Servizi esterni.** Lingue, firmware e alcune funzioni arrivano da
   `updates.smlight.tech`, contattato dal browser.

## La nuova interfaccia 3.5.0

Secondo il manuale:

- sostituisce l'interfaccia della 3.4;
- usa una nuova API v3, con un WebSocket e una sessione tramite cookie;
- la vecchia API v2 verrà tolta;
- l'antenna blocca per il resto del minuto dopo 5 password sbagliate.

Uno specchio scritto oggi per la 3.4 andrebbe quindi in gran parte rifatto.

Il manuale non parla di Ingress, iframe o reverse proxy.

## Alternativa già disponibile

Home Assistant ha un'integrazione ufficiale
[SMLIGHT SLZB](https://www.home-assistant.io/integrations/smlight/) per sorvegliare e
gestire questi dispositivi. Non mostra la console completa.

## Proposta

1. Aspettare la 3.5.0 stabile e ripetere questa analisi.
2. Se la nuova pagina usa pochi percorsi e un solo WebSocket, riusare le parti già
   pronte: rilevamento, scelta dell'antenna, collegamento unico e "Usa qui".
3. Pubblicare prima una versione senza accesso automatico.

## Regole da mantenere

- Mai le porte 6638 e 7638, usate dalla rete Zigbee.
- Nessuna chiamata API non sicuramente di sola lettura durante le prove.

## Scelte della versione 0.4.0

- La versione si riconosce dai file statici. Se non è una 3.4 con la struttura prevista,
  la console non viene adattata.
- L'indirizzo di ogni console aperta contiene una chiave casuale, legata all'utente.
- Ogni richiesta che può agire porta un codice accettato una volta sola. Anche se browser
  o Home Assistant la ripetono, l'antenna la riceve una volta.
- La libreria HTTP usata dall'app ripete da sola una GET se il collegamento cade. È stato
  disattivato e un test lo controlla.
- Un upload viene inviato all'antenna solo quando è arrivato tutto.
- Una regola di sicurezza del browser blocca ciò che prova a uscire dal pannello.
- Restano da verificare su un'antenna vera: contenuto delle singole pagine, sessione per
  cookie o per IP, upload reali. Vedi [PROVE-0.4.0.md](PROVE-0.4.0.md).

## Fonti

- [API v2](https://smlight.tech/support/manuals/books/slzb-os/page/api-v2-home-assistant-integration)
- [Panoramica API](https://smlight.tech/support/manuals/books/slzb-os/page/api-overview)
- [Sicurezza](https://smlight.tech/support/manuals/books/slzb-os/page/security)
- [Nuova interfaccia 3.5.0](https://smlight.tech/support/manuals/books/slzb-os/page/the-new-web-interface-350)
