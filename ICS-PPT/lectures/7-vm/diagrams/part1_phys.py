#!/usr/bin/env python3
"""Part 4, first half: the kernel's allocators of physical memory.

Writes memory-requests, variable-size (no longer on a page), free-list, scattered-free,
buddy-1..5, buddy-address, object-in-page, slab, slab-pool, allocation-layers,
ex-buddy-1..6 and ex-buddy-start into ../assets.

The buddy allocator is simulated here; the figures draw what the simulation
produces.
"""

from vmkit import *


# ---------------------------------------------------------------------------
# small helpers

def arc(x1, y1, x2, y2, height, color=INK, width=2):
    """An arrow from (x1, y1) to (x2, y2) bulging by `height` (negative: downwards)."""
    cy = y1 - height * 4 / 3
    return path(f"M {x1:.1f} {y1:.1f} C {x1:.1f} {cy:.1f} {x2:.1f} {cy:.1f} {x2:.1f} {y2:.1f}",
                color, width)


# ---------------------------------------------------------------------------
# a 64 KB memory allocated by request size, used by variable-size. One KB is
# 12 px, so the row has the place and the width of the 16 pages of free-list,
# and of the row of memory-requests.

KB = 12
MEMORY = [(10, True), (3, False), (8, True), (5, False), (4, True), (7, False),
          (15, True), (2, False), (7, True), (3, False)]    # (KB, allocated), low to high
REQUEST = 6                                                 # KB

assert sum(size for size, _ in MEMORY) == 64


def stretches(memory):
    """(start, size, state) of every stretch, in KB."""
    out, start = [], 0
    for size, state in memory:
        out.append((start, size, state))
        start += size
    return out


def memory_row(x0, top, ch, memory):
    """The memory as one row. The state of a stretch is True (allocated), False
    (free) or "new": the block the figure has just allocated."""
    out, last = [], []
    for start, size, state in stretches(memory):
        x, w = x0 + start * KB, size * KB
        if state == "new":
            last += cell(x, top, w, ch, f"{size} KB", hot(PHYS), font=FONT, width=HOT)
        else:
            out += cell(x, top, w, ch, "", USED if state else FREE)
    out.append(label(x0 - 12, top + ch / 2, "物理内存", 15, MUTED, "bold", anchor="end"))
    return out + last


def memory_legend(right, y):
    """已分配, 空闲 and the block just allocated, ending at x = right."""
    side, new = 18, "本次划出"
    x = right - (side + 8 + tw("已分配", NOTE) + 28) - (side + 8 + tw("空闲", NOTE) + 28) \
        - (side + 8 + tw(new, NOTE))
    used, x = swatch(x, y, USED, "已分配")
    free, x = swatch(x, y, FREE, "空闲")
    return (used + free + cell(x, y, side, side, "", hot(PHYS), rx=2, width=HOT)
            + [label(x + side + 8, y + side / 2, new, NOTE, INK, anchor="start")])


def memory_requests():
    """The 16 physical pages of free-list, the allocated ones shown by what they
    hold: pages of process A and B, page tables and other kernel data. Above
    them, the requests and releases that come next, left to right."""
    W, H = 902, 152
    holders = {0: ("内核", KERN), 3: ("A", VIRT), 5: ("页表", KERN), 6: ("B", SECOND),
               9: ("A", VIRT), 11: ("B", SECOND), 12: ("页表", KERN), 14: ("B", SECOND)}
    assert set(holders) == ALLOCATED                # the free pages of free-list
    events = [("进程 A 的页错误", "申请 1 页", PHYS), ("进程 B 的写时复制", "申请 1 页", PHYS),
              ("进程 B 退出", "释放 3 页", SECOND), ("新建一张页表", "申请 1 页", PHYS)]
    assert sum(1 for s, _ in holders.values() if s == "B") == 3
    out = []
    # the events, in the order they come
    bw, bh, gap = 140, 48, 36
    total = len(events) * bw + len(events) * gap + 16
    x = X0 + (16 * CW - total) / 2
    for first, second, style in events:
        out.append(rect(x, 4, bw, bh, style[0], style[1], rx=4, width=1.4))
        out.append(label(x + bw / 2, 4 + bh / 2 - 10, first, NOTE, INK, "bold"))
        out.append(label(x + bw / 2, 4 + bh / 2 + 11, second, NOTE, INK))
        x += bw
        out.append(arrow(x + 4, 4 + bh / 2, x + gap - 6, 4 + bh / 2, INK))
        x += gap
    out.append(label(x + 6, 4 + bh / 2, "…", 16, INK))
    # the pages, by what they hold, with their numbers under them
    top = 82
    for page in range(16):
        s, style = holders.get(page, ("", FREE))
        out += cell(X0 + page * CW, top, CW, CH, s, style, size=15, font=FONT, rx=0)
        out.append(label(X0 + page * CW + CW / 2, top + CH + 12, str(page), SMALL, MUTED,
                         font=MONO))
    out.append(label(X0 - 12, top + CH / 2, "物理页", 15, MUTED, "bold", anchor="end"))
    # nothing hangs off the right, so the window keeps the pages in its middle
    # with 10 px beside the row label
    save("memory-requests", W, H, out, left=19)


