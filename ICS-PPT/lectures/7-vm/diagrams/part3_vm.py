#!/usr/bin/env python3
"""Part 2: virtual memory management.

Writes demand-request, page-fault-flow, fault-return, demand-1..3, vm-rss, areas, fault-cases,
memory-mapping, process-areas, mmap-file, shared-mapping, mapping-write, private-naive, cow-1..3, fork-cow,
huge-page-use, pte-bits, ex-count-1..4, ex-fault and ex-fault-1..7 into ../assets. No page shows memory-mapping,
fork-cow, huge-page-use or ex-count-1..4 any more (their pages were rewritten or deleted on
2026-11-29), nor ex-fault-1..7 (replaced by ex-fault on 2026-11-30); they stay until the lecturer decides on
them. The process-switch figures moved to part2_levels.py with their pages.

demand-request is the state before the frames of demand: the same canvas and
layout, with no access drawn. The frames of demand and cow carry no caption line:
a tag in the frame names the step, and the page's notes tell it. fork-cow and
ex-count keep a short name per panel or step (the call or the statement of the
page's listing), and ex-fault-1..7 a caption line per execution of the instruction.
"""

from vmkit import *


def ptes(x, y, pitch, h, style, rows, widths, mirror=False):
    """A per-process table: virtual page | R/W | PPN (mirrored: PPN | R/W | VP).

    rows: dicts with name, rw, ppn and the optional flags rw_hot, ppn_hot, rw_bad.
    Returns (shapes, x of the PPN cell's outer edge, centre y of every row).
    """
    vw, rww, ppw = widths
    order = [("vp", vw), ("rw", rww), ("ppn", ppw)]
    if mirror:
        order.reverse()
    out, edge, centres = [], None, []
    lefts, cx = {}, x
    for key, w in order:
        lefts[key] = cx
        cx += w
    for key, text in (("rw", "R/W"), ("ppn", "PPN")):
        out.append(label(lefts[key] + (rww if key == "rw" else ppw) / 2, y - 13, text, 14,
                         MUTED, font=MONO))
    for index, row in enumerate(rows):
        top = y + index * pitch
        centres.append(top + h / 2)
        out += cell(lefts["vp"], top, vw, h, row["name"], style, size=15,
                    font=FONT if not row["name"].startswith("VP") else MONO)
        rw_style = BAD if row.get("rw_bad") else KERN
        out += cell(lefts["rw"], top, rww, h, row["rw"], hot(rw_style) if row.get("rw_hot")
                    else rw_style, size=16, width=HOT if row.get("rw_hot") else 1.4,
                    weight="bold" if row.get("rw_hot") else "normal")
        out += cell(lefts["ppn"], top, ppw, h, row["ppn"],
                    hot(PHYS) if row.get("ppn_hot") else PHYS, size=16,
                    width=HOT if row.get("ppn_hot") else 1.4,
                    weight="bold" if row.get("ppn_hot") else "normal")
    edge = lefts["ppn"] + (ppw if not mirror else 0)
    return out, edge, centres


# ---------------------------------------------------------------------------


def pte_bits():
    unit, flag = 9, 54                      # px per bit in the runs, px per named flag bit
    parts = [(1, "XD", KERN, "63"), (11, "", FREE, ""), (40, "物理页号 PPN，40 位", PHYS, ""),
             (9, "", FREE, ""),
             (1, "U/S", KERN, "2"), (1, "R/W", KERN, "1"), (1, "P", KERN, "0")]
    widths = [flag if bits == 1 else bits * unit for bits, *_ in parts]
    x0 = 2                                  # the bar fills the canvas: the footnote mark sits at its corner
    W, H = sum(widths) + 2 * x0, 118
    top, high = 44, 44
    out = [title(x0, 20, "PTE，64 位", anchor="start")]
    x = x0
    for (bits, name, style, bit), w in zip(parts, widths):
        out += cell(x, top, w, high, name, style, size=16,
                    font=FONT if name.startswith("物理") else MONO, rx=0,
                    weight="bold" if name else "normal")
        if bit:
            out.append(label(x + w / 2, top + high + 16, bit, 14, MUTED, font=MONO))
        if name.startswith("物理"):
            out.append(label(x + 4, top + high + 16, "51", 14, MUTED, anchor="start",
                             font=MONO))
            out.append(label(x + w - 4, top + high + 16, "12", 14, MUTED, anchor="end",
                             font=MONO))
        x += w
    save("pte-bits", W, H, out)


def page_fault_flow():
    # Only the case where the valid bit is 0: the permission case comes with the areas, and where the
    # handler returns to is the question this figure leaves, so the way back is
    # labelled 返回程序 and nothing more.
    W, H = 960, 132
    top, high = 16, 60
    mid = top + high / 2
    out = node(30, top, 150, high, "处理器", PLAIN)
    out += node(340, top, 150, high, "MMU", HARD, sub="有效位为 0")
    out += node(700, top, 200, high, "页错误处理程序", KERN, sub="分配物理页，设置 PTE")
    out += flow(180, mid, 338, "虚拟地址", BLUE)
    out += flow(492, mid, 698, "页错误", RED)
    out.append(elbow([(800, top + high + 2), (800, 112), (105, 112), (105, top + high + 2)],
                     INK))
    out.append(label(452, 100, "返回程序", 15, INK))
    save("page-fault-flow", W, H, out, left=-15)


