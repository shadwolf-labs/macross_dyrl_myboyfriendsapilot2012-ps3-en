"""Tiny PowerPC (PS3 PPU, big-endian) assembler for our program patches: only the instructions we use.
Asm(base) collects instructions; labels with .label("x"); branches take a label name or an absolute address.
asm.bytes() resolves labels. Checked against capstone by tools/subpatch.py --check."""
import struct

def _d(op, rt, ra, d): return (op << 26) | (rt << 21) | (ra << 16) | (d & 0xFFFF)
def _ds(op, rt, ra, ds, xo): assert ds % 4 == 0; return (op << 26) | (rt << 21) | (ra << 16) | (ds & 0xFFFC) | xo

class Asm:
    def __init__(self, base):
        self.base = base; self.items = []; self.labels = {}
    @property
    def pc(self): return self.base + 4 * len(self.items)
    def label(self, name): self.labels[name] = self.pc; return self.pc
    def word(self, w): self.items.append(w & 0xFFFFFFFF)
    # loads/stores
    def lwz(self, rt, d, ra): self.word(_d(32, rt, ra, d))
    def stw(self, rs, d, ra): self.word(_d(36, rs, ra, d))
    def lbz(self, rt, d, ra): self.word(_d(34, rt, ra, d))
    def stb(self, rs, d, ra): self.word(_d(38, rs, ra, d))
    def lfd(self, ft, d, ra): self.word(_d(50, ft, ra, d))
    def lfs(self, ft, d, ra): self.word(_d(48, ft, ra, d))
    def stfd(self, fs, d, ra): self.word(_d(54, fs, ra, d))
    def ld(self, rt, d, ra): self.word(_ds(58, rt, ra, d, 0))
    def std(self, rs, d, ra): self.word(_ds(62, rs, ra, d, 0))
    def stdu(self, rs, d, ra): self.word(_ds(62, rs, ra, d, 1))
    # arithmetic
    def addi(self, rt, ra, si): self.word(_d(14, rt, ra, si))
    def addis(self, rt, ra, si): self.word(_d(15, rt, ra, si))
    def li(self, rt, si): self.addi(rt, 0, si)
    def lis(self, rt, si): self.addis(rt, 0, si)
    def ori(self, ra, rs, ui): self.word(_d(24, rs, ra, ui))
    def li32(self, rt, v):
        """load a 32-bit constant (zero-extended)"""
        assert 0 <= v < 0x80000000, hex(v)  # our addresses are all below 2 GB (no sign trouble)
        hi, lo = (v >> 16) & 0xFFFF, v & 0xFFFF
        self.lis(rt, hi); self.ori(rt, rt, lo)
    def clrldi32(self, ra, rs):  # rldicl ra, rs, 0, 32
        self.word((30 << 26) | (rs << 21) | (ra << 16) | (0 << 11) | (0 << 6) | (1 << 5) | (0 << 2) | (0 << 1))
    def mr(self, ra, rs): self.word((31 << 26) | (rs << 21) | (ra << 16) | (rs << 11) | (444 << 1))
    def fmr(self, ft, fb): self.word((63 << 26) | (ft << 21) | (fb << 11) | (72 << 1))
    def cmpwi(self, ra, si, cr=7): self.word((11 << 26) | (cr << 23) | (ra << 16) | (si & 0xFFFF))
    def cmplwi(self, ra, ui, cr=7): self.word((10 << 26) | (cr << 23) | (ra << 16) | (ui & 0xFFFF))
    def cmpw(self, ra, rb, cr=7): self.word((31 << 26) | (cr << 23) | (ra << 16) | (rb << 11) | (0 << 1))
    def add(self, rt, ra, rb): self.word((31 << 26) | (rt << 21) | (ra << 16) | (rb << 11) | (266 << 1))
    def subf(self, rt, ra, rb): self.word((31 << 26) | (rt << 21) | (ra << 16) | (rb << 11) | (40 << 1))  # rt = rb - ra
    def mulli(self, rt, ra, si): self.word(_d(7, rt, ra, si))
    def rlwinm(self, ra, rs, sh, mb, me): self.word((21 << 26) | (rs << 21) | (ra << 16) | (sh << 11) | (mb << 6) | (me << 1))
    def srwi(self, ra, rs, n): self.rlwinm(ra, rs, 32 - n, n, 31)
    def cmplw(self, ra, rb, cr=7): self.word((31 << 26) | (cr << 23) | (ra << 16) | (rb << 11) | (32 << 1))
    def cmpld(self, ra, rb, cr=7): self.word((31 << 26) | (cr << 23) | (1 << 21) | (ra << 16) | (rb << 11) | (32 << 1))
    def mftb(self, rt): self.word(0x7C0C42E6 | (rt << 21))
    def mflr(self, rt): self.word(0x7C0802A6 | (rt << 21))
    def mtlr(self, rs): self.word(0x7C0803A6 | (rs << 21))
    def blr(self): self.word(0x4E800020)
    def nop(self): self.word(0x60000000)
    # branches: target = label name or absolute address
    def _br(self, kind, target, extra=None):
        self.items.append((kind, target, self.pc, extra))
    def b(self, t): self._br("b", t)
    def bl(self, t): self._br("bl", t)
    def beq(self, t, cr=7): self._br("bc", t, (12, 4 * cr + 2))
    def bne(self, t, cr=7): self._br("bc", t, (4, 4 * cr + 2))
    def blt(self, t, cr=7): self._br("bc", t, (12, 4 * cr + 0))
    def bgt(self, t, cr=7): self._br("bc", t, (12, 4 * cr + 1))
    def bge(self, t, cr=7): self._br("bc", t, (4, 4 * cr + 0))
    def ble(self, t, cr=7): self._br("bc", t, (4, 4 * cr + 1))

    def bytes(self):
        out = bytearray()
        for it in self.items:
            if isinstance(it, int): out += struct.pack(">I", it); continue
            kind, t, pc, extra = it
            tgt = self.labels[t] if isinstance(t, str) else t
            off = tgt - pc
            if kind in ("b", "bl"):
                assert -(1 << 25) <= off < (1 << 25), (hex(pc), hex(tgt))
                w = (18 << 26) | (off & 0x3FFFFFC) | (1 if kind == "bl" else 0)
            else:
                assert -(1 << 15) <= off < (1 << 15)
                bo, bi = extra; w = (16 << 26) | (bo << 21) | (bi << 16) | (off & 0xFFFC)
            out += struct.pack(">I", w)
        return bytes(out)

def branch_word(pc, target, link=False):
    off = target - pc; assert -(1 << 25) <= off < (1 << 25)
    return (18 << 26) | (off & 0x3FFFFFC) | (1 if link else 0)
