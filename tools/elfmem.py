"""Read the decrypted program (work/eboot/EBOOT.elf) by memory address. Import: from elfmem import Elf"""
import struct
class Elf:
    def __init__(self, path="work/eboot/EBOOT.elf"):
        self.b = open(path, "rb").read(); b = self.b
        phoff, = struct.unpack_from(">Q", b, 0x20); n, = struct.unpack_from(">H", b, 0x38)
        self.segs = []
        for i in range(n):
            t, fl, off, va, pa, fsz, msz, al = struct.unpack_from(">IIQQQQQQ", b, phoff + i * 56)
            if t == 1 and fsz: self.segs.append((va, off, fsz))
    def off(self, va):
        for v, o, s in self.segs:
            if v <= va < v + s: return o + va - v
        raise KeyError(hex(va))
    def read(self, va, n): o = self.off(va); return self.b[o:o + n]
    def u32(self, va): return struct.unpack(">I", self.read(va, 4))[0]
    def cstr(self, va):
        o = self.off(va); e = self.b.index(b"\0", o); return self.b[o:e].decode("utf-8", "replace")
