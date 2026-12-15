"""English pictures: draws replacement pictures into work/replace/<game path> (tools/gamebuild.py puts them in).
usage: python -X utf8 tools/pics.py [name ...]      (needs Pillow, numpy; no names = all)
Sources: work/bundles (bundle members as extracted). Previews (original above, new below): work/pics/_preview.
Helpers (preview .. text_layer) copied from Macross 30's tools/pics.py."""
import io, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "work", "replace"); FONTS = "C:/Windows/Fonts/"
BUNDLES = os.path.join(ROOT, "work", "bundles")

def source(gp):
    for pack in sorted(os.listdir(BUNDLES)):
        for b in sorted(os.listdir(os.path.join(BUNDLES, pack))):
            p = os.path.join(BUNDLES, pack, b, *gp.split("/"))
            if os.path.exists(p): return open(p, "rb").read()
    p = os.path.join(ROOT, "work", "data", *gp.split("/"))     # named files in data.dat (data/loading ...)
    if os.path.exists(p): return open(p, "rb").read()
    raise KeyError(gp)

def load(gp):
    d = source(gp)
    if d[84:88] in (b"DXT1", b"DXT3", b"DXT5"): return Image.open(io.BytesIO(d)).convert("RGBA"), d
    h, w = struct.unpack("<II", d[12:20])
    a = np.frombuffer(d[128:128 + w * h * 4], np.uint8).reshape(h, w, 4)[:, :, [2, 1, 0, 3]]
    return Image.fromarray(a.copy(), "RGBA"), d

