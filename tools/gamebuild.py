"""Build a test game folder: tests/NAME = the game's disc files (hard links to tests/base) with our changes:
- PS3_GAME/USRDIR/EBOOT.BIN: subtitles (tools/subpatch.py, work/subs_game/en_all.json) + English program text
  (work/text_game/en/eboot_*.json), put back into the original's own container (tools/ps3/selfpack.py, DECISIONS 20).
- PS3_GAME/PIC1.PNG, ICON0.PNG: work/replace_ps3 (made by tools/pics.py ps3_menu_pictures).
- data/pack/data.dat and fileset.dat (real copies, only when there are pictures): files in work/replace/<game path> replace the
  same path in the FSTS bundles of data.dat (and a named file of that path, if any). A rebuilt bundle goes back
  into its own slot (it must fit); its size is updated in data.dat's header and in pack.idx (which holds a copy of
  every pack header). Bundle code (fsts_replace, pack_like) copied from Macross 30's build.py.
usage: python -X utf8 tools/gamebuild.py NAME          (env NO_PICS=1: data.dat untouched; NO_STRINGS=1: no program text)"""
import glob, json, os, shutil, struct, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, os.path.join(ROOT, "tools", "ps3"))
import pidx
PACK = "PS3_GAME/USRDIR/data/pack/"
GAME_TITLE = "My Boyfriend's a Pilot 2012"   # was 私の彼はパイロット2012

def pack_like(orig_blob, raw_was_stored, new):
    """Compress new the way the original blob was stored (raw / segs / zlib)."""
    if not raw_was_stored: return new
    return pidx.pack_segs(new) if orig_blob[:4] == b"segs" else pidx.deflate_min(new, 15)

def fsts_replace(b, repl):
    """Rebuild an FSTS bundle with members whose path is in repl replaced (compressed like the original member);
    (new bundle bytes, replaced paths) or (None, [])."""
    assert b[:4] == b"FSTS"
    n, to, no, ns = struct.unpack("<4I", b[4:20]); names = b[no:no + ns]
    ents = [list(struct.unpack("<4I", b[to + 16 * i:to + 16 * i + 16])) for i in range(n)]
    blobs = []; hit = []
    for e in ents:
        nm = names[e[0]:names.index(b"\0", e[0])].decode()
        blob = b[e[1]:e[1] + (e[3] or e[2])]
        if nm in repl:
            blob = pack_like(blob, e[3], repl[nm]); e[2] = len(repl[nm]); hit.append(nm)
        blobs.append(blob)
    if not hit: return None, []
    pos = (no + ns + 15) & ~15; body = bytearray()
    for e, blob in zip(ents, blobs):
        stored = len(blob) if (e[3] or blob[:4] == b"segs" or blob[:2] == b"\x78\xda") else 0
        e[1] = pos; e[3] = stored if e[3] or stored else 0
        body += blob + bytes((-len(blob)) % 16); pos += len(blob) + (-len(blob)) % 16
    head = bytearray(b[:(no + ns + 15) & ~15])
    for i, e in enumerate(ents): struct.pack_into("<4I", head, to + 16 * i, *e)
    return bytes(head) + bytes(body), hit

def load_replace():
    out = {}; top = os.path.join(ROOT, "work", "replace")
    for d, _, fs in os.walk(top):
        for f in fs:
            p = os.path.relpath(os.path.join(d, f), top).replace(os.sep, "/")
            if p.startswith("data/"): out[p] = open(os.path.join(d, f), "rb").read()
    return out

def patch_data(path_dat, path_idx, repl):
    """Write the replacements into data.dat (a copy) and pack.idx (a copy), in place."""
    f = open(path_dat, "r+b"); head = bytearray(f.read(0x200000)); idx = bytearray(open(path_idx, "rb").read())
    files = pidx.read_index(f)
    bt, = struct.unpack_from("<I", head, 0x18); cnt, = struct.unpack_from("<I", head, bt)
    offs = struct.unpack_from(f"<{cnt}I", head, bt + 4)
    bundles = [(bt + o,) + struct.unpack_from("<5I", head, bt + o) for o in offs]
    starts = sorted({fo for _, fo, _, _ in files} | {b[3] for b in bundles} | {os.path.getsize(path_dat)})
    def slot(off): return starts[starts.index(off) + 1] - off
    done = set()
    for rec, _no, _z, boff, bsize, _n in bundles:
        f.seek(boff); b = f.read(bsize)
        new, hit = fsts_replace(b, repl)
        if not new: continue
        assert len(new) <= slot(boff), f"bundle @{boff:#x}: {len(new)} > slot {slot(boff)}"
        f.seek(boff); f.write(new + bytes(max(0, bsize - len(new))))
        k = struct.pack("<II", boff, bsize); i = idx.find(k); assert i > 0 and idx.find(k, i + 1) < 0
        struct.pack_into("<I", head, rec + 12, len(new)); struct.pack_into("<I", idx, i + 4, len(new))
        done.update(hit); print(f"  bundle @{boff:#x}: {', '.join(hit)} ({bsize} -> {len(new)} bytes)")
    for p, fo, real, stored in files:
        if p not in repl: continue
        f.seek(fo); old = f.read(stored or real); new = pack_like(old, stored, repl[p])
        assert len(new) <= slot(fo), f"{p}: {len(new)} > slot {slot(fo)}"
        ns = len(new) if stored else 0
        for buf in (head, idx):
            i = pidx.find_record(bytes(buf), fo, real, stored); struct.pack_into("<III", buf, i + 12, fo, len(repl[p]), ns)
        f.seek(fo); f.write(new); done.add(p); print(f"  file {p}")
    f.seek(0); f.write(head); f.close(); open(path_idx, "wb").write(idx)
    return done