def fault_return():
    # The two addresses the CPU keeps when it raises a page fault: CR2 holds the
    # address of the access (here the byte at 0x7f5e2010, in VP 0x7f5e2), and the
    # return address is that of the instruction that made it, which did not
    # complete. Code on the left, data on the right, each box's arrow points to
    # what its address names. The rows of the two columns line up with the boxes.
    W, H = 900, 176
    rh, top = 44, 40
    ax, cx, cw = 88, 96, 232            # code: address labels end at ax, cells at cx
    bx, nw, vw = 410, 96, 124           # boxes: name cell, value cell
    dx, dw = 724, 150                   # data
    code = [("0x401136", "movq  %rdi, %rax"), ("0x401139", "movb  $1, (%rax)"),
            ("0x40113c", "ret")]
    out = [title(cx + cw / 2, 16, "代码"), title(dx + dw / 2, 16, "数据")]
    for index, (addr, inst) in enumerate(code):
        y = top + index * rh
        hot_row = index == 1
        out += cell(cx, y, cw, rh, inst, hot(VIRT) if hot_row else VIRT, size=15,
                    width=HOT if hot_row else 1.4, weight="bold" if hot_row else "normal")
        out.append(label(ax, y + rh / 2, addr, 14, MUTED, anchor="end", font=MONO))
    for index in range(3):
        y = top + index * rh
        hot_row = index == 2
        out += cell(dx, y, dw, rh, f"VP 0x7f5e{index}", hot(VIRT) if hot_row else VIRT,
                    size=15, width=HOT if hot_row else 1.4,
                    weight="bold" if hot_row else "normal")
    high = 34
    ret_y = top + rh + rh / 2           # beside the faulting instruction
    cr2_y = top + 2 * rh + rh / 2       # beside the page it accessed
    out += cell(bx, ret_y - high / 2, nw, high, "返回地址", KERN, size=15, font=FONT)
    out += cell(bx + nw, ret_y - high / 2, vw, high, "0x401139", KERN, size=15)
    out += cell(bx, cr2_y - high / 2, nw, high, "CR2", PLAIN, size=15, font=FONT,
                weight="bold")
    out += cell(bx + nw, cr2_y - high / 2, vw, high, "0x7f5e2010", PLAIN, size=15)
    out.append(arrow(bx - 2, ret_y, cx + cw + 2, ret_y, INK, 2))
    out.append(arrow(bx + nw + vw + 2, cr2_y, dx - 2, cr2_y, BLUE, 2))
    save("fault-return", W, H, out)


def demand_frame(step):
    """One state of a first access. step 0: the pages are requested and no access
    is drawn; 1: the access finds the valid bit 0; 2: the handler has allocated PP 3; 3: the
    instruction runs again and the translation succeeds."""
    rh, top = 40, 74
    vx, vw = 20, 110
    tx, cols = 240, (90, 100)
    px, pw = 600, 120
    sx = tx + sum(cols)
    free_rows = {1, 3, 4}
    out = [title(vx + vw / 2, 18, "虚拟页")]
    for index in range(4):
        out += cell(vx, top + index * rh, vw, rh, f"VP {index}", VIRT, size=15)
    rows = [["0", "–"] for _ in range(4)]
    styles = {}
    if step == 1:
        styles[(2, 0)] = BAD
    elif step >= 2:
        rows[2] = ["1", "3"]
        styles[(2, 0)] = SECOND
        styles[(2, 1)] = PHYS
    out.append(title(tx + sum(cols) / 2, 18, "页表"))
    table, _ = grid(tx, top - rh, list(cols), rows, rh=rh, header=["有效位", "PPN"],
                    styles=styles, size=16)
    out += table
    out.append(title(px + pw / 2, 18, "物理内存"))
    items = []
    for index in range(5):
        if index == 3 and step >= 2:
            items.append(("VP 2", "", PHYS))
        elif index in free_rows:
            items.append(("空闲", "", FREE))
        else:
            items.append(("已分配", "", USED))
    for index, (name, _, style) in enumerate(items):
        out += cell(px, top + index * rh, pw, rh, name, style, size=15,
                    font=MONO if name.startswith("VP") else FONT,
                    color=MUTED if name == "空闲" else INK)
        out.append(label(px + pw + 10, top + index * rh + rh / 2, f"PP {index}", 14, MUTED,
                         anchor="start", font=MONO))
    if step == 0:
        return out
    y2 = top + 2 * rh + rh / 2
    out += flow(vx + vw + 2, y2, tx - 2, "访问", BLUE)
    if step == 1:
        out += cross(sx + 36, y2, 8)
        out += tag(sx + 112, y2, "页错误", BAD)
    else:
        out.append(arrow(sx + 2, y2, px - 2, top + 3 * rh + rh / 2, ORANGE, 2))
        out += tag((sx + px) / 2, (y2 + top + 3 * rh + rh / 2) / 2,
                   "分配物理页" if step == 2 else "翻译成功", SECOND)
    return out


def demand():
    W, H = 784, 286
    save("demand-request", W, H, demand_frame(0))
    save_frames("demand", W, H, [demand_frame(step) for step in (1, 2, 3)])


def vm_rss():
    """The example of demand-1..3 a little later: the program has also
    accessed VP 0, which got PP 1. Same columns as demand-1..3, with no
    access drawn. All four requested pages count in the virtual memory size,
    the two with a physical page (orange) in the resident set size."""
    W, H = 784, 316
    rh, top = 40, 74
    vx, vw = 20, 110
    tx, cols = 240, (90, 100)
    px, pw = 600, 120
    sx = tx + sum(cols)
    mapped = {0: 1, 2: 3}                       # VP -> PP
    holder = {pp: vp for vp, pp in mapped.items()}
    out = [title(vx + vw / 2, 18, "虚拟页"), title(tx + sum(cols) / 2, 18, "页表"),
           title(px + pw / 2, 18, "物理内存")]
    for index in range(4):
        out += cell(vx, top + index * rh, vw, rh, f"VP {index}", VIRT, size=15)
    rows = [["1", str(mapped[vp])] if vp in mapped else ["0", "–"] for vp in range(4)]
    styles = {}
    for vp in mapped:
        styles[(vp, 0)] = SECOND
        styles[(vp, 1)] = PHYS
    table, _ = grid(tx, top - rh, list(cols), rows, rh=rh, header=["有效位", "PPN"],
                    styles=styles, size=16)
    out += table
    for index in range(5):
        if index in holder:
            name, style = f"VP {holder[index]}", PHYS
        elif index in (0, 2):
            name, style = "已分配", USED
        else:
            name, style = "空闲", FREE
        out += cell(px, top + index * rh, pw, rh, name, style, size=15,
                    font=MONO if name.startswith("VP") else FONT,
                    color=MUTED if name == "空闲" else INK)
        out.append(label(px + pw + 10, top + index * rh + rh / 2, f"PP {index}", 14, MUTED,
                         anchor="start", font=MONO))
    for vp, pp in mapped.items():
        out.append(arrow(sx + 2, top + vp * rh + rh / 2, px - 2, top + pp * rh + rh / 2,
                         ORANGE, 2))
    y = top + 5 * rh + 26                       # one line under the lowest column
    out += tag(vx, y, "虚拟内存大小：4 页", VIRT, anchor="start")
    out += tag(px, y, "常驻集大小：2 页", PHYS, anchor="start")
    save("vm-rss", W, H, out)


