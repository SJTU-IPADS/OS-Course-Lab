#!/usr/bin/env python3
"""Part 4, second half: malloc.

Writes allocator-layers, heap-brk, block-format, implicit-list, placement,
split, coalesce-1..3, boundary-tag, explicit-list, segregated-list,
ex-heap-start and ex-heap-1..7 into ../assets. Since 2026-11-30 only
allocator-layers and heap-brk are on a page (the implementation of malloc is
no longer taught); the others stay until the lecturer decides on them.

One look for a heap block: a header cell (KERN) holding "size/alloc", the
payload (VIRT when allocated, the memory of the program, FREE when free), and
a footer cell (KERN) where the page has boundary tags. A heap is a horizontal
run of blocks drawn to scale. A figure that draws the heap from its start puts
one 4-byte padding cell (dashed, "填充") before the first block, as CS:APP does:
with 4-byte headers and block sizes that are multiples of 8, every header then
lies at 4 mod 8 and every payload at a multiple of 8. coalesce-* and ex-heap-*
are drawn from a small
simulation of the allocator (first fit, splitting, coalescing) below, so the
figures show what the algorithm does. The block a step has just changed has
the dark edge of hot(). A figure names calls, sizes and states; what a step
means is said on the slide and in its notes.
"""

from vmkit import *
from svgkit import _advance

WORD = 4                  # bytes of a header or a footer
MIN_BLOCK = 16
SHEAD = 14                # size of the text in a header cell


# ---------------------------------------------------------------------------
# The allocator the figures are computed from: implicit list, headers and
# footers (or headers only), 8-byte alignment, first fit, splitting.
# ---------------------------------------------------------------------------

