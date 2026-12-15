"""Program (EBOOT) text: translation jobs and checks.
usage: python -X utf8 -I tools/ebootjob.py make     -> work/text_game/jobs/eboot_<n>.json (to translate)
       python -X utf8 -I tools/ebootjob.py check    -> checks every work/text_game/en/eboot_*.json
       python -X utf8 -I tools/ebootjob.py wrap     -> re-breaks lines of the English files to the boxes (BOX)
Job entries: {key, ja, bytes (limit for the English in UTF-8), w (width of each Japanese line in font units),
m30 (Macross 30's English for the identical Japanese string, if any; names still to be changed to ours)}.
English files: {key: "English"}; "\\n" = line break as in the Japanese. Keys left out keep the Japanese.
Checks: UTF-8 bytes <= limit (hard: the string is replaced in place), the same printf codes (%s %d ...) in the same
order (hard: the program fills them in), and each English line no wider than the widest Japanese line (warning:
the box was made for the Japanese; to confirm in the game); multi-line texts (Japanese has line breaks) are
checked against the measured box widths instead (BOX; the game breaks lines inside words when they are wider)."""
import glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from subwrap import width
from fontword import WORD_SPEC
M30 = r"C:\Users\Tim\Downloads\claude\Macross 30 PS3"
JOBS = os.path.join(ROOT, "work", "text_game", "jobs"); EN = os.path.join(ROOT, "work", "text_game", "en")
FMT = re.compile(r"%[-0-9.]*(?:ll|l)?[sdufxXc]")

def ja_entries():
    return json.load(open(os.path.join(ROOT, "work", "script_ja", "eboot.json"), encoding="utf-8"))

def m30_map():
    ja = {o["key"]: o["ja"] for o in json.load(open(os.path.join(M30, "work", "script_ja", "eboot.json"), encoding="utf-8"))}
    m = {}
    for f in sorted(glob.glob(os.path.join(M30, "script", "en", "jobs", "eboot_*.json"))):
        for k, v in json.load(open(f, encoding="utf-8")).items():
            if not k.startswith("_") and k in ja: m[ja[k]] = v
    return m

# Measured in the game (test t10, 2026-12-12; font units of font_j24x24): the game breaks a line inside a word
# once it passes the box. Mission briefing box ~395 (breaks after 390-393); character profile, unit/arms info
# and control help boxes ~510 (break after 504-512).
BRIEFING = (0x69df58, 0x69f480); BRIEF_W, BOX_W = 380, 495
END = (".", "!", "?", ")", "」", ":")

def box(key, ja):
    """Line width for a multi-line text (None: single-line label, left alone)."""
    if "\\n" not in ja and "￥ｎ" not in ja: return None
    return BRIEF_W if BRIEFING[0] <= int(key[2:], 16) < BRIEFING[1] else BOX_W

def prose(key, ja):
    """Running text whose lines may be re-flowed (joined, then broken again): mission briefings, character
    profiles, mecha stories (first "●name" line kept), control help. Everything else (weapon name + text, song
    credits, stats, dialogs, loadout lists) only has over-long lines split."""
    k = int(key[2:], 16)
    if BRIEFING[0] <= k < BRIEFING[1] or key in ("E_06a1af8", "E_06a1cb0"): return True
    if ja.startswith("●") and "メイン武装：" not in ja and not ja.startswith("●通常装備"): return True
    return 0x69cb80 <= k < 0x69df58 and len(ja) > 60     # character profiles (names in between are short)

def rewrap(text, w, flow):
    src = text.split("\\n"); paras = []
    for ln in src:
        if flow and paras and paras[-1] and ln and not paras[-1].rstrip().endswith(END) and not ln.startswith(("●", "(")) \
                and not (len(paras) == 1 and paras[0].startswith("●")):
            paras[-1] = paras[-1].rstrip() + " " + ln.lstrip()
        else: paras.append(ln)
    out = []
    for p in paras:
        line = ""
        for word in p.split(" "):
            cand = f"{line} {word}" if line else word
            if line and width(cand) > w: out.append(line); line = word
            else: line = cand
        out.append(line)
    return "\\n".join(out)

def wrap_files():
    ja = {e["key"]: e["ja"] for e in ja_entries()}; n = 0
    for f in sorted(glob.glob(os.path.join(EN, "eboot_*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        for k, v in d.items():
            if k.startswith("_") or k not in ja or not box(k, ja[k]): continue
            new = rewrap(v, box(k, ja[k]), prose(k, ja[k]))
            if new != v: d[k] = new; n += 1
        json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(n, "texts re-wrapped")

def lines(s): return s.replace("\\n", "\n").replace("￥ｎ", "\n").split("\n")

def make():
    os.makedirs(JOBS, exist_ok=True); m = m30_map(); out = []
    for e in ja_entries():
        j = dict(key=e["key"], ja=e["ja"], bytes=e["bytes"], w=[width(l) for l in lines(e["ja"])])
        if e["ja"] in m: j["m30"] = m[e["ja"]]
        out.append(j)
    # two halves for two translators, split between records
    half = len(out) // 2
    for n, part in enumerate((out[:half], out[half:]), 1):
        json.dump(part, open(os.path.join(JOBS, f"eboot_{n}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"eboot_{n}.json: {len(part)} strings, {sum('m30' in p for p in part)} with Macross 30 English")

def check_one(e, en):
    hard, warn = [], []
    if en in WORD_SPEC:                               # drawn as one font picture (tools/fontword.py)
        en = WORD_SPEC[en][0]; return ([] if len(en.encode()) <= e["bytes"] else ["word glyph too long"]), []
    b = len(en.replace("\\n", "\n").encode())
    if b > e["bytes"]: hard.append(f"{b} bytes > {e['bytes']}")
    if FMT.findall(e["ja"]) != FMT.findall(en): hard.append(f"codes {FMT.findall(e['ja'])} -> {FMT.findall(en)}")
    jw = box(e["key"], e["ja"]) or max(width(l) for l in lines(e["ja"]))
    for l in lines(en):
        if width(l) > jw: warn.append(f"line {width(l)} wide > {jw}: {l[:50]}")
    return hard, warn

def check():
    ja = {e["key"]: e for e in ja_entries()}; nh = nw = n = 0
    for f in sorted(glob.glob(os.path.join(EN, "eboot_*.json"))):
        for k, v in json.load(open(f, encoding="utf-8")).items():
            if k.startswith("_"): continue
            n += 1
            if k not in ja: print(f"{os.path.basename(f)} {k}: unknown key"); nh += 1; continue
            hard, warn = check_one(ja[k], v)
            for h in hard: print(f"ERROR {k}: {h}"); nh += 1
            for w in warn: print(f"warn  {k}: {w}"); nw += 1
    print(f"{n} strings checked: {nh} errors, {nw} width warnings")
    return nh == 0

if __name__ == "__main__":
    if sys.argv[1:] == ["make"]: make()
    elif sys.argv[1:] == ["wrap"]: wrap_files()
    elif sys.argv[1:] == ["check"]: sys.exit(0 if check() else 1)
    else: print(__doc__)
