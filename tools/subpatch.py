"""Add our subtitle line to the game program (work/eboot/EBOOT.elf -> a new plain ELF; NOTES "Game subtitles").
When a voice clip starts, its English line (looked up by the clip's name) is shown low on screen in our own text
object (a second copy of the information window's text object with the window graphics moved away), for the
clip's length (+TAIL), page by page for long clips; lines are broken at spaces by tools/subwrap.py.

Hooks (addresses: NOTES "Program text and subtitle groundwork"):
  0x1d7b4 / 0x1d6d4  first instruction of the two voice-play functions -> copy the file name, set "pending"
  0x205c4            bl update(info window) -> upd_hook: original update; create ours on first use; apply pending
                     (lookup, show page 1); next pages / hide by the console clock; update ours; keep items placed
  0x1ec6c            bl draw(info window)   -> draw_hook: original draw, then ours
  0x1636a0           text object delete     -> del_hook: delete ours together with the game's (screen changes)
usage: python -X utf8 -I tools/subpatch.py OUT_ELF TEXTS.json [--strings] [--check]   (TEXTS = {voice name: subtitle};
       --strings: also write the English program text of work/text_game/en/eboot_*.json)"""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ppcasm import Asm, branch_word
from subwrap import wrap, LINES
from fontword import WORDS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "work", "eboot", "EBOOT.elf")
# Code goes in the unused end of the program's code segment (its last 64 KB page is mapped anyway: 0x7ced08-0x7cffff,
# 4.8 KB); data goes after the end of the data segment's zero-filled part (bss ends 0x96be30): segment 1 is made longer.
# No new segments, so the program's layout stays as close to the original as possible (real PS3).
SEG0_END, CODE_LIMIT = 0x7CED08, 0x7D0000
CODE = 0x7CED10
DATA = 0x0096C000
# DATA layout
V_OBJ, V_PEND, V_ON, V_TNODE, V_W1, V_W2, V_TB, V_PAGE, V_LAST, BUF = 0x0, 0x4, 0x8, 0xC, 0x10, 0x14, 0x18, 0x20, 0x24, 0x40
BUF_MAX = 180
T_HDR = 0xF0                                 # u32 entry count, u32 entries address
TABLE = 0x1000                               # entries (u32 name, u32 pages, u32 page count) sorted by name; pages (u32 end time
                                             # in timebase ticks from the clip's start, u32 text); then strings
TB_HZ = 79800000                             # PS3 timebase frequency (the same on every console)
TAIL, MIN_SEC = 0.5, 1.5                     # subtitle stays TAIL s after the clip ends, at least MIN_SEC
C_X, C_Y, C_OFF = 0x100, 0x104, 0x108        # floats: where our text node is put (layout pixels, 1280x720); off-screen
S_WIN1, S_WIN2, S_TEXT = 0x110, 0x130, 0x150  # node names in ope_mwindow.ark
TEXT_XY = (467.0, 640.0)
# game functions
# layout library (ArkRenderer) entry stubs: these switch r2, so reload r2 from 0x28(r1) after each call
L_NODE, L_SHOW, L_SETPOS = 0x55c664, 0x55c5f4, 0x55c754  # (r, scene, name, 0) -> node; (r, node, show, recurse); (r, node, f1 x, f2 y)
F_NEW, F_CTOR, F_INIT, F_SETTEXT, F_HIDE, F_UPDATE, F_DRAW = 0x55bd94, 0x163550, 0x163080, 0x1637d8, 0x163018, 0x162ff0, 0x163304
HOOK_PLAIN, HOOK_3D, HOOK_UPD, HOOK_DRAW = 0x1d7b4, 0x1d6d4, 0x205c4, 0x1ec6c
HOOK_DEL = 0x1636a0  # the text object's deleting destructor (vtable 0x7dea88 slot 1; scene end deletes the game's object)
HOOK_INIT = (0x1fc9c, 0x200e4)  # the two places the game (re)initialises its text object: bl init (0x163080)
G_TEXT = 0x968500    # the game's pointer to its text object (the deleting destructor clears it)

