# Progress (Macross DYRL Hybrid Pack, PS3)

## 2026-12-12 (1) - first look at the disc
**Finished**
- Read the conventions of Megazone 23 PS3 and Macross 30 PS3; set up CLAUDE.md, NOTES.md, docs/PLAN.md.
- Disc listed and small files extracted (work/disc). Film = Blu-ray movie, AACS-protected, no subtitle tracks.
  Game = "Watashi no Kare wa Pilot 2012" (BLJS93007) on the Macross 30 engine; packs extracted
  (work/data, work/bundles); 67 menu pictures on contact sheets (work/sheets).
- Tools: tools/pidx.py (copy from Macross 30), tools/bundles.py, tools/mpls.py.

**Learned**
- Game has no text tables; Japanese on screen is ~20 pictures. Scripted radio lines carry their Japanese in
  script comments (161 distinct lines). A Lua CreateText() info window might show subtitles without a program
  change (untested).
- Film: 2012 edition has edits vs 1984; official English subtitles exist only on the 2024 4K UHD (Japan).

**Didn't work**
- First bundle scanner (byte search for "FSTS") far too slow; replaced by reading the header's bundle table.

**For the user** - see docs/PLAN.md "Open".

**Next**
- User decisions on the film. Game: RPCS3 copy, Redump check, EBOOT strings, test CreateText.

## 2026-12-12 (2) - subtitle research, MakeMKV
**Finished**
- Research (helper): only professional English translation = Creative Sphere, on the 2025 Japanese 4K Remaster
  Set (disc only, image subtitles). Best free text script = Hurin (Macross World), downloaded
  (work/subs_dl/hurin_2016bd: 1,097 lines: 895 dialogue, 100 Zentradi, 102 song lyrics). Others (NLA/Gray-Phantom,
  Live-eviL, QTS) only inside video torrents. No official Western release of the film yet (Dec 2026).
- MakeMKV 2.1.0 installed (DECISIONS 2).

**Learned / didn't work**
- The film in the image is still AACS-protected and MakeMKV has no key for it without a drive. Looking the disc
  up in the public key database was blocked by the permission system: the user must decide.
- The PS3 can only play the film from an image if the image is decrypted (webMAN BDISO), so option B needs a
  decrypted film regardless; the release for others will be "add these files to your own decrypted backup".

**For the user**
- How to unlock the film: allow the key-database lookup for this disc, or rip their own physical disc with a
  Blu-ray drive in MakeMKV.
- Translation choice: Hurin's free script (recommended) vs the official subs (needs the 4K set).

**Next**
- With the film readable: extract the Japanese audio (small), align Hurin's lines to the 2012 cut, then build
  the subtitle stream + playlists and a test image for the user's PS3.

## 2026-12-12 (3) - film unlocked for timing, subtitle track generator
**Finished**
- Key lookup (user OK): this disc is in the public KEYDB; its line saved as work/keydb_this_disc.cfg.
  tools/aacs_stream.py unlocks on the fly; only audio kept (work/film, 190 MB). No full rip on disk.
- tools/bdsub.py + tools/ass2events.py: whole English track built from Hurin's script with a rough single shift
  (work/bdsub_test). Decodes correctly in ffmpeg; playlists parse in libbluray.

**Learned**
- In-film slots impossible (no filler packets); the disc's own menu side stream is the template (NOTES).

**Waiting**
- Speech recognition for exact timing: Macross 30's Whisper job is running (one job at a time).

**For the user**
- How their PS3 plays disc images (webMAN MOD / Cobra? internal HDD or USB?), to design the test image.

**Next**
- Timing per section (Whisper on the film audio when free); glossary names; test image for the PS3.

## 2026-12-12 (4) How the user plays images; Whisper started
- User: the PS3 plays disc images **from a USB drive with multiMAN**. So the film test build is a decrypted
  Blu-ray image (movie part only, AACS removed, our subtitle files added) for multiMAN/Cobra's BDISO mounting.
- Open questions to the user: CFW or HEN; USB drive format (FAT32 limits files to 4 GB: the image would have to
  be split into parts, to be checked that multiMAN/Cobra accepts split Blu-ray images; NTFS/exFAT behave
  differently); free space on the drive (~41 GB needed).