def variable_size():
    """One request of 6 KB in one picture: a cross over each free stretch too
    short for it, and the first stretch long enough split into the 6 KB just
    allocated (under the request) and the 1 KB still free."""
    W, H = 940, 144
    x0, top, ch = 86, 62, 46
    free = [(start, size) for start, size, state in stretches(MEMORY) if not state]
    chosen = next(index for index, (_, size) in enumerate(free) if size >= REQUEST)
    start, size = free[chosen]
    rest = size - REQUEST
    assert chosen == 2 and rest == 1

    out = []
    memory = list(MEMORY)
    at = [begin for begin, _, _ in stretches(MEMORY)].index(start)
    memory[at:at + 1] = [(REQUEST, "new"), (rest, False)]
    out += memory_row(x0, top, ch, memory)
    out.append(label(x0, top - 12, "0", SMALL, MUTED, anchor="start", font=MONO))
    out.append(label(x0 + 64 * KB, top - 12, "64 KB", SMALL, MUTED, anchor="end"))
    # the length of every free stretch, the one left by the request in ink
    for begin, length, state in stretches(memory):
        if state is False:
            left = begin == start + REQUEST
            out += brace(x0 + begin * KB + 2, x0 + (begin + length) * KB - 2, top + ch + 4,
                         INK if left else MUTED, f"{length} KB", size=15, depth=7)
    # the request right over the block it gets, a cross over each stretch tried before
    request = x0 + start * KB
    out += cell(request, 8, REQUEST * KB, 30, f"{REQUEST} KB", PHYS, font=FONT, size=16, rx=4)
    out.append(label(request - 10, 23, "申请", NOTE, INK, anchor="end"))
    out.append(arrow(request + REQUEST * KB / 2, 40, request + REQUEST * KB / 2, top - 3, INK))
    for begin, length in free[:chosen]:
        out += cross(x0 + (begin + length / 2) * KB, top - 16, 8, RED, 2.6)
    out += memory_legend(x0 + 64 * KB, 7)
    save("variable-size", W, H, out)


# ---------------------------------------------------------------------------
# the state of 16 physical pages used by free-list and scattered-free

ALLOCATED = set(range(16)) - {1, 2, 4, 7, 8, 10, 13, 15}
FREE_ORDER = [8, 2, 13, 4, 10, 1, 15, 7]            # the free list, unrelated to addresses


def longest_run(pages):
    best = run = 0
    for page in range(16):
        run = run + 1 if page in pages else 0
        best = max(best, run)
    return best


assert len(ALLOCATED) == 8 and longest_run(set(range(16)) - ALLOCATED) == 2


def page_row(x0, top, cw, ch, size=15):
    out = []
    for page in range(16):
        style = USED if page in ALLOCATED else FREE
        out += cell(x0 + page * cw, top, cw, ch, str(page), style, size=size, rx=0)
    return out


