        org $a000

        ld hl,message
next:
        ld a,(hl)
        or a
        ret z
        ld c,a
wait_tx:
        in a,($85)
        bit 5,a
        jr z,wait_tx
        ld a,c
        out ($80),a
        inc hl
        jr next

message:
        db "HELLO FROM RAM",13,10,0
