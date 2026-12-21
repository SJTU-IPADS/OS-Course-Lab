#!/usr/bin/env python3
"""vm_map fills in the page tables: the first two pages of the stack.

The run is mini-cpu guest/stride (build/scratch-pagingdeck). The loader of
frame/os/loader.c maps the code and the data first, so the table of level
1 at 0x1000 has entry 0 (0x101007) and nothing at 255. The stack is 64
pages below 0x7ffffffff000; the loader maps them from the lowest up. For
the first, 0x7ffffffbf000 (indices 255, 511, 511, 447), it takes the
physical page 0x90a000 from alloc_phys_page and calls vm_map, which finds
no table below the root on the way and takes three pages from
alloc_phys_page for the tables of levels 2, 3 and 4: 0x90b000, 0x90c000,
0x90d000. The entry of level 4 becomes 0x90a007 (PTE_P, PTE_W, PTE_U).
Entry 0 of the root is not touched. The next page, 0x7ffffffc0000, gets the
physical page 0x90e000 and needs no new table: only entry 448 of level 4
is written. These are the entries of dram.img after the run (ptdump.py in
build/scratch-pagingdeck/tools), before PTE_A and PTE_D were set.

The frames show the state of memory after each table appears and the
entries written in that state, each write through the cache (写 and the
physical address of the entry). The loader runs before the program, so
--memtrace does not record these writes.
Run this script to refresh ../assets/paging-map-1.svg ... paging-map-6.svg.
"""

from paging_kit import *
from paging_walk import (H, HEAD_Y, LOW_Y, PAGE_X, PAGE_W, ROW_Y, RH, TABLE_W, TABLE_X, TAG_Y,
                         W, caption, cr3, link, memory, page_box, va_bar)

FIRST, NEXT = "0x7ffffffbf000", "0x7ffffffc0000"
TABLES = ["0x1000", "0x90b000", "0x90c000", "0x90d000"]
NEW = ["0x90b000", "0x90c000", "0x90d000"]


def absent(level):
    """The place of a table that does not exist yet."""
    x = TABLE_X[level]
    cx = x + TABLE_W / 2
    return [label(cx, HEAD_Y, f"第 {level + 1} 级页表", 14, LINE, "bold"),
            rect(x, ROW_Y, TABLE_W, RH * 5, "none", LINE, rx=0, width=1.4, dash="5 4"),
            label(cx, ROW_Y + RH * 2.5, "还没有", 14, MUTED)]


def rows_for(level, stage, second=False):
    """The rows of table `level` once `stage` tables exist (1 to 4) and,
    at stage 5, the entry of level 4 is written."""
    if level == 0:
        v = "0x90b007" if stage >= 2 else "0"
        k = "new" if stage == 2 else ("sel" if stage > 2 else "miss")
        if second:
            v, k = "0x90b007", "sel"
        return [(0, "0x101007", "on"), (1, "", "off"), (None, "", "gap"), (255, v, k),
                (None, "", "gap")]
    if level in (1, 2):
        v = ("0x90c007", "0x90d007")[level - 1]
        written = stage >= level + 2
        k = "new" if stage == level + 2 else ("sel" if written else "miss")
        if second:
            k = "sel"
        return [(0, "", "off"), (None, "", "gap"), (509, "", "off"), (510, "", "off"),
                (511, v if (written or second) else "0", k)]
    if second:
        return [(446, "", "off"), (447, "0x90a007", "on"), (448, "0x90e007", "new"),
                (None, "", "gap"), (511, "", "off")]
    v = "0x90a007" if stage >= 5 else "0"
    k = "new" if stage == 5 else "miss"
    return [(446, "", "off"), (447, v, k), (448, "", "off"), (None, "", "gap"),
            (511, "", "off")]


WRITES = ["0x17f8", "0x90bff8", "0x90cff8", "0x90ddf8"]


def call(va, pa):
    """The call of the loader, at the bottom left."""
    out = [mixed(4, LOW_Y + 16, [("frame/os/loader.c", MONO, MUTED, "normal"),
                                  (" 装载程序时调用：", FONT, MUTED, "normal")], 14)[0]]
    shapes, _, _ = fn(4, LOW_Y + 48, f"vm_map({va}, {pa}, PTE_P|PTE_W|PTE_U)", 15)
    return out + shapes


