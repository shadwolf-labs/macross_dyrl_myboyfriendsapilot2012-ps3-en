"""Several Whisper models on the film lines that no pass has heard yet (method from Macross 30, one job at a time).
cut:   python -X utf8 tools/asr_multi.py cut    -> work/asr3/clips/M###.wav + stretches.json + lines.json
run:   bash work/asr3/run_all.sh (written by cut): 4 models x VAD on/off, each waits for no other Whisper
check: python -X utf8 tools/asr_multi.py check  -> per line: how many runs heard speech under it, and what"""
import json, re, subprocess, sys, glob, os
EV = 'work/subs/test2_events.json'; OUT = 'work/asr3'; FLAC = 'work/film/main_00000_16k.flac'
EXE = 'D:/Claude/SubtitleEdit-Windows-x64/SpeechToText/Purfview-Faster-Whisper-XXL/faster-whisper-xxl.exe'
MODELS = ['large-v3', 'large-v3-turbo', 'medium', 'large-v2']
def t(h, m, s): return int(h) * 3600 + int(m) * 60 + float(s.replace(',', '.'))
def srt(path, off=0.0):
    txt = open(path, encoding='utf-8').read()
    return [(t(*g[:3]) + off, t(*g[3:6]) + off, g[6]) for g in
            (m.groups() for m in re.finditer(r"(\d+):(\d+):([\d,]+)\s*-->\s*(\d+):(\d+):([\d,]+)\r?\n(.*)", txt))]
def heard(e, sp): return sum(max(0, min(e['end'], y) - max(e['start'], x)) for x, y, _ in sp)
ev = json.load(open(EV, encoding='utf-8'))
if sys.argv[1] == 'cut':
    sp = srt('work/asr/main_00000_16k.srt')
    st2 = json.load(open('work/asr2/stretches.json'))
    for i, (a, b) in enumerate(st2):
        for f in glob.glob(f'work/asr2/R{i:03d}.srt'): sp += srt(f, a)
    miss = [e for e in ev if heard(e, sp) < 0.3]
    # also every line the asr2 check still listed (it judged asr2 alone), so nothing is skipped
    r = subprocess.run([sys.executable, '-X', 'utf8', 'tools/asr_recheck.py', 'check'], capture_output=True,
                       text=True, encoding='utf-8').stdout
    starts = {round(float(m) * 60 + float(s_), 1) for m, s_ in re.findall(r'^\s*(\d+):([\d.]+) ', r, re.M)}
    miss = sorted({id(e): e for e in miss + [e for e in ev if round(e['start'], 1) in starts]}.values(),
                  key=lambda e: e['start'])
    st = []
    for e in miss:
        if st and e['start'] - st[-1][1] < 10: st[-1][1] = e['end']
        else: st.append([e['start'], e['end']])
    st = [[max(0, a - 4), b + 4] for a, b in st]
    os.makedirs(f'{OUT}/clips', exist_ok=True)
    for i, (a, b) in enumerate(st):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.2f}', '-t', f'{b - a:.2f}', '-i', FLAC,
                        '-ac', '1', '-ar', '16000', f'{OUT}/clips/M{i:03d}.wav'], check=True)
    json.dump(st, open(f'{OUT}/stretches.json', 'w')); json.dump(miss, open(f'{OUT}/lines.json', 'w'))
    with open(f'{OUT}/run_all.sh', 'w', newline='\n') as f:
        f.write('cd "D:/Claude/Macross DYRL PS3/work/asr3/clips"\n')
        for m in MODELS:
            for vad in ('True', 'False'):
                d = f'../out_{m}_vad{vad}'
                f.write(f'until ! tasklist | grep -qi faster-whisper; do sleep 30; done\nmkdir -p {d}\n'
                        f'"{EXE}" M*.wav -l ja -m {m} --compute_type float32 --vad_filter {vad} -o {d} -f srt '
                        f'--beep_off > {d}/log.txt 2>&1; echo "{m} vad={vad} exit $? $(ls {d}/*.srt | wc -l) files"\n')
    print(len(miss), 'lines,', len(st), 'clips,', round(sum(b - a for a, b in st)), 's audio')
else:
    st = json.load(open(f'{OUT}/stretches.json')); miss = json.load(open(f'{OUT}/lines.json'))
    runs = {}
    for d in sorted(glob.glob(f'{OUT}/out_*')):
        sp = []
        for i, (a, b) in enumerate(st):
            for f in glob.glob(f'{d}/M{i:03d}.srt'): sp += srt(f, a)
        runs[os.path.basename(d)[4:]] = sp
    print('runs:', len(runs), list(runs))
    ok = 0
    for e in miss:
        hits = [(k, ' / '.join(s for x, y, s in sp if min(e['end'], y) - max(e['start'], x) > 0.1))
                for k, sp in runs.items() if heard(e, sp) >= 0.3]
        ok += bool(hits); m, s = divmod(e['start'], 60)
        print(f"{int(m):3d}:{s:04.1f} [{len(hits)}/{len(runs)}] {e['text'][:55]!r}")
        for k, txt in hits[:3]: print(f"        {k}: {txt[:70]}")
    print('heard by at least one run:', ok, 'of', len(miss))
