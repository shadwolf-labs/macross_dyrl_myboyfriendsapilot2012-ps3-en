"""Collect Whisper txt output per voice clip into work/script_ja/voice_asr.json
{name: {"ja": whole text, "segs": [[start s, end s, text], ...], "sec": clip length}} (name without .at3).
usage: python -X utf8 -I tools/voice_asr_collect.py"""
import json, os, re
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lens = json.load(open(os.path.join(root, 'work/voice_lengths.json'), encoding='utf-8'))
d = os.path.join(root, 'work/asr_voice')
LINE = re.compile(r'\[(?:(\d+):)?(\d+):(\d+\.\d+) --> (?:(\d+):)?(\d+):(\d+\.\d+)\]\s*(.*)')
def sec(h, m, s): return int(h or 0) * 3600 + int(m) * 60 + float(s)
out = {}
for name, length in sorted(lens.items()):
    p = os.path.join(d, name + '.txt'); segs = []
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8-sig'):
            m = LINE.match(ln.strip())
            if m and m.group(7).strip():
                segs.append([round(sec(*m.group(1, 2, 3)), 2), round(sec(*m.group(4, 5, 6)), 2), m.group(7).strip()])
    out[name] = {'ja': ''.join(s[2] for s in segs) or None, 'segs': segs, 'sec': length}
json.dump(out, open(os.path.join(root, 'work/script_ja/voice_asr.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
miss = [n for n, v in out.items() if not v['ja']]
multi = sum(1 for v in out.values() if len(v['segs']) > 1)
print(len(out), 'clips;', multi, 'with several sentences;', len(miss), 'empty:', miss)
