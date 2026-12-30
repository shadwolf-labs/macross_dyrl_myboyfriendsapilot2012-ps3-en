"""Put a changed program (ELF) back into the container of the original SELF (EBOOT.BIN): same keys, same layout; only
the changed bytes, segment sizes/places and checksums differ. Game-independent. From Megazone 23 PS3; here one segment
may also grow (2026-12-28).
The PS3 application key is not stored here: it is looked up in the user's own RPCS3 (rpcs3.exe) by trying which
key opens the original file. pack(original SELF bytes, original ELF, new ELF, rpcs3.exe path) -> bytes"""
import hashlib, hmac, re, struct
from Cryptodome.Cipher import AES

SEC = ">QQIIIIIIII"     # offset, size, type, index, hashed, sha1 idx, encrypted, key idx, iv idx, compressed


def ctr(key, iv, data):
    return AES.new(key, AES.MODE_CTR, nonce=b"", initial_value=int.from_bytes(iv, "big")).encrypt(data)


def keyset(self_, exe):
    """(erk, riv, priv, pub, curve type?) of the key that opens this file."""
    r = open(exe, "rb").read(); mo = struct.unpack(">I", self_[12:16])[0]; mi = self_[mo + 0x20:mo + 0x60]
    s = [(m.start(), m.group().decode()) for m in re.finditer(rb"(?<![0-9A-Fa-f])[0-9A-Fa-f]{32,96}(?![0-9A-Fa-f])", r)]
    for i, (o, k) in enumerate(s):
        if len(k) != 64: continue
        for o2, v in s:
            if len(v) != 32: continue
            p = AES.new(bytes.fromhex(k), AES.MODE_CBC, bytes.fromhex(v)).decrypt(mi)
            if p[16:32] != bytes(16) or p[48:] != bytes(16): break      # wrong key (the iv only affects the first 16 bytes)
            # right iv: the metadata header then reads sensibly
            hd = struct.unpack(">QIIIIII", ctr(p[:16], p[32:48], self_[mo + 0x60:mo + 0x80]))
            if hd[0] < 0x10000 and 0 < hd[2] < 64 and 0 < hd[3] < 256:
                i = s.index((o2, v))
                rest = [x for q, x in s[i + 1:i + 4]]
                pub = next((x for x in rest if len(x) == 80), None); priv = next((x for x in rest if len(x) == 42), None)
                return bytes.fromhex(k), bytes.fromhex(v), p, pub, priv
    raise SystemExit("no key found")


class Self:
    def __init__(s, data, exe):
        s.d = bytearray(data); assert data[:4] == b"SCE\0"
        s.mo, s.hlen = struct.unpack(">I", data[12:16])[0], struct.unpack(">Q", data[16:24])[0]
        s.erk, s.riv, info, s.pub, s.priv = keyset(data, exe)
        s.key, s.iv = info[:16], info[32:48]
        s.h = s.mo + 0x60; s.meta = bytearray(ctr(s.key, s.iv, data[s.h:s.hlen]))
        s.siglen, s.u1, s.nsec, s.nkey, s.opt, s.u2, s.u3 = struct.unpack(">QIIIIII", s.meta[:32])
        s.secs = [list(struct.unpack(SEC, s.meta[32 + 48 * i:32 + 48 * i + 48])) for i in range(s.nsec)]
        s.ko = 32 + 48 * s.nsec
    def k(s, i): return bytes(s.meta[s.ko + 16 * i:s.ko + 16 * i + 16])
    def section(s, i):
        o, n, t, ix, hs, sh, en, kx, vx, cp = s.secs[i]; b = bytes(s.d[o:o + n])
        return ctr(s.k(kx), s.k(vx), b) if en == 3 else b
    def digest(s, i, plain):
        sh = s.secs[i][5]; hk = b"".join(s.k(sh + 2 + j) for j in range(4)); return hmac.new(hk, plain, hashlib.sha1).digest()
    def stored(s, i): sh = s.secs[i][5]; return (s.k(sh) + s.k(sh + 1))[:20]


