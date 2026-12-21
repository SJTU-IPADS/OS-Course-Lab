#!/usr/bin/env python3
"""The walk of one translation through the four levels, step by step.

The example is the first instruction of every guest program, _start in
guest/start.S, run as mini-cpu guest/stride: the fetch at 0x401000 is the
first translation after power-on, when the TLB is empty. Its indices are
0, 0, 2 and 1. The tables and the entries are those of the run (recorded
from dram.img and mini-cpu --memtrace in build/scratch-pagingdeck): the
root at 0x1000, the tables of levels 2 to 4 at 0x101000, 0x102000 and
0x103000, the code at the physical page 0x104000. The entry of level 4,
0x104025, has PTE_A already: the loader looked the page up with
mmu_translate while it loaded the program, and the walk writes no entry.

scene() draws one state of the machine on the canvas every walk figure of
the lecture shares: the caption, the virtual address cut into its fields,
the tables in physical memory under the fields that index them, the data
page under the offset, then the TLB, the counters of frame/cpu/cr3.c and
the physical address. paging_tlb.py, paging_map.py and paging_huge.py
draw their frames with it.
Run this script to refresh ../assets/paging-walk-1.svg ... paging-walk-6.svg.
"""

from paging_kit import *

W, H = 1080, 452
CAP_Y = 14
BAR_Y, BAR_H = 46, 44
HIGH_W, FIELD_W, OFF_W = 92, 168, 166
BAR_X = 135
FIELD_X = [BAR_X + HIGH_W + FIELD_W * k for k in range(4)]       # left edges of the indices
OFF_X = FIELD_X[3] + FIELD_W
TABLE_W = 144
TABLE_X = [fx + (FIELD_W - TABLE_W) / 2 for fx in FIELD_X]
PAGE_W = 132
PAGE_X = OFF_X + (OFF_W - PAGE_W) / 2
HEAD_Y = 126
ROW_Y, RH = 156, 24
TAG_Y = 300
MEM_X0, MEM_Y0, MEM_X1, MEM_Y1 = TABLE_X[0] - 10, 106, W - 10, 318
LOW_Y = 332                                                       # the band of the TLB


def caption(n, words):
    parts = []
    if n is not None:
        parts.append((f"第 {n} 步  ", FONT, MUTED, "bold"))
    parts += [(s, MONO if mono_ else FONT, INK, "bold") for s, mono_ in words]
    return mixed(0, CAP_Y, parts, 16)


def va_bar(va, indices, offset, huge=False):
    """The virtual address: its value at the left, then the fields. A huge
    page has three indices, and the offset takes the place of the fourth."""
    out = [label(BAR_X - 10, BAR_Y + 13, "虚拟地址", 14, MUTED, "bold", "end"),
           mlabel(BAR_X - 10, BAR_Y + BAR_H - 13, va, 14, INK, "bold", "end")]
    if huge:
        parts = va_parts(indices, offset, (HIGH_W, FIELD_W, FIELD_W + OFF_W), huge=True)
    else:
        parts = va_parts(indices, offset, (HIGH_W, FIELD_W, OFF_W))
    shapes, _ = bar(BAR_X, BAR_Y, parts, BAR_H)
    return out + shapes


def memory():
    return [rect(MEM_X0, MEM_Y0, MEM_X1 - MEM_X0, MEM_Y1 - MEM_Y0, "none", GREEN, rx=10,
                 width=1.6, dash="6 4")] + chip(MEM_X1 - 70, MEM_Y0, "物理内存", "mem")


def cr3(on=True, value="0x1000"):
    x = TABLE_X[0]
    cx = BAR_X + HIGH_W / 2 - 8
    y = ROW_Y + RH / 2
    out = tag(cx - 10, y, "CR3", HW if on else (WHITE, LINE), font=MONO, size=14,
              tone=PURPLE if on else MUTED)
    out.append(mlabel(cx - 10, y + 24, value, 13, PURPLE if on else MUTED))
    out.append(arrow(cx + 16, y, x - 3, y, PURPLE if on else LINE, 2))
    return out


