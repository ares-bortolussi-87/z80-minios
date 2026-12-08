# Computer Z80 minimale · revisione A

Manuale di cablaggio, mappa hardware e piano di collaudo. Progetto verificato su schemi e datasheet. Il prototipo, la compatibilità della singola CompactFlash e le temporizzazioni al banco devono ancora essere collaudati.

## 1. Configurazione di riferimento

Z84C00 CMOS DIP-40, bus a 5 V, clock fisso a 1,8432 MHz, EEPROM da 32 KiB, SRAM da 32 KiB, una UART per il terminale e una per il modem. Per l'archiviazione si usa un modulo SC145 con adattatore IDE–CompactFlash passivo. La seconda UART e il disco si possono montare dopo il primo avvio. Il Mac fornisce schermo e tastiera tramite terminale USB–seriale. Un'applicazione grafica sul Mac potrà usare un protocollo dedicato sulla stessa porta.

```text
                     ┌─ EEPROM 32 KiB ─ firmware di avvio
             bus ────┼─ SRAM 32 KiB ─ stack, kernel, applicazioni
Z84C00 ──────────────┼─ UART A ─ USB–seriale ─ terminale Mac
                     ├─ UART B ─ interfaccia seriale ─ modem opzionale
                     └─ SC145 ─ adattatore IDE ─ CompactFlash
```

| Spazio | Intervallo | Funzione |
|---|---|---|
| Memoria | 0000h–7FFFh | EEPROM in sola lettura. Il reset parte da 0000h. |
| Memoria | 8000h–FFFFh | SRAM statica. |
| I/O | 10h–17h | CompactFlash, registri ATA primari. |
| I/O | 80h–87h | UART A, console. |
| I/O | 88h–8Fh | UART B, modem. |

La decodifica I/O usa i soli otto bit bassi dell'indirizzo. I registri interni della CPU conservano valori di lavoro. I file e il sistema aggiornabile risiedono sul disco. La EEPROM conserva il firmware anche senza disco, mentre la SRAM perde il contenuto quando si spegne la scheda.

## 2. Componenti e strumenti

| Rif. | Qtà | Componente |
|---|---:|---|
| U1 | 1 | Z84C00 CMOS DIP-40 a 5 V, grado da almeno 4 MHz. Verificare codice e autenticità prima dell'acquisto. |
| U2 | 1 | AT28C256 PDIP-28 a 5 V, accesso nominale massimo 150 ns. |
| U3 | 1 | AS6C62256-55PIN PDIP-28, SRAM 55 ns alimentata a 5 V. |
| U4 | 1 | SN74HCT139N PDIP-16, decodifica memoria. |
| U5 | 1 | SN74HCT138N PDIP-16, decodifica UART. |
| U6 | 1 | SN74HCT14N PDIP-14, reset con ingressi Schmitt. |
| U7, U8 | 1–2 | SC16C550BIN40 PDIP-40. U8 è opzionale al primo avvio. |
| U9 | 1 | SN74HCT32N PDIP-14, strobi I/O. |
| U10 | 1 | SN74AHCT125N PDIP-14, buffer di clock. C13 = 100 nF. |
| U11 | 1 | MCP120-475DI/TO TO-92, supervisore. R29 = 1 kΩ, C14 = 100 nF. |
| X1 | 1 | Oscillatore attivo CMOS 5 V, 1,8432 MHz, duty cycle 45–55%, uscita HCMOS verso l’ingresso del buffer U10. Modello CTS MXO45T-3C-1M843200, piedinatura nella sezione 9. |
| R, C | vari | 100 nF ceramico per ogni integrato e oscillatore, 47 µF per ingresso alimentazione, 100 kΩ e 1 µF per reset, 1 kΩ per pulsante, 10 kΩ per pull-up, inclusi R21–R28 per D0–D7, un 1N4148. |
| J1, J2 | 1–2 | Connettori seriali logici a tre pin. |
| J3 | 1 | Presa femmina a 40 vie per SC145, oppure cavetto corto con orientamento marcato. |
| Disco | 1 | SC145 revisione 1.1, adattatore IDE–CF passivo con collegamento 40 pin, carta CF True IDE che supporti il trasferimento PIO a 8 bit. |
| Banco | 1 | Alimentatore regolato a 5 V con limite di corrente, multimetro, oscilloscopio o analizzatore logico a ingressi compatibili con 5 V, programmatore per AT28C256, USB–UART a logica 5 V. |

