"""List / extract FSTS bundles of a PIDX0 pack via the pack header's bundle table (0x18: table offset).
usage: python -X utf8 -I tools/bundles.py PACK.DAT [OUTDIR]"""
import sys, struct, os
sys.path.insert(0, os.path.dirname(__file__))
from pidx import unpack
fn = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else None
f = open(fn, 'rb'); head = f.read(0x100000)
bt, bn = struct.unpack('<II', head[0x18:0x20]); cnt, = struct.unpack('<I', head[bt:bt+4])
names_off, = struct.unpack('<I', head[0x20:0x24])
def hname(o): return head[names_off+o:head.index(b'\0', names_off+o)].decode('utf-8','replace')
offs = struct.unpack(f'<{cnt}I', head[bt+4:bt+4+4*cnt])
total = 0
for o in offs:
    nameoff, _z, boff, bsize, bcount = struct.unpack('<5I', head[bt+o:bt+o+20])
    f.seek(boff); b = f.read(bsize)
    if b[:4] != b'FSTS': print('not FSTS at', hex(boff)); continue
    n, table, noff, nsize = struct.unpack('<IIII', b[4:20])
    names = b[noff:noff+nsize]
    try: bname = hname(nameoff)
    except Exception: bname = f'{boff:x}'
    print(f'## bundle {bname} @{boff:#x} {bsize} bytes, {n} members')
    for k in range(n):
        no, off, real, stored = struct.unpack('<4I', b[table+16*k:table+16*k+16])
        name = names[no:names.index(b'\0', no)].decode('utf-8','replace')
        print(f'   {real:9d} {name}'); total += 1
        if out:
            p = os.path.join(out, bname.replace('/','_'), name)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            raw = b[off:off+(stored or real)]
            try: data = unpack(raw, real)
            except Exception: data = raw
            open(p, 'wb').write(data)
print('members', total)
