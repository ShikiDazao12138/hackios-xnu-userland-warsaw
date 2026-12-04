#!/usr/bin/env python3
"""Let the resting Dynamic Island mask apply to the REDMI K90 Ultra (warsaw) panel.

MiniFramebufferIsland.h builds the black pill only for a display that is exactly
FB_ISLAND_DISPLAY_WIDTH x FB_ISLAND_DISPLAY_HEIGHT (1206 x 2622, the REDMI K90's panel):

    if (W != FB_ISLAND_DISPLAY_WIDTH || H != FB_ISLAND_DISPLAY_HEIGHT) return false;

warsaw's panel is 1280 x 2772, so the check fails and no island mask is drawn at all.

The pill's pixel geometry does not depend on the display size: iOS is a 3x display here,
so SpringBoard's 125.333 x 36.667 pt sensor region is 376 x 110 pixels with its top edge
14 pt = 42 pixels below the top, and fb_island_shape_for_display() centres it with
x = (W - FB_ISLAND_WIDTH) / 2. Only the two reference dimensions need to change.

usage: apply-island-warsaw.py <kernel tree>
"""
import sys
from pathlib import Path

tree = Path(sys.argv[1])
target = tree / "xnu/files/iokit/Kernel/MiniFramebufferIsland.h"
text = target.read_text(encoding="utf-8")

OLD = (
    "#define FB_ISLAND_DISPLAY_WIDTH         1206u   /* ArtworkDeviceSubType 2622, 3 pixels a point */\n"
    "#define FB_ISLAND_DISPLAY_HEIGHT        2622u\n"
)
NEW = (
    "#define FB_ISLAND_DISPLAY_WIDTH         1280u   /* REDMI K90 Ultra (warsaw) panel, 3 pixels a point */\n"
    "#define FB_ISLAND_DISPLAY_HEIGHT        2772u\n"
)

if OLD not in text:
    sys.exit("island-warsaw: display defines not found (already patched, or upstream changed)")

text = text.replace(OLD, NEW, 1)
target.write_text(text, encoding="utf-8")

after = target.read_text(encoding="utf-8")
assert "1280u" in after and "2772u" in after
print("island-warsaw: island mask now builds for a 1280x2772 display")
