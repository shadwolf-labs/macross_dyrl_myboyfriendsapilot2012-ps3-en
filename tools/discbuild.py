"""Make the real-PS3 test/release disc image: a copy of the original .iso with
  GAME  the translated game files from a test folder (tests/NAME, made by gamebuild.py), and
  FILM  the film unlocked (AACS removed, as work/testdisc) + our English subtitle track (work/bdsub_test2 or --subs).
Method of Megazone 23 / Macross 30 (the disc's own structure kept), plus:
- EBOOT.BIN is larger than the original: written into empty sectors after the game files (FREE_LBA; all zero on the
  original) and its entries pointed there; the old program's sectors are blanked.
- PS3_GAME/ICON0.PNG, PIC1.PNG (English logo): rewritten in their sectors if they fit, else moved like EBOOT.
- PLAYLIST/00000+00001.mpls (and BACKUP copies) grow but still fit their one sector: sizes updated.
- New files STREAM/00005.m2ts, CLIPINF/00005.clpi, BACKUP/CLIPINF/00005.clpi: data in the free sectors, new entries
  in ISO9660, Joliet and UDF (file entries in free metadata blocks, ids after the highest used).
- The AACS folder is hidden (renamed AACX in all three file lists), as in the film test image test2.
Every directory entry is changed in all three file lists (ISO9660, Joliet, UDF); UDF checksums/CRCs redone.
usage: python -X utf8 -I tools/discbuild.py NAME [--game-only] [--subs DIR] [--copied]
   -> tests/DYRL_NAME.iso   (--game-only: film untouched -> tests/DYRL_game_NAME.iso)"""
import os, shutil, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "ps3"))
from iso_extract import files
ORIG = os.path.join(ROOT, "Chou Jikuu Yousai Macross - Ai Oboete Imasu ka - Hybrid Pack (Japan).iso")
FILM = os.path.join(ROOT, "work", "testdisc")            # unlocked film folder (BDMV, CERTIFICATE)
SAME_SIZE = ["PS3_GAME/PARAM.SFO", "PS3_GAME/USRDIR/DATA/PACK/DATA.DAT", "PS3_GAME/USRDIR/DATA/PACK/FILESET.DAT",
             "PS3_GAME/USRDIR/DATA/PACK/PACK.IDX"]
EBOOT = "PS3_GAME/USRDIR/EBOOT.BIN"
RESIZED = ["PS3_GAME/ICON0.PNG", "PS3_GAME/PIC1.PNG"]   # English logo: in place if they fit their sectors, else moved
FILM_SAME = ["BDMV/STREAM/0000%d.M2TS" % i for i in range(5)]
FILM_GROW = ["BDMV/PLAYLIST/00000.MPLS", "BDMV/PLAYLIST/00001.MPLS",
             "BDMV/BACKUP/PLAYLIST/00000.MPLS", "BDMV/BACKUP/PLAYLIST/00001.MPLS"]
FILM_NEW = ["BDMV/STREAM/00005.M2TS", "BDMV/CLIPINF/00005.CLPI", "BDMV/BACKUP/CLIPINF/00005.CLPI"]
FREE_LBA, FREE_END = 553920, 1624512      # zero sectors on the original (checked 553913..1624511)
P, M = 416, 448                           # UDF: physical partition start, metadata partition data start
META_FREE = list(range(196, 224))         # unused metadata blocks
LVID = 96
NEW_UID = 177                             # highest file-entry id on the original: 176

def crc_itu(data):
    crc = 0
    for b in data:
        crc ^= b << 8
        for _ in range(8): crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc

def retag(d, at=0, loc=None):
    """Redo a UDF descriptor tag (CRC over crc_len bytes after the tag, checksum, optional new tag location)."""
    if loc is not None: struct.pack_into("<I", d, at + 12, loc)
    n = struct.unpack_from("<H", d, at + 10)[0]
    struct.pack_into("<H", d, at + 8, crc_itu(bytes(d[at + 16:at + 16 + n])))
    d[at + 4] = sum(d[at + k] for k in range(16) if k != 4) & 0xFF

