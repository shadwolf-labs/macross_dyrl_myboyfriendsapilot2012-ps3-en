"""ARTDINK "GOP" data tables (data/gop/gop_*.gop in DATA.DAT): read records, replace strings, rebuild.
Layout (big-endian), checked on gop_scenariotext 2026-12-12:
  "ENDIBIGE" 8 bytes + 8 zero; then sections "GOP xxxx" u32 size u32 0 (size = bytes after this 16-byte header):
  GFIN, GMET (field metadata), GREC (u32 nfields, nfields x (u32 type, u32 offset in record, u32 index<<16)),
  GENESTRT (string pool: u32 count, u32 table_off, u32 data_off, u32 size; offsets relative to the pool's first
  byte after its 8-byte tag+size... see parse), GDAT (u32 record size, u32 count, u32 0x10, u32 records offset (from after the header), ...),
  "GENEEOF " + 8 zero.
Field types: 0x0e = id string, 0x0f = string (both = index into the pool), 0x02 = enum/int, others numbers.
usage: python -X utf8 -I tools/gop.py dump FILE.gop        (records with strings, tab-separated)
       python -X utf8 -I tools/gop.py roundtrip FILE.gop   (rebuild unchanged, must be identical)"""
import struct, sys

def sections(d):
    """[(tag, offset, length)]: every section = 16-byte header (tag, u32 size, u32 0) + size bytes."""
    assert d[:8] == b"ENDIBIGE"
    out = []; i = 16
    while i < len(d):
        tag = d[i:i + 8]; size, = struct.unpack(">I", d[i + 8:i + 12])
        out.append((tag, i, 16 + size)); i += 16 + size
        if tag == b"GENEEOF ": break
    assert i == len(d), "trailing bytes"
    return out

class Gop:
    def __init__(self, d):
        self.d = d; self.secs = sections(d)
        s = {t: (o, n) for t, o, n in self.secs}
        o, n = s[b"GENESTRT"]; p = o + 16
        cnt, toff, doff, size = struct.unpack(">4I", d[p:p + 16])
        assert size == n - 16 and toff == 16
        offs = struct.unpack(f">{cnt}I", d[p + toff:p + toff + 4 * cnt])
        self.pool = (o, n, doff)
        self.strings = []
        for k in range(cnt):
            a = p + doff + offs[k]
            self.strings.append(d[a:d.index(b"\0", a)].decode("utf-8"))
        self._offs = offs
        go, gn = s[b"GOP GREC"]
        nf, = struct.unpack(">I", d[go + 16:go + 20])
        self.fields = [struct.unpack(">3I", d[go + 20 + 12 * i:go + 32 + 12 * i]) for i in range(nf)]
        do, dn = s[b"GOP GDAT"]
        self.recsize, self.count, _, recoff = struct.unpack(">4I", d[do + 16:do + 32])
        self.rec0 = do + 16 + recoff
        self.records = []
        for r in range(self.count):
            a = self.rec0 + r * self.recsize; row = []
            for t, off, _ in self.fields:
                v, = struct.unpack(">I", d[a + off:a + off + 4])
                row.append(self.strings[v] if t in (0x0e, 0x0f) else v)
            self.records.append(row)

    def string_fields(self):
        """[(record no, field no, string index)] for every string field."""
        out = []
        for r in range(self.count):
            a = self.rec0 + r * self.recsize
            for fi, (t, off, _) in enumerate(self.fields):
                if t in (0x0e, 0x0f):
                    out.append((r, fi, struct.unpack(">I", self.d[a + off:a + off + 4])[0]))
        return out

    def build(self, strings=None):
        """File bytes with the string pool rebuilt from `strings` (same count, same order)."""
        strings = self.strings if strings is None else strings
        assert len(strings) == len(self.strings)
        d = self.d; o, n, doff = self.pool; cnt = len(strings)
        # keep the original's offset order: strings stored in pool order of their original offsets
        order = sorted(range(cnt), key=lambda k: self._offs[k])
        data = bytearray(); offs = [0] * cnt; at = {}
        for k in order:
            if self._offs[k] in at and strings[k] == strings[at[self._offs[k]]]:
                offs[k] = offs[at[self._offs[k]]]; continue
            at[self._offs[k]] = k
            offs[k] = len(data); data += strings[k].encode("utf-8") + b"\0"
        table = struct.pack(f">{cnt}I", *offs)
        gap = d[o + 16 + 16 + 4 * cnt:o + 16 + doff]
        body = struct.pack(">4I", cnt, 16, doff, 0) + table + gap + bytes(data)
        body += bytes((-len(body)) % 16)
        if len(body) < n - 16 and strings == self.strings:
            body += bytes(n - 16 - len(body))  # original padding
        body = bytearray(body); struct.pack_into(">I", body, 12, len(body))
        head = d[o:o + 8] + struct.pack(">II", len(body), 0)
        return d[:o] + head + bytes(body) + d[o + n:]

def main():
    cmd, path = sys.argv[1], sys.argv[2]
    g = Gop(open(path, "rb").read())
    if cmd == "dump":
        for r in g.records:
            print("\t".join(str(v).replace("\n", "\\n") for v in r))
    elif cmd == "info":
        print("sections", [(t.decode(), hex(o), hex(n)) for t, o, n in g.secs])
        print("strings", len(g.strings), "fields", g.fields, "records", g.count, "x", g.recsize)
    elif cmd == "roundtrip":
        b = g.build()
        print("identical" if b == g.d else f"DIFFERENT {len(b)} vs {len(g.d)}")

if __name__ == "__main__":
    main()
