#!/usr/bin/env python3
"""Part 3: swapping and page replacement.

Writes memory-full, swap-1..6, swap-cost, policy-opt-1..4, policy-fifo-1..4, belady,
policy-lru-1..4, clock-1..4, policy-chart, reclaim-timing, watermarks, ex-replace-blank and
ex-replace-1..13 into ../assets. reclaim-timing is no longer on a page (2026-11-29).

The three replacement policies, the clock hand and the hit-rate workload are
simulated here; the figures draw what the simulations produce.
"""

import math
import random

from vmkit import *


# ---------------------------------------------------------------------------
# swap

# The swap frames, drawn as the page-fault page (fault-steps) and copy-on-write
# (cow) draw theirs (2026-12-05, the lecturer: 「68页开始的动画不太好，第一是和前面
# 一样，把进程的地址空间画出来，第二是，还要画出重新访问被换出的页时，会有什么
# 操作把它换回来」). Left to right: the process's virtual address space (VP 0 to
# VP 4 between ⋮ runs), the page table (有效位 | PPN, one PTE level with each
# page, tied to it by the grey dashed line), physical memory (four pages, PP 0 to
# PP 3, as many as the memory has) and the swap space on the disk (a drum as in
# model-load, with three blocks, 第 0 块 to 第 2 块, level with PP 1 to PP 3). A
# PTE points to its physical page by a dark dashed arrow (the rule of the
# fault-return page). The PTE of a page swapped out holds valid bit 0 and, in the
# PPN cell, the block that keeps its contents (交换空间第 N 块): Linux keeps the
# swap entry in the PTE that is not present (Gorman, Understanding the Linux
# Virtual Memory Manager, chapter 11, 「When a page is swapped out, Linux uses the
# corresponding PTE to store enough information to locate the page on disk
# again.」, https://www.kernel.org/doc/gorman/html/understand/understand014.html).
# The tags of a step sit in the rows, as on the page-fault page: 页错误 right of
# the PTE that faults, 分配物理页 right of the PTE just set, 已满 under PP 3. The
# canvas then ends at the ⋮ runs, and the question page before (memory-full, the
# same canvas) keeps 20 px above its text. The first page that faults is the last
# one, VP 4, so that every arrow from the PTEs to the memory is level in the first
# frame, and the gap between the page table and the memory is wide enough for the
# arrow from VP 4 to PP 1 to pass under the tag 页错误 of VP 1 in frames 4 and 5.
SWAP_VX, SWAP_VW = 20, 140                       # the address space
SWAP_TX, SWAP_COLS = 230, (80, 128)              # the page table: 有效位, PPN
SWAP_PX, SWAP_PW = 588, 110                      # physical memory
SWAP_DX, SWAP_DW = 830, 180                      # the swap space on the disk
SWAP_HEAD, SWAP_RH, SWAP_DOTS = 28, 28, 16
SWAP_R0 = SWAP_HEAD + SWAP_RH + SWAP_DOTS        # the row of VP 0, its PTE and PP 0
SWAP_PAGE = SWAP_R0 + 5 * SWAP_RH                # under VP 4 and its PTE
SWAP_W = SWAP_DX + SWAP_DW + 16


def swap_state(step):
    """What the page table, the memory and the swap space hold after a step.

    1: the memory is full (VP 0 to VP 3), the access to VP 4 faults; 2: VP 1 is
    written out to block 0 and PP 1 is freed; 3: PP 1 goes to VP 4, accessed for
    the first time; 4: the access to VP 1 faults, the memory is full again; 5: VP 2
    is written out to block 1 and PP 2 is freed; 6: VP 1 is read back from block 0
    into PP 2."""
    table = {0: ("pp", 0), 1: ("pp", 1), 2: ("pp", 2), 3: ("pp", 3), 4: None}
    memory = {0: 0, 1: 1, 2: 2, 3: 3}
    blocks = {}
    if step >= 2:
        table[1], memory[1], blocks[0] = ("swap", 0), None, 1
    if step >= 3:
        table[4], memory[1] = ("pp", 1), 4
    if step >= 5:
        table[2], memory[2], blocks[1] = ("swap", 1), None, 2
    if step >= 6:
        table[1], memory[2] = ("pp", 2), 1
    return table, memory, blocks


