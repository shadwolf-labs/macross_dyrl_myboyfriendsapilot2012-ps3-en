"""List play items and STN stream tables of Blu-ray .mpls playlists."""
import struct, sys
CT = {0x02:'MPEG-2',0x1b:'H.264',0xea:'VC-1',0x80:'LPCM',0x81:'AC3',0x82:'DTS',0x83:'TrueHD',0x84:'AC3+',0x85:'DTS-HD HRA',0x86:'DTS-HD MA',0x90:'PG (subtitle)',0x91:'IG (menu)',0x92:'TextST'}
def ptime(t): s=t/45000; return f"{int(s//3600)}:{int(s%3600//60):02d}:{s%60:05.2f}"
for fn in sys.argv[1:]:
    d=open(fn,'rb').read()
    pl=struct.unpack('>I',d[8:12])[0]
    n=struct.unpack('>H',d[pl+6:pl+8])[0]; nsub=struct.unpack('>H',d[pl+8:pl+10])[0]
    print(f"== {fn}: {n} play items, {nsub} sub paths")
    p=pl+10
    for i in range(n):
        ln=struct.unpack('>H',d[p:p+2])[0]; it=d[p+2:p+2+ln]
        clip=it[0:5].decode(); tin,tout=struct.unpack('>II',it[12:20])
        print(f"  item {i}: clip {clip}  {ptime(tin)} -> {ptime(tout)}  ({(tout-tin)/45000/60:.1f} min)")
        q=32
        stn=it[q:]; sl=struct.unpack('>H',stn[0:2])[0]
        cnt=stn[4:11]; names=['video','audio','PG','IG','sec.audio','sec.video','PiP PG']
        print('    STN counts:',dict(zip(names,cnt)))
        r=16
        for k in range(sum(cnt)):
            el=stn[r]; e=stn[r+1:r+1+el]; r+=1+el
            al=stn[r]; a=stn[r+1:r+1+al]; r+=1+al
            pid=struct.unpack('>H',e[1:3])[0]; ct=a[0]
            lang=a[-3:].decode('latin1') if ct in (0x80,0x81,0x82,0x83,0x84,0x85,0x86,0x90,0x91,0x92,0xa1,0xa2) else ''
            print(f"    pid 0x{pid:04x} {CT.get(ct,hex(ct))} {lang}")
        p+=2+ln
