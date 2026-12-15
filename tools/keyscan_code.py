"""Key check, program side (DECISIONS 16): every code place that loads a translated program string (through that
function's own TOC, from .opd) and the call it is handed to. Writes work/keyscan/tocrefs.json. A string handed to a
compare (strstr stub 0x55cc74, strncmp stub 0x55ca54) is a lookup key and must stay Japanese.
python -X utf8 tools/keyscan_code.py   (needs capstone)"""
# Exact code uses of translated program strings: each function's own TOC (from .opd), every lwz rX,d(r2) whose slot
# holds a translated string's address, and the next call after it (stubs resolved to their targets).
import struct, json, glob, collections, bisect
import capstone
b = open("work/eboot/EBOOT.elf", "rb").read()
SEG1_OFF, SEG1_VA, SEG1_SZ = 0x7c0000, 0x7d0000, 0x8c70c
def rd(va):
    if 0x10000 <= va < 0x10000 + 0x7bed08: return struct.unpack_from(">I", b, va - 0x10000)[0]
    if SEG1_VA <= va < SEG1_VA + SEG1_SZ: return struct.unpack_from(">I", b, va - SEG1_VA + SEG1_OFF)[0]
    return None
# .opd: (func, toc) pairs in segment 1 where func is in code and toc in segment 1
opd = {}
for o in range(SEG1_OFF, SEG1_OFF + SEG1_SZ - 8, 4):
    f, t = struct.unpack_from(">II", b, o)
    if 0x10200 <= f < 0x6a0000 and f % 4 == 0 and SEG1_VA <= t < SEG1_VA + SEG1_SZ and rd(f) is not None:
        opd.setdefault(f, t)
starts = sorted(opd)
ja = json.load(open("work/script_ja/eboot.json", encoding="utf-8"))
en = {}
for f in sorted(glob.glob("work/text_game/en/eboot_*.json")): en.update(json.load(open(f, encoding="utf-8")))
strva = {}
for e in ja:
    if e["key"] in en and en[e["key"]] != e["ja"]:
        for off in e["offsets"]:
            strva[off + 0x10000] = e["key"]
            if off >= SEG1_OFF: strva[off - SEG1_OFF + SEG1_VA] = e["key"]
md = capstone.Cs(capstone.CS_ARCH_PPC, capstone.CS_MODE_64 | capstone.CS_MODE_BIG_ENDIAN)
def stub_target(addr):
    """0x55xxxx-style stub: follow the call it makes (bl to an opd function) -> that function."""
    w = rd(addr)
    for k in range(12):
        w = rd(addr + 4 * k)
        if w is None: return addr
        if w >> 26 == 18 and w & 1:
            d = w & 0x3FFFFFC
            if d & 0x2000000: d -= 0x4000000
            return addr + 4 * k + d
        if w == 0x4E800020: return addr
    return addr
uses = collections.defaultdict(list)
for i, f in enumerate(starts):
    end = starts[i + 1] if i + 1 < len(starts) else 0x6a0000
    if end - f > 0x20000: end = f + 0x20000
    toc = opd[f]
    code = b[f - 0x10000:end - 0x10000]
    ins = list(md.disasm(code, f))
    for j, x in enumerate(ins):
        w = struct.unpack(">I", x.bytes)[0]
        op, rt, ra, d = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        if op == 32 and ra == 2:                     # lwz rt, d(r2)
            if d & 0x8000: d -= 0x10000
            v = rd(toc + d)
            if v in strva:
                callee = "-"
                for y in ins[j + 1:j + 16]:
                    yw = struct.unpack(">I", y.bytes)[0]
                    if yw >> 26 == 18 and yw & 1:
                        callee = hex(stub_target(int(y.op_str.split()[-1], 16) if y.op_str.startswith("0x") else 0)); break
                uses[strva[v]].append((hex(f), hex(x.address), f"r{rt}", callee))
json.dump(uses, open("work/keyscan/tocrefs.json", "w"), indent=0)
by = collections.Counter(u[3] for us in uses.values() for u in us)
print(len(opd), "functions;", len(uses), "translated strings used directly by code")
for c, n in by.most_common(): print(n, c)
