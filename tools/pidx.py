"""Macross 30 (ARTDINK) "PIDX0" pack archives: DATA/PACK/*.DAT (PACK.IDX = all the packs' headers together).
First look, 2026-12-12; layout partly guessed, see NOTES.md.
Header (little-endian): "PIDX0\0\0\0", u32 hashes, u32 0x50?, u32 nodes, u32 ?, u32 ?, u32 ?, u32 names_off, u32 names_size;
0x40: 16-byte hash(es) + index; nodes of 24 bytes from 0x50:
  dir  (type 1): type, name_off, child_count, first_child, 0, 0
  file (type 0): type, name_off, 0, data_offset (in the pack), real_size, stored_size (0 = stored as is; compressed if 0 < stored < real:
  zlib "78 DA", or "segs" = big-endian u16 flags, u16 n, u32 real, u32 stored, n x (u16 zsize, u16 size, u32 1-based
  offset; 0 = 65536), each 64 KB segment raw deflate, segments 16-aligned)
usage: python -X utf8 -I tools/pidx.py list PACK.DAT | extract PACK.DAT OUTDIR"""
import os, struct, sys, zlib

def read_index(f):
    f.seek(0); h = f.read(0x50)
    assert h[:5] == b"PIDX0", "not a PIDX0 pack"
    nodes, = struct.unpack("<I", h[0x10:0x14])
    names_off, names_size = struct.unpack("<II", h[0x20:0x28])
    f.seek(0); d = f.read(max(names_off + names_size, 0x50 + 24 * nodes))
    names = d[names_off:names_off + names_size]
    def nm(o): return names[o:names.index(b"\0", o)].decode("utf-8", "replace")
    recs = [struct.unpack("<6I", d[0x50 + 24 * i:0x50 + 24 * i + 24]) for i in range(nodes)]
    out = []
    def walk(i, path):
        t, no, cnt, first, a, b = recs[i]
        if t == 1:
            for j in range(first, first + cnt): walk(j, path + nm(no) + "/")
        else:
            out.append((path + nm(no), first, a, b))
    walk(0, "")
    return out

def unpack(d, real):
    """Stored bytes -> file bytes."""
    if len(d) == real: return d  # stored as is (record's stored size 0)
    if d[:4] == b"segs":
        _, n, r, _ = struct.unpack(">HHII", d[4:16]); out = []
        for i in range(n):
            zs, us, off = struct.unpack(">HHI", d[16 + 8 * i:24 + 8 * i]); zs = zs or 65536; us = us or 65536
            c = d[off - 1:off - 1 + zs]
            out.append(c if zs == us else zlib.decompress(c, -15))
        d = b"".join(out)
    else:
        d = zlib.decompress(d)
    assert len(d) == real
    return d

def deflate_min(s, wbits):
    """Smallest of a few zlib settings (all level 9): the stream decodes the same way whichever is used."""
    best = None
    for mem in (8, 9):
        for strat in (zlib.Z_DEFAULT_STRATEGY, zlib.Z_FILTERED):
            c = zlib.compressobj(9, zlib.DEFLATED, wbits, mem, strat); z = c.compress(s) + c.flush()
            if best is None or len(z) < len(best): best = z
    return best

def pack_segs(d, flags=5):
    """File bytes -> "segs" stored form (64 KB segments, raw deflate level 9, 16-aligned, offsets 1-based)."""
    segs = [d[i:i + 65536] for i in range(0, len(d), 65536)]
    comp = []
    for s in segs:
        z = deflate_min(s, -15)
        comp.append(z if len(z) < len(s) else s)
    head = 16 + 8 * len(segs); pos = (head + 15) & ~15; table = b""; body = bytearray()
    for s, z in zip(segs, comp):
        table += struct.pack(">HHI", len(z) & 0xFFFF, len(s) & 0xFFFF, pos + 1)
        body += z + bytes((-len(z)) % 16); pos += len(z) + (-len(z)) % 16
    out = b"segs" + struct.pack(">HHII", flags, len(segs), len(d), 0) + table
    out += bytes(((head + 15) & ~15) - head) + body
    out = bytearray(out); struct.pack_into(">I", out, 12, len(out))
    assert unpack(bytes(out), len(d)) == d
    return bytes(out)

def find_record(index_bytes, off, real, stored):
    """Byte position of a file record (type 0) with these values in a pack header or PACK.IDX."""
    k = struct.pack("<III", off, real, stored)
    i = index_bytes.find(k)
    assert i >= 12 and index_bytes.find(k, i + 1) < 0, "record not found / not unique"
    return i - 12

def main():
    cmd, pack = sys.argv[1], sys.argv[2]
    with open(pack, "rb") as f:
        files = read_index(f)
        for path, off, real, stored in files:
            if cmd == "list":
                print(f"{off:10x} {real:10d} {stored:10d} {path}")
            else:
                f.seek(off); d = unpack(f.read(stored or real), real)
                op = os.path.join(sys.argv[3], *path.split("/")); os.makedirs(os.path.dirname(op), exist_ok=True)
                open(op, "wb").write(d)
    if cmd == "extract": print(len(files), "files")

if __name__ == "__main__":
    main()
