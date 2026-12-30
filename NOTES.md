# Technical notes (Macross DYRL Hybrid Pack, PS3)

## The disc image (2026-12-12)
- `Chou Jikuu Yousai Macross - Ai Oboete Imasu ka - Hybrid Pack (Japan).iso`, 45,066,813,440 bytes (BD-50),
  volume created 2012-05-28. PS3 game part is already decrypted (EBOOT.BIN reads "SCE", packs read "PIDX0",
  movies "PAMF0041"), like the Megazone/Macross 30 images. Redump check: not done yet.
- Top level: AACS/, BDMV/, CERTIFICATE/ (Blu-ray movie), PS3_GAME/, PS3_DISC.SFB, PS3_UPDATE/PS3UPDAT.PUP (256 MB
  system update), PS3_VPRM/.
- Everything except BDMV/STREAM/00000.m2ts and PS3_UPDATE extracted to work/disc (2.6 GB).

## The film (BDMV) - HDMV mode (no BD-J: BDJO/JAR empty), one interactive menu (IG)
- **AACS encrypted**: the .m2ts streams do not read as plain transport streams (ffprobe fails, sync bytes
  scrambled). Playlists/clip info (.mpls/.clpi) are plain. RPCS3 cannot play the film.
- Streams: 00000.m2ts 39.5 GB (the film), 00001 1.49 GB (4.2 min, end part), 00002 22.7 MB (36 s), 00003 0.4 MB
  (menu?), 00004 94 MB (30 s opening).
- Playlists (tools/mpls.py):
  - 00000.mpls: clip 00000 1:10:00.00-3:05:03.31 (115.1 min).
  - 00001.mpls: 00004 (30 s) + 00000 1:10:30.11-3:00:49.64 (110.3 min) + 00001 3:00:43.00-3:04:56.25 (4.2 min):
    probably "play film" with an alternative ending/credits clip. Which playlist the menu plays: to check.
  - 00002.mpls: 00002 (36 s).
- **The disc already uses an out-of-mux sub-path**: 00000/00001.mpls have SubPath type 3 (pop-up IG menu) ->
  clip 00003.m2ts (clpi application_type 5, 2,304 packets); STN IG entry = stream_entry type 2 (subpath 0,
  subclip 0, pid 0x1400). Our English PG track = the same idea with SubPath type 5 (synchronous out-of-mux) and a
  clip of application_type 7; one SubPlayItem per PlayItem (sync_PlayItem_id) for 00001.mpls (3 items).
  Main clips: application_type 1, TS rate 6,000,000, 00000 = 205,662,240 source packets.
- Unlocking for timing: tools/aacs_stream.py (stdin->stdout, unit key from work/keydb_this_disc.cfg = this disc's
  line of the public FindVUK KEYDB, user-approved 2026-12-12). Never write the unlocked film to disk; pipe into
  ffmpeg and keep audio only (work/film).
- Every play item: 1 video (H.264, pid 0x1011), audio DTS-HD MA jpn (0x1100) + LPCM jpn (0x1101), 1 IG menu.
  **No subtitle (PG) streams at all**, so no player-side subtitle exists to reuse: one has to be added.
- The 2012 Hybrid Pack edition has Bandai's 2012 edits (some violent shots removed, some music changes; ANN
  2012-07-20, Kotaku), so subtitles timed to other editions (1984 cut, 2016 BD, 2024 4K) need re-timing.
- Film files lie OUTSIDE the PS3 encrypted region (sector 0 region table: plain 0-1727, encrypted 1728-553919 =
  game packs + EBOOT, plain 553920-end; 00000.m2ts at LBA 1,686,624), so the PS3 decryption never touched them:
  they are the original AACS-protected streams.
- AACS Disc ID (SHA-1 of AACS/Unit_Key_RO.inf) = ec04ced35e66cc7867cee66aae92ebc5eb08c74d. MakeMKV 2.1.0 (beta
  key in registry) opens the image but has no key for it without a Blu-ray drive ("corrupt at offset 0/6144/..."
  on every unit = still scrambled). Needs this disc's VUK (key database entry) or a rip from a drive.
- Playing on a real PS3: webMAN MOD/Cobra mount Blu-ray movie images from BDISO, described as DECRYPTED images.
  So the PS3 route needs a decrypted film whatever we do with subtitles.
- META/DL/bdmt_eng.xml title: "THE SUPER DIMENSION FORTRESS MACROSS  Do You Remember Love".

