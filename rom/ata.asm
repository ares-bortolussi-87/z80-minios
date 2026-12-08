ATA_DATA equ $10
ATA_FEATURES equ $11
ATA_COUNT equ $12
ATA_LBA0 equ $13
ATA_LBA1 equ $14
ATA_LBA2 equ $15
ATA_DEVICE equ $16
ATA_STATUS equ $17
KERNEL_ENTRY equ $8000
HEADER equ $f200
SECTOR_COUNT equ $f400
LBA_NEXT equ $f401

; Return to the ROM caller on missing, unreadable, or invalid media.
boot_disk:
        call ata_wait_ready
        ret c
        port_write ATA_DEVICE, $e0
        call ata_settle
        call ata_wait_ready
        ret c
        port_write ATA_FEATURES, $01
        port_write ATA_STATUS, $ef
        call ata_settle
        call ata_idle
        ret c
        and $29
        ret nz

        xor a
        ld hl,HEADER
        call ata_read_sector
        ret c
        ld hl,(HEADER)
        ld de,$385a              ; Z8
        or a
        sbc hl,de
        ret nz
        ld hl,(HEADER+2)
        ld de,$314b              ; K1 (format version)
        or a
        sbc hl,de
        ret nz
        ld a,(HEADER+4)
        or a
        ret z
        cp 17
        ret nc
        ld (SECTOR_COUNT),a
        ld a,1
        ld (LBA_NEXT),a
        ld hl,KERNEL_ENTRY
.next:
        ld a,(LBA_NEXT)
        call ata_read_sector
        ret c
        ld a,(LBA_NEXT)
        inc a
        ld (LBA_NEXT),a
        ld b,a
        ld a,(SECTOR_COUNT)
        cp b
        jr nc,.next

        ; CRC is over the zero-padded kernel sectors.
        add a,a
        ld b,a
        ld c,0
        ld ix,KERNEL_ENTRY
        ld hl,$ffff
.crc:
        ld a,(ix)
        inc ix
        call crc_byte
        dec bc
        ld a,b
        or c
        jr nz,.crc
        ld de,(HEADER+5)
        or a
        sbc hl,de
        ret nz
        xor a
        ld (LOADED),a
        jp KERNEL_ENTRY

; A = low LBA, HL = destination. Advances HL by 512 on success.
ata_read_sector:
        push af
        call ata_wait_ready
        jr c,.fail
        port_write ATA_COUNT, 1
        pop af
        out (ATA_LBA0),a
        xor a
        out (ATA_LBA1),a
        out (ATA_LBA2),a
        port_write ATA_STATUS, $20
        call ata_settle
        call ata_data_ready
        ret c
        ld bc,$0010
        inir
        inir
        call ata_settle
        call ata_idle
        ret c
        and $29
        ret z
.error:
        scf
        ret
.fail:
        pop af
        jr .error

ata_settle:
        in a,(ATA_STATUS)
        in a,(ATA_STATUS)
        in a,(ATA_STATUS)
        in a,(ATA_STATUS)
        ret

; At power-on the card may temporarily report 00h or BSY.
; The undriven bus reads FFh once the data pull-ups have settled.
ata_wait_ready:
        ld de,$ffff
.poll:
        in a,(ATA_STATUS)
        cp $ff
        jr z,.error
        ; Do not write the task file if the previous command still owns it.
        and $c8
        cp $40
        jr z,.ready
        dec de
        ld a,d
        or e
        jr nz,.poll
.error:
        scf
        ret
.ready:
        or a
        ret

; Poll until BSY clears. Reject the two common undriven/absent values.
ata_idle:
        ld de,$ffff
.poll:
        in a,(ATA_STATUS)
        cp $ff
        jr z,.error
        or a
        jr z,.error
        bit 7,a
        ret z
        dec de
        ld a,d
        or e
        jr nz,.poll
.error:
        scf
        ret

ata_data_ready:
        ld de,$ffff
.poll:
        in a,(ATA_STATUS)
        cp $ff
        jr z,.error
        or a
        jr z,.error
        bit 7,a
        jr nz,.wait
        bit 0,a
        jr nz,.error
        bit 5,a
        jr nz,.error
        bit 3,a
        jr nz,.ready
.wait:
        dec de
        ld a,d
        or e
        jr nz,.poll
.error:
        scf
        ret
.ready:
        or a
        ret
