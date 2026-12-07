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
        ld hl,$8000
.address_fill:
        ld a,h
        xor l
        ld (hl),a
        inc hl
        bit 7,h
        jr nz,.address_fill
        ld hl,$8000
.address_check:
        ld a,h
        xor l
        cp (hl)
        jp nz,ram_error
        inc hl
        bit 7,h
        jr nz,.address_check

        ld sp,$0000
        xor a
        ld (LOADED),a
        ld hl,banner
        call puts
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

banner:
        db "Z80 ROM / RAM OK",13,10,0
menu:
        db "E echo | L load | G go | ? help",13,10,"> ",0
        assert $ <= $8000
        defs $8000-$,$ff
