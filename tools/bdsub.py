"""English Blu-ray subtitles (PG) for the film, as an OUT-OF-MUX sub-path: the film stream 00000.m2ts is not
touched; a new small stream 00005.m2ts (+ 00005.clpi) carries the subtitle pictures and the playlists 00000.mpls
and 00001.mpls get a second sub-path (type 5, synchronous) and an English PG entry in their STN tables.
Modelled on the disc's own pop-up menu side stream 00003.m2ts/.clpi (see NOTES.md).

Input: events JSON = list of {"start": s, "end": s, "text": "...", "pos": "bottom"|"top"} in seconds of the
00000.mpls timeline (0 = film clock 1:10:00.00 = PTS 378,000,000).
usage: python -X utf8 tools/bdsub.py EVENTS.json OUTDIR [--preview N]
Writes OUTDIR/BDMV/{STREAM/00005.m2ts, CLIPINF/00005.clpi, PLAYLIST/00000.mpls, PLAYLIST/00001.mpls} (+ BACKUP
copies of clpi/mpls) and OUTDIR/preview/*.png for the first N display sets."""
import json, os, struct, sys, zlib
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(__file__), "..")
DISC = os.path.join(ROOT, "work", "disc", "BDMV")
FILM_PTS0 = 378_000_000          # 90 kHz PTS at 00000.mpls IN (1:10:00.00)
FILM_PTS1 = 999_298_176          # 90 kHz PTS at 00000.mpls OUT (3:05:03.31)
PG_PID, PCR_PID, PMT_PID, SIT_PID = 0x1200, 0x1001, 0x0100, 0x001F
CLIP = "00005"
W, H = 1920, 1080
FONT = r"C:\Windows\Fonts\arialbd.ttf"
FONT_SIZE, STROKE = 52, 4
LINE_GAP = 8
MAX_TEXT_W = 1500
BOTTOM_Y, TOP_Y = 1000, 60          # baseline area: bottom block ends at BOTTOM_Y; top block starts at TOP_Y
TS_SPACING = 846                    # 27 MHz ticks between source packets (6,000,000 bytes/s, as the disc)

# ---------------------------------------------------------------- rendering
_font = None
def font():
    global _font
    if _font is None: _font = ImageFont.truetype(FONT, FONT_SIZE)
    return _font

def wrap(text):
    out = []
    for para in text.split("\n"):
        words, line = para.split(), ""
        for w_ in words:
            t = (line + " " + w_).strip()
            if font().getlength(t) > MAX_TEXT_W and line:
                out.append(line); line = w_
            else:
                line = t
        out.append(line)
    return [l for l in out if l]

def render(lines):
    """-> (RGBA image cropped to content, x, y offset within the block box)"""
    f = font(); asc, desc = f.getmetrics(); lh = asc + desc + LINE_GAP
    widths = [int(f.getlength(l)) for l in lines]
    bw = max(widths) + 2 * STROKE + 4; bh = lh * len(lines) + 2 * STROKE
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        x = (bw - widths[i]) // 2
        d.text((x, STROKE + i * lh), l, font=f, fill=(255, 255, 255, 255), stroke_width=STROKE, stroke_fill=(0, 0, 0, 255))
    bb = im.getbbox() or (0, 0, 2, 2)
    # object sizes must be >= 8 and even-friendly; keep simple
    x0, y0, x1, y1 = bb
    return im.crop((x0, y0, max(x1, x0 + 8), max(y1, y0 + 8)))

def quantize(im):
    """RGBA (white text, black outline) -> (indices bytes, palette list of (Y,Cr,Cb,A)). Index 0 = transparent."""
    px = im.load(); w, h = im.size
    levels = {}
    idx = bytearray(w * h)
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 8: continue
            lum = (r + g + b) // 3
            key = (lum >> 4, a >> 4)          # 16 grey x 16 alpha levels
            if key not in levels: levels[key] = len(levels) + 1
            idx[y * w + x] = levels[key]
    assert len(levels) < 255, len(levels)
    pal = [(0, 16, 128, 128, 0)]
    for (l, a), i in levels.items():
        v = (l << 4) | 8; Y = 16 + v * 219 // 255
        pal.append((i, Y, 128, 128, min(255, (a << 4) | 15)))
    return bytes(idx), pal

