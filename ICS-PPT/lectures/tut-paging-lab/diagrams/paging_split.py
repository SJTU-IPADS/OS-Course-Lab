#!/usr/bin/env python3
"""Two virtual addresses of a real run, cut into the four indices and the offset.

Both come from the first instruction of every guest program, _start in
guest/start.S, run as mini-cpu guest/stride: 0x401000 is the address of
the instruction (a fetch), 0x7fffffffefc0 the top of the stack that
mov (%rsp),%rdi reads (argc). Each field shows its bits in binary and
their value: 0, 0, 2, 1 and 0x000; 255, 511, 511, 510 and 0xfc0. Bits
63..48 belong to no index. The layout is that of the lab 3 README.
Run this script to refresh ../assets/paging-split.svg.
"""

from paging_kit import *

W, H = 1072, 210
LX = 150                                   # the bars start here
HW_, FW, OW = 116, 160, 154                # bits 63..48, an index, the offset
ROWS = [("0x401000", "取指", 0x401000), ("0x7fffffffefc0", "读栈", 0x7fffffffefc0)]


def fields(va):
    """The bits of va as text, cut where the layout of the README cuts them."""
    bits = format(va, "064b")
    out = [(bits[:16], f"{int(bits[:16], 2):#06x}", HIGH, HW_)]
    for k in range(4):
        part = bits[16 + 9 * k:25 + 9 * k]
        out.append((part, str(int(part, 2)), LEVELS[k], FW))
    out.append((bits[52:], f"{int(bits[52:], 2):#05x}", OFFSET, OW))
    return out


def build():
    out = []
    # the names of the fields and the bit numbers, once
    names = ["不属于下标", "第 1 级下标", "第 2 级下标", "第 3 级下标", "第 4 级下标", "页内偏移"]
    bits = [63, 47, 38, 29, 20, 11]
    x = LX
    for k, (name, w) in enumerate(zip(names, [HW_, FW, FW, FW, FW, OW])):
        tone = MUTED if k in (0, 5) else LEVELS[k - 1][1]
        out.append(label(x + w / 2, 14, name, 14, tone, "bold"))
        out.append(mono(x + 3, 44, str(bits[k]), 13, MUTED))
        x += w
    out.append(mono(x - 3, 44, "0", 13, MUTED, anchor="end"))
    y = 52
    for va_s, what, va in ROWS:
        out.append(mlabel(LX - 12, y + 18, va_s, 15, INK, "bold", "end"))
        out.append(label(LX - 12, y + 42, what, 14, MUTED, anchor="end"))
        x = LX
        for binary, value, style, w in fields(va):
            fill, edge = style
            out.append(rect(x, y, w, 62, fill, edge, rx=0, width=1.6))
            tone = MUTED if style in (HIGH, OFFSET) else edge
            if style is HIGH:
                binary = "0000 … 0000"
            out.append(mlabel(x + w / 2, y + 18, binary, 13, tone))
            out.append(mlabel(x + w / 2, y + 44, value, 18, tone if style is not OFFSET else INK,
                              "bold"))
            x += w
        y += 88
    return out


if __name__ == "__main__":
    save("paging-split", W, H, build())
