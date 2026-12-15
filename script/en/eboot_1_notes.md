# eboot_1 - translator notes

337 strings, all translated (no Havok text in this half). Checker: 0 errors; 94 width warnings for these keys
(all single-line labels/titles, see the end). Long descriptions were wrapped at the widest Japanese line, with even line lengths.

## Doubts (key - Japanese - English - why)
E_069cb60 - 一条　輝 - Hikaru - only 12 bytes; "Hikaru Ichijo" is 13. Other name entries are full names.
E_068dc38 - 柿崎 - Kaki - debug name, 6 bytes; "Kakizaki" does not fit. Not seen in normal play.
E_068ddf8 - 石田純一 - J. Ishida - debug name, 12 bytes.
E_068e3a0 - 文化 - Bunka - debug word, 6 bytes; "Culture" is 7. Romanised like the hiragana entry after it.
E_068e360 - わに - Gator - debug word (crocodile), 6 bytes.
E_068d578 - 日本語では地図といいます - In Japanese it's called chizu - developer joke for the "Map" menu.
E_0697d00-E_0697d80 - ヤマシロ・イツキ / アキミズ・ユウ / クレア・スタンフォード / ピノン・コレット / キャシー - Itsuki Yamashiro / Yu Akimizu / Claire Stanford / Pinon Collette / Cathy - unknown characters (no Macross 30 English); spellings guessed. Cathy could be Kathy.
E_0697de0 - 総攻撃 - Onslaught - 9 bytes; "All-Out Attack" does not fit. Probably a BGM title.
E_0697df0 - 運命の矢 - Fate's Arrow - 12 bytes; probably a BGM title.
E_0697e20 etc. - 作品 / 歌 / 作詞 / 作曲 - From: / Vocals: / Lyrics: / Music: - "From:" reads better than "Work:".
E_0698070/0698110 - ゼントラディアン大要塞（前編/後編） - Zentraedi Fortress (Part 1/2) - TV BGM; our Zentraedi spelling.
E_06983c0 - 突撃ラブハート（歌） - Totsugeki Love Heart (Vocal) - Macross 30 used romaji; plain version also "Totsugeki Love Heart" (M30 had "Love Heart").
E_0698e08 - 星間飛行（歌） - Seikan Hikou (Vocal) - Macross 30 romaji kept (official English would be "Interstellar Flight").
E_06995b8 - 性間飛行（ボビースキル用） - Seikan Hikou (Bobby Skill) - Japanese is a pun (星 "star" -> 性 "sex") for Bobby; pun lost, same romaji.
E_0699680 etc. - 放課後オーバーフロウ - Houkago Overflow - romaji title as commonly used.
E_0699510 - ２億年前のように静かだね - Quiet as 200 Million Years Ago - no settled official English title.
E_0698630/0698678 - 射手座☆午後九時Don't be late - Sagittarius☆9pm Don't be late - ☆ kept.
E_06985f8 etc. - 銀河の妖精 - Galactic Fairy - Sheryl's nickname.
E_0699388 - イミュレーター - Emulator - Ishtar's skill.
E_0698e40 - リメンバー・クァドラン - Remember Queadluun - game-original track; クァドラン = Queadluun.
E_0698bb0 etc. - ミッション続行（…） - Continue (…) - BGM for the continue screen; "Mission Continue" was too wide.
E_0697f88 etc. - 歌武装 / 歌ＳＰＡ - Song Wpn / Song SPA - "Song Weapon" was too wide for some.
E_0699720 etc. - ＶＦ－１Ａ　一条機 / マックス機 / 柿崎機 / フォッカー機 - VF-1A Ichijo / Max / Kakizaki / Focker - kept the Japanese pattern (surname, Max by nickname). "VF-1A Hikaru" etc. is the alternative.
E_0699768 etc. - ●VF-1A バルキリー 一条機 - ●VF-1A Valkyrie (Ichijo) - same.
E_0699928 etc. - メイン武装 / 特殊武装１ - Main: / Special 1: - shortened from "Main weapon" / "Special weapon 1" so each item fits one line.
E_06998e0 - スカル小隊全弾発射 - Skull Barrage - SPA name; "Skull Squadron Barrage" too wide.
E_069a4a8 - 反応弾全発射 - Reaction Salvo - SPA name.
E_069ab58 - 手榴弾乱れ投げ - Grenade Rain - SPA name.
E_069b1c0 - 愛の全弾発射 - Barrage of Love - SPA name.
E_0699df8 - 突撃 - Rush - SPA name (charge).
E_069a6d8 - 近接戦闘用自己誘導小型ミサイル / 多弾頭大型ミサイル - Short-range homing mini-missiles / Short-range multi-warhead missiles - shortened.
E_069a910 - 背荷式中射程流体プラズマ・キャノン - Back-mounted fluid plasma cannon - "mid-range" dropped for width.
E_069acc0 etc. - 近接小型高機動ミサイル - Short-range agile mini-missiles.
E_069c758 - 連装誘導対艦重ビーム砲 - Guided Anti-Ship Beam Battery - shortened.
E_069c840 - 近接防御用マイクロミサイルファランクス - Defensive Micro-Missile Phalanx.
E_069cd00 - 地球統合戦争 - Unification War - official is "U.N. Wars"; change if the glossary prefers.
E_069cfc0 - マクシミリアン・ジーナス（ゼントラ） - Maximilian Jenius (Zentran) - giant-size Max.
E_069e3c8/E_069ec38 - VF-1A(HK) - VF-1A(HK) - kept as is; HK probably = Hikaru's colors.
E_069e240 etc. - 敵エース機短時間撃破 etc. - Fast kill: ace / Fast flagship kill / Fast kill: all / Fast kill: VF-1A(HK) - bonus objectives, short for width.
E_069e558/E_069e700/E_069e9d8/E_069eb20 - ララバイ / ラヴ・モーメント / ガドラス / デブラン デカルチャー - Lullaby / Love Moment / Gadoras / Debran Deculture - mission names (they sit where names go). Gadoras unknown, romanised. The last is Zentran words kept as a title ("Debran" as in the voice-line notes; "Deculture" not "Unthinkable" because it is a title) - user may prefer otherwise.
E_069e6f0 - 戦艦内 - Warship - area label, 9 bytes.
E_069e578 - briefing - Meltrandi forces, enemies of the Zentraedi - 敵対する read as "hostile to".
E_069e9f8 - メルトランディ軍とは違う、マイクローンサイズの物体 - "Not the Meltrandi: ... Micron-sized beings" - Zentraedi-side briefing.
E_069e280 - フォッカー少佐 / 柿崎少尉 - Major Focker / 2nd Lt Kakizaki.
E_069e730 - 一条中尉 - 1st Lt Ichijo.

## Width warnings left (94, all single-line)
Short Japanese labels (2-4 characters) that no English word fits: debug names/foods (E_068d4c8-E_068e3b8), ???, Space,
Engage, Rush, Macross, Warship, Gadoras; Macross 30 strings reused as-is (UN Forces, New UNF, Varauta Army, Poachers,
Extra Equip, Melee Combo, No Transform, Full Barrage, Barrage (Morph), Mega Shot, Air Combat Pod, Ghost Rampage, Big Sword,
Bowels of War, Roar of Giants, Power to Reject, Seikan Hikou, Totsugeki Love Heart, Sara (Skill: Song of Ruin)); song titles
(Do You Remember Love?, My Boyfriend Is a Pilot, Quiet as 200 Million Years Ago, Northern Cross, Nyan-Nyan Shop, Sharon...);
names (Misa Hayase, Hayao Kakizaki, Itsuki Yamashiro, Miyuki Shirakawa, Yui Hoshimura, Lynn Minmay (Do You Remember Love?),
Flawless Nameless Pilot (ALL 99)); SPA names Melee+Barrage, Reaction Salvo, Barrage of Love. Need an in-game look.
