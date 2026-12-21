#!/usr/bin/env python3
"""The physical memory of the machine and who takes which part of it.

64 MiB of physical memory, drawn not to scale: the table of level 1 at
0x1000, the pages of alloc_phys_page from 0x100000 up (code, data, stack,
heap and every other table), the huge physical pages of
alloc_huge_phys_page from 0x4000000 down, each 2 MiB aligned, and the two
meet when memory runs out. Read-only files mapped with mmap lie from
0x40000000 on, outside the 64 MiB. The cells near 0x100000 show the start
of a run of mini-cpu --huge-pages guest/stride (build/scratch-pagingdeck):
the page of 0x400000 at 0x100000, the tables at 0x101000, 0x102000 and
0x103000, then the code; its four huge pages are 0x3e00000, 0x3c00000,
0x3a00000 and 0x3800000.
Run this script to refresh ../assets/paging-phys.svg.
"""

from paging_kit import *

W, H = 1060, 250
X0, X1 = 40, 1020
Y, BH = 92, 52
LOW = (X0, 180)                       # 0 .. 1 MiB
UP = (180, 520)                       # the pages of alloc_phys_page
FREE = (520, 740)
HUGE = (740, X1)                      # four huge pages under 64 MiB


def build():
    out = []
    # 0 .. 1 MiB: the root table at 0x1000
    out.append(rect(LOW[0], Y, LOW[1] - LOW[0], BH, WHITE, LINE, rx=0, width=1.4))
    out.append(rect(LOW[0] + 14, Y + 8, 22, BH - 16, WHITE, PINK, rx=0, width=2))
    out.append(label(LOW[0] + 25, Y - 40, "第 1 级页表", 14, PINK, "bold"))
    out += mixed(LOW[0] + 25, Y - 20, [("0x1000", MONO, INK, "normal")], 13, "middle")
    out.append(line(LOW[0] + 25, Y - 10, LOW[0] + 25, Y + 6, PINK, 1.4))
    # alloc_phys_page, upwards
    cw = 20
    n = int((UP[1] - UP[0]) / cw)
    kinds = ["data", "table", "table", "table", "data", "data", "data", "table"] + ["data"] * n
    for k in range(n):
        x = UP[0] + k * cw
        table_ = kinds[k] == "table"
        out.append(rect(x, Y, cw, BH, WHITE if table_ else FILL_GREEN, MUTED if table_ else GREEN,
                        rx=0, width=1.2 if table_ else 0.8))
    out.append(arrow(UP[0] + 10, Y + BH + 42, UP[1] - 10, Y + BH + 42, GREEN, 2.2))
    out += mixed((UP[0] + UP[1]) / 2, Y - 40, [("alloc_phys_page()", MONO, GREEN, "bold")], 14,
                 "middle")
    out.append(label((UP[0] + UP[1]) / 2, Y - 18, "代码、数据、栈、堆与各级页表，每次 4 KiB", 13, INK))
    out.append(label((UP[0] + UP[1]) / 2, Y + BH + 60, "向上分配", 13, GREEN, "bold"))
    # free
    out.append(rect(FREE[0], Y, FREE[1] - FREE[0], BH, WHITE, LINE, rx=0, width=1.4, dash="5 4"))
    out.append(label((FREE[0] + FREE[1]) / 2, Y + BH / 2, "两者相遇时内存耗尽", 13, MUTED))
    # alloc_huge_phys_page, downwards
    hw = (HUGE[1] - HUGE[0]) / 4
    for k in range(4):
        x = HUGE[0] + k * hw
        out.append(rect(x + 1, Y, hw - 2, BH, FILL_GREEN, GREEN, rx=0, width=2))
        out.append(label(x + hw / 2, Y + BH / 2, "2 MiB", 13, GREEN, "bold"))
    out.append(arrow(HUGE[1] - 10, Y + BH + 42, HUGE[0] + 10, Y + BH + 42, GREEN, 2.2))
    out += mixed((HUGE[0] + HUGE[1]) / 2, Y - 40, [("alloc_huge_phys_page()", MONO, GREEN, "bold")],
                 14, "middle")
    out.append(label((HUGE[0] + HUGE[1]) / 2, Y - 18, "大页，2 MiB 对齐，只在 --huge-pages 时", 13,
                     INK))
    out.append(label((HUGE[0] + HUGE[1]) / 2, Y + BH + 60, "向下分配", 13, GREEN, "bold"))
    # the addresses under the bar
    for x, s_ in ((LOW[0], "0x0"), (UP[0], "0x100000"), (HUGE[1], "0x4000000，64 MiB")):
        out.append(line(x, Y + BH, x, Y + BH + 8, MUTED, 1.2))
        parts = [(s_, MONO, MUTED, "normal")]
        if "，" in s_:
            parts = [("0x4000000", MONO, MUTED, "normal"), ("（64 MiB）", FONT, MUTED, "normal")]
        out += mixed(x, Y + BH + 18, parts, 13,
                     "start" if x == LOW[0] else ("end" if x == HUGE[1] else "middle"))
    # the files of mmap, beyond the 64 MiB
    fy = 232
    out += mixed(X0, fy, [("0x40000000", MONO, INK, "bold"),
                          (" 起：", FONT, INK, "bold"),
                          ("mmap", MONO, INK, "normal"),
                          (" 映射的只读文件，比如 ", FONT, INK, "normal"),
                          ("guest/mini-ollama", MONO, INK, "normal"),
                          (" 读入的模型文件，在 64 MiB 之外", FONT, INK, "normal")], 14)
    # legend of the cells
    lx = 560
    out.append(rect(lx, 8, 16, 14, WHITE, MUTED, rx=0, width=1.2))
    out.append(label(lx + 22, 15, "页表", 13, MUTED, anchor="start"))
    out.append(rect(lx + 70, 8, 16, 14, FILL_GREEN, GREEN, rx=0, width=0.8))
    out.append(label(lx + 92, 15, "其他物理页", 13, MUTED, anchor="start"))
    return out


if __name__ == "__main__":
    save("paging-phys", W, H, build())
