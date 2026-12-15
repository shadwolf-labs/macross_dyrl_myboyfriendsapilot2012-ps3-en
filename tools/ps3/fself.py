"""Make a fake-signed SELF ("fself", debug key revision 0x8000) from a decrypted ELF, using the original SELF's
headers as the model. CFW runs fselfs; RPCS3 takes the debug path (reads the plain ELF at the header length).
Works for SELFs whose data is a header block followed by the ELF itself, uncompressed (data at elf offset +
header length), like disc EBOOT.BINs written by Sony's tools.
DYRL version (copied from Macross 30, 2026-12-12): the ELF may have different segment offsets/sizes than the
original (our subtitle code makes segment 0 longer and moves segment 1 to the end of the file): the header's copy
of the program headers, the section infos and the data length are taken from the new ELF.
usage: python -X utf8 -I tools/ps3/fself.py ORIGINAL.SELF NEW.elf OUT.BIN"""
import hashlib, struct, sys

def make(orig, elf):
    magic, ver, krev, htype, mdoff, hlen, dlen = struct.unpack(">4sIHHIQQ", orig[:0x20])
    assert magic == b"SCE\0" and htype == 1, "not a SELF"
    ext = struct.unpack(">10Q", orig[0x20:0x70]); phoff, sioff = ext[3], ext[5]
    ephnum = struct.unpack(">H", orig[ext[2] + 0x38:ext[2] + 0x3a])[0]
    assert orig[ext[2]:ext[2] + 0x40] == elf[:0x40], "ELF header differs from the original's"
    h = bytearray(orig[:hlen])
    struct.pack_into(">H", h, 0x08, 0x8000)                      # debug (fake-signed) key revision
    e_phoff = struct.unpack(">Q", elf[0x20:0x28])[0]
    h[phoff:phoff + 56 * ephnum] = elf[e_phoff:e_phoff + 56 * ephnum]   # header's copy of the program headers
    struct.pack_into(">Q", h, 0x18, len(elf))                   # data length
    secs = []
    for i in range(ephnum):
        off, size, comp, u1, u2, enc = struct.unpack(">QQIIII", h[sioff + 32 * i:sioff + 32 * i + 32])
        assert comp == 1, "compressed SELF data is not supported"
        p = struct.unpack(">IIQQQQQQ", elf[e_phoff + 56 * i:e_phoff + 56 * i + 56])
        if p[5] or size: off, size = p[2] + hlen, p[5]
        struct.pack_into(">QQIIII", h, sioff + 32 * i, off, size, 1, 0, 0, 2 if enc else 0)
        if enc: secs.append((off, size, 2, i))                   # (data offset, size, type phdr, index)
    # metadata, in the clear: info (zero key/iv), header, section headers, per-section SHA-1 + zero HMAC key
    shoff = struct.unpack(">Q", elf[0x28:0x30])[0]; shnum = struct.unpack(">H", elf[0x3c:0x3e])[0]
    if shoff and shnum: secs.append((shoff + hlen, shnum * 0x40, 1, 0))
    m = bytearray(0x40)
    keys = b""; sh = b""
    for n, (off, size, typ, idx) in enumerate(secs):
        sh += struct.pack(">QQIIIIIIII", off, size, typ, idx, 2, len(keys) // 16, 1, 0xffffffff, 0xffffffff, 1)
        keys += hashlib.sha1(elf[off - hlen:off - hlen + size]).digest().ljust(0x20, b"\0") + bytes(0x40)
    sig_in = 0x20 + mdoff + 0x40 + 0x20 + len(sh) + len(keys)
    m += struct.pack(">QIIIIII", sig_in, 1, len(secs), len(keys) // 16, 0, 0, 0) + sh + keys + bytes(0x30)
    assert 0x20 + mdoff + len(m) <= hlen, "metadata does not fit in the header"
    h[0x20 + mdoff:hlen] = m + bytes(hlen - 0x20 - mdoff - len(m))
    return bytes(h) + elf

if __name__ == "__main__":
    o, e, out = sys.argv[1:4]
    r = make(open(o, "rb").read(), open(e, "rb").read())
    open(out, "wb").write(r); print(out, len(r), "bytes")
