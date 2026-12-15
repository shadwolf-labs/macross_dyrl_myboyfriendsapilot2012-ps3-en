# Translating the game's program text (menus, missions, mecha, skills) - brief

Game: *Chou Jikuu Yousai Macross: Ai Oboete Imasu ka - Watashi no Kare wa Pilot 2012* (PS3, ARTDINK; same engine
as Macross 30), a flight action game set in the 1984 film *Macross: Do You Remember Love?*. Its menu and mission
text sits inside the program as 675 Japanese strings. Each is replaced IN PLACE: the English must fit in the
Japanese string's bytes (UTF-8: a Japanese character = 3 bytes, an English letter = 1 byte, so English usually
has room, but 2-character labels like 伍長 (6 bytes) need short words or abbreviations).

## Input: work/text_game/jobs/eboot_<n>.json
List of `{key, ja, bytes, w, m30}`: `ja` the Japanese (`\n` = line break), `bytes` = the most UTF-8 bytes the English
may use, `w` = width of each Japanese line in font units (English letters are about half as wide as Japanese
characters), `m30` (when present) = the English the Macross 30 translation used for the identical string - reuse
it, but change names/terms to the forms below (e.g. Zentradi -> Zentraedi, Milia -> Miria, Vrlitwhai -> Britai).

## Output: work/text_game/en/eboot_<n>.json + eboot_<n>_notes.md
JSON object `{"E_xxxxxxx": "English", ...}` in job order. Every key in the job gets an English value, except:
leave out (keep Japanese) only the Havok news text (E_06b6278, a developer leftover). Debug/test strings and engine
error messages are translated plainly (cheap; nobody sees them normally).
- Keep `\n` line breaks where the Japanese has them (same layout); you may add `\n` inside a long line.
  Line width: each English line should be no wider than the widest Japanese line of that string (checker warns).
- Keep printf codes (`%s`, `%d`, `%02d`, `%11d`, `%02llu` ...) in the same order; the checker fails otherwise.
- `￥ｎ` (full-width yen + n) in two skill texts is the game's own line break: write `\n` there.
- Full-width letters/digits (ＶＦ－１Ａ, ５５ｍｍ) -> normal ASCII (VF-1A, 55mm). Keep ●, ○, □, ×, △, ☆ symbols
  (the font has them; ○/□ name the PS3 buttons).
Check: `python -X utf8 -I tools/ebootjob.py check` -> must report 0 errors; fix width warnings by rewording or
adding `\n` (a few unavoidable ones are fine: list them in the notes).
Notes file: anything unsure (meaning, a name), one per line: `key - Japanese - English - why`.

## What the strings are (in program order)
- E_068d478-E_068e3b8: leftover menu/name lists from a city mode not in this game, and debug dummy names
  (comedians, food words) - translate plainly.
- Faction names, song/music list (custom soundtrack screen: title + `作品` work / `歌` singer / `作詞` lyrics /
  `作曲` music; "ゲームオリジナル" = "Game original"). Song titles: official English titles where they exist
  (愛・おぼえていますか = "Do You Remember Love?"; 私の彼はパイロット = "My Boyfriend Is a Pilot"; 2億年前のように
  静かだね ...); instrumental BGM titles translated. People: Mari Iijima (飯島真理), Kazumi Yasui, Kazuhiko Kato,
  Kentaro Haneda, Akane Asa; work titles: "Super Dimension Fortress Macross", "Macross: Do You Remember Love?".
- Mecha (VF-1A/S Valkyries of Hikaru, Max, Kakizaki, Roy; Regult; Nousjadeul-Ger; Queadluun-Rau; air battle
  pod) with descriptions and loadouts (メイン武装 Main weapon, 特殊武装 Special weapon, 通常装備 Standard loadout,
  SPA special attack names), weapon texts, characters + biographies (（ＣＶ：name） = "(CV: voice actor)"), missions
  (name, briefing, objective, area; 裏 = "Ura"/hidden version -> "EX"; UL = Ultimate - keep "UL"), skills
  (name + effect; 消費ＳＰ：２ブロック = "SP cost: 2 blocks"), hangar help lines, prompts, save/HDD messages, ranks,
  Lua engine error messages, AI-profile names (ザコ用 = grunt).

## Names and terms (docs/GLOSSARY.md; Hurin's film spellings, official forms where he has none)
Hikaru Ichijo; Lynn Minmay; Misa Hayase; Roy Focker; Max / Maximilian Jenius; Hayao Kakizaki; Claudia; Global;
Britai (ブリタイ７０１８ = "Britai 7018"); Exsedol (エキセドル・フォルモ = Exsedol Folmo); Miria (ミリア６３９ =
"Miria 639"); Gorg Bodolza (ゴル・ボドルザー); Kamujin; Zentraedi (male race; one man: Zentran), Meltrandi (female;
one woman: Meltran), Micron(s), Protoculture, culture; 統合軍 = U.N. Spacy is NOT the film's term: use "UN Forces"
(as Macross 30); Macross; Skull Squadron; Valkyrie; Fighter / Gerwalk / Battroid; Regult; Nousjadeul-Ger;
Queadluun-Rau; reaction warhead (反応弾); Ghost; fold; Delta-1. Other Macross series (music list, skills, bonus
pilots: Basara, Mylene, Sheryl, Ranka, Sharon, Sara, Ishtar, Mun, Bobby, Sivil...): official spellings as in
Macross 30. Ranks: 伍長 Cpl., 軍曹 Sgt., 少尉 2nd Lt, 中尉 1st Lt, 大尉 Capt., 少佐 Major ... (as Macross 30).
The player's squad leader role 隊長 = "Commander" in voice subtitles; in mecha names 隊長機 = "Leader" unit.
Style: menu English, short and clear; descriptions in plain, natural English.
