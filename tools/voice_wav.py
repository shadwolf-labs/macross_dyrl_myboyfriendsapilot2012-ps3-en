"""Convert every voice clip (data/sound/voice/*.at3, ATRAC3plus) to 16 kHz mono WAV for Whisper, and record lengths.
usage: python -X utf8 -I tools/voice_wav.py  -> work/voice_wav/<name>.wav, work/voice_lengths.json {name: seconds}"""
import concurrent.futures as cf, glob, json, os, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "work", "voice_wav"); os.makedirs(OUT, exist_ok=True)
clips = {}
for p in glob.glob(os.path.join(ROOT, "work", "**", "sound", "voice", "*.at3"), recursive=True):
    clips.setdefault(os.path.basename(p)[:-4], p)
def conv(item):
    name, src = item; dst = os.path.join(OUT, name + ".wav")
    if not os.path.exists(dst):
        subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "16000", dst], check=True)
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                       capture_output=True, text=True)
    return name, float(r.stdout.strip() or 0)
with cf.ThreadPoolExecutor(12) as ex: lengths = dict(ex.map(conv, sorted(clips.items())))
json.dump(lengths, open(os.path.join(ROOT, "work", "voice_lengths.json"), "w"), indent=0, sort_keys=True)
print(len(lengths), "clips,", round(sum(lengths.values()) / 60, 1), "minutes")