def areas():
    W, H = 400, 356
    top, gap = 44, 26
    sx, sw = 2, 140
    rx, rw = 250, 148
    out = [title(sx + sw / 2, 20, "虚拟地址空间"),
           title(rx + rw / 2, 20, "vm_area_struct", font=MONO)]
    fields = ["vm_start", "vm_end", "vm_flags", "vm_file"]
    fh = 23                                     # one field of the record written out
    y = top
    for index, (name, high) in enumerate((("栈", len(fields) * fh), ("数据", 52), ("代码", 52))):
        out += cell(sx, y, sw, gap, "⋮", FREE, size=15, font=MONO)
        y += gap
        out += cell(sx, y, sw, high, name, VIRT, size=16, font=FONT)
        mid = y + high / 2
        if index == 0:
            # the record of this area, field by field; its two addresses are the area's edges
            for row, field in enumerate(fields):
                out.append(rect(rx, y + row * fh, rw, fh, KERN[0], KERN[1], rx=0, width=1.4))
                out.append(label(rx + 14, y + row * fh + fh / 2, field, NOTE, INK, anchor="start",
                                 font=MONO))
            for edge, field in ((y, "vm_end"), (y + high, "vm_start")):
                out.append(line(sx + sw, edge, sx + sw + 8, edge, MUTED, 1.4))
                out.append(label(sx + sw + 12, edge, field, SMALL, MUTED, anchor="start",
                                 font=MONO))
        else:
            out += cell(rx, mid - 16, rw, 32, "⋯", KERN, size=16, font=MONO)
        out.append(arrow(sx + sw + 2, mid, rx - 2, mid, MUTED))
        y += high
    out += cell(sx, y, sw, gap, "⋮", FREE, size=15, font=MONO)
    save("areas", W, H, out)


def fault_cases():
    # Steps of 70 px (a node of 44 and an arrow of 26) on a canvas of 422: the page
    # puts a full-width line above the chart and its list beside it, and shows the
    # chart at its canvas width, so it is kept short and narrow.
    # 2026-11-30: "区域" became "虚拟内存区域", so the two questions are 12 characters
    # (192 px at size 16): the left column widened from 196 to 220, the SIGSEGV boxes
    # narrowed from 140 to 126 and moved right, so the arrows keep their length.
    W, H = 422, 274
    mx, mw = 20, 220
    ox, ow = 286, 126
    pitch, high = 70, 44
    rows = [10 + k * pitch for k in range(4)]
    out = node(mx, rows[0], mw, high, "页错误处理程序", KERN)
    out.append(arrow(mx + mw / 2, rows[0] + high, mx + mw / 2, rows[1], INK))
    for k, (ask, n) in enumerate((("地址在某个虚拟内存区域中？", 1), ("虚拟内存区域允许这种访问？", 2)),
                                 start=1):
        top = rows[k]
        out += node(mx, top, mw, high, ask, KERN, size=16)
        out += flow(mx + mw, top + high / 2, ox - 2, "否", RED)
        out += node(ox, top, ow, high, "SIGSEGV", BAD, size=16, font=MONO, sub="进程终止")
        out += badge(ox, top, n)
        out.append(arrow(mx + mw / 2, top + high, mx + mw / 2, rows[k + 1], INK))
        out.append(label(mx + mw / 2 + 12, top + high + (pitch - high) / 2, "是", NOTE, GREEN,
                         anchor="start"))
    out += node(mx, rows[3], mw, high, "分配物理页", SECOND, size=16)
    out += badge(mx, rows[3], 3)
    save("fault-cases", W, H, out)


def memory_mapping():
    W, H = 440, 340
    sx, sw = 4, 164
    top, rh, pitch = 44, 46, 54
    names = ["栈", "堆", "未初始化的全局变量", "已初始化的数据", "代码"]
    out = [title(sx + sw / 2, 20, "虚拟地址空间")]
    for index, name in enumerate(names):
        out += cell(sx, top + index * pitch, sw, rh, name, VIRT, size=15, font=FONT, rx=0)
    anon_top, anon_bottom = top, top + 2 * pitch + rh
    out += vbrace(sx + sw + 8, anon_top, anon_bottom, MUTED, "", depth=8)[:1]
    out.append(label(sx + sw + 30, (anon_top + anon_bottom) / 2, "没有文件", TITLE, INK,
                     weight="bold", anchor="start"))
    dw = 130
    dx = W - 4 - dw
    dy = top + 3 * pitch - 14
    out.append(title(dx + dw / 2, dy - 22, "磁盘"))
    out += disk(dx, dy, dw, 2 * pitch + 28, "same_addr", KERN, size=16)
    for index in (3, 4):
        y = top + index * pitch + rh / 2
        out.append(arrow(sx + sw + 2, y, dx - 2, y, MUTED))
    save("memory-mapping", W, H, out)


