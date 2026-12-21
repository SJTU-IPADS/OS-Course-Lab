#!/usr/bin/env python3
"""The path of a memory access before and in lab 3, on one canvas.

paging-path-lab2.svg: the stand-in of lab 2. The interpreter of lab 1 and
the copies of frame/os/copy.c give frame/cpu/mem.c a virtual address. mem.c
translates every page with mmu_translate, which frame/cpu/pagemap.c
answers from a hash table on the host, in the memory of the mini-cpu
process: a translation reads no byte of the simulated physical memory.
Then mem.c accesses the cache of lab 2 one line at a time, and the cache
moves whole lines to and from the physical memory (dram.img) through
frame/cpu/dram.c (red, as in tut-cache-lab).

paging-path.svg: lab 3. src/lab3/mmu.c takes the place of pagemap.c: it
looks the page up in its TLB and on a miss reads the entries of the page
tables, which lie in the physical memory, through the cache (purple). The
grey cells of the physical memory are the pages of the tables.

Everything outside the middle top panel stands in the same place on both
canvases, so that turning the slide changes only the MMU and the path
of the walk.
Run this script to refresh ../assets/paging-path-lab2.svg and paging-path.svg.
"""

from paging_kit import *

W, H = 1054, 402
PB = (4, 4, W - 8, H - 8)                   # the band of the mini-cpu process
LX, LW = 24, 210                            # the left column
MX, MW = 364, 290                           # the middle column
RX, RW = 780, 250                           # the right column
CPU_Y, CPU_H = 30, 74
MEM_Y, MEM_H = 150, 214                     # frame/cpu/mem.c
MMU_Y, MMU_H = 30, 184
CACHE_Y, CACHE_H = 256, 108
PHYS_Y, PHYS_H = 150, 214
VA_Y, PA_Y = 176, 200                       # the call of mmu_translate and its result
LINE_Y = CACHE_Y + 78                       # the calls of the cache


def process():
    x, y, w, h = PB
    return [rect(x, y, w, h, FILL_GREY, MUTED, rx=10, width=1.4),
            text(x + 18, y + h - 12, "mini-cpu 进程", 14, MUTED, "bold", "start")]


def cpu():
    out = [rect(LX, CPU_Y, LW, CPU_H, WHITE, INK, rx=8, width=1.8)]
    out.append(mono(LX + LW / 2, CPU_Y + 24, "src/lab1/interp.c", 14, INK, anchor="middle"))
    out.append(mono(LX + LW / 2, CPU_Y + 44, "frame/os/copy.c", 14, MUTED, anchor="middle"))
    out.append(label(LX + LW / 2, CPU_Y + 61, "取指、读写数据、复制缓冲区", 12, MUTED))
    out.append(arrow(LX + 50, CPU_Y + CPU_H, LX + 50, MEM_Y - 12, INK, 1.8))
    out.append(label(LX + 62, (CPU_Y + CPU_H + MEM_Y) / 2 - 4, "虚拟地址 va", 14, INK, "bold",
                     "start"))
    return out


def mem_c():
    out = panel(LX, MEM_Y, LW, MEM_H, "frame/cpu/mem.c", "frame", "CPU 的访存单元",
                chip_label="框架")
    for k, name in enumerate(("fetch_bytes", "mem_read", "mem_write")):
        out += frame_fn(LX + LW / 2, MEM_Y + 90 + 34 * k, name, 14, "middle")[0]
    return out


def mmu_lab2():
    out = panel(MX, MMU_Y, MW, MMU_H, "frame/cpu/pagemap.c", "frame", "宿主的散列表",
                chip_label="框架")
    tx, tw = MX + 56, MW - 112
    rows = (("虚拟页号", "表项"), ("…", "…"), ("…", "…"))
    for r, (a, b) in enumerate(rows):
        y = MMU_Y + 66 + 22 * r
        head = r == 0
        for c, s_ in enumerate((a, b)):
            out.append(rect(tx + c * tw / 2, y, tw / 2, 22, FILL_GREY if head else WHITE, LINE,
                            rx=0, width=1))
            out.append(label(tx + c * tw / 2 + tw / 4, y + 11, s_, 13, MUTED,
                             "bold" if head else "normal"))
    out += frame_fn(MX + 18, VA_Y, "mmu_translate", 14)[0]
    out.append(label(MX + MW / 2 + 30, PA_Y + 2, "翻译在宿主的内存中完成", 12, MUTED))
    return out


