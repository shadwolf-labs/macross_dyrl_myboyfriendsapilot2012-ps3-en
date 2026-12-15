"""Mission unit tables (data/locate/*.csv, Shift-JIS): English display names (column 3, 表示名, shown on the HUD above
each unit and in the wingman panel). Only that column changes; every other byte stays as it was (header with
追加装備 included: it is a lookup key, DECISIONS 16). Output: work/replace/data/locate/*.csv (gamebuild.py puts
them into fileset.dat). Names: Hurin / docs/GLOSSARY.md, same as the program's own translations (DECISIONS 17).
usage: python -X utf8 -I tools/csvnames.py"""
import glob, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = {
    "一条 輝": "Hikaru Ichijo", "一条輝": "Hikaru Ichijo",
    "柿崎 速雄": "Hayao Kakizaki",
    "マクシミリアン・ジーナス": "Maximilian Jenius",
    "ロイ・フォッカー": "Roy Focker",
    "ミリア６３９": "Miria 639",
    "リン・ミンメイ": "Lynn Minmay",
    "マクロス": "Macross",
    "ゴル・ボドルザー": "Gorg Bodolza",
    "ブリタイ７０１８": "Britai 7018",
    "カムジン０３３５０": "Kamujin 03350",
    "ワレラ２５２５８": "Warera 25258",
    "ロリー２８３５６": "Loli 28356",
    "コンダ８８３３３": "Konda 88333",
}
COL = 2

def convert(raw):
    out = []; n = 0
    lines = raw.split(b"\n")
    for i, ln in enumerate(lines):
        if i == 0 or not ln.strip(): out.append(ln); continue
        cells = ln.split(b",")
        if len(cells) > COL:
            t = cells[COL].decode("cp932")
            if t in NAMES:
                cells[COL] = NAMES[t].encode("ascii"); n += 1
            else:
                assert not any(ord(c) > 0x7f for c in t), f"untranslated name {t!r}"
        out.append(b",".join(cells))
    return b"\n".join(out), n

def main():
    dst = os.path.join(ROOT, "work", "replace", "data", "locate"); os.makedirs(dst, exist_ok=True)
    total = 0
    for p in sorted(glob.glob(os.path.join(ROOT, "work", "bundles", "fileset", "*", "data", "locate", "*.csv"))):
        raw = open(p, "rb").read(); new, n = convert(raw)
        # only column 3 changed
        a, b = raw.split(b"\n"), new.split(b"\n"); assert len(a) == len(b)
        for x, y in zip(a, b):
            xs, ys = x.split(b","), y.split(b",")
            assert len(xs) == len(ys) and all(u == v for k, (u, v) in enumerate(zip(xs, ys)) if k != COL)
        open(os.path.join(dst, os.path.basename(p)), "wb").write(new); total += n
    print(f"{total} names in {len(glob.glob(os.path.join(dst, '*.csv')))} tables -> {dst}")

if __name__ == "__main__":
    main()