def build_code():
    a = Asm(CODE)
    # --- voice hooks: r3 = file name; only r9-r12 used (volatile, not arguments); LR untouched
    for name, frame, back in (("voice_plain", -0x90, HOOK_PLAIN + 4), ("voice_3d", -0xC0, HOOK_3D + 4)):
        a.label(name)
        a.li32(9, DATA + BUF); a.mr(10, 3); a.li(12, BUF_MAX)
        a.label(name + "_loop")
        a.lbz(11, 0, 10); a.stb(11, 0, 9); a.addi(9, 9, 1); a.addi(10, 10, 1)
        a.cmpwi(11, 0); a.beq(name + "_done")
        a.addi(12, 12, -1); a.cmpwi(12, 0); a.bne(name + "_loop")
        a.li(11, 0); a.stb(11, 0, 9)
        a.label(name + "_done")
        a.li32(9, DATA); a.li(11, 1); a.stw(11, V_PEND, 9)
        a.stdu(1, frame, 1)          # displaced first instruction
        a.b(back)
    # --- update hook: r3 = info window object, f1 = frame time
    a.label("upd_hook")
    a.stdu(1, -0xA0, 1); a.mflr(0); a.std(0, 0xB0, 1); a.std(31, 0x88, 1); a.stfd(1, 0x90, 1)
    a.bl(F_UPDATE)
    a.li32(31, DATA)
    a.lwz(3, V_OBJ, 31); a.cmpwi(3, 0); a.beq("upd_out")    # ours exists only while the game's does
    a.lwz(4, V_PEND, 31); a.cmpwi(4, 0); a.beq("no_pend")
    a.li(4, 0); a.stw(4, V_PEND, 31)
    a.addi(3, 31, BUF); a.bl("lookup"); a.cmpwi(3, 0); a.beq("no_pend")
    a.lwz(4, 4, 3); a.lwz(5, 8, 3); a.addi(5, 5, -1); a.mulli(5, 5, 8); a.add(5, 5, 4)
    a.stw(4, V_PAGE, 31); a.stw(5, V_LAST, 31); a.mftb(9); a.std(9, V_TB, 31); a.li(9, 1); a.stw(9, V_ON, 31)
    a.lwz(4, 4, 4); a.lwz(3, V_OBJ, 31); a.bl(F_SETTEXT)
    a.label("no_pend")
    # pages: move on while the clip time has passed the current page's end; past the last page = hide
    a.lwz(4, V_ON, 31); a.cmpwi(4, 0); a.beq("no_timer")
    a.mftb(9); a.ld(10, V_TB, 31); a.subf(9, 10, 9); a.lwz(5, V_PAGE, 31); a.mr(6, 5); a.lwz(7, V_LAST, 31)
    a.label("pg_loop")
    a.lwz(10, 0, 6); a.cmpld(9, 10); a.blt("pg_now")
    a.addi(6, 6, 8); a.cmplw(6, 7); a.ble("pg_loop")
    a.li(4, 0); a.stw(4, V_ON, 31)
    a.lwz(3, V_OBJ, 31); a.bl(F_HIDE); a.b("no_timer")
    a.label("pg_now")
    a.cmplw(6, 5); a.beq("no_timer")
    a.stw(6, V_PAGE, 31); a.lwz(4, 4, 6); a.lwz(3, V_OBJ, 31); a.bl(F_SETTEXT)
    a.label("no_timer")
    a.lwz(3, V_OBJ, 31); a.lfd(1, 0x90, 1); a.bl(F_UPDATE)
    # keep our text node where we want it (after the layout's own animation has run)
    for v, fx, fy in ((V_TNODE, C_X, C_Y), (V_W1, C_OFF, C_OFF), (V_W2, C_OFF, C_OFF)):
        a.lwz(3, V_OBJ, 31); a.lwz(3, 0x20, 3); a.lwz(4, v, 31); a.lfs(1, fx, 31); a.lfs(2, fy, 31)
        a.bl(L_SETPOS); a.ld(2, 0x28, 1)
    a.label("upd_out")
    a.ld(31, 0x88, 1); a.ld(0, 0xB0, 1); a.mtlr(0); a.addi(1, 1, 0xA0); a.blr()
    # --- init hook: r3 = the game's text object, at the moment the game (re)initialises it for a new scene.
    #     Ours is made (again) right here, so it lives exactly as long as the game's and its layout belongs to the
    #     same scene. (t11: making it from the update hook during screen changes damaged the heap -> crash.)
    a.label("init_hook")
    a.stdu(1, -0xA0, 1); a.mflr(0); a.std(0, 0xB0, 1); a.std(31, 0x88, 1); a.std(30, 0x80, 1)
    a.bl(F_INIT); a.std(3, 0x78, 1)                        # (the game's result, given back at the end)
    a.li32(31, DATA)
    a.lwz(3, V_OBJ, 31); a.cmpwi(3, 0); a.beq("init_new")
    a.li32(30, G_TEXT); a.lwz(30, 0, 30)                   # the destructor clears the game's pointer: keep it
    a.li(4, 0); a.stw(4, V_OBJ, 31); a.stw(4, V_ON, 31)
    a.bl(HOOK_DEL)                                          # V_OBJ = 0 -> plain delete of ours
    a.li32(4, G_TEXT); a.stw(30, 0, 4)
    a.label("init_new")
    a.li(4, 0); a.stw(4, V_ON, 31); a.stw(4, V_PEND, 31)
    a.li(3, 0x2C); a.bl(F_NEW); a.ld(2, 0x28, 1)
    a.clrldi32(3, 3); a.stw(3, V_OBJ, 31)
    a.bl(F_CTOR)
    a.lwz(3, V_OBJ, 31); a.bl(F_INIT)
    def node(name_off):  # r3 = node handle
        a.lwz(3, V_OBJ, 31); a.lwz(4, 0x28, 3); a.lwz(3, 0x20, 3); a.addi(5, 31, name_off); a.li(6, 0)
        a.bl(L_NODE); a.ld(2, 0x28, 1)
    # (hiding the window graphics with L_SHOW did not work in t02: the layout's animation shows them again;
    #  so they are moved off-screen every frame, like our text node is moved down)
    node(S_WIN1); a.stw(3, V_W1, 31)
    node(S_WIN2); a.stw(3, V_W2, 31)
    node(S_TEXT); a.stw(3, V_TNODE, 31)
    a.ld(3, 0x78, 1); a.ld(30, 0x80, 1); a.ld(31, 0x88, 1); a.ld(0, 0xB0, 1); a.mtlr(0); a.addi(1, 1, 0xA0); a.blr()
    # --- lookup (leaf; r0, r3-r12): r3 = voice file path in BUF -> r3 = table entry for its name, or 0.
    #     The name ("vps_roy_342") is cut out of the path in place: from after the last '/' to the last '.'.
    a.label("lookup")
    a.mr(4, 3); a.mr(5, 3); a.li(7, 0)
    a.label("lk_scan")
    a.lbz(6, 0, 5); a.cmpwi(6, 0); a.beq("lk_cut")
    a.cmpwi(6, ord("/")); a.bne("lk_ns"); a.addi(4, 5, 1)
    a.label("lk_ns")
    a.cmpwi(6, ord(".")); a.bne("lk_nd"); a.mr(7, 5)
    a.label("lk_nd")
    a.addi(5, 5, 1); a.b("lk_scan")
    a.label("lk_cut")
    a.cmplw(7, 4); a.ble("lk_search"); a.li(6, 0); a.stb(6, 0, 7)
    a.label("lk_search")
    a.li32(9, DATA + T_HDR); a.lwz(12, 0, 9); a.lwz(10, 4, 9); a.li(11, 0)
    a.label("lk_loop")
    a.cmplw(11, 12); a.bge("lk_none")
    a.add(5, 11, 12); a.srwi(5, 5, 1); a.mulli(6, 5, 12); a.add(6, 6, 10); a.lwz(7, 0, 6); a.mr(3, 4)
    a.label("lk_cmp")
    a.lbz(9, 0, 3); a.lbz(0, 0, 7); a.cmpw(9, 0); a.bne("lk_diff"); a.cmpwi(9, 0); a.beq("lk_hit")
    a.addi(3, 3, 1); a.addi(7, 7, 1); a.b("lk_cmp")
    a.label("lk_diff")
    a.blt("lk_lower"); a.addi(11, 5, 1); a.b("lk_loop")
    a.label("lk_lower")
    a.mr(12, 5); a.b("lk_loop")
    a.label("lk_hit")
    a.mr(3, 6); a.blr()
    a.label("lk_none")
    a.li(3, 0); a.blr()
    # --- delete hook: when the game deletes its text object (scene change frees the layout resources too),
    #     delete ours first; init_hook makes a new one when the game makes its own again. (t02/t03 crashed without this.)
    a.label("del_hook")
    a.li32(9, DATA); a.lwz(10, V_OBJ, 9); a.cmpwi(10, 0); a.beq("del_go"); a.cmpw(3, 10); a.beq("del_go")
    a.stdu(1, -0x80, 1); a.mflr(0); a.std(0, 0x90, 1); a.std(3, 0x70, 1)
    a.li(11, 0); a.stw(11, V_OBJ, 9); a.stw(11, V_ON, 9)
    a.mr(3, 10); a.bl(HOOK_DEL)       # comes back through del_hook with V_OBJ = 0 -> plain delete
    a.ld(3, 0x70, 1); a.ld(0, 0x90, 1); a.mtlr(0); a.addi(1, 1, 0x80)
    a.label("del_go")
    a.stdu(1, -0xA0, 1)               # displaced first instruction
    a.b(HOOK_DEL + 4)
    # --- draw hook: r3 = info window object
    a.label("draw_hook")
    a.stdu(1, -0x80, 1); a.mflr(0); a.std(0, 0x90, 1)
    a.bl(F_DRAW)
    a.li32(9, DATA); a.lwz(3, V_OBJ, 9); a.cmpwi(3, 0); a.beq("draw_done")
    a.bl(F_DRAW)
    a.label("draw_done")
    a.ld(0, 0x90, 1); a.mtlr(0); a.addi(1, 1, 0x80); a.blr()
    return a

