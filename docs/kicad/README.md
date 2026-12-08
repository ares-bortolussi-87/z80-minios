# Z80 MiniOS · schema KiCad revisione A

Aprire `Z80-RevA.kicad_pro` e poi lo schema nel gestore KiCad 10. La libreria dei simboli e la tabella locale devono restare nella stessa cartella del progetto. I sedici indirizzi e gli otto dati sono disegnati come 24 fili individuali. Il punto pieno indica una giunzione del medesimo filo. Le selezioni EEPROM e SRAM e le linee TX/RX verso J1 e J2 sono tracciate per intero. Sono tracciati anche i fili di decoder, UART, clock e reset. I condensatori da 100 nF sono disegnati accanto al loro integrato e i pull-up sono collegati ai rispettivi segnali. Sul pin 2 di U9 il ramo /RD usa la relativa etichetta. Le etichette di alimentazione identificano +5 V e massa comuni. Il PDF vettoriale mostra lo stesso schema ed è riprodotto nell’ultima pagina del manuale Word.

```sh
kicad-cli sch erc --exit-code-violations Z80-RevA.kicad_sch
kicad-cli sch export pdf -o Z80-RevA.pdf Z80-RevA.kicad_sch
```

Per l’installazione manuale su macOS usare `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli` se il comando non è nel PATH.

Verificato con KiCad 10.0.8. L’ERC ha restituito 0 errori e 0 avvisi. La netlist è stata confrontata con il cablaggio di CPU, memorie, UART, CompactFlash e reset. Il circuito richiede ancora verifica al banco. La mappa è quella della revisione A con 32 KiB di EEPROM e 32 KiB di SRAM. X1 è rappresentato come oscillatore DIP-14 con OE attivo alto e richiede un modello con piedinatura compatibile. Lo SC145 e le interfacce modem sono moduli esterni. Il progetto contiene lo schema di cablaggio, senza layout PCB o impronte assegnate.