def rle(idx, w, h):
    out = bytearray()
    for y in range(h):
        row = idx[y * w:(y + 1) * w]; x = 0
        while x < w:
            c = row[x]; n = 1
            while x + n < w and row[x + n] == c and n < 16383: n += 1
            if c == 0:
                out += bytes([0, n]) if n < 64 else bytes([0, 0x40 | (n >> 8), n & 0xFF])
            elif n < 3:
                out += bytes([c]) * n
            else:
                out += bytes([0, 0x80 | n, c]) if n < 64 else bytes([0, 0xC0 | (n >> 8), n & 0xFF, c])
            x += n
        out += b"\x00\x00"
    return bytes(out)

# ---------------------------------------------------------------- PG segments
def seg(t, payload): return bytes([t]) + struct.pack(">H", len(payload)) + payload

def display_set(comp_no, objects, palette_ver, epoch_start, windows):
    """objects: list of (obj_id, win_id, x, y, w, h, rle, palette) (palette shared: merged by caller).
    -> list of (segment_type, bytes) in decode order."""
    segs = []
    pcs = struct.pack(">HHBHBBBB", W, H, 0x10, comp_no, 0x80 if epoch_start else 0x00, 0, 0, len(objects))
    for oid, wid, x, y, w, h, _, _ in objects:
        pcs += struct.pack(">HBBHH", oid, wid, 0, x, y)
    segs.append((0x16, seg(0x16, pcs)))
    wds = bytes([len(windows)]) + b"".join(struct.pack(">BHHHH", *win) for win in windows)
    segs.append((0x17, seg(0x17, wds)))
    if objects:
        pal = {}
        for o in objects:
            for e in o[7]: pal[e[0]] = e
        pds = bytes([0, palette_ver]) + b"".join(bytes([i, Y, Cr, Cb, A]) for i, Y, Cr, Cb, A in sorted(pal.values()))
        segs.append((0x14, seg(0x14, pds)))
        for oid, wid, x, y, w, h, data, _ in objects:
            first = struct.pack(">HH", w, h) + data
            total = len(first)
            chunks, pos, MAXC = [], 0, 65500
            while pos < total:
                chunks.append(first[pos:pos + MAXC]); pos += MAXC
            for k, ch in enumerate(chunks):
                flag = (0x80 if k == 0 else 0) | (0x40 if k == len(chunks) - 1 else 0)
                head = struct.pack(">HBB", oid, 0, flag)
                if k == 0: head += struct.pack(">I", total)[1:]
                segs.append((0x15, seg(0x15, head + ch)))
    segs.append((0x80, seg(0x80, b"")))
    return segs

# ---------------------------------------------------------------- transport stream
def crc32_mpeg(d):
    crc = 0xFFFFFFFF
    for b in d:
        crc ^= b << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) if crc & 0x80000000 else (crc << 1)
            crc &= 0xFFFFFFFF
    return crc

def psi_packet(pid, table, cc):
    sec = table + struct.pack(">I", crc32_mpeg(table))
    p = bytes([0x47, 0x40 | (pid >> 8), pid & 0xFF, 0x10 | (cc & 15), 0]) + sec
    return p + b"\xFF" * (188 - len(p))

PAT = bytes([0x00, 0xB0, 0x11, 0x00, 0x00, 0xC1, 0x00, 0x00, 0x00, 0x00, 0xE0, 0x1F, 0x00, 0x01, 0xE1, 0x00])
def pmt():
    prog_info = bytes([0x05, 0x04]) + b"HDMV" + bytes([0x88, 0x04, 0x0F, 0xFF, 0xFF, 0xFC])
    es = bytes([0x90, 0xE0 | (PG_PID >> 8), PG_PID & 0xFF, 0xF0, 0x00])
    body = struct.pack(">HBBBH H", 0x0001, 0xC1, 0, 0, 0xE000 | PCR_PID, 0xF000 | len(prog_info)) + prog_info + es
    return bytes([0x02, 0xB0 | ((len(body) + 4) >> 8), (len(body) + 4) & 0xFF]) + body

def pcr_packet(pcr27, cc):
    base, ext = pcr27 // 300, pcr27 % 300
    af = bytes([0x10]) + struct.pack(">IH", (base >> 1) & 0xFFFFFFFF, ((base & 1) << 15) | 0x7E00 | ext)
    p = bytes([0x47, PCR_PID >> 8, PCR_PID & 0xFF, 0x20 | (cc & 15), 183]) + af
    return p + b"\xFF" * (188 - len(p))

def pts_bytes(marker, t):
    return bytes([(marker << 4) | (((t >> 30) & 7) << 1) | 1, (t >> 22) & 0xFF, (((t >> 15) & 0x7F) << 1) | 1,
                  (t >> 7) & 0xFF, ((t & 0x7F) << 1) | 1])

