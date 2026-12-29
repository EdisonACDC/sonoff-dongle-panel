# Prove a mano della 1.1.0

Nessuna prova tocca le antenne o la rete Zigbee, a parte le console che apri tu.

1. **Aggiorna l'app.** Nessun errore nel registro, impostazioni uguali a prima. Se avevi inserito una
   chiave `DP2`, il messaggio non compare mai e "Ho già donato" dice "Grazie! Il messaggio della
   donazione è spento."
2. **Senza chiave:** un'ora dopo il primo avvio compare "Donazione consigliata", poi ogni 2 minuti,
   nell'elenco e sopra la console. Prima dell'ora non compare.
3. **Più tardi** ed Esc lo chiudono subito. La console sotto resta com'era, senza ricaricarsi.
4. **Fai una donazione** apre Ko-fi in una nuova scheda, da PC, Android e iPhone.
5. Mentre scrivi in un campo della console il messaggio non compare.
6. **Ho già donato:** Gmail, "Altra app di posta" e "Copia il testo" preparano indirizzo, oggetto e
   testo. Dopo il clic il messaggio resta spento 3 giorni.
7. Crea il codice con il tuo generatore, incollalo e premi **Attiva**: compare il ringraziamento.
8. Al primo backup o aggiornamento che devi fare davvero, controlla che il messaggio non compaia.
   Non fare un aggiornamento solo per questa prova.

I due tempi sono `FIRST_SECONDS` ed `EVERY_SECONDS`, in `sonoff_dongle_panel/app/donation.py`.
