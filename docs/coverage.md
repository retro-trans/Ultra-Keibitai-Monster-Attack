# Coverage, build 0.8.0

Target language: English. ROM SHA-1 `c7a1ed76a4b9233694f3d63f9bd5353a3ae6b39f`, the same as 0.1.3, so every check named below for 0.1.3 holds for 0.8.0.

## Translation
| Source | Done | Kept in Japanese |
| --- | --- | --- |
| Script (dialogue, narration, choices, 30 stages, ending) | 3446 / 3446 | 0 |
| Battle quotes | 457 / 457 | 0 |
| Interface, database, weapons, terrain, objectives, credits | 1035 / 1035 | 0 |
| Pictures with text | 47 redrawn, 713 looked at | see below |

The game has no video. Left as they are: the Rocket Company logo, letters painted on vehicles and a sample-text record
(`194EB8`) that the game never shows.

## Review
| Stage | Rows read | Result |
| --- | --- | --- |
| Accuracy, against the Japanese in scene order | 4938 | fixes in `work/review_log.txt` |
| Editorial | with the accuracy read | fixes in `work/review_log.txt` |
| Final proofreading, English only | 4938, plus `tools/proof.py` | rows 2732 and 3349 fixed |

Accuracy and editorial were one read, not two. The interface strings and quotes were proofread in that same read.

## Playtest
The playtest reports and screenshots named here stay on the project's own machine.

Build 0.8.0: stage 17 was cleared again from power-on, with lowered enemy HP, up to the stage map after it. A save written by the Japanese
ROM loaded in the English one.

Second playtest: stages 18, 10 and 2 were cleared on build 0.1.1, one stage was lost on purpose, and 4 defects were fixed in 0.1.2. All
43 monster and 18 craft entries of the database were viewed. See `work/playtests/ultra-keibitai-20261231b/report.md`.

First playtest. Build 0.1.1: stages 1, 9 and 17 were cleared from a fresh boot, one stage was lost on purpose, and 15 defects were fixed. See
`work/playtests/ultra-keibitai-20261231/report.md`. The whole-script and second-emulator rows below were done on build 0.1.0 and not
repeated: 0.1.1 changes a few texts, label positions and five menu words.

| Checked in the game | How |
| --- | --- |
| Boot, opening, title, new game, stage 1 story, map | played from a fresh boot |
| Every script part of all 30 stages and the ending | started directly and played through, `3120 of 3393` lines drawn on screen |
| "Yes" and "No" to the JSDF questions | both answers, all stages (a few follow-up lines need a battle event) |
| Battle, defeat, MISSION END | played; FAILED and CLEAR banners were forced |
| Status, upgrade, database, system, save, stage select | opened by hand, pictures in `work/ui` |
| Save, reset, load | worked |
| Font preview against the game | more than 200 dialogue pages in 5 scenes are pixel-identical |
| Second emulator (Mednafen 1.27.1) | boot and opening only |
| Font simulation against the game (0.1.3) | 2984 of 3260 different script pages were drawn, and all of them equal the simulation pixel for pixel; so do all 228 strings on 20 War Room screens. The other 276 pages were not drawn in this run |

## Not checked
- Build 0.1.3 changed the font spacing, titles, banners and battle buttons. Only stage 17 was won by playing after that.
- No complete playthrough. 24 of the 30 stages were never won by playing. Later stages were started directly with test data.
- 273 script lines not drawn in the replays (`tools/coverage.py -v` lists them) passed the build checks only. Most need a certain battle
  event, unit or earlier answer.
- The 457 battle quotes were never seen on screen. The game loads them at the start of a battle, but none of the normal, kill and
  defeat battles tried showed one, and no code that reads them was found. They look unused.
- Stage parts 29.10 and 30.19 cannot be started on their own. The Japanese ROM fails the same way.
- Not run on a real GBA.

## Uncertain
- Staff names in the credits: the readings are guesses, because no source with the names in English was found.
- Spellings not confirmed on the wiki: Magma Riser, MAT Gyro, Pellucidar, Mars 133, Yametaranse, Barricane, Seamons, Iyros,
  Dimode, Lighton.
- Pigmon's speech through the translator is plain English.

## Deliberate choices
- Unit names drop the captain's rank ("Kato"), because the rank does not fit the map panel.
- The labels for "minor enemy" and "second one" after speaker names in battle quotes are dropped.
- One defeat condition (`0598A8`) is cut off in the Japanese ROM. It was completed as "Science Patrol & Ultra Guard fall".
- Money is shown in millions of yen (¥100M).