def swap_frame(step, with_disk=True):
    """One frame of the swapping page. The step is told by the tags in the rows
    (the cross and 页错误 while the fault is served, 分配物理页, 已满), the arrows
    写出 and 读回, and the cells that changed, with dark edges.
    with_disk=False leaves out the swap space: the first frame as the question
    page shows it, on the same canvas, with nothing of the answer."""
    vx, vw, tx, (vcol, pcol), px, pw = (SWAP_VX, SWAP_VW, SWAP_TX, SWAP_COLS, SWAP_PX,
                                        SWAP_PW)
    dx, dw, rh = SWAP_DX, SWAP_DW, SWAP_RH
    sx = tx + vcol + pcol                        # right edge of the page table
    table, memory, blocks = swap_state(step)
    access = 4 if step <= 3 else 1               # the page whose access faults
    served = step in (3, 6)                      # the fault has been served
    centre = lambda row: SWAP_R0 + row * rh + rh / 2
    changed = {2: {("pte", 1), ("block", 0)}, 3: {("pte", 4), ("pp", 1)},
               5: {("pte", 2), ("block", 1)}, 6: {("pte", 1), ("pp", 2)}}.get(step, set())
    out = [title(vx + vw / 2, 14, "进程的虚拟地址空间"), title(tx + sum(SWAP_COLS) / 2, 14, "页表"),
           title(px + pw / 2, 14, "物理内存")]
    # the address space
    out += cell(vx, SWAP_HEAD + rh, vw, SWAP_DOTS, "⋮", FREE, size=15)
    for vp in range(5):
        out += cell(vx, SWAP_R0 + vp * rh, vw, rh, f"VP {vp}", VIRT, size=15)
    out += cell(vx, SWAP_PAGE, vw, SWAP_DOTS, "⋮", FREE, size=15)
    # the page table
    header, _ = grid(tx, SWAP_HEAD, list(SWAP_COLS), [], rh=rh, header=["有效位", "PPN"])
    out += header
    for top, high in ((SWAP_HEAD + rh, SWAP_DOTS), (SWAP_PAGE, SWAP_DOTS)):
        out += cell(tx, top, vcol, high, "⋮", FREE, size=15)
        out += cell(tx + vcol, top, pcol, high, "⋮", FREE, size=15)
    for vp in range(5):
        top, entry = SWAP_R0 + vp * rh, table[vp]
        if entry is None:
            valid, where, style, font, size = "0", "–", KERN, MONO, 16
        elif entry[0] == "swap":
            valid, where, style, font, size = "0", f"交换空间第 {entry[1]} 块", KERN, FONT, 14
        else:
            valid, where, style, font, size = "1", str(entry[1]), PHYS, MONO, 16
        vstyle = SECOND if valid == "1" else KERN
        if vp == access and not served:
            vstyle = BAD
        out += cell(tx, top, vcol, rh, valid, vstyle, size=16)
        out += cell(tx + vcol, top, pcol, rh, where, style, size=size, font=font)
        if ("pte", vp) in changed:
            out.append(rect(tx, top, vcol + pcol, rh, "none", INK, rx=0, width=HOT))
    # a page and its PTE: the grey dashed line, or the access
    for vp in range(5):
        if vp == access:
            out += flow(vx + vw + 2, centre(vp), tx - 2, "访问", BLUE)
        else:
            out.append(line(vx + vw, centre(vp), tx, centre(vp), MUTED, 1.6, dash=DASH))
    # physical memory
    for pp in range(4):
        top, vp = SWAP_R0 + pp * rh, memory[pp]
        if vp is None:
            out += cell(px, top, pw, rh, "空闲", FREE, size=15, font=FONT, color=MUTED)
        else:
            out += cell(px, top, pw, rh, f"VP {vp}", PHYS, size=15)
        if ("pp", pp) in changed:
            out.append(rect(px, top, pw, rh, "none", INK, rx=0, width=HOT))
        out.append(label(px + pw + 10, top + rh / 2, f"PP {pp}", 14, MUTED, anchor="start",
                         font=MONO))
    for vp in range(5):
        entry = table[vp]
        if entry and entry[0] == "pp":
            out.append(arrow(sx + 2, centre(vp), px - 2, centre(entry[1]), INK, dash=DASH))
    # the step, in the rows
    if not served:
        out += cross(sx + 16, centre(access), 8)
        out += tag(sx + 70, centre(access), "页错误", BAD)
    elif step == 3:
        out += tag(sx + 90, centre(4), "分配物理页", SECOND)
    if step in (1, 4):
        out += tag(px + pw / 2, centre(4), "已满", BAD)
    if not with_disk:
        return out
    # the swap space: three blocks inside the drum, level with PP 1 to PP 3
    out.append(title(dx + dw / 2, 14, "交换空间（磁盘）"))
    out += disk(dx, SWAP_HEAD, dw, SWAP_PAGE + SWAP_DOTS - SWAP_HEAD, "", KERN)
    bx, bw = dx + 18, 96
    for block in range(3):
        top = SWAP_R0 + (block + 1) * rh
        vp = blocks.get(block)
        out += cell(bx, top, bw, rh, f"VP {vp}" if vp is not None else "", PHYS if vp is not None
                    else FREE, size=15)
        if ("block", block) in changed:
            out.append(rect(bx, top, bw, rh, "none", INK, rx=0, width=HOT))
        out.append(label(bx + bw + 8, top + rh / 2, f"第 {block} 块", 14, MUTED, anchor="start"))
    start = px + pw + 50                         # past the labels PP 0 to PP 3
    if step in (2, 5):
        pp, block = (1, 0) if step == 2 else (2, 1)
        out += flow(start, centre(pp), bx - 2, "写出", INK)
    elif step == 6:
        out.append(arrow(bx - 2, centre(1), start, centre(2), INK))
        out.append(label((bx + start) / 2 + 8, centre(1) - 2, "读回", NOTE, INK))
    return out


