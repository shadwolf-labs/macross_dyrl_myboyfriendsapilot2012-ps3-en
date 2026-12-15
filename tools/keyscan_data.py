"""Key check, data side (DECISIONS 16): every translated program string whose Japanese also occurs in an extracted game
data file (work/data, work/bundles, work/init; UTF-8, Shift-JIS, UTF-16). Writes work/keyscan/hits.json.
Then tools/keyscan_exact.py keeps the whole-word, non-comment hits. Run from the project folder:
python -X utf8 -I tools/keyscan_data.py"""
# For every translated program string: is its Japanese text also in a game data file? (data keys must match)
import json, glob, os, sys
ROOT = "."
ja = json.load(open("work/script_ja/eboot.json", encoding="utf-8"))
en = {}
for f in sorted(glob.glob("work/text_game/en/eboot_*.json")):
    en.update({k: v for k, v in json.load(open(f, encoding="utf-8")).items() if not k.startswith("_")})
skip = {".gtf", ".fnt", ".nub", ".at3", ".vad", ".dds", ".mdl", ".anm", ".tga", ".VIX", ".dae"}
files = [p for r in ("work/data/data", "work/bundles", "work/init") for p in glob.glob(r + "/**/*", recursive=True) if os.path.isfile(p) and os.path.splitext(p)[1] not in skip]
blobs = {p: open(p, "rb").read() for p in files}
print(len(files), "files", file=sys.stderr)
out = []
for e in ja:
    k = e["key"]
    if k not in en or en[k] == e["ja"]: continue
    t = e["ja"].replace("\\n", "\n")
    encs = {}
    for name in ("utf-8", "cp932", "utf-16-be", "utf-16-le"):
        try: encs[name] = t.encode(name)
        except Exception: pass
    hits = []
    for p, d in blobs.items():
        for name, b in encs.items():
            i = d.find(b)
            if i >= 0:
                n = d.count(b)
                ctx = d[max(0, i - 40):i + len(b) + 40]
                try: c = ctx.decode("utf-8" if name == "utf-8" else name, "replace")
                except Exception: c = repr(ctx)
                hits.append((os.path.relpath(p, "work"), name, n, c.replace("\n", "\\n").replace("\r", "")))
    if hits: out.append({"key": k, "ja": e["ja"], "en": en[k], "hits": hits})
json.dump(out, open("work/keyscan/hits.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for o in out:
    files = sorted({h[0] for h in o["hits"]})
    print(o["key"], o["ja"], "->", o["en"], "|", len(files), "files:", ", ".join(files[:4]), "..." if len(files) > 4 else "")
