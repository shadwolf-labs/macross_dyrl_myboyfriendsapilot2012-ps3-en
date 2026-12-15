"""Key check, data side, step 2: whole-word, non-comment hits from work/keyscan/hits.json (see tools/keyscan_data.py)."""
# Whole-word, non-comment occurrences of translated program strings in game data (candidate lookup keys).
import json, glob, os, re, collections
hits = json.load(open("work/keyscan/hits.json", encoding="utf-8"))
def wordch(c): return c.isalnum() or c in "_・ー－＿" or ("぀" <= c <= "ヿ") or ("一" <= c <= "鿿") or ("０" <= c <= "ｚ")
def strip(t, ext):
    if ext == ".lua":
        t = re.sub(r"--\[\[.*?\]\]", " ", t, flags=re.S); t = re.sub(r"--[^\n]*", " ", t)
    elif ext in (".tbl", ".ini", ".txt", ".csv", ".gop"):
        t = re.sub(r"//[^\n]*", " ", t); t = re.sub(r"(?m)^\s*#[^\n]*", " ", t)
    return t
cache = {}
res = collections.defaultdict(lambda: collections.defaultdict(set))
for o in hits:
    ja = o["ja"].replace("\\n", "\n")
    for f, enc, n, c in o["hits"]:
        p = os.path.join("work", f); ext = os.path.splitext(p)[1]
        if (p, enc) not in cache:
            cache[(p, enc)] = strip(open(p, "rb").read().decode(enc, "replace"), ext)
        t = cache[(p, enc)]
        for m in re.finditer(re.escape(ja), t):
            a, b = m.start(), m.end()
            if (a > 0 and wordch(t[a - 1])) or (b < len(t) and wordch(t[b])): continue
            line = t[t.rfind("\n", 0, a) + 1:t.find("\n", b)].strip()
            res[(o["key"], o["ja"], o["en"])][line[:140]].add(os.path.basename(p))
for (k, ja, en), lines in res.items():
    print("==", k, ja, "->", en)
    for l, fs in list(lines.items())[:8]: print("    ", l, "   [", ", ".join(sorted(fs)[:3]), "+%d" % (len(fs) - 3) if len(fs) > 3 else "", "]")