def pes_packets(payload, pts, dts, cc):
    if dts is not None and dts != pts:
        hdr = bytes([0x81, 0xC0, 10]) + pts_bytes(3, pts) + pts_bytes(1, dts)
    else:
        hdr = bytes([0x81, 0x80, 5]) + pts_bytes(2, pts)
    pes = b"\x00\x00\x01\xBD" + struct.pack(">H", len(hdr) + len(payload)) + hdr + payload
    out, pos, first = [], 0, True
    while pos < len(pes):
        chunk = pes[pos:pos + 184]
        if len(chunk) < 184:
            stuff = 184 - len(chunk)
            af = bytes([stuff - 1]) + (bytes([0]) + b"\xFF" * (stuff - 2) if stuff > 1 else b"")
            p = bytes([0x47, (0x40 if first else 0) | (PG_PID >> 8), PG_PID & 0xFF, 0x30 | (cc & 15)]) + af + chunk
        else:
            p = bytes([0x47, (0x40 if first else 0) | (PG_PID >> 8), PG_PID & 0xFF, 0x10 | (cc & 15)]) + chunk
        assert len(p) == 188
        out.append(p); pos += 184; first = False; cc += 1
    return out, cc

# ---------------------------------------------------------------- building
def build_display_sets(events):
    """Time slices -> display sets: [(t_seconds, [objects]), ...]; an empty list = clear."""
    cuts = sorted({round(e["start"], 3) for e in events} | {round(e["end"], 3) for e in events})
    slices = []
    for a, b in zip(cuts, cuts[1:]):
        act = [e for e in events if e["start"] <= a + 1e-6 and e["end"] >= b - 1e-6]
        key = tuple(sorted((e["pos"], e["text"]) for e in act))
        if slices and slices[-1][1] == key: continue
        slices.append((a, key))
    if slices: slices.append((cuts[-1], ()))
    # drop slices shorter than 3 frames (the following one replaces them)
    clean = []
    for i, (t, key) in enumerate(slices):
        nxt = slices[i + 1][0] if i + 1 < len(slices) else None
        if key and nxt is not None and nxt - t < 0.125: continue
        if clean and clean[-1][1] == key: continue
        clean.append((t, key))
    return clean

def objects_for(key, cache):
    objs = []
    for wid, pos in enumerate(("top", "bottom")):
        texts = [t for p, t in key if p == pos]
        if not texts: continue
        lines = []
        for t in texts: lines += wrap(t)
        ck = (pos, tuple(lines))
        if ck not in cache:
            im = render(lines); idx, pal = quantize(im); w, h = im.size
            cache[ck] = (im, rle(idx, w, h), pal)
        im, data, pal = cache[ck]; w, h = im.size
        x = (W - w) // 2
        y = TOP_Y if pos == "top" else BOTTOM_Y - h
        objs.append([wid, wid, x, y, w, h, data, pal, im])
    # palettes: the two objects share one palette: offset the second's indices
    if len(objs) == 2 and objs[1][7]:
        off = max(e[0] for e in objs[0][7])
        shift = {e[0]: e[0] + off for e in objs[1][7] if e[0]}
        assert off + len(shift) < 255
        o = objs[1]; idx_im = o[8]
        idx, pal = quantize(idx_im)
        idx = bytes(shift.get(b, b) if b else 0 for b in idx)
        o[6] = rle(idx, o[4], o[5]); o[7] = [(shift[i], Y, Cr, Cb, A) if i else (0, Y, Cr, Cb, A) for i, Y, Cr, Cb, A in pal]
    return [tuple(o[:8]) for o in objs], [o[8] for o in objs]

