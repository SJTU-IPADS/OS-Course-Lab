"""Shapes shared by the figures of this lecture, on top of svgkit.

One colour per role, in every figure of the deck:

    VIRT    blue     the virtual side: virtual addresses, VPN, virtual pages, areas.
                     The memory of a user program: the allocated payload of a heap
                     block. The first process when a figure has several
    PHYS    orange   the physical side: physical addresses, PPN, the physical pages
                     whose owner the figure names, the data in memory, the cache
    SECOND  green    a second process. Also valid, allowed, a hit, success
    HARD    purple   hardware that translates: MMU, TLB, CR3, and the bits it sets
    KERN    grey     kernel data: page tables, kernel structures, disk, files. The
                     bookkeeping of an allocator: a list head, the header of a heap
                     block. The offset bits of an address, which translation keeps
    USED    grey     allocated memory whose owner does not matter, a further process
    BAD     red      invalid, a fault, a conflict, a refused request, a killed process
    FREE    white    free memory, an empty entry
    PLAIN   white with a dark edge: the processor, a register

Processes are told apart by colour when a figure has several: the first is blue
(VIRT), the second green (SECOND), the one that arrives last orange (PHYS), and
any other grey (USED). An arrow has the colour of what travels along it or of
the process it belongs to. A pointer, a step and a copy are INK, and what a
translation leaves unchanged is MUTED. Only a chart uses the hues as series.

A style is a (fill, stroke) pair. Every figure is drawn at the width it has on
the slide, so a font size here is a size on the 1280x720 slide, where the body
text is 22 px. The sizes go by role (CAPTION, TITLE, NOTE, SMALL below), a
value inside a cell is 15 or 16, and nothing is below 14.

Shapes by role: a piece of memory or of a table (a page, an entry, a field, a
block) has square corners, a small object or a box inside a component a radius
of 4, a component (node) 6, a container 8, and a tag is a pill. Every arrow is
2 px wide, every dash is DASH, and a cell that a step has just changed, or that
the figure is about, has the dark edge of hot().
"""

import math

from svgkit import *

VIRT = (FILL_BLUE, BLUE)
PHYS = (FILL_ORANGE, ORANGE)
SECOND = (FILL_GREEN, GREEN)
HARD = (FILL_PURPLE, PURPLE)
KERN = (FILL_GREY, MUTED)
BAD = (FILL_RED, RED)
FREE = (WHITE, LINE)
USED = (FILL_GREY, MUTED)         # allocated memory whose owner does not matter
PLAIN = (WHITE, INK)              # a component with no role of its own: the processor

# Font sizes by role.
CAPTION = 17                      # the line over an animation frame, bold
TITLE = 16                        # the name of a region, a column or a component, bold
NOTE = 15                         # the label of an arrow or a brace, a legend, a tag
SMALL = 14                        # ticks, bit positions, addresses beside a cell, second lines

DASH = "5 4"                      # the one dash pattern
HOT = 2.4                         # outline width of a cell under hot()


def hot(style):
    """The same fill with a dark edge: the cell a step has just changed, or
    the one the figure is about. Draw it HOT wide."""
    return (style[0], INK)


def tw(s, size, font=FONT):
    """Rough width of a string: CJK one em, latin 0.55 em, mono 0.6 em."""
    if font == MONO:
        return len(str(s)) * size * MONO_EM
    return sum(1.0 if ord(c) > 0x2e80 else 0.55 for c in str(s)) * size


def label(x, y, s, size=16, fill=INK, weight="normal", anchor="middle", font=FONT):
    """Text whose vertical centre is y (svgkit.text takes the baseline)."""
    return text(x, y + size * 0.36, s, size, fill, weight, anchor, font)


def title(x, y, s, anchor="middle", font=FONT):
    """The name of a region, a column or a component, with its vertical centre at y."""
    return label(x, y, s, TITLE, INK, "bold", anchor, font)


def caption(x, y, s):
    """The line over an animation frame, starting at x."""
    return label(x, y, s, CAPTION, INK, "bold", "start")


def cell(x, y, w, h, s="", style=FREE, size=16, font=MONO, color=INK, weight="normal",
         width=1.4, rx=0, dash=None):
    """One rectangle with a centred value. Memory and tables keep the square
    corners, a small object or a box inside a component passes rx=4."""
    out = [rect(x, y, w, h, style[0], style[1], rx=rx, width=width, dash=dash)]
    if s != "":
        out.append(label(x + w / 2, y + h / 2, s, size, color, weight, font=font))
    return out


