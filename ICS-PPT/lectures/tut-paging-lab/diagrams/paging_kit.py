"""Shared parts of the figures of this lecture (lab 3 of mini-cpu, paging).

Every figure draws the same entity in the same colour. From tut-cache-lab:
the cache is light blue with a blue outline, memory green, a line moved to
or from DRAM red. A function the student writes is a dark pill with white
mono text, a framework function a white box with a grey outline, a file a
panel headed by its path.

From 7-vm: a page table is a column of grey-edged white entries, CR3 and
the MMU with its TLB are purple, and the offset of an address is grey.

New here: the four levels of the page tables have one colour each, the
index of the level in a virtual address and the entry it selects alike:
level 1 pink, 2 brown, 3 teal, 4 orange (LEVELS). Bits 63..48 of a virtual
address, which belong to no index, are white.

A read of an entry through the cache is a light-blue tag, 读 and the
physical address of the entry, a write a light-blue tag 写: one line of
mini-cpu --memtrace each. The figures print only addresses and entries
recorded from runs of the reference implementation in
build/scratch-pagingdeck/mini-cpu (see the opening comment of pages.py).
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import svgkit
from svgkit import _marker  # noqa: F401
from svgkit import (BLUE, BROWN, FADE, FILL_BLUE, FILL_BROWN, FILL_GREEN, FILL_GREY,  # noqa: F401
                    FILL_ORANGE, FILL_PINK, FILL_PURPLE, FILL_RED, FILL_TEAL, FONT, GIVEN,
                    GREEN, INK, LINE, MONO, MONO_EM, MUTED, ORANGE, PINK, PURPLE, RED, TEAL,
                    WHITE, arrow, brace, circle, elbow, label_line, line, mono, path, rect,
                    text)

LEVELS = [(FILL_PINK, PINK), (FILL_BROWN, BROWN), (FILL_TEAL, TEAL), (FILL_ORANGE, ORANGE)]
OFFSET = (FILL_GREY, MUTED)
HIGH = (WHITE, LINE)                    # bits 63..48 of a virtual address
CACHE = (FILL_BLUE, BLUE)
MEM = (FILL_GREEN, GREEN)
HW = (FILL_PURPLE, PURPLE)              # the MMU, its TLB, CR3
BAD = (FILL_RED, RED)


def save(name, w, h, body, left=0, top=0):
    svgkit.save(name, w, h, body, left=left, top=top)


def save_frames(name, w, h, frames):
    for k, body in enumerate(frames, 1):
        save(f"{name}-{k}", w, h, body)


def width_of(s, size, font=FONT):
    if font == MONO:
        return len(str(s)) * size * MONO_EM
    return sum(1.0 if ord(c) > 0x2e80 else 0.55 for c in str(s)) * size


def label(x, y, s, size=16, fill=INK, weight="normal", anchor="middle", font=FONT):
    """Text whose vertical centre is y."""
    return text(x, y + size * 0.36, s, size, fill, weight, anchor, font)


def mlabel(x, y, s, size=15, fill=INK, weight="normal", anchor="middle"):
    return label(x, y, s, size, fill, weight, anchor, MONO)


def mixed(x, y, parts, size=15, anchor="start"):
    """One line of (text, font, fill, weight) pieces, vertical centre y.

    One <text> with a <tspan> per piece, so that the browser lays the
    pieces out one after another whatever the widths of the faces."""
    spans = "".join(f'<tspan font-family="{font}" fill="{fill}" font-weight="{weight}">'
                    f'{svgkit.esc(s)}</tspan>' for s, font, fill, weight in parts)
    first = parts[0]
    return [f'<text x="{x:.1f}" y="{y + size * 0.36:.1f}" font-family="{first[1]}" '
            f'font-size="{size}" fill="{first[2]}" text-anchor="{anchor}" '
            f'xml:space="preserve">{spans}</text>']


def mixed_width(parts, size=15):
    return sum(width_of(s, size, font) for s, font, _, _ in parts)


def _pill(x, y, name, size, anchor, h, fill, edge, tone, weight, rx, pad=18):
    h = h or size + 11
    w = width_of(name, size, MONO) + pad
    x0 = {"start": x, "middle": x - w / 2, "end": x - w}[anchor]
    out = [rect(x0, y - h / 2, w, h, fill, edge, rx=rx if rx is not None else h / 2, width=1.3),
           mono(x0 + w / 2, y + size * 0.35, name, size, tone, weight, anchor="middle")]
    return out, x0, x0 + w


def fn(x, y, name, size=15, anchor="start", h=None):
    """A function the student writes: a dark pill, centred on y."""
    return _pill(x, y, name, size, anchor, h, INK, INK, WHITE, "bold", None)


def lab_fn(x, y, name, size=15, anchor="start", h=None):
    """A function of an earlier lab (cache.c of lab 2): a dark-edged white pill."""
    return _pill(x, y, name, size, anchor, h, WHITE, INK, INK, "bold", None)


def frame_fn(x, y, name, size=15, anchor="start", h=None, fill=WHITE):
    """A function of the framework: a white box with a grey outline."""
    return _pill(x, y, name, size, anchor, h, fill, MUTED, INK, "normal", 4, pad=16)


def pill_width(name, size=15):
    return width_of(name, size, MONO) + 18


def chip(x, y, s, kind="frame", size=13):
    """A small tag naming whose file a panel is, centred on (x, y)."""
    w = width_of(s, size) + 14
    fill, edge, tone = {"student": (INK, INK, WHITE), "lab": (WHITE, INK, INK),
                        "frame": (FILL_GREY, MUTED, MUTED),
                        "mem": (WHITE, GREEN, GREEN)}[kind]
    return [rect(x - w / 2, y - 10, w, 20, fill, edge, rx=10, width=1.1),
            text(x, y + size * 0.36, s, size, tone, "bold")]


def panel(x, y, w, h, path_, kind="frame", title=None, chip_label=None, title_size=17):
    """A file: a rounded box headed by its path in mono, an optional bold title.

    kind: frame (grey outline), student (dark, thick), lab (dark), mem (green)."""
    edge, width = {"frame": (MUTED, 1.6), "student": (INK, 2.6), "lab": (INK, 1.8),
                   "mem": (GREEN, 2.0)}[kind]
    tone = GREEN if kind == "mem" else MUTED
    out = [rect(x, y, w, h, WHITE, edge, rx=8, width=width)]
    if path_:
        out.append(mono(x + w / 2, y + 27, path_, 14, tone, "normal", anchor="middle"))
    if title:
        out.append(text(x + w / 2, y + 52, title, title_size, GREEN if kind == "mem" else INK,
                        "bold"))
    if chip_label:
        out += chip(x + w / 2, y, chip_label, kind)
    return out


def legend(x, y, items, size=14, gap=22):
    """A row of (kind, label), vertical centre y. kind: fn, lab, frame, cache,
    mem, table, hw."""
    out = []
    for kind, s in items:
        if kind == "fn":
            out.append(rect(x, y - 8.5, 26, 17, INK, INK, rx=8.5, width=1.2))
        elif kind == "lab":
            out.append(rect(x, y - 8.5, 26, 17, WHITE, INK, rx=8.5, width=1.4))
        elif kind == "frame":
            out.append(rect(x, y - 8.5, 26, 17, WHITE, MUTED, rx=3, width=1.2))
        elif kind == "cache":
            out.append(rect(x, y - 8.5, 26, 17, FILL_BLUE, BLUE, rx=8.5, width=1.4))
        elif kind == "mem":
            out.append(rect(x, y - 8.5, 26, 17, FILL_GREEN, GREEN, rx=0, width=1.4))
        elif kind == "table":
            out.append(rect(x, y - 8.5, 26, 17, WHITE, MUTED, rx=0, width=1.4))
        elif kind == "hw":
            out.append(rect(x, y - 8.5, 26, 17, FILL_PURPLE, PURPLE, rx=3, width=1.4))
        out.append(label(x + 34, y, s, size, MUTED, anchor="start"))
        x += 34 + width_of(s, size) + gap
    return out


def legend_width(items, size=14, gap=22):
    return sum(34 + width_of(s, size) + gap for _, s in items) - gap


# ------------------------------------------------------------ addresses

def bar(x, y, parts, h=44, small=13, big=17, ticks=True):
    """An address cut into fields, left to right.

    parts: (width, name, value, style, bit) per field: name a small line
    above the value (or ""), bit the number of its highest bit, printed
    over its left edge. The last field also prints bit 0 at its right end.
    Returns (shapes, lefts), lefts[-1] being the right end."""
    out, lefts, cx = [], [], x
    for w, name, value, style, bit in parts:
        lefts.append(cx)
        fill, edge = style
        out.append(rect(cx, y, w, h, fill, edge, rx=0, width=1.6))
        tone = MUTED if style in (HIGH, OFFSET) else edge
        if name:
            out.append(label(cx + w / 2, y + 13, name, small, tone))
            out.append(mlabel(cx + w / 2, y + h - 13, value, big, tone, "bold"))
        else:
            out.append(mlabel(cx + w / 2, y + h / 2, value, big, tone, "bold"))
        if ticks and bit is not None:
            out.append(mono(cx + 3, y - 7, str(bit), 13, MUTED))
        cx += w
    lefts.append(cx)
    if ticks:
        out.append(mono(cx - 3, y - 7, "0", 13, MUTED, anchor="end"))
    return out, lefts


def va_parts(indices, offset, widths, huge=False):
    """The fields of a virtual address: bits 63..48, the indices, the offset."""
    hw, lw, ow = widths
    parts = [(hw, "不属于下标", "0x0000", HIGH, 63)]
    for k, idx in enumerate(indices):
        parts.append((lw, f"第 {k + 1} 级下标", str(idx), LEVELS[k], 47 - 9 * k))
    parts.append((ow, "大页内偏移" if huge else "页内偏移", offset, OFFSET,
                  20 if huge else 11))
    return parts


# ------------------------------------------------------------ page tables

def table(x, y, w, rows, rh=24, level=None, idx_w=40, size=14, edge=MUTED):
    """A page table, a 4 KiB physical page of 512 entries, drawn as a column.

    rows: one per drawn row, (index, value, kind). index None draws a gap
    (⋮). kind: "off" an entry with no meaning here (white, value grey),
    "sel" the entry the walk selects (the colour of level), "new" an entry
    just written (the colour of level, dark edge), "bad" an entry without
    PTE_P that a walk ran into (red). The index is printed left of the row,
    inside the column.
    Returns (shapes, {index: row centre y}, bottom)."""
    out, centres = [], {}
    fill_l, edge_l = LEVELS[level] if level is not None else (FILL_GREY, MUTED)
    top = y
    for idx, value, kind in rows:
        if idx is None:
            out.append(rect(x, top, w, rh, WHITE, LINE, rx=0, width=1.0))
            out.append(label(x + w / 2, top + rh / 2 - 1, "⋮", 15, MUTED))
            top += rh
            continue
        fill, stroke, tone, weight = WHITE, LINE, MUTED, "normal"
        if kind in ("sel", "new"):
            fill, stroke, tone, weight = fill_l, edge_l, INK, "bold"
        elif kind == "bad":
            fill, stroke, tone, weight = FILL_RED, RED, RED, "bold"
        elif kind == "miss":
            stroke, tone = edge_l, edge_l
        elif kind == "on":
            tone = INK
        out.append(rect(x, top, w, rh, fill, LINE, rx=0, width=1.0))
        out.append(mlabel(x + idx_w / 2, top + rh / 2, str(idx), 13,
                          edge_l if kind in ("sel", "new", "miss") else MUTED,
                          "bold" if kind in ("sel", "new", "miss") else "normal"))
        out.append(line(x + idx_w, top, x + idx_w, top + rh, LINE, 1.0))
        if value != "":
            out.append(mlabel(x + idx_w + (w - idx_w) / 2, top + rh / 2, value, size, tone,
                              weight))
        if kind in ("sel", "new", "bad"):
            out.append(rect(x + 1, top + 1, w - 2, rh - 2, "none", stroke if kind != "new" else INK,
                            rx=0, width=2.2 if kind == "new" else 1.8))
        elif kind == "miss":
            out.append(rect(x + 1.5, top + 1.5, w - 3, rh - 3, "none", stroke, rx=0, width=1.8,
                            dash="4 3"))
        centres[idx] = top + rh / 2
        top += rh
    out.append(rect(x, y, w, top - y, "none", edge, rx=0, width=1.4))
    return out, centres, top


def table_head(cx, y, level, addr, name=None, dim=False):
    """The two lines over a table: 第 k 级页表 and its physical address."""
    fill, edge = LEVELS[level]
    tone = MUTED if dim else edge
    return [label(cx, y, name or f"第 {level + 1} 级页表", 14, tone, "bold"),
            mlabel(cx, y + 18, addr, 14, MUTED if dim else INK)]


def access_tag(cx, y, verb, addr, size=14, anchor="middle"):
    """One access through the cache: 读 or 写 and a physical address, a light-blue pill."""
    parts = [(verb + " ", FONT, BLUE, "bold"), (addr, MONO, BLUE, "bold")]
    w = mixed_width(parts, size) + 18
    x0 = {"middle": cx - w / 2, "start": cx, "end": cx - w}[anchor]
    return [rect(x0, y - 12, w, 24, FILL_BLUE, BLUE, rx=12, width=1.3)] + mixed(
        x0 + w / 2, y, parts, size, "middle")


def tag(cx, y, s, style, size=14, font=FONT, h=24, pad=10, weight="bold", tone=None):
    fill, edge = style
    w = width_of(s, size, font) + 2 * pad
    return [rect(cx - w / 2, y - h / 2, w, h, fill, edge, rx=h / 2, width=1.4),
            label(cx, y, s, size, tone or edge, weight, font=font)]


def cross(x, y, r=9, color=RED, width=3):
    return [line(x - r, y - r, x + r, y + r, color, width),
            line(x - r, y + r, x + r, y - r, color, width)]


# ------------------------------------------------------------ the TLB

def tlb(x, y, w, entries, cols=(150, 150), rows=3, rh=24, title="TLB", hot=None, size=14,
        note=None):
    """The TLB: a purple box of entries, 虚拟页 | 物理页 | 标志 (| 大小 when
    the entries carry a size). entries: list of tuples of strings. hot: {row:
    colour} frames a row (green a hit, red a miss). The organisation of the
    TLB is the student's: the drawing has no sets or ways."""
    heads = ["虚拟页", "物理页", "标志"] + (["大小"] if entries and len(entries[0]) > 3 else [])
    out = [rect(x, y, w, 34 + rh * (rows + 1) + 10, FILL_PURPLE, PURPLE, rx=6, width=1.6),
           label(x + 14, y + 17, title, 16, PURPLE, "bold", "start")]
    if note:
        out.append(label(x + w - 14, y + 17, note, 13, MUTED, anchor="end"))
    widths = list(cols) + [w - 20 - sum(cols)]
    if len(heads) == 4:
        widths = list(cols) + [w - 20 - sum(cols) - 70, 70]
    top = y + 34
    cx = x + 10
    for wd, h in zip(widths, heads):
        out.append(rect(cx, top, wd, rh, FILL_GREY, LINE, rx=0, width=1.0))
        out.append(label(cx + wd / 2, top + rh / 2, h, 13, MUTED, "bold"))
        cx += wd
    hot = hot or {}
    for r in range(rows):
        ry = top + rh * (r + 1)
        cx = x + 10
        entry = entries[r] if r < len(entries) else None
        for c, wd in enumerate(widths):
            out.append(rect(cx, ry, wd, rh, WHITE, LINE, rx=0, width=1.0))
            if entry is not None and c < len(entry):
                font = FONT if c == 3 else MONO
                out.append(label(cx + wd / 2, ry + rh / 2, entry[c], size, INK,
                                 font=font))
            cx += wd
        if r in hot:
            out.append(rect(x + 9, ry - 1, sum(widths) + 2, rh + 2, "none", hot[r], rx=2,
                            width=2.6))
    if not entries:
        out.append(label(x + 10 + sum(widths) / 2, top + rh * 2 + rh / 2, "空", 15, MUTED))
    return out, top + rh * (rows + 1) + 10


def counters(x, y, values, w=210, rh=26, hot=()):
    """The counters of frame/cpu/cr3.c: name and value per row."""
    out = []
    for k, (name, value) in enumerate(values):
        ry = y + k * (rh + 6)
        on = name in hot
        col = {"tlb_hits": GREEN, "tlb_misses": RED, "page_faults": RED}.get(name, INK)
        out.append(rect(x, ry, w, rh, WHITE if on else FILL_GREY, col if on else LINE, rx=4,
                        width=2 if on else 1.2))
        out.append(mono(x + 10, ry + rh / 2 + 5, name, 14, INK if on else MUTED,
                        "bold" if on else "normal"))
        out.append(mono(x + w - 10, ry + rh / 2 + 5, str(value), 14, col if on else MUTED,
                        "bold", anchor="end"))
    return out
