#!/usr/bin/env python3
"""Allow the DPU QSEED3 scaler to upscale, so a smaller canvas can be rendered and stretched
to a larger panel in hardware (REDMI K100/warsaw: 1206x2622 canvas -> 1280x2772 panel).

Ported from hackios-NextGen/hackios-xnu-kernel commit d26fb16 ("DPU ???????"),
which only touched xnu/files/iokit/Kernel/MiniFramebufferDpuScale.inc:

  1. dpu_scale_plan() rejected any upscaling (src < dst). Allow up to 2x.
  2. On an upscale the half-step phase start can go negative; clamp it to 0, as Linux's
     _dpu_plane_setup_scaler3() always starts at phase 0.

usage: apply-dpu-upscale.py <kernel tree>
"""
import sys
from pathlib import Path

tree = Path(sys.argv[1])
target = tree / "xnu/files/iokit/Kernel/MiniFramebufferDpuScale.inc"
text = target.read_text(encoding="utf-8")

OLD_GUARD = "\tif (src_w < dst_w || src_h < dst_h || src_w > dst_w * 4u || src_h > dst_h * 4u) {"
NEW_GUARD = "\tif (src_w * 2u < dst_w || src_h * 2u < dst_h || src_w > dst_w * 4u || src_h > dst_h * 4u) {"

OLD_PHASE = (
    "\tint64_t init_x0 = (int64_t) (step_h - FLIP_QSEED3_PHASE_UNIT) / 2;\n"
    "\tint64_t init_y = (int64_t) (step_v - FLIP_QSEED3_PHASE_UNIT) / 2;\n"
)
NEW_PHASE = (
    "\t/*\n"
    "\t * Downscaling starts each pipe half a step in, at the centre of the first output pixel.\n"
    "\t * On a panel larger than the picture that start would fall before the first source pixel;\n"
    "\t * start at phase 0 there, as Linux's _dpu_plane_setup_scaler3() always does.\n"
    "\t */\n"
    "\tint64_t init_x0 = (int64_t) (step_h - FLIP_QSEED3_PHASE_UNIT) / 2;\n"
    "\tint64_t init_y = (int64_t) (step_v - FLIP_QSEED3_PHASE_UNIT) / 2;\n"
    "\n"
    "\tif (init_x0 < 0) {\n"
    "\t\tinit_x0 = 0;\n"
    "\t}\n"
    "\tif (init_y < 0) {\n"
    "\t\tinit_y = 0;\n"
    "\t}\n"
)

if OLD_GUARD not in text:
    sys.exit("dpu-upscale: upscaling guard not found (already patched, or upstream changed)")
if OLD_PHASE not in text:
    sys.exit("dpu-upscale: phase init not found (already patched, or upstream changed)")

text = text.replace(OLD_GUARD, NEW_GUARD, 1).replace(OLD_PHASE, NEW_PHASE, 1)
target.write_text(text, encoding="utf-8")

# Verify both edits are in place.
after = target.read_text(encoding="utf-8")
assert NEW_GUARD in after and "if (init_x0 < 0) {" in after
print("dpu-upscale: upscaling up to 2x enabled, negative init phases clamped to 0")
