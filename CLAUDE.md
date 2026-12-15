# Macross DYRL PS3 (Hybrid Pack) translation - project guide

English fan translation of the Japanese PS3/Blu-ray hybrid disc *Chou Jikuu Yousai Macross: Ai Oboete Imasu ka -
Hybrid Pack* (Bandai Namco 2012, BD-50, 42 GB image). One disc, two parts:
1. **The film** *Do You Remember Love?* (1984; the 2012 remaster with Bandai's 2012 edits) as a Blu-ray movie
   (BDMV, AACS-protected). Goal: English subtitles the viewer can switch on in their player, based on a
   well-respected existing English translation (not our own from scratch).
2. **The PS3 game** *Watashi no Kare wa Pilot 2012* (私の彼はパイロット2012, BLJS93007, ARTDINK, Macross 30 engine).
   Translation only, not a port: stays a PS3 game, released as a patch.

Done the same way as the finished/ongoing projects: `C:\Users\Tim\Downloads\claude\Macross 30 PS3\` (closest
model: same ARTDINK engine and pack format) and `..\Megazone 23 PS3\` (first PS3 game: tools/ps3, movies),
`D:\Claude\Macross VFX2\`, `D:\Claude\Macross Plus PSX\` (Macross names). Do NOT modify those projects; copy
what we need.

## The user
- Not a programmer. Plain English, no jargon unless explained. Short reports; say clearly what you need from them.
- Decisions: give the options, what each means, and a recommendation with reasons.
- When they must do something: one step at a time, wait for them to confirm.
- Never claim something works without proof (emulator screenshots, recordings, player tests); say how it was
  checked and what is confirmed vs assumed. The film part cannot be checked in RPCS3 (no Blu-ray movie playback):
  it needs a PC player or the user's real PS3.
- Ask before deleting or discarding anything, except: once a new test disc is confirmed good, delete the older
  test builds it replaces. Ask before downloading/installing new programs.

## Ground rules
- Never modify, move or rename the original .iso (in this folder). Every test build is a new copy.
- Never put the film's video or audio (or a decrypted copy of it) in a release or in git: the film part of a
  release is subtitles (and playlist changes) only. How the film is read for timing work is the user's decision
  (docs/PLAN.md).
- Only translation-related changes to the game (no gameplay changes, no added features).
- Must work on a real PS3 (usual CFW/HEN ways of playing a disc image); no emulator-only tricks.
- Names: Hurin's spellings for film AND game (DECISIONS 5-6); official spellings only as reference (Macross: Hikaru Ichijyo, Lynn Minmay, Misa Hayase, Roy Focker, Max/Milia
  Jenius, Vrlitwhai, Exsedol, Boddole Zer ...) as in Macross 30's GLOSSARY. One name per thing, in
  docs/GLOSSARY.md; ask the user before settling an unclear one.
- "Translation by shadwolf-labs" on the game's title screen. Subtitle credits: credit the source translation.
- Subtitle all voiced speech, not song lyrics, no title card for songs (film too, unless the user decides otherwise).
- Git: NOT used until the translation is finished; then as user shadwolf-labs,
  email 344594856+shadwolf-labs@users.noreply.github.com. Disc files and anything extracted from them stay out.
- Reviews: at most two scenes at a time; log feedback in REVIEW_LOG.md.
- Emulator automation invisible, private RPCS3 copy in captures\rpcs3 only. One Whisper job at a time.

## Every task
- At the end of every task, update docs/progress.md (finished, learned, didn't work, next step) without being asked.
- Working unattended: take the option most consistent with docs/PLAN.md and the user's decisions, log it in
  docs/DECISIONS.md with how to reverse it, note what only the user can decide in docs/progress.md, move on.

## Folder layout
- `NOTES.md` technical findings - read first. `docs/PLAN.md`, `docs/progress.md`, `docs/DECISIONS.md`,
  `docs/GLOSSARY.md`, `REVIEW_LOG.md`.
- `tools/` our Python 3 tools (`pidx.py` copied from Macross 30; `bundles.py`, `mpls.py`).
- Not in git: `work/` (disc files, extractions, sheets), `captures/`, test builds.
- Run Python as `python -X utf8 -I tools/X.py`; tools that use Pillow/numpy run without -I.