def build_table(texts):
    """texts {voice name: subtitle} -> table bytes placed at DATA + TABLE. A subtitle is a text (UTF-8, \\n = new
    line), or pages [[start s, text], ...] for a long clip (each page shows until the next one starts)."""
    lens = json.load(open(os.path.join(ROOT, "work", "voice_lengths.json"), encoding="utf-8"))
    keys = sorted(k.encode() for k, v in texts.items() if v)
    npages = sum(1 if isinstance(texts[k.decode()], str) else len(texts[k.decode()]) for k in keys)
    ent = bytearray(12 * len(keys)); pages = bytearray(8 * npages); pool = bytearray()
    pbase = DATA + TABLE + len(ent); base = pbase + len(pages); pi = 0; long = []
    def tick(sec): return min(int(sec * TB_HZ), 0xFFFFFFFF)
    for i, k in enumerate(keys):
        n = k.decode(); v = texts[n]
        pg = [[0, v]] if isinstance(v, str) else v
        end = max(lens.get(n, 0) + TAIL, MIN_SEC, pg[-1][0] + MIN_SEC)
        struct.pack_into(">III", ent, 12 * i, base + len(pool), pbase + 8 * pi, len(pg)); pool += k + b"\0"
        for j, (start, text) in enumerate(pg):
            e = pg[j + 1][0] if j + 1 < len(pg) else end
            assert e > start, (n, pg)
            struct.pack_into(">II", pages, 8 * pi, tick(e), base + len(pool)); pi += 1
            lines = wrap(text)
            if len(lines) > LINES: long.append(n)
            pool += "\n".join(lines).encode() + b"\0"
    if long: print(f"  {len(long)} subtitles longer than {LINES} lines (cut off in the game): {long[:8]} ...")
    return len(keys), bytes(ent + pages + pool)