## The game (PS3_GAME)
- PARAM.SFO: TITLE 私の彼はパイロット2012, TITLE_ID BLJS93007, CATEGORY DG, APP_VER 01.00, firmware 4.11.
- USRDIR/EBOOT.BIN 8.7 MB (signed SELF; not decrypted yet). Trophies NPWR03348_00.
- data/pack: PIDX0 packs (same ARTDINK format as Macross 30, tools/pidx.py works as is): data.dat 733 MB
  (11,735 named files + 19 FSTS bundles, 877 members), fileset.dat 263 MB (bundles only: per-mission ar_*/gb_*,
  per-character cv_*; 7,114 members), init.dat, pack.idx, shaders. tools/bundles.py lists/extracts bundles via
  the header's bundle table (0x18). Extracted: work/data, work/init, work/bundles/{data,fileset}.
- Engine = Macross 30's: data/ms (mecha), cockpit, addpack, data/script/*.lua (plain UTF-8 Lua source, ARTDINK).
  Missions mi_010..mi_480 (story missions mi_010-mi_100 have demo scripts d_mi_*), mf_* (fes), common/.
- No text tables in the data (the only .gop files are 14 charavoice settings tables), BUT the menu/mission text is
  inside the program: see "Program text" below (675 strings, 15,500 characters). Japanese in
  the Lua is comments and internal constant names (e.g. `EQPrepareMovie(やられるリガード)` = clip "120").
- **Voice**: data/sound/voice 2,915 .at3 + data/sound/vad (lip data). Speakers: Hikaru (ps_hik), Misa (os_mis),
  Minmay (ps_lyn), Roy (ps_roy), Max (ps_max, pi_max = Max in Zentradi suit), Kakizaki (ps_hyo), Milia (pz_mil),
  Vrlitwhai (pz_vlt), Exsedol (o7_exd), Boddole Zer (pz_bd2), generic Zentradi/Meltrandi (pz_ipn/pz_mlt),
  operator (vo*).
- Scripted radio lines: `Speak(unit, id) -- <Japanese transcript>`: 301 Speak calls, 232 with the Japanese line
  written in a comment (161 distinct lines, ~1,900 characters). Translatable without speech recognition.
  The rest (~2,600 clips) are combat barks picked by the engine (charavoice tables), not by the scripts.
