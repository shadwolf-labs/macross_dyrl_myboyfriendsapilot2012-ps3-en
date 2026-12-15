"""Fit game subtitles into our subtitle line: break lines at spaces (the game itself breaks inside words and
shows at most 2 lines). Widths in font_j24x24.abf advance units (our line shows the font at ~0.75 px per unit).
Measured (t05): the game breaks a line once it passes ~452-461 units -> we keep lines <= WIDTH.
usage: python -X utf8 -I tools/subwrap.py "English text"     (prints the wrapped lines and widths)
Import: from subwrap import wrap, width"""
import os, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "work", "bundles", "data", "298b6000", "data", "font", "font_j24x24", "font_j24x24.abf")
WIDTH, LINES = 440, 2
_adv = None

def adv():
    global _adv
    if _adv is None:
        d = open(FONT, "rb").read(); i = d.index(b"BFNTCBLK"); size, = struct.unpack(">I", d[i + 8:i + 12]); _adv = {}
        for k in range(i + 16, i + 16 + size - 15, 32):
            _adv[struct.unpack(">I", d[k:k + 4])[0]] = struct.unpack(">h", d[k + 16:k + 18])[0]
    return _adv

def width(s):
    a = adv(); return sum(a.get(ord(c), 24) for c in s)

def wrap(text, w=WIDTH):
    """-> list of lines. "\\n" in the text forces a break. Words are kept whole; text without spaces
    (Japanese) is broken between characters."""
    out = []
    for para in text.replace("\\n", "\n").split("\n"):
        units = para.split(" ") if " " in para else list(para)
        sep = " " if " " in para else ""
        line = ""
        for u in units:
            cand = line + sep + u if line else u
            if line and width(cand) > w: out.append(line); line = u
            else: line = cand
        out.append(line)
    return out

if __name__ == "__main__":
    for ln in wrap(sys.argv[1]): print(f"{width(ln):4d}  {ln}")