def patch_fileset(path_dat, path_idx, repl):
    """fileset.dat is bundles only (per mission / character; round_const is loaded in every mission) and holds its
    own copies of pictures the game reads in battle (test t20: the banner stayed Japanese with only data.dat
    patched). Every bundle holding a replaced path is rebuilt in its slot (as Macross 30's patch_filesets)."""
    f = open(path_dat, "r+b"); hl = struct.unpack("<II", f.read(0x28)[0x20:0x28]); f.seek(0)
    head = bytearray(f.read(hl[0] + hl[1])); idx = bytearray(open(path_idx, "rb").read())
    bt, = struct.unpack_from("<I", head, 0x18); cnt, = struct.unpack_from("<I", head, bt)
    offs = struct.unpack_from(f"<{cnt}I", head, bt + 4)
    bundles = [(bt + o,) + struct.unpack_from("<5I", head, bt + o) for o in offs]
    starts = sorted({b[3] for b in bundles} | {os.path.getsize(path_dat)})
    done = set()
    for rec, _no, _z, boff, bsize, _n in bundles:
        f.seek(boff); b = f.read(bsize)
        if b[:4] != b"FSTS": continue
        new, hit = fsts_replace(b, repl)
        if not new: continue
        slot = starts[starts.index(boff) + 1] - boff
        assert len(new) <= slot, f"fileset bundle @{boff:#x}: {len(new)} > slot {slot}"
        f.seek(boff); f.write(new + bytes(max(0, bsize - len(new))))
        k = struct.pack("<II", boff, bsize); i = idx.find(k); assert i > 0 and idx.find(k, i + 1) < 0, "pack.idx record"
        struct.pack_into("<I", head, rec + 12, len(new)); struct.pack_into("<I", idx, i + 4, len(new))
        done.update(hit); print(f"  fileset bundle @{boff:#x}: {len(hit)} files ({bsize} -> {len(new)} bytes)")
    f.seek(0); f.write(head); f.close(); open(path_idx, "wb").write(idx)
    return done

def main():
    name = sys.argv[1]; out = os.path.join(ROOT, "tests", name)
    assert not os.path.exists(out), f"{out} exists"
    tmp = os.path.join(ROOT, "work", "build"); os.makedirs(tmp, exist_ok=True)
    elf, eboot = os.path.join(tmp, "EBOOT.elf"), os.path.join(tmp, "EBOOT.BIN")
    py = [sys.executable, "-X", "utf8", "-I"]
    subprocess.run(py + [os.path.join(ROOT, "tools", "subpatch.py"), elf,
                         os.path.join(ROOT, "work", "subs_game", "en_all.json")] + ([] if os.environ.get("NO_STRINGS") else ["--strings"]), check=True)
    subprocess.run(py + [os.path.join(ROOT, "tools", "ps3", "selfpack.py"),
                         os.path.join(ROOT, "work", "eboot", "EBOOT.BIN"), os.path.join(ROOT, "work", "eboot", "EBOOT.elf"), elf,
                         os.path.join(ROOT, "captures", "rpcs3", "rpcs3.exe"), eboot], check=True)
    subprocess.run(["cp", "-al", os.path.join(ROOT, "tests", "base"), out], check=True)
    dst = os.path.join(out, "PS3_GAME", "USRDIR", "EBOOT.BIN"); os.remove(dst); shutil.copyfile(eboot, dst)
    import sfo   # XMB game name in English (DECISIONS 13); same file size
    dst = os.path.join(out, "PS3_GAME", "PARAM.SFO"); d = open(dst, "rb").read(); os.remove(dst)
    open(dst, "wb").write(sfo.set_text(d, "TITLE", GAME_TITLE))
    rp = os.path.join(ROOT, "work", "replace_ps3")       # PS3 menu pictures with the English logo (DECISIONS 15)
    for d, _, fs in os.walk(rp):
        for fn in fs:
            dst = os.path.join(out, os.path.relpath(os.path.join(d, fn), rp)); os.remove(dst)
            shutil.copyfile(os.path.join(d, fn), dst)
    repl = {} if os.environ.get("NO_PICS") else load_replace()
    if repl:
        for fn in ("data.dat", "fileset.dat", "pack.idx"):
            p = os.path.join(out, *PACK.split("/"), fn); os.remove(p)
            shutil.copyfile(os.path.join(ROOT, "tests", "base", *PACK.split("/"), fn), p)
        pk = lambda fn: os.path.join(out, *PACK.split("/"), fn)
        done = patch_data(pk("data.dat"), pk("pack.idx"), repl)
        if not os.environ.get("NO_FILESET"): done |= patch_fileset(pk("fileset.dat"), pk("pack.idx"), repl)
        missing = set(repl) - done; assert os.environ.get("NO_FILESET") or not missing, f"not found: {missing}"
    print(f"{out}: done ({len(repl)} pictures/files replaced)")

if __name__ == "__main__":
    main()
