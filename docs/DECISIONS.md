# Decisions taken while working (Macross DYRL PS3)

The earlier projects' decisions (Macross 30 PS3, Megazone 23 PS3 ...) carry over unless listed here.

1. **Film subtitles = option B** (user, 2026-12-12): an English subtitle track the PS3 Blu-ray player offers in its
   Subtitle menu. Watched on a real PS3. Plan: keep the 39 GB film file untouched and add the subtitles as a
   separate small stream ("out-of-mux" sub-path, a standard Blu-ray feature) + changed playlists/clip info.
2. **MakeMKV installed** (user OK, 2026-12-12): v2.1.0 from makemkv.com (winget's record was stale: hash
   mismatch); developer's public beta key set in HKCU\Software\MakeMKV app_Key. Reverse: uninstall via
   C:\Program Files (x86)\MakeMKV\uninst.exe. Installer kept in dl/.
3. **Disk space** (user, 2026-12-12): be mindful. Read only the film's audio for timing (hundreds of MB), no full
   40 GB rips unless needed for the final PS3 image.
4. **Base subtitle script, provisional**: Hurin (Macross World) 2020 .ass, timed to the 2016 Blu-ray
   (work/subs_dl/hurin_2016bd, from dor-lomin.com). Free text file; Zentradi lines and song lyrics already in
   separate styles. Names to change to official spellings (Ichijo -> Ichijyo, Britai -> Vrlitwhai, Bodolza ->
   Boddole Zer ...). Re-timed to the 2012 edition by audio. Alternative: official 2025 Creative Sphere subs (4K
   Remaster Set BCQA-20, disc only). Reverse: swap the source file; the build steps stay the same.

## 5. Film subtitles keep Hurin's spellings (2026-12-12, user)
User: "Use Hurin's spellings." The film subtitles keep his names (Ichijo, Britai, Bodolza, Miria, Zentraedi, Micron,
Laplamiz ...) instead of the official ones in CLAUDE.md. Only his inconsistent "Boldoza" is made "Bodolza".
Not yet decided: whether the game follows the film's spellings or the official ones (ask when the game starts).
Reverse: put the official swaps back in work/subs/names.json (listed in docs/GLOSSARY.md) and rebuild the track.

## 6. Game uses Hurin's spellings too (2026-12-12, user)
Same names as the film subtitles (Ichijo, Britai, Bodolza, Miria, Zentraedi ...), so the disc is consistent.
CLAUDE.md "Names" rule now: Hurin's spellings for film and game; official spellings only as reference (GLOSSARY).

## 7. Game: subtitle the combat shouts too (2026-12-12, user)
Scope = story radio lines (161) AND the ~2,600 engine-picked combat shouts. User also ruled out relying on the
Lua information window (CreateText) for subtitles: it can already be in use when someone speaks.
So subtitles need their own display, drawn by the program (EBOOT change, fake-signed SELF for CFW/HEN, as Macross
30 notes). First step: decrypt EBOOT, look for a dormant subtitle display / battle-text code (Macross 30, the later
game on this engine, has gop_battletext + a bottom subtitle line built in).