def build(events, outdir, preview=0):
    sets = build_display_sets(events)
    cache = {}; packets = []   # (ats27, 188 bytes)
    cc = {PG_PID: 0, PCR_PID: 0, 0: 0, PMT_PID: 0}
    comp = 0; pal_ver = 0
    ds_list = []
    for t, key in sets:
        objs, ims = objects_for(key, cache)
        pts = FILM_PTS0 + round(t * 90000)
        ds_list.append((pts, objs, ims, t))
    os.makedirs(os.path.join(outdir, "preview"), exist_ok=True)
    first_pts = ds_list[0][0] if ds_list else FILM_PTS0
    t0 = FILM_PTS0 - 90000            # sub-TS clock covers the whole film: 1 s before IN to 1 s after OUT
    last_t = None; n_prev = 0
    sched = []                        # (ats_27 desired, kind, data)
    prev_end = None
    windows = []
    for k, (pts, objs, ims, t) in enumerate(ds_list):
        if objs: windows = [(o[1], o[2], o[3], o[4], o[5]) for o in objs]
        segs = display_set(comp & 0xFFFF, objs, pal_ver & 0xFF, bool(objs), windows)
        comp += 1; pal_ver = 0
        pix = sum(o[4] * o[5] for o in objs)
        dec = 90000 * 8 * pix // 128_000_000 + 1      # object decode time at 128 Mbit/s
        draw = 90000 * 8 * W * H // 1_600_000_000 + 1  # worst-case graphics plane clear
        dts = pts - dec - draw - 900
        if prev_end is not None and dts <= prev_end: dts = prev_end + 1
        assert dts < pts, (t, "display sets too close")
        for typ, b in segs:
            if typ in (0x16, 0x17): s_pts, s_dts = pts, dts
            elif typ == 0x14: s_pts = s_dts = dts
            elif typ == 0x15: s_pts, s_dts = dts + dec, dts
            else: s_pts = s_dts = dts + dec
            sched.append((s_dts, s_pts, b))
        prev_end = pts
        if preview and n_prev < preview and objs:
            frame = Image.new("RGB", (W, H), (40, 60, 90))
            for o, im in zip(objs, ims): frame.paste(im, (o[2], o[3]), im)
            frame.save(os.path.join(outdir, "preview", f"{n_prev:03d}_{t:08.2f}.png")); n_prev += 1
    # arrival: each PES 0.5 s before its DTS, packets spaced >= TS_SPACING; PCR every 0.1 s; PAT/PMT every 1 s
    out = []
    ats = (t0 - 90000) * 300 if sched else 0
    def emit(p, at):
        nonlocal ats
        ats = max(ats + TS_SPACING, at)
        out.append((ats, p))
    emit(psi_packet(0, PAT, cc[0]), ats); cc[0] += 1
    emit(psi_packet(PMT_PID, pmt(), cc[PMT_PID]), ats); cc[PMT_PID] += 1
    next_pcr = ats; next_psi = ats + 27_000_000
    def fill_until(target):
        nonlocal next_pcr, next_psi
        while min(next_pcr, next_psi) <= target:
            if next_psi <= next_pcr:
                emit(psi_packet(0, PAT, cc[0]), next_psi); cc[0] += 1
                emit(psi_packet(PMT_PID, pmt(), cc[PMT_PID]), next_psi); cc[PMT_PID] += 1
                next_psi += 27_000_000
            else:
                a = max(next_pcr, ats + TS_SPACING)
                emit(pcr_packet(a, cc[PCR_PID]), a); next_pcr = a + 2_700_000
    for s_dts, s_pts, b in sched:
        want = (s_dts - 45000) * 300
        fill_until(want)
        pk, cc[PG_PID] = pes_packets(b, s_pts, s_dts, cc[PG_PID])
        for p in pk:
            if next_pcr <= ats + TS_SPACING:
                a = ats + TS_SPACING; emit(pcr_packet(a, cc[PCR_PID]), a); next_pcr = a + 2_700_000
            emit(p, max(want, ats))
            assert ats < s_dts * 300, ("PES arrives after its DTS", s_dts / 90000)
    fill_until((FILM_PTS1 + 90000) * 300)
    late = [1 for s_dts, s_pts, b in sched]  # (arrival check below)
    # pad to a 32-packet (6144-byte) aligned unit with null packets
    while len(out) % 32:
        emit(bytes([0x47, 0x1F, 0xFF, 0x10]) + b"\xFF" * 184, ats)
    m2ts = b"".join(struct.pack(">I", a & 0x3FFFFFFF) + p for a, p in out)
    for d in ("STREAM", "CLIPINF", "PLAYLIST", "BACKUP/CLIPINF", "BACKUP/PLAYLIST"):
        os.makedirs(os.path.join(outdir, "BDMV", d), exist_ok=True)
    open(os.path.join(outdir, "BDMV", "STREAM", CLIP + ".m2ts"), "wb").write(m2ts)
    pres_start = FILM_PTS0 // 2; pres_end = FILM_PTS1 // 2
    clpi = make_clpi(len(out), pres_start, pres_end)
    for d in ("CLIPINF", "BACKUP/CLIPINF"):
        open(os.path.join(outdir, "BDMV", d, CLIP + ".clpi"), "wb").write(clpi)
    for pl in ("00000", "00001"):
        new = patch_mpls(open(os.path.join(DISC, "PLAYLIST", pl + ".mpls"), "rb").read(), film_clip="00000")
        for d in ("PLAYLIST", "BACKUP/PLAYLIST"):
            open(os.path.join(outdir, "BDMV", d, pl + ".mpls"), "wb").write(new)
    print(f"{len(ds_list)} display sets, {len(cache)} pictures, {len(out)} packets = {len(m2ts)/1e6:.1f} MB")

