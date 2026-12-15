# Plan (Macross DYRL Hybrid Pack, PS3)

Two tracks. The film track is new (no earlier project subtitled a Blu-ray movie); the game track follows
Macross 30 PS3 (same engine) and Megazone 23 PS3.

## Film track - English subtitles for the Blu-ray movie
| # | Milestone | State |
|---|---|---|
| F0 | Pick the source translation (respected English subtitles) | open: user |
| F1 | Way to read the film's audio for timing (the streams are AACS-protected) | open: user |
| F2 | Re-time the subtitles to THIS edition (2012 edits) and to the disc's playlist clock | |
| F3 | Delivery (see options) and test on PC player + user's real PS3 | |
| F4 | Release | |

Delivery options (the disc has no subtitle track, so "turning subtitles on" needs one added):
- **A. Subtitle file beside the film** (.srt/.ass timed to the disc's main playlist): works with any PC player
  playing the disc or a personal backup (VLC, mpv, MPC). Zero risk, small, no disc change. Does not show on the
  PS3's own Blu-ray player.
- **B. English subtitle track added to the disc image** (a new small subtitle stream file + changed playlists),
  so the PS3 Blu-ray player's Subtitle menu offers "English". The film itself stays untouched (still protected);
  only small files are added. Unproven: depends on the PS3 player accepting an added, unprotected subtitle file
  on a protected disc and on how the user plays the image (CFW/HEN mounting of a Blu-ray movie). Real-PS3 test
  required; can't be tested in an emulator.
- C. Re-make the whole film stream with subtitles inside: not possible as a patch (needs unprotecting and
  re-distributing the 39 GB film). Rejected.
Recommendation: A first (always works, needed anyway for B's timing), then try B as a bonus.

## Game track - same milestones as Macross 30 PS3
| # | Milestone | State |
|---|---|---|
| 0 | Good disc image (Redump match) | to do |
| 1 | Tools: RPCS3 private copy, EBOOT decrypted, packs (pidx/bundles done) | packs readable 2026-12-12 |
| 2 | First English on screen (proof) | |
| 3 | Test-build builder (copy from Macross 30 build.py) | |
| 4 | Pictures (~20 with Japanese) + "Translation by shadwolf-labs"; EBOOT strings if any | |
| 5 | Speech: 161 scripted radio lines (Japanese already in the scripts) via CreateText if it works; film clips in the cockpit window | |
| 6 | Check every screen in RPCS3 | |
| 7 | User reviews | |
| 8 | Patch v1.0, GitHub release (ask first) | |

## Carried over (unless the user says otherwise)
- Work from the decrypted image; release = patch (Megazone/Macross 30: xdelta against the decrypted image).
- Test builds = copies with files rewritten in place. PS3 menu name (PARAM.SFO) in English.

## Decisions made by the user
(none yet)

## Open (for the user)
- Which English translation for the film (F0); how they want to watch it (PC, PS3, both) (F3).
- How to read the protected film for timing (F1).
- Game: subtitle only scripted radio lines (161), or also try the ~2,600 combat barks (needs program change).
- Repo name.
