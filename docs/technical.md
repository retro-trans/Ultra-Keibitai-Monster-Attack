# How the patch works

- **ROM:** 8 MB, code BUTJ, FLASH512 save. Size, header and save type are unchanged.
- **Text:** each original string is replaced by a 3-byte escape (`08 lo hi`) and padding. The number points into a table in the
  empty end of the ROM (from `0x5BA080`). Strings reached by pointers are simply re-pointed.
- **Font:** Fusion Pixel 10 px (SIL OFL 1.1), converted pixel for pixel, with its own advance widths, to the game's 12-row format. The new drawing code
  sits in the space of the old glyph routines (`0x8005388-0x8006183`). `tools/engine.py` lists every changed address.
- **Pictures:** 47 images are re-packed at `0x680000` and the archive's offset table points there. Lettering: Fusion Pixel
  10 px, doubled for stage titles and mission banners. Only the title logo (and an unused early logo) is drawn from Barlow Semi
  Condensed (SIL OFL 1.1). The three-letter battle icons, "MISS!" and the outlined HP digits are small artwork, not font text.
- **Battle buttons:** four writes at `0x8036E5E-0x8036E70` are blanked, so the icons on the buttons are not drawn.
- **Two-page messages:** 106 messages use the game's own "wait" and "clear" codes. The dimmed copy of such a message starts
  at its last page.

## Limits
| Text | Limit |
| --- | --- |
| Dialogue | 184 px, 2 lines per page, 46 bytes per line |
| Narration | 204 px, 62 bytes |
| Name in the map unit panel | about 72 px |
| Interface string | 63 bytes; inserted names 31 bytes |

## Real hardware
Not tested on a real GBA. The patch uses only normal ROM reads and the game's own memory buffers, and stays inside the
original 8 MB. The one thing to watch is speed: the new text drawing runs from ROM like the old one, and no slowdown was
seen, but the project's test core is not cycle-exact.
