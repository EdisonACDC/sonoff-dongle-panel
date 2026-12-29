# Prove della versione 0.1.0

Durante queste prove non riavviare, non aggiornare e non cambiare impostazioni
dell'antenna. Se la rete Zigbee dà problemi, ferma l'app e interrompi.

Segna solo **sì** o **no**. Non inviare password o schermate con chiavi di rete.

## 1. Prove di base

| Prova | PC in casa | PC con Nabu Casa | Telefono, app in Wi-Fi | Telefono, app in rete mobile |
|---|---|---|---|---|
| Si apre la pagina di login | | | | |
| Il login funziona | | | | |
| L'uptime avanza da solo per 2 minuti | | | | |
| Cambio pagina (Firmware, poi Panoramica) | | | | |
| Ricarica: la console si riapre | | | | |
| Dopo la ricarica richiede la password? | | | | |

Alla fine controlla che i dispositivi Zigbee rispondano ancora.

## 2. L'antenna ricorda il login in base all'IP?

Servono il PC e il telefono, entrambi in casa.

1. Chiudi tutte le pagine della console, sul PC e sul telefono.
2. Sul **PC**, apri il pannello in Home Assistant e fai il login. Lascialo aperto.
3. Sul **telefono**, apri il pannello nell'app di Home Assistant.
   **Prova A:** chiede la password?
4. Sul **telefono**, in Wi-Fi, apri una finestra anonima del browser e vai
   direttamente a `http://dongle-m.local`. **Prova B:** chiede la password?
5. Chiudi tutto, aspetta un minuto e riapri il pannello sul PC.
   **Prova C:** chiede la password?

| A | B | Significato |
|---|---|---|
| Sì | Sì | L'antenna **non** ricorda l'IP: va bene |
| No | Sì | L'antenna ricorda l'IP di Home Assistant: **da risolvere** |
| No | No | Un login apre la console a tutti, anche fuori da Home Assistant |
| Sì | No | Risultato inatteso: ripeti la prova |

La prova C dice se l'accesso resta valido dopo aver chiuso la pagina.

## Se qualcosa non va

Copia il registro dell'app (**Impostazioni → App → Remote Dongle Mirror →
Registro**). Può contenere l'IP locale dell'antenna: toglilo se lo pubblichi.
