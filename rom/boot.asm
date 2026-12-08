        org $0000

UART_DATA equ $80
UART_IER equ $81
UART_FCR equ $82
UART_LCR equ $83
UART_MCR equ $84
UART_LSR equ $85

APP_ENTRY equ $a000
APP_LIMIT equ $e800
LOADED equ $f000
ACK equ $06
NAK equ $15

        macro port_write port, value
        ld a,value
        out (port),a
        endm

        macro ram_pattern pattern
        ld hl,$8000
.fill:
        ld (hl),pattern
        inc hl
        bit 7,h
        jr nz,.fill
        ld hl,$8000
.check:
        ld a,(hl)
        cp pattern
        jp nz,ram_error
        inc hl
        bit 7,h
        jr nz,.check
        endm

        ; Write one byte of the address to every cell, then read the whole range.
        ; Running the high and low byte independently distinguishes every pair.
        macro ram_address_pattern byte_register
        ld hl,$8000
.fill:
        ld (hl),byte_register
        inc hl
        bit 7,h
        jr nz,.fill
        ld hl,$8000
.check:
        ld a,byte_register
        cp (hl)
        jp nz,ram_error
        inc hl
        bit 7,h
        jr nz,.check
        endm

        jp reset
        defs $0008-$,$ff
        jp prompt
        jp getc
        jp putc

reset:
        di
        port_write UART_LCR, $80
        port_write UART_DATA, 12
        port_write UART_IER, 0
        port_write UART_LCR, 3
        port_write UART_IER, 0
        port_write UART_FCR, 7
        port_write UART_MCR, 0

        ; No stack access until the entire SRAM has been checked.
        ram_pattern $55
        ram_pattern $aa
        ram_address_pattern h
        ram_address_pattern l

        ld sp,$0000
        xor a
        ld (LOADED),a
        ld hl,banner
        call puts
        call boot_disk
prompt:
        ld sp,$0000
        ld hl,menu
        call puts
.command:
        call getc
        jr c,.command
        cp 'E'
        jr z,echo
        cp 'L'
        jr z,load
        cp 'G'
        jr z,run
        cp 'B'
        jp z,retry_disk
        cp 'M'
        jp z,modem
        cp '?'
        jr z,prompt
        jr .command

ram_error:
        in a,(UART_LSR)
        bit 5,a
        jr z,ram_error
        port_write UART_DATA, '!'
        halt

echo:
        call getc
        jr c,echo
        cp $1d
        jr z,prompt
        call putc
        jr echo

run:
        ld a,(LOADED)
        or a
        jr z,prompt
        ld sp,$f000
        call APP_ENTRY
        jr prompt

load:
        xor a
        ld (LOADED),a
        call ack
        call receive
        jr c,reject
        ld c,a
        call ack
        call receive
        jr c,reject
        ld b,a
        ld a,b
        or c
        jr z,reject
        ld hl,APP_LIMIT-APP_ENTRY
        or a
        sbc hl,bc
        jr c,reject
        call ack

        call receive
        jr c,reject
        ld e,a
        call ack
        call receive
        jr c,reject
        ld d,a
        push de
        call ack

        ld ix,APP_ENTRY
        ld hl,$ffff
.payload:
        call receive
        jr c,.abort
        ld (ix),a
        inc ix
        call crc_byte
        dec bc
        ld a,b
        or c
        jr z,.verify
        call ack
        jr .payload
.verify:
        pop de
        or a
        sbc hl,de
        jr nz,reject
        ld a,1
        ld (LOADED),a
        call ack
        jp prompt
.abort:
        pop de
reject:
        ld a,NAK
        call putc
        jp prompt

ack:
        ld a,ACK
        jp putc

; CRC-16/CCITT-FALSE, HL = current CRC, A = next byte.
crc_byte:
        xor h
        ld h,a
        push bc
        ld b,8
.bit:
        add hl,hl
        jr nc,.next
        ld a,h
        xor $10
        ld h,a
        ld a,l
        xor $21
        ld l,a
.next:
        djnz .bit
        pop bc
        ret

; Preserve DE, carry indicates line error or exhausted polling budget.
receive:
        push de
        ld de,$ffff
.wait:
        in a,(UART_LSR)
        bit 0,a
        jr nz,.read
        dec de
        ld a,d
        or e
        jr nz,.wait
        scf
        jr .done
.read:
        and $1e
        jr nz,.line_error
        in a,(UART_DATA)
        or a
        jr .done
.line_error:
        in a,(UART_DATA)
        scf
.done:
        pop de
        ret

getc:
        in a,(UART_LSR)
        bit 0,a
        jr z,getc
        and $1e
        jr nz,.line_error
        in a,(UART_DATA)
        or a
        ret
.line_error:
        in a,(UART_DATA)
        scf
        ret

putc:
        push af
.wait:
        in a,(UART_LSR)
        bit 5,a
        jr z,.wait
        pop af
        out (UART_DATA),a
        ret

puts:
        ld a,(hl)
        or a
        ret z
        call putc
        inc hl
        jr puts

retry_disk:
        call boot_disk
        ld hl,disk_error
        call puts
        jp prompt

modem:
        port_write $8f, $55
        in a,($8f)
        cp $55
        jr nz,.missing
        port_write $8f, $aa
        in a,($8f)
        cp $aa
        jr nz,.missing
        port_write $8b, $80
        port_write $88, 12
        port_write $89, 0
        port_write $8b, 3
        port_write $89, 0
        port_write $8a, 7
        port_write $8c, 0
        ld hl,modem_message
        call puts
.poll:
        in a,($8d)
        bit 0,a
        jr z,.console
        in a,($88)
        call putc
.console:
        in a,(UART_LSR)
        bit 0,a
        jr z,.poll
        in a,(UART_DATA)
        cp $1d
        jp z,prompt
        ld b,a
        ld de,$ffff
.wait_tx:
        in a,($8d)
        bit 5,a
        jr nz,.send
        dec de
        ld a,d
        or e
        jr nz,.wait_tx
        ld hl,modem_blocked
        call puts
        jp prompt
.send:
        ld a,b
        out ($88),a
        jr .poll

.missing:
        ld hl,modem_absent
        call puts
        jp prompt

        include "ata.asm"

disk_error:
        db "CF boot failed",13,10,0
modem_message:
        db "UART B 9600 8N1 / Ctrl-] exits",13,10,0
modem_blocked:
        db "UART B transmit timeout",13,10,0
modem_absent:
        db "UART B not detected",13,10,0
banner:
        db "Z80 ROM / RAM OK",13,10,0
menu:
        db "B disk | E echo | L load | G go | M modem | ? help",13,10,"> ",0
        assert $ <= $8000
        defs $8000-$,$ff