- Whisper (large-v3, VAD on) started on work/film/main_00000_16k.flac -> work/asr/ (the shared Whisper was free).
- Next: when Whisper finishes, timing map per section -> rebuild the subtitle track; glossary; test image.

## 2026-12-12 (5) First PS3 test image
- User: CFW (Cobra), USB drive NTFS, space OK. Names: film keeps Hurin's spellings (DECISIONS 5; GLOSSARY written).
- work/testdisc = decrypted Blu-ray movie folder (BDMV + CERTIFICATE, no AACS, no PS3 game parts; all 5 streams
  unlocked with aacs_stream.py, ~8 min) + our English track (rough timing -17.4 s, work/bdsub_test1).
- tools/make_bdiso.ps1: Windows' built-in IMAPI2, UDF 2.50 only -> work/DYRL_EN_test1.iso (41.1 GB).
- Checked on PC: film decodes at 10/58/115 min from the folder; the ISO opens with libbluray (115.0 min) and decodes
  near the end. Not checked: the PS3 shows/offers the English track (needs the user).
- For the user: copy to USB:\BDISO\, prepISO (webMAN does it at boot), mount in multiMAN, play, Subtitle menu.
- Disk: testdisc folder 40 GB + ISO 41 GB kept (folder makes rebuilds quick).
- Next: user's PS3 result; Whisper timing map; rebuild.

## 2026-12-12 (6) Timing measured: one shift for the whole film
- Whisper (large-v3, 22 min) -> work/asr/main_00000_16k.srt (796 lines). tools/align.py matches when people speak
  (script vs Whisper) per 2-min window: -21.3 s everywhere (other values only in music/quiet stretches).
  Whole film -21.26 s, both halves the same: the 2012 cut does not move dialogue vs Hurin's 2016-BD timing.
  The earlier -17.4 guess was ~4 s late.