def page_box(addr, rows=None, state="plain", name="物理页", x=None, w=None):
    """The data page under the offset: a green 4 KiB physical page."""
    x = PAGE_X if x is None else x
    w = PAGE_W if w is None else w
    on = state != "dim"
    out = [label(x + w / 2, HEAD_Y, name, 14, GREEN if on else MUTED, "bold"),
           mlabel(x + w / 2, HEAD_Y + 18, addr, 14, INK if on else MUTED)]
    rows = rows or []
    n = 5
    out.append(rect(x, ROW_Y, w, RH * n, FILL_GREEN if on else WHITE, GREEN if on else LINE,
                    rx=0, width=1.4))
    for k, (s, hot) in enumerate(rows):
        y = ROW_Y + RH * k
        if hot:
            out.append(rect(x + 3, y + 3, w - 6, RH - 6, WHITE, INK, rx=2, width=1.6))
        out.append(mlabel(x + w / 2, y + RH / 2, s, 13, INK if hot else MUTED,
                          "bold" if hot else "normal"))
    return out


def link(level, row_y, to_y=None, color=None):
    """The entry of one level points at the table of the next."""
    x0 = TABLE_X[level] + TABLE_W
    x1 = TABLE_X[level + 1] if level < 3 else PAGE_X
    y1 = to_y if to_y is not None else ROW_Y + 8
    return [arrow(x0 + 2, row_y, x1 - 3, y1, color or LEVELS[level][1], 2)]


def pa_bar(page, offset, x0=None, split=None, huge=False):
    """The physical address: the page from the entry, the offset from va."""
    split = OFF_X if split is None else split
    x0 = FIELD_X[3] if x0 is None else x0
    y = LOW_Y + 22
    out = [label((x0 + OFF_X + OFF_W) / 2, LOW_Y + 4, "物理地址", 14, MUTED, "bold")]
    out += [rect(x0, y, split - x0, 40, FILL_GREEN, GREEN, rx=0, width=1.6),
            label((x0 + split) / 2, y + 12, "大页的起始地址" if huge else "物理页", 13, GREEN),
            mlabel((x0 + split) / 2, y + 28, page, 16, INK, "bold"),
            rect(split, y, OFF_X + OFF_W - split, 40, FILL_GREY, MUTED, rx=0, width=1.6),
            label((split + OFF_X + OFF_W) / 2, y + 12, "大页内偏移" if huge else "页内偏移", 13,
                  MUTED),
            mlabel((split + OFF_X + OFF_W) / 2, y + 28, offset, 16, INK, "bold")]
    return out


def scene(n, words, va, indices, offset, tables, page=None, links=(), tlb_rows=(),
          tlb_hot=None, counts=None, hot_counts=(), pa=None, extra=None, huge=False,
          cr3_on=True, tlb_cols=(150, 150)):
    """One state of the machine.

    tables: per level, None (not drawn) or dict(addr=, rows=, tag=(verb, addr), dim=,
    head=); page: dict(addr=, rows=, state=, name=, x=, w=); links: (level, index of
    the entry) pairs; tlb_rows: entries of the TLB; counts: (hits, misses, faults);
    pa: (page, offset) of the physical address; huge: the address has three
    indices and the physical address a 21-bit offset."""
    out = caption(n, words)
    out += va_bar(va, indices, offset, huge)
    out += memory()
    out += cr3(cr3_on)
    centres = {}
    for level, spec in enumerate(tables):
        if spec is None:
            continue
        cx = TABLE_X[level] + TABLE_W / 2
        out += table_head(cx, HEAD_Y, level, spec["addr"], dim=spec.get("dim", False),
                          name=spec.get("head"))
        shapes, cent, bottom = table(TABLE_X[level], ROW_Y, TABLE_W, spec["rows"], RH,
                                     level=level)
        if spec.get("dim"):
            shapes = [f'<g opacity="{FADE}">'] + shapes + ["</g>"]
        out += shapes
        centres[level] = cent
        if spec.get("tag"):
            verb, addr = spec["tag"]
            out += access_tag(cx, TAG_Y, verb, addr)
    if page:
        out += page_box(page["addr"], page.get("rows"), page.get("state", "plain"),
                        page.get("name", "物理页"), page.get("x"), page.get("w"))
        if page.get("tag"):
            verb, addr = page["tag"]
            px = page.get("x", PAGE_X) + page.get("w", PAGE_W) / 2
            out += access_tag(px, TAG_Y, verb, addr)
    for level, idx in links:
        out += link(level, centres[level][idx])
    shapes, _ = tlb(4, LOW_Y, 470, list(tlb_rows), cols=tlb_cols, rows=2, hot=tlb_hot,
                    note="结构由你选择")
    out += shapes
    if counts is not None:
        hits, misses, faults = counts
        out += counters(494, LOW_Y + 10, [("tlb_hits", hits), ("tlb_misses", misses),
                                          ("page_faults", faults)], w=214, hot=hot_counts)
    if pa and huge:
        out += pa_bar(pa[0], pa[1], x0=FIELD_X[2], split=FIELD_X[3], huge=True)
    elif pa:
        out += pa_bar(*pa)
    if extra:
        out += extra
    return out