def process_areas():
    """The areas of an ordinary process, one column from high addresses (top)
    to low, in the names of heap-brk (part 4). The unused ranges between them
    are the ⋮ cells of areas. Braces on the right group the areas by what a
    page holds at its first access: the program file, a library file, zeros."""
    W, H = 306, 392
    sx, sw = 4, 176
    top, rh, gap = 40, 36, 28
    rows = [("栈", rh), (None, gap), ("库的代码与数据", 48), (None, gap), ("堆", rh),
            ("未初始化的全局变量", rh), ("已初始化的全局变量", rh), ("只读数据", rh), ("代码", rh),
            (None, gap)]
    out = [title(sx + sw / 2, 16, "虚拟地址空间"), title(sx + sw + 24, 16, "页的初始内容",
                                                        anchor="start")]
    edges, y = [], top
    for name, high in rows:
        edges.append(y)
        if name is None:
            out += cell(sx, y, sw, high, "⋮", FREE, size=15, font=MONO)
        else:
            out += cell(sx, y, sw, high, name, VIRT, size=15, font=FONT)
        y += high
    edges.append(y)
    # (first row, last row) of each group and what its pages hold
    for first, last, text in ((0, 0, "全为 0"), (2, 2, "来自库文件"), (4, 5, "全为 0"),
                              (6, 8, "来自程序文件")):
        out += vbrace(sx + sw + 8, edges[first] + 3, edges[last + 1] - 3, INK, text, size=NOTE)
    save("process-areas", W, H, out)


def mmap_file():
    W, H = 400, 300
    fx, fw = 108, 80
    top = 44
    parts = [(66, ""), (120, ""), (44, "")]
    out = [title(fx + fw / 2, 20, "fd 所指的文件")]
    y = top
    bounds = [top]
    for high, _ in parts:
        out.append(rect(fx, y, fw, high, KERN[0], KERN[1], rx=0, width=1.4))
        y += high
        bounds.append(y)
    out.append(rect(fx, bounds[1], fw, parts[1][0], *hot(KERN), rx=0, width=HOT))
    out += vbrace(fx - 2, bounds[0], bounds[1], MUTED, "offset", size=15, right=False)
    out += vbrace(fx - 2, bounds[1], bounds[2], INK, "length", size=15, right=False)
    ax, aw = 296, 80
    out += cell(ax, bounds[1], aw, parts[1][0], "", VIRT, rx=0)
    centre = (bounds[1] + bounds[2]) / 2
    out.append(title(ax + aw / 2, centre - 11, "虚拟内存"))
    out.append(title(ax + aw / 2, centre + 11, "区域"))
    out += flow(fx + fw + 4, (bounds[1] + bounds[2]) / 2, ax - 2, "mmap", INK, size=15,
                font=MONO)
    out += label_line(ax, bounds[1] - 12, [("返回 ", FONT, INK, "normal"),
                                           ("addr", MONO, INK, "normal")], size=15)
    out.append(label(ax + aw / 2, bounds[2] + 18, "prot, flags", 15, INK, font=MONO))
    save("mmap-file", W, H, out)


def shared_mapping():
    # 2026-11-30: cells and gaps narrowed (canvas 514 -> 448), so that the page, which shows
    # the figure 420 wide beside its question, scales it little; private-naive follows
    top, rh = 70, 50
    vw, ptew = 84, 42
    pages = [("0x7a1000", "0x5c3000", "7"), ("0x7a2000", "0x5c4000", "8"),
             ("0x7a3000", "0x5c5000", "9")]
    mw, reach = 100, 40
    mx = 8 + vw + ptew + reach
    W, H = 2 * mx + mw, 342
    out = []
    out += tag(8 + (vw + ptew) / 2, 20, "进程 1", VIRT)
    out += tag(W - 8 - (vw + ptew) / 2, 20, "进程 2", SECOND)
    out.append(title(mx + mw / 2, 20, "物理内存"))
    out.append(label(8 + vw / 2, 50, "虚拟页", 14, MUTED))
    out.append(label(8 + vw + ptew / 2, 50, "PPN", 14, MUTED, font=MONO))
    out.append(label(W - 8 - vw / 2, 50, "虚拟页", 14, MUTED))
    out.append(label(W - 8 - vw - ptew / 2, 50, "PPN", 14, MUTED, font=MONO))
    for index, (first, second, ppn) in enumerate(pages):
        y = top + index * rh
        out += cell(8, y, vw, rh, first, VIRT, size=15)
        out += cell(8 + vw, y, ptew, rh, ppn, PHYS, size=16)
        out += cell(W - 8 - vw, y, vw, rh, second, SECOND, size=15)
        out += cell(W - 8 - vw - ptew, y, ptew, rh, ppn, PHYS, size=16)
        out.append(rect(mx, y, mw, rh, PHYS[0], PHYS[1], rx=0, width=1.4))
        out.append(label(mx + mw / 2, y + rh / 2 - 9, f"PP {ppn}", 16, INK, font=MONO))
        out.append(label(mx + mw / 2, y + rh / 2 + 11, f"文件第 {index} 页", 14, MUTED))
        out.append(arrow(8 + vw + ptew + 2, y + rh / 2, mx - 2, y + rh / 2, BLUE))
        out.append(arrow(W - 8 - vw - ptew - 2, y + rh / 2, mx + mw + 2, y + rh / 2, GREEN))
    dtop = top + 3 * rh + 56
    out += disk(mx, dtop, mw, 62, "文件", KERN, size=16)
    out.append(arrow(mx + mw / 2, dtop - 2, mx + mw / 2, top + 3 * rh + 3, MUTED))
    out.append(label(mx + mw / 2 + 12, top + 3 * rh + 28, "读入一次", 15, MUTED,
                     anchor="start"))
    save("shared-mapping", W, H, out)