# Both figures draw the 16 pages at the same place and width, and the free list
# in the same row above them, so the two pages can be read against each other.
# LIST_TO_PAGES is the distance from the top of the list to the top of the pages.
CW, CH, X0 = 48, 46, 86
LIST_TO_PAGES = 76


def pages_and_list(top, y):
    """The 16 pages with their top at `top`, and the free list with its top at
    `y`: the head, then the free pages in list order, which is not address order."""
    out = page_row(X0, top, CW, CH)
    out.append(label(X0 - 12, top + CH / 2, "物理页", 15, MUTED, "bold", anchor="end"))
    nw, gap = 64, 30
    out += node(10, y, 100, 40, "空闲链表头", KERN)
    x = 110
    for page in FREE_ORDER:
        out.append(arrow(x, y + 20, x + gap, y + 20, INK))
        x += gap
        out += cell(x, y, nw, 40, f"页 {page}", FREE, size=16, font=FONT, rx=4, width=1.6)
        x += nw
    out.append(arrow(x, y + 20, x + gap, y + 20, INK))
    out.append(label(x + gap + 6, y + 20, "NULL", 15, INK, anchor="start", font=MONO))
    return out


def free_runs():
    """(first, last) page of every run of contiguous free pages."""
    runs, start = [], None
    for page in range(17):
        if page < 16 and page not in ALLOCATED:
            start = page if start is None else start
        elif start is not None:
            runs.append((start, page - 1))
            start = None
    return runs


def free_list():
    y = 14
    save("free-list", 940, 150, pages_and_list(y + LIST_TO_PAGES, y))


def scattered_free():
    """The free list of free-list over the same pages, and the length of every
    run of contiguous free pages: the longest is 2 pages."""
    W, H = 940, 164
    y = 6
    top = y + LIST_TO_PAGES
    out = pages_and_list(top, y)
    for first, last in free_runs():
        out += brace(X0 + first * CW + 3, X0 + (last + 1) * CW - 3, top + CH + 4, MUTED,
                     f"{last - first + 1} 页", size=15, depth=7)
    save("scattered-free", W, H, out)


# ---------------------------------------------------------------------------
# the buddy allocator

class Buddy:
    """16 pages, orders 0..4. Allocation splits the lowest free block of the
    smallest sufficient order, release merges with the buddy while it is free."""

    def __init__(self, pages=16, top=4):
        self.top = top
        self.free = {order: [] for order in range(top + 1)}
        self.free[top] = [0]
        self.used = {}                          # name -> (start, order, pages requested)

    def alloc(self, name, pages):
        order = max(0, (pages - 1).bit_length())
        found = order
        while not self.free[found]:
            found += 1
        start = self.free[found].pop(0)
        while found > order:
            found -= 1
            self.free[found].append(start + (1 << found))
            self.free[found].sort()
        self.used[name] = (start, order, pages)

    def release(self, name):
        start, order, _ = self.used.pop(name)
        while order < self.top:
            buddy = start ^ (1 << order)
            if buddy not in self.free[order]:
                break
            self.free[order].remove(buddy)
            start = min(start, buddy)
            order += 1
        self.free[order].append(start)
        self.free[order].sort()

    def snapshot(self):
        return {"free": {order: list(blocks) for order, blocks in self.free.items()},
                "used": dict(self.used)}


def buddy_run(steps):
    """steps: list of (kind, name, pages); returns the snapshot before the first step and
    after each one."""
    allocator = Buddy()
    states = [allocator.snapshot()]
    for kind, name, pages in steps:
        allocator.alloc(name, pages) if kind == "alloc" else allocator.release(name)
        states.append(allocator.snapshot())
    return states


def span(start, order):
    last = start + (1 << order) - 1
    return str(start) if order == 0 else f"{start}–{last}"


