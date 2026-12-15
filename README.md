# Macross: Do You Remember Love? Hybrid Pack - *My Boyfriend's a Pilot 2012* (PlayStation 3) - English Translation

An English fan translation of the PS3 game on the *Chou Jikuu Yousai Macross: Ai Oboete Imasu ka - Hybrid Pack*
disc (超時空要塞マクロス 愛・おぼえていますか Hybrid Pack, Bandai Namco 2012): *Watashi no Kare wa Pilot 2012*
(私の彼はパイロット2012, BLJS93007, ARTDINK), by **shadwolf-labs**. A Valkyrie flight-action game retelling the
film *Do You Remember Love?*, built on the *Macross 30* engine.

**Current version: 1.0** (game only; the film on the disc is not changed). Download it from [Releases](../../releases/latest).

## Screenshots

![Title screen](screenshots/title.png)
![Mission select](screenshots/mission.png)
![Cockpit](screenshots/cockpit.png)

## Translated

- The title screen and "Translation by shadwolf-labs"; the game's name and logo in the PS3 menu
- Menus and screens: missions, hangar, unit info, settings, save/load, the battle displays
- Subtitles for the voiced radio lines during missions
- Pilot and ship names in the battle displays, song titles, time of day and weather
- Pictures with Japanese text: mission title cards, controls and loading screens, hangar and pause labels,
  button guides, staff credits, the battle-zone wall

Names follow Hurin's English translation of the film (Hikaru Ichijo, Lynn Minmay, Misa Hayase, Roy Focker,
Maximilian Jenius, Britai 7018 ...). Song lyrics are not subtitled.

## Patching

1. Start from this image of the disc (game part already decrypted, as dumped for PS3 use):

   | Size | CRC32 | MD5 | SHA-1 |
   |---|---|---|---|
   | 45,066,813,440 | 5CDF7937 | a1cb37d3930e59048eb76be704096165 | 349378808a176ab8b39d40160c19694b89492fd8 |

2. Apply `Macross.DYRL.Hybrid.Pack.Game.English.v1.0.xdelta` to it with
   [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta patcher. Patched (same size):

   | CRC32 | MD5 | SHA-1 |
   |---|---|---|
   | E0698996 | 7742e19393ebcd6503dbaac00172002d | f5b61a16591127a2e750b923fcc1969bb708170e |

3. On a real PS3, delete the game's installed data first (Game Data Utility, BLJS93007), otherwise the game keeps
   using the Japanese pictures it installed earlier.

Play the patched image the usual way on a PlayStation 3 with custom firmware or HEN, or in RPCS3. Only the game's
files change; the film part of the disc stays exactly as on the original.

## Known limitations

- The film (*Do You Remember Love?*) is not subtitled by this patch.
- Song titles already written in English letters on the disc are left as they are.

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the disc (Python 3, Pillow, numpy;
RPCS3 to decrypt the game program). No game data is included in this repository. The English text is in
[`script/en/`](script/en/): the program text (`eboot_*.json`, copy to `work/text_game/en/`) and the radio
subtitles (`voice_subtitles.json`, copy to `work/subs_game/en_all.json`). Extract the disc into `work/` as
described in [`NOTES.md`](NOTES.md); `python -X utf8 tools/gamebuild.py tests/NAME` builds the game files,
`python -X utf8 tools/discbuild.py NAME --game-only` the disc image, and
`python -X utf8 tools/release.py v1.0 --disc tests/DYRL_game_NAME.iso` the patch in `work/release/`.
Some pictures reuse the English versions made for the Macross 30 translation.

## Credits

Translation and hacking: shadwolf-labs. Names after Hurin's English translation of the film.
