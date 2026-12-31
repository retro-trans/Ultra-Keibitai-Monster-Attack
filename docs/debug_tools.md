# Tools

Run with `py -3.11` from the project folder. Python packages: Pillow, Keystone, Capstone, NumPy, fontTools.
The Japanese ROM must be in `work/source/` (SHA-1 `eb446db23bfc128211e6cd6efd0cd8e2b90d41ae`).

## Build
| Step | Command |
| --- | --- |
| Extract the Japanese text | `tools/extract.py` |
| Write the English as text files to edit (fresh clone) | `tools/strip_jp.py unpack` |
| Turn the working text into commit-safe JSON | `tools/strip_jp.py` |
| Build and check the ROM | `tools/build.py [VERSION]` (default: the current version; refreshes the JSON first) |
| Make the patch and test it on the original | `tools/mkpatch.py make SOURCE ENGLISH PATCH.bps` |
| Apply the patch | `tools/mkpatch.py apply SOURCE PATCH.bps OUT.gba` |
| Write the glossary | `tools/glossary.py` |
| Unchanged-rebuild test | `tools/baseline.py` |

`build.py` stops on: a changed source line, a missing translation, a line that is too wide or too long, a missing
glyph, a write outside the known areas, or a line that reads back differently.

## Text
| Task | Command |
| --- | --- |
| Source and translation side by side | `tools/review.py FIRST LAST` |
| Change lines and log the change | `tools/fixrows.py accuracy|editorial|proof < edits` |
| Mechanical proofreading | `tools/proof.py [words]` |
| Preview a message at game size | `tools/preview.py text "Hayata: ..." OUT.png` |
| Check every glyph in the ROM against the font file | `tools/fontsim.py glyphs` |
| Check every scene's text against a simulation from the font file | `tools/fontsim.py script WORKER WORKERS SECONDS` side by side, then `again`, then `report` |
| Check the War Room screens the same way | `tools/fontsim.py screens [NAME...]` (pairs in `work/ui/fontsim`) |
| Compare the preview with the game, pixel by pixel | `tools/preview.py compare 10.5,23.12 OUT.png` |

## Game
All of these use the project's own windowless GBA core (`tools/gbacore`, no sound). It is Windows only. Compile it once with MinGW:

```sh
gcc -O2 -shared -o tools/gbacore/gba.dll tools/gbacore/gba.c -lm
```

| Task | Command |
| --- | --- |
| Start any stage | `tools/warp.py STAGE PRESSES OUT.png` |
| Play one stage part | `tools/part.py STAGE PART PRESSES OUT.png` |
| Show given script rows in the game | `tools/showrow.py ID...` (needs the playall logs) |
| Press keys from a saved state | `tools/keys.py map1 "B B LEFT A" OUT.png` |
| Play the whole script, log the lines drawn | `tools/playall.py WORKER WORKERS 9000 560 [right]`, then `tools/coverage.py` |
| Find text drawn over other text | `tools/overlap.py STATE "KEYS"` |
| Labelled menu captures and coordinates | `tools/uishots.py` (writes `work/ui`) |
| Save and load test | `tools/loadtest.py` |
| Mission result banners | `tools/banner.py 0|1|2` |

Saved states are in `work/states`. They hold game data, so they are not in the repository and the tools that start from one need you to
make your own: `title_menu`, `map1` (stage 1, first turn), `war_room` (all units, large budget; made
by editing memory, for menu checks only), `last_hit` (next attack wins).

## Playtests
Runs are in `work/playtests/RUN` (`states`, `frames`, `route.log`, `screenshots`).
| Task | Command |
| --- | --- |
| Play on from a saved state and keep a new one | `tools/session.py RUN STATE NEWSTATE "KEYS"` (keys and cheats: top of the file) |
| Put viewed frames in the gallery | `tools/session.py RUN add NEWSTATE "Stage" "NN=label#note"` |
| Play several lines at the same time | `sh tools/pt.sh RUN`, one `STATE NEWSTATE KEYS` per line |
| Repeat logged routes on the newest build | `tools/replay.py RUN PREFIX START ROUTE...` |
| Capture every monster, craft and Science Patrol crew entry | `tools/dbshots.py STATE OUTDIR` (War Room state; unlocks all entries in memory) |
| Look at chosen frames side by side | `tools/frames.py RUN NAME[:FROM-TO]...` (writes `x1.png`) |

Battles use random numbers, so a repeated route can go another way after a build change. Check the unit list it prints.
`PT_LOG=RUN2` lets `replay.py` read the routes of another run. `PT_ROM` plays another ROM; its name must contain `v0.0.0)`.

## Useful addresses
| What | Where |
| --- | --- |
| Stage number | byte `0x0202EFED` |
| Budget | `0x0202EFE0` |
| Roster | `0x0202F000`, 0x14 bytes each |
| Units in battle | `0x0202F390`, 0x24 bytes each: id, +4 HP, +8 EN |
| Map objects | `0x02034030`, 0x4C bytes each: +5 x and +9 y in pixels, +0x0E unit number |
| Map tiles in use | pointer at `0x02033FB4`, one byte per tile: object number, 0xFF empty |
| Map cursor | `0x020338D9`, `0x020338DD` in pixels |
| Script interpreter | `0x020355B0` |
| Typewriter slots | `0x02031650` (active), `0x020317E8` (dimmed copy): +4 text, +0x0C delay, +0x38 colour |
| Database entries seen, then completed | bits from `0x02030464` and `0x02030470` |
| Mission result | `0x02035630`: 0 end, 1 failed, 2 clear |