Usare zoccoli e millefori saldata con fili corti e una massa comune solida. Per un primo montaggio su breadboard tenere stretto il bus e lasciare scollegato il disco finché la console funziona. Identificare pin 1, tacca e numerazione dall'alto prima di cablare. Alimentare unicamente con il 5 V regolato. Mettere i 100 nF tra alimentazione e massa accanto ai pin di ogni chip e il 47 µF all'ingresso, rispettando la polarità. Il polo positivo dell'alimentazione dell'adattatore USB resta scollegato.

## 3. Bus CPU e memorie

Ogni riga elenca i pin nello stesso ordine dei segnali. Unire solo pin omonimi della stessa riga. Il prefisso `/` indica livello attivo basso.

| Segnali in ordine | U1 Z80 | U2 EEPROM | U3 SRAM |
|---|---|---|---|
| A0–A7 | 30, 31, 32, 33, 34, 35, 36, 37 | 10, 9, 8, 7, 6, 5, 4, 3 | 10, 9, 8, 7, 6, 5, 4, 3 |
| A8–A14 | 38, 39, 40, 1, 2, 3, 4 | 25, 24, 21, 23, 2, 26, 1 | 25, 24, 21, 23, 2, 26, 1 |
| D0–D7 | 14, 15, 12, 8, 7, 9, 10, 13 | 11, 12, 13, 15, 16, 17, 18, 19 | 11, 12, 13, 15, 16, 17, 18, 19 |
| /RD → /OE | 21 | 22 | 22 |
| /WR → /WE | 22 | 27 a +5 V | 27 |
| /CE | — | 20 da U4.4 | 20 da U4.5 |
| +5 V, GND | 11, 29 | 28, 14 | 28, 14 |

**U4, SN74HCT139.** Pin 16 a +5 V, 8 a GND. Collegare pin 1 a U1.19 (/MREQ), pin 2 a U1.5 (A15), pin 3 a GND. Le uscite 4 e 5 vanno rispettivamente a U2.20 e U3.20. Lasciare aperti 6 e 7. Disabilitare la seconda metà con pin 15 a +5 V, 14 e 13 a GND e 9–12 aperti. In questo modo con /MREQ attivo è attivo un solo /CE. Nei cicli di refresh /RD e /WR sono inattivi.

**Segnali rimanenti U1.** Collegare il clock al 6 e /RESET al 26. Mettere un pull-up individuale da 10 kΩ su /INT (16), /NMI (17), /WAIT (24), /BUSREQ (25), /MREQ (19), /IORQ (20), /RD (21) e /WR (22). I primi quattro tengono inattivi gli ingressi. Gli altri mantengono inattivi i controlli quando la CPU rilascia il bus al reset. /HALT (18), /BUSACK (23), /M1 (27) e /RFSH (28) possono restare aperti o andare a punti di misura.

## 4. Clock e reset

Collegare X1.8 a U10.2 (CLK_X1). Il buffer non invertente U10.3 pilota CLK verso U1.6, U7.16 e U8.16. Collegare U10.1 a massa per abilitarlo. X1.1 va a +5 V. Misurare il clock bufferizzato su TP3 e sul pin U1.6. Se hai già cablato la revisione A precedente, rimuovi il collegamento diretto da X1.8 ai tre ingressi. I tre ingressi devono ricevere CLK soltanto da U10.3, mentre X1.8 va soltanto a U10.2.

U10 SN74AHCT125N (PDIP-14). Pin 14 a +5 V e pin 7 a GND, con C13 da 100 nF tra i due vicino al chip. Le abilitazioni delle tre sezioni inutilizzate (pin 4, 10 e 13) vanno a +5 V. I rispettivi ingressi 5, 9 e 12 vanno a GND. Lasciare aperte le uscite 6, 8 e 11.

U6 ha pin 14 a +5 V e pin 7 GND. Il nodo RC va al pin 1, con 100 kΩ verso +5 V e 1 µF verso GND. Il pulsante normalmente aperto scarica il nodo verso GND attraverso 1 kΩ. Montare un 1N4148 con anodo al nodo RC e catodo al +5 V per favorire la scarica a spegnimento. U6.2 è RESET attivo alto e va a U6.3, U5.5 e ai pin 35 delle UART. U6.4 è /RESET e va a U1.26 e J3.20. Collegare a GND gli ingressi U6.5, 9, 11 e 13 e lasciare aperte le rispettive uscite 6, 8, 10 e 12.

Il reset deve rimanere attivo per almeno tre cicli della CPU con clock e alimentazione stabili. Il supervisore U11 mantiene attivo il reset durante la salita del 5 V. Ripetere le prove con accensione normale, rampa lenta, pulsante e spegnimento/riaccensione ravvicinati.

