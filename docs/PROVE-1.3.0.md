# Prove a mano della 1.3.0 (Stato a colori)

La copia da installare si prepara come nella [guida della 1.2.0](PROVE-1.2.0.md). L'app legge soltanto.

1. **Primo avvio:** ogni rete ha un riquadro. Di solito è grigio, con da quanto tempo controlla. È giusto:
   servono 24 ore. Riavviando l'app il conto riparte da quanto copre il registro.
2. **Rosso:** togli la corrente a una presa Zigbee e comandala 3 volte in pochi minuti. Riapri la pagina
   dopo 5 minuti: il riquadro è rosso, con nome e ora giusti.
3. **Giallo:** dopo un'ora senza altri errori il riquadro diventa giallo.
4. **Verde:** dopo 24 ore senza errori, con Zigbee2MQTT, diventa verde. Con ZHA resta grigio.
5. **Non raggiungibile:** con ZHA un dispositivo spento da tempo dà il giallo, con il suo nome.
6. **Tocco:** ogni riquadro porta al dettaglio della sua rete.
7. **Pagina Antenne:** ogni antenna ha pallino e testo dello stesso colore del riquadro.
8. **Tema scuro e telefono:** testi e icone si leggono bene.
9. **Carico:** Home Assistant non rallenta con la lettura ogni 15 minuti.
