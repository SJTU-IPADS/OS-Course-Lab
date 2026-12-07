#!/usr/bin/env python3
"""Part 2: virtual memory management.

Writes demand-request, page-fault-flow, fault-return, demand-1..3, fault-steps-1..4, vm-rss,
valid-bit-cases, areas,
fault-cases, memory-mapping, process-areas, mmap-file, model-load, shared-mapping, mapping-write, private-naive, cow-1..4,
fork-cow, huge-page-use, pte-bits, ex-count-1..4, ex-fault and ex-fault-1..7 into ../assets. No page shows
memory-mapping, fork-cow, huge-page-use or ex-count-1..4 any more (their pages were rewritten or deleted on
2026-11-29), nor ex-fault-1..7 (replaced by ex-fault on 2026-11-30; the exercise stopped showing
ex-fault on 2026-12-07), nor page-fault-flow (replaced by the
frames of fault-steps on 2026-12-05), nor demand-1..3 (their page, demand paging, was deleted on 2026-12-05);
they stay until the lecturer decides on them. demand() and demand_frame() still write demand-1..3.
The process-switch figures moved to part2_levels.py with their pages.

fault-steps-1..4 and vm-rss come from one function, fault_state(): the
process's virtual address space, its page table and physical memory, row by row
(redrawn on 2026-12-05). demand-request draws the address space and physical
memory with the same column functions, space_column() and memory_column(), and no
page table: VP 4, accessed, tied to PP 1, and VP 5, not accessed, with no physical
page (redrawn twice on 2026-12-05, drawn by demand_frame() before). valid-bit-cases
(2026-12-05, redrawn the same day) uses the cells, header and colours of
fault_state() for two pages with valid bit 0 in two panels of one width, alike
until the outcome of the write, which follows 写入之后 inside each panel. The frames of demand, fault-steps and cow carry no caption line:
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
    """The two addresses of a page fault (2026-12-05, redrawn after the lecturer:
    「代码和数据本来就都是应该在进程的地址空间里面的，应该画在一起，另外要把右边"操作系统"
    的这个主体画出来，说明这个返回地址保存在内核栈上……然后页错误地址在cr2里面」).

    Second redraw the same day (the lecturer: 「图里的箭头，什么是"操作"，什么是"指向"，
    完全没有分开，也没有说明mov指令访问的是哪个地址」). Two kinds of arrow, told
    apart by the line, not by colour (the colours stand for entities), with a
    one-row legend under the CPU:
      an operation, solid, with its verb beside it, from the one who acts to what
      it acts on: movb writes the byte (blue, the access, as 访问 on the
      page-fault page), the processor writes CR2, the processor pushes the return
      address onto the kernel stack, the handler reads CR2;
      a pointer, dashed, from a saved address to what it names: CR2 to the
      byte, the return address on the kernel stack to the instruction.
    No two arrows cross and no label sits on a line: the pointers come in from
    the right, the return address's pointer leaves the bottom of its cell and
    passes under the CPU, and the labels between the CPU and the operating
    system stand in the gap between the two boxes. The write runs straight up
    inside the column, left of the code, from the movb row to the byte, and
    its verb and %rax = 0x7f5e2010 stand beside it in the ⋮ run under the page,
    whose ⋮ moves to the right (the same day, after the lecturer: written left
    of the column, they read as one of the addresses). The column of addresses
    holds addresses only. The value of %rax is not a second line in the movb
    row: that row stays level with the CPU's lower edge, where the return
    address's pointer passes, and a taller row made the figure 16 px higher than
    the page has room for.

    Left, the process's virtual address space as on the page-fault page
    (fault_state()): one column, high addresses on top as in process-areas, the
    data page VP 0x7f5e2 above the code, ⋮ for the rest. The code follows the
    column too: ret (0x40113c) on top, movb (0x401139) under it, movq (0x401136)
    at the bottom, so it runs from the bottom up (the lecturer's choice on
    2026-12-05, the rows ran down in address order before). movb keeps the
    middle row, so the write and the return address's pointer did not move;
    the write now passes the ret row, whose text is short. The byte the access
    writes (0x7f5e2010, near the low end of its page) is a dark strip in the page,
    the faulting instruction a hot cell; their addresses stand on the left.
    Middle, the CPU (a container as in physical-addressing) holding the
    processor and the register CR2, which is the CPU's, not the kernel's memory.
    Right, the operating system (内核) as a container of the handler and the
    kernel stack. Addresses are examples."""
    ax = 146                                    # addresses end here
    cx, cw = 180, 200                           # the address space
    top = 26
    code = [("0x40113c", "ret"), ("0x401139", "movb  $1, (%rax)"),
            ("0x401136", "movq  %rdi, %rax")]  # high addresses on top, as the whole column
    page_h, gap, ih = 40, 37, 26                # the data page, the ⋮ under it, a row of code
    page_top = top + 10
    code_top = page_top + page_h + gap
    bottom = code_top + 3 * ih
    W, H = 896 - 53, bottom + 13                # the canvas starts 9 px left of the addresses
    byte_y = page_top + page_h - 10             # 0x010 bytes above the page's low end
    ret_y = code_top + ih + ih / 2              # the row of the faulting instruction
    wx = cx + 14                                # the write runs up inside the column, left of the code
    out = [title(cx + cw / 2, 14, "进程的虚拟地址空间")]
    out += cell(cx, top, cw, 10, "", FREE)
    out += cell(cx, page_top, cw, page_h, "", VIRT)
    out.append(label(cx + cw / 2, page_top + 14, "VP 0x7f5e2", 15, INK, font=MONO))
    out.append(rect(cx + 1.5, byte_y - 4, cw - 3, 8, BLUE, INK, rx=0, width=1.2))
    out.append(label(ax, byte_y, "0x7f5e2010", 14, MUTED, anchor="end", font=MONO))
    # the ⋮ run under the page holds the write's labels, so its ⋮ stands at the right
    out += cell(cx, page_top + page_h, cw, gap, "", FREE)
    out.append(label(cx + cw - 20, page_top + page_h + gap / 2, "⋮", 15, INK, font=MONO))
    for index, (addr, inst) in enumerate(code):
        y = code_top + index * ih
        hot_row = index == 1
        out += cell(cx, y, cw, ih, inst, hot(VIRT) if hot_row else VIRT, size=15,
                    width=HOT if hot_row else 1.4, weight="bold" if hot_row else "normal")
        out.append(label(ax, y + ih / 2, addr, 14, MUTED, anchor="end", font=MONO))
    out += cell(cx, bottom, cw, 10, "", FREE)
    # operation: movb writes the byte at %rax, straight up inside the column, left of the
    # code, with the verb and the value of %rax beside it in the ⋮ run
    out.append(arrow(wx, ret_y, wx, byte_y + 6, BLUE))
    out.append(label(wx + 8, page_top + page_h + 11, "写入", NOTE, BLUE, anchor="start"))
    out.append(label(wx + 8, page_top + page_h + 27, "%rax = 0x7f5e2010", SMALL, BLUE,
                     anchor="start", font=MONO))
    # the CPU: CR2 level with the byte, the processor under it
    ux, uy, uw, uh = 420, 26, 190, 118
    nw, vw, rh = 52, 108, 28                    # CR2: name cell, value cell
    rx_ = ux + (uw - nw - vw) / 2
    mid = rx_ + (nw + vw) / 2
    py, ph, pw = 110, 26, 80                    # the processor
    out.append(rect(ux, uy, uw, uh, WHITE, INK, rx=8, width=1.6))
    out.append(label(ux + 14, uy + 14, "CPU", TITLE, INK, "bold", anchor="start"))
    out += cell(rx_, byte_y - rh / 2, nw, rh, "CR2", PLAIN, size=15, font=FONT, weight="bold")
    out += cell(rx_ + nw, byte_y - rh / 2, vw, rh, "0x7f5e2010", PLAIN, size=15)
    out += node(mid - pw / 2, py, pw, ph, "处理器", PLAIN, size=15)
    proc_y = py + ph / 2
    out.append(arrow(mid, py - 2, mid, byte_y + rh / 2 + 2, INK))
    out.append(label(mid + 8, (py + byte_y + rh / 2) / 2, "写入", NOTE, INK, anchor="start"))
    # pointer: CR2 to the byte
    out.append(arrow(rx_ - 2, byte_y, cx + cw + 2, byte_y, INK, dash=DASH))
    # the operating system: the handler level with CR2, the kernel stack level with the processor
    ox, ow = 660, 226
    gap_x = (ux + uw + ox) / 2                  # labels between the two boxes
    out.append(rect(ox, 2, ow, bottom + 8, WHITE, LINE, rx=8, width=1.6))
    out.append(label(ox + ow / 2, 16, "操作系统（内核）", TITLE, INK, "bold"))
    hx, hw = ox + 16, ow - 32
    out += node(hx, byte_y - rh / 2, hw, rh, "页错误处理程序", KERN, size=15)
    out.append(arrow(hx - 2, byte_y, rx_ + nw + vw + 2, byte_y, INK))
    out.append(label(gap_x, byte_y - 14, "读取", NOTE, INK))
    sx, sn, sv = hx, 84, hw - 84                # the kernel stack: name, value
    out.append(label(sx, proc_y - ih / 2 - 21, "内核栈", NOTE, INK, "bold", anchor="start"))
    out += cell(sx, proc_y - ih / 2 - 12, sn + sv, 12, "⋮", KERN, size=14)
    out += cell(sx, proc_y - ih / 2, sn, ih, "返回地址", KERN, size=15, font=FONT)
    out += cell(sx + sn, proc_y - ih / 2, sv, ih, "0x401139", hot(KERN), size=15, width=HOT)
    out.append(arrow(mid + pw / 2 + 2, proc_y, sx - 2, proc_y, INK))
    out.append(label(gap_x, proc_y - 14, "压入", NOTE, INK))
    # pointer: the return address to the instruction, under the CPU
    vx = sx + sn + sv / 2
    out.append(elbow([(vx, proc_y + ih / 2 + 2), (vx, ret_y), (cx + cw + 2, ret_y)], INK,
                     dash=DASH))
    # legend, one row under the CPU
    x = ux + 8
    for name, dash in (("操作", None), ("指向", DASH)):
        shapes, x = key(x, ret_y + 28, INK, [(name, FONT)], dash=dash, length=36)
        out += shapes
    save("fault-return", W, H, out, left=53)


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
    # Writes only demand-1..3, which no page shows since 2026-12-05. Step 0 of
    # demand_frame() was demand-request until that day, when demand_request()
    # took it over. The lecturer decides whether these go.
    W, H = 784, 286
    save_frames("demand", W, H, [demand_frame(step) for step in (1, 2, 3)])


# The page-fault page and vm-rss (2026-12-05, redrawn after the lecturer: 「要写出"进程"
# 出来，左边应该是进程的地址空间，申请内存是把虚拟地址中的一块和页表建立起映射」).
# The process's virtual address space is one column, named as in part2_address.py
# (「进程 A 的虚拟地址空间」): the requested block, VP 4 and VP 5, lies between two ⋮
# runs of other addresses, drawn as in areas and process-areas. The page table has
# one row per virtual page and its rows face the column's, so each page of the block
# stands beside its PTE. Physical memory shows PP 1, the free page, and PP 2 between
# two ⋮ runs as well, so the three columns share their rows. The ⋮ rows are short:
# under the page's four items the figure has about 180 px above the question box.
FAULT_HEAD, FAULT_RH, FAULT_GAP = 28, 32, 18    # top of the header row, page row, ⋮ row
FAULT_VX, FAULT_VW = 18, 140                    # the address space
FAULT_TX, FAULT_COLS = 274, (90, 100)           # the page table
FAULT_PX, FAULT_PW = 604, 120                   # physical memory
def fault_rows(top):
    """(top, height) of the rows ⋮, VP 4, VP 5, ⋮ from top down."""
    return [(top, FAULT_GAP), (top + FAULT_GAP, FAULT_RH),
            (top + FAULT_GAP + FAULT_RH, FAULT_RH), (top + FAULT_GAP + 2 * FAULT_RH, FAULT_GAP)]


FAULT_ROWS = fault_rows(FAULT_HEAD + FAULT_RH)  # under the page table's header row
FAULT_BOTTOM = FAULT_HEAD + 3 * FAULT_RH + 2 * FAULT_GAP


def space_column(x, rows, hot_block=False):
    """The process's virtual address space: the requested VP 4 and VP 5 between
    two ⋮ runs of other addresses, in the rows of fault_rows()."""
    out = []
    for (top, high), name in zip(rows, ("⋮", "VP 4", "VP 5", "⋮")):
        if name == "⋮":
            out += cell(x, top, FAULT_VW, high, name, FREE, size=15)
        else:
            out += cell(x, top, FAULT_VW, high, name, hot(VIRT) if hot_block else VIRT, size=15,
                        width=HOT if hot_block else 1.4)
    return out


def memory_column(x, rows, mapped):
    """Physical memory: PP 1, free or (mapped) holding VP 4, and PP 2, allocated
    to something else, between two ⋮ runs, with the page numbers on the right."""
    out = []
    for k, (top, high) in enumerate(rows):
        if k in (0, 3):
            out += cell(x, top, FAULT_PW, high, "⋮", FREE, size=15)
            continue
        if k == 1:
            name, style = ("VP 4", PHYS) if mapped else ("空闲", FREE)
        else:
            name, style = "已分配", USED
        out += cell(x, top, FAULT_PW, high, name, style, size=15,
                    font=MONO if name.startswith("VP") else FONT,
                    color=MUTED if name == "空闲" else INK)
        out.append(label(x + FAULT_PW + 10, top + high / 2, f"PP {k}", 14, MUTED,
                         anchor="start", font=MONO))
    return out


def fault_state(step, access=True):
    """The address space, page table and physical memory after a step of the
    page-fault page. step 1: the program requests VP 4 and VP 5, and an arrow
    ties each page of the block to its PTE (hot edges, PTEs still empty); 2: the
    two PTEs hold valid bit 0 and no PPN; 3: the access to VP 4 finds the valid
    bit 0 and faults; 4: the handler gives VP 4 the free PP 1 and sets the PTE.
    From step 2 on, a dashed line still ties each page of the block to its PTE,
    except where the access arrow runs. access=False leaves out the access and
    the step's tag (the state vm-rss shows)."""
    vx, vw, tx, cols = FAULT_VX, FAULT_VW, FAULT_TX, FAULT_COLS
    px, pw = FAULT_PX, FAULT_PW
    sx = tx + sum(cols)                          # right edge of the page table
    centre = [top + high / 2 for top, high in FAULT_ROWS]
    y4, y5 = centre[1], centre[2]                # the rows of VP 4 and VP 5
    out = [title(vx + vw / 2, 14, "进程的虚拟地址空间"), title(tx + sum(cols) / 2, 14, "页表"),
           title(px + pw / 2, 14, "物理内存")]
    out += space_column(vx, FAULT_ROWS, hot_block=step == 1)
    block = ["", ""] if step == 1 else ["0", "–"]
    rows = [list(block), list(block)]
    styles = {}
    if step == 1:
        styles = {0: (WHITE, INK), 1: (WHITE, INK)}
    elif step == 2:
        styles = {(0, 0): KERN, (1, 0): KERN}
    elif step == 3:
        styles = {(0, 0): BAD}
    else:
        rows[0] = ["1", "1"]
        styles = {(0, 0): SECOND, (0, 1): PHYS}
    header, _ = grid(tx, FAULT_HEAD, list(cols), [], rh=FAULT_RH, header=["有效位", "PPN"])
    table, _ = grid(tx, FAULT_ROWS[1][0], list(cols), rows, rh=FAULT_RH, styles=styles, size=16)
    out += header + table
    for top, high in (FAULT_ROWS[0], FAULT_ROWS[3]):
        x = tx
        for width in cols:
            out += cell(x, top, width, high, "⋮", FREE, size=15)
            x += width
    out += memory_column(px, FAULT_ROWS, mapped=step == 4)
    for y in (y4, y5):
        if step == 1:
            out.append(arrow(vx + vw + 2, y, tx - 2, y, INK))
        elif not (access and y == y4 and step >= 3):
            out.append(line(vx + vw, y, tx, y, MUTED, 1.6, dash=DASH))
    if step == 4:
        out.append(arrow(sx + 2, y4, px - 2, y4, ORANGE, 2))
    if not access:
        return out
    if step == 1:
        out += tag((vx + vw + tx) / 2, centre[0], "申请内存", VIRT)
    elif step == 2:
        out += tag((sx + px) / 2, (y4 + y5) / 2, "有效位为 0", KERN)
    if step >= 3:
        out += flow(vx + vw + 2, y4, tx - 2, "访问", BLUE)
    if step == 3:
        out += cross(sx + 30, y4, 8)
        out += tag(sx + 95, y4, "页错误", BAD)
    elif step == 4:
        out += tag((sx + px) / 2, y4, "分配物理页", SECOND)
    return out


