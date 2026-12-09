#!/usr/bin/env python3
"""Let the CPU frequency governor use the whole range the SoC supports.

annibale_cpufreq.c caps every domain at CEILING_MHZ (3100) unless the boot argument
cpufreq_mhz= says otherwise, so the governor's ceiling is 3072 MHz while the hardware
goes to 3532 MHz (NCC0, the six performance cores) and 4320 MHz (NCC1, the two prime
cores). Idle already falls to the slowest level (384 / 1017 MHz); only the top is cut.

This uses the firmware's own level table: with no cpufreq_mhz= the ceiling becomes the
highest level the domain reports, and the governor's existing load/temperature rules
still apply. cpufreq_mhz=N still caps it when someone wants a quieter machine.

Handles two layouts of the level loop:
  d6ad68b5 (12-03): the loop also picks pd->boot from pd->key[i]
  218e9383 (12-08): pd->boot is no longer set there; pd->ceiling = pd->boost = 0 first

usage: apply-cpufreq-full-range.py <kernel tree>
"""
import sys
from pathlib import Path

tree = Path(sys.argv[1])
target = tree / "xnu/files/bsd/dev/annibale/annibale_cpufreq.c"
text = target.read_text(encoding="utf-8")

OLD_DEFINE = "#define CEILING_MHZ             3100"
NEW_DEFINE = "#define CEILING_MHZ             0               /* 0: no cap of our own; the firmware's top level */"

INSERT = (
    "\t/* No cpufreq_mhz=: the whole range the domain reports, slowest to fastest. */\n"
    "\tif (cap == 0 && pd->count > 0) {\n"
    "\t\tpd->ceiling = pd->count - 1;\n"
    "\t}\n"
)

# 12-08 layout
LOOP_1208 = (
    "\tpd->ceiling = pd->boost = 0;\n"
    "\tfor (uint32_t i = 0; i < pd->count; i++) {\n"
    "\t\tpd->ceiling = ceiling == 0 || pd->khz[i] <= ceiling ? i : pd->ceiling;\n"
    "\t}\n"
)
# 12-03 layout
LOOP_1203 = (
    "\tfor (uint32_t i = 0; i < pd->count; i++) {\n"
    "\t\tpd->boot = pd->key[i] == level ? i : pd->boot;\n"
    "\t\tpd->ceiling = ceiling == 0 || pd->khz[i] <= ceiling ? i : pd->ceiling;\n"
    "\t}\n"
)

if OLD_DEFINE not in text:
    sys.exit("cpufreq-full-range: CEILING_MHZ define not found (already patched, or upstream changed)")
text = text.replace(OLD_DEFINE, NEW_DEFINE, 1)

for loop, name in ((LOOP_1208, "12-08 layout"), (LOOP_1203, "12-03 layout")):
    if loop in text:
        text = text.replace(loop, loop + INSERT, 1)
        print(f"cpufreq-full-range: patched via {name}")
        break
else:
    sys.exit("cpufreq-full-range: level table loop not found in either layout")

target.write_text(text, encoding="utf-8")
after = target.read_text(encoding="utf-8")
assert "CEILING_MHZ             0" in after and "pd->ceiling = pd->count - 1;" in after
print("cpufreq-full-range: no default ceiling; ceiling is the domain's fastest level")
