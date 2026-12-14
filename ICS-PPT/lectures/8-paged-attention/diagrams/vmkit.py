"""Shapes shared by the figures of this lecture, on top of svgkit.

The module comes from the virtual-memory lecture, and the roles below are
named for its figures. This lecture renames them in pakit.py (REQ, NEW, MODEL,
META, INTERNAL), and its figure scripts use those names.

One colour per role, in every figure of the deck:

    VIRT    blue     the virtual side: virtual addresses, VPN, virtual pages;
                     the first process when a figure has several
    PHYS    orange   the physical side: physical addresses, PPN, physical pages
    SECOND  green    a second process; also "allowed", "hit"
    HARD    purple   hardware that translates: MMU, TLB
    KERN    grey     kernel data: page tables, kernel structures, disk, files
    BAD     red      invalid, fault, a killed process
    FREE    white    free memory
    PLAIN   white with a dark edge: the processor

Processes are told apart by colour when a figure has several: A blue (VIRT),
B green (SECOND), C purple (THIRD), D orange (PHYS).

A style is a (fill, stroke) pair. Every figure is drawn at the width it has on
the slide, so a font size here is a size on the 1280x720 slide, where the body
text is 22 px: titles and labels are 16 or 17, values inside cells 15 or 16,
and nothing is below 14.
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
THIRD = (FILL_PURPLE, PURPLE)     # a third process, in the figures that have no hardware


def tw(s, size, font=FONT):
    """Rough width of a string: CJK one em, latin 0.55 em, mono 0.6 em."""
    if font == MONO:
        return len(str(s)) * size * MONO_EM
    return sum(1.0 if ord(c) > 0x2e80 else 0.55 for c in str(s)) * size


def label(x, y, s, size=16, fill=INK, weight="normal", anchor="middle", font=FONT):
    """Text whose vertical centre is y (svgkit.text takes the baseline)."""
    return text(x, y + size * 0.36, s, size, fill, weight, anchor, font)


def cell(x, y, w, h, s="", style=FREE, size=16, font=MONO, color=INK, weight="normal",
         width=1.4, rx=2, dash=None):
    """One rectangle with a centred value."""
    out = [rect(x, y, w, h, style[0], style[1], rx=rx, width=width, dash=dash)]
    if s != "":
        out.append(label(x + w / 2, y + h / 2, s, size, color, weight, font=font))
    return out


def node(x, y, w, h, s, style=KERN, size=16, sub=None, font=FONT, weight="bold"):
    """A rounded box for a component (MMU, a process, the disk)."""
    return box(x, y, w, h, s, style[0], style[1], size=size, weight=weight, font=font,
               sub=sub)


def grid(x, y, widths, rows, rh=30, header=None, styles=None, size=15, font=MONO,
         head_size=15, stroke=LINE):
    """A table. rows is a list of lists of strings, header a list or None.

    styles maps a row index, or a (row, column) pair, to a style; the pair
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
            out.append(label(x + w / 2, top + h / 2 + 11, sub, 14, MUTED))
        elif s:
            out.append(label(x + w / 2, top + h / 2, s, size, INK, font=font))
        top += h
    tops.append(top)
    return out, tops


def hstrip(x, y, h, parts, size=16, font=FONT):
    """A horizontal run of memory, left to right; parts as (width, label, style).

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

    Returns (shapes, lefts) like hstrip; the values are monospace.
    """
    return hstrip(x, y, h, parts, size=size, font=MONO)


def badge(x, y, n, color=INK, r=12):
    """A numbered disc marking the order of a step."""
    return [circle(x, y, r, color, color), label(x, y, n, 15, WHITE, "bold")]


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


def save_frames(name, w, h, frames, left=0, top=0):
    """Write name-1.svg ... name-N.svg; every frame has the same canvas."""
    for index, body in enumerate(frames, start=1):
        save(f"{name}-{index}", w, h, body, left=left, top=top)