def mapping_write():
    """What process 1's write changes under a shared and under a private mapping.

    Two panels side by side, each the same row: the write, process 1's region, the file,
    process 2's region, joined by dashed lines (both regions map the file). Every cell holds
    what is there after process 1 writes: under the shared mapping process 2 and the file see
    the new content, under the private mapping they keep the old. A cell whose content the
    write changed has a dark edge. The write comes in from the left, so the figure stays one
    row high and leaves the page room for private-naive below it.
    """
    wa, row, gap = 52, 436, 48
    pw = wa + row
    W, H = 8 + pw + gap + pw + 8, 119
    cw, ch, top = 100, 44, 60
    dw, dh = 110, 62
    out = []
    for index, (name, shared) in enumerate((("共享映射", True), ("私有映射", False))):
        ox = 8 + index * (pw + gap)
        mid = top + ch / 2
        x1, x2, dx = ox + wa, ox + pw - cw, ox + wa + row / 2 - dw / 2
        out.append(title(ox + wa + row / 2, 12, name))
        out += tag(x1 + cw / 2, 40, "进程 1", VIRT)
        out += tag(x2 + cw / 2, 40, "进程 2", SECOND)
        seen = "新内容" if shared else "原内容"
        out += cell(x1, top, cw, ch, "新内容", hot(VIRT), size=16, font=FONT, width=HOT,
                    weight="bold")
        out += cell(x2, top, cw, ch, seen, hot(SECOND) if shared else SECOND, size=16,
                    font=FONT, width=HOT if shared else 1.4,
                    weight="bold" if shared else "normal")
        drum = disk(dx, mid - dh / 2, dw, dh, "", hot(KERN) if shared else KERN)
        if shared:
            drum = [s.replace('stroke-width="1.6"', f'stroke-width="{HOT}"') for s in drum]
        out += drum
        out.append(label(dx + dw / 2, mid - 1, "文件", TITLE, INK, "bold"))
        out.append(label(dx + dw / 2, mid + 19, seen, NOTE, INK,
                         "bold" if shared else "normal"))
        for left, right in ((x1 + cw + 2, dx - 2), (dx + dw + 2, x2 - 2)):
            out.append(line(left, mid, right, mid, MUTED, 2, dash=DASH))
            out.append(label((left + right) / 2, mid - 12, "映射", SMALL, MUTED))
        # process 1 writes: the arrow comes in from the left of its cell
        out.append(arrow(ox, mid, x1 - 2, mid, BLUE))
        out.append(label(ox + (wa - 2) / 2, mid - 14, "写入", NOTE, BLUE, "bold"))
    save("mapping-write", W, H, out)


def private_naive():
    """The naive private mapping: shared-mapping's two processes, each with its own copy.

    Same rows, cells, addresses and file as shared-mapping, so the two figures compare:
    the physical memory holds two columns, process 1's copy (PP 7-9) and process 2's
    (PP 10-12), each copied from the file when the mapping is made.
    """
    top, rh = 70, 50
    vw, ptew = 84, 42
    first = ["0x7a1000", "0x7a2000", "0x7a3000"]
    second = ["0x5c3000", "0x5c4000", "0x5c5000"]
    mw, gap, reach = 100, 16, 40
    mx1 = 8 + vw + ptew + reach
    mx2 = mx1 + mw + gap
    W, H = 2 * mx1 + 2 * mw + gap, 342
    out = []
    out += tag(8 + (vw + ptew) / 2, 20, "进程 1", VIRT)
    out += tag(W - 8 - (vw + ptew) / 2, 20, "进程 2", SECOND)
    out.append(title((mx1 + mx2 + mw) / 2, 20, "物理内存"))
    out.append(label(8 + vw / 2, 50, "虚拟页", 14, MUTED))
    out.append(label(8 + vw + ptew / 2, 50, "PPN", 14, MUTED, font=MONO))
    out.append(label(W - 8 - vw / 2, 50, "虚拟页", 14, MUTED))
    out.append(label(W - 8 - vw - ptew / 2, 50, "PPN", 14, MUTED, font=MONO))
    out.append(label(mx1 + mw / 2, 50, "进程 1 的副本", 14, MUTED))
    out.append(label(mx2 + mw / 2, 50, "进程 2 的副本", 14, MUTED))
    for index in range(3):
        y = top + index * rh
        ppn1, ppn2 = str(7 + index), str(10 + index)
        out += cell(8, y, vw, rh, first[index], VIRT, size=15)
        out += cell(8 + vw, y, ptew, rh, ppn1, PHYS, size=16)
        out += cell(W - 8 - vw, y, vw, rh, second[index], SECOND, size=15)
        out += cell(W - 8 - vw - ptew, y, ptew, rh, ppn2, PHYS, size=16)
        for mx, ppn in ((mx1, ppn1), (mx2, ppn2)):
            out.append(rect(mx, y, mw, rh, PHYS[0], PHYS[1], rx=0, width=1.4))
            out.append(label(mx + mw / 2, y + rh / 2 - 9, f"PP {ppn}", 16, INK, font=MONO))
            out.append(label(mx + mw / 2, y + rh / 2 + 11, f"文件第 {index} 页", 14, MUTED))
        out.append(arrow(8 + vw + ptew + 2, y + rh / 2, mx1 - 2, y + rh / 2, BLUE))
        out.append(arrow(W - 8 - vw - ptew - 2, y + rh / 2, mx2 + mw + 2, y + rh / 2, GREEN))
    # one copy per process, made from the file when the mapping is made
    dw = 150
    dx = (mx1 + mx2 + mw) / 2 - dw / 2
    dtop = top + 3 * rh + 56
    out += disk(dx, dtop, dw, 62, "文件", KERN, size=16)
    bottom = top + 3 * rh
    for x, side in ((dx + 34, "end"), (dx + dw - 34, "start")):
        out.append(arrow(x, dtop - 2, x, bottom + 3, INK))
        out.append(label(x - 12 if side == "end" else x + 12, bottom + 28, "复制", 15, INK,
                         "bold", anchor=side))
    save("private-naive", W, H, out)