def put_strings(b, en):
    """Program text (tools/ebootjob.py): English written over the Japanese in place, zero-filled. Done before
    segment 1 is moved, so its strings travel with it."""
    n = 0
    for e in json.load(open(os.path.join(ROOT, "work", "script_ja", "eboot.json"), encoding="utf-8")):
        if e["key"] not in en or e["key"] in KEEP_JA: continue
        t = WORDS.get(en[e["key"]], en[e["key"]])     # whole-word font pictures (tools/fontword.py)
        ja = e["ja"].replace("\\n", "\n").encode(); new = t.replace("\\n", "\n").encode()
        assert len(new) <= len(ja), e["key"]
        for off in e["offsets"]:
            assert b[off:off + len(ja)] == ja, e["key"]
            b[off:off + len(ja)] = new + bytes(len(ja) - len(new)); n += 1
    # game name the program gives its save / installed data (not in the text list: no Japanese-only check there)
    for off, ja, new in TITLE_STRINGS:
        ja, new = ja.encode(), new.encode(); assert len(new) <= len(ja) and b[off:off + len(ja)] == ja
        b[off:off + len(ja)] = new + bytes(len(ja) - len(new)); n += 1
    return n + put_extra(b)

# Program strings that are also keys the program looks up in the game's data: must stay Japanese (DECISIONS 16).
# E_0692510 追加装備: a column heading of every mission's unit table (data/locate/*.csv); translated, the units'
# extra-equipment column is not found and missions start with no enemies or events (user, t23; halving test 2026-12-13).
# Its only use is that check (never shown on screen). Re-check after text changes: tools/keyscan_code.py, keyscan_data.py.
KEEP_JA = {"E_0692510"}