def swap_frames():
    """The six frames of the swapping page, and the first without the disk for
    the page before it (memory-full), on the same canvas with the cells at the
    same places, so that the next page adds only the swap space."""
    H = SWAP_PAGE + SWAP_DOTS + 4
    save_frames("swap", SWAP_W, H, [swap_frame(step) for step in range(1, 7)])
    save("memory-full", SWAP_W, H, swap_frame(1, with_disk=False))


# ---------------------------------------------------------------------------
# swap-cost

# The numbers of the page: one memory access, one page read from a solid-state
# drive and from a hard disk drive, in ns, and the share of accesses that read
# each disk in the chart (2026-12-05, the lecturer: 1% for the solid-state
# drive, 0.1% for the hard disk drive, one in a thousand for both before).
MEMORY_NS, SSD_NS, HDD_NS = 100, 100_000, 10_000_000
SSD_SHARE, HDD_SHARE = 1 / 100, 1 / 1000


def swap_cost():
    """The average memory access time on a linear axis, one bar per case: every
    access goes to memory only, 1% of them read a solid-state drive, 0.1% of
    them read a hard disk drive. A bar is the time of the memory access, in the
    orange of memory, followed by the share of the disk read, in the grey of the
    disk, so the first bar is drawn about 1/100 as long as the last. The value at
    the end of a bar is the whole average. The names of the rows are the
    lecturer's (2026-12-05: 「第一行："baseline：所有访存仅访问物理内存"，第二行
    "其中1%的访存访问固态硬盘"，第三行"其中0.1%的xxx"」), and the column of the
    names is as wide as the longest."""
    cases = (("baseline：所有访存仅访问物理内存", 0, 0),
             ("其中 1% 的访存访问固态硬盘", SSD_NS, SSD_SHARE),
             ("其中 0.1% 的访存访问机械硬盘", HDD_NS, HDD_SHARE))
    memory_us = MEMORY_NS / 1000
    totals = [memory_us + share * disk_ns / 1000 for _, disk_ns, share in cases]
    last = max(totals)
    names_left = 26                                  # 16 px inside the window
    names_right = names_left + max(tw(name, NOTE) for name, _, _ in cases)
    left, scale = names_right + 16, 56               # x of 0 µs, px per µs
    top, pitch, bh = 26, 33, 23                      # the plot, one row, one bar
    bottom = top + pitch * len(cases)
    px = lambda us: left + scale * us
    out = [title(left, 10, "平均访存时延（µs）", anchor="start")]
    first, x = swatch(px(last) - 196, 1, PHYS, "访问内存")
    second, _ = swatch(x, 1, KERN, "读磁盘")
    out += first + second
    for tick in range(0, math.floor(last) + 1, 2):
        out.append(line(px(tick), top, px(tick), bottom, GRID, 1))
        out.append(label(px(tick), bottom + 15, str(tick), SMALL, MUTED, font=MONO))
    out.append(line(left, bottom, px(last) + 8, bottom, MUTED, 1.6))
    out.append(line(left, top, left, bottom, MUTED, 1.6))
    for index, ((name, _, _), total) in enumerate(zip(cases, totals)):
        middle = top + pitch * index + pitch / 2
        out.append(label(names_right, middle, name, NOTE, INK, anchor="end"))
        out += cell(px(0), middle - bh / 2, scale * memory_us, bh, "", PHYS)
        if total > memory_us:
            out += cell(px(memory_us), middle - bh / 2, scale * (total - memory_us), bh, "",
                        KERN)
        out.append(label(px(total) + 10, middle, f"约 {round(total, 1):g} µs", NOTE, INK,
                         anchor="start"))
    # the window keeps 4 px over the title and 16 px left of the names; on the right it
    # ends 10 px past the last value as check_bounds.py estimates its width, which
    # leaves about the left margin past the value as drawn
    right = px(last) + 10 + tw(f"约 {round(last, 1):g} µs", NOTE) + 10
    save("swap-cost", round(right - 10), bottom + 30, out, left=10, top=-4)