U11 è il supervisore Microchip MCP120-475DI/TO, variante TO-92 con piedinatura D. Pin 1 /POR verso R29 da 1 kΩ e poi al nodo RESET_RC, pin 2 a +5 V e pin 3 a GND. Mettere C14 da 100 nF tra pin 2 e 3 vicino al supervisore. L’uscita open drain di U11 agisce soltanto sul nodo RC. U6 continua a generare RESET e /RESET. Su un prototipo già cablato si aggiungono U11, R29 e C14 al nodo comune a U6.1, R1, C1 e D1. Lasciare in sede il pulsante e il circuito RC. Il pin 1 del supervisore deve raggiungere il nodo attraverso R29.

## 5. UART e connettori

U5 ha pin 16 a +5 V e 8 a GND. Collegare pin 1, 2, 3 ad A3, A4, A5 rispettivamente, pin 4 ad A6, pin 5 a RESET alto e pin 6 ad A7. U5.15 seleziona U7, U5.14 seleziona U8. Le restanti uscite sono aperte. La selezione dipende dall'indirizzo e si stabilizza prima degli strobi I/O.

U9 ha pin 14 a +5 V e 7 a GND. Pin 1 a /IORQ e 2 a /RD, uscita 3 = /IO_RD. Pin 4 a /IORQ e 5 a /WR, uscita 6 = /IO_WR. Mettere a GND gli ingressi 9, 10, 12 e 13, lasciando aperte le uscite 8 e 11. Le UART hanno un accesso soltanto quando coincidono selezione e strobe. Durante un ciclo di memoria /IORQ tiene entrambi gli strobi alti.

| Pin SC16C550BIN40 | Rete o destinazione |
|---|---|
| 1–8 | D0–D7 in ordine. |
| 9, 15 | Unire RCLK (9) al proprio /BAUDOUT (15). |
| 10, 11 | RX, TX al proprio connettore. Pull-up 10 kΩ su RX. |
| 12, 13 | CS0, CS1 a +5 V. |
| 14 | /CS2, da U5.15 per U7 e U5.14 per U8. |
| 16, 17 | XTAL1 al clock comune. XTAL2 aperto. |
| 18, 19 | /IOW attivo basso (18) da U9.6. IOW attivo alto (19) a GND. |
| 20 | GND. |
| 21, 22 | /IOR attivo basso (21) da U9.3. IOR attivo alto (22) a GND. |
| 25 | /AS a GND, selezione trasparente. |
| 26, 27, 28 | A2, A1, A0 rispettivamente. |
| 35 | RESET alto da U6.2. |
| 36–39 | Ingressi /CTS, /DSR, /DCD e /RI, ciascuno con pull-up 10 kΩ. |
| 40 | +5 V. |
| 23, 24, 29–34 | Uscite aperte, INT compresa. |

J1 e J2, visti dalla scheda e marcati sul supporto, hanno **1 GND, 2 TX, 3 RX**. Collegare GND a GND, TX a RX e RX a TX. J1 usa un adattatore USB–UART con I/O realmente compatibile a 5 V. J2 può usare un modulo a logica 3,3 V via traslatore nei due sensi, oppure un modulo transceiver TTL 5 V ↔ RS-232 per un modem RS-232. In quest'ultimo caso, con scheda come DTE e modem DCE, il DB9 DTE porta TXD al pin 3, RXD al 2, GND al 5. Verificare le assegnazioni del modulo e del modem e configurare comunicazione senza controllo di flusso per il cavo a tre fili. Tenere separati i connettori logici e RS-232. Alimentare il modem secondo le sue specifiche.

### Registri usati dal firmware

Per ciascuna UART, a partire dalla propria porta base, offset 0 = RX/TX e offset 1 = IER con DLAB a zero. Con DLAB a uno, offset 0 e 1 sono DLL e DLM. Offset 2 = FCR in scrittura, offset 3 = LCR, offset 4 = MCR, offset 5 = LSR, offset 7 = scratch. Scrivere LCR=80h, DLL=0Ch, DLM=00h, LCR=03h, IER=00h, FCR=07h, MCR=00h. Si ottiene **9600 baud, 8N1**, FIFO abilitate e interrupt disabilitati. In polling il bit 0 di LSR segnala ricezione e il bit 5 disponibilità a trasmettere. I bit di errore vanno controllati durante i trasferimenti. Il caricatore invia un byte alla volta e aspetta la conferma prima di proseguire. Dopo un rifiuto o un timeout, ricominciare il trasferimento dal prompt ROM.

## 6. Disco CompactFlash

Usare il modulo **SC145 v1.1** e il suo schema ufficiale per il montaggio. Sulla scheda principale J3 è una presa cablata per il connettore P1 del modulo. Collegare i pin sotto elencati con fili corti, usando l'orientamento di P1 del produttore.