TITLE_STRINGS = [(0x7cbbe4, "私の彼はパイロット2012", "My Boyfriend's a Pilot 2012")]   # DECISIONS 13

# Program lines the text list (tools/ebootjob.py) missed: one Japanese character or full-width letters (DECISIONS 17).
# English may use the zero padding after the Japanese (checked empty), keeping one zero as the end mark.
EXTRA_STRINGS = [
    (0x69edb0, "裏　0-G Love", "EX 0-G Love"), (0x69efa8, "UL　0-G Love", "UL 0-G Love"),
    (0x697dc0, "昼", "Day"), (0x697dc8, "夕", "Evening"), (0x697dd0, "夜", "Night"),   # time of day list
    (0x6aa868, "晴", "Clear"), (0x6aa870, "曇", "Cloudy"), (0x6aa878, "雨", "Rain"),   # weather list
    (0x6aa880, "霧", "Fog"), (0x6aa890, "雪", "Snow"),
    (0x6982f0, "ＩＮＦＯＲＭＡＴＩＯＮ ＨＩＧＨ（歌）", "INFORMATION HIGH (Vocal)"),   # song list
    (0x6984b0, "ＭＹ ＦＲＩＥＮＤＳ（歌）", "MY FRIENDS (Vocal)"),
    (0x698578, "ＴＲＹ ＡＧＡＩＮ（歌）", "TRY AGAIN (Vocal)"),
    (0x698ef0, "ＤＹＮＡＭＩＴＥ ＥＸＰＬＯＳＩＯＮ（歌）", "DYNAMITE EXPLOSION (Vocal)"),
    (0x699538, "Ｂｕｒｎｉｎｇ Ｆｉｒｅ（歌）", "Burning Fire (Vocal)"),
]

def put_extra(b):
    n = 0
    for off, ja, new in EXTRA_STRINGS:
        ja, new = ja.encode(), new.encode()
        assert b[off:off + len(ja) + 1] == ja + b"\0", hex(off)
        room = len(ja)
        while b[off + room + 1] == 0 and (off + room + 1) % 8: room += 1   # padding up to the next 8-byte boundary
        assert len(new) <= room, (hex(off), new, room)
        b[off:off + room] = new + bytes(room - len(new)); n += 1
    return n

