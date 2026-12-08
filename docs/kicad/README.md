# Z80 MiniOS · schema KiCad revisione A

Aprire `Z80-RevA.kicad_pro` e poi lo schema nel gestore KiCad 10. La libreria dei simboli e la tabella locale devono restare nella stessa cartella del progetto. In alto ci sono due dorsali separate. A[0..15] porta gli indirizzi e D[0..7] porta i dati. Le diramazioni mostrano quali pin appartengono a ciascuna dorsale. Un incrocio tra dorsali senza punto di giunzione non è un collegamento. Le selezioni EEPROM e SRAM e le linee TX/RX verso J1 e J2 sono tracciate per intero. Le etichette ripetute delle altre reti si possono evidenziare nell’editor. Il PDF vettoriale mostra lo stesso schema ed è riprodotto nell’ultima pagina del manuale Word.

```sh
kicad-cli sch erc --exit-code-violations Z80-RevA.kicad_sch
kicad-cli sch export pdf -o Z80-RevA.pdf Z80-RevA.kicad_sch
```

Per l’installazione manuale su macOS usare `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli` se il comando non è nel PATH.

Verificato con KiCad 10.0.8. L’ERC ha restituito 0 errori e 0 avvisi. La netlist è stata confrontata con il cablaggio di CPU, memorie, UART, CompactFlash e reset. Il circuito richiede ancora verifica al banco. La mappa è quella della revisione A con 32 KiB di EEPROM e 32 KiB di SRAM. X1 è rappresentato come oscillatore DIP-14 con OE attivo alto e richiede un modello con piedinatura compatibile. Lo SC145 e le interfacce modem sono moduli esterni. Il progetto contiene lo schema di cablaggio, senza layout PCB o impronte assegnate.
