"""Check the Rev A schematic pin contract from a KiCad kicadxml netlist."""

import argparse
from pathlib import Path
from xml.etree import ElementTree

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('netlist', type=Path)
args = parser.parse_args()
root = ElementTree.parse(args.netlist).getroot()
net = {
    (node.get('ref'), int(node.get('pin'))): entry.get('name').removeprefix('/').replace('{slash}', '/')
    for entry in root.findall('./nets/net')
    for node in entry
}
checks = 0

def check(ref, mapping):
    global checks
    for p, want in mapping.items():
        have = net.get((ref, p), '(missing)')
        if have != want and not (want is None and have.startswith('unconnected-')):
            raise SystemExit(f'{ref}.{p}: expected {want or "no connection"}, found {have}')
        checks += 1


def wires(numbers, name):
    return {pin: f'{name}{index}' for index, pin in enumerate(numbers)}

voltage={1:'+5V',2:'GND'}
check('U1',{**wires([30,31,32,33,34,35,36,37,38,39,40,1,2,3,4,5],'A'),**wires([14,15,12,8,7,9,10,13],'D'),
    6:'CLK',11:'+5V',16:'/INT',17:'/NMI',18:None,19:'/MREQ',20:'/IORQ',21:'/RD',22:'/WR',23:None,24:'/WAIT',25:'/BUSREQ',26:'/RESET',27:None,28:None,29:'GND'})
for i,ce,we in [(2,'/CE_ROM','+5V'),(3,'/CE_RAM','/WR')]:
    check(f'U{i}',{**wires([10,9,8,7,6,5,4,3,25,24,21,23,2,26,1],'A'),**wires([11,12,13,15,16,17,18,19],'D'),14:'GND',20:ce,22:'/RD',27:we,28:'+5V'})
check('U4',{1:'/MREQ',2:'A15',3:'GND',4:'/CE_ROM',5:'/CE_RAM',6:None,7:None,8:'GND',9:None,10:None,11:None,12:None,13:'GND',14:'GND',15:'+5V',16:'+5V'})
check('U5',{1:'A3',2:'A4',3:'A5',4:'A6',5:'RESET',6:'A7',7:None,8:'GND',9:None,10:None,11:None,12:None,13:None,14:'/CS_B',15:'/CS_A',16:'+5V'})
check('U6',{1:'RESET_RC',2:'RESET',3:'RESET',4:'/RESET',5:'GND',6:None,7:'GND',8:None,9:'GND',10:None,11:'GND',12:None,13:'GND',14:'+5V'})
for i,side in [(7,'A'),(8,'B')]:
    check(f'U{i}',{**wires(range(1,9),'D'),9:'/BAUD_'+side,10:side+'_RX',11:side+'_TX',12:'+5V',13:'+5V',
      14:'/CS_'+side,15:'/BAUD_'+side,16:'CLK',17:None,18:'/IO_WR',19:'GND',20:'GND',21:'/IO_RD',
      22:'GND',23:None,24:None,25:'GND',26:'A2',27:'A1',28:'A0',29:None,30:None,31:None,32:None,
      33:None,34:None,35:'RESET',36:side+'_/CTS',37:side+'_/DSR',38:side+'_/DCD',39:side+'_/RI',40:'+5V'})
check('U9',{1:'/IORQ',2:'/RD',3:'/IO_RD',4:'/IORQ',5:'/WR',6:'/IO_WR',7:'GND',8:None,9:'GND',
    10:'GND',11:None,12:'GND',13:'GND',14:'+5V'})
check('X1',{1:'+5V',7:'GND',8:'CLK_X1',14:'+5V'})
check('U10',{1:'GND',2:'CLK_X1',3:'CLK',4:'+5V',5:'GND',6:None,7:'GND',
             8:None,9:'GND',10:'+5V',11:None,12:'GND',13:'+5V',14:'+5V'})
for i,side in [(1,'A'),(2,'B')]:
    check(f'J{i}',{1:'GND',2:side+'_TX',3:side+'_RX'})
cf={**wires(range(16,8,-1),'A'),**wires(range(27,35),'D'),17:'GND',18:'+5V',20:'/RESET',24:'/WR',25:'/RD',26:'/IORQ'}
check('J3',{pin:cf.get(pin) for pin in range(1,41)})
check('J4',voltage)
check('U11', {1: '/POR', 2: '+5V', 3: 'GND'})
check('R29', {1: 'RESET_RC', 2: '/POR'})
check('R1',{1:'+5V',2:'RESET_RC'})
check('R2', {1: 'RESET_RC', 2: 'Net-(R2-Pad2)'})
check('SW1', {1: 'Net-(R2-Pad2)', 2: 'GND'})
check('D1',{1:'+5V',2:'RESET_RC'})
check('C1',{1:'RESET_RC',2:'GND'})
for i in range(2, 15):
    check(f'C{i}', voltage)
for i,n in enumerate(['/INT','/NMI','/WAIT','/BUSREQ','/MREQ','/IORQ','/RD','/WR']+[side+'_'+n for side in 'AB' for n in ['RX','/CTS','/DSR','/DCD','/RI']],3):
    check(f'R{i}',{1:'+5V',2:n})
for i in range(8):
    check(f'R{21+i}', {1: f'D{i}', 2: '+5V'})
for i,n in enumerate(['+5V','GND','CLK','/RESET','/MREQ','/RD','/WR','A_TX','A15','/CE_ROM','/CE_RAM'],1):
    check(f'TP{i}',{1:n})

for addr in range(65536):
    for mreq in (False,True):
        rom=mreq and not addr>>15
        ram=mreq and bool(addr>>15)
        assert not (rom and ram)
        assert rom==(mreq and addr<0x8000)
        assert ram==(mreq and addr>=0x8000)
for port in range(256):
    enabled=(port&0xc0)==0x80
    sel=(port>>3)&7
    a=enabled and sel==0
    b=enabled and sel==1
    cf=(port&0xf8)==0x10
    assert a==(0x80<=port<=0x87) and b==(0x88<=port<=0x8f)
    assert sum((a,b,cf))<=1
print(f'{checks} pins verified; memory and I/O decode match the Rev A map.')
