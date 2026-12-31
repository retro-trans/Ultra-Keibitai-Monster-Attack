# Changelog

## 0.8.0 (2026-12-31)
First public release. The game is the same as 0.1.3, byte for byte. Only the version number changed.

## 0.1.3 (2026-12-31)
All text now uses the Fusion Pixel font exactly as designed.

- Word spaces and the "…" have the font's own width. Before, spaces were 2 px narrower and the "…" was drawn by hand. 49 more long
  messages continue on a second page because of this.
- The symbols → ± ★ ♪ no longer come from the original Japanese font.
- Stage titles and the MISSION CLEAR / FAILED / END banners are in Fusion Pixel at double size. Stage titles have a black outline.
- Battle buttons show the full words in Fusion Pixel. The small icons on Attack, Counter, Evade and Defend are gone to make room; the same
  icons still show in the panels above and below. The Demo button is 6 px wider.
- Two enemy turn messages are shorter ("targets", "heads to") so the longest names fit.
- New check `tools/fontsim.py`: draws text from the font file and compares it with the running game, pixel by pixel.

## 0.1.2 (2026-12-31)
Fixes from a second playtest of three more stages.

- Monster database: long titles and origins no longer run over the picture, and no letters stay behind on later entries.
- Page counters are evenly spaced ("1 / 3").
- The objective "Shoot down the spacecraft" now fits maps with one ship and maps with several.
- `build.py` stops when a database title or origin is too wide.

## 0.1.1 (2026-12-31)
Fixes from a playtest of three stages.

- Text: Earth is a planet in the opening; "End your turn?"; Ultraman and Ultraseven are "he"; the map menu says "Call Out" like
  the captain does; Fly, Merge and Split replace labels that were too wide.
- "No. 1" is no longer split over two lines.
- Map menu words no longer move when the cursor passes them.
- Opening credits: a long name no longer runs off the screen, and no letters stay behind between pages.
- Labels no longer touch their boxes on the War Room, status, database and battle screens.
- `build.py` now refreshes the `*.en.json` files itself.

## 0.1.0 (2026-12-31)
First English build.

- All 3446 script rows, 457 battle quotes and 1035 interface strings are in English.
- 47 pictures with text redrawn (title logo, stage titles, buttons, tabs, banners).
- New proportional font for dialogue, menus and numbers.
- Messages that need more than two lines continue on a second page.
- Text is stored in the empty end of the ROM, so nothing was cut to fit.
- Fixed while testing: number panels drew digits in the wrong place after a label with an odd number of letters;
  a two-page message left old text in its box when the next person spoke.