def build(out, texts, strings=None):
    b = bytearray(open(SRC, "rb").read())
    if strings: print(f"program text: {put_strings(b, strings)} places replaced")
    a = build_code(); code = a.bytes()
    count, table = build_table(texts)
    data = bytearray(TABLE) + table
    while len(data) % 16: data.append(0)
    struct.pack_into(">II", data, T_HDR, count, DATA + TABLE)
    struct.pack_into(">fff", data, C_X, *TEXT_XY, -4000.0)
    for off, txt in ((S_WIN1, b"OBJECT0013"), (S_WIN2, b"OBJECT0005"), (S_TEXT, b"ope_mwindow_comment_null")):
        data[off:off + len(txt)] = txt
    data = bytes(data)
    phoff, = struct.unpack_from(">Q", b, 0x20)
    def text_off(va): return va - 0x10000  # segment 0: va 0x10000 at file offset 0
    for site, target, link in ((HOOK_PLAIN, a.labels["voice_plain"], False), (HOOK_3D, a.labels["voice_3d"], False),
                               (HOOK_UPD, a.labels["upd_hook"], True), (HOOK_DRAW, a.labels["draw_hook"], True),
                               (HOOK_DEL, a.labels["del_hook"], False),
                               (HOOK_INIT[0], a.labels["init_hook"], True), (HOOK_INIT[1], a.labels["init_hook"], True)):
        o = text_off(site); old, = struct.unpack_from(">I", b, o)
        expect = {HOOK_PLAIN: 0xF821FF71, HOOK_3D: 0xF821FF41, HOOK_DEL: 0xF821FF61}.get(site)
        if expect: assert old == expect, (hex(site), hex(old))
        elif site in HOOK_INIT: assert old == branch_word(site, F_INIT, True), (hex(site), hex(old))
        else: assert old >> 26 == 18 and old & 1, (hex(site), hex(old))  # a bl
        struct.pack_into(">I", b, o, branch_word(site, target, link))
    assert CODE + len(code) <= CODE_LIMIT, f"code too big: {len(code)} bytes"
    # segment 0: grow to cover our code (file offset = va - 0x10000; the bytes there are unused padding)
    t, fl, off, va, pa, fsz, msz, al = struct.unpack_from(">IIQQQQQQ", b, phoff)
    assert (t, off, va, fsz, msz) == (1, 0, 0x10000, SEG0_END - 0x10000, SEG0_END - 0x10000)
    co = CODE - 0x10000; assert not any(b[SEG0_END - 0x10000:co + len(code)])
    b[co:co + len(code)] = code
    fsz = msz = CODE + len(code) - 0x10000
    struct.pack_into(">IIQQQQQQ", b, phoff, t, fl, off, va, pa, fsz, msz, al)
    # segment 1: its file bytes, then zeros for the bss, then our data
    t, fl, off, va, pa, fsz, msz, al = struct.unpack_from(">IIQQQQQQ", b, phoff + 56)
    assert (t, va, fsz, msz) == (1, 0x7D0000, 0x8C70C, 0x19BE30) and va + msz <= DATA
    seg = bytes(b[off:off + fsz]) + bytes(DATA - va - fsz) + data
    # segment 1 stays at its place in the file and gets longer; what follows it (three empty segments, section headers)
    # moves back by GROW. Same order as the original, so it fits the original container (tools/ps3/selfpack.py).
    grow = (len(seg) - fsz + 0xFFF) & ~0xFFF; end = off + fsz
    for i in range(2, struct.unpack_from(">H", b, 56)[0]):
        q = phoff + 56 * i + 8; o, = struct.unpack_from(">Q", b, q)
        if o >= end: struct.pack_into(">Q", b, q, o + grow)
    sh, = struct.unpack_from(">Q", b, 40); assert sh >= end; struct.pack_into(">Q", b, 40, sh + grow)
    struct.pack_into(">IIQQQQQQ", b, phoff + 56, t, fl, off, va, pa, len(seg), len(seg), al)
    b[off:end] = seg + bytes(fsz + grow - len(seg))
    open(out, "wb").write(b)
    print(f"{out}: code {len(code)} bytes at {CODE:#x}, data at {DATA:#x} ({len(data)} bytes, {count} subtitles)")
    return a, code

if __name__ == "__main__":
    texts = json.load(open(sys.argv[2], encoding="utf-8"))
    strings = None
    if "--strings" in sys.argv:  # English program text: every work/text_game/en/eboot_*.json
        import glob; strings = {}
        for f in sorted(glob.glob(os.path.join(ROOT, "work", "text_game", "en", "eboot_*.json"))):
            strings.update({k: v for k, v in json.load(open(f, encoding="utf-8")).items() if not k.startswith("_")})
        if os.environ.get("STR_ONLY"):   # testing: only the keys listed in this file (one per line)
            keep = set(open(os.environ["STR_ONLY"], encoding="utf-8").read().split())
            strings = {k: v for k, v in strings.items() if k in keep}
    a, code = build(sys.argv[1], texts, strings)
    if "--check" in sys.argv:
        import capstone
        md = capstone.Cs(capstone.CS_ARCH_PPC, capstone.CS_MODE_64 | capstone.CS_MODE_BIG_ENDIAN)
        names = {v: k for k, v in a.labels.items()}
        for i in md.disasm(code, CODE):
            print(f"{names.get(i.address, ''):>16} {i.address:#x}: {i.mnemonic} {i.op_str}")