# ------------------------------------------------------------ the walk of 0x401000

VA, IDX, OFF = "0x401000", (0, 0, 2, 1), "0x000"


def rows_l1(sel):
    return [(0, "0x101007", "sel" if sel else "off"), (1, "", "off"), (None, "", "gap"),
            (255, "0x90b007", "off"), (None, "", "gap")]


def rows_l2(sel):
    return [(0, "0x102007", "sel" if sel else "off"), (1, "", "off"), (2, "", "off"),
            (None, "", "gap"), (511, "", "off")]


def rows_l3(sel):
    return [(1, "", "off"), (2, "0x103007", "sel" if sel else "off"),
            (3, "0x107007", "off"), (None, "", "gap"), (511, "", "off")]


def rows_l4(sel):
    return [(0, "0x100025", "off"), (1, "0x104025", "sel" if sel else "off"),
            (2, "0x105025", "off"), (None, "", "gap"), (511, "", "off")]


CODE = [("48 8b 3c 24", True), ("48 8d 74 24", False), ("08 48 83 e4", False), ("…", False),
        ("", False)]


def walk_tables(done):
    """The four tables, the first `done` of them read."""
    specs = []
    tags = [("读", "0x1000"), ("读", "0x101000"), ("读", "0x102010"), ("读", "0x103008")]
    for level, (rows, addr) in enumerate(((rows_l1, "0x1000"), (rows_l2, "0x101000"),
                                          (rows_l3, "0x102000"), (rows_l4, "0x103000"))):
        read = level < done
        specs.append(dict(addr=addr, rows=rows(read), tag=tags[level] if read else None))
    return specs


def frames():
    tables = walk_tables(0)
    yield scene(1, [("取指 ", False), ("0x401000", True), ("：TLB 为空，缺失，从 CR3 开始遍历", False)],
                VA, IDX, OFF, tables, page=dict(addr="0x104000", state="dim"),
                tlb_rows=(), counts=(0, 1, 0), hot_counts=("tlb_misses",))
    yield scene(2, [("第 1 级页表的第 0 项：第 2 级页表在 ", False), ("0x101000", True)],
                VA, IDX, OFF, walk_tables(1), page=dict(addr="0x104000", state="dim"),
                links=((0, 0),), counts=(0, 1, 0))
    yield scene(3, [("第 2 级页表的第 0 项：第 3 级页表在 ", False), ("0x102000", True)],
                VA, IDX, OFF, walk_tables(2), page=dict(addr="0x104000", state="dim"),
                links=((0, 0), (1, 0)), counts=(0, 1, 0))
    yield scene(4, [("第 3 级页表的第 2 项：第 4 级页表在 ", False), ("0x103000", True)],
                VA, IDX, OFF, walk_tables(3), page=dict(addr="0x104000", state="dim"),
                links=((0, 0), (1, 0), (2, 2)), counts=(0, 1, 0))
    yield scene(5, [("第 4 级页表的第 1 项：物理页 ", False), ("0x104000", True),
                    ("，标志 P U A，装载时已置 A", False)],
                VA, IDX, OFF, walk_tables(4), page=dict(addr="0x104000", rows=CODE),
                links=((0, 0), (1, 0), (2, 2), (3, 1)), counts=(0, 1, 0),
                pa=("0x104000", "0x000"))
    yield scene(6, [("TLB 记下这一页的翻译，CPU 经缓存读物理地址 ", False), ("0x104000", True),
                    (" 处的指令", False)],
                VA, IDX, OFF, walk_tables(4),
                page=dict(addr="0x104000", rows=CODE, tag=("读", "0x104000")),
                links=((0, 0), (1, 0), (2, 2), (3, 1)),
                tlb_rows=[("0x401000", "0x104000", "P U A")], tlb_hot={0: INK},
                counts=(0, 1, 0), pa=("0x104000", "0x000"))


if __name__ == "__main__":
    save_frames("paging-walk", W, H, frames())