def fault_steps():
    W, H = 784, FAULT_BOTTOM + 8
    save_frames("fault-steps", W, H, [fault_state(step) for step in (1, 2, 3, 4)])


def demand_request():
    """The page before the page-fault page: allocation on demand, with no page
    table (2026-12-05, the lecturer: 「43页不要画页表那一级，然后在进程的虚拟地址
    空间里面标记下说访问/未访问，访问的那里虚线连接到物理地址，说明分配了，未访问的
    就是没有分配」). Two columns drawn by the functions of fault_state(), with its
    rows, sizes and colours: the process has requested VP 4 and VP 5 and accessed
    VP 4, the state at the end of fault-steps. 已访问 and 未访问 stand left of the
    pages, in words, not in colour. A dashed line, as between a page and its PTE
    on the page-fault page, ties VP 4 to PP 1, which holds VP 4 as in
    fault-steps-4. VP 5 has no line, and 没有物理页 stands beside it, so that PP 2,
    allocated to something else in the same row, does not read as VP 5's page."""
    rows = fault_rows(FAULT_HEAD)               # no header row: the cells start under the titles
    vx, px = 72, 72 + FAULT_VW + 250
    y4, y5 = (top + high / 2 for top, high in rows[1:3])
    out = [title(vx + FAULT_VW / 2, 14, "进程的虚拟地址空间"), title(px + FAULT_PW / 2, 14, "物理内存")]
    out += space_column(vx, rows)
    out += memory_column(px, rows, mapped=True)
    out.append(label(vx - 12, y4, "已访问", NOTE, INK, anchor="end"))
    out.append(label(vx - 12, y5, "未访问", NOTE, INK, anchor="end"))
    out.append(line(vx + FAULT_VW, y4, px, y4, MUTED, 1.6, dash=DASH))
    out.append(label(vx + FAULT_VW + 14, y5, "没有物理页", SMALL, MUTED, anchor="start"))
    bottom = rows[3][0] + rows[3][1]
    save("demand-request", px + FAULT_PW + 56, bottom + 8, out)