# ---------------------------------------------------------------------------
# page replacement

REFS = [3, 2, 3, 1, 4, 3, 5, 4, 2, 3, 4, 3]
BELADY_REFS = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]


def simulate(policy, refs, count):
    """Returns one entry per access: slots after it, fault, slot touched, evicted page."""
    slots = [None] * count
    loaded, used = {}, {}
    trace = []
    for time, page in enumerate(refs):
        evicted, fault = None, page not in slots
        if not fault:
            slot = slots.index(page)
        else:
            if None in slots:
                slot = slots.index(None)
            else:
                if policy == "FIFO":
                    victim = min(slots, key=lambda p: loaded[p])
                elif policy == "LRU":
                    victim = min(slots, key=lambda p: used[p])
                else:                              # OPT: the page used latest, or never
                    def next_use(p):
                        later = [t for t in range(time + 1, len(refs)) if refs[t] == p]
                        return later[0] if later else len(refs) + 1
                    victim = max(slots, key=next_use)  # a tie leaves the first slot
                slot = slots.index(victim)
                evicted = victim
            slots[slot] = page
            loaded[page] = time
        used[page] = time
        trace.append({"slots": list(slots), "fault": fault, "slot": slot, "evicted": evicted})
    return trace


def faults(trace):
    return sum(1 for step in trace if step["fault"])


def trace_table(x, y, refs, trace, count, reveal, header=True, evict_row=True, name=None,
                total_label=True, cw=66, ch=38, label_w=96, band=None, fault_row=True,
                all_refs=False, marks=()):
    """The classic trace table. Returns (shapes, y of the bottom).

    band is the height of the rows above and below the slots (the accesses,
    the faults, the evicted pages). all_refs prints every access in the
    header, also those not yet revealed. marks is a set of ("slot", index)
    and ("evict", index): the cell an access touched, or the page it
    evicted, gets the dark edge of hot().
    """
    out, late = [], []
    left = x + label_w
    band = ch - 6 if band is None else band
    if name:
        out.append(caption(x, y + 11, name))
        y += 26
    if header:
        out.append(label(left - 12, y + band / 2, "访问", 15, MUTED, "bold", anchor="end"))
        for index, page in enumerate(refs):
            shown = all_refs or index < reveal
            out += cell(left + index * cw, y, cw, band, str(page), (FILL_GREY, LINE),
                        size=16, color=INK if shown else LINE, weight="bold", rx=0)
        y += band
    for slot in range(count):
        out.append(label(left - 12, y + ch / 2, f"物理页 {slot + 1}", 15, INK, anchor="end"))
        for index, step in enumerate(trace):
            value = step["slots"][slot] if index < reveal else None
            style = FREE
            if index < reveal and step["slot"] == slot:
                style = BAD if step["fault"] else SECOND
                if ("slot", index) in marks:
                    late.append(rect(left + index * cw, y, cw, ch, "none", INK, rx=0, width=HOT))
            out += cell(left + index * cw, y, cw, ch, "" if value is None else str(value),
                        style, size=16, weight="bold" if style is not FREE else "normal",
                        rx=0)
        y += ch
    if fault_row:
        # a fault is a cross, the deck's mark for a page that is not there
        out.append(label(left - 12, y + band / 2, "页错误", NOTE, RED, "bold", anchor="end"))
        for index, step in enumerate(trace):
            out += cell(left + index * cw, y, cw, band, "", FREE, rx=0)
            if index < reveal and step["fault"]:
                out += cross(left + index * cw + cw / 2, y + band / 2, r=5, width=2.4)
        if total_label and reveal == len(trace):
            out.append(label(left + len(trace) * cw + 12, y + band / 2,
                             f"共 {faults(trace)} 次", CAPTION, RED, "bold", anchor="start"))
        y += band
    if evict_row:
        out.append(label(left - 12, y + band / 2, "换出", 15, MUTED, "bold", anchor="end"))
        for index, step in enumerate(trace):
            shown = index < reveal and step["evicted"] is not None
            hot_cell = shown and ("evict", index) in marks
            out += cell(left + index * cw, y, cw, band, str(step["evicted"]) if shown else "",
                        FREE, size=16, color=INK if hot_cell else MUTED, rx=0,
                        weight="bold" if hot_cell else "normal")
            if hot_cell:
                late.append(rect(left + index * cw, y, cw, band, "none", INK, rx=0, width=HOT))
        y += band
    return out + late, y


