# Z80 MiniOS · schema KiCad revisione A

Aprire `Z80-RevA.kicad_pro` e poi lo schema nel gestore KiCad 10. La libreria dei simboli e la tabella locale devono restare nella stessa cartella del progetto. I sedici indirizzi e gli otto dati sono disegnati come 24 fili individuali. Il punto pieno indica una giunzione del medesimo filo. Le selezioni EEPROM e SRAM e le linee TX/RX verso J1 e J2 sono tracciate per intero. Sono tracciati anche i fili di decoder, UART, clock e reset. I condensatori da 100 nF sono disegnati accanto al loro integrato e i pull-up sono collegati ai rispettivi segnali. Il ramo /RD raggiunge con un filo il pin 2 di U9. I punti TP1–TP11 sono collegati alle reti di collaudo tramite etichette. Le etichette di alimentazione identificano +5 V e massa comuni. R21–R28 tengono alto il bus dati quando nessun dispositivo lo pilota. Il PDF vettoriale è riprodotto nel manuale Word, che include le acquisizioni di collaudo previste.

```sh
kicad-cli sch erc --exit-code-violations Z80-RevA.kicad_sch
kicad-cli sch export pdf -o Z80-RevA.pdf Z80-RevA.kicad_sch
```

Per l’installazione manuale su macOS usare `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli` se il comando non è nel PATH.

Verificato con KiCad 10.0.8. L’ERC ha restituito 0 errori e 0 avvisi. La netlist è stata confrontata con il cablaggio di CPU, memorie, UART, CompactFlash e reset. Il circuito richiede ancora verifica al banco. La mappa è quella della revisione A con 32 KiB di EEPROM e 32 KiB di SRAM. X1 è un CTS MXO45T-3C-1M843200 con OE attivo alto. La sua uscita CLK_X1 va a U10.2 e il buffer SN74AHCT125N su U10.3 alimenta la rete CLK di CPU e UART. U11 è il supervisore MCP120-475DI/TO. Agisce tramite R29 sul nodo RESET_RC. Modelli dei connettori, orientamento e misure attese sono in [HARDWARE.md](../../HARDWARE.md#9-modelli-di-riferimento-e-punti-di-misura). Lo SC145 e le interfacce modem sono moduli esterni. Il progetto contiene lo schema di cablaggio, senza layout PCB e con alcune impronte di riferimento assegnate.
