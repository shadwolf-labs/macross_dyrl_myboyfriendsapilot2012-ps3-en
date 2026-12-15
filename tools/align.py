"""Find the time shift of a subtitle script against the film, section by section, by matching WHEN people speak.
Speech times come from Whisper's .srt of the film soundtrack (text ignored). For each window of the script, try
every shift and keep the one where the script's lines overlap most with detected speech.
usage: python -X utf8 -I tools/align.py SCRIPT.ass WHISPER.srt [--win 120] [--step 30] [--lo -60] [--hi 20]
Prints: script time, best shift, score (overlap share), runner-up shift."""
import re, sys
import numpy as np

RES = 0.1  # seconds per raster cell

def t2s(h, m, s): return int(h) * 3600 + int(m) * 60 + float(s.replace(",", "."))

def ass_events(path):
    out = []
    for line in open(path, encoding="utf-8-sig"):
        if not line.startswith("Dialogue:"): continue
        f = line.split(",", 9)
        if "Lyrics" in f[3]: continue
        a = t2s(*re.match(r"(\d+):(\d+):([\d.]+)", f[1].strip()).groups())
        b = t2s(*re.match(r"(\d+):(\d+):([\d.]+)", f[2].strip()).groups())
        out.append((a, b))
    return out

def srt_events(path):
    out = []
    for m in re.finditer(r"(\d+):(\d+):([\d,]+)\s*-->\s*(\d+):(\d+):([\d,]+)", open(path, encoding="utf-8").read()):
        g = m.groups(); out.append((t2s(*g[:3]), t2s(*g[3:])))
    return out

def raster(ev, n):
    r = np.zeros(n, np.float32)
    for a, b in ev:
        i, j = int(a / RES), int(b / RES)
        r[max(i, 0):max(min(j, n), 0)] = 1
    return r

def main():
    a = sys.argv
    opt = lambda k, d: float(a[a.index(k) + 1]) if k in a else d
    win, step, lo, hi = opt("--win", 120), opt("--step", 30), opt("--lo", -60), opt("--hi", 20)
    script, speech = ass_events(a[1]), srt_events(a[2])
    n = int((max(b for _, b in script + speech) + 200) / RES)
    S, W = raster(script, n), raster(speech, n)
    shifts = np.arange(int(lo / RES), int(hi / RES) + 1)
    end = max(b for _, b in script)
    t = 0.0
    while t < end:
        i0, i1 = int(t / RES), int((t + win) / RES)
        seg = S[i0:i1]
        if seg.sum() < 50:  # under 5 s of dialogue: no estimate
            print(f"{t:7.0f}  -"); t += step; continue
        sc = []
        for k in shifts:
            j0, j1 = i0 + k, i1 + k
            if j0 < 0 or j1 > n: sc.append(0); continue
            sc.append(float((seg * W[j0:j1]).sum()) / seg.sum())
        sc = np.array(sc); b = int(sc.argmax())
        far = np.abs(shifts - shifts[b]) > 20  # runner-up at least 2 s away
        r = int(np.where(far, sc, -1).argmax())
        print(f"{t:7.0f} {shifts[b]*RES:7.1f} {sc[b]:5.2f}   2nd {shifts[r]*RES:7.1f} {sc[r]:5.2f}")
        t += step

if __name__ == "__main__":
    main()