def cow():
    W, H = 820, 250
    pitch, high = 66, 44
    top = 60
    vw, rww, ppw = 80, 56, 56
    mx, mw = 350, 120
    left_x = 20
    right_x = W - left_x - (vw + rww + ppw)
    frames = []
    for step in range(3):
        out = tag(left_x + (vw + rww + ppw) / 2, 16, "进程 1", VIRT)
        out += tag(right_x + (vw + rww + ppw) / 2, 16, "进程 2", SECOND)
        out.append(title(mx + mw / 2, 16, "物理内存"))
        rows1 = [dict(name="VP 0", rw="0", ppn="5"), dict(name="VP 1", rw="0", ppn="6")]
        rows2 = [dict(name="VP 0", rw="0", ppn="5"), dict(name="VP 1", rw="0", ppn="6")]
        if step == 1:
            rows2[1]["rw_bad"] = True
        if step == 2:
            rows2[1].update(rw="1", ppn="7", rw_hot=True, ppn_hot=True)
        t1, edge1, ys = ptes(left_x, top, pitch, high, VIRT, rows1, (vw, rww, ppw))
        t2, edge2, _ = ptes(right_x, top, pitch, high, SECOND, rows2, (vw, rww, ppw),
                            mirror=True)
        out += t1 + t2
        items = [("PP 5", "", PHYS), ("PP 6", "", PHYS),
                 ("PP 7", "PP 6 的副本", PHYS) if step == 2 else ("PP 7", "空闲", FREE)]
        out += pager(mx, top, pitch, high, mw, items)
        for index in range(2):
            out.append(arrow(edge1 + 2, ys[index], mx - 2, ys[index], BLUE))
        out.append(arrow(edge2 - 2, ys[0], mx + mw + 2, ys[0], GREEN))
        if step < 2:
            out.append(arrow(edge2 - 2, ys[1], mx + mw + 2, ys[1], GREEN))
        else:
            out.append(arrow(edge2 - 2, ys[1], mx + mw + 2, top + 2 * pitch + high / 2,
                             GREEN))
            gap_y = top + pitch + high
            out.append(arrow(mx + mw / 2, gap_y + 1, mx + mw / 2, gap_y + pitch - high - 1, INK, 2))
            out.append(label(mx + mw / 2 + 12, gap_y + (pitch - high) / 2, "复制", 15, INK, "bold",
                             anchor="start"))
        if step == 1:
            # process 2 writes VP 1: the write comes in under the row, the fault is at R/W
            below = top + pitch + high
            vp_x = right_x + ppw + rww + vw / 2
            out.append(arrow(vp_x, below + 30, vp_x, below + 2, GREEN))
            out.append(label(vp_x, below + 42, "写入", NOTE, GREEN, "bold"))
            out += tag(right_x + (ppw + rww) / 2, below + 26, "页错误", BAD)
        frames.append(out)
    save_frames("cow", W, H, frames)


def fork_cow():
    W, H = 1000, 278
    pitch, high = 44, 40
    top = 96
    vw, rww, ppw = 58, 38, 38
    mw, gap = 130, 44
    panel = 2 * (vw + rww + ppw) + 2 * gap + mw
    names = [[("fork", MONO), (" 之后", FONT)], [("value = 200", MONO), (" 之后", FONT)]]
    out = []
    ppns = {"代码": "3", "栈": "5", "数据": "8"}
    for panel_index in range(2):
        x0 = 8 + panel_index * (W - 16 - panel)
        child_written = panel_index == 1
        out += label_line(x0, 18 + CAPTION * 0.36,
                          [(s, font, INK, "bold") for s, font in names[panel_index]], CAPTION)
        out += tag(x0 + (vw + rww + ppw) / 2, 50, "父进程", VIRT)
        out += tag(x0 + panel - (vw + rww + ppw) / 2, 50, "子进程", SECOND)
        out.append(title(x0 + panel / 2, 50, "物理内存"))
        parent = [dict(name=n, rw="0", ppn=ppns[n]) for n in ("代码", "栈", "数据")]
        child = [dict(name=n, rw="0", ppn=ppns[n]) for n in ("代码", "栈", "数据")]
        if child_written:
            child[2].update(rw="1", ppn="9", rw_hot=True, ppn_hot=True)
        t1, edge1, ys = ptes(x0, top, pitch, high, VIRT, parent, (vw, rww, ppw))
        t2, edge2, _ = ptes(x0 + panel - (vw + rww + ppw), top, pitch, high, SECOND, child,
                            (vw, rww, ppw), mirror=True)
        out += t1 + t2
        mx = x0 + vw + rww + ppw + gap
        items = [("PP 3", "代码", PHYS), ("PP 5", "栈", PHYS), ("PP 8", "value = 100", PHYS),
                 ("PP 9", "value = 200", PHYS) if child_written else
                 ("PP 9", "空闲", FREE)]
        out += pager(mx, top, pitch, high, mw, items)
        for index in range(3):
            out.append(arrow(edge1 + 2, ys[index], mx - 2, ys[index], BLUE))
            target = ys[index] if not (child_written and index == 2) else ys[3 - 1] + pitch
            out.append(arrow(edge2 - 2, ys[index], mx + mw + 2, target, GREEN))
    out.append(line(W / 2, 30, W / 2, H - 6, LINE, 1.2, dash=DASH))
    save("fork-cow", W, H, out)


