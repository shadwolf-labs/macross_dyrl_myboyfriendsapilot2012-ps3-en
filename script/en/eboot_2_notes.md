# eboot_2 translation notes (337 of 338 strings; E_06b6278 Havok news left in Japanese as instructed)

## Doubtful names / meanings
E_069ec58 - カールチューン - Culture Tune - mission name; pun on カルチャー (culture) + チューン (tune), Zentraedi-side mission. Transliteration "Kaarl Tune" possible. Must match the eboot_1 translator's choice.
E_069ef18 / E_069f0f0 - デブラン デカルチャー - Debran Deculture - デブラン unknown word (Macross 30 glossary: "Debran (?)", Zentran insult). Base mission name E_069eb20 is in eboot_1: keep the same.
E_069eef0 / E_069f0c8 - ガドラス - Gadras - unknown proper name, transliterated. Base mission name E_069e9d8 in eboot_1.
E_069ee88 - ラヴ・モーメント - Love Moment - mission name (base E_069e700 in eboot_1); literal.
E_069ee40 - ララバイ - Lullaby - mission name (base E_069e558 in eboot_1).
E_069ed68 etc. - 裏　X / UL　X - EX X / UL X - per brief; long titles (My Boyfriend Is a Pilot, Do You Remember Love?) split with \n to keep width; remove the \n if the mission list draws only one line.
E_069ee68 - フラグクラッシャー - Flag Crusher - bonus objective name (pun on "flag" = romance flag / death flag); literal.
E_069ed90 - マクロス防衛成功 - Macross saved - bonus objective.
E_069ec80 - メルトラン - the Meltrandi - used here for the whole race, so the race name, not "Meltran" (one woman).
E_069f340 etc. - 長田 - Nagata - developer's name in debug strings; could also be read Osada. 江上 = Egami.
E_069fb70 - 鉄壁 - Aegis - 6-byte limit; "Iron Wall" does not fit (the AI profile 鉄壁の人 E_082f1ac keeps Macross 30's "Iron Wall").
E_069fe70 - ミサイル見切り - Missile Sense - "seeing through missiles"; effect: slows enemy missiles.
E_069fec0 - 格闘の遺伝子 - Melee Genes - literal "genes of close combat".
E_069ffc8 - 激励 - Rally - 6 bytes ("encouragement").
E_06a0608 - マックス・ワールド・セカンド - Max World Second - stops time for everyone but you (JoJo "The World" joke on Max); kept literal.
E_06a0638 - ※Ｌボタン - *Hold L - ※ written as * (unsure the font has ※); "L" may really mean L1.
E_06a07f8 - パートナーを救助した時、ＨＰを５０％まで回復する - A rescued partner gets HP back up to 50% - assumed the partner's HP, not the player's.
E_06a0850 - サイバーグラント - Cyber-Grunt - as Macross 30 glossary (Frontier term, marked "?" there).
E_06a0a78 - 鬼教官 - Drill Sgt - "demon instructor", 9-byte limit.
E_06a0b98 - サーカス飛行 - Circus Flight - Itano Circus reference.
E_06a0c00 - トライアングラー - Triangler - official Frontier song title.
E_06a0c20 / E_06a0f70 - 友好度 - affinity - character friendship value; check the term used elsewhere in the game text.
E_06a0d80 - やりくり上手 - Thrifty - "good at making ends meet".
E_06a0de8 - 急速回復 - Quick Heal
E_06a0ee0 - 改造一筋 - Tuning Freak - "devoted to upgrades"; Tune points = チューンポイント, Nyan Nyan = 娘々 (Macross 30 glossary).
E_06a0fe0 - 耳栓 - Plugs - "earplugs" in 6 bytes; "Deaf" is the alternative.
E_06a1098 - 中華飯店常連客 - Nyan Nyan Regular - "regular at the Chinese restaurant" = Nyan Nyan.
E_06a0478 - ゼントラン系兵器 - Zentran arms - Zentran-type weapons; Zentraedi pilots.
E_06a1448 - 操作タイプＢ - both sticks "transform" - faithful to the Japanese, which really says both sticks transform.
E_06a26c8 / E_06a3770 / E_06a3780 - 機体概要 / 武装概要 / 通常装備 - Unit Info / Arms Info / Standard - 12-byte limits ("Standard loadout" does not fit).
E_06a3fe8 / E_06a4058 - マクロス・クォーター - Macross Quarter - leftover from Macross 30, kept.
E_06a4930 - 中断 - Quit the mission - could also be "Abort".
E_06a6448 - play record - labels shortened (Play time / Sorties / Kills / Missiles) to fit; alignment of %11d columns depends on the font, check on screen.
E_06a8ec8 - 艦隊司令 - Fleet Cmdr - 12 bytes.
E_082ebe0 - 覚醒（スキル用） - Awaken (skill) - matched to the skill name "Awaken" (Macross 30 had "Awakening (skill)").
Ranks, hangar help lines, Lua errors, BGM/save messages, AI profiles: Macross 30 English reused unchanged.

## Width warnings left (86), all judged unavoidable or harmless
- Short labels (skill names, ranks, menu headers, Launch Scene ON/OFF, Control Type A/B): English is wider than 2-3 kanji at any length; Macross 30 shipped the same rank/skill strings.
- Debug strings (Demo 1-3, Nagata test, Win condition 1-3, Special score 1-3, Somewhere in space, Launch scene (space/sky), Melee test, Egami test) and Lua engine errors (Macross 30 text): not seen in normal play.
- AI profile names (Grunt Shot0 Melee0, Veteran Soldier, Sharpshooter, Melee Master, Iron Wall, Flawless): Macross 30 text, internal.
- E_06a1668 / E_06a1768 "Choose/Shows the player's machine." 3-12 units over: Macross 30 text, kept for consistency.
