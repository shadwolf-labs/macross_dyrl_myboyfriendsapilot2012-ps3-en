"""Japanese text inside the game program (work/eboot/EBOOT.elf, decrypted with `rpcs3.exe --decrypt`).
usage: python -X utf8 -I tools/ebootx.py   -> work/script_ja/eboot.json [{key "E_<hexoffset>", ja, bytes, offsets}]
Strings are replaced in place: the English (UTF-8) must not be longer in bytes than the Japanese; the rest is
filled with zero bytes. Pointers stay valid because nothing moves. Identical strings at several offsets share
one key (offsets list). Only zero-terminated strings that start after a zero byte and contain kana, or at
least two kanji, are taken (shorter hits are pieces of program code)."""
import json, os, re, struct
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ELF = os.path.join(ROOT, "work", "eboot", "EBOOT.elf")
KANA = re.compile("[぀-ヿ]"); KANJI = re.compile("[一-鿿]")

def segments(d):
    phoff = struct.unpack(">Q", d[0x20:0x28])[0]; n = struct.unpack(">H", d[0x38:0x3a])[0]; out = []
    for i in range(n):
        t, fl, off, va, pa, fs, ms, al = struct.unpack(">IIQQQQQQ", d[phoff + 56 * i:phoff + 56 * i + 56])
        if t == 1 and fs: out.append((off, off + fs))
    return out

def strings(d):
    found = {}
    for a, b in segments(d):
        for m in re.finditer(rb"(?<=\x00)[^\x00]{2,}(?=\x00)", d[a:b]):
            raw = m.group()
            try: s = raw.decode("utf-8")
            except UnicodeDecodeError: continue
            if not (KANA.search(s) or len(KANJI.findall(s)) >= 2): continue
            if re.search(r"[\x00-\x08\x0b-\x1f\x7f]", s): continue
            found.setdefault(s, []).append(a + m.start())
    return found

def main():
    d = open(ELF, "rb").read(); f = strings(d)
    out = [dict(key=f"E_{offs[0]:07x}", ja=s.replace("\n", "\\n"), bytes=len(s.encode()), offsets=offs, speaker=None, field=1)
           for s, offs in sorted(f.items(), key=lambda t: t[1][0])]
    json.dump(out, open(os.path.join(ROOT, "work", "script_ja", "eboot.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)
    print(len(out), "strings,", sum(len(o["offsets"]) for o in out), "places,", sum(len(o["ja"]) for o in out), "chars")

if __name__ == "__main__":
    main()