def huge_page_use():
    """An area from 1 MB to 7 MB, drawn to scale (100 px a MB): the two aligned
    2 MB runs inside it are 2 MB pages, each backed by an order-9 block of the
    buddy system, and the two ends, shorter than 2 MB, keep 4 KB pages. The
    thin lines of the ends stand for many small pages, not for their number.
    Physical memory is three 2 MB blocks under the area. Each arrow leaves the
    middle of its 2 MB page and ends in the middle of its block, so both stay
    under the 2 MB pages, clear of the labels of the ends."""
    W, H = 712, 176
    mb, x0 = 100, 90                                # x of address 0
    bar_y, bar_h = 26, 40
    phys_x, phys_y = x0 + mb, 126                   # the physical strip starts under 1 MB
    out = [title(x0 + mb - 12, bar_y + bar_h / 2, "区域", anchor="end")]
    for start, end in ((1, 2), (6, 7)):             # the ends: 4 KB pages
        left = x0 + start * mb
        out.append(rect(left, bar_y, (end - start) * mb, bar_h, FILL_BLUE, FILL_BLUE, rx=0,
                        width=0))
        for step in range(1, 16):
            x = left + step * mb / 16
            out.append(line(x, bar_y, x, bar_y + bar_h, LINE, 1))
        out.append(rect(left, bar_y, (end - start) * mb, bar_h, "none", BLUE, rx=0, width=1.4))
        out.append(label(left + mb / 2, bar_y + bar_h + 18, "4 KB 的页", NOTE, INK))
    targets = {2: 0, 4: 2}                          # virtual 2 MB run -> physical 2 MB block
    for start, block in targets.items():
        left = x0 + start * mb
        out += cell(left, bar_y, 2 * mb, bar_h, "2 MB 的页", VIRT, size=15, font=FONT)
        out.append(arrow(left + mb, bar_y + bar_h, phys_x + block * 2 * mb + mb, phys_y - 3,
                         BLUE))
    for mark in (1, 2, 4, 6, 7):
        out.append(label(x0 + mark * mb, bar_y - 13, f"{mark} MB", SMALL, MUTED))
    # physical memory in 2 MB blocks: the two order-9 blocks, the rest in other use
    out.append(title(phys_x - 12, phys_y + bar_h / 2, "物理内存", anchor="end"))
    for block in range(3):
        used = block in targets.values()
        out += cell(phys_x + block * 2 * mb, phys_y, 2 * mb, bar_h, "9 阶的块" if used else "",
                    PHYS if used else USED, size=15, font=FONT)
    save("huge-page-use", W, H, out, left=103)          # centres the drawing on the canvas


def ex_count():
    W, H = 980, 252
    x0, step, count, valid = 150, 6, 128, 16
    page = 14                                   # width of one physical page
    parent_y, phys_y, child_y, high = 50, 130, 206, 28
    new_x = x0 + valid * page + 22              # the copy made in step (4)
    note_x = x0 + valid * page + 70
    captions = [[("(1) ", FONT), ("mmap", MONO)],
                [("(2) 写入前 16 页", FONT)],
                [("(3) ", FONT), ("fork", MONO)],
                [("(4) 子进程写入第 0 页", FONT)]]

    def strip(y, filled):
        shapes = []
        for index in range(count):
            fill, edge = PHYS if index < filled else FREE
            shapes.append(rect(x0 + index * step, y, step, high, fill, edge, rx=0, width=0.8))
        shapes.append(rect(x0, y, count * step, high, "none", MUTED, rx=0, width=1.4))
        return shapes

    def pte_x(index):
        return x0 + index * step + step / 2

    def page_x(index):
        return x0 + index * page + page / 2

    frames = []
    for number in range(1, 5):
        out = label_line(20, 18 + CAPTION * 0.36,
                         [(s, font, INK, "bold") for s, font in captions[number - 1]], CAPTION)
        out += tag(70, parent_y + high / 2 - 10, "父进程", VIRT, size=15)
        out.append(label(70, parent_y + high / 2 + 14, "128 个 PTE", 14, MUTED))
        out += strip(parent_y, 0 if number == 1 else valid)
        out.append(title(70, phys_y + high / 2, "物理页"))
        pages = 0 if number == 1 else valid + (1 if number == 4 else 0)
        for index in range(valid if number >= 2 else 0):
            out.append(rect(x0 + index * page, phys_y, page, high, PHYS[0], PHYS[1], rx=0,
                            width=1.0))
            out.append(line(pte_x(index), parent_y + high, page_x(index), phys_y, BLUE, 1.0))
        if number == 4:
            out.append(rect(new_x, phys_y, page, high, PHYS[0], PHYS[1], rx=0, width=1.0))
            out.append(label(new_x + page / 2, phys_y - 12, "副本", 14, MUTED))
        out.append(label(note_x, phys_y + high / 2, f"共 {pages} 个", CAPTION, INK, weight="bold",
                         anchor="start"))
        if number >= 3:
            out += tag(70, child_y + high / 2, "子进程", SECOND, size=15)
            out += strip(child_y, valid)
            for index in range(1 if number == 4 else 0, valid):
                out.append(line(pte_x(index), child_y, page_x(index), phys_y + high, GREEN,
                                1.0))
            if number == 4:
                out.append(arrow(pte_x(0), child_y - 1, new_x + page / 2, phys_y + high + 2,
                                 INK, 2))
        frames.append(out)
    save_frames("ex-count", W, H, frames)


# The three accesses of movsq in the case with the most page faults: title, address pieces,
# VPNs, bytes before / after the page boundary, byte width, values. ex_fault and
# ex_fault_frames draw them.
FAULT_GROUPS = [
    ("指令的 2 个字节", [("地址 ", FONT), ("0x401fff", MONO)], ("0x401", "0x402"), 1, 1, 30,
     ["48", "a5"]),
    ("读出的 8 个字节", [("%rsi = 0x7f5e2ffd", MONO)], ("0x7f5e2", "0x7f5e3"), 3, 5, 14, None),
    ("写入的 8 个字节", [("%rdi = 0x7f5e7ffb", MONO)], ("0x7f5e7", "0x7f5e8"), 5, 3, 14, None),
]


def centred(cx, y, parts, size, fill, weight="normal"):
    """(text, font) pieces on one line, centred on cx, with its vertical centre at y."""
    width = sum(tw(s, size, font) for s, font in parts)
    return label_line(cx - width / 2, y + size * 0.36,
                      [(s, font, fill, weight) for s, font in parts], size)