def save(img, orig, gp):
    """Write img in the original's format (same size, format, mipmap count) to work/replace/<gp>."""
    h, w = struct.unpack("<II", orig[12:20]); assert img.size == (w, h)
    mips = max(1, struct.unpack("<I", orig[28:32])[0]); im = img.convert("RGBA"); out = [orig[:128]]
    fmt = orig[84:88].decode() if orig[84:88] in (b"DXT1", b"DXT3", b"DXT5") else None
    old = np.array(Image.open(io.BytesIO(orig)).convert("RGBA")) if fmt else None
    oim = Image.fromarray(old, "RGBA") if fmt else None; pos = 128
    for lvl in range(mips):
        if fmt:
            b = io.BytesIO(); im.save(b, "DDS", pixel_format=fmt); enc = bytearray(b.getvalue()[128:])
            if fmt == "DXT5" and im.width % 4 == 0 and im.height % 4 == 0:
                enc = alpha_blocks(enc, np.array(im)[:, :, 3])     # exact alpha (Pillow's leaves 1-9 in clear areas)
            # blocks we did not change keep the original bytes (no extra loss, smaller packs); smaller levels:
            # where the original's top level shrunk the same way gives the same block, the original level is kept
            bs = 8 if fmt == "DXT1" else 16; lw, lh = im.size
            if lw % 4 == 0 and lh % 4 == 0:
                cur = np.array(im); ref = old if lvl == 0 else np.array(oim); bw = lw // 4
                same = (ref == cur).reshape(lh // 4, 4, bw, 4, 4).all(axis=(1, 3, 4))
                if lvl == 0:   # changed blocks of the top level: careful colour encoding
                    changed = np.nonzero(~same.ravel())[0]
                    opaque = cur[:, :, 3].reshape(lh // 4, 4, bw, 4).transpose(0, 2, 1, 3).reshape(-1, 16).min(1) > 0
                    enc = color_blocks(enc, cur, [i for i in changed if fmt == "DXT5" or opaque[i]], bs)
                for by, bx in zip(*np.nonzero(same)):
                    k = (by * bw + bx) * bs; enc[k:k + bs] = orig[pos + k:pos + k + bs]
            pos += len(enc)
            out.append(bytes(enc))
            oim = oim.resize((max(1, oim.width // 2), max(1, oim.height // 2)), Image.LANCZOS)
        else:
            a = np.array(im)
            if lvl == 0:   # pixels we drew: colours rounded to steps of 8 (compresses better; Macross 30's way)
                o = np.frombuffer(orig[128:128 + w * h * 4], np.uint8).reshape(h, w, 4)[:, :, [2, 1, 0, 3]]
                ch = (a != o).any(-1); q = (a // 8 * 8 + 4).astype(np.uint8); q[a == 255] = 255; q[a == 0] = 0
                q[a[:, :, 3] == 0] = 0; a[ch] = q[ch]
            out.append(a[:, :, [2, 1, 0, 3]].tobytes())
        im = im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS)
    data = b"".join(out); assert len(data) == len(orig), (gp, len(data), len(orig))
    p = os.path.join(OUT, *gp.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(data); return p

def color_blocks(enc, rgba, blocks_idx, bs):
    """Re-encode the colour half of the listed DXT blocks (row-major indexes) with a search over end-point
    pairs taken from the block's own colours (and their extremes): much cleaner text edges than Pillow's quick
    encoder. 4-colour mode only (no 1-bit transparency used by these pictures' changed blocks)."""
    h, w = rgba.shape[:2]; bw = w // 4
    out = bytearray(enc)
    def c565(c): return ((int(c[0]) * 31 + 127) // 255 << 11) | ((int(c[1]) * 63 + 127) // 255 << 5) | ((int(c[2]) * 31 + 127) // 255)
    def rgb(v): return np.array([((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31], np.float32)
    for bi in blocks_idx:
        by, bx = divmod(int(bi), bw)
        px = rgba[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4, :3].reshape(16, 3).astype(np.float32)
        u = np.unique(np.array([c565(c) for c in px]))
        cand = list(u)
        if len(cand) > 12:   # too many: the extremes along the main axis plus a spread
            mean = px.mean(0); ax = np.linalg.svd(px - mean)[2][0]; proj = (px - mean) @ ax
            order = np.argsort(proj); cand = list({c565(px[i]) for i in order[[0, 1, 2, 7, 8, 13, 14, 15]]})
        best = None
        cols = {v: rgb(v) for v in cand}
        for i, a in enumerate(cand):
            for b in cand[i:]:
                c0, c1 = (a, b) if a > b else (b, a)
                if c0 == c1:
                    pal = np.stack([cols[c0]] * 4); 
                else:
                    A, B = cols[c0], cols[c1]; pal = np.stack([A, B, (2 * A + B) / 3, (A + 2 * B) / 3])
                d = ((px[:, None, :] - pal[None]) ** 2).sum(-1); idx = d.argmin(1); err = d.min(1).sum()
                if best is None or err < best[0]: best = (err, c0, c1, idx)
        _, c0, c1, idx = best
        if c0 == c1: idx = np.zeros(16, int)
        bits = 0
        for n, i in enumerate(idx): bits |= int(i) << (2 * n)
        k = (by * bw + bx) * bs + (8 if bs == 16 else 0)
        out[k:k + 8] = struct.pack("<HHI", c0, c1, bits)
    return out

def alpha_blocks(enc, alpha):
    """Replace the alpha half of every DXT5 block: 0 and 255 exact (6-level mode with them when the block has
    both 0/255 and other values, else 8 levels between its min and max), nearest level per pixel."""
    h, w = alpha.shape; k = 0
    blocks = alpha.reshape(h // 4, 4, w // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16).astype(np.int32)
    out = bytearray(enc)
    for a in blocks:
        lo, hi = int(a.min()), int(a.max())
        if lo == hi:
            data = bytes([hi, lo]) + bytes(6)
        else:
            mid = a[(a > 0) & (a < 255)]
            if (lo == 0 or hi == 255) and len(mid):
                m0, m1 = int(mid.min()), int(mid.max())
                if m0 == m1: m1 = min(254, m0 + 1); m0 = max(1, m1 - 1)
                lv = [m0, m1] + [((5 - i) * m0 + i * m1) // 5 for i in range(1, 5)] + [0, 255]
                e = (m0, m1)
            else:
                lv = [hi, lo] + [((7 - i) * hi + i * lo) // 7 for i in range(1, 7)]
                e = (hi, lo)
            lv = np.array(lv); idx = np.abs(a[:, None] - lv[None, :]).argmin(1)
            bits = 0
            for n, i in enumerate(idx): bits |= int(i) << (3 * n)
            data = bytes(e) + bits.to_bytes(6, "little")
        out[k:k + 8] = data; k += 16
    return out

def preview(name, before, after, zoom=1, crops=None):
    """work/pics/_preview/<name>.png: original over new on a dark background (crops: [(x, y, w, h)])."""
    pairs = [(before, after)] if not crops else [(before.crop((x, y, x + w, y + h)), after.crop((x, y, x + w, y + h)))
                                                    for x, y, w, h in crops]
    tiles = []
    for b, a in pairs:
        for im in (b, a):
            bg = Image.new("RGBA", im.size, (36, 38, 48, 255)); bg.alpha_composite(im.convert("RGBA"))
            tiles.append(bg.resize((im.width * zoom, im.height * zoom), Image.NEAREST))
    W = max(t.width for t in tiles); H = sum(t.height + 6 for t in tiles)
    sheet = Image.new("RGBA", (W, H), (90, 90, 90, 255)); y = 0
    for t in tiles: sheet.paste(t, (0, y)); y += t.height + 6
    p = os.path.join(ROOT, "work", "pics", "_preview", name + ".png"); os.makedirs(os.path.dirname(p), exist_ok=True)
    sheet.save(p); return p

# ---------------------------------------------------------------- erasing
def clear(img, box, colour=None):
    """Make a box (x, y, w, h) transparent (keeps the colour of the picture's transparent pixels)."""
    a = np.array(img); x, y, w, h = box
    if colour is None:
        t = a[a[:, :, 3] == 0]; colour = tuple(t[0][:3]) + (0,) if len(t) else (0, 0, 0, 0)
    a[y:y + h, x:x + w] = colour; img.paste(Image.fromarray(a, "RGBA")); return img

def fill_rows(img, box, sx):
    """Fill a box row by row with the pixel of column sx (for horizontal bars/plates without text there)."""
    a = np.array(img); x, y, w, h = box
    a[y:y + h, x:x + w] = a[y:y + h, sx:sx + 1]; img.paste(Image.fromarray(a, "RGBA")); return img

def fill_cols(img, box, sy):
    """Fill a box column by column with the pixel of row sy."""
    a = np.array(img); x, y, w, h = box
    a[y:y + h, x:x + w] = a[sy:sy + 1, x:x + w]; img.paste(Image.fromarray(a, "RGBA")); return img

def copy_box(img, src_xy, box):
    """Copy a clean piece of the picture (same size as box) from src_xy over box."""
    x, y, w, h = box; sx, sy = src_xy
    img.paste(img.crop((sx, sy, sx + w, sy + h)), (x, y)); return img

# ---------------------------------------------------------------- text
def font(name, size, var=None):
    f = ImageFont.truetype(FONTS + name, size)
    if var: f.set_variation_by_name(var)
    return f

def mask(text, fname, size, var=None, ss=4, track=0, shear=0.0):
    """Anti-aliased text mask (L), cropped to the ink, drawn at ss x size and scaled down (track = extra
    letter spacing in final pixels, shear = italic slant)."""
    f = font(fname, size * ss, var); dr = ImageDraw.Draw(Image.new("L", (1, 1)))
    W = int(sum(dr.textlength(c, font=f) for c in text) + abs(track) * ss * len(text) + size * ss * 2)
    im = Image.new("L", (W, size * ss * 3), 0); d = ImageDraw.Draw(im); x = size * ss // 2
    for c in text:
        d.text((x, size * ss), c, font=f, fill=255); x += d.textlength(c, font=f) + track * ss
    if shear:
        im = im.transform(im.size, Image.AFFINE, (1, shear, -shear * im.height / 2, 0, 1, 0), Image.BICUBIC)
    im = im.crop(im.getbbox())
    return im.resize((max(1, round(im.width / ss)), max(1, round(im.height / ss))), Image.LANCZOS)

def fit(text, fname, h, maxw, var=None, ss=4, track=0, shear=0.0, minsq=0.55, ref="H"):
    """Text mask whose capital height is h (measured on ref) and width at most maxw: narrowed horizontally
    first (down to minsq), then made smaller."""
    while True:
        r = mask(ref, fname, 100, var, ss=1); size = max(4, round(100 * h / r.height))
        m = mask(text, fname, size, var, ss, track, shear)
        if m.width <= maxw: return m
        if maxw / m.width >= minsq or h <= 5:
            return m.resize((maxw, m.height), Image.LANCZOS)
        h -= 0.5

def style(m, fill, outline=(), glow=(), pad=8):
    """RGBA layer from a text mask. fill: RGBA colour, or (top, bottom) colours for a vertical gradient, or an
    (H, 4) array of colours per row of the mask. outline: [(radius, colour)] solid rings (outermost first);
    glow: [(blur radius, colour, strength, grow)] soft halos (drawn first)."""
    from PIL import ImageFilter
    W, H = m.width + 2 * pad, m.height + 2 * pad
    M = Image.new("L", (W, H), 0); M.paste(m, (pad, pad))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    def solid(mm, col):
        lay = Image.new("RGBA", (W, H), tuple(col[:3]) + (0,))
        a = (np.array(mm, np.float32) * (col[3] / 255.0)).clip(0, 255).astype(np.uint8)
        lay.putalpha(Image.fromarray(a)); return lay
    for r, col, k, grow in glow:
        g = M.filter(ImageFilter.MaxFilter(2 * grow + 1)) if grow else M
        g = g.filter(ImageFilter.GaussianBlur(r)); g = Image.fromarray((np.array(g, np.float32) * k).clip(0, 255).astype(np.uint8))
        out.alpha_composite(solid(g, col))
    for r, col in outline:
        out.alpha_composite(solid(M.filter(ImageFilter.MaxFilter(2 * r + 1)), col))
    if isinstance(fill, np.ndarray) or (isinstance(fill[0], (tuple, list))):
        if isinstance(fill, np.ndarray): rows = fill.astype(np.float32)
        else:
            t = np.linspace(0, 1, m.height)[:, None]; rows = np.array(fill[0], np.float32) * (1 - t) + np.array(fill[1], np.float32) * t
        if len(rows) != m.height:
            rows = rows[np.clip(np.round(np.linspace(0, len(rows) - 1, m.height)).astype(int), 0, len(rows) - 1)]
        col = np.zeros((H, W, 4), np.float32); col[:] = rows[0]; col[pad:pad + m.height] = rows[:, None, :]; col[pad + m.height:] = rows[-1]
        col[:, :, 3] *= np.array(M, np.float32) / 255
        lay = Image.fromarray(col.clip(0, 255).astype(np.uint8), "RGBA")
    else:
        lay = solid(M, fill)
    out.alpha_composite(lay)
    a = np.array(out); a[a[:, :, 3] < 4] = 0; out = Image.fromarray(a, "RGBA")   # no faint haze far from the text
    return out, pad

def paint(img, m, box, rgba, align="c"):
    """Flat text on a plate: each pixel moves from the plate toward rgba (colour and opacity) by the mask
    coverage, so the text has exactly the original text's opacity whatever the plate is."""
    x, y, w, h = box; px = x + (w - m.width) // 2 if align == "c" else x; py = y + (h - m.height) // 2
    a = np.array(img).astype(np.float32)
    c = np.zeros(a.shape[:2], np.float32); c[py:py + m.height, px:px + m.width] = np.array(m, np.float32) / 255
    c = c[:, :, None]; a = a * (1 - c) + np.array(rgba, np.float32) * c
    img.paste(Image.fromarray(a.round().clip(0, 255).astype(np.uint8), "RGBA")); return img

def fill_lerp(img, box):
    """Fill a box on a plate row by row, blending from the column left of it to the column right of it."""
    a = np.array(img).astype(np.float32); x, y, w, h = box
    L, R = a[y:y + h, x - 1], a[y:y + h, x + w]; t = (np.arange(w, dtype=np.float32) + 1) / (w + 1)
    a[y:y + h, x:x + w] = L[:, None] * (1 - t[None, :, None]) + R[:, None] * t[None, :, None]
    img.paste(Image.fromarray(a.round().astype(np.uint8), "RGBA")); return img

def put(img, layer, box, align="c", valign="c", clip=None, dx=0, dy=0):
    """Composite a styled layer (from style) centred (or l/r aligned) on box's ink area, clipped to clip
    (default: the box grown by the layer's padding but kept inside the picture)."""
    lay, pad = layer; x, y, w, h = box
    iw, ih = lay.width - 2 * pad, lay.height - 2 * pad
    px = x + (w - iw) // 2 if align == "c" else (x if align == "l" else x + w - iw)
    py = y + (h - ih) // 2 if valign == "c" else (y if valign == "t" else y + h - ih)
    px += dx - pad; py += dy - pad
    cx, cy, cw, ch = clip or (x - pad, y - pad, w + 2 * pad, h + 2 * pad)
    cx0, cy0 = max(0, cx), max(0, cy); cx1, cy1 = min(img.width, cx + cw), min(img.height, cy + ch)
    tmp = Image.new("RGBA", img.size, (0, 0, 0, 0)); tmp.paste(lay, (px, py))
    region = (cx0, cy0, cx1, cy1)
    base = img.crop(region); base.alpha_composite(tmp.crop(region)); img.paste(base, region[:2]); return img

def scan_heading(img, m, box, align="l", shadow=(4, 4), top=0.78, scan=(3, 1, 0.8), sh_alpha=80):
    """The menus' big silver headings: white text whose opacity rises toward the bottom, every 3rd picture row
    dimmer (scan lines), with a flat white shadow (opacity sh_alpha) offset down-right and a faint blur."""
    from PIL import ImageFilter
    x, y, w, h = box; iw, ih = m.width, m.height
    px = x + (w - iw - shadow[0]) // 2 if align == "c" else x; py = y + (h - ih - shadow[1]) // 2
    H, W = img.height, img.width
    M = np.zeros((H, W), np.float32); M[py:py + ih, px:px + iw] = np.array(m, np.float32) / 255
    S = np.roll(np.roll(M, shadow[1], 0), shadow[0], 1)
    soft = np.array(Image.fromarray((S * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5)), np.float32) / 255
    rows = np.arange(H)[:, None]; sl = np.where(rows % scan[0] == scan[1], scan[2], 1.0)
    prof = np.clip(top + (1 - top) * (rows - py) / max(1, ih), top, 1.0)
    a_text = M * prof * sl; a_sh = np.maximum(S * sh_alpha / 255 * sl, soft * 0.25)
    a = a_text + a_sh * (1 - a_text)
    out = np.array(img).astype(np.float32); old = out[:, :, 3] / 255
    na = a + old * (1 - a); keep = na > 0
    for c in range(3):
        out[:, :, c] = np.where(keep, (255 * a + out[:, :, c] * old * (1 - a)) / np.maximum(na, 1e-6), out[:, :, c])
    out[:, :, 3] = na * 255
    img.paste(Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA")); return img

def text_layer(size, lines, font, fill=(255, 255, 255, 255), centre=True):
    """lines: [(y_top, text)]; returns an RGBA layer with white anti-aliased text."""
    im = Image.new("RGBA", size, (255, 255, 255, 0)); dr = ImageDraw.Draw(im)
    for y, t in lines:
        w = dr.textlength(t, font=font)
        dr.text(((size[0] - w) / 2 if centre else 0, y), t, font=font, fill=fill)
    return im

def text_at(img, xy_cap_top, text, fname, size, colour, ss=4):
    """Draw text so that its capital letters' top-left is at xy (anti-aliased: drawn at ss x, scaled down)."""
    f = ImageFont.truetype(FONTS + fname, size * ss); d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    cap_top = d0.textbbox((0, 0), "H", font=f)[1]; left = d0.textbbox((0, 0), text, font=f)[0]
    W = int(d0.textlength(text, font=f)) + size * ss; H = size * ss * 2
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).text((-left, -cap_top), text, font=f, fill=255)
    m = m.resize((W // ss, H // ss), Image.LANCZOS)
    layer = Image.new("RGBA", m.size, colour + (0,)); layer.putalpha(m)
    img.alpha_composite(layer, xy_cap_top); return img

BAHN = "bahnschrift.ttf"

# ---------------------------------------------------------------- pictures
def copyright():
    """Title screen: (c)1984 ビックウエスト -> BIGWEST (its official English name); our credit after (c)2012 NBGI.
    Same grey, Arial Bold at the original's size (capitals 12 px: rows 9-20 and 28-40)."""
    gp = "data/menu/title/copyright.dds"; img, orig = load(gp); new = img.copy()
    clear(new, (102, 0, 410, 24)); grey = (198, 199, 198)
    text_at(new, (107, 9), "BIGWEST", "arialbd.ttf", 17, grey)
    text_at(new, (178, 28), "Translation by shadwolf-labs", "arialbd.ttf", 17, grey)
    print(save(new, orig, gp), preview("copyright", img, new))

def desc_dy(text, m, h):
    """put() centres the ink: move a word with descenders (g, p, y ...) down so its capitals sit where a word
    without them would (Macross 30)."""
    return max(0, round((m.height - h) / 2)) if any(c in "gjpqy" for c in text) else 0

def grow(m, r):
    """Boolean mask grown by r pixels (square)."""
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out

def inpaint(img, mask, box=None, iters=None):
    """Fill the masked pixels from their surroundings (coarse-to-fine smooth fill: each masked pixel becomes the
    average of its neighbours, repeated). For text on soft backgrounds (sky, paper, gradients)."""
    a = np.array(img).astype(np.float32)
    x0, y0, x1, y1 = box if box else (0, 0, a.shape[1], a.shape[0])
    sub = a[y0:y1, x0:x1].copy(); m = mask[y0:y1, x0:x1].copy()
    def fill(sub, m, n):
        if min(sub.shape[:2]) > 16 and m.any():     # start from a fill made at half size
            h, w = sub.shape[:2]; hs, ws = (h + 1) // 2, (w + 1) // 2
            pad = np.zeros((hs * 2, ws * 2, 4), np.float32); pad[:h, :w] = sub; pm = np.ones((hs * 2, ws * 2), bool); pm[:h, :w] = m
            known = (~pm).astype(np.float32)
            ks = known.reshape(hs, 2, ws, 2).sum((1, 3))
            small = (pad * known[:, :, None]).reshape(hs, 2, ws, 2, 4).sum((1, 3)) / np.maximum(ks, 1)[:, :, None]
            small = fill(small, ks == 0, n)
            up = np.repeat(np.repeat(small, 2, 0), 2, 1)[:h, :w]
            sub = np.where(m[:, :, None], up, sub)
        for _ in range(n):
            p = np.pad(sub, ((1, 1), (1, 1), (0, 0)), mode="edge")
            avg = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4
            sub = np.where(m[:, :, None], avg, sub)
        return sub
    a[y0:y1, x0:x1] = fill(sub, m, iters or 40)
    img.paste(Image.fromarray(a.round().clip(0, 255).astype(np.uint8), "RGBA")); return img

def hanger_guide():
    """Button-guide strip atlas, 11 rows of 576x28: button icons + pale green words (row 5: a bigger pink OK).
    Same picture as Macross 30's csound/hanger_guide (byte-identical there); the hangar copy differs in rows 2-3
    (ends with セーブ／カスタムサウンド). Method and wording from Macross 30, except 表／裏選択 = Normal/EX (this
    game's normal / EX missions) and 機体を見る = View Unit. Icons kept (moved right where the English is longer)."""
    I = lambda x, w: ("i", x, w)
    MV, BMS = "View Unit", "Back to Mission Select"
    out = []
    for gp, end23 in (("data/menu/csound/hanger_guide.dds", "Save"), ("data/menu/hangar/hanger_guide.dds", "Save/Custom Sound")):
        img, orig = load(gp); new = clear(img.copy(), (0, 0) + img.size)
        rows = [[I(31, 38), "Select", I(110, 38), "Autosave ON/OFF"],
                [I(31, 38), "Select", I(109, 16), "OK", I(169, 42), "Save/Custom Sound"],
                [I(31, 38), "Select", I(109, 38), "Normal/EX", I(218, 16), "OK", I(275, 42), end23],
                [I(31, 38), "Select", I(109, 38), "Select Mission Item", I(260, 16), "OK", I(320, 42), end23],
                [I(31, 16), MV, I(127, 16), BMS, I(275, 42), "Controls"],
                [I(26, 21), "OK", I(99, 16), MV, I(187, 16), BMS, I(334, 42), "Controls"],
                [I(31, 38), "Select", I(110, 16), MV, I(203, 16), BMS, I(349, 42), "Controls"],
                [I(31, 38), "Select", I(111, 38), "Custom Sound ON/OFF"],
                [I(31, 38), "Select", I(109, 16), "OK", I(163, 16), "Back", I(215, 16), "Listen", I(269, 16), "Reset"],
                [I(31, 46), "Choose Set List", I(180, 42), "Confirm Set List", I(322, 45), "Reset All"],
                [I(31, 38), "Select", I(109, 16), "OK", I(163, 16), "Back"]]
        GREEN, PINK = (107, 252, 140, 255), (255, 190, 189, 255)
        for r, items in enumerate(rows):
            y0 = 28 * r; x = items[0][1]; prev_end = None
            for k, it in enumerate(items):
                if isinstance(it, tuple):
                    _, ox, w = it
                    if prev_end is not None: x = prev_end + 13
                    new.paste(img.crop((ox - 2, y0, ox + w + 2, y0 + 28)), (x - 2, y0))
                    x += w; prev_end = None; icon_end = x
                else:
                    big = r == 5 and k == 1
                    h, col = (13, PINK) if big else (10, GREEN)
                    m = fit(it, BAHN, h, 300, var="Bold" if big else "SemiBold", ss=4)
                    x = icon_end + (7 if big else 6)
                    put(new, style(m, col, glow=[(1.5, col, 0.08, 1)], pad=3), (x, y0 + 8 - (1 if big else 0), m.width, h + 1),
                        align="l", dy=desc_dy(it, m, h), clip=(x - 3, y0, m.width + 6, 28))
                    x += m.width; prev_end = x
            assert x < 576, (r, x)
        out.append(save(new, orig, gp))
        preview("hanger_guide_" + gp.split("/")[2], img, new, 2, crops=[(0, 0, 576, 140), (0, 140, 576, 168)])
    return out

LABEL = ((183, 253, 189, 255), [(1.5, (8, 199, 82, 255), 0.6, 1)])   # hangar labels: pale green, green glow

def hngr_text01():
    """Hangar panel labels (pale green, green glow; Arial like the English ones there, capitals 11 px from x+5).
    Rects from hangar.ark (TXOS 47-74, tools/ark.py); each Japanese label's rect is cleared and the English drawn
    inside it, narrowed (then made smaller) to fit. Stat names as the program text (Awaken, Focus ...)."""
    gp = "data/menu/hangar/hngr_text01.dds"; img, orig = load(gp); new = img.copy()
    items = [((0, 24, 65), "SHOT DEF"), ((70, 24, 65), "MELEE DEF"), ((140, 24, 65), "SPEED"),
             ((0, 48, 60), "BOOST"), ((65, 48, 78), "BALANCER"), ((148, 48, 40), "TURN"),
             ((0, 72, 91), "RADAR"), ((95, 72, 40), "STAM."), ((137, 72, 40), "SHOOT"), ((179, 72, 40), "MELEE"),
             ((0, 96, 40), "DEF"), ((41, 96, 40), "SPEED"), ((83, 96, 40), "FOCUS"), ((125, 96, 40), "AWAKE"),
             ((69, 168, 70), "TIME LIMIT:"), ((147, 168, 42), "GOAL:"), ((196, 168, 42), "WEATHER:"),
             ((0, 192, 42), "TIME:")]
    for (x, y, w), t in items: clear(new, (x, y, w, 24))
    for (x, y, w), t in items:
        if t == "WEATHER:":   # 36 px for 8 letters: the narrow Bahnschrift reads better than squeezed Arial
            m = fit(t, BAHN, 10, w - 6, var="Bold Condensed", ss=4, minsq=0.8)
        else:
            m = fit(t, "arialbd.ttf", 10, w - 6, ss=4, minsq=0.6)
        put(new, style(m, LABEL[0], glow=LABEL[1], pad=4), (x + 5, y + 6 + (11 - m.height) // 2, w - 6, m.height),
            align="l", valign="t", clip=(x, y, w, 24))
    preview("hngr_text01", img, new, 3, crops=[(0, 0, 256, 216)])
    return save(new, orig, gp)

def hangar_subwindow_menu():
    """Small white label set (hangar.ark rects 178-201; HP/BODY/STAGE are English): 射撃防御 SHOT DEF, 制限時間：
    TIME LIMIT: (white, faint white glow, Arial capitals 11 px, as the English ones)."""
    gp = "data/menu/hangar/hangar_subwindow_menu.dds"; img, orig = load(gp); new = img.copy()
    W = ((255, 255, 255, 255), [(1.2, (255, 255, 255, 255), 0.35, 1)])
    items = [((2, 110, 68, 18), "SHOT DEF"), ((166, 110, 75, 18), "TIME LIMIT:")]
    for (x, y, w, h), t in items: clear(new, (max(0, x - 3), y, w + min(3, x), h))     # (the Japanese glow reaches 1-2 px left)
    for (x, y, w, h), t in items:
        m = fit(t, "arial.ttf", 11, w - 5, ss=4, minsq=0.6)
        put(new, style(m, W[0], glow=W[1], pad=4), (x + 3, y + 4, w - 5, 11), align="l", valign="t", clip=(x, y, w, h))
    preview("hangar_subwindow_menu", img, new, 3, crops=[(0, 85, 256, 43)])
    return save(new, orig, gp)

def dialog_text():
    """Pause / mission menu words (pale cyan, cyan glow, Arial capitals 12 px like the game's AUTO SAVE ON/OFF, EXIT,
    SAVE ...), centred in their dialog.ark rects (24-29, 34, 35). Wording as Macross 30's dialog_text. Same picture
    in four bundles (one game path)."""
    gp = "data/menu/dialog/dialog_text.dds"; img, orig = load(gp); new = img.copy()
    fill, glow = (231, 255, 255, 255), [(1.6, (0, 255, 214, 255), 0.6, 1)]
    items = [((7, 6, 154, 25), "MISSION SELECT"), ((7, 34, 154, 25), "RETRY MISSION"), ((7, 62, 154, 25), "RESUME MISSION"),
             ((7, 90, 154, 25), "CHANGE VIEW"), ((7, 118, 154, 25), "2D DISPLAY"), ((7, 146, 154, 25), "ABORT MISSION"),
             ((7, 228, 154, 25), "MISSION BGM"), ((263, 6, 154, 25), "NEXT MISSION")]
    for box, t in items: clear(new, box)
    for (x, y, w, h), t in items:
        m = fit(t, "arial.ttf", 12, w - 8, ss=4, minsq=0.7)
        put(new, style(m, fill, glow=glow, pad=4), (x + 4, y + 6, w - 8, 12), clip=(x, y, w, h))
    preview("dialog_text", img, new, 2)
    return save(new, orig, gp)

def stripe_fill(img, box, k, card):
    """Rebuild a card's background inside box (x, y, w, h) by copying along its diagonal stripes (x moves k px
    right per row up): from the row above the box when that point is on the card (card = x0, x1), else from
    the row under it."""
    a = np.array(img).astype(np.float32); x, y, w, h = box; src = a.copy()
    for r in range(y, y + h):
        for c in range(x, x + w):
            up = c + k * (r - (y - 1))
            if up <= card[1] - 2: sy, sx = y - 1, up
            else: sy, sx = y + h, c - k * ((y + h) - r)
            i = int(np.floor(sx)); f = sx - i
            a[r, c] = src[sy, i] * (1 - f) + src[sy, i + 1] * f
    img.paste(Image.fromarray(a.round().clip(0, 255).astype(np.uint8), "RGBA")); return img

def hngr_face_dont():
    """出撃不可 (pilot can't fly this mission) on the big and small red cards -> CAN'T / LAUNCH (white, red glow,
    Arial Black as the bold Japanese). Card background under the text rebuilt along its stripes (stripe_fill)."""
    gp = "data/menu/hangar/hngr_face_dont.dds"; img, orig = load(gp); new = img.copy()
    fill, glow = (255, 240, 240, 255), [(2.5, (255, 20, 20, 255), 1.1, 1)]
    for box, card, k, lines, h, gap in [((27, 104, 138, 52), (26, 164), 0.7, ("CAN'T", "LAUNCH"), 17, 5),
                                       ((202, 50, 68, 28), (201, 269), 0.7, ("CAN'T", "LAUNCH"), 8.5, 3)]:
        stripe_fill(new, box, k, card)
        ms = [fit(t, "ariblk.ttf", h, box[2] - 10, ss=4, minsq=0.7) for t in lines]
        tot = sum(m.height for m in ms) + gap; yy = box[1] + (box[3] - tot) // 2
        for m in ms:
            put(new, style(m, fill, glow=[(g[0] * h / 13, g[1], g[2], g[3]) for g in glow], pad=6),
                (box[0], yy, box[2], m.height), clip=(card[0], box[1] - 4, card[1] - card[0], box[3] + 8))
            yy += m.height + gap
    preview("hngr_face_dont", img, new, 2)
    return save(new, orig, gp)

def ura_command():
    """L1ボタン + R2ボタン + STARTボタン (EX mission button combo, dialog.ark rect 42) -> L1 Button + R2 Button +
    START Button: ボタン erased by blending each pill row between the columns either side, white Arial Bold
    capitals 11 px (as START)."""
    gp = "data/menu/dialog/ura_command.dds"; img, orig = load(gp); new = img.copy()
    W = ((255, 255, 255, 255), [(1.0, (255, 200, 200, 255), 0.3, 1)])
    for box, text in [((80, 14, 40, 20), "Button"), ((237, 14, 40, 20), "Button"), ((355, 14, 81, 20), "START Button")]:
        fill_lerp(new, box)
        m = fit(text, "arialbd.ttf", 11, box[2] - 4, ss=4, minsq=0.75)
        put(new, style(m, W[0], glow=W[1], pad=3), (box[0] + 2, 19, box[2] - 4, 11), dy=desc_dy(text, m, 11) * 0,
            valign="t", clip=box)
    preview("ura_command", img, new, 3)
    return save(new, orig, gp)

def text_mask_boxes(img, boxes, test, r=2):
    """Mask of the pixels in boxes [(x0, y0, x1, y1)] where test(r, g, b, lum) holds, grown by r (kept in boxes)."""
    a = np.array(img).astype(np.int32); R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]; lum = (R + G + B) / 3
    reg = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in boxes: reg[y0:y1, x0:x1] = True
    return grow(reg & test(R, G, B, lum), r) & reg

def lines_at(img, lines, cx, fname, h, st, gap):
    """Draw lines [(top y, text)] centred on x = cx (h = capital height)."""
    for y, t in lines:
        if not t: continue
        m = fit(t, fname, h, 500, ss=4, minsq=0.85)
        put(img, style(m, st[0], glow=st[1], pad=10), (cx - 600, y, 1200, round(h)), valign="t", dy=0,
            clip=(0, 0) + img.size)
    return img

def wallpaper01():
    """Loading tip (dark text, cream glow, on the paper beside the art): Custom Sound. Erased with inpaint inside
    the four line boxes; English centred where the Japanese lines were centred (x 915)."""
    gp = "data/loading/wallpaper01.dds"; img, orig = load(gp); new = img.copy()
    boxes = [(665, 366, 1172, 408), (735, 408, 1097, 452), (669, 491, 1160, 533), (757, 534, 1075, 576)]
    m = text_mask_boxes(img, boxes, lambda R, G, B, L: (L < 90) | ((R + G) / 2 - B > 22), 4)
    inpaint(new, m, (640, 350, 1200, 590), iters=80)
    st = ((10, 10, 10, 255), [(3.5, (247, 245, 185, 255), 1.6, 2)])
    lines_at(new, [(379, "Swap the in-game BGM using Custom Sound and"), (421, "listen to your favorite songs during missions!"),
                   (504, "Press START on the Mission Select screen"), (546, "to open Custom Sound Edit.")],
             915, "arialbd.ttf", 16, st, 0)
    preview("wallpaper01", img, new, 1, crops=[(560, 340, 680, 260)])
    return save(new, orig, gp)

def wallpaper02():
    """Loading tip (white text, dark glow, on the black right side): R1 lock-on / ○ missiles (Minmay's picture,
    her friendly tone)."""
    gp = "data/loading/wallpaper02.dds"; img, orig = load(gp); new = img.copy()
    boxes = [(784, 490, 1196, 530), (784, 535, 1186, 578)]
    m = text_mask_boxes(img, boxes, lambda R, G, B, L: L > 60, 3)
    inpaint(new, m, (760, 470, 1220, 600), iters=80)
    st = ((245, 245, 245, 255), [(2.0, (10, 20, 50, 255), 0.9, 1)])
    for y, t in [(501, "First, lock on to an enemy with the R1 button!"), (546, "Then fire missiles with the Circle button!")]:
        m2 = fit(t, "arialbd.ttf", 15, 410, ss=4, minsq=0.85)
        put(new, style(m2, st[0], glow=st[1], pad=8), (792, y, 420, 13), align="l", valign="t", clip=(0, 0) + new.size)
    preview("wallpaper02", img, new, 1, crops=[(760, 470, 500, 130)])
    return save(new, orig, gp)

def nowloading_bg():
    """Loading-screen controller labels on flat red plates (198,0,0): ボタン -> Button after the kept L2/R1/□...
    icons; START/SELECT Button, 方向キー D-Pad, アナログスティック Analog Stick redrawn whole. White Arial Bold,
    capitals 10-11 px, squeezed to the plate."""
    gp = "data/loading/nowloading_bg.dds"; img, orig = load(gp); new = img.copy()
    RED, W = (198, 0, 0, 255), ((255, 255, 255, 255), [])
    items = [((697, 113, 742, 135), "Button"), ((697, 146, 742, 168), "Button"), ((659, 184, 742, 206), "START Button"),
             ((659, 217, 742, 239), "SELECT Button"), ((659, 255, 742, 277), "D-Pad"), ((659, 321, 773, 343), "Analog Stick"),
             ((1135, 113, 1181, 135), "Button"), ((1135, 146, 1181, 168), "Button"), ((1129, 184, 1181, 206), "Button"),
             ((1129, 217, 1181, 239), "Button"), ((1129, 250, 1181, 272), "Button"), ((1129, 283, 1181, 305), "Button"),
             ((1068, 321, 1181, 343), "Analog Stick")]
    a = np.array(new)
    for (x0, y0, x1, y1), t in items:
        a[y0 + 1:y1 - 1, x0:x1] = RED
    new = Image.fromarray(a, "RGBA")
    for (x0, y0, x1, y1), t in items:
        m = fit(t, "arialbd.ttf", 10, x1 - x0 - 5, ss=4, minsq=0.7)
        put(new, style(m, W[0], pad=2), (x0 + 1, y0 + (y1 - y0 - 10) // 2, x1 - x0 - 2, 10), valign="t",
            clip=(x0, y0 + 1, x1 - x0, y1 - y0 - 2))
    preview("nowloading_bg", img, new, 3, crops=[(650, 105, 150, 245), (1040, 105, 150, 245)])
    return save(new, orig, gp)

def controller():
    """Loading-screen controller diagram (Control Type A): yellow labels on green bevelled plates, left plates
    left-aligned, right plates right-aligned (as the Japanese). Text area refilled row by row between the plate
    columns either side (fill_lerp); yellow Arial Bold capitals 11 px. ※操作タイプA時 -> *Control Type A."""
    gp = "data/loading/controller.dds"; img, orig = load(gp); new = img.copy()
    Y = ((255, 255, 0, 255), [(1.2, (0, 40, 20, 255), 0.5, 1)])
    L = [(29, "Guard"), (138, "Move"), (204, "Move")]
    R = [(29, "Lock On"), (67, "Main Weapon"), (100, "Melee Attack"), (133, "Special Weapon"), (166, "Boost"), (204, "Transform")]
    for y, t in L: fill_lerp(new, (58, y + 3, 66, 17))
    for y, t in R: fill_lerp(new, (508, y + 3, 74, 17))
    for y, t in L:
        m = fit(t, "arialbd.ttf", 11, 82, ss=4, minsq=0.75)
        put(new, style(m, Y[0], glow=Y[1], pad=3), (61, y + 5, 82, 11), align="l", valign="t", dy=desc_dy(t, m, 11) * 0,
            clip=(52, y + 2, 94, 19))
    for y, t in R:
        m = fit(t, "arialbd.ttf", 11, 77, ss=4, minsq=0.7)
        put(new, style(m, Y[0], glow=Y[1], pad=3), (502, y + 5, 77, 11), align="r", valign="t", clip=(498, y + 2, 88, 19))
    inpaint(new, text_mask_boxes(img, [(480, 234, 600, 254)], lambda R, G, B, L: L > 70, 2), (460, 225, 620, 256), 60)
    m = fit("*Control Type A", "arialbd.ttf", 11, 120, ss=4)
    put(new, style(m, (255, 255, 255, 255), glow=[(1.2, (0, 0, 0, 255), 0.8, 1)], pad=3), (470, 239, 120, 11),
        align="r", valign="t", clip=(460, 232, 180, 24))
    preview("controller", img, new, 2)
    return save(new, orig, gp)

def controll_text():
    """Controller screen banner: 私の彼はパイロット2012　操作方法 -> My Boyfriend's a Pilot 2012: Controls (white serif
    with a dark drop shadow, as the original Mincho); banner refilled row by row between the columns either side."""
    gp = "data/loading/controll_text.dds"; img, orig = load(gp); new = img.copy()
    fill_lerp(new, (100, 15, 440, 32))
    m = fit("My Boyfriend's a Pilot 2012:  Controls", "timesbd.ttf", 17, 430, ss=4, minsq=0.8)
    box = (103, 22, 430, 17)
    put(new, style(m, (0, 0, 0, 170), pad=4), box, dx=2, dy=2 + desc_dy("y", m, 15) * 0, clip=(96, 14, 446, 36))
    put(new, style(m, (255, 255, 255, 255), pad=4), box, clip=(96, 14, 446, 36))
    preview("controll_text", img, new, 2)
    return save(new, orig, gp)

M30 = "C:/Users/Tim/Downloads/claude/Macross 30 PS3"

def title_credit06():
    """Produced by 株式会社バンダイナムコゲームス: the original is byte-identical to Macross 30's, so Macross 30's finished
    English picture (Produced by NAMCO BANDAI Games Inc.) is copied (read only)."""
    gp = "data/menu/credit/title_credit06.dds"; img, orig = load(gp)
    src = os.path.join(M30, "work", "replace", *gp.split("/"))
    d = open(src, "rb").read(); assert len(d) == len(orig)
    p = os.path.join(OUT, *gp.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(d)
    return p

# ---------------------------------------------------------------- control manuals (mission_pose, wallpaper_manual)
MAN_W, MAN_Y = (255, 255, 255, 255), (255, 255, 0, 255)

def ink_clusters(img, box, thr=90):
    """Column clusters [(x0, x1)] of 'ink' in box (x0, y0, x1, y1): pixels far from the row's straight blend
    between the box's edge columns (text, icons on a plain gradient cell)."""
    a = np.array(img).astype(np.float32); x0, y0, x1, y1 = box
    L, R = a[y0:y1, x0 - 1, :3], a[y0:y1, x1, :3]; t = (np.arange(x1 - x0) + 1) / (x1 - x0 + 1)
    bg = L[:, None] * (1 - t[None, :, None]) + R[:, None] * t[None, :, None]
    ink = (np.abs(a[y0:y1, x0:x1, :3] - bg).sum(-1) > thr)
    cols = np.nonzero(ink.any(0))[0] + x0; out = []
    for c in cols:
        if out and c <= out[-1][1] + 2: out[-1][1] = c
        else: out.append([c, c])
    return [tuple(c) for c in out], ink

def grab_icon(img, box, k=0, n=1):
    """The k-th..k+n-1-th ink clusters of a cell (an icon), as (RGBA crop, mask, x offset, y offset)."""
    cl, ink = ink_clusters(img, box); x0, y0, x1, y1 = box
    ax0, ax1 = cl[k][0], cl[k + n - 1][1]
    m = np.zeros((y1 - y0, ax1 - ax0 + 3), np.float32)
    sub = ink[:, ax0 - 1 - x0:ax1 + 2 - x0] if ax0 - 1 >= x0 else ink[:, :ax1 + 2 - x0]
    m[:, :sub.shape[1]] = grow(sub, 1)
    crop = img.crop((ax0 - 1, y0, ax1 + 2, y1))
    return crop, m, ax1 - ax0 + 1

def grab_range(img, box, xr, thr=60):
    """An icon at columns xr = (x0, x1) of a cell box (x0, y0, x1, y1): its ink mask there (grown 1 px)."""
    x0, y0, x1, y1 = box
    m = np.ones((y1 - y0, xr[1] - xr[0] + 3), np.float32)      # the whole small rectangle (same table colours)
    return img.crop((xr[0] - 1, y0, xr[1] + 2, y1)), m, xr[1] - xr[0] + 1

def paste_icon(img, icon, x, y0):
    crop, m, w = icon; a = np.array(img).astype(np.float32); c = np.array(crop).astype(np.float32)
    h, ww = m.shape; region = a[y0:y0 + h, x - 1:x - 1 + ww]; mm = m[:, :region.shape[1], None]
    a[y0:y0 + h, x - 1:x - 1 + ww] = region * (1 - mm) + c[:, :region.shape[1]] * mm
    img.paste(Image.fromarray(a.round().clip(0, 255).astype(np.uint8), "RGBA")); return img

def man_text(img, x, y0, h, text, col, maxw, cap=9.5, var=None, fname="arialbd.ttf", minsq=0.62, align="l"):
    m = fit(text, fname, cap, maxw, var=var, ss=4, minsq=minsq)
    shadow = style(m, (0, 0, 0, 150), pad=3); main = style(m, col, pad=3)
    ty = y0 + round((h - cap) / 2)
    if m.height < cap * 0.8: ty += round((cap - m.height) / 2)     # small signs (+) sit mid-height
    for lay, d in ((shadow, 1), (main, 0)):
        put(img, lay, (x, ty, maxw, round(cap)), align=align, valign="t", dx=d, dy=d + desc_dy(text, m, cap),
            clip=(x - 2, y0, maxw + 4, h))
    return m.width

def man_row(img, key_box, desc_box, tokens, desc, kcol=MAN_W, dcol=MAN_W, keep_right=0, extra=None, key_fill=None):
    """Rebuild one table row. key_box/desc_box = (x0, y0, x1, y1) of the text areas (plain cell columns at
    x0-1 and x1). tokens: icons (from grab_icon) and strings, laid out left to right. desc: the description
    (keep_right: that many px at the desc box's right end are kept, e.g. a star). extra: (text, colour) drawn
    right-aligned in the desc box (SP gauge cost)."""
    x0, y0, x1, y1 = key_box; h = y1 - y0
    icons_and_text = tokens
    if key_fill: fill_rows(img, (x0, y0, x1 - x0, h), key_fill)
    else: fill_lerp(img, (x0, y0, x1 - x0, h))
    x = x0 + 1
    for t in icons_and_text:
        if isinstance(t, tuple): paste_icon(img, t, x + 1, y0); x += t[2] + 4
        else: x += man_text(img, x, y0, h, t, kcol, x1 - x - 2) + 4
    if desc is not None:
        d0, dy0, d1, dy1 = desc_box
        fill_lerp(img, (d0, dy0, d1 - d0 - keep_right, dy1 - dy0))
        w_extra = 0
        if extra:
            parts = extra   # [(text, colour)] right-aligned, joined with a space
            xr = d1 - keep_right - 2
            for txt, c in reversed(parts):
                m = fit(txt, "arialbd.ttf", 8, 200, ss=4); xr -= m.width
                man_text(img, xr, dy0, dy1 - dy0, txt, c, m.width + 2, cap=8); xr -= 5
            w_extra = d1 - keep_right - xr + 6
        man_text(img, d0 + 2, dy0, dy1 - dy0, desc, dcol, d1 - d0 - keep_right - w_extra - 6)
    return img

def man_plates(new, img, plates, cap=10.5):
    """Controller label plates: [(key box, tokens, icon spec or None)]; icons taken from the plate itself."""
    for box, toks, k in plates:
        ic = grab_range(img, box, k) if k else None
        t = [ic if x == "ICON" else x for x in toks]
        x0, y0, x1, y1 = box; fill_lerp(new, (x0, y0, x1 - x0, y1 - y0)); x = x0 + 2
        for tok in t:
            if isinstance(tok, tuple): paste_icon(new, tok, x + 1, y0); x += tok[2] + 5
            else: x += man_text(new, x, y0, y1 - y0, tok, MAN_W, x1 - x - 2, cap=cap) + 4

def man_note(new, img, box, text, cap=9.5, col=MAN_W, align="r", star=None):
    """A note on the picture's background (inpainted): ★ Real Flight, *Control Type A ... star: a star icon
    (from grab_icon) drawn before the text."""
    x0, y0, x1, y1 = box
    inpaint(new, text_mask_boxes(img, [box], lambda R, G, B, L: L >= 0, 0), (x0 - 20, y0 - 20, x1 + 20, y1 + 20), 60)
    m = fit(text, "arialbd.ttf", cap, x1 - x0, ss=4)
    tx = x1 - m.width if align == "r" else x0
    man_text(new, tx, y0, y1 - y0, text, col, m.width + 2, cap=cap)
    if star: paste_icon(new, star, tx - star[2] - 6, y0)

MAN_RIGHT = [  # mission_pose right table / wallpaper_manual left table: (key tokens, description, key yellow?, desc yellow?)
    (["D-Pad / Left Stick"], "Move", 1, 1),
    (["D-Pad / Left Stick \u2191\u2191"], "Step forward (Fighter: roll forward, up to 3 in a row)", 0, 0),
    (["D-Pad / Left Stick \u2193\u2193"], "Step back (Fighter: reverse thrust)", 0, 0),
    (["D-Pad / Left Stick \u2190\u2190"], "Step left (Fighter: roll left, up to 3 in a row)", 0, 0),
    (["D-Pad / Left Stick \u2192\u2192"], "Step right (Fighter: roll right, up to 3 in a row)", 0, 0),
    (["R1", "Button"], "Lock on / switch lock-on target", 0, 0),
    (["L1", "+", "R1", "Buttons"], "Release lock-on", 0, 0),
    (["Hold", "R1"], "Head for the locked-on target (Fighter)", 0, 0),
    (["L1", "Button"], "Guard, reset view (Gerwalk: hover)", 0, 0),
    (["O", "Button"], "Attack with special weapon", 1, 1),
    (["S", "Button"], "Attack with main weapon", 1, 1),
    (["T", "Button"], "Melee attack (Fighter: brake)", 1, 1),
    (["X", "Button"], "Boost up (Fighter: speed boost)", 0, 0),
    (["XX", "Button"], "Boost down", 0, 0),
    (["Right Stick"], "Transform", 1, 1),
    (["L2", "Button"], "Yaw left (Fighter)", 0, 0),
    (["R2", "Button"], "Yaw right (Fighter)", 0, 0)]

def man_icons(img, spec):
    """{name: icon} from (name, key box, cluster index, clusters) taken from the original picture."""
    return {n: grab_icon(img, box, k, c) for n, box, k, c in spec}

def man_table(new, icons, rows, key_x, desc_x, y0, step=20, h=18, stars=(), extras=None, key_fill=None):
    for i, (toks, desc, ky, dy) in enumerate(rows):
        y = y0 + step * i
        t = [icons[x] if x in icons else x for x in toks]
        ex = (extras or {}).get(i)
        man_row(new, (key_x[0], y, key_x[1], y + h), (desc_x[0], y, desc_x[1], y + h), t, desc,
                MAN_Y if ky else MAN_W, MAN_Y if dy else MAN_W, keep_right=18 if i in stars else 0, extra=ex, key_fill=key_fill)

def mission_pose():
    """Pause-screen control manual (dialog.ark rect 41): the three tables rebuilt row by row (cell gradients
    refilled, button icons kept from the original, English text in Arial Bold with a 1 px shadow like the
    Japanese), stars kept. Wording: program text terms (Fighter, Gerwalk, Normal/Real Flight, SP gauge)."""
    gp = "data/menu/dialog/mission_pose.dds"; img, orig = load(gp); new = img.copy()
    B = man_icons(img, [("R1", (657, 398, 834, 416), 0, 1), ("L1", (657, 458, 834, 476), 0, 1), ("O", (657, 478, 834, 496), 0, 1),
                        ("S", (657, 498, 834, 516), 0, 1), ("T", (657, 518, 834, 536), 0, 1), ("X", (657, 538, 834, 556), 0, 1),
                        ("XX", (657, 558, 834, 576), 0, 1), ("L2", (657, 598, 834, 616), 0, 1), ("R2", (657, 618, 834, 636), 0, 1)])
    G = man_icons(img, [("R1", (118, 418, 298, 436), 0, 1), ("L2", (118, 498, 298, 516), 0, 1), ("R2", (118, 498, 298, 516), 3, 1)])
    R = man_icons(img, [("S", (118, 538, 298, 556), 0, 1), ("X", (118, 538, 298, 556), 3, 1), ("L1", (118, 558, 298, 576), 0, 1),
                        ("O", (118, 558, 298, 576), 3, 1), ("T", (118, 578, 298, 596), 3, 1)])
    man_table(new, B, MAN_RIGHT, (657, 834), (847, 1166), 298)
    man_table(new, G, [(["R1", "+ D-Pad \u2191"], "Lock on, aces first", 0, 0),
                       (["R1", "+ D-Pad \u2193"], "Lock on, small fry first", 0, 0),
                       (["SELECT Button"], "Camera view as in Normal Flight", 0, 0),
                       (["Hold", "R1"], "Camera view as in Normal Flight", 0, 0),
                       (["L2", "+", "R2", "Buttons"], "Level out your machine", 0, 0)], (118, 298), (311, 628), 418, stars=(2, 3, 4))
    man_table(new, R, [(["S", "+", "X", "Buttons"], "Anti-missile action", 0, 0),
                       (["L1", "+", "O", "Buttons"], "Charged shot", 0, 0),
                       (["L1", "+", "T", "Buttons"], "Charged melee (Battroid, Gerwalk)", 0, 0),
                       (["T", "+", "O", "Buttons"], "SP Attack", 1, 1),
                       (["O", "+", "X", "Buttons"], "Command Skill", 1, 1)], (118, 298), (311, 628), 538, stars=(1, 2),
              extras={3: [("SP gauge:", MAN_W), ("3 blocks", MAN_Y)], 4: [("SP gauge:", MAN_W), ("1-6 blocks", MAN_Y)]})
    LI, RB, RC = (655, 684), (1094, 1123), (1095, 1115)     # icon columns: L2/L1 boxes, R2/R1 boxes, symbol discs
    man_plates(new, img, [((648, 55, 737, 74), ["ICON", "Button"], LI), ((648, 88, 737, 107), ["ICON", "Button"], LI),
                          ((648, 126, 737, 145), ["START Button"], 0), ((648, 159, 737, 178), ["SELECT Button"], 0),
                          ((648, 197, 737, 216), ["D-Pad"], 0), ((648, 263, 737, 282), ["Left Stick"], 0),
                          ((1085, 54, 1177, 73), ["ICON", "Button"], RB), ((1085, 87, 1177, 106), ["ICON", "Button"], RB),
                          ((1085, 125, 1177, 144), ["ICON", "Button"], RC), ((1085, 158, 1177, 177), ["ICON", "Button"], RC),
                          ((1085, 191, 1177, 210), ["ICON", "Button"], RC), ((1085, 224, 1177, 243), ["ICON", "Button"], RC),
                          ((1085, 262, 1177, 281), ["Right Stick"], 0)])
    star = grab_icon(img, (470, 638, 492, 656), 0, 1)
    man_note(new, img, (536, 516, 632, 534), "Real Flight", star=grab_icon(img, (536, 516, 560, 534), 0, 1))
    man_note(new, img, (468, 638, 632, 656), "SP gauge: 1 block", star=star)
    man_note(new, img, (1060, 640, 1174, 658), "*Control Type A")
    preview("mission_pose", img, new, 2, crops=[(100, 410, 540, 250), (630, 45, 560, 610)])
    return save(new, orig, gp)

def icons_at(img, spec, x0, x1, h=18):
    """{name: icon} from (name, row top y, (icon x0, x1)) in key cells spanning x0..x1."""
    return {n: grab_range(img, (x0, y, x1, y + h), xr) for n, y, xr in spec}

def wallpaper_manual():
    """Manual wallpaper (dialog.ark rect 43; DXT1): the same blue table as mission_pose (left), the green table
    (top right), a larger red table (16 rows) and the controller plates (with L3/R3), heading 操作マニュアル ->
    CONTROLS. Same method as mission_pose."""
    gp = "data/menu/dialog/wallpaper_manual.dds"; img, orig = load(gp); new = img.copy()
    B = icons_at(img, [("R1", 423, (121, 143)), ("L1", 483, (120, 143)), ("O", 503, (122, 136)), ("S", 523, (122, 136)),
                       ("T", 543, (122, 136)), ("X", 563, (122, 136)), ("XX", 583, (122, 153)), ("L2", 623, (120, 143)),
                       ("R2", 643, (121, 143))], 116, 296)
    G = icons_at(img, [("R1", 198, (669, 689)), ("L2", 278, (670, 690)), ("R2", 278, (749, 768))], 668, 840)
    R = icons_at(img, [("T", 323, (666, 680)), ("S", 403, (666, 680)), ("X", 403, (737, 751)), ("L1", 423, (665, 686)),
                       ("O", 423, (743, 757)), ("L3", 523, (665, 686)), ("R3", 523, (743, 764))], 657, 885)
    man_table(new, B, MAN_RIGHT, (116, 296), (308, 626), 323)
    man_table(new, G, [(["R1", "+ D-Pad \u2191"], "Lock on, aces first", 0, 0),
                       (["R1", "+ D-Pad \u2193"], "Lock on, small fry first", 0, 0),
                       (["SELECT Button"], "Camera view as in Normal Flight", 0, 0),
                       (["Hold", "R1"], "Camera view as in Normal Flight", 0, 0),
                       (["L2", "+", "R2", "Buttons"], "Level out your machine", 0, 0)], (664, 836), (851, 1168), 198,
              stars=(2, 3, 4), key_fill=830)
    man_table(new, R, [(["Mash", "T"], "Melee combo (Battroid, Gerwalk)", 0, 0),
                       (["D-Pad \u2193 +", "T"], "Launcher melee (Battroid)", 0, 0),
                       (["T", "while dashing"], "Dash melee (Battroid, Gerwalk)", 0, 0),
                       (["Hold", "T", "and release"], "Wind-up melee (Battroid, Gerwalk)", 0, 0),
                       (["S", "+", "X", "Buttons"], "Anti-missile action", 0, 0),
                       (["L1", "+", "O", "Buttons"], "Charged shot", 0, 0),
                       (["L1", "+", "T", "Buttons"], "Charged melee (Battroid, Gerwalk)", 0, 0),
                       (["T", "+", "O", "Buttons"], "SP Attack", 1, 1),
                       (["L1", "+", "S", "Buttons"], "Switch special weapon", 0, 0),
                       (["O", "+", "X", "Buttons"], "Command Skill", 1, 1),
                       (["L3", "+", "R3", "Buttons"], "Purge extra equipment", 0, 0),
                       (["L1", "+ D-Pad \u2191\u2191"], "Dash up (Battroid, Gerwalk)", 0, 0),
                       (["L1", "+ D-Pad \u2193\u2193"], "Dash down (Battroid, Gerwalk)", 0, 0),
                       (["L1", "+", "X", "Buttons"], "Charged boost", 0, 0),
                       (["X", "just after a knockdown hit"], "Avoid knockdown", 0, 0),
                       (["Mash", "X", "while knocked down"], "Get up from knockdown", 0, 0)], (657, 885), (896, 1170), 323,
              stars=(5, 6, 13), extras={7: [("SP gauge:", MAN_W), ("3 blocks", MAN_Y)], 9: [("SP gauge:", MAN_W), ("1-6 blocks", MAN_Y)]})
    LI, RB, RC = (118, 143), (556, 582), (557, 575)
    man_plates(new, img, [((107, 58, 195, 77), ["ICON", "Button"], LI), ((107, 91, 195, 110), ["ICON", "Button"], LI),
                          ((107, 129, 195, 148), ["START Button"], 0), ((107, 162, 195, 181), ["SELECT Button"], 0),
                          ((107, 200, 195, 219), ["D-Pad"], 0), ((107, 266, 195, 285), ["Left Stick"], 0),
                          ((107, 293, 195, 312), ["ICON", "Button"], LI),
                          ((547, 56, 636, 75), ["ICON", "Button"], RB), ((547, 89, 636, 108), ["ICON", "Button"], RB),
                          ((547, 127, 636, 146), ["ICON", "Button"], RC), ((547, 160, 636, 179), ["ICON", "Button"], RC),
                          ((547, 193, 636, 212), ["ICON", "Button"], RC), ((547, 226, 636, 245), ["ICON", "Button"], RC),
                          ((547, 264, 636, 283), ["Right Stick"], 0), ((547, 291, 636, 310), ["ICON", "Button"], RB)])
    yellow_star = grab_range(img, (1080, 297, 1104, 315), (1084, 1095))
    green_star = grab_icon(img, (1010, 645, 1032, 663), 0, 1)
    man_note(new, img, (1078, 295, 1175, 317), "Real Flight", star=yellow_star)
    man_note(new, img, (1008, 645, 1172, 663), "SP gauge: 1 block", star=green_star)
    man_note(new, img, (1060, 183, 1172, 201), "*Control Type A")
    inpaint(new, text_mask_boxes(img, [(955, 140, 1176, 186)], lambda R, G, B, L: L > 100, 3), (930, 125, 1190, 190), 80)
    m = fit("CONTROLS", "arialbd.ttf", 24, 215, ss=4)
    put(new, style(m, (0, 0, 0, 160), pad=6), (955, 147, 215, 24), align="r", valign="t", dx=2, dy=2, clip=(930, 125, 260, 65))
    put(new, style(m, ((255, 255, 255, 255), (200, 205, 210, 255)), pad=6), (955, 147, 215, 24), align="r", valign="t",
        clip=(930, 125, 260, 65))
    preview("wallpaper_manual", img, new, 1)
    return save(new, orig, gp)

# ---------------------------------------------------------------- staff roll (data/menu/credit, title_credit00-05)
# Method and layout from Macross 30 (same engine, same sheet layout). One entry per text line of each sheet, top to
# bottom: "text" = centred, (role, name) = role right-aligned / name left-aligned, None = keep the original line,
# SPLIT = the rest of the previous sheet's last line (sheets scroll as one strip; that line is drawn across both).
# Names given name first; readings shared with Macross 30's roll copied from it; the rest are the usual readings,
# the unsure ones listed in docs/DECISIONS.md.
SPLIT = "<split>"
ARCH = " (archive recordings)"
DYRL_CREDITS = {
    0: ["Super Dimension Fortress Macross: Do You Remember Love?", "My Boyfriend's a Pilot 2012", "[Cast]",
        ("Hikaru Ichijo", "Arihiro Hase" + ARCH), ("Lynn Minmay", "Mari Iijima"), ("Roy Focker", "Akira Kamiya"),
        ("Maximilian Jenius", "Sho Hayami"), ("Hayao Kakizaki", "Katsumi Suzuki"), ("Misa Hayase", "Mika Doi"),
        ("Miria 639", "Eri Takeda"), ("Britai 7018", "Ryuzaburo Otomo"), ("Exsedol 4970", "Ryusuke Obayashi"),
        ("Gorg Bodolza", "Osamu Ichikawa" + ARCH), "[Sound Production]", "Techno Sound Co., Ltd.",
        ("Sound Director", "Toshihiko Nakajima"), ("Recording", "Hiromi Yamaguchi (Triscle Studio)"),
        ("Production Desk", "Kyoko Shimamura"), ("Production", "Tomomi Yano")],
    1: [("Recording Studio", "Triscle Studio"), "[Game Staff]", "ARTDINK Corporation",
        ("Development Producer", "Masanori Yagi"), ("Director", "Tatsuya Iijima"), ("Main Programmer", "Takeshi Shimizu"),
        ("Programmers", "Shinichi Senoo"), ("", "Hiroki Kurihara"), ("", "Sumiaki Ono"),
        ("Programming Support", "Shunichi Ikegami"), ("Planner", "Yasuo Omura"), ("Event Demos", "Hidekazu Kitazume"),
        ("Scripting", "Sayaka Senoo"), ("", "Toshiyuki Nagata"), ("Graphics Leader", "Goichi Miyamoto"),
        ("Graphics", "Katsutoshi Yasui")],
    2: [("", "Ai Murata"), ("", "Koji Nakayama"), ("", "Shota Ogi"), ("", "Mikio Ito"), ("", "Akito Oki"),
        ("ORBITALLINK Inc.", ""), ("", "Takahiro Miyachi"), ("", "Takayuki Hirano"), ("", "Satoko Itakura"),
        ("", "Kaori Takahashi"), ("", "Akira Chodo"), ("Graphics Support", "Takenori Iwasaki"),
        ("Sound", "Ryuji Nishida"), ("", "Tomoya Sato"), ("Test Play", "Osamu Ono"), ("", "Yohei Sakata"),
        ("", "Tomoharu Ikeda"), ("", "Shugo Miyamoto"), ("", "Tomoki Takahashi"), ("", "Susumu Harada"),
        "[Development Production]"],
    3: ["Studio ARTDINK Inc.", "Ryoichi Yajima", "[Insert Songs]",
        "\u201cMy Boyfriend's a Pilot\u201d", "Mari Iijima", "Lyrics: Akane Asa", "Music: Kentaro Haneda",
        "\u201cDo You Remember Love?\u201d", "Mari Iijima", "Lyrics: Kazumi Yasui", "Music: Kazuhiko Kato",
        "[Original Work]", "Shoji Kawamori / Studio Nue", "[Supervisor]", "Shoji Kawamori",
        "[Cooperation]", "BIGWEST Co., Ltd.", "Kamon Onishi", "BIGWEST FRONTIER Co., Ltd.", "Tatsuya Miyake",
        "Shinichi Hirai", "Sayuri Koda", "Toshiko Shibuya", "Satelight Inc.", "Michiaki Sato",
        "Tomisaburo Hashimoto", "Hiroshi Yagishita", "Yukio Ikeda", "Yoshiki Ito", "Takashi Aoya", "Kenji Sasakawa",
        "Flying Dog, Inc.", "Shiro Sasaki", "[Quality Assurance]", "Ryo Sakamoto"],
    4: [SPLIT, "Ryuta Sano", "Masaki Kamata", "B.B. Studio Co., Ltd.", "[Promotion]", "Kazunori Goka", "Taiki Yasuko",
        "Tomoko Miyagawa", "[Sales]", "Kazuhiro Takabayashi", "Hiroshi Saeki", "Naoki Kumada", "Hideyuki Yamazaki",
        "Keisuke Sakata", "Sora Matsuda", "[Special Thanks]", "Makoto Asanuma", "Hirotaka Reizei", "Hirofumi Inagaki",
        "Go Kurosawa", "Rio Nakata", "Hitomi Watahiki", "Ayumu Ogawa", "Hidefumi Omino", "Tatsuya Imada"],
    5: [SPLIT, "Momoko Suzuki", "Yohei Kikuchi", None, "[Coordinator]", "Hisanori Kunisaki", "[Assistant Producer]",
        "Miwa Fukuda", "[Producer]", "Kei Hirono", "[Chief Producer]", "Yoshitaka Goto", "[Executive Producer]",
        "Shin Unozawa"]}

def text_bands(alpha):
    """(top, bottom) rows of each text line of a picture (rows with ink, separated by empty rows)."""
    rows = (alpha > 100).any(1); out = []; y = 0
    while y < len(rows):
        if rows[y]:
            y0 = y
            while y < len(rows) and rows[y]: y += 1
            out.append((y0, y - 1))
        y += 1
    return out

def draw_lines(size, items, fname, cap, ss=4):
    """Alpha mask (L) of text lines placed by baseline: items [(x, baseline, text, anchor l/m/r, max width)];
    a line wider than its max width is set smaller."""
    W, H = size; big = Image.new("L", (W * ss, H * ss), 0); d = ImageDraw.Draw(big)
    ref = ImageFont.truetype(FONTS + fname, 1000); top, bot = ref.getbbox("H", anchor="ls")[1::2]
    base = cap * ss * 1000 / (bot - top)
    for x, y, text, anc, maxw in items:
        f = ImageFont.truetype(FONTS + fname, round(base))
        w = d.textlength(text, font=f)
        if w > maxw * ss: f = ImageFont.truetype(FONTS + fname, int(base * maxw * ss / w))
        d.text((x * ss, y * ss), text, font=f, fill=255, anchor=anc + "s")
    return big.resize(size, Image.LANCZOS)

def dxt5_white_fixed(alpha, header):
    """DXT5 picture (no mips) of white with the given alpha, every block coded alike for small packing: colour
    part FFFF 0000 / 0 (as the original staff roll), alpha end points 0 and 1 with index 0 for empty blocks (as the
    original), else 255 / 0 with the 8 even levels (step 36, error <= 18)."""
    h, w = alpha.shape
    lv = np.array([255, 0] + [((7 - k) * 255 + k * 0) // 7 for k in range(1, 7)])
    t = alpha.reshape(h // 4, 4, w // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16).astype(int)
    idx = np.abs(t[:, :, None] - lv[None, None, :]).argmin(2)
    out = bytearray(len(t) * 16); col = bytes.fromhex("ffff000000000000")
    for i in range(len(t)):
        if not t[i].any(): a = bytes([0, 1, 0, 0, 0, 0, 0, 0])
        else:
            bits = 0
            for n, k in enumerate(idx[i]): bits |= int(k) << (3 * n)
            a = bytes([255, 0]) + bits.to_bytes(6, "little")
        out[16 * i:16 * i + 16] = a + col
    return header + bytes(out)

def title_credits():
    """Staff roll sheets title_credit00-05 (white text on transparent, DXT5): every line redrawn in English in the
    same place, Verdana Bold as in Macross 30. The one English line ("All of Macross series creative staff") stays.
    A line cut by a sheet edge is drawn on both sheets at the same place of the strip."""
    out = []; CX, RX, NX, cap = 508, 481, 508, 17
    sheets = []
    for i in range(6):
        gp = "data/menu/credit/title_credit%02d.dds" % i; img, orig = load(gp)
        a = np.array(img); bands = text_bands(a[:, :, 3]); lines = DYRL_CREDITS[i]
        assert len(bands) == len(lines), (gp, len(bands), len(lines))
        sheets.append([gp, img, orig, a, bands, lines, [], []])
    for i, (gp, img, orig, a, bands, lines, items, keep) in enumerate(sheets):
        H = img.height
        for (y0, y1), ln in zip(bands, lines):
            if ln == SPLIT: continue
            if ln is None: keep.append((y0, y1)); continue
            nxt = None
            if y1 == H - 1 and i + 1 < len(sheets) and sheets[i + 1][5][0] == SPLIT:
                nxt = sheets[i + 1]; y1 = H + nxt[4][0][1]
            base = round((y0 + y1) / 2 + cap / 2)
            new = []
            if isinstance(ln, str): new.append((CX, base, ln, "m", 1000))
            else:
                if ln[0]: new.append((RX, base, ln[0], "r", RX - 8))
                if ln[1]: new.append((NX, base, ln[1], "l", 1016 - NX))
            items += new
            if nxt: nxt[6].extend((x, b - H, t, an, mw) for x, b, t, an, mw in new)
    for gp, img, orig, a, bands, lines, items, keep in sheets:
        al = np.array(draw_lines(img.size, items, "verdanab.ttf", cap))
        al[al < 12] = 0     # invisible resampling haze: it doubled the stored size (bundle slot)
        for y0, y1 in keep: al[max(0, y0 - 2):y1 + 3] = a[max(0, y0 - 2):y1 + 3, :, 3]
        new = np.zeros_like(a); new[:, :, :3] = 255; new[:, :, 3] = al
        data = dxt5_white_fixed(al, orig[:128]); assert len(data) == len(orig)
        dst = os.path.join(OUT, *gp.split("/")); os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "wb").write(data); out.append(dst)
        new = Image.fromarray(new, "RGBA"); name = gp.split("/")[-1][:-4]
        bk = lambda im: Image.alpha_composite(Image.new("RGBA", im.size, (0, 0, 0, 255)), im)
        preview(name, bk(img), bk(new), 1)
    return out

# ---------------------------------------------------------------- mission title cards, battle banners, viewer, notice
MF_TITLES = {"000": "Macross", "002": "Dog Fighter", "003": "My Boyfriend's a Pilot", "004": "Lullaby",
             "005": "Love Moment", "006": "Do You Remember Love?", "007": "Gadras", "008": "Debran Deculture",
             "009": "Culture Tune", "010": "Culture Tune", "011": "Culture Tune"}   # program text's mission names

def mf_titles():
    """Mission title cards (script/fesrat_m/mf_NNN_title): the "#NN" line stays; the name line is redrawn in
    Times like the one English card (#02 "0-G Love": cap 36 px, wide letter spacing, light grey with a soft dark
    shadow down-right)."""
    out = []
    for n, text in MF_TITLES.items():
        gp = "data/script/fesrat_m/mf_%s_title.dds" % n; img, orig = load(gp); new = clear(img.copy(), (0, 52, img.width, 76))
        size = round(48 * 36 / mask("L", "times.ttf", 48, ss=1).height); maxw = min(img.width, 512) - 27 - 10
        w0 = mask(text, "times.ttf", size, ss=4).width
        tr = max(0.0, min(7.0, (maxw - w0) / max(1, len(text) - 1)))
        m = mask(text, "times.ttf", size, ss=4, track=tr)
        if m.width > maxw: m = fit(text, "times.ttf", 36, maxw, ref="L", minsq=0.92)
        box = (27, 67, m.width, m.height); clip = (0, 52, img.width, 76)
        put(new, style(m, (0, 0, 0, 0), glow=[(2, (0, 0, 0, 255), 0.85, 1)], pad=8), box, align="l", valign="t", dx=2, dy=2, clip=clip)
        put(new, style(m, (241, 240, 241, 255), pad=8), box, align="l", valign="t", clip=clip)
        a = np.array(new); r = a[52:]; r[r[:, :, 3] < (56 if n in ("003", "004") else 24)] = 0; new = Image.fromarray(a, "RGBA")   # packed-file slot
        out.append(save(new, orig, gp)); preview("mf_%s_title" % n, img, new, 1)
    return out

def ope29():
    """Mission event lines (17 rows, 30 px apart: big white Japanese with a soft white glow, then the game's own
    small English). The Japanese becomes a short correct English line (as Macross 30); the small English and the
    WARNING tag stay."""
    gp = "data/script/fesrat/ope29.dds"; img, orig = load(gp); new = img.copy()
    texts = ["TARGET SIGHTED", "TARGET CONFIRMED", "ALLIES ARRIVED", "ALLIES CONFIRMED", "ENEMY SIGHTED",
             "ENEMY CONFIRMED", "ENEMY ACE SIGHTED", "ENEMY ACE CONFIRMED", "TIME OVER", "TARGET DESTROYED",
             "ENEMY WIPED OUT", "ENEMY RETREATED", "TEST COMPLETE", "DEFENSE TARGET SIGHTED",
             "DEFENSE TARGET CONFIRMED", "DEFENSE SUCCESS", "DEFENSE FAILED"]
    a = np.array(img)[:, :, 3]; bands = text_bands(a[:, :200]); plan = []
    assert len(bands) == len(texts), len(bands)
    for (y0, y1), text in zip(bands, texts):
        col = (a[y0:y1 + 1] > 100).any(0); x = 3; gap = 0; last = 3
        while gap < 8:
            x += 1
            if col[x]: gap = 0; last = x
            else: gap += 1
        nz = np.nonzero(col[last + 1:])[0]; es = last + 1 + int(nz[0]) if len(nz) else img.width
        band = (0, max(0, y0 - 4), es - 4, y1 - y0 + 8)
        clear(new, band); plan.append((text, (3, y0, max(last - 3, es - 14 - 3), y1 - y0 + 1), band))
    for text, box, band in plan:
        m = fit(text, BAHN, 15, box[2], var="Bold Condensed", minsq=0.75)
        cy = box[1] + box[3] // 2; b = (box[0], cy - 8, box[2], 16)
        put(new, style(m, (255, 255, 255, 255), glow=[(2.2, (255, 255, 255, 255), 0.55, 1)], pad=8), b, align="l", clip=band)
    preview("ope29", img, new, 1)
    return save(new, orig, gp)

def ope_w207():
    """Battle banner pieces: the small Japanese under each of the game's own English labels becomes a plain English
    line (same white with a soft glow); counter pieces 残り / 分 / 秒 -> LEFT: / MIN / SEC (the game puts the
    digits between them)."""
    gp = "data/script/fesrat/ope_w207.dds"; img, orig = load(gp); new = img.copy()
    items = [((30, 64, 120, 23), "ENEMY SIGHTED", "c"), ((15, 109, 150, 25), "ENEMY ACE SIGHTED", "c"),
             ((180, 109, 160, 25), "TARGET SIGHTED", "c"), ((345, 109, 160, 25), "ALLIES ARRIVED", "c"),
             ((20, 151, 140, 25), "ALLY DOWN", "c"), ((352, 19, 79, 22), "LEFT:", "r"), ((352, 60, 79, 22), "LEFT:", "r"),
             ((470, 19, 40, 22), "MIN", "l"), ((470, 60, 40, 22), "SEC", "l")]
    for box, text, al in items: clear(new, box)
    for (x, y, w, h), text, al in items:
        m = fit(text, "arialbd.ttf", 10, w - 6, ss=4, minsq=0.7)
        put(new, style(m, (255, 255, 255, 255), glow=[(1.0, (255, 255, 255, 255), 0.35, 0)], pad=5),
            (x + 3, y, w - 6, h), align=al, clip=(x, y, w, h))
    a = np.array(new)
    for (x, y, w, h), _, _ in items:   # packed-file slot: no faint haze in the redrawn boxes
        r = a[y:y + h, x:x + w]; r[r[:, :, 3] < 24] = 0
    new = Image.fromarray(a, "RGBA")
    preview("ope_w207", img, new, 2, crops=[(0, 0, 512, 180)])
    return save(new, orig, gp)

def viewer_guide():
    """Unit viewer button guide (1280x128): grey words with a dark halo (as Macross 30's); icons stay."""
    gp = "data/menu/viewer/viewer_guide.dds"; img, orig = load(gp); new = img.copy()
    words = [((184, 276), 42, 16, "Move Camera"), ((365, 458), 42, 16, "Rotate Model"), ((522, 565), 42, 16, "Down"),
             ((630, 672), 42, 16, "Up"), ((716, 764), 42, 16, "Transform"),
             ((806, 1045), 42, 16, "Reset Camera and Model Rotation"), ((1071, 1190), 30, 17, "Back"),
             ((1071, 1190), 50, 17, "Menu ON/OFF")]
    for (x0, x1), top, h, text in words:
        clear(new, (x0, top, x1 - x0, h))
    for (x0, x1), top, h, text in words:
        m = fit(text, BAHN, 9, x1 - x0 - 2, var="SemiBold", ss=4, minsq=0.7)
        put(new, style(m, (161, 170, 157, 255), glow=[(2.0, (40, 40, 40, 255), 0.75, 1)], pad=5), (x0 + 1, top + 3, x1 - x0 - 2, 10),
            align="l", valign="t", clip=(x0, top - 1, x1 - x0, h + 2))
    # the faint mirror reflection under the strip (mirror row K = 142, best fit; per-row fade measured on the
    # original's solid pixels) is rebuilt from the new words, as in Macross 30
    A = np.array(img).astype(np.float32); K = 142; fade = np.zeros(128, np.float32)
    for y in range(74, 128):
        t, r = A[K - y, :, 3], A[y, :, 3]; m = t >= 250
        if m.sum() > 5: fade[y] = np.median(r[m]) / 255
    ys = np.arange(128); ok = fade > 0; fade[74:] = np.interp(ys[74:], ys[ok], fade[ok], right=0)
    a = np.array(new).astype(np.float32)
    for (x0, x1), top, h, text in words:
        for y in range(74, 128):
            src = a[K - y, x0:x1]; a[y, x0:x1, :3] = src[:, :3]; a[y, x0:x1, 3] = src[:, 3] * fade[y]
    new = Image.fromarray(a.round().clip(0, 255).astype(np.uint8), "RGBA")
    preview("viewer_guide", img, new, 2, crops=[(190, 25, 520, 100), (700, 25, 500, 100)])
    return save(new, orig, gp)

def CESA_W1280():
    """Boot-up notice: same picture as Macross 30's (all but 2 pixels), so its English version is copied."""
    src = "C:/Users/Tim/Downloads/claude/Macross 30 PS3/work/replace/data/logo/CESA_W1280.dds"
    gp = "data/logo/CESA_W1280.dds"; img, orig = load(gp); data = open(src, "rb").read()
    assert len(data) == len(orig) and data[:128] == orig[:128]
    dst = os.path.join(OUT, *gp.split("/")); os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "wb").write(data); return dst

def tex_ef_loc06():
    """Out-of-area wall in battle (3D effect texture, tinted red by the game): [戦闘区域外] -> [OUT OF COMBAT AREA].
    The original is byte-identical to Macross 30's, so its English version is copied (DECISIONS 17)."""
    src = "C:/Users/Tim/Downloads/claude/Macross 30 PS3/work/replace/data/effect/tex_ef_loc06.dds"
    gp = "data/effect/tex_ef_loc06.dds"; img, orig = load(gp); data = open(src, "rb").read()
    assert len(data) == len(orig) and data[:128] == orig[:128]
    dst = os.path.join(OUT, *gp.split("/")); os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "wb").write(data); return dst

PICS = {"copyright": copyright, "hanger_guide": hanger_guide, "hngr_text01": hngr_text01, "hangar_subwindow_menu": hangar_subwindow_menu, "dialog_text": dialog_text, "hngr_face_dont": hngr_face_dont, "ura_command": ura_command, "wallpaper01": wallpaper01, "wallpaper02": wallpaper02, "nowloading_bg": nowloading_bg, "controller": controller, "controll_text": controll_text, "title_credit06": title_credit06, "mission_pose": mission_pose, "wallpaper_manual": wallpaper_manual, "title_credits": title_credits, "mf_titles": mf_titles, "ope29": ope29, "ope_w207": ope_w207, "viewer_guide": viewer_guide, "CESA_W1280": CESA_W1280, "tex_ef_loc06": tex_ef_loc06}


def smooth_fill(img, mask, sigma, ignore=None):
    """Fill the masked pixels with a soft blur of the unmasked pixels around them (normalized Gaussian):
    smoother than inpaint() for glows and hazy backgrounds."""
    from PIL import ImageFilter
    a = np.array(img).astype(np.float32); known = (~mask & (~ignore if ignore is not None else True)).astype(np.float32)
    def blur(ch, sg):   # separable Gaussian in float (Pillow blurs only 8-bit pictures)
        r = int(3 * sg); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sg) ** 2); k /= k.sum()
        p = np.pad(ch, r, mode="edge")
        p = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 0, p)
        return np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 1, p)
    out = a.copy(); sg = sigma
    w = blur(known, sg)
    for c in range(4):
        out[:, :, c] = np.where(mask, blur(a[:, :, c] * known, sg) / np.maximum(w, 1e-4), a[:, :, c])
    img.paste(Image.fromarray(out.round().clip(0, 255).astype(np.uint8), "RGBA")); return img

# ---------------------------------------------------------------- title logo (DECISIONS 15)
LOGO_RED, LOGO_BLUE = (222, 0, 35, 255), (0, 117, 181, 255)

def logo_english(img, s, ox, oy, grow_px, glow=True, erase=True):
    """The logo's two Japanese lines -> English, in a picture where the logo is drawn at scale s with its
    title_logo00 point (0, 0) at (ox, oy). 愛・おぼえていますか -> "Do You Remember Love?" (red, Georgia Bold);
    私の彼はパイロット -> "My Boyfriend's" / "a Pilot" (blue, Georgia Bold Italic) beside the kept red 2012.
    The Japanese ink (found by colour, grown by grow_px for its soft edges) is filled from the halo around it."""
    T = lambda x, y: (round(ox + s * x), round(oy + s * y))
    a = np.array(img).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    red = (r > 140) & (g < 90) & (b < 120) & (r - g > 90); blue = (b > 110) & (r < 90) & (b - r > 80) & (g > 50) & (g < 170)
    def box(x0, y0, x1, y1):
        m = np.zeros(red.shape, bool); (X0, Y0), (X1, Y1) = T(x0, y0), T(x1, y1); m[Y0:Y1, X0:X1] = True; return m
    keep = grow(red & box(630, 392, 830, 470), max(1, grow_px - 1))          # the 2012 stays
    ink = (red & box(250, 236, 775, 310)) | (blue & box(195, 305, 830, 450))
    # the white glow hugs each Japanese letter: clear it too (ink grown by 12 logo pixels; the other logo parts,
    # MACROSS and 2012, are protected) and fill from the softer glow further out; the new words get their own glow
    other = (a[..., :3].min(-1) < 180) & (a[..., 3] > 100) & ~grow(ink, grow_px) & ~box(180, 305, 840, 470)
    other |= keep; gr = max(2, round(12 * s))
    bluish = (b - r > 40) & (b > 90)                       # old blue edges touching the 2012: never protected
    fillm = grow(ink, gr) & ~(grow(other, max(1, grow_px - 1)) & ~bluish) & box(170, 228, 850, 470)
    if erase: smooth_fill(img, fillm, 14 * s + 2, ignore=grow(keep, max(1, round(4 * s))))   # 2012 not used as filler
    def line(text, fname, cap, bx, col, valign="c", dy=0):
        (x0, y0), (x1, y1) = T(*bx[:2]), T(*bx[2:])
        m = fit(text, fname, cap * s, x1 - x0, ss=4, minsq=0.8)
        lay = style(m, col, glow=[(max(1.5, 7 * s), (228, 224, 240, 255), 1.6, max(1, round(3 * s)))] if glow == True
                    else [(1.0, (228, 224, 240, 255), 0.9, 1)] if glow == "thin" else [],
                    pad=max(4, round(16 * s)))
        put(img, lay, (x0, y0, x1 - x0, y1 - y0), valign=valign,
            dy=round(dy * s) + desc_dy(text, m, cap * s), clip=(0, 0, img.width, img.height))
    line("Do You Remember Love?", "georgiab.ttf", 44, (240, 245, 784, 303), LOGO_RED)
    line("My Boyfriend's", "georgiaz.ttf", 56, (203, 312, 818, 388), LOGO_BLUE)
    line("a Pilot", "georgiaz.ttf", 50, (400, 398, 632, 456), LOGO_BLUE, valign="b")
    return img

def logo_glow_rebuild(img, new):
    """title_logo00 only (a logo on a see-through picture with a white glow that follows the letters): below
    MACROSS the glow is made again from the letters that are there now (kept parts + English words), with the
    shape measured on the original (alpha = 255 * min(1, 2 * blur20(letters)) ** 0.7, mean error 20 of 255; colour
    by glow strength as measured), blended into the original glow over rows 228-248."""
    from PIL import ImageFilter
    o = np.array(img).astype(np.float32); n = np.array(new).astype(np.float32)
    halo_col = np.array([225, 220, 239], np.float32)
    def letters(x): return (np.abs(x[..., :3] - halo_col).max(-1) > 45) & (x[..., 3] > 150)
    L_old, L_new = letters(o), letters(n)
    changed = (np.abs(o - n).max(-1) > 0)
    kept = L_old & ~changed                                    # MACROSS block, 2012: unchanged letters
    ink = kept | (L_new & changed)
    b = np.array(Image.fromarray((ink * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(20)), np.float32) / 255
    A = 255 * np.clip(2 * b, 0, 1) ** 0.7
    bands = np.array([0, 25, 75, 125, 175, 225, 255], np.float32)
    cols = np.array([[175, 168, 213], [175, 168, 213], [181, 175, 221], [192, 185, 227], [220, 213, 238],
                     [224, 221, 238], [215, 224, 239]], np.float32)
    C = np.stack([np.interp(A, bands, cols[:, c]) for c in range(3)], -1)
    halo = np.concatenate([C, A[..., None]], -1)
    y = np.arange(o.shape[0], dtype=np.float32)[:, None, None]
    w = np.clip((y - 228) / 20, 0, 1) * np.ones_like(o[..., :1])
    w[L_old & changed] = 1                                     # old Japanese letters inside the blend rows
    base = o * (1 - w) + halo * w
    bluish = (o[..., 2] - o[..., 0] > 25) & (o[..., 1] < 200) & (y[..., 0] >= 380)   # old blue edges at the 2012
    keep_px = grow(kept & ~bluish, 1) & ~bluish & (y[..., 0] >= 228)
    base[keep_px] = o[keep_px]                                # kept letters with their own soft edges
    out = Image.fromarray(base.round().clip(0, 255).astype(np.uint8), "RGBA")
    return out

def title_logo():
    gp = "data/menu/title/title_logo00.dds"; img, orig = load(gp)
    words = logo_english(img.copy(), 1.0, 0, 0, 2, glow=False)
    base = logo_glow_rebuild(img, words)
    # the words again, on the rebuilt glow
    new = logo_english(base, 1.0, 0, 0, 2, glow=False, erase=False)
    print(save(new, orig, gp), preview("title_logo00", img, new))

def ps3_menu_pictures():
    """XMB background PIC1.PNG and icon ICON0.PNG (PS3_GAME, not packed): work/replace_ps3/PS3_GAME/."""
    out = []
    for name, s, ox, oy, gp, glow in (("PIC1.PNG", 0.727, 589, 635.5, 2, True), ("ICON0.PNG", 0.369, -28, -4, 1, "thin")):
        src = os.path.join(ROOT, "work", "disc", "PS3_GAME", name); im = Image.open(src); mode = im.mode
        new = logo_english(im.convert("RGBA"), s, ox, oy, gp, glow=glow)   # the icon's logo: only a thin light edge
        dst = os.path.join(ROOT, "work", "replace_ps3", "PS3_GAME", name); os.makedirs(os.path.dirname(dst), exist_ok=True)
        new.convert(mode).save(dst, optimize=True); out.append(dst)
        preview(name[:-4], im.convert("RGBA"), new, 1 if s > 0.5 else 3,
                crops=[(700, 620, 520, 380)] if s > 0.5 else None)
        print(dst, os.path.getsize(src), "->", os.path.getsize(dst))
    return out

PICS.update({"title_logo": title_logo, "ps3_menu_pictures": ps3_menu_pictures})

if __name__ == "__main__":
    for n in (sys.argv[1:] or PICS): PICS[n]()
