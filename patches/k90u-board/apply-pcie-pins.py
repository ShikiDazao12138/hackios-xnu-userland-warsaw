#!/usr/bin/env python3
"""
K90U (warsaw) board patch: pcie_pins=<PIN><h|l> boot argument.

The REDMI K100 / K90 Ultra need TLMM 154 (nav_gpio0) held high before the Wi-Fi
card is powered: while it is low the card hears nothing at 5150-5350 MHz (an RF
switch on the 5 GHz path). Android sets this pin from its device tree; upstream
annibale has no such switch, so nothing here would drive it.

Inserted at the top of mhi_pcie_power_up(), right before PERST is driven low,
anchored on the mhi_pcie_pause("B: PERST ...") call so it survives line drift.

usage: apply-pcie-pins.py <upstream root>
"""
import pathlib
import sys

BLOCK = '''\t{
\t\t/*
\t\t * pcie_pins=LIST, e.g. 154h101l: TLMM pins made GPIO outputs at that level (2 mA, no pull) before the card
\t\t * is powered, as Android has them; pins its device tree does not name, so nothing here would set them.
\t\t * The REDMI K100 needs 154h: Android holds TLMM 154 (nav_gpio0) high, and while it is low (its reset state,
\t\t * input with pull-down) the card hears nothing at 5150-5350 MHz -- an RF switch on the 5 GHz path, by the
\t\t * look of it. Android's scan and this kernel's then agree within 2 dB on channels 36-165.
\t\t */
\t\tchar list[96] = "";

\t\tif (PE_parse_boot_argn("pcie_pins", list, sizeof(list)) && list[0] != '\\0') {
\t\t\tfor (const char *at = list; *at != '\\0'; at++) {
\t\t\t\tuint32_t pin = 0;
\t\t\t\tbool any = false;

\t\t\t\twhile (*at >= '0' && *at <= '9') {
\t\t\t\t\tpin = pin * 10 + (uint32_t)(*at++ - '0');
\t\t\t\t\tany = true;
\t\t\t\t}
\t\t\t\tif (!any || (*at != 'h' && *at != 'l') || pin >= 192 || pin == PIN_WLAN_EN || pin == PIN_PERST) {
\t\t\t\t\tprintf("pcie: power: pcie_pins: cannot take \\"%s\\"\\n", at);
\t\t\t\t\tbreak;
\t\t\t\t}
\t\t\t\tprintf("pcie: power: pcie_pins: TLMM %u was cfg %#x io %#x; now an output, %s\\n", pin, rd(PIN_CTL(pin)),
\t\t\t\t    rd(PIN_IO(pin)), *at == 'h' ? "high" : "low");
\t\t\t\twr(PIN_IO(pin), *at == 'h' ? PIN_IO_OUT_HIGH : 0u);
\t\t\t\twr(PIN_CTL(pin), 1u << 9);
\t\t\t}
\t\t}
\t}

'''

ANCHOR = '\tmhi_pcie_pause("B: PERST'


def main() -> int:
    root = pathlib.Path(sys.argv[1])
    target = root / "xnu/files/bsd/dev/mhi/mhi_pcie_power.c"
    if not target.is_file():
        print(f"error: {target} not found", file=sys.stderr)
        return 1

    text = target.read_text()
    if "pcie_pins" in text:
        print("pcie_pins: already applied, nothing to do")
        return 0

    count = text.count(ANCHOR)
    if count != 1:
        print(f"error: anchor appears {count} times, expected 1", file=sys.stderr)
        return 1

    text = text.replace(ANCHOR, BLOCK + ANCHOR)
    target.write_text(text)
    print(f"pcie_pins: inserted before PERST in {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