def ex_fault():
    """The answer to the part's exercise: the case in which one movsq raises the most page faults.

    The instruction (48 a5 at 0x401fff), the 8 bytes it reads (from
    %rsi = 0x7f5e2ffd, 3 + 5 bytes) and the 8 bytes it writes (to
    %rdi = 0x7f5e7ffb, 5 + 3 bytes) each cross a page boundary, so it touches six
    distinct virtual pages. A red tag under each page says that it raises one
    page fault, and the bracket under the tags gives the total. The layout and
    colours are those of ex_fault_frames without the caption line and the valid
    bits: pages are VIRT, the bytes the instruction touches are data in memory
    (PHYS), and a fault is red. No tag gives an order, since the processor decides
    it (2026-11-30, the lecturer replaced the seven frames by this figure).
    """
    W, H = 1000, 182                        # 4 px below the bracket's label, as above the titles
    x0, pw, gap = 84, 138, 40               # first page, page width, gap between the groups
    top, high = 44, 58                      # the row of pages
    mark = top + high + 23                  # centre of the row of fault tags
    bar_top, bar_high = top + 7, 22         # the bytes inside the pages
    out = [title(10, top + high / 2, "虚拟页", anchor="start"),
           title(10, mark, "页错误", anchor="start")]
    for index, (name, address, vpns, before, after, byte, values) in enumerate(FAULT_GROUPS):
        left = x0 + index * (2 * pw + gap)
        edge = left + pw
        out.append(title(edge, 12, name))
        out += centred(edge, 30, address, SMALL, MUTED)
        for side, vpn in enumerate(vpns):
            page = left + side * pw
            out += cell(page, top, pw, high, "", VIRT)
            out.append(label(page + pw / 2, top + high - 15, f"VP {vpn}", 15, INK, font=MONO))
            out += tag(page + pw / 2, mark, "1 次", BAD)
        # The bytes are drawn over the shared edge of the pair, and the edge is drawn
        # again across them.
        for offset in range(before + after):
            bx = edge + (offset - before) * byte
            out += cell(bx, bar_top, byte, bar_high, values[offset] if values else "", PHYS,
                        size=15, width=1.2)
        out.append(line(edge, bar_top, edge, bar_top + bar_high, BLUE, 2))
    right = x0 + len(FAULT_GROUPS) * 2 * pw + (len(FAULT_GROUPS) - 1) * gap
    out += brace(x0, right, mark + 23, RED, "共 6 次", size=NOTE)
    save("ex-fault", W, H, out)


def ex_fault_frames():
    """The former answer to the part's exercise, one frame per execution of movsq.

    No page shows these frames since 2026-11-30, when ex_fault replaced them; they
    stay until the lecturer decides on them. The case is that of ex_fault, with
    all six valid bits 0. Frame k (1-6) is the k-th
    execution: the pages before page k, in the order fetch, read, write, have the
    valid bit 1 and page k raises the k-th fault. Frame 7 is the execution that
    completes. Pages are VIRT, the bytes the instruction touches are data in
    memory (PHYS), a valid bit is green once set and red where it faults. The
    faulting page and its valid bit have the dark edge, and the caption names the
    fault: a tag under the bit would make the frame too tall for the page.
    """
    W, H = 1000, 177                        # 7 px below the valid bits, as above the caption
    x0, pw, gap = 84, 138, 40               # first page, page width, gap between the groups
    top, high = 72, 58                      # the row of pages
    vtop, vhigh, vw = 140, 30, 64           # the row of valid bits
    bar_top, bar_high = top + 7, 22         # the bytes inside the pages
    groups = FAULT_GROUPS
    actions = ["取指令", "取指令", "读出 8 个字节", "读出 8 个字节", "写入 8 个字节",
               "写入 8 个字节"]

    pages = []                              # (left x, VPN) in the order of the faults
    for index, group in enumerate(groups):
        left = x0 + index * (2 * pw + gap)
        pages += [(left, group[2][0]), (left + pw, group[2][1])]

    frames = []
    for number in range(1, 8):
        current = number - 1                # index of the faulting page, 6 when none
        if number <= 6:
            out = [caption(10, 16, f"第 {number} 次执行：{actions[current]}，VP {pages[current][1]} "
                                   f"的有效位为 0，引发第 {number} 次页错误")]
        else:
            out = [caption(10, 16, "第 7 次执行：6 页的有效位都为 1，指令执行完成")]
        out.append(title(10, top + high / 2, "虚拟页", anchor="start"))
        out.append(title(10, vtop + vhigh / 2, "有效位", anchor="start"))
        for index, (name, address, _, before, after, byte, values) in enumerate(groups):
            left = x0 + index * (2 * pw + gap)
            out.append(title(left + pw, 40, name))
            out += centred(left + pw, 58, address, SMALL, MUTED)
        for index, (left, vpn) in enumerate(pages):
            is_hot = index == current
            out += cell(left, top, pw, high, "", hot(VIRT) if is_hot else VIRT,
                        width=HOT if is_hot else 1.4)
            out.append(label(left + pw / 2, top + high - 15, f"VP {vpn}", 15, INK, font=MONO,
                             weight="bold" if is_hot else "normal"))
            if index < current:
                bit, style = "1", SECOND
            elif index == current:
                bit, style = "0", BAD
            else:
                bit, style = "0", FREE
            vx = left + (pw - vw) / 2
            out += cell(vx, vtop, vw, vhigh, bit, hot(style) if is_hot else style, size=16,
                        width=HOT if is_hot else 1.4, weight="bold" if is_hot else "normal")
        # The bytes are drawn over the shared edge of each pair, and the edge is drawn
        # again across them, in the colour of the pages' outline there.
        for index, (_, _, _, before, after, byte, values) in enumerate(groups):
            edge = x0 + index * (2 * pw + gap) + pw
            for offset in range(before + after):
                bx = edge + (offset - before) * byte
                out += cell(bx, bar_top, byte, bar_high, values[offset] if values else "", PHYS,
                            size=15, width=1.2)
            outline = INK if current in (2 * index, 2 * index + 1) else BLUE
            out.append(line(edge, bar_top, edge, bar_top + bar_high, outline, 2))
        frames.append(out)
    save_frames("ex-fault", W, H, frames)


if __name__ == "__main__":
    pte_bits()
    page_fault_flow()
    fault_return()
    demand()
    vm_rss()
    areas()
    fault_cases()
    memory_mapping()
    process_areas()
    mmap_file()
    shared_mapping()
    mapping_write()
    private_naive()
    cow()
    fork_cow()
    huge_page_use()
    ex_count()
    ex_fault()
    ex_fault_frames()
