# Graphics text survey (phase 1)

Every Japanese element in the game: it is all graphics (`text.md`). Block = file offset of the LZSS block. The Japanese
here is a first read from the renders; `script/` holds the checked transcription. State = the warp number (`engine.md`).
Proof: seen = in an emulator shot. `tools/debug/scenes.tsv` names the warp scenes that show each row; their proof shots
land in `work/states/<scene>.png`.

How complete: the graphics blocks among the 227 were viewed (as maps, 2bpp or 4bpp sheets), the raw sprite banks
`$C3-$CA` too, and every loading state was visited. The other blocks are arena layouts and block tables. Unmapped gaps
(`$CC:7FAF`-`$CD:0000`, `$CD:7B3A`-`$CE:070C`, `$CE:7E64`-`$CF:1A48`, `$CF:7B5D`-`$CF:CCBB`) look like sound data and the
boot logo: all render as noise in 2bpp and 4bpp (guess: none was traced).

## Pages (BG3, 2bpp sheet + map)

| Id | Screen | State | Sheet | Map | Japanese | Proof |
|---|---|---|---|---|---|---|
| P1 | Title menu, copyright | $01 | 03F54A | 09EA12 | 〔物語〕〔パスワード〕〔バトル〕 ©1994 BPS | seen |
| P2 | Title, wrong controller warnings | $01 | 03F54A | 09EA12 | マウス、スコープなどをはずしてね! / マルチタップは2Pがわに! | seen |
| P3 | Attract, 8 rule pages | $0B | 0C0C0D | 0C1B47 | ドッチー開催 やりたいの集まれ! バンプス島で やるよ! / ドッチー・ルール / ボールをぶつけろ / ダメージが たまったら まけちゃうよ! / 4人でサバイバル! ボール投げたり ジャンプをしたり / おそいボールは ひろえるぞ! / さあ! みんなで ボールを ぶつけあえ! / メンバーの しょうかいだ! | seen |
| P4 | Character profiles, 8 characters | $1B | 0B614D | 0B72F4 | クック (rooster), バンジー (kangaroo), コンタ (fox), モギィ (mole), ルーサー (monkey), カケル (tiger), キョウコ (frog, from テトリス・バトル・外伝), ベイブ (bear): 3-5 lines each | seen |
| P5 | Battle setup | $1D | 0B8BB6 | 0B8FCC | 何人でやるかい? 1 2 3 4 / 何本せんしゅ? 1 2 3 4 5 | seen |
| P6 | Continue answers | $11 | 0BE21B | 0BE422 | はい / いいえ | seen |
| P7 | Stage clear | $25 | 08ED4B | 0BFB31 | ステージ1-6クリアー + 11 cheer lines (やったぜ! 勝っちゃいましたね! つぎもがんばるぞ! 負けないぞ! めざせパーフェクト! わりとカンタンだったな! ヤリー! ブラボー! さあ、勝ちまくるぞ! クックドゥール! はやくニンゲンにもどりたい!). クックドゥール! is only for クック, はやくニンゲン... only for キョウコ | seen |
| P8 | Special ending, secret command | $25 | 08ED4B | 016EE3 | おめでとう! がんばったきみにとくべつなコマンドをおしえちゃおう / コントローラ1の LとRをおしながら でんげんをいれてみよう / タイトルのはいけいが あかくなったらOKだ! / あらたなるドッチーの はじまりだ! | seen |
| P9 | Special ending, true champion | $25 | 08ED4B | 017238 | おめでとう! きみこそしんのドッチャーだ! | seen |
| P10 | Credits, 4 pages, おしまい in big letters | $27 | 05EA15 | 0BF455 | staff roles and names in half-width kana, NaOH, KOGITA, BPSスタッフ... | seen |
| P11 | Story prologue, 3 pages | $2E | 0D5CA8 | 0C7789 | バンプス島では年に1回、島をあげてのおまつりがひらかれます... では、プレイヤーをえらんでください。 | seen |

`08FD3A` + `08FEC9` (PLAYER 1-4, COM on the win screen) are English already.

## BG art with text (4bpp)

| Id | Screen | State | Tiles | Map | Japanese | Proof |
|---|---|---|---|---|---|---|
| B1 | Title logo | $01 | 0FCCBB (+ sprites 015FE9) | 05E4EC | 爆投ドッチャーズ バンプス島は大さわぎ | seen |
| B2 | Logo wallpaper behind continue and game over | $11, $33 | 04F507 | 015E0C, 015C2A | the same logo, dim | seen |
| B3 | Star table heading | $21 | 0BB2B4 | 0BBA47 | 星取表 (vertical) | seen |
| B4 | Password heading | $1F | 0B9760 | 0BAE8C | パスワード | seen |
| B5 | Podium banner | $35 | 024A5B, 025EAA | 016C3F, 04E080 | 優勝 | seen |
| B6 | Battle, status bar: plate over the portrait of a player who is out | $0D | 0F201C (2bpp, tiles $8E-$95) | words at `$CF:1A28` | アウト | seen |

## Sprite text (4bpp sheet, metasprites)

| Id | Screen | State | Tiles | Japanese | Proof |
|---|---|---|---|---|---|
| S1 | Attract island name | $0B | 0C0000 | バンプス島 | seen |
| S2 | Stage map | $19, $17 | 0B0000 | ステージをえらんでね! / ここでバトルぞ! / サバンナ ファーム コールド デザート コースト スペース | seen |
| S3 | Character select and star table: names, prompt | $17, $21 | 0C1FF6 | クック コンタ モギィ バンジー ベイブ ルーサー カケル キョウコ / どのキャラクターにしますか? / リーチ, blinking over the portrait of a player one win from winning (metasprite $406, tiles $E8-$159, records at `$CF:7DDF`; taken for leftovers until phase 8, warp `stars_full`) | seen |
| S4 | Battle setup, multitap warning | $1D | 0B7A27 | マルチタップがつながってません。 / コントローラーがつながってません。 | seen |
| S5 | Password messages | $1F | 0B9169 | パスワードをいれてね! / パスワードがちがいます! / メモってね! | seen |
| S6 | Continue box | $11 | 0BD0AE | ゲームをつづけますか? (CREDITS is English) | seen |
| S7 | Draw | $23 | 0BE544 | ひきわけ | seen |
| S8 | Match won | $2C | 026E71 | 勝ち | seen |
| S9 | Game over | $33 | 04EB73 | おわり | seen |
| S10 | Podium flag, 4 wave frames | $35 | 04E2AA | BPS (the company's logo, dark on blue): English already | seen |

27 rows. Metasprite of each label: `script/labels.json`. The label sheets' other tiles were viewed in phase 4: art.
Phase 8 checked the survey from the other side, by metasprite (`engine.md` §Sprites): only リーチ had been missed.
Phase 9's playtest found B6: it sits in the status bar's font, which phase 1 took for all English, and the win cheat ends
a round before anyone is out. The rest of that sheet and of a battle's VRAM was then viewed tile by tile: English or art.

Phase 6: every row is drawn in English by the build (`tools/draw.py`; the BG art in `draw.REDRAWN`). Kept Japanese under
D5, since no official English logo exists (web search 2026-12-22): the lettering 爆投ドッチャーズ on the title (B1; its
ribbon is English, "Bumps Island Uproar!") and the whole dim wallpaper B2.
