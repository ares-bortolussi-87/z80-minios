# Z80 MiniOS

Bootloader in EEPROM e micro sistema operativo per un computer Z80 a 5 V. Il codice eseguito dallo Z80 è in assembly. I programmi Python girano sul Mac o su un altro computer host.

- [Progetto hardware e guida al collaudo](HARDWARE.md)
- [Repository della suite](https://github.com/ares-bortolussi-87/z80-microsuite)

## ROM di avvio seriale

La prima ROM esegue un test distruttivo dei 32 KiB di SRAM dopo il reset, avvia la console seriale e può caricare ed eseguire un binario dal terminale senza disco. Lo stato attuale è verificato in emulazione. Il collaudo elettrico, il driver CompactFlash e il micro OS restano fasi successive.

### Compilazione e prova sul Mac

Servono Make, Python 3 e [SjASMPlus](https://github.com/z00m128/sjasmplus), verificato con la versione 1.24.1. Se l'assembler si trova fuori dal PATH, passare `SJASMPLUS=/percorso/sjasmplus` a Make.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make test PYTHON=.venv/bin/python
.venv/bin/python tools/emulator.py --load build/hello.bin
```

La prova interattiva carica la demo, stampa `HELLO FROM RAM` e torna al prompt. Per aprire la console senza caricare programmi usare `make run PYTHON=.venv/bin/python`. L'emulatore riproduce ROM, RAM e console necessarie per questa fase. La temporizzazione elettrica, la UART modem e il disco restano fuori dal modello attuale.

| Comando | Effetto |
|---|---|
| `?` | Ristampa i comandi e il prompt. |
| `E` | Eco seriale byte per byte. Ctrl-] riporta al prompt. |
| `L` | Riceve un programma all'indirizzo A000h. |
| `G` | Esegue l'ultimo programma verificato. Il programma può tornare con `RET`. |

### Prova sulla scheda revisione A

Programmare la AT28C256 con `build/boot.rom` e rileggere i 32768 byte prima di installarla. Seguire la procedura elettrica del manuale e aprire il terminale su UART A a **9600 baud, 8N1**, senza controllo di flusso e con eco locale disattivata. Il banner atteso è `Z80 ROM / RAM OK`. Un solo carattere `!` indica che la verifica della SRAM si è fermata, prima di usare lo stack.

Per provare il caricamento, chiudere il terminale e lasciare la scheda al prompt. Usare il percorso del proprio device seriale.

```sh
.venv/bin/python tools/serial_load.py /dev/cu.usbserial-0001 build/hello.bin --go
```

### Protocollo di caricamento

Il computer host invia `L` e aspetta ACK (06h). Invia poi due byte di lunghezza, due byte di CRC e i byte del programma. Lunghezza e CRC sono little-endian. Il CRC è CRC-16/CCITT-FALSE (polinomio 1021h, valore iniziale FFFFh, nessuna riflessione o XOR finale). Ogni byte attende il suo ACK prima dell'invio del successivo, incluso l'ultimo, che viene confermato dopo la verifica del CRC.

La ROM accetta lunghezze da 1 a 18432 byte nell'intervallo A000h–E7FFh. NAK (15h) seguito dal prompt indica un rifiuto per dimensione, CRC, errore di ricezione o timeout tra byte. Un nuovo `L` invalida l'immagine precedente. Per riprovare, ricominciare con `L` dal prompt. Le applicazioni di prova si assemblano a partire da A000h, ricevono SP=EFFEh dopo la chiamata e devono preservare l'indirizzo di ritorno sullo stack. L’intervallo E800h–EFFFh è riservato allo stack applicativo.

## Fasi successive

Driver ATA PIO a 8 bit e avvio del kernel dalla CompactFlash. Il micro OS definirà l'interfaccia versionata per console, file e ritorno alla shell prima dell'integrazione delle tre applicazioni.