| J3 | Rete | J3 | Rete |
|---|---|---|---|
| 9–16 | A7–A0, in ordine decrescente | 27–34 | D0–D7, in ordine crescente |
| 17 | GND | 18 | +5 V |
| 20 | /RESET | 24 | /WR |
| 25 | /RD | 26 | /IORQ |

Gli altri pin di J3 restano aperti. Sul connettore IDE P2 dello SC145 allineare il pin 1 e configurare l’adattatore come master singolo a 5 V. Prima del montaggio, verificare se l’adattatore accetta il +5 V su P2.20 oppure ha il foro 20 bloccato. Nel primo caso, alimentarlo da P2.20 solo se previsto dal modello e con JP1 chiuso. Nel secondo, usare un header senza pin 20 e portare il +5 V al morsetto dedicato dell’adattatore, con massa comune. Usare una sola alimentazione e inserire o rimuovere modulo e carta a scheda spenta. J3.20 sulla scheda Z80 è invece /RESET.

| Porta | Lettura | Scrittura |
|---|---|---|
| 10h | Dati | Dati |
| 11h | Error | Features |
| 12h | Sector Count | Sector Count |
| 13h–15h | LBA basso, medio, alto | LBA basso, medio, alto |
| 16h | Device/Head | Device/Head |
| 17h | Status | Command |

Il driver usa ATA PIO con LBA28, un settore da 512 byte per operazione e polling con timeout. Dopo il reset attende BSY=0, DRDY=1 e DRQ=0, seleziona il master e ripete l’attesa prima di abilitare la modalità a 8 bit con SET FEATURES EFh, sottofunzione 01h. Attende la fine del comando e verifica ERR prima del primo trasferimento. La ROM usa READ SECTORS 20h e controlla BSY, DRQ, ERR e DF nelle rispettive fasi, compreso lo stato finale del comando. La scrittura è prevista per il micro OS. Richiederà verifiche di stato e il flush quando richiesto e supportato dalla carta. Nessuna dipendenza dal registro Alternate Status. La singola CF va qualificata con dati noti, prova di scrittura su supporto di test e rilettura dopo spegnimento. Una CF che rifiuta il comando a 8 bit rimane fuori dalla configurazione.

## 7. Dal banco a una macchina funzionante

1. **Ispezione a freddo.** A chip e alimentazione rimossi, verificare continuità pin per pin, orientamento degli zoccoli, assenza di corto tra +5 V e GND e isolamento tra reti adiacenti.
2. **Alimentazione e clock.** Dare alimentazione con limite di corrente adeguato alla sola scheda. Misurare la tensione su tutti gli zoccoli. Inserire a scheda spenta oscillatore e logica necessaria. Verificare 1,8432 MHz e le due polarità del reset.
3. **Primo fetch.** Programmare e rileggere una EEPROM con l'immagine build/boot.rom. Installare CPU, EEPROM e SRAM. Dopo il reset acquisire A0–A15, /MREQ e /RD. La prima lettura di istruzione avviene a 0000h con /CE EEPROM basso. Verificare che i /CE delle due memorie non risultino attivi insieme durante un accesso.
4. **RAM.** La ROM esegue il test distruttivo senza usare stack o routine CALL sull'area in prova. La ROM usa 55h, AAh e due pattern separati, byte alto e byte basso dell’indirizzo. Le prove approfondite al banco possono aggiungere walking bit e alias multipli. Dopo il test inizializzare lo stack. Se un pattern fallisce, la ROM emette ! sulla console e si ferma prima di usare lo stack.
5. **Console.** Installare U7, verificare dal terminale l'inizializzazione della UART. Collegare il terminale a 9600 8N1 disabilitando l'eco locale. Verificare messaggio di avvio, eco reale, righe e caratteri ripetuti. Misurare /CS e /IOR o /IOW al pin UART e confrontare setup, durata e hold con il datasheet.
6. **Caricamento senza disco.** Inviare un programma di test con lunghezza, CRC e conferma per ogni byte. Verificare che il firmware rifiuti una CRC errata o una lunghezza fuori limite. Il caricamento parte sempre da A000h. Il programma valido deve partire e poter tornare al prompt.
7. **Disco e UART B.** Sullo SC145 verificare i livelli e i tempi anche su P2 /DIOR e /DIOW. Avviare la ROM con una carta di prova preparata sul computer host e rileggere il settore di boot dopo un ciclo di alimentazione. Il collaudo della scrittura dal micro OS seguirà l'implementazione del driver. Provare avvio con carta scollegata, immagine corrotta e timeout. Collaudare U8 separatamente con loopback o con modem e verificare che la console resti operativa.
8. **Registrare l'esito.** Annotare modelli effettivi, tensione, clock, misure dei tempi e riferimento della CF. Compatibilità software e integrità del disco diventano criteri di accettazione dopo il primo avvio.

