# Macross DYRL PS3 (Hybrid Pack) translation - project guide

English fan translation of the Japanese PS3/Blu-ray hybrid disc *Chou Jikuu Yousai Macross: Ai Oboete Imasu ka -
Hybrid Pack* (Bandai Namco 2012, BD-50, 42 GB image). One disc, two parts:
1. **The film** *Do You Remember Love?* (1984; the 2012 remaster with Bandai's 2012 edits) as a Blu-ray movie
   (BDMV, AACS-protected). Goal: English subtitles the viewer can switch on in their player, based on a
   well-respected existing English translation (not our own from scratch).
2. **The PS3 game** *Watashi no Kare wa Pilot 2012* (私の彼はパイロット2012, BLJS93007, ARTDINK, Macross 30 engine).
   Translation only, not a port: stays a PS3 game, released as a patch.

Done the same way as the finished/ongoing projects: `Downloads\claude\Macross 30 PS3\` (closest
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

## Release patches: keep the game's own data out (rule from the user, 2026-12-24)
**Why:** the old `tools/vcdiff.py` / `tools/release.py` only recognised unchanged data at the same offset or in whole
2048-byte sectors. When a file inside a packed archive changes size, everything after it shifts by a few bytes, nothing
lines up any more, and the patch carries the rest of the archive. Battle Orchestra's patch was 212 MB for 4.6 MB of
real changes. That hands out the game's original data, so it must not be released.

- **Make every release patch with `tools/smallpatch.py`** (Python 3 + numpy; its header explains it), not with the old
  matching in vcdiff.py / release.py. If release.py is used for the README and checksums, make it call smallpatch.py.
  `python -X utf8 tools/smallpatch.py make ORIGINAL TRANSLATED PATCH`
- **It needs the xdelta3 program to make the smallest patch** (on the PATH, or `xdelta3.exe` next to smallpatch.py). Without
  it the built-in search is used: also correct, but on some discs far bigger (Yamato PS2 game 1: one file 53 MB instead
  of 4 MB). Version 3.0.11 (github.com/jmacd/xdelta-gpl) was put in tools/ on 2026-12-24 with the user's OK. Never commit
  xdelta3.exe to the repo (it is listed in .git/info/exclude).
- It rebuilds the disc from the patch, compares it, and lists which disc files the new bytes are in. **Read that list.**
  Release only if it says YES, there is no WARNING, and the size makes sense for what was translated.
- **Never re-encode a movie** or put movie data in a patch. English over a movie is drawn by the game while the original
  movie plays; the movie files stay byte-identical. If that isn't possible, stop and ask the user.
- If a patch is much bigger than the text and pictures that changed, find out why before releasing. (Repacking an
  archive: keep every unchanged file's packed bytes exactly as they were.)
- Also apply the finished patch once with Delta Patcher to a copy of the original image and compare the checksum.
- If this game's patch is in `Downloads\claude\Small patches\` (`plan.json` or `plan2.json`): the file on GitHub was replaced on 2026-12-24 with
  a small one of the same name and version (the translated disc and its checksums did not change). The bigger patch
  in this game's own release folder is out of date: don't upload it.
- READMEs on GitHub were edited directly on 2026-12-24 (an "Also known as" line): `git pull` before the next push.