def buddy_frame(state, before, caption):
    cw, ch, x0, top = 42, 56, 24, 96
    out = list(label_line(x0, 36 + 6, caption, 17))
    for page in range(16):
        out.append(label(x0 + page * cw + cw / 2, top - 12, str(page), 14, MUTED, font=MONO))
    out += block_strip(state, x0, top, cw, ch)
    # the free lists, one row per order, a changed row with the dark edge
    rows, styles = [], {}
    for index, order in enumerate(range(4, -1, -1)):
        blocks_here = state["free"][order]
        rows.append([f"{order} 阶", "，".join(span(s, order) for s in blocks_here) or "—"])
        if before is not None and before["free"][order] != blocks_here:
            styles[index] = hot(FREE)
    out.append(title(748, 18, "空闲链表（页号）", anchor="start"))
    grid_shapes, _ = grid(748, 34, [60, 190], rows, rh=30, styles=styles, size=15)
    out += grid_shapes
    return out


def block_strip(state, x0, top, cw, ch, names=None):
    """The 16 pages as the buddy system holds them, one block per run of pages:
    a free block in white with its order, an allocated one in orange with the
    name of its owner (names maps an owner to the label shown, "" for none),
    the part of it beyond the request as internal fragmentation."""
    names = names or {}
    out = []
    blocks = [(start, order, None) for order, starts in state["free"].items()
              for start in starts]
    blocks += [(start, order, name) for name, (start, order, _) in state["used"].items()]
    for start, order, name in sorted(blocks):
        bx, size = x0 + start * cw, 1 << order
        if name is None:
            out.append(rect(bx, top, size * cw, ch, WHITE, WHITE, rx=0, width=0))
        else:
            pages = state["used"][name][2]
            out.append(rect(bx, top, pages * cw, ch, FILL_ORANGE, FILL_ORANGE, rx=0, width=0))
            if pages < size:                          # internal fragmentation
                out.append(rect(bx + pages * cw, top, (size - pages) * cw, ch, USED[0],
                                USED[0], rx=0, width=0))
        for page in range(1, size):
            out.append(line(bx + page * cw, top, bx + page * cw, top + ch,
                            LINE if name is None else SOFT_ORANGE, 1))
    for start, order, name in sorted(blocks):
        bx, size = x0 + start * cw, 1 << order
        edge = MUTED if name is None else ORANGE
        out.append(rect(bx + 1, top + 1, size * cw - 2, ch - 2, "none", edge, rx=0, width=2.2))
        if name is None:
            pill = tw(f"{order} 阶", 15) + 8
            out.append(rect(bx + size * cw / 2 - pill / 2, top + ch / 2 - 11, pill, 22, WHITE,
                            WHITE, rx=4, width=0))
            out.append(label(bx + size * cw / 2, top + ch / 2, f"{order} 阶", 15, MUTED))
        elif names.get(name, name):
            pages = state["used"][name][2]
            out.append(label(bx + pages * cw / 2, top + ch / 2, names.get(name, name), 18, INK,
                             weight="bold", font=MONO))
    for name, (start, order, pages) in state["used"].items():
        if pages < (1 << order):
            first = x0 + (start + pages) * cw
            out += brace(first + 3, x0 + (start + (1 << order)) * cw - 3, top + ch + 3, MUTED,
                         "内部碎片", size=15, depth=7)
    return out


def op(kind, name, pages=None):
    """The caption of a step: the call itself."""
    if kind == "free":
        return [(f"free({name})", MONO, INK, "bold")]
    return [(f"{name} = alloc({pages} ", MONO, INK, "bold"), ("页", FONT, INK, "bold"),
            (")", MONO, INK, "bold")]


def buddy_frames():
    steps = [("alloc", "A", 1), ("alloc", "B", 2), ("free", "A", 0), ("free", "B", 0)]
    captions = [[("初始状态", FONT, INK, "bold")]]
    captions += [op(kind, name, pages) for kind, name, pages in steps]
    states = buddy_run(steps)
    frames = [buddy_frame(state, states[i - 1] if i else None, captions[i])
              for i, state in enumerate(states)]
    save_frames("buddy", 1000, 192, frames)
    return states


