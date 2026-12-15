# Translating the game's voice lines (subtitles) - brief

Game: *Chou Jikuu Yousai Macross: Ai Oboete Imasu ka - Watashi no Kare wa Pilot 2012* (PS3, ARTDINK), a flight
action game set in the 1984 film *Macross: Do You Remember Love?* (DYRL). Every voice clip that plays in a
mission gets an English subtitle, low on screen, while the clip plays.

## Input: work/subs_game/jobs/<job>.json
A list of clips: `name` (clip file name), `sec` (clip length in seconds), `ja` (Japanese from speech recognition,
Whisper - mostly right, sometimes wrong), optional `segs` ([start s, end s, Japanese] per sentence, for clips with
several sentences), optional `script` (the developers' own transcript from the mission scripts - trust it over `ja`).

## Output: work/subs_game/en/<job>.json + work/subs_game/en/<job>_notes.md
JSON object, one entry per clip, in the same order: `"name": value` where value is
- `""` = no subtitle: only pure non-verbal sounds (screams, grunts, gasps, breaths, laughter) and singing (song
  lyrics are never subtitled). A short real word ("Damn!", "Huh?", "Roger!", "Yes!") IS speech: subtitle it.
- a string = the English subtitle (one page), or
- pages `[[0, "first part"], [3.68, "second part"], ...]` when the line does not fit in one page. Page starts in
  seconds from the clip start (use the `segs` start times where given; first page starts at 0; each page shows
  until the next starts).
A page holds at most 2 lines of about 40-45 characters (proportional font; the build breaks lines at spaces).
Check: `python -X utf8 -I tools/subcheck.py work/subs_game/jobs/<job>.json work/subs_game/en/<job>.json` must
say OK (it reports pages that need 3+ lines, bad page times, missing clips, very fast reading). One clip:
`python -X utf8 -I tools/subwrap.py "text"`.
Notes file: lines you are unsure about (speech recognition looks wrong, meaning unclear, hallucinated
repetition), one per line: `name - Japanese - your English - why unsure`.

## Style
- Natural, idiomatic English subtitles; short and easy to read in the time the clip plays (about 15-17 characters
  per second is comfortable). Keep each character's voice. Military radio lines crisp ("Roger!", "Copy that").
- No Japanese honorifics except "Sempai" (Hikaru for Roy, as in the film's English); "-kun/-san" dropped or turned
  into English ("Lieutenant", the name). Ranks: Lieutenant, Commander, Captain, Ensign.
- Speech recognition errors: fix them from context (homophones, a misheard name). If the Japanese is a long loop of
  the same words (a recognition hallucination), translate the plausible short line and note it.
- One English name per thing, as below (Hurin's film translation spellings; official ones only where he has none).

## Names and terms (docs/GLOSSARY.md)
People: Hikaru Ichijo; Lynn Minmay (Minmay); Misa Hayase; Roy Focker; Max (Maximilian Jenius); Hayao Kakizaki
(Kakizaki); Claudia; Global (Captain Global); Britai (ブリタイ, "Britai 7018"); Exsedol (エキセドル, "Exsedol Folmo";
his speech is formal and old-fashioned: "...ですぞ"); Miria (ミリア, "Miria 639"); Gorg Bodolza (ゴル・ボドルザー,
"Bodolza"); Moruk Laplamiz (ラプラミズ); Kamujin (カムジン).
Peoples: Zentraedi (one man: Zentran), Meltrandi (one woman: Meltran), Micron(s) (マイクローン = humans as the
giants call them), Culture (文化), Protoculture.
Units/places: Macross; ARMD-01; Prometheus; Daedalus; Delta-1 (デルタワン, Misa's call sign); Skull Squadron,
Angel, Apollo (小隊 = squadron); Skull-1, Skull-11...; Valkyrie (VF-1); Fighter / Gerwalk / Battroid (modes);
Destroid; Regult (リガード); Glaug (グラージ); Queadluun-Rau (クァドラン・ロー); Nousjadeul-Ger (ヌージャデル・ガー);
reaction weapon(s) (反応兵器); fold (フォールド); Bodol Fleet (ボドル基幹艦隊).

## Speakers (clip name prefix)
vps_hik Hikaru (young pilot, casual, hot-headed) - vps_roy Roy Focker (Skull leader, cocky veteran, big-brother)
- vps_max / vpi_max Max (polite, calm genius ace; vpi_max = Max flying for/with the Zentraedi side)
- vps_hyo Kakizaki (loud, cheerful, food jokes) - vps_lyn Minmay (idol singer; chatter/cheering in missions)
- vos_mis Misa Hayase (operator Delta-1 on the Macross bridge; formal, strict, briefings and orders)
- vo7_exd Exsedol (Zentraedi archivist/strategist, the operator in Zentraedi-side missions; formal, archaic)
- vpz_mil Miria (Meltrandi ace, proud, competitive) - vpz_vlt Britai (Zentraedi commander, gruff, dignified)
- vpz_bd2 Bodolza (supreme commander of the Zentraedi main fleet, imperious)
Clip numbers group situations (mission start, lock-on, hit, kill, ally down, enemy reinforcements, mission
complete...): neighbouring clips are usually variants of the same situation, which helps with unclear lines.