def trace_legend(x, y):
    """What the two fills of a trace table mean, starting at (x, y)."""
    first, x = swatch(x, y, BAD, "页错误")
    second, _ = swatch(x, y, SECOND, "命中")
    return first + second


def policy_frames(name, policy, reveals):
    W, H = 1000, 284
    trace = simulate(policy, REFS, 3)
    frames = []
    for reveal in reveals:
        shapes, bottom = trace_table(8, 22, REFS, trace, 3, reveal)
        shapes += trace_legend(116, bottom + 14)
        frames.append(shapes)
    save_frames(name, W, H, frames)
    return trace


def belady():
    W, H = 1000, 362
    out = []
    t3, t4 = simulate("FIFO", BELADY_REFS, 3), simulate("FIFO", BELADY_REFS, 4)
    shapes, bottom = trace_table(8, 4, BELADY_REFS, t3, 3, 12, evict_row=False,
                                 name="3 个物理页", ch=29)
    out += shapes
    shapes, bottom = trace_table(8, bottom + 14, BELADY_REFS, t4, 4, 12, header=False,
                                 evict_row=False, name="4 个物理页", ch=29)
    out += shapes
    out += trace_legend(600, 6)
    save("belady", W, H, out)
    return t3, t4


EX_REVEALS = (3, 6, 9, 12)          # the accesses shown after each frame of a policy


def ex_replace():
    """The exercise: an empty table for the problem page, then every policy
    three accesses at a time, then FIFO over LRU with the accesses marked
    where the two part."""
    W, H = 1000, 262
    names = (("FIFO", "FIFO"), ("LRU", "LRU"), ("OPT", "最优策略（OPT）"))
    traces = {policy: simulate(policy, BELADY_REFS, 3) for policy, _ in names}
    frames = []
    for policy, heading in names:
        for reveal in EX_REVEALS:
            shapes, bottom = trace_table(8, 6, BELADY_REFS, traces[policy], 3, reveal,
                                         name=heading)
            shapes += trace_legend(600, 6)
            frames.append(shapes)
    # the comparison the second question asks for. The page text rests on these facts
    fifo, lru = traces["FIFO"], traces["LRU"]
    assert [step["slots"] for step in fifo[:9]] == [step["slots"] for step in lru[:9]]
    assert fifo[9]["evicted"] == 1 and lru[9]["evicted"] == 5
    assert not fifo[11]["fault"] and lru[11]["fault"] and BELADY_REFS[11] == 5
    assert 1 not in BELADY_REFS[10:]
    marks = {("evict", 9), ("slot", 11)}
    out, y = [], 6
    right = 8 + 96 + len(BELADY_REFS) * 66 + 12
    for index, (policy, trace) in enumerate((("FIFO", fifo), ("LRU", lru))):
        shapes, y = trace_table(8, y, BELADY_REFS, trace, 3, 12, header=index == 0,
                                fault_row=False, ch=26, band=24, marks=marks)
        out += shapes
        middle = y - 24 - 39                # the middle of the three slot rows
        out.append(label(right, middle - 12, policy, CAPTION, INK, "bold", anchor="start"))
        out.append(label(right, middle + 12, f"共 {faults(trace)} 次", CAPTION, RED, "bold",
                         anchor="start"))
        y += 8
    assert y - 8 <= bottom, (y, bottom)     # no lower than the tables of the other frames
    frames.append(out)
    save_frames("ex-replace", W, H, frames)
    shapes, bottom = trace_table(8, 6, BELADY_REFS, fifo, 3, 0, all_refs=True)
    save("ex-replace-blank", W, bottom + 6, shapes)
    return {policy: faults(trace) for policy, trace in traces.items()}