## 8. Emulatore e software previsto

L'emulatore implementa la CPU Z80, la ROM in sola lettura, la SRAM volatile, le porte I/O sul byte basso, le due UART indipendenti e il sottoinsieme ATA usato dal driver. Il terminale host rappresenta UART A. Un secondo canale byte-stream può rappresentare il modem. Il disco è un file binario a settori da 512 byte. Per gli ingressi non mappati l'emulatore può restituire FFh come convenzione, mentre sul circuito i pull-up R21–R28 portano alto il bus dati libero dopo il tempo di assestamento. Simulare esplicitamente disco assente, errore e timeout. Il binario di boot deve essere identico su emulatore e scheda.

| RAM | Piano iniziale |
|---|---|
| 8000h–9FFFh | Kernel, massimo 8 KiB inclusi i dati statici. |
| A000h–E7FFh | Area del binario applicativo caricato dalla ROM, massimo 18 KiB. |
| E800h–EFFFh | Stack applicativo riservato, 2 KiB. |
| F000h–F7FFh | Buffer di settore e area di lavoro firmware/kernel. |
| F800h–FFFFh | Stack firmware/kernel. Inizio SP=0000h, prima PUSH scrive agli ultimi indirizzi della RAM. |

**ROM di avvio.** Contiene reset, diagnostica e un prompt di recupero. Carica in RAM il kernel dalla CF, dopo aver verificato firma di formato con versione, numero di settori e CRC. Il punto d'ingresso è fisso a 8000h. Gli errori portano al prompt seriale. Il caricatore seriale permette di sperimentare e recuperare la macchina prima che il disco funzioni.

**Micro OS.** Singola applicazione in primo piano e shell. Offre console, directory, lettura, scrittura e ritorno alla shell. Una tabella di salti a indirizzo fisso nel kernel, versionata, evita che le app dipendano dalle posizioni delle routine interne. Prima di implementarla fissare convenzioni dei registri, codici d'errore, limiti dei file, layout del volume e comportamento in caso di interruzione durante un salvataggio. Il disco può iniziare con area riservata al kernel e directory a dimensione fissa. Il kernel resta aggiornabile senza cambiare EEPROM.

**Micro suite.** Tre binari assembly separati, progettati per la stessa ABI. Calendario mensile con data inserita da console e appuntamenti su disco, editor a righe per documenti e posta locale con bozze, entrata e uscita. Il modem è facoltativo per l'uso locale. Per la posta Internet un gateway su Mac o sul modulo può gestire rete, TLS e autenticazione. La UI grafica lato Mac è una fase successiva.

Possiamo scrivere e provare la ROM iniziale, il modello in emulazione e lo scheletro del kernel con questo contratto hardware. Il caricamento da CompactFlash su scheda richiede le prove sul modulo e sulla carta. Per sviluppare le tre app in parallelo ai driver serve prima fissare la versione iniziale dell'ABI e del formato disco.

## 9. Modelli di riferimento e punti di misura

| Rif. | Modello | Piedinatura e montaggio |
|---|---|---|
| X1 | CTS MXO45T-3C-1M843200 | 1 = OE a +5 V, 7 = GND, 8 = CLK, 14 = +5 V. Riferimento sul contenitore in corrispondenza del pin 1. |
| J1 e J2 | Molex 22-23-2031 | KK 254, 3 vie a passo 2,54 mm. Sul lato scheda 1 = GND, 2 = TX, 3 = RX. Marcare il pin 1 anche sul cavetto. |
| J3 | Samtec SSQ-140-01-L-S | Presa 1 × 40 da 2,54 mm per SC145. La presa non è polarizzata. Marcare il pin 1 e allinearlo con P1.1. |
| J4 | Phoenix Contact 1715721 | Morsettiera a vite a 2 poli, passo 5,08 mm. Il pin 1 riceve +5 V regolati e il pin 2 è GND. Marcare + e − sul supporto. |

Usare piazzole o anelli di test isolati dal cablaggio vicino. Serigrafare TP1–TP11 sulla millefori. Collegare la massa della sonda a TP2 prima delle misure. Usare un oscilloscopio o un analizzatore con ingressi compatibili a 5 V.