def make_clpi(n_packets, pres_start, pres_end):
    d = bytearray(open(os.path.join(DISC, "CLIPINF", "00003.clpi"), "rb").read())
    ci = 0x28
    assert d[ci + 7] == 5
    d[ci + 7] = 7                                            # Sub TS for an out-of-mux elementary-stream sub-path
    struct.pack_into(">I", d, ci + 16, n_packets)
    si, = struct.unpack(">I", d[8:12])
    # SequenceInfo: len, res, n_atc(1), spn_atc_start(4), n_stc(1), offset_stc_id(1), stc: pcr_pid(2), spn_stc(4), start(4), end(4)
    k = si + 4 + 1 + 1 + 4 + 1 + 1
    assert struct.unpack(">H", d[k:k + 2])[0] == PCR_PID
    struct.pack_into(">II", d, k + 6, pres_start, pres_end)
    pi, = struct.unpack(">I", d[12:16])
    blob = bytes(d[pi:])
    j = blob.find(bytes([0x14, 0x00]))                       # stream PID 0x1400 -> 0x1200, IG -> PG, jpn -> eng
    assert j > 0
    j += pi
    struct.pack_into(">H", d, j, PG_PID)
    assert d[j + 3] == 0x91
    d[j + 3] = 0x90; d[j + 4:j + 7] = b"eng"
    return bytes(d)

def patch_mpls(d, film_clip):
    """Add an English PG entry (stream_entry type 2 -> sub-path 1, sub-clip 0, PID 0x1200) to every PlayItem that
    plays the film clip, and a sub-path type 5 with one SubPlayItem per such PlayItem."""
    list_pos, mark_pos, ext_pos = struct.unpack(">III", d[8:20])
    assert ext_pos == 0
    n_pi, n_sp = struct.unpack(">HH", d[list_pos + 6:list_pos + 10])
    p = list_pos + 10; items = []; new_items = []
    for i in range(n_pi):
        ln, = struct.unpack(">H", d[p:p + 2]); it = bytearray(d[p + 2:p + 2 + ln]); p += 2 + ln
        clip = it[0:5].decode(); tin, tout = struct.unpack(">II", it[12:20])
        items.append((clip, tin, tout))
        if clip == film_clip:
            stn_off = 32
            # PlayItem: clip(5) codec(4) 2 bytes flags/cc, stc(1), in(4), out(4), UO(8), flags(1), still(3) = 32 -> STN
            stn_len, = struct.unpack(">H", it[stn_off:stn_off + 2])
            counts = it[stn_off + 4:stn_off + 11]
            r = stn_off + 16
            for k in range(counts[0] + counts[1]):          # skip video + audio entries
                r += 1 + it[r]; r += 1 + it[r]
            entry = bytes([9, 0x02, 1, 0, PG_PID >> 8, PG_PID & 0xFF, 0, 0, 0, 0])
            attr = bytes([5, 0x90]) + b"eng" + b"\x00"
            it[r:r] = entry + attr
            it[stn_off + 6] += 1
            struct.pack_into(">H", it, stn_off, stn_len + len(entry) + len(attr))
        new_items.append(bytes(it))
    subpaths = d[p:mark_pos]
    spi = []
    for i, (clip, tin, tout) in enumerate(items):
        if clip != film_clip: continue
        b = CLIP.encode() + b"M2TS" + bytes([0, 0, 0, 0x02, 0]) + struct.pack(">IIHI", tin, tout, i, tin)
        spi.append(struct.pack(">H", len(b)) + b)
    sp_body = bytes([0, 5, 0, 0, 0, len(spi)]) + b"".join(spi)
    subpaths += struct.pack(">I", len(sp_body)) + sp_body
    body = b"".join(struct.pack(">H", len(x)) + x for x in new_items) + subpaths
    playlist = d[list_pos + 4:list_pos + 6] + struct.pack(">HH", n_pi, n_sp + 1) + body
    playlist = struct.pack(">I", len(playlist)) + playlist
    marks = d[mark_pos:]
    head = bytearray(d[:list_pos])
    new_mark = list_pos + len(playlist)
    struct.pack_into(">III", head, 8, list_pos, new_mark, 0)
    return bytes(head) + playlist + marks

if __name__ == "__main__":
    ev = json.load(open(sys.argv[1], encoding="utf-8"))
    pv = int(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else 0
    build(ev, sys.argv[2], pv)