# ---------------------------------------------------------------------------
# the clock hand

def clock_frames():
    """The ring alone, a side figure. A step is told by what the frame draws:
    the hand, the dark edge of the page whose bit has just changed, and the
    evicted page leaving the ring."""
    W, H = 320, 320
    cx, cy, radius = 160, 148, 118
    names = [4, 7, 2, 6, 3, 1]
    bits = [1, 1, 0, 1, 0, 1]
    assert sum(bits) == 4
    hw, hh = 92, 48
    frames = []
    # simulate the selection: names, bits, hand, the slot just changed, the page evicted
    state_names, state_bits, hand = list(names), list(bits), 0
    snapshots = [(list(state_names), list(state_bits), hand, None, None)]
    while True:
        if state_bits[hand]:
            state_bits[hand] = 0
            snapshots.append((list(state_names), list(state_bits), (hand + 1) % 6, hand, None))
            hand = (hand + 1) % 6
        else:
            victim = state_names[hand]
            state_names[hand], state_bits[hand] = 9, 1
            snapshots.append((list(state_names), list(state_bits), (hand + 1) % 6, hand,
                              victim))
            break
    assert len(snapshots) == 4 and snapshots[-1][3:] == (2, 2)

    def position(index):
        angle = math.radians(-90 + 60 * index)
        return cx + radius * math.cos(angle), cy + radius * math.sin(angle)

    for names_now, bits_now, hand_now, changed, victim in snapshots:
        out = [circle(cx, cy, radius, "none", LINE, 1.6)]
        for index in range(6):
            x, y = position(index)
            focus = index == changed
            style = hot(PHYS) if focus else PHYS
            out.append(rect(x - hw / 2, y - hh / 2, hw, hh, style[0], style[1], rx=6,
                            width=HOT if focus else 1.6))
            out.append(title(x, y - 9, f"页 {names_now[index]}"))
            out.append(label(x, y + 12, f"A = {bits_now[index]}", 15,
                             PURPLE if bits_now[index] else MUTED,
                             "bold" if bits_now[index] else "normal", font=MONO))
        # the hand points at the page it is about to examine
        tx, ty = position(hand_now)
        dx, dy = tx - cx, ty - cy
        dist = math.hypot(dx, dy)
        ux, uy = dx / dist, dy / dist
        t = min((hw / 2) / abs(ux) if ux else 1e9, (hh / 2) / abs(uy) if uy else 1e9)
        out.append(arrow(cx, cy, tx - ux * (t + 4), ty - uy * (t + 4), INK, 3))
        out.append(circle(cx, cy, 7, INK, INK))
        if victim is not None:
            # the evicted page leaves the ring: dashed, it is no longer in memory
            x, y = position(changed)
            top = y + hh / 2 + 36
            out.append(arrow(x, y + hh / 2 + 3, x, top - 3, INK))
            out.append(label(x + 10, (y + hh / 2 + top) / 2, "换出", NOTE, INK, anchor="start"))
            out.append(rect(x - 40, top, 80, 34, PHYS[0], PHYS[1], rx=6, width=1.6, dash=DASH))
            out.append(title(x, top + 17, f"页 {victim}"))
        frames.append(out)
    save_frames("clock", W, H, frames)


# ---------------------------------------------------------------------------
# hit rates