- Spot check: first Zentradi line (30.9-33.7 s) sits on the burned-in caption "あの艦が女共の物でないだと!?" (31.5-33.5 s).
- work/DYRL_EN_test2.iso (41.1 GB) with -21.26 s; libbluray opens it; track inside = work/bdsub_test2.
- Asked user: may test1 ISO be deleted (superseded, untested). Next: PS3 result; then line-by-line review.
- User OK'd deleting work/DYRL_EN_test1.iso: deleted (D: 357 GB free). test2 is the current test image.
- User asked about the game: status reported (survey only so far, milestone 1 partly). Two decisions asked:
  game name spellings (Hurin's like the film, or official), and scope (scripted radio lines vs also combat barks).
- User: game uses Hurin's spellings; subtitle combat shouts too; info window (CreateText) not to be relied on
  (DECISIONS 6-7). Plan: own subtitle display in the program; first decrypt EBOOT and look for dormant code.
- Game program decrypted (work/eboot/EBOOT.elf). It has no subtitle display (Macross 30's came later): we must
  add our own drawing code to the program (NOTES "Program (EBOOT.BIN)"). Combat shouts have no Japanese text
  anywhere: they need Whisper on the ~2,600 voice clips (one job at a time).
- Next: find in the program (1) where voice clips start (2) the game's text drawing; prove one English line on
  screen in RPCS3 during a mission.

## 2026-12-12 (7) Game: groundwork for subtitles
- Program decrypted; Ghidra analysis set up (Megazone's copy used in place). Found: the two functions every voice
  goes through (hook point), and the information window's text object (an ark layout drawn by the game) - a second
  copy of it with our own layout = our own subtitle line. Details NOTES "Program text and subtitle groundwork".
- Emulator works (private copy from Macross 30, ~330 MB); boots from a hard-linked test folder; reached the hangar.
- Correction: the game DOES have menu/mission text: 675 strings (15,500 chars) inside the program, plus pictures.
- Next: patch tools (assemble PPC code, add a program segment), first proof = English line on screen at a voice.

## 2026-12-12 (8) PROOF: our own subtitle line works in a mission (test t01)
- tools/ppcasm.py (tiny PPC assembler, checked against capstone), tools/subpatch.py (adds code+data in two empty
  program segment slots; hooks the two voice-play functions, the info window's update and draw).
- t01 (tests/t01, hard-linked; plain ELF as EBOOT.BIN): in mission 1 every voice clip shows its file name in OUR
  text object for 3 s (captures/t01/PROOF_voice_name.png: "data/sound/voice/vos_mis_671.at3"; f_*.png series:
  vps_roy_102, vps_hik_..., vos_mis_008 ...). Latin letters draw fine. Game kept running normally.
- Still looks like the info window (same layout file): next = own layout (low on screen, no window box),
  the English lookup table (voice name -> line, shown for the clip's length), line wrapping, Shift-JIS/UTF-8 ok.
- Route used: title Start, Start, Up, Cross (GAME START), Cross, Cross (new save), Cross (mission 1), Cross
  (mechanic select), Down x6 + Cross (launch), Cross (YES). Cross = OK, Circle = back.

## 2026-12-12 (9) Game subtitle display finished in the emulator (tests t02-t06)
- Speech recognition of all 2,915 voice clips done (1 h 37 min): work/asr_voice/*.txt, collected with sentence
  timings by tools/voice_asr_collect.py -> work/script_ja/voice_asr.json (15 empty: singing/effort sounds).
- t02: the layout library's own calls move a layout item (no new data file needed): text moved low. Hiding the
  window graphics did not stick (the layout's animation re-shows them) -> moved off-screen every frame (t03+).
- t02/t03 crashed 2 of 3 runs at title -> hangar (heap damage, LoadThread). Original game: 0 of 2. Cause: a
  screen change deletes the game's text object AND the layout resources; ours kept writing into freed memory.
  Fix (t04+): hook the text object's delete routine (0x1636a0): ours is deleted with the game's and rebuilt on the
  next frame. t04: 2 boots, mission, abort to hangar, mission again: no crash, line rebuilt each time.
- Our code now lives in the program's own spare room (end of code segment, 4.8 KB; data after the bss): no added
  segments (closest to the original for a real PS3).
- t05/t06: lookup table voice name -> subtitle, timed with the console clock (timebase, frame-rate independent),
  shown for the clip length + 0.5 s; pages for long clips (each page until the next starts); line breaks at spaces
  (tools/subwrap.py: game font widths; the game breaks lines inside words and shows at most 2 lines of ~450 units,
  about 45 characters). Japanese (UTF-8) and English both draw. Screenshots captures/t06/strip_d.png.
- Not done: real-PS3 build (fake-signed SELF); position fine-tuning with the user; the English lines themselves.
- Next: translate the voice lines (161 scripted lines from the Lua comments, the rest from speech recognition,
  Hurin's spellings), then a first English subtitle test build.

## 2026-12-12 (10) All voice lines translated; first English test build works (t08)
- 7 translation batches by speaker (brief docs/TRANSLATE_GAME_VOICE.md, checker tools/subcheck.py): 2,915 clips,
  2,769 with an English subtitle (rest: screams/grunts/unclear, DECISIONS 8). Files work/subs_game/en/<job>.json
  + <job>_notes.md (~250 unsure lines listed for a listening check); merged work/subs_game/en_all.json.
  Unified: 隊長 (the player as squad leader) = "Commander" everywhere.
- Found: about half of Exsedol's (and some of Misa's) lines belong to bonus missions from other Macross series
  (Zero, Plus, 7, Frontier...): names taken from the usual official forms / Macross 30's glossary.
- Real-PS3 program: tools/ps3/fself.py (from Macross 30, adapted to our changed segment layout; identical to the
  old tool on the unchanged program). RPCS3 runs the fake-signed program (t07, t08). Real PS3 NOT yet tested.
- t08 (fake-signed, English): mission 1 subtitles correct and in time (captures/t08/ENGLISH_mission1.png, strip.png).
- Open for the user (see report): 隊長 wording; Britai's surname "Kridanik" spoken in bonus missions; Miria's
  "Fallyna (Jenius)"; song title "My Boyfriend Is a Pilot"; Bodolza's Zentraedi-language clips left blank.
- Next: menus/mission text in the program (675 strings), pictures, "Translation by shadwolf-labs" on the title;
  a playable test image for the user's PS3.

## 2026-12-12 (11) Menu/mission text translated; title credit; test builds t09-t11
- Program text: tools/ebootjob.py (jobs, checker, line re-wrapping to measured boxes); brief
  docs/TRANSLATE_GAME_TEXT.md; 2 translators -> work/text_game/en/eboot_1.json, eboot_2.json (+ _notes.md):
  674 of 675 strings (Havok news leftover kept), 273 reused from Macross 30 with our names. 0 byte/format errors.
  tools/subpatch.py --strings writes them (before segment 1 is moved).
- Title credit: tools/pics.py copyright() -> "(c) 1984 BIGWEST / (c) 2012 NBGI   Translation by shadwolf-labs"
  (captures/t09/PROOF_credit.png). tools/gamebuild.py NAME builds a test folder: program + pictures (bundle
  rebuilt in its own slot in a copy of data.dat; size updated in data.dat header + pack.idx).
- t10: hangar in English (mission list, info, unit/arms info, profiles, skills, help line). Measured boxes:
  briefing ~390 units, profile/info/help ~510 (game breaks inside words) -> `ebootjob.py wrap` re-breaks at spaces;
  STAGE field ~50 units -> Orbit / City / Ship / Sea. t11 = these fixes (to check on screen).
- Still Japanese: pictures in menus (stat labels 射撃防御..., 天候/時刻/制限時間/目的, button guides), loading tips,
  pause menu, credits; old save files keep their Japanese description (written by the old program).
- Real PS3: like Macross 30, the game installs its data to the PS3 hard disk on first boot and then ignores the
  disc's data; players must delete the game's installed data (BLJS93007 install) before the patched disc's
  pictures show (the program itself is always read from the disc).
- Open for the user: Hikaru's pilot name only "Hikaru" (12-byte field); unknown spellings Itsuki Yamashiro,
  Yu Akimizu, Claire Stanford, Pinon Collette, Cathy; mission names Gadras / Culture Tune / Debran Deculture.
- Crash hunt (t11-t14, base1-4): the hangar-loading crash happens with the UNMODIFIED game in RPCS3 whenever a
  save is loaded/overwritten (NOTES); not our patch. Our subtitle object is now made together with the game's
  own (init hook) - safer lifetime. t12 (program text + subtitles + title credit): new game -> hangar (English,
  briefing wrapped, "Orbit") -> mission 1 with subtitles ("What?!"), no crash (captures/t12b). Old test folders
  deleted.
- Save list: new saves are titled "Save Data 01" with English stats (the Japanese ones seen were old saves).
- Line re-wrapping fixed: only running text is re-flowed (briefings, profiles, mecha stories, control help);
  weapon name lines, song credits, save stats stay as translated. t15 = current build (hangar checked, t12 deleted).
- Next: the pictures (about 20), then a PS3 test folder for the user.

- User (2026-12-13) approved: "Hikaru" pilot name, "EX" mission names + Gadras/Culture Tune/Debran Deculture, guessed spellings (Itsuki Yamashiro, Yu Akimizu, Claire Stanford, Pinon Collette, Cathy). Asked about Orbit vs Space width (answered: same letters, narrower glyphs).
- User (2026-12-13) decided: 隊長 = "Leader" (33 voice lines changed; "Fleet/Supreme Commander" titles kept);
  Kridanik and Fallyna (Jenius) OK; song = "My Boyfriend's a Pilot" (program text + 1 voice line);
  Bodolza's 5 Zentraedi-language clips (vpz_bd2_600-602, 608, 609) = "(speaking Zentraedi)". Backup of the
  subtitle files before this: work/subs_game/backup_20261213/. Not yet rebuilt/tested.
- 宇宙 stage name = "Stars" (user 2026-12-13). t16 (Leader, song title, Zentraedi tags, Stars; 2,774 subtitles):
  new game -> hangar, "STAGE: Stars" shown whole (captures/t16/PROOF_stars.png). t15 deleted. Next: pictures.
- 宇宙 now "Space" after all (user asked for a narrower custom font picture): tools/fontword.py draws "Space" from
  the game's own letters (gaps -1 px, squeezed to 91%, advance 49 like "Stars") as one font picture under 亅
  (U+4E85, in no game text); program text holds that one character. Font files go in via work/replace (bundle
  0x298b6000). t17: hangar shows "STAGE: Space" whole, same height/colour as the other text
  (captures/t17/PROOF_space.png, Stars above for comparison). t16 deleted. Next: pictures.

## 2026-12-13 - pictures (tools/pics.py; previews work/pics/_preview)
- Done (24 files in work/replace): title copyright + credit06 (from Macross 30), font "Space", hangar labels
  (hngr_text01, hangar_subwindow_menu, both hanger_guide copies), hngr_face_dont (CAN'T LAUNCH), pause menu
  (dialog_text, ura_command), loading pictures (controller diagram + banner, nowloading_bg plates, wallpaper01/02
  tips), the two control manuals (mission_pose = pause screen, wallpaper_manual = 16-row red table, CONTROLS
  heading), staff roll title_credit00-05 (every line in English; the one English line kept).
- How: table cells are refilled from their own colours and rebuilt row by row; button icons (R1, Circle...) are
  cut from the original picture and reused; text in Arial Bold with the original's 1 px shadow. Staff roll as in
  Macross 30 (Verdana Bold), lines cut by a sheet edge drawn across both sheets.
- Learned: the bundles are packed (compressed), so a picture can grow past its disc slot. Fixes: keep unchanged
  blocks, cut invisible alpha (<12 on the roll), and for the white roll text one fixed 8-shade alpha set per block
  (the roll now packs smaller than the original). Own colour-block encoder for changed blocks (cleaner text edges
  than Pillow's).
- t19 (emulator, captures/t19): staff roll English and scrolls cleanly across sheets (cr_00, cr_05); hangar labels
  without the green haze boxes t18 had (hangar.png); Custom Sound loading tip English (go_sheet); attract-demo
  loading tip English (cr_sheet); pause screen control manual fully English (pause.png). t17 and t18 deleted.
- Not yet seen in the game: wallpaper_manual (probably the hangar's "Controls" screen), nowloading_bg plates,
  hngr_face_dont, ura_command (L1/R2/START guide).
- Next: look for any remaining Japanese pictures (cockpit HUD, stay_tx_dialogue, viewer_guide), check the four
  above in the emulator, then a PS3 test folder for the user.

## 2026-12-13 (later) - last pictures, fileset.dat
- Survey of all menu/HUD/script pictures done (contact sheets): the remaining Japanese ones are now English:
  boot notice CESA_W1280 (copied from Macross 30, same picture), unit viewer guide (+ its mirror reflection),
  battle banners ope29 (17 lines) and ope_w207 (5 lines + LEFT:/MIN/SEC counter pieces), mission title cards
  mf_000-011 (#01 Macross ... #10 Culture Tune, Times like the original "0-G Love" card; 001 already English).
  Left as is: hud_enemy_monitor_mask (developer note "seems unused"), kaiwa_sample (sample), logos.
- Found: battle pictures are read from fileset.dat (bundle round_const and per-mission bundles), not data.dat:
  t20 still showed 敵殲滅. tools/gamebuild.py now patches fileset.dat too (as Macross 30's patch_filesets).
  Tight slots: ope_w207, mf_003/004 got their faint shadow edges cut to fit.
- t21 (emulator, captures/t21): boot notice English (t20 boot_sheet), banner "ENEMY WIPED OUT" in battle (go_04),
  unit viewer guide English incl. reflection (viewer.png), hangar/loading as before. t19, t20 deleted.
- Not yet seen in the game: mission title cards (probably in a mission's opening), ope_w207 pieces,
  wallpaper_manual, nowloading_bg plates, hngr_face_dont, ura_command.
- Next: a PS3 test copy for the user (they must delete the game's installed data first), then the user's checks.

## 2026-12-13 Film subtitle status check (user question)
- Per-line check of test2's 995 lines against Whisper's speech times: 834 sit on detected speech; 161 do not.
  Most of the 161 are whole scenes where Whisper wrote nothing at all (e.g. 52:55-54:25 Britai/Exsedol "Culture"
  talk, ship announcements, Laplamiz/Miria), so they look like Whisper gaps, not timing errors. Not yet proven.
- Next (if the user agrees): a second, targeted Whisper listen on just those stretches; then the user's PS3 test.
- Second listen (tools/asr_recheck.py: cut 64 stretches -> work/asr2, Whisper large-v2 float32 + vocal
  separation; float16 fails on this GPU with a cuBLAS error). Stopped by Claude Code for low memory after
  15 of 64 stretches (another project's Whisper job started alongside). So far 29 of 161 lines confirmed.
  Not restarted: waiting for the user. Rerun = same command on the remaining R015-R063 wavs, then `check`.
- Second listen finished (remaining 49 stretches, 15 min, one job). Result: 105 of the 161 now confirmed;
  939 of 995 lines in all sit on heard speech. The 56 left: short cries/one-word lines ("Hikaru!", "Yes.",
  "Okay."), Exsedol's processed voice 53:25-53:57, the 89:30 loudspeaker alert. Each sits between correctly
  timed neighbours and no speech was heard next to them at another time: no sign of wrong timing. Last proof =
  watching (user's PS3 test of test2; suggested spots 53:00-54:00, 89:20-89:50, 83:00-83:30).
- Multi-model check (tools/asr_multi.py, method from Macross 30): the 56 lines, 34 clips, large-v3 / v3-turbo /
  medium / large-v2 x VAD on/off, 8 runs one at a time (work/asr3/out_*). 53 of 56 heard by at least one run,
  mostly with the matching Japanese (e.g. 先輩!/逃げないわ!, ヒカル!ヒカル!, 帰りたい, 外れた!, デカルチャー =
  "Unthinkable!"). Exsedol 53:25-53:57: speech found at the right times, but unreadable (processed voice, and
  53:47-53:57 is Zentradi-language speech). Red Alert 89:30-89:47: muffled speech at the right times (medium:
  注意してください / ...位置に...). Left without a hearing: one-word lines 37:02 "Hikaru.", 39:36 "What are
  they?", 62:42 "Yes.", 63:41 "Right.", 72:05 "True.", and 2 of the repeated alarm lines; all sit between
  correctly timed neighbours. No line needs moving. Final proof = watching on the PS3 (test2).

## 2026-12-13 PS3 test image of the game
- tools/discbuild.py (method of Megazone 23 / Macross 30: copy of the original .iso, translated files written in):
  data.dat / fileset.dat / pack.idx in place (same sizes); EBOOT.BIN (10.66 MB, was 8.72 MB) moved into the empty
  sectors after the game files (LBA 553920; 553913-1624511 all zero on the original), its ISO9660 (s.314), Joliet
  (s.378) and UDF file entry (s.556, CRC + checksum redone) pointed there; old copy blanked. Whole-image scan: no
  other entry names it. Read-back check built in.
- tests/DYRL_game_t21.iso (42 GB, from t21). Checked: Windows mounts it (UDF), EBOOT/pack.idx hashes = t21;
  RPCS3 boots the .iso itself: title, new game, English hangar (captures/iso21/hangar.png), mission 1 opening with
  our subtitle "What?!" (captures/iso21/strip.png). Film part of this image is untouched (still AACS: not playable).
- Not checked: real PS3 (user). Release patch will be made against the original .iso the same way.
- Next: user tests both images on the PS3 (game: USB\PS3ISO, delete installed game data first if played before).

## 2026-12-13 One combined image (game + film + subtitles), English game name
- User: no room for two images; uses webMAN MOD (not multiMAN). Research: webMAN issue #1423 (Oct 2026): hybrid ISO
  in PS3ISO = game works, film errors; in BDISO = film only. Developer's trick for external NTFS drives: copy the
  cache file /dev_hdd0/tmp/wmtmp/<name>.ntfs[PS3ISO] and rename the copy .ntfs[BDISO] (untested by us).
- English game name (user: replace both): PARAM.SFO TITLE and the program's name for its saves (EBOOT 0x7cbbe4)
  = "My Boyfriend's a Pilot 2012" (DECISIONS 13). t22 = t21 + names.
- tools/discbuild.py now also: film streams unlocked in place (work/testdisc, same sizes), playlists 00000/00001
  (+BACKUP) updated in their sector, new 00005.m2ts/.clpi (+BACKUP clpi) added to ISO9660, Joliet and UDF, AACS
  folder hidden (AACX), as test2 (DECISIONS 14). tests/DYRL_t22.iso (42 GB).
- Checked: all 5 film streams byte-identical to work/testdisc (full SHA-1); Windows mount (UDF): new files present,
  hashes = sources, no AACS; libbluray opens playlist 0 (1:55:02), frame at 60 min decodes
  (captures/iso22_film_60min.png); RPCS3 boots the image: title with credit, English hangar, mission 1 subtitles
  (captures/iso22/strip.png); new save named "My Boyfriend's a Pilot 2012".
- Learned: in RPCS3 this game made NO hard-disk install folder (unlike Macross 30); the "installs its data" note
  above was an assumption from Macross 30. User has never run the game on their PS3, so nothing to delete anyway.
- Deleted (superseded by DYRL_t22.iso): tests/t21, tests/DYRL_game_t21.iso, work/DYRL_EN_test2.iso.
- Not checked: real PS3 (game from PS3ISO; film via the .ntfs[BDISO] copy; subtitle menu). Next: user's test.

## 2026-12-13 English title logo (user: the launch screens still had the Japanese title)
- The Japanese title was in three pictures, left as is until now: the title-screen logo (data/menu/title/
  title_logo00.dds, shown on the logo screen and the PRESS START screen), the PS3 menu background PS3_GAME/PIC1.PNG
  (also shown while the game starts) and the icon PS3_GAME/ICON0.PNG.
- tools/pics.py title_logo / ps3_menu_pictures: the two Japanese lines -> "Do You Remember Love?" and "My Boyfriend's
  / a Pilot" + the original 2012 (DECISIONS 15). Learned: the logo's white glow follows each letter, so filling the
  old letters' place left dark letter-shaped patches; the glow below MACROSS is now rebuilt from the new letters
  (logo_glow_rebuild; shape measured on the original).
- PIC1/ICON0 are not packed: work/replace_ps3, copied in by gamebuild.py; discbuild.py rewrites them in their sectors
  if they fit, else moves them to free sectors like EBOOT (ICON0 grew 106,528 -> 110,100 bytes: moved).
- t23 = t22 + logo. RPCS3 (captures/t23logo): logo screen and PRESS START screen show the English logo.
  tests/DYRL_t23.iso: see below.
- tests/DYRL_t23.iso built (work/discbuild_t23.log; ICON0 moved to sector 559123, PIC1 in place). Checked: Windows
  mount: ICON0, PIC1, PARAM.SFO, EBOOT, 00005.m2ts hashes = sources, AACS hidden; RPCS3 boots the image with the
  English logo (captures/iso23/logo_crop.png). Deleted (superseded): tests/DYRL_t22.iso, tests/t22.
- Not checked: the PS3 menu background/icon on a real PS3 (they only appear in the PS3 menu), film via webMAN.
  Next: user copies DYRL_t23.iso to USB\PS3ISO and tests (same steps as for t22).

## 2026-12-13 Bug: missions started empty in the translated game (fixed in t24)
- User: in t23 the mission starts with no cut scene, no enemies, nothing to do; the Japanese game plays normally.
  Earlier "mission 1 with subtitles" checks (t08-t22) had only looked at the first seconds, which looked similar
  (the mission's "ENEMY WIPED OUT" banner at the start was in fact the sign of an empty mission).
- Found: the Japanese mission opens with the #01 title card, a cut scene, then the HUD. Tests: without fileset
  pictures still broken; without program text works -> halving the program text (work/bisect_loop.sh, automatic
  judge work/judge.py = HUD radar present in the last screenshots; navigation waits for the menu/hangar with
  references work/refs) -> E_0692510 追加装備 = column heading of every mission's unit table (DECISIONS 16).
- t24 = t23 with that line kept Japanese: mission 1 plays like the Japanese one (captures/t24m1/sheet.png: #01
  Macross card, cut scene with English subtitles, MISSION START, HUD, enemies).
- Learned: any program string can be a data key; Lua scripts use Japanese names as their own variables (no link to
  the program's strings). Not checked: missions after 1 (only mission 1 is open on a new save).
- Emulator: the user set up a gamepad (config/input_configs); it is set aside in work/input_configs_user_20261213
  during scripted runs and put back afterwards. User's emulator saves backed up in work/savedata_backup_20261213.
- tests/DYRL_t24.iso: Windows mount hashes = t24 (EBOOT, ICON0, 00005.m2ts), AACS hidden; RPCS3 plays mission 1 from
  the image (captures/iso24/sheet.png). Deleted (superseded, broken): tests/DYRL_t23.iso, tests/t23. User's gamepad
  settings and emulator saves put back. Next: user tests t24 (emulator or PS3).

## 2026-12-14 Check for other program text used as a lookup key (user request)
- Checked every translated program line two ways: (1) where the Japanese also occurs in game data (all extracted
  data, three encodings; whole words outside comments), (2) every place program code loads it, through each
  function's own TOC (Ghidra mixes TOCs up), and what it is handed to. Tools: tools/keyscan_data.py,
  keyscan_exact.py, keyscan_code.py (results work/keyscan/).
- Result: 追加装備 is the only key. Its only use is the mission-table check: it is never shown on screen, so keeping
  it Japanese shows no Japanese anywhere; nothing to change, no new build needed (t24 stays current).
- Everything else is display only (names in the mission tables' display-name column, the scripts' own song labels,
  comments, message/format/copy calls). See DECISIONS 16, NOTES "Program text that is also a lookup key".
- Fixed tools/ghq.ps1 and re_ghidra.ps1: Megazone 23 moved to D:\Claude (its Ghidra copy is used read-only).
- Limits: comparisons made by looping over a table were checked for the tables found (characters, songs, hunter
  list), not proven for every table; later missions still unplayed. Next: user tests t24.

## 2026-12-14 Pilot names and other Japanese left on screen (t26)
- User screenshot (t24): pilot names in Japanese. They come from the mission unit tables' display-name column (data
  files, never translated). Now English (tools/csvnames.py, 32 tables). Also: program lines the extraction missed
  (EX/UL 0-G Love, time of day, weather, 5 song titles) and the red battle-zone wall picture (copied from Macross 30).
  Search: all non-comment Japanese in data text files (tools: work/keyscan/datajp.py), uncovered Japanese in the
  program, Macross 30 cross-check of translated pictures, contact sheets of the folders the first survey skipped
  (effect, cockpit, scramble, addpack: only the wall had Japanese). DECISIONS 17.
- t26: RPCS3 mission 1 (captures/t26m1): card, cut scene, enemies, wingman panel "Hikaru Ichijo / Maximilian Jenius /
  Hayao Kakizaki", wall "OUT OF COMBAT AREA". tests/DYRL_t26.iso (read-back ok) plays mission 1 the same from the
  image (captures/iso26). Deleted (superseded): tests/t24, t25, DYRL_t24.iso. Gamepad settings and saves restored.
- Not seen yet: the other names (later missions), the new program lines (EX missions, song list, time/weather).
- User to decide: spellings Warera 25258 / Loli 28356 / Konda 88333 / Kamujin 03350.
- Fixed: tools/ghq.ps1 path. Next: user tests DYRL_t26.iso.

## 2026-12-14 v1.0 patch (game)
- work/release/Macross.DYRL.Hybrid.Pack.Game.English.v1.0.xdelta (60.2 MB) + README.txt (checksums of the original
  and patched image, steps). From tests/DYRL_game_t26.iso (film untouched). Checked: applied window by window to the
  original it gives the release disc exactly (MD5 7742e193...); changed windows hold only PS3_GAME/PS3_DISC/PS3_VPRM
  files (neighbours of the changed ones share 1 MiB windows), no film file; all 78 game files of the release disc
  are byte-identical to DYRL_t26.iso's (mission 1 played in RPCS3 from that image). Not yet tried with Delta Patcher.
- For the user: GitHub repository name (none given yet; others are shadwolf-labs/<name>-ps3-en); film subtitle
  delivery (DECISIONS 18); spellings Warera/Loli/Konda/Kamujin; real-PS3 test. Git not started yet.
- 2026-12-14 user decided: release the game patch only for now (no film add-on). GitHub repository still to be
  named by the user (Megazone 23's is github.com/shadwolf-labs/megazone23-ps3-en).

## 2026-12-14 v1.0 published
- Repository github.com/shadwolf-labs/macross_dyrl_myboyfriendsapilot2012-ps3-en (user gave the address): first
  commit pushed (59 files, DECISIONS 19), release v1.0 with the xdelta + README.txt. Checked: both files downloaded
  back from GitHub are byte-identical (MD5) to work/release.
- Not checked yet: Delta Patcher on the downloaded patch, a real PS3. For the user: spellings Warera/Loli/Konda/
  Kamujin; film subtitles later (user: game only for now).

## 2026-12-29 v1.1: the game program stays in the original's own container
- Same translation as v1.0; the patch no longer carries the game's program (DECISIONS 20, tools/ps3/selfpack.py): 7.2 MB.
- Checked: mission 1 in RPCS3; user's test on a real PS3 (CFW); the whole image compared with the original outside the changed
  part; no piece of the program found in the patch (2,000 random samples). Not checked: HEN.