def ex_buddy_frames():
    steps = [("alloc", "A", 3), ("alloc", "B", 1), ("alloc", "C", 2), ("free", "A", 0),
             ("free", "B", 0), ("free", "C", 0)]
    states = buddy_run(steps)
    frames = []
    for index, (kind, name, pages) in enumerate(steps, start=1):
        caption = op(kind, name, pages)
        frames.append(buddy_frame(states[index], states[index - 1], caption))
    save_frames("ex-buddy", 1000, 192, frames)
    # the question page: the state before the first step, on the canvas of the
    # frames, so the figure keeps its place when the page turns to the answer
    save("ex-buddy-start", 1000, 192,
         buddy_frame(states[0], None, [("初始状态", FONT, INK, "bold")]))
    return states


def bits4(value):
    return format(value, "04b")


def buddy_address():
    W, H = 540, 392
    cw, x0 = 29.5, 60
    out = []
    focus, buddy = 2, 0
    top = 8                                 # each block carries its first page number, in binary
    for row, order in enumerate(range(4, 0, -1)):
        y = top + row * 40
        out.append(label(x0 - 10, y + 17, f"{order} 阶", 15, MUTED, anchor="end"))
        for start in range(0, 16, 1 << order):
            style = FREE
            if order == 1 and start in (focus, buddy):
                style = PHYS
            out += cell(x0 + start * cw, y, (1 << order) * cw, 34, bits4(start), style,
                        size=14, rx=0, weight="bold" if style is PHYS else "normal")
    tagy = top + 4 * 40 + 6
    for start, name in ((buddy, "伙伴"), (focus, "块")):
        out += tag(x0 + (start + 1) * cw, tagy + 12, name, PHYS, size=14, h=24)
    page_top = tagy + 36
    out.append(label(x0 - 10, page_top + 14, "页号", 15, MUTED, anchor="end"))
    for page in range(16):
        out += cell(x0 + page * cw, page_top, cw, 28, str(page), FREE, size=14, rx=0)
    # n xor 2^k, written in binary, set apart from the page row above
    k = 1
    panel = page_top + 80
    cell_w = 32
    bx = 250
    out.append(label(bx - 14, panel - 18, "位", 14, MUTED, anchor="end"))
    for bit in range(4):
        out.append(label(bx + (3 - bit) * cell_w + cell_w / 2, panel - 18, str(bit), 14, MUTED,
                         font=MONO))
    power = "2" + "⁰¹²³⁴⁵⁶⁷⁸⁹"[k]
    rows = [("起始页号 n", focus), (f"{power}（k = {k}）", 1 << k), (f"伙伴 n ⊕ {power}", focus ^ (1 << k))]
    assert focus ^ (1 << k) == buddy
    for index, (name, value) in enumerate(rows):
        y = panel + index * 34
        out.append(label(bx - 14, y + 15, name, 15, INK, anchor="end"))
        for bit in range(4):
            on = (3 - bit) == 3 - k                           # the bit k column
            style = PHYS if bit == 3 - k else FREE
            out += cell(bx + bit * cell_w, y, cell_w, 30, str(value >> (3 - bit) & 1), style,
                        size=16, rx=0, weight="bold" if style is PHYS else "normal")
    # the rule spans the digits only, a little past each end, as in a written sum
    out.append(line(bx - 8, panel + 2 * 34 - 2, bx + 4 * cell_w + 8, panel + 2 * 34 - 2,
                    INK, 1.4))
    save("buddy-address", 522, H, out, left=15)


# ---------------------------------------------------------------------------
# one page that holds one small object, drawn to scale. The object is the structure that
# describes a region, vm_area_struct, 192 bytes on x86-64 in current kernels
# (pahole in mainline commit 6bef4c2f9722, "mm: move lesser used
# vma_area_struct members into the last cacheline", 2025); the page and the
# label round it to about 200 bytes.

PAGE_BYTES, OBJECT_BYTES = 4096, 192