## 8. Game subtitles: no subtitle for pure non-verbal sounds (2026-12-12, unattended)
Screams, grunts, gasps, breaths and laughter in the voice clips get no subtitle; short real words ("Damn!",
"Roger!", "Huh?") do. Singing gets none (CLAUDE.md: no song lyrics). Reason: subtitles for "Aaagh!" on every hit
would clutter the screen during combat. Reverse: give those clips text in work/subs_game/en/*.json (value "" now).
Exsedol keeps the official spelling (Hurin's film script never names him).

## 9. Program text names and fits (2026-12-12/13, unattended)
裏 missions = "EX <name>", UL kept; STAGE names shortened
to fit the ~50-unit field (宇宙 "Stars" (user 2026-12-13, was "Orbit"), 戦艦内 "Ship", 市街地 "City", 海上 "Sea"); 一条 輝 in the 12-byte pilot
name field = "Hikaru"; Macross 30's English reused for identical strings (names changed to ours); Havok news
leftover not translated. Reverse: edit work/text_game/en/eboot_*.json and rebuild (tools/gamebuild.py).

## 10. "Space" as a custom font picture (2026-12-13, user's request)
宇宙 (STAGE field, ~50 units; "Space" is 58) is shown as "Space" drawn ~9% narrower from the game's own letters,
stored in the font under the unused character 亅 (tools/fontword.py, WORD_SPEC). Reverse: set E_069e0d0 in
work/text_game/en/eboot_1.json to "Stars" (proven t16) and delete work/replace/data/font/, rebuild.

## 11. Picture wording (2026-12-13, working unattended)
- Button guides: 表／裏選択 "Normal/EX", 機体を見る "View Unit"; can't-launch card "CAN'T / LAUNCH"; stat labels
  abbreviated to fit (STAM., AWAKE, SHOT DEF, MELEE DEF); 方向キー "D-Pad"; ○ボタン "Circle button" in tips.
- Control manuals: terms from the program text (Fighter, Gerwalk, Battroid, Normal/Real Flight, SP gauge, Command
  Skill); ザコ "small fry"; 操作マニュアル "CONTROLS"; ※操作タイプA時 "*Control Type A".
- Staff roll: names given-name first; Macross 30's readings for the same people. Unsure readings (usual reading
  used): 小野純明 Sumiaki Ono, 長田敏之 Toshiyuki Nagata, 黄木翔太 Shota Ogi, 大木明人 Akito Oki, 張堂明 Akira Chodo,
  大野統 Osamu Ono, 安子太樹 Taiki Yasuko, 松田宙 Sora Matsuda, 黒澤豪 Go Kurosawa, 中田理生 Rio Nakata, 冷泉弘隆
  Hirotaka Reizei, 宮本秀吾 Shugo Miyamoto. ライブラリ出演 = "(archive recordings)". Characters in Hurin's spellings.
- Reverse: edit the text in tools/pics.py (MAN_RIGHT, mission_pose, wallpaper_manual, DYRL_CREDITS), run
  `python -X utf8 tools/pics.py NAME`, rebuild; or delete the file from work/replace to keep the Japanese picture.
- (later, 2026-12-13) Battle banners: short plain English instead of the big Japanese (TARGET SIGHTED, ENEMY WIPED
  OUT, ALLY DOWN for 友軍機大破 ...); the game's own small English lines are kept. Counter 残り..分/秒 -> "LEFT: .. MIN/SEC".
  Mission title cards use the program text's mission names. Reverse: tools/pics.py ope29 / ope_w207 / MF_TITLES.

## 12. Game disc image: program moved to empty sectors (2026-12-13, unattended)
Our EBOOT.BIN is 1.9 MB larger than the original, so tools/discbuild.py writes it at sector 553920 (empty on the
original disc, outside the encrypted region list) and points the three directory entries (ISO9660, Joliet, UDF) there;
the original program's sectors are blanked. Everything else keeps its place. Reverse: change FREE_LBA, or rebuild the
file system instead (bigger change, needed anyway if the film's subtitle files go on the same image).

## 13. English game name (2026-12-13, user: "Replace both")
XMB title (PS3_GAME/PARAM.SFO TITLE) and the program's name for its save data: 私の彼はパイロット2012 ->
"My Boyfriend's a Pilot 2012" (song name as decided earlier). Reverse: GAME_TITLE in tools/gamebuild.py,
TITLE_STRINGS in tools/subpatch.py.

## 14. Combined disc image (2026-12-13, user: one image, webMAN MOD)
One image = translated game + unlocked film + English subtitle track (tools/discbuild.py). The AACS folder is hidden
by renaming it AACX (the film is decrypted; same as the film test image test2). Reverse: drop the rename in
discbuild.py; or build film-only / game-only images (--game-only).

## 15. Title logo in English (2026-12-13, user: "the screens that open when you launch the game have the untranslated title")
In the logo on the title screen (title_logo00.dds), the PS3 menu background (PIC1.PNG) and icon (ICON0.PNG):
愛・おぼえていますか -> "Do You Remember Love?" (red, Georgia Bold), 私の彼はパイロット -> "My Boyfriend's / a Pilot"
(blue, Georgia Bold Italic) beside the original red 2012. Kept as drawn: the マクロス / MACROSS block and its small
超時空要塞 plate (franchise logo, English already under it). Glow behind the words redrawn to match.
Reverse: delete work/replace/data/menu/title/title_logo00.dds and work/replace_ps3, rebuild (tools/pics.py
title_logo / ps3_menu_pictures make them).

## 16. One program text line stays Japanese: 追加装備 (2026-12-13, bug fix)
User (playing t23): after launch, no cut scene, no enemies, nothing happens; the Japanese game plays fine.
Cause (found by halving the 674 translated program lines, mission 1 played each time): E_0692510 追加装備
("Extra Equip") is also the column heading the program looks for in every mission's unit table
(data/locate/*.csv): FUN_000a4810 = strstr(table cell row 0 / column 4, "追加装備"). Translated, the table is not read and
the mission starts empty. Fix: KEEP_JA in tools/subpatch.py.
Full check (2026-12-14, user asked for every similar case): that check is the string's ONLY use in the program - it
is never put on screen (the second "use" Ghidra showed, 0x3b3020, is a different TOC: vector data), so no Japanese
shows anywhere; the words players see for the feature are other, translated lines (E_06a16d0, E_06a17d0 ...).
No other translated line is a key: tools/keyscan_code.py (each function's own TOC) finds 63 lines used directly by
code, all display/format/message/copy except this one; tools/keyscan_data.py + keyscan_exact.py find every other
whole-word match in game data to be a "display name" column value, a Lua script's own number label (songs: the
program's song table carries the same numbers) or a comment; the character table is matched by code (ps_roy), both
copies of each name translated alike; no two program lines share the same Japanese; our build changes no data text.
Reverse: remove the key from KEEP_JA (breaks missions).

## 17. Japanese shown from data files and missed lines translated (2026-12-14, user request)
User (screenshot, t24): pilot names above units and in the wingman panel were Japanese; asked to translate them and
"any other similar untranslated Japanese".
- Mission unit tables (data/locate/*.csv, 32 files): display-name column only (312 cells, 15 names), by
  tools/csvnames.py -> work/replace/data/locate. Every other byte unchanged (header with 追加装備 kept, DECISIONS 16).
  Names as the program's own translations / GLOSSARY; new (not in Hurin, my choice, user to confirm): Kamujin 03350
  (project's earlier "Kamujin"), Warera 25258, Loli 28356, Konda 88333 (official Macross romanizations).
- Program lines the text list missed (one Japanese character or full-width letters): EX/UL 0-G Love, Day/Evening/
  Night, Clear/Cloudy/Rain/Fog/Snow, five "(Vocal)" song titles - EXTRA_STRINGS in tools/subpatch.py (key-checked:
  not in any data, only in display tables).
- Battle-zone wall picture data/effect/tex_ef_loc06.dds (outside the first picture survey): byte-identical to Macross
  30's, its English "[OUT OF COMBAT AREA]" copied (pics.py tex_ef_loc06).
- Left as is: Japanese in scripts that is never shown (debug/error messages, screen-position labels 右上 etc. which
  are keys, AI table row labels), full-width English song titles without Japanese (e.g. ＩＮＦＯＲＭＡＴＩＯＮ ＨＩＧＨ).
Reverse: delete work/replace/data/locate and/or work/replace/data/effect, empty EXTRA_STRINGS; rebuild.

## 18. v1.0 patch = game only; film left as on the original (2026-12-14, user: "produce the xdelta patch, game 1.0")
The test images unlock the film (DECISIONS 14); a patch from them would carry the decrypted film, which CLAUDE.md
forbids in a release. v1.0 = xdelta from the original image to tests/DYRL_game_t26.iso (discbuild --game-only;
tools/release.py, patch writer tools/vcdiff.py copied from Megazone 23). release.py refuses to finish if any film
file (BDMV/AACS/CERTIFICATE) lies in a changed window. Film subtitles: delivery still the user's choice (subtitle
file beside the film, or a track added to the still-locked film after a real-PS3 test).
Reverse: build the release from another disc with tools/release.py.

## 19. What the public repository holds (2026-12-14, my choice while publishing v1.0)
github.com/shadwolf-labs/macross_dyrl_myboyfriendsapilot2012-ps3-en (name from the user). Like Megazone 23's: tools,
docs, NOTES, README with 3 cropped RPCS3 screenshots, English text in script/en (copies of work/text_game/en and
work/subs_game/en_all.json as voice_subtitles.json). Left out: disc files, work/, captures/, tests/, the patch
(release asset only) and tools/aacs_stream.py (film unlocking helper; not needed for the game, kept local only).
Reverse: remove the line from .gitignore and commit the file.

## 20. The game program stays in the original's own container; no game program in the patch (2026-12-28, user: "please fix my boyfriend's a pilot")
v1.0's program was fake-signed and moved, and its patch carried the program (compressed). Now tools/ps3/selfpack.py (from
Megazone 23, extended: one segment may grow) puts the changed program back into the original EBOOT.BIN container: same
keys, so unchanged parts stay identical to the disc and the patch only copies them. The header signature is not
renewed (as Megazone 23 v1.0.2, which the user's CFW PS3 accepts; here the file is also longer: to be tested).
Reverse: in tools/gamebuild.py call tools/ps3/fself.py again.