def workload(seed=42, pages=100, accesses=10000, hot=20, share=0.8):
    rng = random.Random(seed)
    refs = []
    for _ in range(accesses):
        if rng.random() < share:
            refs.append(rng.randrange(hot))
        else:
            refs.append(hot + rng.randrange(pages - hot))
    return refs


def hit_rate(refs, size, policy):
    if size == 0:
        return 0.0
    following, seen = [0] * len(refs), {}
    for index in range(len(refs) - 1, -1, -1):
        following[index] = seen.get(refs[index], len(refs) + 1)
        seen[refs[index]] = index
    key, order, accessed, hand, hits = {}, [], {}, 0, 0
    for index, page in enumerate(refs):
        if page in key:
            hits += 1
            if policy == "LRU":
                key[page] = index
            elif policy == "OPT":
                key[page] = following[index]
            elif policy == "CLOCK":
                accessed[page] = 1
            continue
        if len(key) >= size:
            if policy == "OPT":
                victim = max(key, key=key.get)
            elif policy == "LRU":
                victim = min(key, key=key.get)
            elif policy == "FIFO":
                victim = order.pop(0)
            else:
                while accessed[order[hand]]:
                    accessed[order[hand]] = 0
                    hand = (hand + 1) % len(order)
                victim = order[hand]
                order[hand] = page
                del accessed[victim]
                hand = (hand + 1) % len(order)
            del key[victim]
        elif policy == "CLOCK":
            order.append(page)
        key[page] = following[index] if policy == "OPT" else index
        if policy == "FIFO":
            order.append(page)
        if policy == "CLOCK":
            accessed[page] = 1
    return hits / len(refs)


SIZES = [0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 35, 40, 45, 50,
         60, 70, 80, 90, 100]
# In a chart the hues are series, the only figure where they are.
POLICIES = (("OPT", "最优策略（OPT）", BLUE, None), ("LRU", "LRU", ORANGE, None),
            ("CLOCK", "时钟算法", GREEN, DASH), ("FIFO", "FIFO", PURPLE, None))
CURVE = 2.6                         # width of a curve of the chart


def policy_chart():
    W, H = 600, 410
    refs = workload()
    curves = {name: [(size, hit_rate(refs, size, name)) for size in SIZES]
              for name, *_ in POLICIES}
    left, right, top, bottom = 64, 584, 38, 354
    px = lambda size: left + (right - left) * size / 100
    py = lambda rate: bottom - (bottom - top) * rate
    out = [title(left - 46, 12, "命中率", anchor="start")]
    for tick in range(0, 101, 20):
        out.append(line(px(tick), top, px(tick), bottom, GRID, 1))
        out.append(label(px(tick), bottom + 18, str(tick), 14, MUTED, font=MONO))
    for tick in range(0, 11, 2):
        rate = tick / 10
        out.append(line(left, py(rate), right, py(rate), GRID, 1))
        out.append(label(left - 8, py(rate), f"{tick * 10}%", 14, MUTED, anchor="end",
                         font=MONO))
    out.append(line(left, bottom, right, bottom, MUTED, 1.6))
    out.append(line(left, top, left, bottom, MUTED, 1.6))
    out.append(title((left + right) / 2, bottom + 44, "物理页数"))
    out.append(line(px(20), top, px(20), bottom, LINE, 1.6, dash=DASH))
    out.append(label(px(20) + 6, top + 13, "频繁访问的页数", 14, MUTED, anchor="start"))
    for name, _, color, dash in POLICIES:
        points = " ".join(f"{px(size):.1f},{py(rate):.1f}" for size, rate in curves[name])
        d = f' stroke-dasharray="{dash}"' if dash else ""
        out.append(f'<polyline points="{points}" fill="none" stroke="{color}" '
                   f'stroke-width="{CURVE}" stroke-linejoin="round"{d}/>')
    # legend
    lx, ly = 330, 254
    out.append(rect(lx - 12, ly - 18, 262, 112, WHITE, LINE, rx=6, width=1.2))
    for index, (name, heading, color, dash) in enumerate(POLICIES):
        shapes, _ = key(lx, ly + 4 + index * 26, color, [(heading, FONT)], dash=dash, length=40,
                        width=CURVE)
        out += shapes
    save("policy-chart", W, H, out)
    return curves


# ---------------------------------------------------------------------------
# reclaim-timing