def object_in_page():
    W, H = 902, 112
    x0, top, ch = 67, 30, 46                    # the page centred, its name left of it
    width = 64 * KB
    used = OBJECT_BYTES / PAGE_BYTES * width
    out = [rect(x0, top, used, ch, FILL_ORANGE, FILL_ORANGE, rx=0, width=0),
           rect(x0 + used, top, width - used, ch, USED[0], USED[0], rx=0, width=0),
           line(x0 + used, top, x0 + used, top + ch, SOFT_ORANGE, 1),
           rect(x0 + 1, top + 1, width - 2, ch - 2, "none", ORANGE, rx=0, width=2.2)]
    out.append(label(x0 - 12, top + ch / 2, "物理页", 15, MUTED, "bold", anchor="end"))
    out.append(label(x0, top - 12, "0", SMALL, MUTED, anchor="start", font=MONO))
    out.append(label(x0 + width, top - 12, "4 KB", SMALL, MUTED, anchor="end"))
    out += brace(x0 + 2, x0 + used - 2, top + ch + 4, MUTED, "约 200 字节", size=15,
                 depth=7)
    out += brace(x0 + used + 3, x0 + width - 2, top + ch + 4, MUTED, "内部碎片", size=15,
                 depth=7)
    save("object-in-page", W, H, out)


# ---------------------------------------------------------------------------
# slab

def slot_row(x, y, count, width, height, used, size=15):
    out = []
    for index in range(count):
        if index in used:
            out += cell(x + index * width, y, width, height, "", USED, rx=0)
            if height >= 40:
                out.append(label(x + index * width + width / 2, y + height / 2, "对象", size))
        else:
            out += cell(x + index * width, y, width, height, "", FREE, rx=0)
            if height >= 40:
                out.append(label(x + index * width + width / 2, y + height / 2 + 6, "next",
                                 14, MUTED, font=MONO))
    return out


def slab():
    W, H = 960, 192
    count, sw, sh, x0, top = 12, 74, 62, 36, 90
    allocated = {0, 1, 4, 6, 8, 11}
    chain = [2, 3, 5, 7, 9, 10]
    assert set(chain) == set(range(count)) - allocated
    out = slot_row(x0, top, count, sw, sh, allocated, size=16)
    centre = lambda index: x0 + index * sw + sw / 2
    out += node(x0, 12, 126, 38, "空闲链表头", KERN)
    first = centre(chain[0]) - 8
    out.append(elbow([(x0 + 126, 31), (first, 31), (first, top - 2)], INK))
    for src, dst in zip(chain, chain[1:]):
        height = 14 + 9 * abs(dst - src)
        out.append(arc(centre(src) + 8, top, centre(dst) - 8, top - 2, height))
    last = centre(chain[-1]) + 8
    out.append(arrow(last, top, last, top - 24, INK))
    out.append(label(last + 4, top - 36, "NULL", 15, INK, font=MONO))
    out += brace(x0, x0 + count * sw, top + sh + 6, MUTED, "一个 slab")
    save("slab", W, H, out)


def small_slab(x, y, used, count=8, width=36, height=28):
    return slot_row(x, y, count, width, height, used)


def slab_pool():
    W, H = 470, 324
    sx, sw = 150, 8 * 36
    out = [rect(8, 8, W - 16, 208, WHITE, LINE, rx=8, width=1.6),
           label(24, 30, "池", 16, MUTED, "bold", anchor="start")]
    used, x = swatch(288, 21, USED, "已分配")
    free, _ = swatch(x, 21, FREE, "空闲")
    out += used + free
    # current: the one slab that is allocated from
    out.append(title(24, 78, "current", anchor="start", font=MONO))
    out += small_slab(sx, 64, {0, 1, 2, 4, 5, 7})
    out.append(arrow(104, 78, sx - 5, 78, INK))
    out.append(rect(sx - 3, 61, sw + 6, 34, "none", INK, rx=4, width=HOT))
    # partial: a list of the other slabs that still have a free slot
    out.append(title(24, 132, "partial", anchor="start", font=MONO))
    out += small_slab(sx, 118, {0, 1, 3, 4, 5, 6, 7})
    out += small_slab(sx, 170, {0, 1, 2, 3, 4, 5, 6})
    out.append(arrow(104, 132, sx - 2, 132, INK))
    out.append(arrow(sx + 18, 146, sx + 18, 168, INK))      # from the middle of a slot
    # the buddy system below: where a slab comes from and where it returns to
    out += node(135, 272, 200, 44, "伙伴系统", PHYS)
    out.append(arrow(185, 270, 185, 218, INK))
    out.append(label(177, 244, "新的 slab", 15, INK, anchor="end"))
    out.append(arrow(285, 218, 285, 270, INK))
    out.append(label(293, 244, "空闲的 slab", 15, INK, anchor="start"))
    save("slab-pool", W, H, out)


