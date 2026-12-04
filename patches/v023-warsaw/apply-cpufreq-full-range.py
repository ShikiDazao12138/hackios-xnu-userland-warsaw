#!/usr/bin/env python3
"""Let the CPU frequency governor use the whole range the SoC supports.

annibale_cpufreq.c caps every domain at CEILING_MHZ (3100) unless the boot argument
cpufreq_mhz= says otherwise, so the governor's ceiling is 3072 MHz while the hardware
goes to 3532 MHz (NCC0, the six performance cores) and 4320 MHz (NCC1, the two prime
cores). Idle already falls to the slowest level (384 / 1017 MHz); only the top is cut.

This uses the firmware's own level table: with no cpufreq_mhz= the ceiling becomes the
highest level the domain reports, and the governor's existing load/temperature rules
still apply. cpufreq_mhz=N still caps it when someone wants a quieter machine.

usage: apply-cpufreq-full-range.py <kernel tree>
"""
import sys
from pathlib import Path

tree = Path(sys.argv[1])
target = tree / "xnu/files/bsd/dev/annibale/annibale_cpufreq.c"
text = target.read_text(encoding="utf-8")

OLD_DEFINE = "#define CEILING_MHZ             3100"
NEW_DEFINE = "#define CEILING_MHZ             0               /* 0: no cap of our own; the firmware's top level */"

OLD_LOOP = (
    "\tfor (uint32_t i = 0; i < pd->count; i++) {\n"
    "\t\tpd->boot = pd->key[i] == level ? i : pd->boot;\n"
    "\t\tpd->ceiling = ceiling == 0 || pd->khz[i] <= ceiling ? i : pd->ceiling;\n"
    "\t}\n"
)
NEW_LOOP = OLD_LOOP + (
    "\t/* No cpufreq_mhz=: the whole range the domain reports, slowest to fastest. */\n"
    "\tif (cap == 0 && pd->count > 0) {\n"
    "\t\tpd->ceiling = pd->count - 1;\n"
    "\t}\n"
)

for old, new, what in ((OLD_DEFINE, NEW_DEFINE, "CEILING_MHZ"),
                       (OLD_LOOP, NEW_LOOP, "level table loop")):
    if old not in text:
        sys.exit(f"cpufreq-full-range: {what} not found (already patched, or upstream changed)")
    text = text.replace(old, new, 1)

target.write_text(text, encoding="utf-8")
after = target.read_text(encoding="utf-8")
assert "CEILING_MHZ             0" in after and "pd->ceiling = pd->count - 1;" in after
print("cpufreq-full-range: no default ceiling; ceiling is the domain's fastest level")