- On-screen text helper exists in Lua: `CreateText(text)` / `DeleteText()` (used by INFO_EVENT, "information
  window"). Candidate for showing English subtitles for scripted Speak lines by editing common.lua SpeakBody
  (data change only, no program change) - NOT tested yet (does it draw during missions, over the cockpit, with
  Latin letters? fonts: font_j24x24 (Japanese, .fnt), font_e16x16, font_e10x10 exist).
- In-mission film clips: data/movie/*.pam, 26 PAMF files, MPEG-2 320x176, 4.5 minutes total, played in a small
  cockpit window (EQPrepareMovie/EQPlayMovie). Some contain film dialogue.
- movie_script/test.csv, test02.csv: an evaluation-version script that plays a 1080p film .pam with the game
  picture inset (not on this disc's movie list; leftover).
- Pictures with Japanese (contact sheets work/sheets/menu_00..03.png; 67 distinct menu/loading pictures):
  about 20 need English: pause menu (dialog_text), control manuals (mission_pose, wallpaper_manual,
  loading/controller, nowloading_bg), button guides (hanger_guide x2, ura_command), hangar labels (hngr_text01,
  hangar_subwindow_menu), 出撃不可 (hngr_face_dont), title logo (title_logo00: keep, add English?), staff credits
  (title_credit00-05), loading tips (wallpaper01, wallpaper02), controll_text, Produced-by line (title_credit06),
  copyright (title/copyright). Many menus are already English (hangar, title, results).
  Not yet surveyed: cockpit HUD pictures (data/cockpit, .gfp), per-mission pictures in fileset bundles, EBOOT
  strings.

## English subtitle track for the film (tools/bdsub.py, 2026-12-12)
- The film stream has NO null/filler packets (first 2 GB: only 0x1011 video, 0x1100/0x1101 audio, PCR 0x1001,
  PAT/PMT/SIT), so subtitles can't be slotted into it: out-of-mux sub-path it is.
- Startup program (MovieObject.bdmv): object 0 = PlayPL 2 (warning 00002) then object 1; title 1 = PlayPL 0
  (film, own ending), title 2 = PlayPL 1 (30 s black 00004 + film 1:10:30.11-3:00:49.64 + Japanese credit roll
  00001). Both film playlists get the English track.
- Film clock: 00000.clpi one ATC + one STC sequence, presentation 189,000,000-499,649,088 (45 kHz) =
  1:10:00.00-3:05:03.31. Subtitle PTS = 378,000,000 + seconds*90000.
- tools/bdsub.py: events JSON -> 00005.m2ts (PG PID 0x1200, PCR 0x1001 every 0.1 s, PAT/PMT every 1 s, packets
  >= 846 ticks apart, null-padded to 6144 bytes, unprotected), 00005.clpi (copy of 00003.clpi: app type 7, PG
  'eng', presentation = whole film), 00000/00001.mpls (+ SubPath type 5, one SubPlayItem per film PlayItem,
  STN PG entry type 2 -> subpath 1, PID 0x1200, 'eng'). Text: Arial Bold 52 px, white, 4 px black outline,
  bottom block ends y=1000; Zentradi lines top (y=60) because the film's own Japanese captions are bottom centre.
- Checked: ffmpeg decodes 00005.m2ts as hdmv_pgs_subtitle and draws the lines at the right times
  (work/bdsub_test/decoded_check.png); libbluray parses the new playlists and 00005.clpi without errors
  (work/bdtest). Full Hurin script: 1,634 display sets, 911 pictures, 32 MB.
- Not checkable on PC: whether a player shows an out-of-mux PG track (VLC/libbluray doesn't decode sub-path PG).
  Real test = the user's PS3.
- Film audio for timing: work/film/main_00000_16k.flac (115.05 min) + clip_0000{1,2,4}_16k.flac.
  First anchor: Hurin's opening Zentradi lines are ~17.4 s earlier on this disc.

## Program (EBOOT.BIN) - first look 2026-12-12
- Decrypted with our RPCS3 copy (captures/rpcs3, copied from Macross 30 without its game/cache/logs):
  `rpcs3.exe --decrypt EBOOT.BIN` -> work/eboot/EBOOT.elf (8,721,896 bytes, PPC64 big-endian, stripped).
  Build paths: c:/home/aipg/game/src/..., c:/senoo/M30-AG/trunk/program/axl (M30-AG = the Macross 30 engine trunk).
- **No subtitle system inside**: compared with Macross 30's program (GopScenarioText, SYS_ScenarioTalk,
  SYS_EQCaption, gop_scenariotext/gop_battletext...), DYRL has none of these - only the generic gop loader and a
  hangar menu layout node "under_caption_null" (hangar.ark). Macross 30's subtitle line came later.
- So subtitles (story radio + combat shouts) need NEW code in the program: catch the moment a voice clip starts
  (the voice id is known then), look up its English line, draw it with the game's own text drawing (the one
  CreateText's info window uses, or the font_e16x16 path), clear it when the clip ends. Real PS3: changed program
  re-signed as fake-signed SELF (CFW runs it).

## Program text and subtitle groundwork (2026-12-12)
- **Program text**: tools/ebootx.py (copied from Macross 30) -> work/script_ja/eboot.json: 675 strings, 698 places,
  15,547 characters: mission names/objectives/briefings, hangar/help lines, unit/pilot/equipment/skill names and
  descriptions, plus some engine error messages (no need to translate). Replaced in place (English must fit the
  Japanese byte length; UTF-8 Japanese = 3 bytes/char, so usually room).
- **Voice playback** (all voices, scripted and combat): file names built with sprintf from
  "data/sound/voice/v%s_%03d.at3" / "data/sound/voice/%s.at3" / "%s_%03d.at3", then played by
  FUN_0001d7b4(path) (plain) or FUN_0001d6d4(pan, front, center, path) (3D); both call the sound engine
  (FUN_001ff36c / FUN_001ff434) on channel 3. Hook point for subtitles: those two entries (path = voice name).
- **Information window** (Lua CreateText/DeleteText): FUN_0015d9d8 / FUN_0015d9a0 fill one global slot
  (0x8a98e4: text ptr, on flag, y 20 or 472) and a text object (global 0x968500, class vtable 0x7dea88, 0x2c bytes:
  ctor 0x163550, init 0x163080, set text 0x1637d8 (UTF-8 or Shift-JIS), hide 0x163018, update 0x162ff0 (called from
  0x20424), draw 0x163304 (from 0x1eb9c, per frame), dtor 0x163400). Created in 0x1ffdc (new(0x2c), ctor, init).
  init = ArkRenderer (tutorial_window.cpp) loading layout data/script/fesrat/ope_mwindow.ark, scene "LAYOUT",
  text node "ope_mwindow_comment_null" (at 422,508 in a 1280x720 layout; window = OBJECT0013/OBJECT0005, ope_mwindow.dds).
- **Subtitle plan**: a second object of that class with our own layout (copy of ope_mwindow.ark without the window
  graphics, text node moved low), created next to the original, updated/drawn each frame, text set from the voice
  hook (lookup voice name -> English), cleared after the clip length. New code + table in an added program segment.
- **Emulator**: tools/run.py (from Macross 30). Boots a hard-linked folder (tests/base = work/disc PS3_GAME +
  PS3_DISC.SFB via cp -al; ~0 extra space). Buttons: Cross = OK on title/system dialogs, Circle = back at title;
  title: Start, Start (menu, cursor on LOAD GAME), Up, Cross = GAME START -> save dialog (Cross, Cross) -> hangar
  MISSION SELECT (first mission "マクロス"). Loading screens show Japanese tips (pictures).
- Ghidra: tools/re_ghidra.ps1 (project out/ghidra/dyrl.gpr, Megazone's Ghidra + PS3 add-on used in place),
  tools/ghq.ps1 + tools/ghidra/RefsDecomp.java (decompile by string / @addr / callers: / refs:), tools/elfmem.py.

## Game subtitles: how our added code works (tools/subpatch.py; tests t02-t06, 2026-12-12)
- Layout library (ArkRenderer) calls, reached through stubs that switch r2 (reload r2 from 0x28(r1) after):
  0x55c664 find item (renderer, scene, name, 0) -> handle; 0x55c754 set position (renderer, item, f1 x, f2 y);
  0x55cd24 same with float[2]; 0x55c744 set +0xc4/+0xc8 (scale?); 0x55c734 colour (+0x9c); 0x55c5f4 show/hide
  (renderer, item, on, recurse; flag 0x20000000) - hiding does not stick on ope_mwindow (animation re-shows);
  0x55c5b4 flag 0x40000000. Item fields: +0xa0/+0xa4 position, +0xd0/+0xd4 text binding.
- Text object lifetime: created in 0x1ffdc (new 0x2c, ctor, init every time), deleted at screen changes through
  vtable 0x7dea88 slot 1 = 0x1636a0 (deleting destructor; also zeroes global 0x968500). Layout resources are
  freed with it: any second object must be deleted at the same time (our hook at 0x1636a0).
- Our line: second text object; window items OBJECT0013/OBJECT0005 moved to (-4000,-4000), text item
  "ope_mwindow_comment_null" moved to (467, 640) every frame. The text box is ~340 px wide (record value 340),
  the game wraps inside words at ~452-461 font_j24x24 units and shows 2 lines max; tools/subwrap.py breaks at
  spaces at <= 440 units.
- Code at 0x7ced10 (spare end of segment 0, limit 0x7d0000); data at 0x96c000 (segment 1 lengthened past its bss,
  its file bytes moved to the end of the file). Table: sorted (name, pages, count); pages (end tick, text).
  Timing = timebase (79.8 MHz), so it does not depend on frame rate.
- Lifetime (t12, 2026-12-13): ours is made in init_hook, right after the game (re)initialises its own object (the
  two `bl 0x163080` at 0x1fc9c / 0x200e4), deleted with it (del_hook), never made from the update hook.
- **Emulator crash (NOT our patch)**: LoadThread access violation at 0x4cce64 (heap) when the hangar loads after
  LOAD GAME (or overwriting a save) - the UNMODIFIED game does it too, every time (base1/base2/base4, reading
  0xe695b0e7), also with stricter accuracy settings. A new game into an empty save slot does not crash (base3,
  t12b). Test route: GAME START -> "create new save data" (empty slot; old test saves set aside in
  captures/rpcs3/dev_hdd0/home/00000001/savedata_set_aside_20261212). The t02/t03 crashes were this too. Pause menu in missions: Start (hold 1.2 s); bottom
  item "ミッション中断" = abort, then Left + Cross = YES.
- Font (font_j24x24.abf + _0.dds, bundle 0x298b6000 in data.dat; the .fnt and _00.._41.dds are the font tool's
  source pages, not used): CBLK 7,051 glyphs x 32 bytes (u32 code, u16 x, y, w, h, s16 xoff, yoff, xadvance);
  atlas 2048x2048 DXT5, white with the letters in alpha, used only down to y=1181. Each glyph can point anywhere
  in the atlas with any width: tools/fontword.py adds whole-word pictures under unused kanji (t17 proves it).

## Pictures (2026-12-13)
- data.dat bundles are packed: a replaced .dds can make its bundle bigger than its disc slot (gamebuild.py stops
  with "bundle @...: N > slot M"). Keep unchanged blocks byte-identical (pics.save does), cut invisible alpha,
  quantize raw pixels; white-on-transparent sheets: pics.dxt5_white_fixed (one fixed alpha set, as the originals).
- .ark (tools/ark.py --find NAME) gives a picture's on-screen rectangles (TXOS: tex idx, x, y, w, h).
- Staff roll sheets title_credit00-05 scroll as one strip: a line can be cut between two sheets (03->04, 04->05).
- Control manuals: mission_pose (pause screen, 4 bundles) and wallpaper_manual (DXT1); table rows are 20 px apart,
  18 px high; pics.man_* helpers rebuild rows, icons reused from the original by column range (grab_range).
- fileset.dat (bundles only) has its own copies of battle pictures (round_const: script/fesrat/*; mi_NNN bundles:
  that mission's mf_NNN_title card); the game reads those in battle. gamebuild.py patches both packs.
- viewer_guide: faint mirror reflection below the strip, mirror row 142 (rows 74-127).
- Game disc image (tools/discbuild.py): EBOOT.BIN entries at sectors 314 (ISO9660), 378 (Joliet), 555 (UDF FID) ->
  file entry 556 (UDF, partition start 416, one long_ad). Sectors 553913-1624511 are zero on the original (free).
  RPCS3 (private copy) boots an .iso directly (run.py GAME = .iso).
- UDF on this disc: partition start 416; metadata partition data at 448 (224 blocks, 196-223 unused); file set
  descriptor at metadata block 0; one-block directories (short_ad), file entries with one long_ad (partition 0);
  mirror file shares the same data (no second copy); LVID at sector 96 (file count at impl-use +32).
  ISO9660 dirs: BDMV/STREAM spans 2 sectors (00000.M2TS has 37 extents). Joliet names are lower case.
- RPCS3: the game made no dev_hdd0/game install folder during boot + hangar + mission 1 (2026-12-13).

## Program text that is also a lookup key (2026-12-14; DECISIONS 16)
- The program reaches its text through TOC slots (lwz rX,d(r2)); there are several TOCs (each function's is in its
  .opd entry), so Ghidra's references can name the wrong string. tools/keyscan_code.py resolves each function's own
  TOC and lists every translated string loaded by code and the call it goes to. Compare helpers: stub 0x55cc74 ->
  strstr 0x52a070, stub 0x55ca54 -> strncmp 0x52f6cc; also strlen 0x529e18, strcpy 0x52f47c. Text display: 0x32c124
  (printf into a text object), 0xe1af4 (message box), 0x9563c; 0x31ada4 = empty debug print.
- Only key found: E_0692510 追加装備 (FUN_000a4810, mission unit-table check; never displayed).
- Data side: tools/keyscan_data.py (+ keyscan_exact.py) over work/data, work/bundles, work/init. Mission unit tables
  (data/locate/*.csv, Shift-JIS; columns NAME,ID,表示名,主兵装,追加装備,耐久力,搭乗者 ...) name the pilot by code
  (ps_roy), matched to the character table {inline name[], name*, code, CODE, ...}. The song table holds
  {name*, (number<<24)|..., ...}: Lua's const.lua uses the same numbers. hunter_menu list (Macross 30 leftover):
  {name, kana reading, id, reward}.

## Program container (2026-12-28)
- EBOOT.BIN: 7 sections, uncompressed; program segments 0 and 1 encrypted, section 5 (13,984 bytes, type 3) and the section
  headers plain. Only ~18 KB free after segment 1, our data needs 1.3 MB (1.1 MB of it the zero-filled memory before the
  subtitle table), so the file gets longer: segment 1 grows in place, what follows moves back (selfpack.py pack()).