def reclaim_timing():
    """What a fault waits for: on a time axis, swapping out only when no page is
    free (a write, then the read) against writing out ahead of time (the read
    alone). The two disk operations have one length."""
    W, H = 1000, 300
    x0, op = 440, 220                  # the fault, the length of one disk operation
    axis_left, axis_right = 180, 980
    rows = [(62, "页错误时才换出"), (188, "提前换出")]
    bh = 40
    out = []
    for index, (y, name) in enumerate(rows):
        out.append(title(4, y + bh / 2, name, anchor="start"))
        out += tag(x0, y - 22, "页错误", BAD)
        out.append(line(x0, y - 9, x0, y, RED, 2))
        if index == 0:
            ops = [(x0, "写出牺牲页"), (x0 + op, "读入所需的页")]
        else:
            # written out earlier, while some pages were still free
            out += cell(x0 - 20 - op, y, op, bh, "提前写出", KERN, size=NOTE, font=FONT, dash=DASH)
            ops = [(x0, "读入所需的页")]
        for left, s in ops:
            out += cell(left, y, op, bh, s, KERN, size=NOTE, font=FONT)
        end = ops[-1][0] + op
        out += tag(end, y - 22, "继续运行", SECOND, anchor="start")
        out.append(line(end, y - 9, end, y, GREEN, 2))
        out += brace(x0, end, y + bh + 6, INK, "进程等待")
    out.append(arrow(axis_left, H - 18, axis_right, H - 18, MUTED))
    out.append(label(axis_right, H - 36, "时间", NOTE, MUTED, anchor="end"))
    save("reclaim-timing", W, H, out)


# ---------------------------------------------------------------------------
# watermarks

def watermarks():
    """The three levels, what runs in each range, and the OOM killer after
    direct reclaim. The rules are on the slide."""
    W, H = 350, 414
    colx, colw = 40, 76
    top, bottom = 40, 400
    high, low, minimum = 108, 208, 290
    out = [title(colx, 14, "空闲页数", anchor="start")]
    bands = [(top, high, FREE), (high, low, FREE), (low, minimum, KERN), (minimum, bottom, BAD)]
    for y0, y1, style in bands:
        out.append(rect(colx, y0, colw, y1 - y0, style[0], style[1], rx=0, width=1.4))
    out.append(arrow(colx - 14, bottom, colx - 14, top - 4, MUTED, 2))
    for name, y in (("high", high), ("low", low), ("min", minimum)):
        out.append(line(colx, y, colx + colw + 30, y, INK, 2, dash=DASH))
        out.append(title(colx + colw + 36, y, name, anchor="start", font=MONO))
    tx = colx + colw + 92
    parts = lambda verb: [("kswapd", MONO, INK, "normal"), (" " + verb, FONT, INK, "normal")]
    out += label_line(tx, (top + high) / 2 + NOTE * 0.36, parts("睡眠"), NOTE)
    # kswapd is woken at low and writes pages out until the free pages are back at high
    out.append(arrow(tx + 8, low - 4, tx + 8, high + 5, INK))
    out += label_line(tx + 22, (high + low) / 2 + NOTE * 0.36, parts("换出"), NOTE)
    # below min the allocating process writes pages out itself; when that frees too little,
    # the OOM killer ends a process
    out.append(label(tx, minimum + 22, "直接回收", NOTE, INK, anchor="start"))
    out.append(arrow(tx + 8, minimum + 36, tx + 8, bottom - 36, INK))
    out.append(label(tx + 22, (minimum + bottom) / 2 + 5, "仍不够", NOTE, INK, anchor="start"))
    out += tag(tx - 2, bottom - 20, "OOM killer", BAD, anchor="start")
    save("watermarks", W, H, out)


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    swap_frames()
    swap_cost()
    opt = policy_frames("policy-opt", "OPT", (4, 5, 9, 12))
    fifo = policy_frames("policy-fifo", "FIFO", (4, 6, 9, 12))
    belady_traces = belady()
    lru = policy_frames("policy-lru", "LRU", (4, 6, 9, 12))
    clock_frames()
    curves = policy_chart()
    reclaim_timing()
    watermarks()
    answers = ex_replace()
    print("faults OPT/FIFO/LRU:", faults(opt), faults(fifo), faults(lru))
    print("belady 3/4:", faults(belady_traces[0]), faults(belady_traces[1]))
    print("ex-replace:", answers)
