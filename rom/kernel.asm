        org $8000
ROM_PROMPT equ $0008
ROM_GETC equ $000b
ROM_PUTC equ $000e

kernel_entry:
        di
        ld sp,$0000
        ld hl,banner
        call puts
prompt:
        ld hl,menu
        call puts
.read:
        call ROM_GETC
        jr c,.read
        cp '?'
        jr z,prompt
        cp 'V'
        jr z,kernel_entry
        cp 'R'
        jp z,ROM_PROMPT
        jr .read

puts:
        ld a,(hl)
        or a
        ret z
        call ROM_PUTC
        inc hl
        jr puts

banner:
        db "Z80 MiniOS / CF",13,10,0
menu:
        db "V version | R ROM | ? help",13,10,"os> ",0
