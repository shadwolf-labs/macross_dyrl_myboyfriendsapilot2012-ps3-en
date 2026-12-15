"""Hurin's .ass script -> events JSON for tools/bdsub.py.
Song lyrics ("Musical Lyrics" style) are left out (project rule: no song lyrics); Zentradi lines go to the top
(the film burns its own Japanese captions for them at the bottom). Times: shifted by a timing map
(JSON list of [from_time_in_ass, offset_seconds], piecewise; default: one offset).
usage: python -X utf8 -I tools/ass2events.py IN.ass OUT.json [--offset S | --map MAP.json] [--names NAMES.json]"""
import json, re, sys

def t2s(t):
    h, m, s = t.split(":"); return int(h) * 3600 + int(m) * 60 + float(s)

def load(path):
    ev = []
    for line in open(path, encoding="utf-8-sig"):
        if not line.startswith("Dialogue:"): continue
        f = line[len("Dialogue:"):].strip().split(",", 9)
        style, text = f[3], f[9]
        text = re.sub(r"\{[^}]*\}", "", text).replace("\\N", "\n").replace("\\n", "\n").strip()
        text = re.sub(r"[ ]{2,}", " ", text)
        ev.append({"start": t2s(f[1]), "end": t2s(f[2]), "text": text, "style": style})
    return ev

def main():
    a = sys.argv
    ev = load(a[1])
    tmap = [[0.0, float(a[a.index("--offset") + 1])]] if "--offset" in a else \
           json.load(open(a[a.index("--map") + 1])) if "--map" in a else [[0.0, 0.0]]
    names = json.load(open(a[a.index("--names") + 1], encoding="utf-8")) if "--names" in a else {}
    out = []
    for e in ev:
        if e["style"] == "Musical Lyrics": continue
        off = [o for t, o in tmap if t <= e["start"] + 1e-6][-1]
        txt = e["text"]
        for k, v in names.items(): txt = re.sub(r"\b%s\b" % re.escape(k), v, txt)
        out.append({"start": round(e["start"] + off, 3), "end": round(e["end"] + off, 3), "text": txt,
                    "pos": "top" if e["style"].startswith("Zentraedi") else "bottom", "src": round(e["start"], 3)})
    json.dump(out, open(a[2], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(out), "events")

if __name__ == "__main__":
    main()
