"""ARTDINK .ark layouts (format: Macross 30 NOTES "ope60_title / ark layouts"): which picture rectangles a screen uses.
usage: python -X utf8 -I tools/ark.py FILE.ark [...]          -> textures and rects (TXOS)
       python -X utf8 -I tools/ark.py --find NAME            -> every .ark under work/ using texture NAME, with its rects"""
import glob, os, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def sections(d):
    i = 0x20
    while i + 16 <= len(d) and d[i:i + 4] == b"ARK ":
        name = d[i + 4:i + 8].decode("latin-1"); size, = struct.unpack_from("<I", d, i + 8)
        yield name, i, size; i += 16 + (size + 15) // 16 * 16

def read(path):
    d = open(path, "rb").read(); tex, rects = [], []
    for name, i, size in sections(d):
        if name == "TEXS":
            n, rs, off = struct.unpack_from("<III", d, i + 16)
            tex = [d[i + 16 + off + rs * k:i + 16 + off + rs * (k + 1)].split(b"\0")[0].decode("latin-1") for k in range(n)]
        elif name == "TXOS":
            n, rs, off = struct.unpack_from("<III", d, i + 16)
            for k in range(n):
                r = struct.unpack_from("<IIIIIII", d, i + 16 + off + rs * k)
                rects.append((k, r[2], r[3], r[4], r[5], r[6]))
    return tex, rects

if __name__ == "__main__":
    if sys.argv[1] == "--find":
        want = sys.argv[2].lower()
        for p in sorted(glob.glob(os.path.join(ROOT, "work", "**", "*.ark"), recursive=True)):
            try: tex, rects = read(p)
            except Exception as e: continue
            hits = [t for t, n in enumerate(tex) if want in n.lower()]
            if hits:
                print(os.path.relpath(p, ROOT), [tex[t] for t in hits])
                for k, t, x, y, w, h in rects:
                    if t in hits: print(f"   rect {k}: {x},{y} {w}x{h}")
    else:
        for p in sys.argv[1:]:
            tex, rects = read(p); print(p, tex)
            for r in rects: print("  ", r)