def vm_rss():
    """The state at the end of fault-steps-1..4, with no access drawn: the
    program has requested VP 4 and VP 5 and accessed VP 4, which got PP 1. Both
    requested pages count in the virtual memory size, VP 4 with its physical
    page (orange) in the resident set size."""
    y = FAULT_BOTTOM + 26                        # one line under the lowest row
    W, H = 784, y + 16
    out = fault_state(4, access=False)
    out += tag(FAULT_VX, y, "虚拟内存大小：2 页", VIRT, anchor="start")
    out += tag(FAULT_PX, y, "常驻集大小：1 页", PHYS, anchor="start")
    save("vm-rss", W, H, out)


def valid_bit_cases():
    """The two pages with valid bit 0 of the valid-bit-zero page (2026-12-05,
    after the lecturer: 「51页的文字去掉，改成示意图，两种情况都在写有效位为0的页，
    出现不同的结果」). Two panels drawn alike, side by side: left, VP 4, a page
    malloc has requested and nothing has accessed (VP 4 as on the page-fault
    page); right, VP 0, the page of address 0, never requested. The first row
    is the same in both: the process writes the page (blue, 写入, as 访问 on the
    page-fault page), the PTE holds valid bit 0 (grey) and no PPN, and the
    write faults (the red cross and tag of fault-steps-3). Only the second row,
    after the write, differs: left, the PTE holds valid bit 1 (green) and PPN 1
    (orange), a dashed pointer runs from the PPN to PP 1, which holds VP 4 as
    in fault-steps-4, and the write is done; right, the process is terminated
    (Segmentation fault). Cells, header and colours are fault_state()'s. The
    figure shows what happens and nothing of how the handler tells the two
    pages apart: no virtual memory area, no lawful or unlawful.
    Redrawn the same day (「"写入时"去掉，"写入之后"移到框里面去」): the row
    names left of the panels are gone, and 写入之后 starts the second row inside
    each panel, followed by the result's tag. The panels have one width and
    the same positions for every cell, arrow and label, and the canvas holds
    nothing beside them, so the pair is centred. The header row was then moved
    7 px further from the panel's name (「标题距离标题下面的内容有点太近了」),
    and the rows and the bottom padding gave the 7 px back."""
    rh, cols = FAULT_RH, (64, 56)               # a row, the PTE's columns: valid bit, PPN
    vw, ppw = 80, 80                            # the virtual page, the physical page
    head, hh = 35, 26                           # the PTE's header row, lower than a row
    y1 = head + hh                              # the write
    y2 = y1 + rh + 14                           # after the write
    c1, c2 = y1 + rh / 2, y2 + rh / 2
    bw, bh, gap = 496, y2 + rh + 6, 20          # a panel: a container as in fault-return
    out = []
    cases = [("malloc 申请过、未访问的页", "VP 4"), ("空指针所指的地址 0，从未申请", "VP 0")]
    for index, (name, page) in enumerate(cases):
        bx = 1 + index * (bw + gap)
        vx = bx + 14                            # the virtual page, and 写入之后 under it
        rx = vx + tw("写入之后", NOTE) + 10     # the result of the write starts here
        tx = vx + 180                           # the PTE
        sx = tx + sum(cols)
        out.append(rect(bx, 1, bw, bh, WHITE, LINE, rx=8, width=1.6))
        out.append(title(bx + bw / 2, 16, name))
        out += cell(vx, y1, vw, rh, page, VIRT, size=15)
        header, _ = grid(tx, head, list(cols), [], rh=hh, header=["有效位", "PPN"])
        table, _ = grid(tx, y1, list(cols), [["0", "–"]], rh=rh, styles={(0, 0): KERN},
                        size=16)
        out += header + table
        out += flow(vx + vw + 2, c1, tx - 2, "写入", BLUE)
        out += cross(sx + 22, c1, 8)
        out += tag(sx + 74, c1, "页错误", BAD)
        out.append(label(vx, c2, "写入之后", NOTE, MUTED, anchor="start"))
        if index == 0:
            out += tag(rx, c2, "写入完成", SECOND, anchor="start")
            table, _ = grid(tx, y2, list(cols), [["1", "1"]], rh=rh,
                            styles={(0, 0): SECOND, (0, 1): PHYS}, size=16)
            out += table
            px = sx + 44
            out.append(arrow(sx + 2, c2, px - 2, c2, INK, dash=DASH))
            out += cell(px, y2, ppw, rh, "VP 4", PHYS, size=15)
            out.append(label(px + ppw + 10, c2, "PP 1", 14, MUTED, anchor="start", font=MONO))
        else:
            out += tag(rx, c2, "进程被终止", BAD, anchor="start")
            out.append(label(tx, c2, "Segmentation fault", 14, INK, anchor="start", font=MONO))
    save("valid-bit-cases", bx + bw + 1, bh + 3, out)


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