# ---------------------------------------------------------------------------
# the two layers together: a request for a small object goes to the slab
# allocator, whose slabs are blocks of the buddy system, and a request for whole
# pages goes to the buddy system. The left pool holds the structures that
# describe regions, the example of a small object in this part; the right pool
# holds some other kind of small object. The 16 pages are in the state the
# simulation leaves after LAYER_STEPS. x, y and z are freed again and only place the three
# blocks under the pools and the request that use them.

LAYER_STEPS = [("alloc", "x", 2), ("alloc", "slab-a", 2), ("alloc", "y", 4),
               ("alloc", "slab-b", 1), ("alloc", "z", 2), ("alloc", "pages", 2),
               ("free", "x", 0), ("free", "y", 0), ("free", "z", 0)]


def allocation_layers():
    """Requests on top, the slab allocator with two pools under them, the
    buddy system's 16 pages at the bottom. A pool's slab is drawn over the
    block it came from, a request over the slot or block it gets."""
    W, H = 944, 200
    cw, ch, x0, strip = 52, 46, 140, 128
    state = buddy_run(LAYER_STEPS)[-1]
    used = state["used"]
    assert {name: used[name][:2] for name in used} == \
        {"slab-a": (2, 1), "slab-b": (8, 0), "pages": (12, 1)}
    centre = lambda name: x0 + (used[name][0] + (1 << used[name][1]) / 2) * cw

    out = []
    lx = x0 - 12                                            # the names of the rows
    out.append(label(lx, 20, "请求", 15, MUTED, "bold", anchor="end"))
    out.append(label(lx, 74, "slab 分配器", 15, MUTED, "bold", anchor="end"))
    out.append(label(lx, strip + ch / 2, "伙伴系统", 15, MUTED, "bold", anchor="end"))

    # two pools, one slab each: slab-a takes 2 pages and has wider slots than
    # slab-b, which takes 1 page; each slab sits right over its block
    sy, sh = 60, 28
    pools = [("slab-a", 6, 36, {0, 1, 3, 5}, 2, "描述虚拟内存区域的结构"),
             ("slab-b", 6, 18, {0, 2, 3, 5}, 4, "其他小对象")]
    for name, count, width, taken, target, what in pools:
        sx = centre(name) - count * width / 2
        out.append(rect(sx - 48, sy - 10, count * width + 60, sh + 20, WHITE, LINE, rx=8,
                        width=1.6))
        out.append(label(sx - 36, sy + sh / 2, "池", 16, MUTED, "bold", anchor="start"))
        out += slot_row(sx, sy, count, width, sh, taken)
        out.append(arrow(centre(name), sy + sh + 2, centre(name), strip - 3, INK))
        # a request for one object, centred over the free slot it gets
        mid = sx + target * width + width / 2
        box = len(what) * 16 + 16
        out += cell(mid - box / 2, 6, box, 28, what, PHYS, font=FONT, size=16, rx=4)
        out.append(arrow(mid, 36, mid, sy - 3, INK))

    # a request for 2 pages, over the block it gets
    big = centre("pages")
    out += cell(big - cw, 6, 2 * cw, 28, "2 页", PHYS, font=FONT, size=16, rx=4)
    out.append(arrow(big, 36, big, strip - 3, INK))

    out += block_strip(state, x0, strip, cw, ch, {"slab-a": "", "slab-b": "", "pages": ""})
    for page in range(16):
        out.append(label(x0 + page * cw + cw / 2, strip + ch + 14, str(page), 14, MUTED,
                         font=MONO))
    save("allocation-layers", W, H, out, left=39)            # the row names reach x = 49


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    memory_requests()
    variable_size()
    free_list()
    scattered_free()
    buddy_frames()
    buddy_address()
    object_in_page()
    slab()
    slab_pool()
    allocation_layers()
    ex_buddy_frames()
