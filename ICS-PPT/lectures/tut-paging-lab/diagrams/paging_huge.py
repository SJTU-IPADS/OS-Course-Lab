#!/usr/bin/env python3
"""Huge pages: why guest/stride misses in the TLB, how a huge page is
translated, and what one TLB entry then covers.

guest/stride reads and writes the first int of every page of an 8 MiB
array, 2048 pages from 0x600000 (.bss, 2 MiB aligned), in four passes:
read, write, read, read. All numbers come from build/scratch-pagingdeck
(the reference implementation, whose TLB has 64 entries, the example of
the README):

  without --huge-pages  the page 0x605000 (indices 0, 0, 3, 5) walks to the
                        entry 0x10c067 at 0x107028, the physical page 0x10c000;
                        the entry of level 3 is 0x107007 at 0x102018.
  with --huge-pages     entry 3 of the table of level 3 is 0x3e000e7 (P W U A
                        D PS): the huge page 0x3e00000 from the top of the
                        64 MiB of physical memory, 0x3c00000, 0x3a00000 and
                        0x3800000 for the other three; pa = 0x3e05000.

paging-reach      the array, the 64 pages one TLB of the example covers, and
                  the misses of the four passes (8192 of the 8197).
paging-huge-1, -2 the same address without and with --huge-pages.
paging-huge-tlb   four TLB entries of 2 MiB cover the array; misses per pass
                  (4 reads, then 4 writes on entries without PTE_D; 8 of 12).
Run this script to refresh these figures in ../assets/.
"""

from paging_kit import *
from paging_walk import (FIELD_X, H, HEAD_Y, PAGE_W, PAGE_X, ROW_Y, RH, TABLE_W, TABLE_X, W,
                         scene)

VA = "0x605000"

L1 = dict(addr="0x1000", rows=[(0, "0x101007", "sel"), (1, "", "off"), (None, "", "gap"),
                               (255, "0x90b007", "off"), (None, "", "gap")],
          tag=("读", "0x1000"))
L2 = dict(addr="0x101000", rows=[(0, "0x102007", "sel"), (1, "", "off"), (2, "", "off"),
                                 (None, "", "gap"), (511, "", "off")], tag=("读", "0x101000"))


def l3(huge):
    vals = (("0x103007", "0x107007", "0x308007", "0x509007", "0x70a007") if not huge else
            ("0x103007", "0x3e000e7", "0x3c000e7", "0x3a000e7", "0x38000e7"))
    return dict(addr="0x102000", rows=[(2 + k, v, "sel" if k == 1 else "off")
                                       for k, v in enumerate(vals)], tag=("读", "0x102018"))


L4 = dict(addr="0x107000", rows=[(4, "0x10b067", "off"), (5, "0x10c067", "sel"),
                                 (6, "0x10d067", "off"), (None, "", "gap"),
                                 (511, "0x306067", "off")], tag=("读", "0x107028"))


def huge_box():
    """The huge physical page under the place of level 4 and the offset."""
    x0, x1 = TABLE_X[3], PAGE_X + PAGE_W
    w = x1 - x0
    out = [label((x0 + x1) / 2, HEAD_Y, "2 MiB 的物理页", 14, GREEN, "bold"),
           mlabel((x0 + x1) / 2, HEAD_Y + 18, "0x3e00000", 14, INK),
           rect(x0, ROW_Y, w, RH * 5, FILL_GREEN, GREEN, rx=0, width=1.6)]
    cw, n = (w - 20) / 8, 8
    for k in range(n):
        cx = x0 + 10 + k * cw
        hot = k == 5
        out.append(rect(cx, ROW_Y + 12, cw, 30, WHITE if hot else FILL_GREEN, INK if hot else GREEN,
                        rx=0, width=2 if hot else 1))
        out.append(mlabel(cx + cw / 2, ROW_Y + 27, str(k), 13, INK if hot else MUTED,
                          "bold" if hot else "normal"))
    out.append(label((x0 + x1) / 2, ROW_Y + 64, "⋯", 16, MUTED))
    out.append(label((x0 + x1) / 2, ROW_Y + 90, "512 个连续的 4 KiB 物理页", 13, GREEN, "bold"))
    return out


def huge_frames():
    yield scene(1, [("4 KiB 的页：第 3 级页表的第 3 项指向第 4 级页表 ", False), ("0x107000", True)],
                VA, (0, 0, 3, 5), "0x000", [L1, L2, l3(False), L4],
                page=dict(addr="0x10c000", rows=[("06 00 00 00", True), ("…", False),
                                                  ("", False), ("", False), ("", False)]),
                links=((0, 0), (1, 0), (2, 3), (3, 5)),
                tlb_rows=[("0x605000", "0x10c000", "P W U A D", "4 KiB")], tlb_hot={0: INK},
                tlb_cols=(120, 120), pa=("0x10c000", "0x000"))
    yield scene(2, [("使用 ", False), ("--huge-pages", True),
                    ("：第 3 级页表的第 3 项带 PS，翻译在第 3 级结束", False)],
                VA, (0, 0, 3), "0x05000", [L1, L2, l3(True), None],
                links=((0, 0), (1, 0), (2, 3)),
                tlb_rows=[("0x600000", "0x3e00000", "P W U A D PS", "2 MiB")], tlb_hot={0: INK},
                tlb_cols=(120, 120), pa=("0x3e00000", "0x05000"), huge=True,
                extra=huge_box())


