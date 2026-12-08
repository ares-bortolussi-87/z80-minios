# Z80 MiniOS

Bootloader in EEPROM e micro sistema operativo per un computer Z80 a 5 V. Il codice eseguito dallo Z80 è in assembly. I programmi Python girano sul Mac o su un altro computer host.

- [Progetto hardware e guida al collaudo](HARDWARE.md)
- [Manuale illustrato di montaggio e collegamento (.docx)](docs/Manuale-Z80-RevA.docx)
- [Schema elettrico generale, tavola A3](docs/Schema-elettrico-Z80-RevA.png)
- [Schema di dettaglio, UART e connettori](docs/Schema-elettrico-Z80-RevA-dettaglio.png)
- [Progetto KiCad modificabile e PDF vettoriale](docs/kicad/)
- [Repository della suite](https://github.com/ares-bortolussi-87/z80-microsuite)

## ROM di avvio e primo kernel

La prima ROM esegue un test distruttivo dei 32 KiB di SRAM dopo il reset, avvia la console seriale e può caricare ed eseguire un binario dal terminale senza disco. Lo stato attuale è verificato in emulazione. La ROM legge una CompactFlash ATA PIO a 8 bit e avvia il primo kernel. La scrittura su disco, il filesystem, l’ABI applicativa e il collaudo fisico sono ancora da completare.

### Compilazione e prova sul Mac

Servono Make, Python 3 e [SjASMPlus](https://github.com/z00m128/sjasmplus), verificato con la versione 1.24.1. Se l'assembler si trova fuori dal PATH, passare `SJASMPLUS=/percorso/sjasmplus` a Make.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make test PYTHON=.venv/bin/python
.venv/bin/python tools/emulator.py --load build/hello.bin
```

La prova interattiva carica la demo, stampa `HELLO FROM RAM` e torna al prompt. Per aprire la console senza caricare programmi usare `make run PYTHON=.venv/bin/python`. L'emulatore riproduce ROM, RAM e console necessarie per questa fase. Il modello comprende la lettura ATA e il ponte UART B nei test. La temporizzazione elettrica si misura sulla scheda.

| Comando | Effetto |
|---|---|
| `B` | Riprova l’avvio da CompactFlash. |
| `M` | Collega la console alla UART B a 9600 8N1. Ctrl-] riporta al prompt. Se UART B non accetta un byte entro il limite di polling, la ROM segnala il timeout e riapre il prompt. |
| `?` | Ristampa i comandi e il prompt. |
| `E` | Eco seriale byte per byte. Ctrl-] riporta al prompt. |
| `L` | Riceve un programma all'indirizzo A000h. |
| `G` | Esegue l'ultimo programma verificato. Il programma può tornare con `RET`. |

### Prova sulla scheda revisione A

Programmare la AT28C256 con `build/boot.rom` e rileggere i 32768 byte prima di installarla. Seguire la procedura elettrica del manuale e aprire il terminale su UART A a **9600 baud, 8N1**, senza controllo di flusso e con eco locale disattivata. Il banner atteso è `Z80 ROM / RAM OK`. Un solo carattere `!` indica che la verifica della SRAM si è fermata, prima di usare lo stack.

Per provare il caricamento, dal prompt MiniOS premere `R` per tornare alla ROM e poi chiudere il terminale. Con `--go` il caricatore avvia la demo e verifica che ritorni al prompt ROM. Usare il percorso del proprio device seriale.

```sh
.venv/bin/python tools/serial_load.py /dev/cu.usbserial-0001 build/hello.bin --go
```

### Protocollo di caricamento

Il computer host invia `L` e aspetta ACK (06h). Invia poi due byte di lunghezza, due byte di CRC e i byte del programma. Lunghezza e CRC sono little-endian. Il CRC è CRC-16/CCITT-FALSE (polinomio 1021h, valore iniziale FFFFh, nessuna riflessione o XOR finale). Ogni byte attende il suo ACK prima dell'invio del successivo, incluso l'ultimo, che viene confermato dopo la verifica del CRC.

La ROM accetta lunghezze da 1 a 18432 byte nell'intervallo A000h–E7FFh. NAK (15h) seguito dal prompt indica un rifiuto per dimensione, CRC, errore di ricezione o timeout tra byte. Un nuovo `L` invalida l'immagine precedente. Per riprovare, ricominciare con `L` dal prompt. Le applicazioni di prova si assemblano a partire da A000h, ricevono SP=EFFEh dopo la chiamata e devono preservare l'indirizzo di ritorno sullo stack. L’intervallo E800h–EFFFh è riservato allo stack applicativo.

## Avvio da CompactFlash

```sh
.venv/bin/python tools/emulator.py --disk build/cf.img
```

All’accensione si tenta l’avvio dalla CF. Se la verifica fallisce, compare il prompt della ROM. La ROM attende che la CF segnali BSY=0, DRDY=1 e DRQ=0 entro il limite di polling. Se il tentativo termina prima che la carta sia pronta, dal prompt ROM si può riprovare con `B`. Se il disco rimane occupato e `B` fallisce ripetutamente, usare il pulsante RESET per reinizializzare anche la CF. Un avvio riuscito da CF invalida il binario caricato precedentemente via seriale. Il kernel avviato mostra `Z80 MiniOS / CF` e `os>`. `V` mostra la versione, `R` torna alla ROM. `M` si usa dal prompt della ROM.

| Posizione | Formato |
|---|---|
| LBA 0, byte 0–3 | Firma ASCII `Z8K1`, che identifica il formato della prima immagine. |
| LBA 0, byte 4 | Numero di settori del kernel, da 1 a 16. |
| LBA 0, byte 5–6 | CRC-16/CCITT-FALSE little-endian sui settori completi del kernel. |
| LBA 0, byte 7–511 | Riservato, a zero nel generatore. |
| LBA 1 in avanti | Kernel assembly con entry a 8000h, riempito a zero fino al prossimo settore. |

`make` genera `build/cf.img`, un’immagine di avvio grezza. Scriverla solo su una CF di prova tramite un lettore e uno strumento di scrittura immagini con verifica. La scrittura parte dal settore zero e sovrascrive i metadati della carta. Il manuale illustra i passaggi.

Le tre chiamate ROM usate per la shell iniziale sono `0008h` per tornare alla ROM, `000Bh` per ricevere un byte in A (carry a uno se errore) e `000Eh` per trasmettere il byte in A. Il contratto applicativo del micro OS sarà versionato separatamente.

## Verifica ripetibile dello schema

Con KiCad 10, dalla radice del repository:

```sh
make check-hardware KICAD_CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
```

Il comando esegue l’ERC, esporta la netlist in `build/board.xml` e la confronta con le piedinature e la decodifica della revisione A. L’ERC e il confronto verificano i collegamenti. I margini elettrici e i tempi si controllano al banco.

## Fasi successive

Scrittura con verifica di persistenza, formato del volume e interfaccia applicativa. La micro suite potrà usare i servizi del kernel per aprire e salvare documenti, appuntamenti e messaggi.
