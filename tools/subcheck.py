"""Check a game subtitle translation file against its job: every clip present, every page fits (2 lines,
tools/subwrap.py), pages well formed (start times rising, first 0, inside the clip), reading speed.
usage: python -X utf8 -I tools/subcheck.py JOB.json EN.json"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from subwrap import wrap, LINES

def check(job, en):
    probs = []
    names = [e["name"] for e in job]; sec = {e["name"]: e["sec"] for e in job}
    for n in names:
        if n not in en: probs.append(f"{n}: missing"); continue
        v = en[n]
        if v == "": continue
        pages = [[0, v]] if isinstance(v, str) else v
        if not isinstance(pages, list) or not all(isinstance(p, list) and len(p) == 2 for p in pages):
            probs.append(f"{n}: bad format"); continue
        if pages[0][0] != 0: probs.append(f"{n}: first page must start at 0")
        for i, (st, text) in enumerate(pages):
            if i and st <= pages[i - 1][0]: probs.append(f"{n}: page {i + 1} start not after page {i}")
            if st >= sec[n]: probs.append(f"{n}: page {i + 1} starts after the clip ends ({sec[n]} s)")
            if not text.strip(): probs.append(f"{n}: page {i + 1} empty")
            lines = wrap(text)
            if len(lines) > LINES: probs.append(f"{n}: page {i + 1} needs {len(lines)} lines: {lines}")
        chars = sum(len(t) for _, t in pages)
        if chars / max(sec[n] + 0.5, 1.5) > 25: probs.append(f"{n}: fast to read ({chars} chars in {sec[n]} s)")
    for n in en:
        if n not in sec: probs.append(f"{n}: not in this job")
    return probs

if __name__ == "__main__":
    job = json.load(open(sys.argv[1], encoding="utf-8")); en = json.load(open(sys.argv[2], encoding="utf-8"))
    p = check(job, en)
    print("\n".join(p) if p else "OK"); print(f"{len(job)} clips, {len(p)} problems")
