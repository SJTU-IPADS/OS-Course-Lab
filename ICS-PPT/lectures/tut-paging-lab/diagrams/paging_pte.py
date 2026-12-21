#!/usr/bin/env python3
"""The layout of a page table entry, and two entries of a real run.

The layout is that of the lab 3 README: bits 63..52 are no part of the
address, bits 51..12 hold the physical address of the next table or of
the page, bits 11..0 are flags, of which P (0), W (1), U (2), A (5), D (6)
and PS (7) count. The two entries are entries of level 4 from
mini-cpu guest/stride (build/scratch-pagingdeck, dram.img after the run):
0x104025, the code page 0x401000 (P U A), and 0x94c067, the stack page
0x7fffffffe000 (P W U A D).
Run this script to refresh ../assets/paging-pte.svg.
"""

from paging_kit import *

W, H = 1060, 230
LX = 150
HIW, ADW, CW = 104, 320, 32                  # bits 63..52, bits 51..12, one flag bit
NAMES = {0: "P", 1: "W", 2: "U", 5: "A", 6: "D", 7: "PS"}
ADDR = (FILL_GREEN, GREEN)
ENTRIES = [("0x104025", "代码的页", 0x104025), ("0x94c067", "栈的页", 0x94c067)]


def bar_row(y, high, addr, flags_bits, h=40, names=False):
    out = []
    out.append(rect(LX, y, HIW, h, WHITE, LINE, rx=0, width=1.6))
    out.append(mlabel(LX + HIW / 2, y + h / 2, high, 15, MUTED, "bold" if not names else "normal"))
    out.append(rect(LX + HIW, y, ADW, h, FILL_GREEN, GREEN, rx=0, width=1.6))
    out.append(label(LX + HIW + ADW / 2, y + h / 2, addr, 16 if not names else 15,
                     INK if not names else GREEN, "bold", font=FONT if names else MONO))
    x = LX + HIW + ADW
    for k in range(12):
        bit = 11 - k
        on = bit in NAMES
        fill = FILL_GREY if not on else WHITE
        out.append(rect(x + k * CW, y, CW, h, fill, MUTED if on else LINE, rx=0, width=1.2))
        if names and on:
            out.append(label(x + k * CW + CW / 2, y + h / 2, NAMES[bit], 15, INK, "bold"))
        elif not names:
            v = flags_bits >> bit & 1
            out.append(mlabel(x + k * CW + CW / 2, y + h / 2, str(v), 15,
                              INK if v else MUTED, "bold" if v else "normal"))
    return out


def build():
    out = []
    # the bit numbers and the names of the parts
    out.append(mono(LX + 3, 44, "63", 13, MUTED))
    out.append(mono(LX + HIW + 3, 44, "51", 13, MUTED))
    out.append(mono(LX + HIW + ADW + 3, 44, "11", 13, MUTED))
    out.append(mono(LX + HIW + ADW + 12 * CW - 3, 44, "0", 13, MUTED, anchor="end"))
    out.append(label(LX + HIW / 2, 14, "不属于地址", 14, MUTED, "bold"))
    out.append(label(LX + HIW + ADW / 2, 14, "物理地址：下一级页表或物理页", 14, GREEN, "bold"))
    out.append(label(LX + HIW + ADW + 6 * CW, 14, "标志位", 14, INK, "bold"))
    out.append(label(LX - 12, 72, "页表项", 15, INK, "bold", "end"))
    out += bar_row(52, "", "第 12 到 51 位", 0, names=True)
    y = 120
    for value, what, e in ENTRIES:
        out.append(mlabel(LX - 12, y + 12, value, 15, INK, "bold", "end"))
        out.append(label(LX - 12, y + 30, what, 13, MUTED, anchor="end"))
        flags = [NAMES[b] for b in (0, 1, 2, 5, 6, 7) if e >> b & 1]
        out += bar_row(y, "0x000", f"{e & ~0xfff:#x}", e & 0xfff)
        out.append(label(LX + HIW + ADW + 12 * CW + 12, y + 20, " ".join(flags), 15, INK, "bold",
                         "start"))
        y += 62
    return out


if __name__ == "__main__":
    save("paging-pte", W, H, build(), left=22)
