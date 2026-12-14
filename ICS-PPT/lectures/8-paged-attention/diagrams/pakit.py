"""Shapes shared by the figures of this lecture, on top of svgkit and vmkit.

One colour per role, in every figure of the deck:

    REQ[0]  blue     request (sequence) A: its tokens and its KV cache. Where a
                     figure does not tell requests apart: the KV cache that
                     holds tokens, the system under study in a chart
    REQ[1]  green    request B
    REQ[2]  purple   request C
    NEW     orange   the token processed in this step: its q, k, v; the row a
                     step changes; the outline round what the page points at
    MODEL   white with a dark edge: the model, the GPU's compute units
    META    grey     bookkeeping: block tables, the free-block list, weights, RAM
    USED    grey     memory of no single owner: a shared prefix, the rest of a
                     bar, the baseline systems of a chart
    FREE    white    free memory, empty slots
    RESERVED         white, dashed edge in the owner's colour: slots held for later
    INTERNAL red     internal fragmentation: slots that are never used. Red
                     also marks what fails or is dropped (a cross)

The samples of one request share its colour. Two processes of
an operating system are blue and green, like two requests.

A KV cache slot is drawn as a cell holding the word of its token, in the
colour of the request that owns it. A physical block is a row of B slots with
a dark outline and its number on the left. A block or page drawn without its
slots is one cell holding its name (unit_cell), with no outline.

Every figure is drawn at the width it has on the slide, so a font size here
is a size on the 1280x720 slide, where body text is 22: the title of a column
or panel 17 bold, a row label, a request's name and a step label 16 bold,
words and numbers in cells 15 (14 in a cell narrower than 62), notes 15 or 14
in MUTED, nothing below 14.

A line's weight and dash say what it is, and a figure names the role:

    MAP_W    1.8   an arrow of a mapping: a block-table row to its block
    FLOW_W   2     an arrow of data flow
    ACT_W    2.4   the arrow of the action a figure shows: copy, release, swap
    CURVE_W  2.6   a curve of a chart
    HELD     "5 3" a state: reserved, released, dropped, not there
    GUIDE    "4 3" a line that carries nothing: a zoom edge, a
                   correspondence, a divider, a marker in a chart
"""

from vmkit import *

REQ = [VIRT, SECOND, THIRD]
NEW = PHYS
MODEL = PLAIN
META = KERN
INTERNAL = BAD
MAP_W, FLOW_W, ACT_W, CURVE_W = 1.8, 2, 2.4, 2.6
HELD, GUIDE = "5 3", "4 3"


def reserved(owner):
    """The style of a slot held for an owner: white, dashed in the owner's edge colour."""
    return (WHITE, owner[1])


def put(name, w, h, body, left=0, top=0):
    save(name, w, h, body, left=left, top=top)


def put_frames(name, w, h, frames, left=0, top=0):
    for index, body in enumerate(frames, start=1):
        put(f"{name}-{index}", w, h, body, left=left, top=top)


def slot(x, y, w, h, word="", style=FREE, size=15, dash=None, weight="normal", color=INK):
    """One KV cache slot. An empty slot of a reservation passes dash=HELD."""
    return cell(x, y, w, h, word, style, size=size, font=FONT, dash=dash, weight=weight,
                color=color, width=1.6 if dash else 1.4)


def unit_cell(x, y, w, h, name, style=FREE, size=15, dash=None):
    """A block or a page drawn as one cell holding its name, without its slots.

    The name is muted when the cell stores nothing (free, or released: dash=HELD).
    """
    empty = style[0] == WHITE
    return cell(x, y, w, h, name, style, size=size, font=FONT, dash=dash, width=1.6, rx=3,
                color=MUTED if empty else INK)


def block_outline(x, y, w, h, color=INK, dash=None):
    """The outline that makes a run of slots one physical block."""
    return rect(x, y, w, h, "none", color, rx=2, width=1.6 if dash else 1.8, dash=dash)


def group_outline(x, y, w, h, owner):
    """The outline round the slots one request holds, in its colour, just outside them."""
    return rect(x - 2, y - 3, w + 4, h + 6, "none", owner[1], rx=3, width=2.4)


def mark_outline(x, y, w, h):
    """The outline round what the page points at."""
    return rect(x, y, w, h, "none", ORANGE, rx=3, width=3)


def guide(x1, y1, x2, y2, color=LINE, width=1.4):
    """A dashed line that carries nothing: a zoom edge, a correspondence, a divider."""
    return line(x1, y1, x2, y2, color, width, dash=GUIDE)


def owner_label(x, y, name, owner, anchor="start"):
    """The name of a request, a sample or a process, in its colour."""
    return label(x, y, name, 16, owner[1], "bold", anchor=anchor)