# ------------------------------------------------------------ the array of stride

AW = 900                    # the width of the drawn array
AX = 160                    # its left end; the names of the rows stand left of it
PAGES = 2048


def array_strip(y, h=40, huge=False, window=None):
    """The 8 MiB array: four ranges of 2 MiB, 512 pages each."""
    out = []
    bw = AW / 4
    for k in range(4):
        x = AX + k * bw
        out.append(rect(x, y, bw, h, FILL_GREEN, GREEN, rx=0, width=1.6 if huge else 1.2))
        if not huge:
            for t in range(1, 32):              # one tick per 16 pages
                tx = x + t * bw / 32
                out.append(line(tx, y + h - 8, tx, y + h, GREEN, 0.8))
        out.append(mlabel(x + 6, y - 10, ("0x600000", "0x800000", "0xa00000", "0xc00000")[k], 13,
                          MUTED, anchor="start"))
    out.append(mlabel(AX + AW - 2, y - 10, "0xe00000", 13, MUTED, anchor="end"))
    if window is not None:
        x0, x1 = window
        out.append(rect(x0, y - 4, x1 - x0, h + 8, FILL_PURPLE, PURPLE, rx=2, width=2))
    return out


def reach():
    W2, H2 = 1080, 260
    out = [label(AX + AW / 2, 12, "数组 pages：8 MiB，2048 个 4 KiB 的页", 15, INK, "bold")]
    y = 52
    win = (AX + AW * 0.55, AX + AW * 0.55 + AW * 64 / PAGES)
    out += array_strip(y, window=win)
    out.append(label(AX - 14, y + 20, "数组", 15, GREEN, "bold", "end"))
    out.append(label(win[1] + 8, y + 58, "64 项的 TLB 覆盖 64 页，256 KiB", 14, PURPLE, "bold",
                     "start"))
    out.append(line((win[0] + win[1]) / 2, y + 46, (win[0] + win[1]) / 2, y + 58, PURPLE, 1.6))
    out.append(line((win[0] + win[1]) / 2, y + 58, win[1] + 4, y + 58, PURPLE, 1.6))
    # the four passes, each over the whole array
    py = 140
    passes = ("第 1 遍：读", "第 2 遍：写", "第 3 遍：读", "第 4 遍：读")
    for k, s_ in enumerate(passes):
        ry = py + k * 24
        out.append(label(AX - 14, ry, s_, 14, INK, "bold", "end"))
        out.append(arrow(AX, ry, AX + AW - 2, ry, RED, 1.8))
        out += tag(AX + AW / 2, ry, "每一页都缺失：2048 次", (WHITE, RED), size=13, h=20)
    out.append(label(AX + AW / 2, py + 4 * 24 + 8, "共 8192 次缺失", 15, RED, "bold"))
    save("paging-reach", W2, H2, out, left=28)


def huge_tlb():
    W2, H2 = 1080, 330
    out = []
    y = 32
    out += array_strip(y, huge=True)
    bw = AW / 4
    phys = ("0x3e00000", "0x3c00000", "0x3a00000", "0x3800000")
    for k in range(4):
        cx = AX + k * bw + bw / 2
        out.append(label(cx, y + 21, "一个大页，2 MiB", 14, GREEN, "bold"))
    # the TLB: one entry per huge page, under its range
    ty = 104
    out.append(rect(AX - 12, ty, AW + 24, 84, FILL_PURPLE, PURPLE, rx=6, width=1.6))
    out.append(label(AX - 26, ty + 42, "TLB", 16, PURPLE, "bold", "end"))
    out.append(label(AX - 14, y + 21, "数组", 15, GREEN, "bold", "end"))
    for k in range(4):
        x = AX + k * bw + 14
        cx = AX + k * bw + bw / 2
        out.append(arrow(cx, y + 42, cx, ty + 30, PURPLE, 1.8))
        out.append(rect(x, ty + 32, bw - 28, 40, WHITE, LINE, rx=0, width=1.2))
        out += mixed(cx, ty + 44, [(("0x600000", "0x800000", "0xa00000", "0xc00000")[k], MONO, INK,
                                    "normal"), (" → ", FONT, MUTED, "normal"),
                                   (phys[k], MONO, INK, "normal")], 13, "middle")
        out += mixed(cx, ty + 62, [("2 MiB", MONO, INK, "bold"), ("，P W U A D PS", MONO, MUTED,
                                                                   "normal")], 13, "middle")
    # misses per pass: a row per pass, a cell per huge page
    gy = 212
    rows = (("第 1 遍：读", "缺失 1 次", RED), ("第 2 遍：写", "表项缺少 D，缺失 1 次", RED),
            ("第 3、4 遍：读", "全部命中", GREEN))
    for r, (name, what, col) in enumerate(rows):
        ry = gy + r * 36
        out.append(label(AX - 14, ry + 14, name, 14, INK, "bold", "end"))
        for k in range(4):
            cx = AX + k * bw + bw / 2
            fill = FILL_RED if col == RED else FILL_GREEN
            out += tag(cx, ry + 14, what, (fill, col), size=13, h=24)
    save("paging-huge-tlb", W2, H2, out, left=23)


if __name__ == "__main__":
    save_frames("paging-huge", W, H, huge_frames())
    reach()
    huge_tlb()