def pack(orig, elf0, elf1, exe, log=print):
    """returns the new SELF; the header signature is NOT renewed. The new program may be longer than the original in
    one program segment: everything stored after that segment then moves back by the same amount in both files."""
    S = Self(orig, exe); d = bytearray(orig); grow = len(elf1) - len(elf0); assert grow >= 0 and grow % 16 == 0
    q = lambda b, o: struct.unpack(">Q", b[o:o + 8])[0]
    ph_e = q(elf1, 32); nph = struct.unpack(">H", elf1[56:58])[0]; assert ph_e == q(elf0, 32) and elf0[56:58] == elf1[56:58]
    ext = struct.unpack(">9Q", orig[0x20:0x68]); elfh, phdr, shdr, secinfo, ctl, ctllen = ext[2], ext[3], ext[4], ext[5], ext[7], ext[8]
    assert orig[elfh:elfh + 64] == elf0[:64] and orig[phdr:phdr + 56 * nph] == elf0[ph_e:ph_e + 56 * nph]
    d[elfh:elfh + 64] = elf1[:64]; d[phdr:phdr + 56 * nph] = elf1[ph_e:ph_e + 56 * nph]
    seg = lambda e, i: (q(e, ph_e + 56 * i + 8), q(e, ph_e + 56 * i + 32))          # file offset, size
    if grow:
        longer = [i for i in range(nph) if seg(elf1, i)[1] > seg(elf0, i)[1] and seg(elf1, i)[0] + seg(elf1, i)[1] > min(
            [q(elf0, 40)] + [s[0] for s in (seg(elf0, k) for k in range(nph)) if s[0] >= sum(seg(elf0, i))])]
        assert len(longer) == 1, longer
        eo, en = seg(elf0, longer[0]); cut = q(orig, secinfo + 32 * longer[0]) + en     # end of the grown segment (SELF)
    else: cut = len(orig) + 1
    move = lambda o: o + grow if o >= cut else o
    if grow:
        d[cut:cut] = bytes(grow)
        struct.pack_into(">Q", d, 24, q(orig, 24) + grow); struct.pack_into(">Q", d, 0x20 + 32, move(shdr))
        for i in range(nph): struct.pack_into(">Q", d, secinfo + 32 * i, move(q(orig, secinfo + 32 * i)))
    for i in range(S.nsec):
        o, n, t, ix, hs, sh, en, kx, vx, cp = S.secs[i]; plain = S.section(i); no = move(o)
        if t == 2:                                         # program segment
            assert cp == 1, "compressed segment"           # 1 = not compressed
            assert S.digest(i, plain) == S.stored(i), "section %d: checksum of the original does not match" % i
            (o0, n0), (o1, n1) = seg(elf0, ix), seg(elf1, ix); assert n0 == n and plain == elf0[o0:o0 + n]
            new = elf1[o1:o1 + n1]; assert q(d, secinfo + 32 * ix) == no and q(orig, secinfo + 32 * ix + 8) == n
            struct.pack_into(">Q", d, secinfo + 32 * ix + 8, n1)
        else: new = plain                                  # not used by the console: bytes and checksum kept
        nxt = min([move(x[0]) for x in S.secs if move(x[0]) > no] + [len(d)]); assert no + len(new) <= nxt
        S.secs[i][0], S.secs[i][1] = no, len(new); S.meta[32 + 48 * i:32 + 48 * i + 48] = struct.pack(SEC, *S.secs[i])
        if new != plain: S.meta[S.ko + 16 * sh:S.ko + 16 * sh + 20] = S.digest(i, new)
        d[no:no + len(new)] = ctr(S.k(kx), S.k(vx), new) if en == 3 else new
        log("  section %d: type %d, segment %d, %d -> %d bytes%s" % (i, t, ix, n, len(new), "" if new != plain else " (same)"))
    p = ctl                                                # control info: checksum of the whole program
    while p < ctl + ctllen:
        ty, sz = struct.unpack(">II", d[p:p + 8])
        if ty == 2 and sz == 0x40:
            ok = bytes(d[p + 0x24:p + 0x38]) == hashlib.sha1(elf0).digest(); log("  program checksum matches the original:", ok)
            if ok: d[p + 0x24:p + 0x38] = hashlib.sha1(elf1).digest()
        p += sz
    d[S.h:S.hlen] = ctr(S.key, S.iv, bytes(S.meta)); S.d = d
    assert len(d) == len(orig) + grow; return S


def unpack(self_, exe, size):
    """the plain program back out of a SELF, using only what the file itself says (to check pack)."""
    S = Self(self_, exe); d = self_; q = lambda o: struct.unpack(">Q", d[o:o + 8])[0]; out = bytearray(size)
    ext = struct.unpack(">9Q", d[0x20:0x68]); out[:64] = d[ext[2]:ext[2] + 64]
    pe, n = struct.unpack(">Q", out[32:40])[0], struct.unpack(">H", out[56:58])[0]; out[pe:pe + 56 * n] = d[ext[3]:ext[3] + 56 * n]
    for i in range(S.nsec):
        o, ln, t, ix, *_ = S.secs[i]
        if t != 2: continue
        x = S.section(i); assert S.digest(i, x) == S.stored(i), i
        po, fs = struct.unpack(">Q", out[pe + 56 * ix + 8:pe + 56 * ix + 16])[0], struct.unpack(">Q", out[pe + 56 * ix + 32:pe + 56 * ix + 40])[0]
        assert fs == ln == q(ext[5] + 32 * ix + 8) and o == q(ext[5] + 32 * ix); out[po:po + fs] = x
    sh = struct.unpack(">Q", out[40:48])[0]; out[sh:] = d[ext[4]:ext[4] + size - sh]
    return bytes(out)


if __name__ == "__main__":      # selfpack.py ORIGINAL_EBOOT.BIN ORIGINAL.elf NEW.elf RPCS3.EXE OUT_EBOOT.BIN
    import sys
    o, e0, e1 = (open(p, "rb").read() for p in sys.argv[1:4]); exe = sys.argv[4]
    assert bytes(pack(o, e0, e0, exe, lambda *a: 0).d) == o; print("repacking the unchanged program gives the original file")
    new = bytes(pack(o, e0, e1, exe).d); back = unpack(new, exe, len(e1)); sg = lambda e: [e[a:a + n] for a, n in (
        (struct.unpack(">Q", e[p + 8:p + 16])[0], struct.unpack(">Q", e[p + 32:p + 40])[0]) for p in range(64, 64 + 56 * 5, 56))]
    assert sg(back) == sg(e1) and back[:0x200] == e1[:0x200]; print("read back: headers and all program segments right")
    open(sys.argv[5], "wb").write(new); print(sys.argv[5], len(o), "->", len(new), "bytes")