| Punto | Segnale | Valore atteso |
|---|---|---|
| TP1 | +5 V | A scheda accesa circa 5,0 V rispetto a TP2. Controllare anche VCC ai chip. |
| TP2 | GND | Riferimento della sonda. Continuità con J4.2 a scheda spenta. |
| TP3 | CLK | 1,8432 MHz, periodo circa 542,5 ns. Controllare anche su U1.6. |
| TP4 | /RESET | Basso durante reset, alto a riposo. Verificare almeno tre periodi di clock stabile prima del rilascio. |
| TP5 | /MREQ | Impulsi bassi nelle letture e scritture di memoria. Acquisire insieme a TP4 e TP6 per vedere il primo fetch. |
| TP6 | /RD | Impulsi bassi in lettura. Dopo il reset coincide con /MREQ nella prima lettura dalla ROM. |
| TP7 | /WR | Impulsi bassi durante il test SRAM e durante le scritture I/O. Per distinguere la RAM osservare anche /MREQ. |
| TP8 | A_TX | Alto a riposo. Sul banner i bit durano circa 104 µs a 9600 baud, 8N1. |
| TP9 | A15 | Basso al primo fetch in 0000h. Alto durante un accesso alla SRAM da 8000h in su. |
| TP10 | /CE_ROM | Basso durante un ciclo di memoria con A15 basso. Al primo fetch deve essere basso insieme a /RD. |
| TP11 | /CE_RAM | Basso durante un ciclo di memoria con A15 alto. Controllarlo insieme a /WR durante il test SRAM. |

Verificare prima alimentazione e massa, poi clock e reset. Con ROM nota e senza CompactFlash, acquisire /MREQ e /RD al rilascio del reset. Controllare /WR durante il test SRAM e infine TX quando appare il banner.

## 10. Diagnosi del bus dati e selezione delle memorie

R21–R28 sono otto resistenze da 10 kΩ. R21 collega D0 a +5 V, R22 collega D1 a +5 V, e così via fino a R28 su D7. Quando nessun integrato pilota i dati, i pull-up portano il byte verso FFh. Una linea pilotata bassa assorbe circa 0,5 mA dal proprio pull-up a 5 V.

Selezione memoria. Acquisire TP9, TP10, TP11 e /RD o /WR. Durante il primo fetch risponde la EEPROM. Durante il test SRAM risponde la SRAM. Controllare che i due /CE non siano bassi insieme mentre /RD o /WR sono attivi. Per la verifica della selezione, ignorare i cicli di refresh con entrambi gli strobi inattivi.

Avvio senza CompactFlash. Scollegare SC145 a scheda spenta. Acquisire /IORQ, /RD e D0–D7 all’accensione, con indirizzo I/O 17h, e verificare FFh alla fine della lettura. La ROM deve tornare al prompt. Ripetere dopo un riavvio a caldo. Con il modulo montato verificare separatamente il caso senza carta e l’avvio con una CF nota.

La lettura a bus libero dipende anche dalla capacità del cablaggio, dalla sonda e dalle dispersioni. Verificare che i dati raggiungano il livello alto in tempo e che i livelli bassi restino corretti con un dispositivo attivo. L’emulatore verifica il comportamento della ROM, mentre livelli e tempi si misurano sulla scheda.

## 11. Verifica delle temporizzazioni al banco

La ROM ora attende BSY=0, DRDY=1 e DRQ=0 prima di configurare la CompactFlash. Una risposta iniziale 00h è ammessa durante questa attesa. FFh indica bus libero e interrompe il tentativo. Se la carta resta bloccata oltre il limite, la ROM torna al suo prompt. Questo comportamento è verificato in emulazione.

**Clock e reset.** Il clock da 1,8432 MHz ha un periodo di 542,5 ns. A alimentazione stabile occorrono almeno tre cicli completi di clock in reset. Acquisire insieme +5 V su TP1, CLK su TP3 e /RESET su TP4. Ripetere a freddo, con il pulsante e dopo un breve spegnimento. Contare i cicli dopo che il clock è stabile, prima che /RESET torni alto.

**Lettura EEPROM e SRAM.** Per l’EEPROM da 150 ns, il percorso /MREQ → U4 → /CE → dati ha una stima parziale di 43 + 150 = 193 ns. Per la SRAM da 55 ns la stima parziale è 98 ns. I 43 ns si riferiscono alla specifica TI a 4,5 V e 50 pF. Misurare /CE, /RD e almeno una linea dati durante il primo fetch e durante una lettura SRAM. Verificare anche la finestra dall’indirizzo stabile e da /OE. Le somme parziali lasciano fuori indirizzo, altri percorsi, setup della CPU e carico reale.

