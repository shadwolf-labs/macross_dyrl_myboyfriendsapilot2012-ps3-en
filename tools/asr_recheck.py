"""Second Whisper listen on subtitle lines that the first pass heard no speech under.
step 1 (cut):   python -X utf8 tools/asr_recheck.py cut    -> work/asr2/R###.wav + work/asr2/stretches.json
step 2 (check): python -X utf8 tools/asr_recheck.py check  -> per-line report from work/asr2/*.srt"""
import json, re, subprocess, sys, glob, os
EV = 'work/subs/test2_events.json'; ASR = 'work/asr/main_00000_16k.srt'; OUT = 'work/asr2'
FLAC = 'work/film/main_00000_16k.flac'
def t(h, m, s): return int(h) * 3600 + int(m) * 60 + float(s.replace(',', '.'))
def srt(path, off=0.0):
    txt = open(path, encoding='utf-8').read()
    return [(t(*g[:3]) + off, t(*g[3:6]) + off, g[6]) for g in
            (m.groups() for m in re.finditer(r"(\d+):(\d+):([\d,]+)\s*-->\s*(\d+):(\d+):([\d,]+)\r?\n(.*)", txt))]
def heard(e, sp): return sum(max(0, min(e['end'], y) - max(e['start'], x)) for x, y, _ in sp)
ev = json.load(open(EV, encoding='utf-8'))
if sys.argv[1] == 'cut':
    sp = srt(ASR); miss = [e for e in ev if heard(e, sp) < 0.3]
    st = []
    for e in miss:
        if st and e['start'] - st[-1][1] < 15: st[-1][1] = e['end']
        else: st.append([e['start'], e['end']])
    st = [[max(0, a - 5), b + 5] for a, b in st]
    for i, (a, b) in enumerate(st):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.2f}', '-t', f'{b - a:.2f}', '-i', FLAC,
                        '-ac', '1', '-ar', '16000', f'{OUT}/R{i:03d}.wav'], check=True)
    json.dump(st, open(f'{OUT}/stretches.json', 'w'))
    print(len(miss), 'lines,', len(st), 'stretches,', round(sum(b - a for a, b in st)), 's audio')
else:
    st = json.load(open(f'{OUT}/stretches.json'))
    sp = []
    for i, (a, b) in enumerate(st):
        for f in glob.glob(f'{OUT}/**/R{i:03d}*.srt', recursive=True): sp += srt(f, a)
    old = srt(ASR); miss = [e for e in ev if heard(e, old) < 0.3]
    still = [e for e in miss if heard(e, sp) < 0.3]
    print('unconfirmed before', len(miss), '-> now confirmed', len(miss) - len(still), ', still unheard', len(still))
    for e in still:
        m, s = divmod(e['start'], 60)
        print(f"{int(m):3d}:{s:04.1f} {e['text'][:70]!r}")