class Heap:
    def __init__(self, blocks, overhead=2 * WORD):
        # a block is [size, allocated, owner]
        self.blocks = [list(b) for b in blocks]
        self.overhead = overhead
        self.last = None      # index of the block the last call changed

    def need(self, payload):
        size = payload + self.overhead
        return max(MIN_BLOCK, (size + 7) // 8 * 8)

    def malloc(self, owner, payload):
        """First fit, split when the rest is a block. Returns the index or None."""
        want = self.need(payload)
        for index, (size, alloc, _) in enumerate(self.blocks):
            if alloc or size < want:
                continue
            if size - want >= MIN_BLOCK:
                self.blocks[index:index + 1] = [[want, 1, owner], [size - want, 0, ""]]
            else:
                self.blocks[index] = [size, 1, owner]
            self.last = index
            return index
        return None

    def free(self, owner, coalesce=True):
        """Clear the allocated bit; with coalesce, merge with free neighbours.

        Returns the neighbours found: (previous free, next free).
        """
        index = next(i for i, b in enumerate(self.blocks) if b[2] == owner and b[1])
        self.blocks[index][1], self.blocks[index][2] = 0, ""
        before = index > 0 and not self.blocks[index - 1][1]
        after = index + 1 < len(self.blocks) and not self.blocks[index + 1][1]
        if coalesce:
            if after:
                self.blocks[index][0] += self.blocks[index + 1][0]
                del self.blocks[index + 1]
            if before:
                self.blocks[index - 1][0] += self.blocks[index][0]
                del self.blocks[index]
                index -= 1
        self.last = index
        return before, after

    def copy(self):
        return Heap(self.blocks, self.overhead)


def mix(cx, cy, parts, size=16, fill=INK, anchor="middle", weight="normal"):
    """One line built from (text, font) pieces, centred on cx or starting at cx."""
    pieces = [(s, font, fill, weight) for s, font in parts]
    total = sum(_advance(s, size, font) for s, font in parts)
    x = cx - total / 2 if anchor == "middle" else cx
    return "\n".join(label_line(x, cy + size * 0.36, pieces, size))


# ---------------------------------------------------------------------------
# One block, and a run of blocks.
# ---------------------------------------------------------------------------

def block(x, y, h, size, alloc, scale, footer=False, owner=None, strong=False,
          text_size=15, word="auto"):
    """Header, payload and optional footer of one block. Returns (shapes, right edge).

    The block is `size` bytes wide at `scale` px per byte. owner is the pointer
    name written in the payload of an allocated block; word is the Chinese word
    written there when there is room ("已分配" / "空闲"), "auto" picks it.
    """
    hw = WORD * scale
    out = []
    state = f"{size}/{1 if alloc else 0}"
    out += cell(x, y, hw, h, state, KERN, size=SHEAD, rx=0, weight="bold")
    payload = size - WORD - (WORD if footer else 0)
    pw = payload * scale
    shown = None
    if pw > 0:
        style = VIRT if alloc else FREE
        if owner:
            out += cell(x + hw, y, pw, h, owner, style, size=text_size + 1, rx=0)
        else:
            if word == "auto":
                word_text = "已分配" if alloc else "空闲"
                shown = word_text if pw >= tw(word_text, text_size) + 10 else ""
            else:
                shown = word
            out += cell(x + hw, y, pw, h, shown or "", style, size=text_size, font=FONT,
                        rx=0)
    if footer:
        out += cell(x + hw + pw, y, hw, h, state, KERN, size=SHEAD, rx=0, weight="bold")
    out.append(rect(x, y, size * scale, h, "none", INK, rx=0, width=HOT if strong else 1.4))
    return out, x + size * scale


def run(x, y, h, blocks, scale, footer=False, strong=(), word="auto"):
    """A run of blocks [(size, alloc, owner)]. Returns (shapes, lefts)."""
    out, lefts, left = [], [], x
    for index, (size, alloc, owner) in enumerate(blocks):
        lefts.append(left)
        shapes, left = block(left, y, h, size, alloc, scale, footer,
                             owner if alloc else None, index in strong, word=word)
        out += shapes
    lefts.append(left)
    return out, lefts


def pad(x, y, h, scale):
    """The 4 bytes at the start of the heap that no block uses."""
    return cell(x, y, WORD * scale, h, "填充", (WHITE, MUTED), size=SMALL, font=FONT,
                color=MUTED, dash=DASH)


def heap_run(x, y, h, blocks, scale, **kw):
    """The padding cell at x, then the blocks. Returns (shapes, lefts of the blocks)."""
    out, lefts = run(x + WORD * scale, y, h, blocks, scale, **kw)
    return pad(x, y, h, scale) + out, lefts


def heap_offsets(x, lefts, blocks, y, size=14):
    """Byte offsets from the start of the heap: 0 at the padding, then the block boundaries."""
    return [label(x, y, "0", size, MUTED, font=MONO)] + offsets(lefts, blocks, y, size,
                                                                start=WORD)


def offsets(lefts, blocks, y, size=14, end=True, start=0):
    """Byte offsets of the block boundaries, under the run, the first being start."""
    out, position = [], start
    for index, left in enumerate(lefts):
        out.append(label(left, y, str(position), size, MUTED, font=MONO))
        if index < len(blocks):
            position += blocks[index][0]
    return out


# ---------------------------------------------------------------------------

def allocator_layers():
    W, H = 420, 396
    x0, bw, bh, gap = 20, 380, 52, 58
    layers = [("应用程序", VIRT), ("C 库中的分配器", VIRT), ("内核", KERN), ("物理页", PHYS)]
    links = [([("malloc(n)", MONO), ("、", FONT), ("free(p)", MONO)], "任意大小"),
             ([("brk", MONO), ("、", FONT), ("mmap", MONO)], "以页为单位"),
             ([("分配物理页", FONT)], "")]
    out = []
    for index, (name, style) in enumerate(layers):
        top = 4 + index * (bh + gap)
        if name == "物理页":
            for k in range(4):
                out += cell(x0 + k * bw / 4, top, bw / 4, bh, "4 KB" if k == 0 else "",
                            style, font=MONO, size=15, rx=0)
        else:
            out += node(x0, top, bw, bh, name, style)
    for index, (parts, note) in enumerate(links):
        y0 = 4 + index * (bh + gap) + bh
        out.append(arrow(70, y0 + 2, 70, y0 + gap - 2, INK, 2, both=index < 2))
        if note:
            out.append(mix(90, y0 + gap / 2 - 12, parts, 16, anchor="start"))
            out.append(label(90, y0 + gap / 2 + 11, note, 15, MUTED, anchor="start"))
        else:
            out.append(mix(90, y0 + gap / 2, parts, 16, anchor="start"))
    save("allocator-layers", W, H, out)


def heap_brk():
    """The virtual address space as one column, with the areas of process-areas
    (part 2) in the same order, names and fill, the libraries and the read-only
    data left out. Above the heap lies the unused range
    the heap grows into. The strip that one sbrk(n) has just added has the dark
    edge of hot(), the brk after the call points at its top, and the brk before
    it, the value sbrk(n) returns, at its bottom."""
    W, H = 362, 388
    sx, sw = 4, 176
    top = 40
    new_h = 40
    rows = [("栈", 40, VIRT), ("", 92, FREE), (None, new_h, VIRT), ("堆", 52, VIRT),
            ("未初始化的全局变量", 40, VIRT), ("已初始化的全局变量", 40, VIRT), ("代码", 40, VIRT)]
    out = [title(sx + sw / 2, 16, "虚拟地址空间")]
    edges, y = [], top
    for name, high, style in rows:
        edges.append(y)
        if name is not None:
            out += cell(sx, y, sw, high, name, style, size=15, font=FONT, rx=0)
        y += high
    edges.append(y)
    gap_top, new_top, heap_top = edges[1], edges[2], edges[3]
    # the strip added by sbrk(n), drawn last so its edge lies over its neighbours
    out += cell(sx, new_top, sw, new_h, "", hot(VIRT), width=HOT)
    out.append(mix(sx + sw / 2, new_top + new_h / 2,
                   [("新增 ", FONT), ("n", MONO), (" 字节", FONT)], 15))
    # growth: the stack downwards, the heap upwards
    cx = sx + sw / 2
    out.append(arrow(cx, gap_top + 2, cx, gap_top + 28, INK))
    out.append(arrow(cx, new_top - 2, cx, new_top - 28, INK))
    # the break after and before sbrk(n)
    ax = sx + sw
    out.append(arrow(ax + 46, new_top, ax + 4, new_top, INK))
    out.append(label(ax + 54, new_top, "brk", 16, INK, "bold", anchor="start", font=MONO))
    out.append(arrow(ax + 46, heap_top, ax + 4, heap_top, MUTED))
    out.append(mix(ax + 54, heap_top - 2, [("原来的 ", FONT), ("brk", MONO)], 15, MUTED,
                   anchor="start"))
    out.append(mix(ax + 54, heap_top + 18, [("sbrk(n)", MONO), (" 的返回值", FONT)], SMALL,
                   MUTED, anchor="start"))
    # which end is which
    out.append(label(ax + 10, edges[0] + 20, "高地址", SMALL, MUTED, anchor="start"))
    out.append(label(ax + 10, edges[-1] - 20, "低地址", SMALL, MUTED, anchor="start"))
    save("heap-brk", W, H, out)


def block_format():
    """The first block of a heap: the padding cell, the header, the payload.
    The offsets from the heap start show the payload at 8."""
    W, H = 432, 352
    px, unit = 60, 80                  # one 4-byte cell is 80 px
    x0 = px + unit                     # the block starts after the padding
    top, h = 50, 56
    out = [label(x0 + unit, 14, "ptr", 16, INK, font=MONO)]
    out.append(arrow(x0 + unit, 28, x0 + unit, top - 2, INK))
    out += cell(px, top, unit, h, "填充", (WHITE, MUTED), size=15, font=FONT, color=MUTED,
                dash=DASH)
    out += cell(x0, top, unit, h, "16/1", KERN, weight="bold")
    out += cell(x0 + unit, top, 3 * unit, h, "", VIRT)
    for k in (2, 3):
        out.append(line(x0 + k * unit, top, x0 + k * unit, top + h, BLUE, 1))
    out.append(rect(x0, top, 4 * unit, h, "none", INK, rx=0, width=1.4))
    for k, offset in enumerate((0, 4, 8, 20)):
        x = px + (k if k < 3 else 5) * unit
        out.append(label(x, top + h + 14, str(offset), 14, MUTED, font=MONO))
    out += brace(x0, x0 + unit - 2, top + h + 28, MUTED, "头部 4 字节")
    out += brace(x0 + unit + 2, x0 + 4 * unit, top + h + 28, MUTED, "有效载荷 12 字节")
    out += brace(x0, x0 + 4 * unit, top + h + 78, INK, "块的大小 16 字节")
    # the header word: the low 3 bits are free, the lowest holds the allocated bit
    base = 252
    out.append(title(px, base - 16, "头部的 32 位", anchor="start"))
    parts = [(240, "…10", KERN), (80, "00", KERN), (80, "1", KERN)]
    strip, lefts = hstrip(px, base, 40, parts, size=16, font=MONO)
    out += strip
    for index, name in enumerate(("块的大小", "始终为 0", "已分配位")):
        out.append(label((lefts[index] + lefts[index + 1]) / 2, base + 72, name, 15, MUTED))
    for left, name, anchor in ((lefts[0] + 4, "31", "start"), (lefts[1] - 4, "3", "end"),
                               (lefts[1] + 4, "2", "start"), (lefts[2] - 4, "1", "end"),
                               (lefts[2] + 4, "0", "start")):
        out.append(label(left, base + 54, name, 14, MUTED, anchor=anchor, font=MONO))
    save("block-format", W, H, out, left=44)


def implicit_list():
    W, H = 1000, 156
    scale, top, h = 12, 88, 60
    blocks = [(8, 0, ""), (16, 1, ""), (32, 0, ""), (16, 1, "")]
    width = (WORD + sum(b[0] for b in blocks) + WORD) * scale      # padding, blocks, end
    x0 = (W - width) / 2
    shapes, lefts = heap_run(x0, top, h, blocks, scale)
    out = shapes
    end_left = lefts[-1]
    out += cell(end_left, top, WORD * scale, h, "0/1", KERN, size=SHEAD, rx=0, weight="bold")
    out.append(rect(end_left, top, WORD * scale, h, "none", INK, rx=0, width=1.4))
    hw = WORD * scale
    starts = lefts
    for index, (size, _, _) in enumerate(blocks):
        a, b = starts[index] + hw / 2, starts[index + 1] + hw / 2
        out.append(path(f"M {a:.1f} {top - 3} Q {(a + b) / 2:.1f} {top - 74} {b:.1f} {top - 3}",
                        INK, 2))
        out.append(label((a + b) / 2, top - 46, f"+ {size}", 15, INK, font=MONO))
    out += heap_offsets(x0, lefts, blocks, top + h + 18)
    out.append(label(end_left + hw / 2 + 10, top + h + 18, "结束", 15, MUTED))
    save("implicit-list", W, H, out, top=24)


def placement():
    """Three free blocks that fit one request, and the block each policy takes."""
    W, H = 1000, 140
    scale, top, h = 9.6, 54, 56
    blocks = [(32, 0, ""), (8, 1, ""), (24, 0, ""), (8, 1, ""), (16, 0, ""), (8, 1, "")]
    x0 = (W - (WORD + sum(b[0] for b in blocks)) * scale) / 2
    out, lefts = heap_run(x0, top, h, blocks, scale)
    want = Heap(blocks, overhead=WORD).need(12)
    free = [index for index, b in enumerate(blocks) if not b[1] and b[0] >= want]
    last = 1                                         # the block the search before ended at
    chosen = [("首次适配", free[0]),
              ("下一次适配", next(index for index in free if index > last)),
              ("最佳适配", min(free, key=lambda index: blocks[index][0]))]
    for name, index in chosen:
        cx = (lefts[index] + lefts[index + 1]) / 2
        out += tag(cx, 18, name, KERN)
        out.append(arrow(cx, 33, cx, top - 3, INK))
    cx = (lefts[last] + lefts[last + 1]) / 2
    out.append(arrow(cx, top + h + 24, cx, top + h + 3, MUTED))
    out.append(label(cx + 12, top + h + 16, "上一次查找结束的位置", NOTE, MUTED, anchor="start"))
    save("placement", W, H, out)


def split():
    W, H = 900, 132
    scale, top, h = 10, 38, 56
    gap = 150
    span = (WORD + 32) * scale                   # the padding and the block
    x0 = (W - 2 * span - gap) / 2
    before, after = [(32, 0, "")], [(16, 1, ""), (16, 0, "")]
    out = [title(x0, 14, "分割前", anchor="start")]
    shapes, lefts = heap_run(x0, top, h, before, scale)
    out += shapes + heap_offsets(x0, lefts, before, top + h + 18)
    x1 = x0 + span + gap
    out.append(title(x1, 14, "分割后", anchor="start"))
    shapes, lefts = heap_run(x1, top, h, after, scale)
    out += shapes + heap_offsets(x1, lefts, after, top + h + 18)
    ax = x0 + span
    out.append(arrow(ax + 14, top + h / 2, x1 - 14, top + h / 2, INK, 2))
    out.append(label((ax + x1) / 2, top + h / 2 - 17, "malloc(12)", NOTE, INK, font=MONO))
    save("split", W, H, out)


def coalesce():
    W, H = 1000, 224
    scale, top, h = 16, 142, 60
    x0 = (W - (WORD + 48) * scale) / 2         # the padding, then three 16-byte blocks
    heap = Heap([(16, 1, "a"), (16, 1, "b"), (16, 1, "c")], overhead=WORD)
    states = [heap.copy()]
    heap.free("a", coalesce=False)                   # the allocated bit only
    heap.free("b", coalesce=False)
    states.append(heap.copy())
    heap.blocks = [list(b) for b in states[0].blocks]
    heap.free("a")
    heap.free("b")                                   # merges with the free block before it
    states.append(heap.copy())
    request = 24                                     # bytes of payload
    want = states[0].need(request)
    changed = [(), (0, 1), (0,)]                     # the blocks each frame has just changed
    frames = []
    for number, state in enumerate(states):
        shapes, lefts = heap_run(x0, top, h, [(b[0], b[1], "") for b in state.blocks], scale,
                                 strong=changed[number])
        out = shapes
        if number >= 1:
            cx = lefts[0] + 16 * scale               # over the boundary of the two freed blocks
            out += cell(cx - 70, 36, 140, 40, "malloc(24)", VIRT, size=17, rx=6, width=1.6)
            out.append(label(cx + 84, 56, f"{want} 字节的块", NOTE, MUTED, anchor="start"))
            hit = state.copy().malloc("q", request)
            if hit is None:
                for index in (0, 1):
                    tx = lefts[index] + (lefts[index + 1] - lefts[index]) / 2
                    sx = cx - 40 + index * 80
                    out.append(arrow(sx, 78, tx, top - 3, INK, 2, dash=DASH))
                    out += cross((sx + tx) / 2, 78 + (top - 81) / 2)
                total = sum(state.blocks[index][0] for index in (0, 1))
                out += brace(lefts[0], lefts[2], top + h + 6, MUTED, f"共 {total} 字节")
            else:
                tx = lefts[hit] + state.blocks[hit][0] * scale / 2
                out.append(arrow(cx, 78, tx, top - 3, GREEN, 2))
        frames.append(out)
    save_frames("coalesce", W, H, frames, top=26)


def boundary_tag():
    W, H = 574, 296
    scale = 9.5
    left, top, h, step = 46, 40, 44, 58
    cases = [(1, 1, "16/0"), (1, 0, "32/0"), (0, 1, "32/0"), (0, 0, "48/0")]
    out = []
    for column, name in enumerate(("前一块", "释放的块", "后一块")):
        out.append(title(left + (column + 0.5) * 16 * scale, 14, name))
    out.append(title(left + 48 * scale + 14, 14, "释放后", anchor="start"))
    for index, (prev_alloc, next_alloc, result) in enumerate(cases):
        y = top + index * step
        blocks = [(16, prev_alloc, ""), (16, 1, ""), (16, next_alloc, "")]
        shapes, lefts = run(left, y, h, blocks, scale, footer=True, strong=(1,), word="")
        out += shapes
        out += badge(left - 22, y + h / 2, index + 1)
        out.append(mix(left + 48 * scale + 14, y + h / 2, [("→ ", FONT), (result, MONO)], 16,
                       anchor="start"))
    first, nxt = swatch(left, top + 4 * step - 2, VIRT, "已分配")
    second, _ = swatch(nxt, top + 4 * step - 2, FREE, "空闲")
    out += first + second
    save("boundary-tag", W, H, out, left=4)


def explicit_list():
    W, H = 1100, 152
    scale, top, h = 10, 64, 54
    blocks = [(24, 0), (16, 1), (24, 0), (16, 1), (24, 0)]
    x0 = (W - (WORD + sum(b[0] for b in blocks)) * scale) / 2
    out = pad(x0, top, h, scale)
    lefts, left = [], x0 + WORD * scale
    pcells, scells = [], []                       # centres of the pred / succ cells
    hw = WORD * scale
    for size, alloc in blocks:
        lefts.append(left)
        shapes, _ = block(left, top, h, size, alloc, scale, footer=True)
        out += shapes
        if not alloc:
            pw = (size - 2 * WORD) * scale / 2     # two 8-byte cells
            px = left + hw
            out += [rect(px, top, pw, h, WHITE, LINE, rx=0, width=1.2),
                    rect(px + pw, top, pw, h, WHITE, LINE, rx=0, width=1.2)]
            pcells.append(px + pw / 2)
            scells.append(px + pw + pw / 2)
        left += size * scale
    for index, (pc, sc) in enumerate(zip(pcells, scells)):
        pred = "nil" if index == 0 else "pred"
        succ = "nil" if index == len(pcells) - 1 else "succ"
        out.append(label(pc, top + h / 2, pred, NOTE, INK if pred != "nil" else MUTED,
                         font=MONO))
        out.append(label(sc, top + h / 2, succ, NOTE, INK if succ != "nil" else MUTED,
                         font=MONO))
    # the list head
    out += cell(pcells[0] - 36, 4, 72, 26, "head", KERN, size=15, rx=4)
    out.append(arrow(pcells[0], 32, pcells[0], top - 3, INK))
    # succ above the heap, pred below it; both point at the first payload word of the block
    # they name (the pred cell), as the head does; a pred arrow leaves 12 px left of centre
    # and arrives 12 px right of it, so the runs of neighbouring arrows do not overlap
    for index in range(len(pcells) - 1):
        a, b = scells[index], pcells[index + 1]
        out.append(elbow([(a, top - 3), (a, top - 24), (b, top - 24), (b, top - 3)], INK))
        a, b = pcells[index + 1] - 12, pcells[index] + 12
        out.append(elbow([(a, top + h + 3), (a, top + h + 24), (b, top + h + 24),
                          (b, top + h + 3)], MUTED))
    save("explicit-list", W, H, out)


def segregated_list():
    W, H = 472, 352
    unit = 1.875                                  # px per byte: a 16-byte block is 30 px
    hx, hw, rowh, step, top = 8, 104, 40, 56, 34
    skip = 28                                     # room for the dots over the classes 40, 48, 56
    # Block sizes are multiples of 8: below 64 bytes every size is a class, from 64 on a class
    # is a power-of-two range. The classes 40, 48 and 56 are left out of the drawing.
    classes = [("16", [16, 16, 16]), ("24", [24, 24]), ("32", [32, 32]),
               ("64–127", [64, 96]), ("128–255", [160])]
    out = [title(hx + hw / 2, 14, "大小类"),
           title(hx + hw + 36, 14, "空闲块", anchor="start")]
    gap = (top + 2 * step + rowh, top + 3 * step + skip)     # between the classes 32 and 64–127
    out.append(label(hx + hw / 2, sum(gap) / 2, "⋮", 18, MUTED))
    for index, (name, sizes) in enumerate(classes):
        y = top + index * step + (skip if index >= 3 else 0)
        out += cell(hx, y, hw, rowh, name, KERN, size=16, rx=0)
        left = hx + hw + 28
        out.append(arrow(hx + hw + 1, y + rowh / 2, left - 1, y + rowh / 2, INK))
        for number, size in enumerate(sizes):
            width = size * unit
            head = WORD * unit
            out += cell(left, y, head, rowh, "", KERN, rx=0)
            out += cell(left + head, y, width - head, rowh, str(size), FREE, size=15, rx=0)
            out.append(rect(left, y, width, rowh, "none", INK, rx=0, width=1.4))
            left += width
            if number < len(sizes) - 1:
                out.append(arrow(left + 1, y + rowh / 2, left + 23, y + rowh / 2, INK))
                left += 24
    out.append(label(hx + hw / 2, top + 5 * step + skip - 6, "⋮", 18, MUTED))
    save("segregated-list", W, H, out)


def ex_heap():
    W, H = 1000, 150
    scale, top, h = 10.5, 44, 62
    x0 = 16
    heap = Heap([(88, 0, "")])
    steps = [("malloc", "p1", 12), ("malloc", "p2", 20), ("malloc", "p3", 8),
             ("free", "p2", None), ("malloc", "p4", 4), ("free", "p4", None),
             ("free", "p3", None)]

    def frame(call, font, strong=()):
        blocks = [tuple(b) for b in heap.blocks]
        assert sum(b[0] for b in blocks) == 88
        out = [mix(x0, 14, [(call, font)], CAPTION, anchor="start", weight="bold")]
        shapes, lefts = heap_run(x0, top, h, blocks, scale, footer=True, strong=strong)
        return out + shapes + heap_offsets(x0, lefts, blocks, top + h + 18)

    # the heap the problem starts from: the figure of the problem page and the
    # first frame of the answer
    save("ex-heap-start", W, H, frame("初始状态", FONT))
    frames = []
    for kind, name, payload in steps:
        if kind == "malloc":
            heap.malloc(name, payload)
            call = f"{name} = malloc({payload})"
        else:
            heap.free(name)
            call = f"free({name})"
        frames.append(frame(call, MONO, strong=(heap.last,)))
    save_frames("ex-heap", W, H, frames)
    return heap


if __name__ == "__main__":
    allocator_layers()
    heap_brk()
    block_format()
    implicit_list()
    placement()
    split()
    coalesce()
    boundary_tag()
    explicit_list()
    segregated_list()
    final = ex_heap()
    print(final.blocks)