**Dati con CF assente.** Con 10 kΩ, una capacità d’esempio di 50 pF dà una costante di tempo di 0,5 µs. A 100 pF sale a 1 µs. La capacità effettiva comprende ingressi, fili e sonda. Senza SC145, acquisire la lettura I/O 17h e campionare D0–D7 alla fine dello strobe. Verificare FFh e il prompt ROM. Con la CF montata, verificare sia i livelli alti e bassi sia i tempi sul lato P2 dello SC145.

**UART e CompactFlash.** L’emulatore prova l’ordine dei comandi e il polling. Le larghezze e i tempi di setup e hold sono elettrici e dipendono anche dalla carta. Su U7/U8 misurare selezione, strobe e dati secondo le figure NXP con /AS a massa. Sul connettore P2 misurare /DIOR e /DIOW durante l’avvio e confrontare con il datasheet della carta scelta.

## 12. Prove a carico completo e recupero dagli errori

Le prove in emulazione coprono un caricamento seriale da 18 KiB e controllano il primo byte di stack fuori dal buffer. Coprono inoltre CF che rifiuta la modalità a 8 bit, errore ATA dopo il trasferimento, uscita al prompt ROM quando la UART B è bloccata e invalidazione del vecchio programma seriale dopo un avvio MiniOS riuscito.

**Accensione e reset.** Il prodotto 100 kΩ × 1 µF vale 100 ms ed è la costante di tempo del nodo RC. La durata di /RESET dipende dalla soglia Schmitt e dalla salita del 5 V. L’oscillatore può impiegare fino a 10 ms a partire nelle condizioni di prova CTS. Acquisire TP1, TP3 e TP4 a freddo e dopo un breve spegnimento. Ripetere con il pulsante. Contare almeno tre periodi di clock stabile con /RESET basso e verificare che al rilascio parta il fetch a 0000h.

**Clock caricato.** A 1,8432 MHz un periodo vale circa 542,5 ns. Con duty cycle 45–55%, ciascun semiperiodo è nominalmente almeno 244 ns. Il datasheet CTS specifica un carico CMOS fino a 50 pF nell’intervallo di frequenza usato. Usare una sonda ×10 con massa corta. Con entrambe le UART montate, controllare frequenza, livelli, fronti e sovraelongazioni sul pin U1.6 e sui pin XTAL1 delle UART. Misurare il clock al ricevitore della linea, oltre che su X1.

**Selezione UART durante reset.** RESET alto disabilita U5. U9 combina /IORQ con /RD o /WR e le resistenze tengono questi controlli inattivi mentre la CPU è in reset. Durante RESET verificare /CS2 alto e /IOR e /IOW alti, quindi inattivi, sui pin 14, 21 e 18 del DIP. Dopo il rilascio, selezione, indirizzo e dati devono rispettare setup e hold del datasheet NXP.

**Alimentazione e livelli seriali.** Il riferimento comune è TP2. J1 e J2 portano segnali logici a 5 V. Un adattatore alimentato separatamente può pilotare RX quando il 5 V della scheda è spento. Collegare la massa prima di TX/RX. Per la prova iniziale collegare il cavo dati con alimentazioni disinserite e alimentare la scheda prima di trasmettere. A scheda spenta verificare che il cavo collegato non sollevi TP1, altrimenti scollegare il lato dati quando la scheda è spenta.

## 13. Margine di clock, diagnosi RAM e disponibilità

A 5,0 V il datasheet CTS specifica per carico CMOS un livello basso massimo di 0,1 × VCC = 0,50 V. L’ingresso CLK dello Z84C00 ammette al massimo 0,45 V. Sul livello alto, 0,9 × VCC = 4,50 V contro il minimo dello Z80 di VCC − 0,6 V = 4,40 V. U10 riceve il clock con soglie TTL e pilota un’uscita CMOS, aumentando il margine. Verificare su U1.6 il livello basso ≤ 0,45 V, il livello alto ≥ VCC − 0,6 V e i tempi dei fronti previsti per la sigla di CPU montata.

La ROM verifica la SRAM con 55h, AAh e due passaggi distinti che scrivono e rileggono prima il byte alto, poi il byte basso di tutti gli indirizzi. Due indirizzi distinti differiscono in almeno uno dei due passaggi. Un guasto simulato A0/A8 superava il vecchio test XOR e ora viene rilevato prima che lo stack sia inizializzato.

Lo Z84C00 è fuori produzione secondo il bollettino Zilog. Anche la famiglia SC16C550B è indicata come End of Life da NXP. Per montare il prototipo occorrono le versioni DIP documentate o ricambi qualificati sul banco. Prima di acquistare un ricambio, verificare piedinatura, polarità degli strobi, livelli a 5 V e funzionamento della UART a 9600 baud.