def mmu_lab3():
    out = panel(MX, MMU_Y, MW, MMU_H, "src/lab3/mmu.c", "student", "MMU", chip_label="TODO")
    tx, tw = MX + 24, MW - 48
    out.append(rect(tx, MMU_Y + 64, tw, 60, FILL_PURPLE, PURPLE, rx=6, width=1.6))
    out.append(label(tx + 12, MMU_Y + 94, "TLB", 15, PURPLE, "bold", "start"))
    for r in range(2):
        out.append(rect(tx + 54, MMU_Y + 71 + 24 * r, tw - 64, 22, WHITE, LINE, rx=0, width=1))
        out.append(label(tx + 54 + (tw - 64) / 2, MMU_Y + 82 + 24 * r, "虚拟页 → 物理页、标志", 12,
                         MUTED))
    out += fn(MX + 18, VA_Y, "mmu_translate", 14)[0]
    return out


def translate_arrows():
    """mem.c asks the MMU for each page and gets the physical address back."""
    x0, x1 = LX + LW, MX
    mid = (x0 + x1) / 2
    return [arrow(x0 + 2, VA_Y, x1 + 15, VA_Y, INK, 1.8),
            arrow(x1 - 2, PA_Y, x0 + 3, PA_Y, INK, 1.8),
            label(mid, VA_Y - 13, "va，每页一次", 13, INK, "bold"),
            label(mid, PA_Y + 14, "pa", 14, INK, "bold")]


def cache_c():
    out = panel(MX, CACHE_Y, MW, CACHE_H, "src/lab2/cache.c", "lab", "缓存", chip_label="实验二")
    for k, name in enumerate(("cache_read", "cache_write")):
        out += lab_fn(MX + 84 + 124 * k, LINE_Y, name, 14, "middle")[0]
    out.append(arrow(LX + LW + 2, LINE_Y, MX - 3, LINE_Y, INK, 1.8))
    out.append(label((LX + LW + MX) / 2, LINE_Y - 13, "pa，每行一次", 13, INK, "bold"))
    return out


def phys(tables=False):
    out = panel(RX, PHYS_Y, RW, PHYS_H, "dram.img 的映射", "mem", "物理内存 64 MiB")
    cols, rows, cw, ch = 12, 6, 17, 15
    x0 = RX + (RW - cols * cw) / 2
    grey = {(0, 1), (0, 2), (0, 3), (0, 4), (3, 7), (3, 8), (3, 9), (5, 2)} if tables else set()
    for r in range(rows):
        for c in range(cols):
            g = (r, c) in grey
            out.append(rect(x0 + c * cw, PHYS_Y + 72 + r * (ch + 3), cw, ch,
                            FILL_GREY if g else FILL_GREEN, MUTED if g else GREEN, rx=0,
                            width=1.2 if g else 0.8))
    if tables:
        out.append(rect(x0, PHYS_Y + PHYS_H - 22, 17, 13, FILL_GREY, MUTED, rx=0, width=1.2))
        out.append(label(x0 + 24, PHYS_Y + PHYS_H - 15, "页表所在的物理页", 13, MUTED, anchor="start"))
    # the cache moves whole lines through frame/cpu/dram.c
    y = CACHE_Y + 50
    out.append(arrow(MX + MW + 2, y, RX - 3, y, RED, 2.4, both=True))
    out.append(mono((MX + MW + RX) / 2, y - 22, "frame/cpu/dram.c", 12, MUTED, anchor="middle"))
    out.append(label((MX + MW + RX) / 2, y + 18, "读写一行", 13, RED, "bold"))
    return out


def walk():
    """Lab 3: a TLB miss reads the entries through the cache."""
    x = MX + MW - 120
    out = [arrow(x, MMU_Y + MMU_H + 2, x, CACHE_Y - 3, PURPLE, 2.4)]
    out += mixed(x + 10, (MMU_Y + MMU_H + CACHE_Y) / 2, [("TLB 缺失：经缓存读页表项", FONT, PURPLE,
                                                          "bold")], 13, "start")
    return out


def legend_block():
    items = [("fn", "你实现的函数"), ("lab", "实验二中实现的函数"), ("frame", "框架的函数")]
    out = []
    for k, item in enumerate(items):
        out += legend(RX + 20, 44 + 26 * k, [item], 14)
    return out


def build(lab):
    out = process() + cpu() + mem_c() + cache_c() + phys(tables=lab == 3) + legend_block()
    out += mmu_lab3() if lab == 3 else mmu_lab2()
    out += translate_arrows()
    if lab == 3:
        out += walk()
    return out


if __name__ == "__main__":
    save("paging-path-lab2", W, H, build(2))
    save("paging-path", W, H, build(3))
