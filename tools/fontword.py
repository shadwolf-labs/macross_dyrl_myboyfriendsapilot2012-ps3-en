"""Whole-word glyphs: a word too wide for its box is drawn, slightly narrower, as ONE extra picture in the game
font (font_j24x24), stored under a Japanese character the game never uses. The program text then holds that one
character (3 bytes) instead of the word. Made from the game's own letters (same look), gaps tightened by 1 px,
then squeezed sideways to the target width.
usage: python -X utf8 tools/fontword.py     -> work/replace/data/font/font_j24x24/{font_j24x24.abf, font_j24x24_0.dds}
                                               + preview work/pics/_preview/fontword.png
Import: from fontword import WORDS   ({English word: stand-in character}; tools/subpatch.py swaps them in)
Stand-in characters: never in any game text (scan of every .lua/.gop/.lct/.csv/.txt/.tbl/.sfo/.trp and the
program, 2026-12-13). Atlas: the font picture is used only down to y=1181; the new pictures go below y=1200."""
import io, os, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "work", "bundles", "data", "298b6000", "data", "font", "font_j24x24")
GP = "data/font/font_j24x24/"
OUT = os.path.join(ROOT, "work", "replace", *GP.split("/"))
# word -> (stand-in character, advance in font units). 宇宙 stage name: "Stars" (49) shows whole (t16); "Space" is 58.
WORD_SPEC = {"Space": ("亅", 49)}
WORDS = {w: c for w, (c, _) in WORD_SPEC.items()}
ATLAS_Y = 1200

def glyphs(abf):
    i = abf.index(b"BFNTCBLK"); size, = struct.unpack(">I", abf[i + 8:i + 12]); g = {}
    for k in range(i + 16, i + 16 + size - 15, 32):
        e = struct.unpack(">IHHHHhhh", abf[k:k + 18]); g[chr(e[0])] = (k,) + e[1:]
    return g

def word_alpha(atlas, g, word, adv):
    """-> (alpha array h x w, yoff, xoff): the word from the font's letters, made adv-wide (pen to pen)."""
    top = min(g[c][6] for c in word); bot = max(g[c][6] + g[c][4] for c in word)
    pen = 0; parts = []
    for n, c in enumerate(word):
        _, x, y, w, h, xo, yo, xa = g[c]
        parts.append((pen + xo - (n if n else 0), yo - top, atlas[y:y + h, x:x + w, 3].astype(float)))
        pen += xa
    full = pen - (len(word) - 1)                     # gaps tightened by 1 px each
    width = max(px + a.shape[1] for px, _, a in parts)
    canvas = np.zeros((bot - top, width))
    for px, py, a in parts:
        sl = canvas[py:py + a.shape[0], px:px + a.shape[1]]; np.maximum(sl, a, out=sl)
    k = adv / full                                    # sideways squeeze (pen-to-pen width -> adv)
    nw = max(1, round(width * k))
    big = Image.fromarray(canvas.astype(np.uint8)).resize((width * 8, (bot - top) * 8), Image.BILINEAR)
    out = np.array(big.resize((nw, bot - top), Image.BOX)).astype(float)   # area average: no ringing
    return out.astype(np.uint8), top, k

def dxt5_blocks(rgba):
    """DXT5 bytes for a white RGBA array (sides multiples of 4): colour white, alpha with the 8-level mode
    (end points = the block's min/max, nearest level per pixel), blocks row by row."""
    out = bytearray(); h, w = rgba.shape[:2]
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            a = rgba[by:by + 4, bx:bx + 4, 3].astype(int).flatten()
            a0, a1 = int(a.max()), int(a.min())
            if a0 == a1: idx = [0] * 16
            else:
                lv = [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
                idx = [min(range(8), key=lambda j: abs(lv[j] - v)) for v in a]
            bits = sum(i << (3 * n) for n, i in enumerate(idx))
            out += bytes([a0, a1]) + bits.to_bytes(6, "little") + struct.pack("<HHI", 0xFFFF, 0xFFFF, 0)
    return bytes(out)

def main():
    global np, Image
    import numpy as np
    from PIL import Image
    abf = bytearray(open(os.path.join(SRC, "font_j24x24.abf"), "rb").read())
    dds = bytearray(open(os.path.join(SRC, "font_j24x24_0.dds"), "rb").read())
    assert dds[84:88] == b"DXT5" and struct.unpack("<II", dds[12:20]) == (2048, 2048)
    atlas = np.array(Image.open(io.BytesIO(bytes(dds))).convert("RGBA"))
    assert atlas[ATLAS_Y - 8:, :, 3].max() == 0, "atlas area not free"
    g = glyphs(abf); x0 = 0; previews = []
    for word, (ch, adv) in WORD_SPEC.items():
        a, top, k = word_alpha(atlas, g, word, adv)
        h, w = a.shape; pad = 4
        bw, bh = -(-(w + pad) // 4) * 4, -(-(h + pad) // 4) * 4
        tile = np.zeros((bh, bw, 4), np.uint8); tile[:, :, :3] = 255   # white, letter shape in alpha (as the font)
        tile[2:2 + h, 2:2 + w, 3] = a
        blocks = dxt5_blocks(tile)
        for by in range(bh // 4):                       # write the 4x4 blocks into the atlas data
            row = (ATLAS_Y // 4 + by) * 512 + x0 // 4
            dds[128 + row * 16:128 + (row + bw // 4) * 16] = blocks[by * (bw // 4) * 16:(by + 1) * (bw // 4) * 16]
        k_off = g[ch][0]
        struct.pack_into(">HHHHhhh", abf, k_off + 4, x0 + 2, ATLAS_Y + 2, w, h, 0, top, adv)
        print(f"{word}: {ch} (U+{ord(ch):04X}) {w}x{h} px at ({x0 + 2},{ATLAS_Y + 2}), advance {adv} (squeeze {k:.2f})")
        previews.append((word, ch))
        x0 += bw
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "font_j24x24.abf"), "wb").write(abf)
    open(os.path.join(OUT, "font_j24x24_0.dds"), "wb").write(dds)
    # preview: old letters vs new glyph, drawn with the font's metrics, zoomed
    new = np.array(Image.open(io.BytesIO(bytes(dds))).convert("RGBA")); g2 = glyphs(abf)
    def draw(text, src, gg):
        im = np.zeros((26, 80)); pen = 2
        for c in text:
            _, x, y, w, h, xo, yo, xa = gg[c]
            sl = im[yo:yo + h, pen + xo:pen + xo + w]; np.maximum(sl, src[y:y + h, x:x + w, 3], out=sl); pen += xa
        return im
    rows = [draw("Space", atlas, g), draw("Stars", atlas, g)] + [draw(ch, new, g2) for _, ch in previews]
    img = Image.fromarray(np.vstack(rows).astype(np.uint8)).resize((80 * 8, 26 * 8 * len(rows)), Image.NEAREST)
    p = os.path.join(ROOT, "work", "pics", "_preview", "fontword.png"); os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p); print("preview:", p, "(rows: Space as is 58, Stars 49, new Space)")

if __name__ == "__main__":
    main()