## 14. Reset con rampa lenta e disco occupato

Con una salita lineare ideale da 0 a 5 V in 500 ms e una costante RC di 100 ms, il vecchio nodo RESET_RC arriva a circa 3,51 V quando l’alimentazione raggiunge 4,50 V. Il timer RC da solo può quindi avere già superato la soglia dell’inverter. U11 monitora l’alimentazione, con soglia da 4,50 a 4,75 V e ritardo di rilascio di almeno 150 ms nelle condizioni specificate da Microchip. Il nodo RC si carica dopo che U11 ha rilasciato /POR.

Acquisire TP1 (+5 V), TP3 (CLK), TP4 (/RESET) e, se possibile, U11.1 (/POR). Provare una rampa lenta, un’accensione normale, un breve spegnimento e il pulsante. Misurare il ritardo da alimentazione stabilizzata a rilascio /POR e verificare almeno tre periodi di clock stabile prima del rilascio di /RESET. Misurare il 5 V anche su U11.2 con la CompactFlash montata.

La ROM emette comandi ATA solo quando BSY=0, DRDY=1 e DRQ=0. Se DRQ resta alto da un trasferimento precedente, la ROM ritorna al prompt senza scrivere nuovi comandi. Se B continua a fallire, premere RESET per riavviare CPU e scheda CF. Una prova in emulazione confronta il comportamento con una carta che mantiene DRQ alto.

## Riferimenti

- [Microchip MCP120/130](https://ww1.microchip.com/downloads/en/DeviceDoc/11184d.pdf)
- [ATA/ATAPI-6, bozza tecnica](https://pdos.csail.mit.edu/6.828/2018/readings/hardware/ATA-d1410r3a.pdf)

- [Zilog PS0178 · caratteristiche DC e tempi del clock](https://www.radiomag.com.de/datasheets/ps0178-19386.pdf)
- [CTS MXO45 · livelli di uscita](https://www.ctscorp.com/Files/DataSheets/Passives/FCP/Clock-Oscillators/clock-ocillators-MXO45_MXO45HS-datasheet.pdf)
- [TI SN74AHCT125 · soglie e piedinatura](https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf)
- [Bollettino Zilog Z84C00](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/6798/Limited_ZAC24-0029_Z80_Z84C00HB.pdf)
- [NXP SC16C550B · stato della famiglia](https://www.nxp.com/products/interfaces/uarts/5-v-3-3-v-and-2-5-v-uart-with-16-byte-fifos%3ASC16C550B?tab=Package_Quality_Tab)

- [Esempio SanDisk CompactFlash, timing PIO](https://media.digikey.com/pdf/Data%20Sheets/M-Systems%20Inc%20PDFs/SanDisk%20CompactFlash%20Memory.pdf)

- [CTS MXO45 e MXO45HS](https://www.ctscorp.com/Files/DataSheets/Passives/FCP/Clock-Oscillators/clock-ocillators-MXO45_MXO45HS-datasheet.pdf)
- [Molex 22-23-2031](https://www.molex.com/pdm_docs/sd/022232031_sd.pdf)
- [Samtec SSQ-140-01-L-S](https://www.samtec.com/products/ssq-140-01-l-s)
- [Phoenix Contact 1715721](https://www.phoenixcontact.com/us/products/1715721)

- [Zilog Z8400/Z84C00, piedinatura e timing](https://www.radiomag.com.de/datasheets/ps0178-19386.pdf)
- [Microchip AT28C256, tabella dei pin PDIP](https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/AT28C256-Industrial-Grade-256-Kbit-Paged-Parallel-EEPROM-Data-Sheet-DS20006386.pdf)
- [Alliance AS6C62256, pinout](https://www.alldatasheet.com/html-pdf/200995/ALSC/AS6C62256/202/2/AS6C62256.html)
- [TI SN74HCT139](https://www.ti.com/product/SN74HCT139) · [TI SN74HCT138](https://www.ti.com/product/SN74HCT138) · [TI SN74HCT14](https://www.ti.com/product/SN74HCT14) · [TI SN74HCT32](https://www.ti.com/product/SN74HCT32)
- [NXP SC16C550B, DIP-40 e interfaccia host](https://www.nxp.com/docs/en/data-sheet/SC16C550B.pdf)
- [Small Computer Central SC145, schema, distinta e file PCB](https://smallcomputercentral.com/rcbus/sc100-series/sc145-compact-flash-rc2014/) · [Bus RC2014](https://smallcomputercentral.com/rc2014-bus/specification-rc2014-bus/) · [Scelta e alimentazione dell'adattatore](https://smallcomputercentral.com/articles/compact-flash-adapter/)
