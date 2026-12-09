#!/usr/bin/env python3
"""Restore psci_smp.c to its d6ad68b5 (12-03) text, but keep the one function 12-08 added.

Why: on the K90 Ultra, 12-08 HEAD panics in minicrypto's sha384 self-test -- which runs in
EARLY_BOOT, right after the PSCI/GIC setup. psci_smp.c is the only boot-path file that can
be swapped back (gic_v3_irq.c is off limits: 12-08 added four functions that
annibale_threads/annibale_ufshc/mhi_pcie already link against; loader_return.c is the
kernel-exit path and runs far too late to matter).

12-08's psci_smp.c adds psci_smp_others_stopped(), which loader_return.c calls, so that
function has to travel with the old file or the link fails.

usage: merge-psci.py <head tree> <base tree>
"""
import pathlib
import sys

head = pathlib.Path(sys.argv[1])
base = pathlib.Path(sys.argv[2])

target = head / "xnu/files/osfmk/arm64/psci_smp.c"
old = (base / "xnu/files/osfmk/arm64/psci_smp.c").read_text()
new = target.read_text()

# the added function sits under a block comment that starts with this line
MARK = "/*\n * Whether every other CPU"
if MARK not in new:
    sys.exit("merge-psci: the added function's comment not found in HEAD psci_smp.c")
start = new.index(MARK)
end = new.index("\n}\n", start) + 3
fn = new[start:end]

merged = old + "\n" + fn + "\n"
target.write_text(merged)

assert "psci_smp_others_stopped(void)" in merged, "the new function did not make it in"
print(f"merge-psci: base {len(old)} B + {len(fn)} B ({fn.count(chr(10))} lines) = {len(merged)} B")
print(f"merge-psci: PSCI_STAT_RESIDENCY present: {'PSCI_STAT_RESIDENCY' in merged} (expect False)")
print(f"merge-psci: mode_feat present: {'mode_feat' in merged} (expect False)")