def step_label(x, y, s):
    """What one frame of an animation shows, in a few words, left-aligned."""
    return label(x, y, s, 16, INK, "bold", anchor="start")


def free_list(x, y, numbers):
    """The free-block list: the numbers of the free blocks in a row of cells."""
    return cells(x, y, [str(n) for n in numbers], 44, 32, WHITE, LINE, size=15)[0]


def slot_row(x, y, words, cw, ch, styles, size=15, dashes=None):
    """A run of slots. styles is one style or one per slot; dashes likewise."""
    out = []
    n = len(words)
    styles = styles if isinstance(styles, list) else [styles] * n
    dashes = dashes if isinstance(dashes, list) else [dashes] * n
    for i, word in enumerate(words):
        out += slot(x + i * cw, y, cw, ch, word, styles[i], size=size, dash=dashes[i])
    return out


def ellipsis(x, y, w, h):
    """The mark for slots that are not drawn."""
    return [label(x + w / 2, y + h / 2, "…", 20, MUTED)]


def run(x, y, cw, ch, parts, size=14, gap=30):
    """A run of slots with a break for positions that are not drawn.

    parts is a list of (words, style, dash) groups, or the string "…" for the
    break. Returns (shapes, lefts, right): lefts[i] is the x where part i starts.
    """
    out, lefts = [], []
    for part in parts:
        lefts.append(x)
        if part == "…":
            out += ellipsis(x, y, gap, ch)
            x += gap
            continue
        words, style, dash = part
        for word in words:
            out += slot(x, y, cw, ch, word, style, size=size, dash=dash)
            x += cw
    lefts.append(x)
    return out, lefts, x


def block(x, y, words, size_b, cw, ch, style, size=15, empty=FREE, label=None,
          label_size=15, new=None):
    """A block of size_b slots: the first len(words) hold tokens, the rest are empty.

    new is the index of a slot drawn in the NEW colour (the token of this step).
    label goes to the left of the block, right-aligned. Returns the shapes.
    """
    out = []
    for i in range(size_b):
        if i < len(words):
            st = NEW if new == i else style
            out += slot(x + i * cw, y, cw, ch, words[i], st, size=size)
        else:
            out += slot(x + i * cw, y, cw, ch, "", empty, size=size)
    out.append(block_outline(x, y, size_b * cw, ch))
    if label:
        out.append(label_fn(x - 10, y + ch / 2, label, label_size, MUTED, anchor="end"))
    return out


label_fn = label            # block() has a parameter named label


def phys_column(x, y, count, size_b, cw, ch, contents, gap=6, size=15, numbers=True):
    """count physical blocks stacked top to bottom, numbered 0..count-1.

    contents maps a block number to (words, style) or (words, style, new_index).
    Returns (shapes, tops): tops[k] is the y of block k.
    """
    out, tops = [], []
    for k in range(count):
        top = y + k * (ch + gap)
        tops.append(top)
        if k in contents:
            entry = contents[k]
            words, style = entry[0], entry[1]
            new = entry[2] if len(entry) > 2 else None
            out += block(x, top, words, size_b, cw, ch, style, size=size, new=new)
        else:
            out += block(x, top, [], size_b, cw, ch, FREE, size=size)
        if numbers:
            out.append(label(x - 10, top + ch / 2, f"块 {k}", 15, MUTED, anchor="end"))
    return out, tops


def table_grid(x, y, rows, widths=(78, 78, 78), header=("逻辑块", "物理块", "填入数"),
               rh=30, mark=None, size=15):
    """A block table. rows are (logical, physical, filled) triples as strings.

    mark is a set of row indices drawn as changed (orange wash). Returns
    (shapes, bottom y).
    """
    styles = {r: NEW for r in (mark or ())}
    return grid(x, y, list(widths), [list(map(str, r)) for r in rows], rh=rh,
                header=list(header), styles=styles, size=size, font=MONO, head_size=15)


def refcount(x, y, n, color=INK):
    """A reference count: a small disc with the number, centred on (x, y)."""
    return [circle(x, y, 12, WHITE, color, width=1.8), label(x, y, str(n), 15, color, "bold")]


def legend(x, y, items, size=15, gap=26, box=18):
    """A legend laid out left to right. items are (style, text) or (style, text, dash)."""
    out = []
    for item in items:
        style, s = item[0], item[1]
        dash = item[2] if len(item) > 2 else None
        out.append(rect(x, y - box / 2, box, box, style[0], style[1], rx=2, width=1.6,
                        dash=dash))
        out.append(label(x + box + 6, y, s, size, INK, anchor="start"))
        x += box + 6 + tw(s, size) + gap
    return out


def legend_width(items, size=15, gap=26, box=18):
    return sum(box + 6 + tw(item[1], size) + gap for item in items) - gap