def model_load():
    """Loading a model file with read and with mmap, for the mmap-model page
    (2026-12-05, the lecturer: 「文字全部删掉，主要讲省内存的问题，类似51页那样，
    画两张图对比，说明一个是拷贝，一个是映射，导致内核中的内存占用有区别」).

    Two panels of one width, as in valid-bit-cases, each under its listing on the
    page: the canvas is the page's text width, 1120, and a panel is as wide as a
    listing, 548, with the listings' gap of 24 between them. Both panels draw the
    same three pages of the file and the same cells, row for row. The disk (the
    drum of shared-mapping) is read into three physical pages of the page cache,
    framed in the kernel's grey. Under read, the page cache is copied up into
    three more physical pages, the buffer (the process's memory, not the
    kernel's), and the three virtual pages of weights point to the buffer. Under
    mmap the buffer's three pages stay free, and the virtual pages point to the
    page cache itself. Operations are solid and named (读入, 复制), pointers are
    dashed, as on the fault-return page. A tag under each address space counts
    the physical pages the file takes: 6 and 3. Rows of 27 and a gap of 26 for
    复制 keep the figure 290 high, so that the screenshot fits under it."""
    bw, gap = 546.4, 24                         # a panel, as wide as a listing with its edge
    rh, dots = 27, 16                           # a page, a ⋮ run
    vw, pw = 90, 116                            # the virtual pages, the physical pages
    head = 40                                   # the columns' names
    y0 = head + 10 + dots                       # the first page: virtual pages and the buffer
    ftop = y0 + 3 * rh + 26                     # the kernel's frame, 复制 runs up in between
    fpad, flab = 4, 22
    c0 = ftop + fpad                            # the first page of the page cache
    fbottom = c0 + 3 * rh + flab
    bh = fbottom + 7
    mid = c0 + 1.5 * rh                         # the page cache's middle row: 读入
    out = []
    cases = [("read", "：复制到缓冲区", True), ("mmap", "：映射到页缓存", False)]
    for index, (call, rest, copy) in enumerate(cases):
        bx = 0.8 + index * (bw + 1.6 + gap)
        vx = bx + 87
        px = vx + vw + 80
        dw = 90
        dx = px + pw + fpad + 62
        out.append(rect(bx, 1, bw, bh, WHITE, LINE, rx=8, width=1.6))
        width = tw(call, TITLE, MONO) + tw(rest, TITLE)
        out += label_line(bx + bw / 2 - width / 2, 16 + TITLE * 0.36,
                          [(call, MONO, INK, "bold"), (rest, FONT, INK, "bold")], size=TITLE)
        out.append(label(vx + vw / 2, head, "虚拟地址空间", SMALL, MUTED))
        out.append(label(px + pw / 2, head, "物理内存", SMALL, MUTED))
        # the virtual pages of weights, between runs of other addresses
        out += cell(vx, y0 - dots, vw, dots, "⋮", FREE, size=15)
        out += cell(vx, y0 + 3 * rh, vw, dots, "⋮", FREE, size=15)
        for k in range(3):
            out += cell(vx, y0 + k * rh, vw, rh, f"第 {k} 页", VIRT, size=15, font=FONT)
        out += vbrace(vx - 6, y0, y0 + 3 * rh, INK, "", right=False)
        out.append(label(vx - 20, y0 + 1.5 * rh, "weights", 15, INK, "bold", anchor="end",
                         font=MONO))
        # the buffer: three more physical pages under read, free under mmap
        for k in range(3):
            if copy:
                out += cell(px, y0 + k * rh, pw, rh, f"文件第 {k} 页", PHYS, size=14, font=FONT)
            else:
                out += cell(px, y0 + k * rh, pw, rh, "空闲", FREE, size=14, font=FONT,
                            color=MUTED)
        if copy:
            out.append(label(px + pw + 12, y0 + 1.5 * rh, "缓冲区（进程）", SMALL, INK,
                             anchor="start"))
        # the page cache, in the kernel's memory
        out.append(rect(px - fpad, ftop, pw + 2 * fpad, fbottom - ftop, KERN[0], KERN[1], rx=6,
                        width=1.4))
        for k in range(3):
            out += cell(px, c0 + k * rh, pw, rh, f"文件第 {k} 页", PHYS, size=14, font=FONT)
        out.append(label(px + pw / 2, fbottom - flab / 2 - 1, "页缓存（内核）", SMALL, INK, "bold"))
        # the disk, read into the page cache
        out.append(label(dx + dw / 2, mid - 45, "磁盘", SMALL, MUTED))
        out += disk(dx, mid - 31, dw, 62, "文件", KERN, size=16)
        out += flow(dx - 2, mid, px + pw + fpad + 2, "读入", INK)
        for k in range(3):
            y = y0 + k * rh + rh / 2
            if copy:
                out.append(arrow(vx + vw + 2, y, px - 2, y, INK, dash=DASH))
            else:
                out.append(arrow(vx + vw + 2, y, px - fpad - 2, c0 + k * rh + rh / 2, INK,
                                 dash=DASH))
        if copy:
            cx = px + pw / 2
            out.append(arrow(cx, ftop - 2, cx, y0 + 3 * rh + 2, INK))
            out.append(label(cx + 10, (ftop + y0 + 3 * rh) / 2, "复制", NOTE, INK,
                             anchor="start"))
        out += tag(vx + vw / 2, mid, f"占用 {6 if copy else 3} 个物理页", PLAIN)
    save("model-load", 1120, bh + 3, out)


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