def allocated(count, second=False):
    """The pages alloc_phys_page gave vm_map for tables, at the bottom right."""
    x = 600
    out = [mixed(x, LOW_Y + 16, [("alloc_phys_page()", MONO, MUTED, "normal"),
                                  (" 分配的页表：", FONT, MUTED, "normal")], 14)[0]]
    for k in range(0 if second else 3):
        cx = x + 78 + k * 156
        if k < count:
            fill, edge = LEVELS[k + 1]
            out.append(rect(cx - 72, LOW_Y + 34, 144, 52, fill, edge, rx=4, width=1.6))
            out.append(mlabel(cx, LOW_Y + 50, NEW[k], 15, INK, "bold"))
            out.append(label(cx, LOW_Y + 72, f"第 {k + 2} 级页表", 13, edge, "bold"))
        else:
            out.append(rect(cx - 72, LOW_Y + 34, 144, 52, "none", LINE, rx=4, width=1.2,
                            dash="5 4"))
    if count == 0:
        out.append(label(x + 78 + 156, LOW_Y + 60, "这一页沿用已分配的页表" if second else "（还没有分配）",
                         14, MUTED))
    return out


def stack_page(addr, hot):
    return dict(addr=addr, rows=[("00 00 00 00", False), ("…", False), ("", False),
                                 ("", False), ("", False)],
                state="plain" if hot else "dim", name="物理页")


def map_scene(n, words, stage, second=False):
    va = NEXT if second else FIRST
    out = caption(n, words)
    out += va_bar(va, (255, 511, 511, 448 if second else 447), "0x000")
    out += memory()
    out += cr3(True)
    centres = {}
    exists = 4 if second else min(stage, 4)
    for level in range(4):
        cx = TABLE_X[level] + TABLE_W / 2
        if level >= exists:
            out += absent(level)
            continue
        out += table_head(cx, HEAD_Y, level, TABLES[level])
        shapes, cent, _ = table(TABLE_X[level], ROW_Y, TABLE_W, rows_for(level, stage, second),
                                RH, level=level)
        out += shapes
        centres[level] = cent
        writes_here = (not second and stage == level + 2) or (second and level == 3) or \
                      (not second and stage == 5 and level == 3)
        if writes_here:
            out += access_tag(cx, TAG_Y, "写", "0x90de00" if second else WRITES[level])
    page_addr = "0x90e000" if second else "0x90a000"
    done = second or stage >= 5
    out += page_box(page_addr, stack_page(page_addr, done)["rows"], "plain" if done else "plain")
    links = []
    for level in range(4):
        if level >= exists:
            break
        idx = (255, 511, 511, 448 if second else 447)[level]
        if level < 3 and (second or stage >= level + 2):
            links.append((level, idx))
        if level == 3 and done:
            links.append((3, idx))
    for level, idx in links:
        out += link(level, centres[level][idx])
    out += call(va, page_addr)
    out += allocated(0 if second else max(0, min(stage, 4) - 1), second)
    return out


def frames():
    yield map_scene(1, [("映射栈的第一页：第 1 级页表的第 255 项缺少 P，后三级页表尚未分配", False)], 1)
    yield map_scene(2, [("物理页 ", False), ("0x90b000", True), (" 成为第 2 级页表，第 1 级的第 255 项指向它", False)], 2)
    yield map_scene(3, [("物理页 ", False), ("0x90c000", True), (" 成为第 3 级页表，第 2 级的第 511 项指向它", False)], 3)
    yield map_scene(4, [("物理页 ", False), ("0x90d000", True), (" 成为第 4 级页表，第 3 级的第 511 项指向它", False)], 4)
    yield map_scene(5, [("第 4 级页表的第 447 项：物理页 ", False), ("0x90a000", True),
                        ("，标志 P W U", False)], 5)
    yield map_scene(6, [("下一页 ", False), ("0x7ffffffc0000", True),
                        ("：沿途的页表都已存在，只写第 4 级页表的第 448 项", False)], 5, second=True)


if __name__ == "__main__":
    save_frames("paging-map", W, H, frames())