def node(x, y, w, h, s, style=KERN, size=TITLE, sub=None, font=FONT, weight="bold"):
    """A rounded box for a component (MMU, a process, the disk)."""
    return box(x, y, w, h, s, style[0], style[1], size=size, weight=weight, font=font,
               sub=sub)


def grid(x, y, widths, rows, rh=30, header=None, styles=None, size=15, font=MONO,
         head_size=TITLE, stroke=LINE):
    """A table. rows is a list of lists of strings, header a list or None.

    styles maps a row index, or a (row, column) pair, to a style, and the pair
    wins. Returns (shapes, y of the bottom edge). The header row is drawn in
    the UI font on a grey band and is not counted in the row indices.
    """
    out = []
    styles = styles or {}
    top = y
    if header:
        cx = x
        for w, s in zip(widths, header):
            out.append(rect(cx, top, w, rh, FILL_GREY, stroke, rx=0, width=1.2))
            out.append(label(cx + w / 2, top + rh / 2, s, head_size, INK, "bold"))
            cx += w
        top += rh
    for r, row in enumerate(rows):
        cx = x
        for c, (w, s) in enumerate(zip(widths, row)):
            fill, edge = styles.get((r, c), styles.get(r, (WHITE, stroke)))
            strong = (r, c) in styles or r in styles
            out.append(rect(cx, top, w, rh, fill, stroke, rx=0, width=1.2))
            if strong:
                out.append(rect(cx + 1.5, top + 1.5, w - 3, rh - 3, "none", edge, rx=0,
                                width=1.6))
            if s != "":
                out.append(label(cx + w / 2, top + rh / 2, s, size, INK,
                                 "bold" if strong else "normal", font=font))
            cx += w
        top += rh
    return out, top


def vstrip(x, y, w, parts, size=16, font=FONT):
    """A vertical run of memory, top to bottom.

    parts is a list of (height, label, style) or (height, label, style, sub).
    Returns (shapes, tops): tops[i] is the y of part i, tops[-1] the bottom.
    """
    out, tops, top = [], [], y
    for part in parts:
        h, s, style = part[:3]
        sub = part[3] if len(part) > 3 else None
        tops.append(top)
        out.append(rect(x, top, w, h, style[0], style[1], rx=0, width=1.4))
        if s and sub:
            out.append(label(x + w / 2, top + h / 2 - 9, s, size, INK, font=font))
            out.append(label(x + w / 2, top + h / 2 + 11, sub, SMALL, MUTED))
        elif s:
            out.append(label(x + w / 2, top + h / 2, s, size, INK, font=font))
        top += h
    tops.append(top)
    return out, tops


def hstrip(x, y, h, parts, size=16, font=FONT):
    """A horizontal run of memory, left to right, with parts as (width, label, style).

    Returns (shapes, lefts): lefts[i] is the x of part i, lefts[-1] the right end.
    """
    out, lefts, left = [], [], x
    for w, s, style in parts:
        lefts.append(left)
        out.append(rect(left, y, w, h, style[0], style[1], rx=0, width=1.4))
        if s:
            out.append(label(left + w / 2, y + h / 2, s, size, INK, font=font))
        left += w
    lefts.append(left)
    return out, lefts


def fields(x, y, parts, h=40, size=16):
    """An address cut into fields. parts is a list of (width, value, style).

    Returns (shapes, lefts) like hstrip. The values are monospace.
    """
    return hstrip(x, y, h, parts, size=size, font=MONO)


def tag(x, y, s, style, size=NOTE, font=FONT, pad=10, h=26, anchor="middle"):
    """A small filled label centred on (x, y). anchor moves the box, not the text."""
    w = tw(s, size, font) + 2 * pad
    left = {"middle": x - w / 2, "start": x, "end": x - w}[anchor]
    return [rect(left, y - h / 2, w, h, style[0], style[1], rx=h / 2, width=1.4),
            label(left + w / 2, y, s, size, INK, "bold", font=font)]


