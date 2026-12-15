"""Release: make the xdelta (VCDIFF) patch from the original image to the release disc (tools/discbuild.py
--game-only: the film part stays exactly as on the original, CLAUDE.md), check that no film file changed, check the
patch by applying it to the original window by window, and write work/release/ (patch + README.txt with checksums).
Method and patch writer (tools/vcdiff.py) copied from Megazone 23 PS3. Read in 1 MiB windows (never whole in RAM).

  python -X utf8 tools/release.py VERSION --disc tests/DYRL_game_t26.iso
"""
import hashlib, os, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "ps3"))
import vcdiff
from iso_extract import files

NAME = "Macross DYRL Hybrid Pack - My Boyfriend's a Pilot 2012"
PNAME = "Macross.DYRL.Hybrid.Pack.Game.English.%s.xdelta"
ORIGINAL = os.path.join(ROOT, "Chou Jikuu Yousai Macross - Ai Oboete Imasu ka - Hybrid Pack (Japan).iso")
HDR = b"\xd6\xc3\xc4\x00\x00"


class Sums:
    def __init__(self):
        self.n, self.crc, self.md5, self.sha1 = 0, 0, hashlib.md5(), hashlib.sha1()

    def add(self, b):
        self.n += len(b); self.crc = zlib.crc32(b, self.crc); self.md5.update(b); self.sha1.update(b)

    def __str__(self):
        return "%d bytes, CRC32 %08X, MD5 %s, SHA-1 %s" % (self.n, self.crc, self.md5.hexdigest(),
                                                            self.sha1.hexdigest())


def apply_window(win, seg):
    """one VCDIFF window (as written by vcdiff.window) applied to its source segment."""
    assert win[0] == 0x05
    p = 1; ssz, p = vcdiff.rint(win, p); spos, p = vcdiff.rint(win, p)
    enc, p = vcdiff.rint(win, p); tsz, p = vcdiff.rint(win, p); p += 1
    dl, p = vcdiff.rint(win, p); il, p = vcdiff.rint(win, p); al, p = vcdiff.rint(win, p)
    ck = int.from_bytes(win[p:p + 4], "big"); p += 4
    data = win[p:p + dl]; p += dl; ins = win[p:p + il]; p += il; ad = win[p:p + al]
    t = bytearray(); dp = ip = ap = 0
    while ip < len(ins):
        c = ins[ip]; ip += 1; sz, ip = vcdiff.rint(ins, ip)
        if c == 1: t += data[dp:dp + sz]; dp += sz
        else: a, ap = vcdiff.rint(ad, ap); t += seg[a:a + sz]
    assert len(t) == tsz and zlib.adler32(bytes(t)) == ck
    return bytes(t)


def owners(changed_windows, path):
    """files (ISO9660 list of the image at path) overlapping the changed windows."""
    with open(path, "rb") as f: fl = files(f)
    hit = set()
    for name, exts in fl.items():
        for lba, size in exts:
            a, b = lba * 2048, lba * 2048 + max(size, 1)
            if any(w * vcdiff.WIN < b and a < (w + 1) * vcdiff.WIN for w in changed_windows): hit.add(name)
    return hit


def main(argv):
    version = argv[0]; disc = os.path.join(ROOT, argv[argv.index("--disc") + 1])
    out = os.path.join(ROOT, "work", "release"); os.makedirs(out, exist_ok=True)
    size = os.path.getsize(ORIGINAL); assert size == os.path.getsize(disc)
    pname = PNAME % version; ppath = os.path.join(out, pname)
    ss, ts = Sums(), Sums(); changed = []
    with open(ORIGINAL, "rb") as fs, open(disc, "rb") as ft, open(ppath, "wb") as fp:
        fp.write(HDR)
        for i, o in enumerate(range(0, size, vcdiff.WIN)):
            s, t = fs.read(vcdiff.WIN), ft.read(vcdiff.WIN)
            ss.add(s); ts.add(t)
            if s != t: changed.append(i)
            fp.write(vcdiff.window(s, t, o))
    print("original:", ss); print("release disc:", ts)
    print("patch %s: %.1f MB, %d of %d MiB windows changed" % (pname, os.path.getsize(ppath) / 1e6, len(changed),
                                                               size // vcdiff.WIN), flush=True)
    # no film data in the patch: every changed window belongs to the game (or the file lists / free space)
    touched = owners(changed, ORIGINAL) | owners(changed, disc)
    print("files in changed windows:", sorted(touched))
    film = [n for n in touched if n.upper().startswith(("BDMV/", "AACS/", "CERTIFICATE/"))]
    assert not film, f"film files in the patch: {film}"
    # check: apply the patch to the original window by window and compare with the disc
    k = Sums()
    with open(ppath, "rb") as fp, open(ORIGINAL, "rb") as fs, open(disc, "rb") as ft:
        patch = fp.read(); assert patch[:5] == HDR; p = 5
        while p < len(patch):
            q = p + 1
            ssz, q = vcdiff.rint(patch, q); spos, q = vcdiff.rint(patch, q); enc, q = vcdiff.rint(patch, q)
            end = q + enc; fs.seek(spos); seg = fs.read(ssz)
            t = apply_window(patch[p:end], seg)
            assert t == ft.read(len(t)), "patch does not reproduce the disc at %d" % spos
            k.add(t); p = end
    assert k.md5.hexdigest() == ts.md5.hexdigest()
    print("patch applied to the original gives the release disc:", k)
    open(os.path.join(out, "README.txt"), "w", encoding="utf-8", newline="\r\n").write(
        "%s (PS3) - English translation %s by shadwolf-labs\n"
        "(original: Chou Jikuu Yousai Macross: Ai Oboete Imasu ka - Hybrid Pack, Bandai Namco 2012, game BLJS93007\n"
        " Watashi no Kare wa Pilot 2012)\n\n"
        "This patch translates the PS3 game on the disc. The film part of the disc is not changed.\n\n"
        "1. Start from this image of the disc (game part already decrypted):\n   %s\n"
        "2. Apply \"%s\" to it with Delta Patcher or another xdelta patcher.\n"
        "3. On a real PS3: delete the game's installed data (Game Data Utility, BLJS93007) before the first start,\n"
        "   otherwise the game keeps using the Japanese pictures it installed earlier.\n\n"
        "Patched image:\n  %s\n" % (NAME, version, ss, pname, k))
    print("->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