COW_VW, COW_COLS, COW_PW = 140, (60, 64), 136   # a virtual page, R/W and PPN, a physical page
COW_GAPS = (64, 70)                             # address space to page table, page table to memory
COW_HEAD, COW_HH, COW_DOTS, COW_RH = 28, 28, 26, 44
COW_R0 = COW_HEAD + COW_HH + COW_DOTS           # the row of VP 0, its PTEs and PP 5
COW_END = COW_R0 + 2 * COW_RH                   # under VP 1, its PTEs and PP 6
COW_P7 = COW_END + 28                           # PP 7, under the gap that 复制 crosses
COW_PAD = 5                                     # the area's frame around VP 0 and VP 1


def cow_columns():
    """x of the five columns of cow: address space, page table, memory, page table,
    address space."""
    vw, pw = COW_VW, COW_PW
    table = sum(COW_COLS)
    gap1, gap2 = COW_GAPS
    vx1 = 20                                    # room for the address space's title
    tx1 = vx1 + vw + gap1
    px = tx1 + table + gap2
    tx2 = px + pw + gap2
    vx2 = tx2 + table + gap1
    return vx1, tx1, px, tx2, vx2


def cow_frame(step):
    """One frame of private-cow, drawn as the page-fault page draws its frames
    (2026-12-05, the lecturer: 「画完整一点啊」). Five columns, mirrored about
    physical memory: process 1's virtual address space (blue) and page table,
    physical memory, process 2's page table and address space (green). Each
    address space holds VP 0 and VP 1 between ⋮ runs, framed as the virtual
    memory area that maps the file privately and labelled under the column
    虚拟内存区域 and 私有映射，可读可写 (bold). Each page table has the header
    R/W | PPN and a PTE level with each page, tied to it by the grey dashed line
    of the page-fault page. Physical memory holds PP 5 and PP 6 (文件第 0 页,
    文件第 1 页) level with the PTEs and PP 7 under a gap. The PTEs point to their
    pages by dashed arrows, as on the fault-return page.

    step 1: both page tables point to PP 5 and PP 6 with R/W 0, PP 7 is free.
    2: process 2 writes VP 1 (a solid green arrow, 写入, in place of the dashed
    line); its R/W turns red, with the cross and 页错误 under the page table.
    3: the handler looks up the area: process 2's frame and label get dark
    edges, and 查虚拟内存区域 stands under the page table. 4: 复制 copies PP 6
    into PP 7 (文件第 1 页的副本), and process 2's PTE becomes R/W 1, PPN 7, the
    changed cells with dark edges. Process 1 never changes."""
    vw, pw, (rww, ppw) = COW_VW, COW_PW, COW_COLS
    table = rww + ppw
    vx1, tx1, px, tx2, vx2 = cow_columns()
    rows = (COW_R0, COW_R0 + COW_RH)            # VP 0, VP 1
    centre = [top + COW_RH / 2 for top in rows]
    out = [title(vx1 + vw / 2, 14, "进程 1 的虚拟地址空间"), title(tx1 + table / 2, 14, "进程 1 的页表"),
           title(px + pw / 2, 14, "物理内存"), title(tx2 + table / 2, 14, "进程 2 的页表"),
           title(vx2 + vw / 2, 14, "进程 2 的虚拟地址空间")]
    for proc, vx, tx, style in ((1, vx1, tx1, VIRT), (2, vx2, tx2, SECOND)):
        mine = proc == 2                        # process 2 writes
        mirror = proc == 2
        # the address space: VP 0 and VP 1 in their area, between runs of other addresses
        top = COW_HEAD + COW_HH
        out += cell(vx, top, vw, COW_R0 - COW_PAD - 4 - top, "⋮", FREE, size=15)
        out += cell(vx, COW_END + COW_PAD + 4, vw, 18, "⋮", FREE, size=15)
        for k, row in enumerate(rows):
            out += cell(vx, row, vw, COW_RH, f"VP {k}", style, size=15)
        looked = mine and step == 3
        out.append(rect(vx - COW_PAD, COW_R0 - COW_PAD, vw + 2 * COW_PAD,
                        2 * COW_RH + 2 * COW_PAD, "none", INK if looked else style[1], rx=6,
                        width=HOT if looked else 1.8))
        # the area's label, under the column
        ly = COW_END + COW_PAD + 4 + 18 + 18
        out.append(label(vx + vw / 2, ly, "虚拟内存区域", NOTE, INK))
        parts = [("私有映射，", FONT, INK, "normal"), ("可读可写", FONT, INK, "bold")]
        width = sum(tw(s, NOTE) for s, *_ in parts)
        out += label_line(vx + vw / 2 - width / 2, ly + 20 + NOTE * 0.36, parts, size=NOTE)
        if looked:
            out.append(rect(vx - COW_PAD, ly - 14, vw + 2 * COW_PAD, 48, "none", INK, rx=6,
                            width=HOT))
        # the page table: a header, ⋮ runs, and one PTE level with each page
        cols = [ppw, rww] if mirror else [rww, ppw]
        head = ["PPN", "R/W"] if mirror else ["R/W", "PPN"]
        rw_col = 1 if mirror else 0
        values = [["0", "5"], ["0", "6"]]
        styles = {(r, c): (KERN if c == rw_col else PHYS) for r in range(2) for c in range(2)}
        if mine and step in (2, 3):
            styles[(1, rw_col)] = BAD
        if mine and step == 4:
            values[1] = ["1", "7"]
        if mirror:
            values = [list(reversed(v)) for v in values]
        header, _ = grid(tx, COW_HEAD, cols, [], rh=COW_HH, header=head)
        cells, _ = grid(tx, COW_R0, cols, values, rh=COW_RH, styles=styles, size=16)
        out += header + cells
        for top, high in ((COW_HEAD + COW_HH, COW_DOTS), (COW_END, 18)):
            x = tx
            for w in cols:
                out += cell(x, top, w, high, "⋮", FREE, size=15)
                x += w
        if mine and step == 4:
            out.append(rect(tx, rows[1], table, COW_RH, "none", INK, rx=0, width=HOT))
        # a page and its PTE: the grey dashed line, or process 2's write to VP 1
        near, far = (tx + table, vx) if mirror else (vx + vw, tx)
        for k, y in enumerate(centre):
            if mine and k == 1 and step >= 2:
                out += flow(vx - 2, y, tx + table + 2, "写入", GREEN)
            else:
                out.append(line(near, y, far, y, MUTED, 1.6, dash=DASH))
        # each PTE points to its physical page
        edge = tx if mirror else tx + table
        target = px + pw if mirror else px
        for k, y in enumerate(centre):
            goal = COW_P7 + COW_RH / 2 if (mine and k == 1 and step == 4) else y
            out.append(arrow(edge + (-2 if mirror else 2), y, target + (2 if mirror else -2), goal,
                             INK, dash=DASH))
    # physical memory
    out += cell(px, COW_HEAD + COW_HH, pw, COW_DOTS, "⋮", FREE, size=15)
    copied = step == 4
    pages = [(rows[0], "PP 5", "文件第 0 页", PHYS), (rows[1], "PP 6", "文件第 1 页", PHYS),
             (COW_P7, "PP 7", "文件第 1 页的副本" if copied else "空闲", PHYS if copied else FREE)]
    for top, name, sub, style in pages:
        out.append(rect(px, top, pw, COW_RH, style[0], style[1], rx=0, width=1.4))
        out.append(label(px + pw / 2, top + COW_RH / 2 - 9, name, 16, INK, font=MONO))
        out.append(label(px + pw / 2, top + COW_RH / 2 + 11, sub, 14, MUTED))
    out += cell(px, COW_P7 + COW_RH, pw, 18, "⋮", FREE, size=15)
    if copied:
        out.append(rect(px, COW_P7, pw, COW_RH, "none", INK, rx=0, width=HOT))
        cx = px + pw / 2
        out.append(arrow(cx, COW_END + 2, cx, COW_P7 - 2, INK))
        out.append(label(cx + 10, (COW_END + COW_P7) / 2, "复制", NOTE, INK, anchor="start"))
    # the step, under process 2's page table
    ty = COW_END + 18 + 24
    if step == 2:
        out += cross(tx2 + 18, ty, 8)
        out += tag(tx2 + 80, ty, "页错误", BAD)
    elif step == 3:
        out += tag(tx2 + table / 2, ty, "查虚拟内存区域", KERN)
    return out


def cow():
    """The four frames of private-cow (cow_frame()). They replace three frames
    of 2026-11 that put the page, R/W and PPN in one row of cells with a brace
    for the area beside them; the lecturer found them unreadable (「啊？这谁看得
    懂，画完整一点啊」, 2026-12-05)."""
    vx1, tx1, px, tx2, vx2 = cow_columns()
    W = vx2 + COW_VW + 20
    H = COW_P7 + COW_RH + 18 + 4
    save_frames("cow", W, H, [cow_frame(step) for step in (1, 2, 3, 4)])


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
    """Kept for the old exercise figure. The page no longer shows it (2026-12-07).

    It drew the case in which one movsq raises the most page faults.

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
    fault_steps()
    demand_request()
    valid_bit_cases()
    vm_rss()
    areas()
    fault_cases()
    memory_mapping()
    process_areas()
    mmap_file()
    model_load()
    shared_mapping()
    mapping_write()
    private_naive()
    cow()
    fork_cow()
    huge_page_use()
    ex_count()
    ex_fault()
    ex_fault_frames()