def flow(x1, y, x2, s="", color=INK, size=NOTE, font=FONT, below=False, sub=None,
         dash=None, width=2):
    """A horizontal arrow with a label over its middle (under it when below).

    sub is a second, monospace line: the value that travels (an address).
    """
    out = [arrow(x1, y, x2, y, color, width, dash=dash)]
    mid = (x1 + x2) / 2
    if below:
        if s:
            out.append(label(mid, y + 16, s, size, color, font=font))
        if sub:
            out.append(label(mid, y + 16 + (18 if s else 0), sub, SMALL, color, font=MONO))
    else:
        if sub:
            out.append(label(mid, y - 13, sub, SMALL, color, font=MONO))
        if s:
            out.append(label(mid, y - 14 - (17 if sub else 0), s, size, color, font=font))
    return out


def badge(x, y, n, color=INK, r=12):
    """A numbered disc marking the order of a step."""
    return [circle(x, y, r, color, color), label(x, y, n, NOTE, WHITE, "bold")]


def swatch(x, y, style, s, side=18):
    """One entry of a legend of fills: a square at (x, y) and its meaning.
    Returns (shapes, x where the next entry may start)."""
    return (cell(x, y, side, side, "", style, rx=2)
            + [label(x + side + 8, y + side / 2, s, NOTE, INK, anchor="start")],
            x + side + 8 + tw(s, NOTE) + 28)


def key(x, y, color, parts, dash=None, length=28, width=2):
    """One entry of a legend of lines: a stroke at height y, drawn as the line
    it stands for, and its meaning as (text, font) pieces. Returns (shapes, x
    where the next entry may start)."""
    start = x + length + 8
    pieces = [(s, font, INK, "normal") for s, font in parts]
    return ([line(x, y, x + length, y, color, width, dash=dash)]
            + label_line(start, y + NOTE * 0.36, pieces, NOTE),
            start + sum(tw(s, NOTE, font) for s, font in parts) + 28)


def curve(x1, y1, x2, y2, color=INK, bend=30, width=2, dash=None):
    """An arrow bent sideways by `bend` pixels (positive bends to the left of travel)."""
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    norm = math.hypot(dx, dy) or 1
    cx, cy = mx + dy / norm * bend, my - dx / norm * bend
    return path(f"M {x1:.1f} {y1:.1f} Q {cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}", color, width,
                dash=dash)


def cross(x, y, r=9, color=RED, width=3):
    """A cross for a request that fails or a page that is not there."""
    return [line(x - r, y - r, x + r, y + r, color, width),
            line(x - r, y + r, x + r, y - r, color, width)]


def disk(x, y, w, h, s, style=KERN, size=16):
    """A cylinder: storage on disk."""
    ry = 9
    fill, edge = style
    return [f'<path d="M {x:.1f} {y + ry:.1f} L {x:.1f} {y + h - ry:.1f} '
            f'A {w / 2:.1f} {ry} 0 0 0 {x + w:.1f} {y + h - ry:.1f} L {x + w:.1f} {y + ry:.1f}" '
            f'fill="{fill}" stroke="{edge}" stroke-width="1.6"/>',
            f'<ellipse cx="{x + w / 2:.1f}" cy="{y + ry:.1f}" rx="{w / 2:.1f}" ry="{ry}" '
            f'fill="{fill}" stroke="{edge}" stroke-width="1.6"/>',
            label(x + w / 2, y + h / 2 + 5, s, size, INK, "bold")]


def pager(x, y, pitch, h, w, items):
    """A column of physical pages. items: (label, sub, style), one per row."""
    out = []
    for index, (name, sub, style) in enumerate(items):
        top = y + index * pitch
        out.append(rect(x, top, w, h, style[0], style[1], rx=0, width=1.4))
        if sub:
            out.append(label(x + w / 2, top + h / 2 - 9, name, 16, INK, font=MONO))
            out.append(label(x + w / 2, top + h / 2 + 11, sub, 14, MUTED,
                             font=MONO if sub.startswith("value") else FONT))
        else:
            out.append(label(x + w / 2, top + h / 2, name, 16, INK, font=MONO))
    return out


def save_frames(name, w, h, frames, left=0, top=0):
    """Write name-1.svg ... name-N.svg. Every frame has the same canvas."""
    for index, body in enumerate(frames, start=1):
        save(f"{name}-{index}", w, h, body, left=left, top=top)
