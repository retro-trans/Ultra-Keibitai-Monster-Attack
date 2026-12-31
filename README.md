# Ultra Keibitai: Monster Attack — translation project

An English translation of **Ultra Keibitai: Monster Attack** (Game Boy Advance, Rocket Company, 2004), and the tools it is built with.
It supports the Japanese cartridge, **BUTJ**. In this strategy game you lead the Science Patrol, the Ultra Guard and MAT through 30 stages
of monster attacks.

## Contribute

The whole script is translated, but no human has proofread it yet, and only 6 of the 30 stages have been won in English.
To help with proofreading, playtesting or bug reports, on this project or the next one, please join the Discord:

**[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

The parts that most need a player are listed under [Status](#status).

## Play it

The latest release is **[v0.8.0](https://github.com/retro-trans/Ultra-Keibitai-Monster-Attack/releases/tag/v0.8.0)**, the first public version. It covers:

- All story text: 3,446 lines of dialogue, narration, choices and the ending.
- 1,035 interface strings: menus, units, weapons, terrain, objectives, the database and the credits, plus 457 battle quotes.
- 47 pictures with text: title logo, stage titles, buttons, tabs and mission banners.
- A proportional English font.

### Apply

The easiest way is [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest). Open **Automatic**, refresh the
catalog, select your Japanese `.gba` file, choose **Latest** and click **Patch**. Or patch it yourself:

| Platform | Edition | Required input | Patch |
| --- | --- | --- | --- |
| Game Boy Advance | Japan (BUTJ) | Japanese cartridge dump, `.gba` | `Ultra-Keibitai-Monster-Attack-English-v0.8.0.xdelta` |

Your Japanese `.gba` must match these values. The patch refuses a file that does not match.

| | |
| --- | --- |
| Size | 8,388,608 bytes |
| CRC32 | `C03785C7` |
| SHA-1 | `eb446db23bfc128211e6cd6efd0cd8e2b90d41ae` |
| MD5 | `d4d5b7d5370be6cd8c695ec5483f676e` |
| SHA-256 | `0e291011ac3b60d2f8ccd2798a1a71e31f468fa3d45133a9a6c8b1f87662a228` |

Use Delta Patcher, or xdelta3 on the command line:

    xdelta3 -d -s "Ultra Keibitai - Monster Attack (Japan).gba" Ultra-Keibitai-Monster-Attack-English-v0.8.0.xdelta "Ultra Keibitai - Monster Attack (English v0.8.0).gba"

The result must have the SHA-256 `db36475dbfc2ab001c427be829430222e03c59528cd708fd556a41262600a685`.

**Start the English game from power-on.** Emulator save states from the Japanese game or an older build keep old data in memory. Normal
cartridge saves carry over: a save made by the Japanese game loaded in the English one in our emulator. Back up your save first.

## Check the translation

With your ROM in place and the first two commands [below](#translate-it) done, this prints the Japanese beside our English:

```sh
python tools/review.py 0 100      # script lines 0 to 100, of 3,446
```

Our English is stored by position in the ROM, with a fingerprint of the original line. The Japanese script is not in this repository.

## Translate it

Fork it to fix the English, or to take the game into another language. Put your ROM in `work/source/` as
`Ultra Keibitai - Monster Attack (Japan).gba`, then:

```sh
python tools/extract.py              # pull the Japanese text out of your ROM
python tools/strip_jp.py unpack      # write the English as text files to edit
#   edit work/translation/en/b01.txt (story), strings.txt (interface) and quotes.txt
python tools/build.py                # check every line and build the ROM in work/output
```

Each line is `NUMBER|text`. Leave the number alone, and keep codes such as `%sR0`, `%dR0` and `C2` in interface strings. Line breaks in dialogue are
made for you. The build stops if a line is too wide, a code is missing or a letter is not in the font. For letters beyond English, add them to
the list in `tools/font.py`.

Without changes, version 0.8.0 builds to the SHA-1 `c7a1ed76a4b9233694f3d63f9bd5353a3ae6b39f`. To make a patch:

```sh
python tools/mkpatch.py make "work/source/Ultra Keibitai - Monster Attack (Japan).gba" "work/output/Ultra Keibitai - Monster Attack (English v0.8.0).gba" my-patch.bps
```

## What is here

| Path | Contents |
| --- | --- |
| [docs/debug_tools.md](docs/debug_tools.md) | every tool, and useful memory addresses |
| [docs/technical.md](docs/technical.md) | how the text, font and pictures work, and the size limits |
| [docs/coverage.md](docs/coverage.md) | what is translated, what was tested, and what is uncertain |
| [tools/](tools) | extraction, build, checking, patch and playtest tools |
| [work/translation/en/](work/translation/en) | the English translation |
| [work/glossary/](work/glossary) | names and terms |
| [work/ui/](work/ui) | labelled screenshots and coordinates of the interface |
| [work/review_log.txt](work/review_log.txt) | lines changed in review, before and after |
| [BASE_RULES.md](BASE_RULES.md) | general rules for a project like this |
| [CHANGELOG.md](CHANGELOG.md) | every version and what changed |
| [LICENSE.md](LICENSE.md) | what you may do with the tools and the translation |

## Using these tools

You need Python 3.11:

```sh
pip install pillow keystone-engine capstone numpy fonttools
```

The tools never change your ROM. The English copy goes to `work/output/`.

The test tools run the game in a small windowless emulator that comes as C source and works on Windows only. You do not need it to build
the ROM. [docs/debug_tools.md](docs/debug_tools.md#game) shows how to compile it.

## Do not sell this

This translation is free. Do not sell it, and do not sell anything made with it: no pre-patched ROMs, no reproduction cartridges, no
loaded consoles, no paywalled downloads.

You are welcome to fork it, fix it, or translate it into another language, for noncommercial use and with credit. The tools are under
[PolyForm Noncommercial 1.0.0](LICENSE-TOOLS.md). The English text, docs and patches are under [CC BY-NC 4.0](LICENSE-TEXT.txt).
[LICENSE.md](LICENSE.md) says what each one covers.

It is an unofficial fan translation of a game owned by others, including Tsuburaya Productions and Rocket Company. This repository has no
ROM and no Japanese script. You need your own copy of the game.

## Credits

| Role | |
| --- | --- |
| Project lead | pow |

Translation, tools and reverse engineering were done with Claude (Anthropic), directed by pow. The translation is machine-produced
and then edited by machine passes.

Fonts, both under the SIL Open Font License 1.1: [Fusion Pixel Font](https://github.com/TakWolf/fusion-pixel-font) by TakWolf
([license](tools/font/fusion10/OFL.txt)) for the text, and [Barlow](https://github.com/jpt/barlow) by Jeremy Tribby
([license](tools/font/barlow/OFL.txt)) for the title logo.

Names follow the [Ultraman Wiki](https://ultra.fandom.com/wiki/Ultraman_Wiki) where it has them.

## Status

| | |
| --- | --- |
| Translation | 3,446 of 3,446 script lines, 1,035 interface strings, 457 battle quotes, 47 pictures |
| Human proofreading | not started. The text has had two machine reads: one for accuracy and style, one for proofreading |
| Playtesting | 6 of 30 stages won, in the project's own emulator |

**Won in English:** stage 17 on v0.8.0, and stages 1, 2, 9, 10 and 18 on earlier builds, with cheats such as lowered enemy HP. Losing, saving
and loading also worked.

**Checked by a tool:** 2,984 of 3,260 pages of story text were drawn in the running game, and every one matched the font exactly.

**Not checked yet:** winning the other 24 stages, 276 pages of story text that never came up, and anything on a real Game Boy Advance. The
second emulator we tried, Mednafen, has only shown the opening.

**Uncertain:** staff names in the credits are our best reading, and a few names could not be confirmed. [docs/coverage.md](docs/coverage.md#uncertain)
lists them.

[CHANGELOG.md](CHANGELOG.md) lists every version.