class Img:
    def __init__(s, f): s.f = f
    def rd(s, lba, n=1): s.f.seek(lba * 2048); return bytearray(s.f.read(n * 2048))
    def wr(s, lba, d): s.f.seek(lba * 2048); s.f.write(d)

# ---------------------------------------------------------------- ISO9660 / Joliet
def iso_dirs(img, joliet):
    """{PATH: (lba, size)} of every directory, upper-case paths without ;1."""
    vd = img.rd(17 if joliet else 16); out = {}
    def walk(lba, size, path):
        out[path] = (lba, size); data = img.rd(lba, (size + 2047) // 2048); i = 0
        while i < size:
            L = data[i]
            if L == 0: i = (i // 2048 + 1) * 2048; continue
            r = data[i:i + L]; i += L; nl = r[32]; nm = r[33:33 + nl]
            if nm in (b"\0", b"\1") or not r[25] & 2: continue
            name = nm.decode("utf-16-be") if joliet else nm.decode("latin1")
            walk(struct.unpack_from("<I", r, 2)[0], struct.unpack_from("<I", r, 10)[0], (path + "/" + name).strip("/").upper())
    walk(struct.unpack_from("<I", vd, 156 + 2)[0], struct.unpack_from("<I", vd, 156 + 10)[0], "")
    return out

def iso_name(name, joliet, isdir=False):
    n = name if isdir else name + ";1"
    return n.encode("utf-16-be") if joliet else n.encode("latin1")

def iso_find(img, dirs, path, joliet, isdir=False):
    """-> (sector, offset in sector) of the record for PATH."""
    d, _, name = path.rpartition("/"); lba, size = dirs[d]
    nm = iso_name(name, joliet, isdir)
    for k in range((size + 2047) // 2048):
        s = img.rd(lba + k); i = 0
        while i < 2048 and s[i]:
            if s[i + 32] == len(nm) and s[i + 33:i + 33 + len(nm)].upper() == nm.upper(): return lba + k, i
            i += s[i]
    raise KeyError(path)

def iso_set(img, dirs, path, joliet, lba=None, size=None, rename=None, isdir=False):
    sec, i = iso_find(img, dirs, path, joliet, isdir); s = img.rd(sec)
    if lba is not None: s[i + 2:i + 10] = struct.pack("<I", lba) + struct.pack(">I", lba)
    if size is not None: s[i + 10:i + 18] = struct.pack("<I", size) + struct.pack(">I", size)
    if rename is not None:
        nm = iso_name(rename, joliet, isdir); assert len(nm) == s[i + 32]; s[i + 33:i + 33 + len(nm)] = nm
    img.wr(sec, s)

def iso_add(img, dirs, path, template, joliet, lba, size):
    """New file record = copy of TEMPLATE's record (same name length), appended after the last record."""
    sec, i = iso_find(img, dirs, template, joliet); s = img.rd(sec); rec = bytearray(s[i:i + s[i]])
    assert path.rpartition("/")[2] == template.rpartition("/")[2].replace("00004", "00005")
    rec[2:10] = struct.pack("<I", lba) + struct.pack(">I", lba); rec[10:18] = struct.pack("<I", size) + struct.pack(">I", size)
    tmpl_nm = bytes(rec[33:33 + rec[32]])            # keep the folder's own letter case (Joliet: lower case)
    nm = tmpl_nm.replace(*(x.encode("utf-16-be") if joliet else x.encode() for x in ("00004", "00005")))
    assert nm != tmpl_nm; rec[33:33 + len(nm)] = nm
    end = 0
    while end < 2048 and s[end]:
        other = bytes(s[end + 33:end + 33 + s[end + 32]])
        assert other in (b"\0", b"\1") or other.upper() < nm.upper(), "records must stay sorted"
        end += s[end]
    assert end + len(rec) <= 2048, f"no room in the directory sector for {path}"
    d = path.rpartition("/")[0]; dlba, dsize = dirs[d]; assert sec == dlba + (dsize + 2047) // 2048 - 1
    s[end:end + len(rec)] = rec; img.wr(sec, s)

def path_table_rename(img, joliet, old, new):
    vd = img.rd(17 if joliet else 16); size = struct.unpack_from("<I", vd, 132)[0]
    o, n = iso_name(old, joliet, True), iso_name(new, joliet, True)
    for lba, end in ((struct.unpack_from("<I", vd, 140)[0], "<"), (struct.unpack_from(">I", vd, 148)[0], ">")):
        t = img.rd(lba, (size + 2047) // 2048); i = hits = 0
        while i < size:
            ln = t[i]
            if t[i + 8:i + 8 + ln] == o and struct.unpack_from(end + "H", t, i + 6)[0] == 1:   # parent = root
                t[i + 8:i + 8 + ln] = n; hits += 1
            i += 8 + ln + (ln & 1)
        assert hits == 1, (joliet, end, hits); img.wr(lba, t)

# ---------------------------------------------------------------- UDF
def udf_fe(img, mlbn):
    s = img.rd(M + mlbn); assert struct.unpack_from("<H", s)[0] == 261, mlbn
    l_ea, l_ad = struct.unpack_from("<II", s, 168); return s, 176 + l_ea, l_ad, s[34] & 7

def udf_dir(img, mlbn):
    """-> (FE, dir data bytearray, data block (metadata lbn)) for a one-block directory."""
    fe, ad, l_ad, typ = udf_fe(img, mlbn); assert typ == 0 and l_ad == 8
    size, blk = struct.unpack_from("<II", fe, ad); assert size <= 2048
    return fe, img.rd(M + blk)[:size], blk

def udf_fids(data):
    i = 0
    while i < len(data):
        lfi, liu = data[i + 19], struct.unpack_from("<H", data, i + 36)[0]
        nm = data[i + 38 + liu:i + 38 + liu + lfi]; L = (38 + liu + lfi + 3) // 4 * 4
        name = nm[1:].decode("latin1") if nm[:1] == b"\x08" else nm[1:].decode("utf-16-be") if nm else ""
        yield i, L, name, struct.unpack_from("<I", data, i + 24)[0]
        i += L

def udf_lookup(img, path):
    """-> (parent dir FE lbn, FID offset, file FE lbn)."""
    fsd = img.rd(M + 0); cur = struct.unpack_from("<I", fsd, 404)[0]; parent = fid = None
    for part in path.split("/"):
        _, data, _ = udf_dir(img, cur)
        hit = [(i, lbn) for i, L, name, lbn in udf_fids(data) if name.upper() == part.upper()]
        assert len(hit) == 1, (path, part); parent, (fid, cur) = cur, hit[0]
    return parent, fid, cur

def udf_write_dir(img, dir_fe_lbn, data):
    fe, ad, _, _ = udf_fe(img, dir_fe_lbn); blk = struct.unpack_from("<I", fe, ad + 4)[0]
    assert len(data) <= 2048
    img.wr(M + blk, bytes(data) + bytes(2048 - len(data)))
    struct.pack_into("<Q", fe, 56, len(data)); struct.pack_into("<I", fe, ad, len(data)); retag(fe)
    img.wr(M + dir_fe_lbn, fe)

def udf_set_file(img, path, lba=None, size=None):
    _, _, lbn = udf_lookup(img, path); fe, ad, l_ad, typ = udf_fe(img, lbn); assert typ == 1 and l_ad == 16
    if size is not None:
        struct.pack_into("<Q", fe, 56, size); struct.pack_into("<Q", fe, 64, (size + 2047) // 2048)
        struct.pack_into("<I", fe, ad, size)
    if lba is not None: struct.pack_into("<I", fe, ad + 4, lba - P)
    retag(fe); img.wr(M + lbn, fe)

def udf_rename(img, path, new):
    parent, fid, _ = udf_lookup(img, path); _, data, _ = udf_dir(img, parent)
    lfi, liu = data[fid + 19], struct.unpack_from("<H", data, fid + 36)[0]
    nm = b"\x08" + new.encode("latin1"); assert len(nm) == lfi
    data[fid + 38 + liu:fid + 38 + liu + lfi] = nm; retag(data, fid); udf_write_dir(img, parent, data)

def udf_add(img, path, template, lba, size, mlbn, uid):
    """New file: FE copied from TEMPLATE's FE; FID copied from TEMPLATE's FID, appended to the directory."""
    parent, tfid, tlbn = udf_lookup(img, template)
    fe, ad, l_ad, typ = udf_fe(img, tlbn); assert typ == 1 and l_ad == 16
    assert struct.unpack_from("<H", img.rd(M + mlbn))[0] == 0 and not any(img.rd(M + mlbn)), "metadata block in use"
    struct.pack_into("<Q", fe, 56, size); struct.pack_into("<Q", fe, 64, (size + 2047) // 2048)
    struct.pack_into("<II", fe, ad, size, lba - P); struct.pack_into("<Q", fe, 160, uid)
    retag(fe, loc=mlbn); img.wr(M + mlbn, fe)
    pfe, data, dblk = udf_dir(img, parent)
    L = next(L for i, L, n, _ in udf_fids(data) if i == tfid); fid = bytearray(data[tfid:tfid + L])
    liu = struct.unpack_from("<H", fid, 36)[0]; lfi = fid[19]
    nm = b"\x08" + path.rpartition("/")[2].lower().encode("latin1"); assert len(nm) == lfi
    fid[38 + liu:38 + liu + lfi] = nm; struct.pack_into("<I", fid, 24, mlbn); struct.pack_into("<I", fid, 32, uid)
    retag(fid, loc=dblk); udf_write_dir(img, parent, data + fid)

def lvid_add_files(img, n):
    s = img.rd(LVID); assert struct.unpack_from("<H", s)[0] == 9
    npart = struct.unpack_from("<I", s, 72)[0]; o = 80 + 8 * npart
    struct.pack_into("<I", s, o + 32, struct.unpack_from("<I", s, o + 32)[0] + n); retag(s); img.wr(LVID, s)

# ---------------------------------------------------------------- build
def copy_into(img, ext, src):
    """Write the file SRC over the extents EXT (same total size), in 16 MB pieces."""
    with open(src, "rb") as inp:
        for lba, sz in ext:
            img.f.seek(lba * 2048); left = sz
            while left:
                d = inp.read(min(left, 1 << 24)); img.f.write(d); left -= len(d)
        assert not inp.read(1)

def main():
    a = sys.argv; name = a[1]; game_only = "--game-only" in a
    subs = a[a.index("--subs") + 1] if "--subs" in a else os.path.join(ROOT, "work", "bdsub_test2")
    src = os.path.join(ROOT, "tests", name)
    out = os.path.join(ROOT, "tests", f"DYRL_game_{name}.iso" if game_only else f"DYRL_{name}.iso")
    local = lambda p: (os.path.join(src, *p.split("/")[:2], *p.lower().split("/")[2:]) if "/USRDIR/" in p
                       else os.path.join(src, *p.split("/")))
    film = lambda p: (os.path.join(subs, *p.split("/")[:-1], p.split("/")[-1].lower())
                      if p in FILM_GROW + FILM_NEW else os.path.join(FILM, *p.split("/")[:-1], p.split("/")[-1].lower()))
    assert os.path.isdir(src), src; assert not os.path.exists(out), f"{out} exists"
    if "--copied" in a: assert os.path.getsize(out + ".part") == os.path.getsize(ORIG)   # copy of ORIG already made
    else: print("copying the original image ..."); shutil.copyfile(ORIG, out + ".part")
    with open(out + ".part", "r+b") as f:
        img = Img(f); table = files(f); idirs, jdirs = iso_dirs(img, False), iso_dirs(img, True)
        nxt = FREE_LBA
        def put_free(data):
            nonlocal nxt
            n = (len(data) + 2047) // 2048; assert nxt + n <= FREE_END
            assert not any(img.rd(nxt, n)), "target sectors not empty"
            img.wr(nxt, data + bytes(n * 2048 - len(data))); lba = nxt; nxt += n; return lba
        # GAME
        for p in SAME_SIZE:
            ext = table[p]; assert os.path.getsize(local(p)) == sum(s for _, s in ext), p
            copy_into(img, ext, local(p)); print("  game, in place:", p)
        data = open(local(EBOOT), "rb").read(); (old_lba, old_size), = table[EBOOT]
        lba = put_free(data)
        for j, dirs in ((False, idirs), (True, jdirs)): iso_set(img, dirs, EBOOT, j, lba, len(data))
        udf_set_file(img, EBOOT, lba, len(data))
        img.wr(old_lba, bytes(((old_size + 2047) // 2048) * 2048))
        print(f"  game, moved: {EBOOT} -> sector {lba} ({len(data):,} bytes)")
        for p in RESIZED:
            data = open(local(p), "rb").read(); (old_lba, old_size), = table[p]; n_old = (old_size + 2047) // 2048
            if len(data) <= n_old * 2048:
                img.wr(old_lba, data + bytes(n_old * 2048 - len(data))); lba = old_lba; how = "in place"
            else:
                lba = put_free(data); img.wr(old_lba, bytes(n_old * 2048)); how = "moved"
            for j, dirs in ((False, idirs), (True, jdirs)): iso_set(img, dirs, p, j, lba, len(data))
            udf_set_file(img, p, lba, len(data))
            print(f"  game, {how}: {p} -> sector {lba} ({old_size:,} -> {len(data):,} bytes)")
        if not game_only:
            # FILM: unlocked streams in place
            for p in FILM_SAME:
                ext = table[p]; assert os.path.getsize(film(p)) == sum(s for _, s in ext), p
                print("  film, unlocked in place:", p, flush=True); copy_into(img, ext, film(p))
            for p in FILM_GROW:                    # larger playlists: still one sector
                d = open(film(p), "rb").read(); (lba, sz), = table[p]; assert len(d) <= 2048
                img.wr(lba, d + bytes(2048 - len(d)))
                for j, dirs in ((False, idirs), (True, jdirs)): iso_set(img, dirs, p, j, size=len(d))
                udf_set_file(img, p, size=len(d)); print(f"  film, playlist: {p} {sz} -> {len(d)} bytes")
            for k, p in enumerate(FILM_NEW):
                d = open(film(p), "rb").read(); lba = put_free(d)
                tmpl = p.replace("00005", "00004")
                for j, dirs in ((False, idirs), (True, jdirs)): iso_add(img, dirs, p, tmpl, j, lba, len(d))
                udf_add(img, p, tmpl, lba, len(d), META_FREE[k], NEW_UID + k)
                print(f"  film, new: {p} at sector {lba} ({len(d):,} bytes)")
            lvid_add_files(img, len(FILM_NEW))
            for j, dirs in ((False, idirs), (True, jdirs)): iso_set(img, dirs, "AACS", j, rename="AACX", isdir=True)
            for j in (False, True): path_table_rename(img, j, "AACS", "AACX")
            udf_rename(img, "AACS", "AACX"); print("  film, AACS folder hidden (AACX)")
        # CHECK: every changed file read back through the ISO9660 list equals its source
        t2 = files(f)
        want = {p: local(p) for p in SAME_SIZE + [EBOOT] + RESIZED}
        if not game_only: want.update({p: film(p) for p in FILM_GROW + FILM_NEW})
        for p, lp in want.items():
            with open(lp, "rb") as g:
                for l, s in t2[p]:
                    f.seek(l * 2048)
                    while s: d = f.read(min(s, 1 << 24)); assert d and d == g.read(len(d)), p; s -= len(d)
                assert not g.read(1), p
        if not game_only:
            assert not any(k.startswith("AACS/") for k in t2) and any(k.startswith("AACX/") for k in t2)
            for p in FILM_SAME:                    # first and last MB of each stream
                (l0, _), (l1, s1) = t2[p][0], t2[p][-1]; lp = film(p); n = os.path.getsize(lp); k = min(1 << 20, s1)
                f.seek(l0 * 2048); x = f.read(k); f.seek(l1 * 2048 + s1 - k); y = f.read(k)
                with open(lp, "rb") as g: a0 = g.read(k); g.seek(n - k); y0 = g.read(k)
                assert x == a0 and y == y0, p
        print("  read-back check ok")
    os.replace(out + ".part", out); print("ok:", out)

if __name__ == "__main__":
    main()
