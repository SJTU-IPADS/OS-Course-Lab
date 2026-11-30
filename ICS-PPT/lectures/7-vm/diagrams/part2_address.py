#!/usr/bin/env python3
"""Part 1, first half: from the motivation of virtual memory to one page table.

The opening is OS.pptx, the ICS1 deck, slides 49-62 as they are (2026-11-30,
second version): every figure and screenshot of those slides redrawn in this
deck's style. It writes process-layout (49), cores (50), partition-2
(51, the cores, the arrow and the memory), hardware-overview, app-grid and llama-post (52), process-image (53),
time-share-1 and -2 (54-56), goal-isolation, goal-uniform and goal-capacity
(57, the lecturer's addition), and virtual-physical-small (slide 59's figure
at the width of slide 61, 404 wide since 2026-11-30, first 418) and gpu-post (61, 640 wide since 2026-11-30, in the
left column under the two items, first 1090 wide across the bottom).

Then base-bound, base-defect, paging, address-split, page-table, translate and
translation-steps.

physical-addressing, memory-partition, physical-defects, time-sharing,
virtual-addressing and beyond-capacity are the first redraw of the opening,
which the lecturer rejected on 2026-11-30. No page shows them, and the
functions stay so that the files can be made again. The same holds for four
figures of the second version that the lecturer took out on 2026-11-30:
partition-1 (slide 51, the first frame before the memory appears; the
animation was removed, the page shows partition-2 alone, and the function
still writes both), virtual-physical (slide 59, whose page was deleted;
virtual_physical() still draws virtual-physical-small), terminal-1 and -2
(slide 60, whose page is now a p.demo that runs examples/vm1.c and vm2.c)
and linux-layout (slide 62, whose page was deleted).
"""

from vmkit import *


def unmapped(x, y, w, h):
    """A run of virtual addresses that no mapping covers."""
    return cell(x, y, w, h, "未映射", FREE, size=SMALL, font=FONT, color=MUTED)


def both_ways(x1, y1, x2, y2, bend, color=INK):
    """A curved arrow with a head at each end."""
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    norm = (dx * dx + dy * dy) ** 0.5 or 1
    cx, cy = mx + dy / norm * bend, my - dx / norm * bend
    head = f"url(#ah-{color[1:]})"
    return (f'<path d="M {x1:.1f} {y1:.1f} Q {cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}" fill="none" '
            f'stroke="{color}" stroke-width="2" marker-start="{head}" marker-end="{head}"/>')


def wrap(s, size, width):
    """Break a latin sentence into lines no wider than width, by tw()."""
    lines, now = [], ""
    for word in s.split(" "):
        test = f"{now} {word}" if now else word
        if tw(test, size) > width and now:
            lines.append(now)
            now = word
        else:
            now = test
    return lines + [now]


# ---------------------------------------------------------------------------
# The opening: OS.pptx slides 49-62.

def process_layout():
    """Slide 49, 进程内存布局: the CPU of the slide (AArch64: X0-X30, the PC,
    the SP and PSTATE with its condition codes) and the memory of one process,
    joined by the address, the data and the instructions."""
    W, H = 980, 430
    cx, cy, cw, ch = 4, 6, 560, 420             # the CPU
    out = [rect(cx, cy, cw, ch, WHITE, INK, rx=8, width=1.6),
           label(cx + cw - 46, cy + 26, "CPU", 17, INK, "bold")]
    gx, gy, gw, gh = 28, 74, 62, 34             # the general registers, 4 x 8
    out.append(title(gx, gy - 20, "通用寄存器", anchor="start"))
    for row in range(4):
        for col in range(8):
            n = row * 8 + col
            out += cell(gx + col * gw, gy + row * gh, gw, gh, f"X{n}" if n < 31 else "", PLAIN,
                        size=15)

    def register(x, y, name, what):
        """A 64-bit register: its name in the box, bit 63 and bit 0 over it."""
        return (cell(x, y, 100, 36, name, PLAIN, size=16, font=FONT, weight="bold")
                + [label(x, y - 11, "63", SMALL, MUTED, anchor="start"),
                   label(x + 100, y - 11, "0", SMALL, MUTED, anchor="end"),
                   label(x + 50, y + 56, what, NOTE)])

    out += register(gx, 254, "PC", "程序计数器")
    out += register(gx, 340, "SP", "栈顶地址")
    # PSTATE: ..., N Z C V at bits 31-28, ... down to bit 0
    px, py = 190, 254
    out += cell(px, py, 44, 36, "…", PLAIN, font=FONT)
    for k, flag in enumerate("NZCV"):
        out += cell(px + 44 + 36 * k, py, 36, 36, flag, PLAIN, size=15)
        out.append(label(px + 44 + 36 * k + 18, py - 11, str(31 - k), SMALL, MUTED))
    wide = px + 44 + 4 * 36
    out += cell(wide, py, 526 - wide, 36, "…", PLAIN, font=FONT)
    out.append(label(wide + 2, py - 11, "27", SMALL, MUTED, anchor="start"))
    out.append(label(526, py - 11, "0", SMALL, MUTED, anchor="end"))
    out += brace(px + 44, wide, py + 40, INK, "条件码")
    out += brace(wide, 526, py + 40, INK, "掩码、特权级、执行状态等")
    out.append(title((px + 526) / 2, py + 106, "程序状态寄存器 PSTATE"))
    # the memory: one process, the stack at the top, code and data at the bottom
    mx, mw, top = 770, 206, 36
    out.append(title(mx + mw / 2, 18, "内存"))
    out.append(rect(mx, top, mw, 390, WHITE, LINE, rx=0))
    for y, h, name in ((100, 42, "栈"), (173, 36, "动态链接库"), (240, 52, "堆"),
                       (310, 35, "数据段"), (345, 35, "代码段")):
        out += cell(mx + 16, y, mw - 32, h, name, VIRT, font=FONT)
    left, right = cx + cw + 2, mx - 2
    for y, name, color, both in ((54, "地址", ORANGE, False), (202, "数据", INK, True)):
        out.append(arrow(left, y, right, y, color, both=both))
        out.append(title((left + right) / 2, y - 18, name))
    out.append(arrow(right, 375, left, 375, INK))
    out.append(title((left + right) / 2, 357, "指令"))
    save("process-layout", W, H, out)


STACKS = (2, 3, 2, 2)           # the apps on each core, as on slides 50-56


def cores(x, y, k=1.0, shared=True):
    """The four cores of slides 50-56 with the apps on each, and the memory
    under them: one bar for all (shared) or a box per core. Returns the
    shapes, the middle and the bottom of the memory."""
    core, pitch, app_h, gap = 38 * k, 68 * k, 26 * k, 5 * k
    size = SMALL if k < 1.2 else NOTE
    top = y + 3 * (app_h + gap)
    out = []
    for i, count in enumerate(STACKS):
        left = x + i * pitch
        for j in range(count):
            out += cell(left, top - (j + 1) * (app_h + gap), core, app_h, "应用", VIRT,
                        size=size, font=FONT, rx=4)
        out += cell(left, top, core, core, "", PLAIN, rx=6, width=1.6)
        out.append(label(left + core / 2, top + core + 12 * k, f"Core-{i}", size))
    mem_y, mem_h = top + core + 26 * k, 30 * k
    if shared:
        out += cell(x, mem_y, 3 * pitch + core, mem_h, "内存", PHYS, size=size, font=FONT, rx=4)
    else:
        for i in range(4):
            out += cell(x + i * pitch - 7 * k, mem_y, core + 14 * k, mem_h, "内存", PHYS,
                        size=size, font=FONT, rx=4)
    return out, mem_y + mem_h / 2, mem_y + mem_h


def cores_alone():
    """Slide 50: the cores and the one memory, the question in the title."""
    shapes, _, bottom = cores(4, 4, k=1.5)
    save("cores", 3 * 68 * 1.5 + 38 * 1.5 + 8, bottom + 4, shapes)


def partition():
    """Slide 51, negotiated partitioning. The memory shows on a click: frame 1
    is the cores and the arrow, frame 2 adds the memory, where each program
    and the operating system hold a stack and a part for code and data. The
    arrow leaves the cores at the height of their memory."""
    W, H = 700, 316
    shapes, mid, _ = cores(10, 66)
    pointer = shapes + [arrow(300, mid, 420, mid, INK)]
    mx, mw = 480, 214
    column = [title(mx + mw / 2, 12, "内存"), rect(mx, 26, mw, 286, WHITE, LINE, rx=0)]
    for y, name, style in ((36, "程序 1 栈", VIRT), (70, "程序 2 栈", SECOND),
                           (104, "操作系统栈", KERN)):
        column += cell(mx + 12, y, mw - 24, 28, name, style, font=FONT)
    for y, name, style in ((168, "程序 1", VIRT), (214, "程序 2", SECOND),
                           (260, "操作系统", KERN)):
        column.append(rect(mx + 12, y, mw - 24, 42, style[0], style[1], rx=0))
        column.append(label(mx + mw / 2, y + 12, name, 16))
        column.append(label(mx + mw / 2, y + 31, "代码和数据", SMALL, MUTED))
    save("partition-1", W, H, pointer)
    save("partition-2", W, H, pointer + column)


def time_share():
    """Slides 54-56, time sharing. Frame 1 (slide 54) is the cores alone,
    frame 2 (slides 55 and 56) adds the arrow and the new design: each core
    has its own memory, and every memory goes to the disk and back.
    629 x 282 (2026-11-30, first 760): the arrow between the two designs is
    64 long with 28 on each side (first 120, with 48 and 81), so that the top
    left of slide 56 does not look empty."""
    W, H = 629, 282
    left, mid, _ = cores(8, 4)
    rx = 377
    right, _, bottom = cores(rx, 4, shared=False)
    out = [arrow(278, mid, 342, mid, INK)] + right
    dx, dw, dy = rx + 121 - 66, 132, bottom + 30
    out += disk(dx, dy, dw, 62, "磁盘", KERN)
    for i, (tx, ty, bend) in enumerate(((dx + 2, dy + 34, 24), (dx + 46, dy + 4, 8),
                                        (dx + dw - 46, dy + 4, -8), (dx + dw - 2, dy + 34, -24))):
        out.append(both_ways(rx + i * 68 + 19, bottom + 3, tx, ty, bend))
    save("time-share-1", W, H, left)
    save("time-share-2", W, H, left + out)


def hardware_overview():
    """Slide 52, the screenshot of a laptop's hardware overview: its memory,
    24 GB, framed. The rows after the memory (firmware versions, the serial
    number and device identifiers) are left out."""
    W, H = 470, 196
    out = [rect(2, 2, W - 4, H - 4, WHITE, LINE, rx=8), title(22, 26, "硬件概览：", anchor="start")]
    rows = (("型号名称：", "MacBook Air"), ("型号标识符：", "Mac14,2"), ("芯片：", "Apple M2"),
            ("核总数：", "8（4 性能和 4 能效）"), ("内存：", "24 GB"))
    for i, (key, value) in enumerate(rows):
        y = 60 + i * 27
        out.append(label(40, y, key, NOTE, anchor="start"))
        out.append(label(180, y, value, NOTE, anchor="start"))
    y = 60 + 4 * 27
    out.append(rect(30, y - 14, 270, 28, "none", INK, rx=4, width=HOT))
    save("hardware-overview", W, H, out)


def app_grid():
    """Slide 52, the screenshot of the same laptop's applications: one page of
    34 of them, with the dots of four pages under it. 390 wide (2026-11-30,
    first 442) so that each item of the text beside it fits on one line."""
    W, H = 390, 298
    out = [rect(2, 2, W - 4, H - 4, WHITE, LINE, rx=8)]
    for n in range(34):
        row, col = divmod(n, 7)
        out += cell(19 + col * 52, 16 + row * 50, 40, 40, "应用", VIRT, size=SMALL, font=FONT,
                    rx=8)
    for i in range(4):
        out.append(circle(W / 2 - 27 + 18 * i, 278, 4, INK if i == 1 else WHITE, INK))
    save("app-grid", W, H, out)


def llama_post():
    """Slide 52, the screenshot of a post: llama.cpp loads its weights with
    mmap() and uses half as much memory. The picture of the post is left out.
    390 wide (2026-11-30, first 442), as app-grid above it."""
    W, H = 390, 166
    out = [rect(2, 2, W - 4, H - 4, WHITE, LINE, rx=8)]
    out += label_line(18, 30, [("r/programming", FONT, INK, "bold"),
                               (" · 5 mo. ago", FONT, MUTED, "normal")], NOTE)
    out.append(label(18, 46, "by alexeyr", SMALL, MUTED, anchor="start"))
    quote = ('"We modified llama.cpp to load weights using mmap() instead of C++ standard I/O. '
             'That enabled us to load LLaMA 100x faster using half as much memory."')
    for i, s in enumerate(wrap(quote, NOTE, W - 40)):
        out.append(label(18, 76 + i * 21, s, NOTE, anchor="start"))
    save("llama-post", W, H, out)


def process_image():
    """Slide 53, the run-time memory image of a process: from the area the
    kernel uses at the top to the read-only segment at 0x400000, with the
    stack growing down and the shared libraries and the heap growing up."""
    x, w = 78, 224
    parts = [(22, "内核使用区域", KERN), (22, "用户栈", VIRT), (34, "", FREE),
             (22, "共享库的内存映射区域", VIRT), (26, "", FREE),
             (38, "运行时堆", VIRT, "(通过 malloc 分配)"), (38, "读写段", VIRT, "(.data, .bss)"),
             (38, "只读段", VIRT, "(.init, .text, .rodata)"), (18, "", FREE)]
    out, tops = vstrip(x, 4, w, parts, size=15)
    mid = x + w / 2
    out.append(arrow(mid, tops[2] + 2, mid, tops[2] + 15, INK))
    out.append(arrow(mid, tops[3] - 2, mid, tops[3] - 15, INK))
    out.append(arrow(mid, tops[5] - 2, mid, tops[5] - 17, INK))
    out.append(label(x - 6, tops[8], "0x400000", SMALL, INK, anchor="end", font=MONO))
    out.append(label(x - 6, tops[9], "0", SMALL, INK, anchor="end", font=MONO))
    save("process-image", x + w + 4, tops[9] + 12, out)


def goal_isolation():
    """Slide 57, the first goal: a process cannot reach another's memory."""
    W, H = 400, 124
    out = node(4, 40, 100, 44, "进程 A", VIRT)
    out += cell(220, 10, 176, 44, "进程 A 的内存", VIRT, font=FONT)
    out += cell(220, 70, 176, 44, "进程 B 的内存", SECOND, font=FONT)
    out.append(arrow(106, 54, 218, 34, BLUE))
    out.append(arrow(106, 72, 218, 92, BLUE))
    out += cross(162, 82)
    save("goal-isolation", W, H, out)


def goal_uniform():
    """Slide 57, the second goal: every process sees one contiguous address
    space of the same layout."""
    W, H = 400, 112
    parts = ((50, "代码"), (50, "数据"), (60, "堆"), (106, ""), (60, "栈"))
    out = []
    for y, name, style in ((14, "进程 A", VIRT), (70, "进程 B", SECOND)):
        out.append(title(4, y + 14, name, anchor="start"))
        strip, lefts = hstrip(70, y, 28, [(w, s, style if s else FREE) for w, s in parts], size=15)
        out += strip
    for x in lefts:
        out.append(line(x, 44, x, 68, MUTED, 1.4, dash=DASH))
    save("goal-uniform", W, H, out)


def goal_capacity():
    """Slide 57, the third goal: the memory of all processes together exceeds
    physical memory."""
    W, H = 414, 100
    out = [title(4, 28, "物理内存", anchor="start"), title(4, 76, "进程", anchor="start")]
    out += cell(90, 12, 200, 32, "", PHYS)
    strip, _ = hstrip(90, 60, 32, [(110, "进程 A", VIRT), (110, "进程 B", SECOND),
                                    (100, "进程 C", USED)], size=15)
    out += strip
    out.append(line(290, 4, 290, 98, INK, 1.6, dash=DASH))
    save("goal-capacity", W, H, out)


# Slide 59 in the pixels of its picture (2000 wide): the runs of each column
# from top to bottom, None for an unmapped run, and for a mapped virtual run
# the index of the physical run it maps to.
VP_TOP, VP_BOTTOM, VP_PTOP, VP_PBOTTOM = 122, 1175, 290, 926
VP_A = ((122, 243, None), (243, 351, 3), (351, 660, None), (660, 736, 1), (736, 836, 5),
        (836, 1175, None))
VP_P = ((290, 366, None), (366, 440, "A"), (440, 540, "B"), (540, 640, "A"), (640, 726, "B"),
        (726, 826, "A"), (826, 926, None))
VP_B = ((122, 242, None), (242, 350, 2), (350, 760, None), (760, 836, 4), (836, 1175, None))


def virtual_physical(name, f, cw, ax, gap, size, head):
    """Slide 59, 虚拟内存与物理内存: the virtual address spaces of A and B on the
    two sides and physical memory in the middle, each run of A and B mapped to
    a run of physical memory. f scales the picture's pixels, cw is a column's
    width, size the label of an unmapped run, head the column names'."""
    top = 30
    px, bx = ax + cw + gap, ax + 2 * (cw + gap)
    W = bx + cw + ax

    def y(v):
        return top + (v - VP_TOP) * f

    def heading(x, v, s):
        return label(x, v, s, head, INK, "bold")

    name_a, name_b = "进程 A 的虚拟内存地址空间", "进程 B 的虚拟内存地址空间"
    out = [heading(max(ax + cw / 2, tw(name_a, head) / 2 + 4), 12, name_a),
           heading(px + cw / 2, y(VP_PTOP) - 16, "物理内存地址空间"),
           heading(min(bx + cw / 2, W - tw(name_b, head) / 2 - 4), 12, name_b)]
    for x, runs, style in ((ax, VP_A, VIRT), (bx, VP_B, SECOND)):
        for a, b, target in runs:
            if target is None:
                out += cell(x, y(a), cw, y(b) - y(a), "未映射区域", FREE, size=size, font=FONT,
                            color=MUTED)
            else:
                out += cell(x, y(a), cw, y(b) - y(a), "", style)
    for a, b, who in VP_P:
        out += cell(px, y(a), cw, y(b) - y(a), "", {"A": VIRT, "B": SECOND, None: FREE}[who])

    def middle(runs, k):
        a, b, _ = runs[k]
        return (y(a) + y(b)) / 2

    for k, (a, b, target) in enumerate(VP_A):
        if target is not None:
            out.append(arrow(ax + cw + 2, middle(VP_A, k), px - 3, middle(VP_P, target), BLUE))
    for k, (a, b, target) in enumerate(VP_B):
        if target is not None:
            out.append(arrow(bx - 2, middle(VP_B, k), px + cw + 3, middle(VP_P, target), GREEN))
    x1, y1, x2, y2 = bx - 2, middle(VP_B, 1), px + cw + 3, middle(VP_P, 2)
    if gap >= 100:                      # over the arrow, as on the slide
        out.append(label((x1 + x2) / 2 + 8, (y1 + y2) / 2 - 18, "映射", NOTE, GREEN))
    else:                               # narrow: under B's second arrow, where there is room
        x1, y1, x2, y2 = bx - 2, middle(VP_B, 3), px + cw + 3, middle(VP_P, 4)
        out.append(label((x1 + x2) / 2, (y1 + y2) / 2 + 20, "映射", SMALL, GREEN))
    bottom = y(VP_BOTTOM) + 18
    out.append(heading(ax + cw / 2, bottom, "虚拟内存"))
    out.append(heading(px + cw / 2, y(VP_PBOTTOM) + 18, "物理内存"))
    out.append(heading(bx + cw / 2, bottom, "虚拟内存"))
    save(name, W, bottom + 14, out)


def terminal():
    """Slide 60, the terminal: vm1.c and vm2.c as cat prints them. On a click
    the run of both programs shows over it (frame 2), at the place of the
    slide: both print the address 0x4c50f0."""
    size, lh = 15, 21
    prompt = "tmac@intel12-pc:~/ieee-ai-os/abstractions$"
    listing = []
    for n in (1, 2):
        listing += [(prompt, f" cat vm{n}.c"), "#include <stdio.h>", "", f"int val{n} = {n};", "",
                    "int main()", "{",
                    f'        printf("val{n} memory addr: %p, memory value: %d\\n", &val{n}, val{n});',
                    "        while(1) {}", "        return 0;", "}"]

    def lines(x, y, rows):
        out = []
        for i, row in enumerate(rows):
            base = y + i * lh + lh * 0.72
            if isinstance(row, tuple):
                out.append(mono(x, base, row[0], size, MUTED))
                out.append(mono(x + mono_width(row[0], size), base, row[1], size))
            elif row:
                out.append(mono(x, base, row, size))
        return out

    width = max(mono_width(r if isinstance(r, str) else "".join(r), size) for r in listing) + 32
    height = len(listing) * lh + 16
    back = [rect(2, 2, width, height, FILL_GREY, LINE, rx=4)] + lines(18, 10, listing)
    run = [(prompt, " ./vm1 & ./vm2"), "[4] 1199812", "val2 memory addr: 0x4c50f0, memory value: 2",
           "val1 memory addr: 0x4c50f0, memory value: 1"]
    rw = max(mono_width("".join(r) if isinstance(r, tuple) else r, size) for r in run) + 32
    ox, oy = round(width * 0.37), round(height * 0.46)
    front = [rect(ox, oy, rw, len(run) * lh + 16, WHITE, INK, rx=4, width=HOT)] + lines(
        ox + 16, oy + 8, run)
    W, H = ox + rw + 4, height + 6
    save("terminal-1", W, H, back)
    save("terminal-2", W, H, back + front)


def gpu_post():
    """Slide 61, the screenshot of a forum answer: a GPU's memory can be
    oversubscribed, and the runtime swaps pages between host and device.
    640 wide, to stand in the left column under the two items (2026-11-30, the
    lecturer: 「水平压缩一下放到左上角那段文字下面」; first 1090 wide across the
    bottom of the slide). The text is the same, wrapped into five lines at the
    same size, and the height follows from the number of lines."""
    W = 640
    # The post's curly quotes are straight here: the CJK face draws them full width.
    text_ = ('A pascal or volta GPU running in linux OS can have its memory "oversubscribed". '
             "In that case, the GPU runtime will swap pages of memory as needed between host and "
             "device. In order to take advantage of this, the memory must be allocated with a "
             "managed allocator, such as cudaMallocManaged")
    rows = wrap(text_, NOTE, W - 130)
    H = 50 + len(rows) * 21 + 6 + 2 * 21 + 7
    out = [circle(40, 46, 32, FILL_GREY, MUTED), label(40, 46, "NVIDIA", SMALL, INK, "bold")]
    out += label_line(90, 20, [("Robert_Crovella", FONT, INK, "bold"),
                               ("   Moderator", FONT, MUTED, "normal")], NOTE)
    out.append(label(W - 8, 14, "18 年 5 月", SMALL, MUTED, anchor="end"))
    out.append(rect(84, 30, W - 88, H - 34, FILL_GREY, LINE, rx=4))
    for i, s in enumerate(rows):
        out.append(label(98, 50 + i * 21, s, NOTE, anchor="start"))
    for i, count in enumerate(("46", "7")):
        y = 50 + len(rows) * 21 + 6 + i * 21
        out.append(label(98, y, "[url]Programming Guide :: CUDA Toolkit Documentation", NOTE,
                         anchor="start"))
        out.append(label(98 + tw("[url]Programming Guide :: CUDA Toolkit Documentation", NOTE)
                         - 30, y, count, NOTE, MUTED, anchor="start"))
    save("gpu-post", W, H, out)


def linux_layout():
    """Slide 62, the virtual memory layout of a Linux process: the kernel's
    code and data and the kernel stack above the line, the user stack, the
    code libraries, the heap, the data and the code below it, the last two
    loaded from the executable file."""
    x, w = 4, 150
    parts = [(12, "", FREE), (26, "内核代码及数据", KERN), (12, "", FREE), (26, "内核栈", KERN),
             (10, "", FREE), (34, "用户栈", VIRT), (42, "", FREE), (34, "代码库", VIRT),
             (42, "", FREE), (34, "用户堆", VIRT), (34, "数据", VIRT), (34, "代码", VIRT),
             (30, "", FREE)]
    out, tops = vstrip(x, 4, w, parts, size=15)
    out.append(line(x, tops[5], x + w, tops[5], INK, 4))
    mid = x + w / 2 + 3
    out.append(arrow(mid, tops[6] + 4, mid, tops[6] + 30, INK))
    out.append(arrow(mid, tops[9] - 4, mid, tops[9] - 30, INK))
    out += vbrace(x + w + 10, tops[10] + 2, tops[12] - 2, INK, "", depth=8)
    out.append(label(x + w + 34, (tops[10] + tops[12]) / 2 - 10, "从可执行文件", NOTE,
                     anchor="start"))
    out.append(label(x + w + 34, (tops[10] + tops[12]) / 2 + 10, "中载入", NOTE, anchor="start"))
    out.append(label(x + w + 12, tops[13] - 6, "0x0", SMALL, anchor="start", font=MONO))
    save("linux-layout", x + w + 34 + 6 * NOTE + 6, tops[13] + 4, out)


def physical_addressing():
    """One process in memory as the CPU uses it (OS.pptx slide 49): the CPU
    sends an address, an instruction comes back, data go both ways. The CPU
    holds a register file and the PC, with no register names (the slide drew
    ARM's), and the memory the regions of one process from the stack down to
    the code, the shared library of the slide left out."""
    W, H = 464, 262
    cx, cy, cw, ch = 4, 24, 150, 232          # the CPU container
    out = [rect(cx, cy, cw, ch, WHITE, INK, rx=8, width=1.6),
           label(cx + cw / 2, cy + 22, "CPU", TITLE, INK, "bold")]
    gx, gy, gw, gh = cx + 19, cy + 74, 28, 22  # the register file, 4 x 4 cells
    out.append(label(cx + cw / 2, gy - 15, "通用寄存器", SMALL, MUTED))
    for row in range(4):
        for col in range(4):
            out.append(rect(gx + col * gw, gy + row * gh, gw, gh, WHITE, INK, rx=0, width=1.2))
    out += cell(gx, gy + 4 * gh + 22, 4 * gw, 32, "PC", PLAIN, size=15, rx=4)
    # the memory: one process, from the stack (high addresses) to the code
    mx, mw, top = 320, 140, 44
    out.append(title(mx + mw / 2, top - 18, "内存"))
    strip, tops = vstrip(mx, top, mw, [
        (40, "栈", VIRT), (52, "⋮", FREE), (40, "堆", VIRT), (40, "数据段", VIRT),
        (40, "代码段", VIRT)])
    out += strip
    left, right = cx + cw + 2, mx - 2
    out += flow(left, 92, right, "地址", ORANGE)
    out.append(arrow(left, 150, right, 150, INK, both=True))
    out.append(label((left + right) / 2, 136, "数据", NOTE, INK))
    out += flow(right, 208, left, "指令", INK)
    save("physical-addressing", W, H - 15, out, top=15)


def memory_partition():
    """Negotiated partitioning (OS.pptx slide 51): each process and the
    operating system hold a part of physical memory, the stacks at the top and
    the code and data at the bottom, with free memory between them."""
    W, H = 288, 364
    sx, sw, top = 4, 280, 30
    out = [title(sx + sw / 2, 12, "物理内存")]
    strip, _ = vstrip(sx, top, sw, [
        (46, "进程 A 的栈", VIRT), (46, "进程 B 的栈", SECOND), (46, "操作系统的栈", KERN),
        (54, "空闲", FREE), (46, "进程 A 的代码和数据", VIRT),
        (46, "进程 B 的代码和数据", SECOND), (46, "操作系统的代码和数据", KERN)])
    out += strip
    save("memory-partition", W, H, out)


def physical_defects():
    """Two programs compiled apart keep a global variable at the same physical
    address, 0x404020 (the address vm1 and vm2 measure later), and both write
    it: a conflict."""
    W, H = 378, 276
    out = node(4, 40, 100, 54, "进程 A", VIRT) + node(4, 206, 100, 54, "进程 B", SECOND)
    out.append(title(254, 16, "物理内存"))
    strip, tops = vstrip(200, 34, 108, [
        (68, "", KERN), (34, "", FREE), (34, "0x404020", BAD), (34, "", FREE),
        (34, "", FREE), (34, "", FREE)], size=14, font=MONO)
    out += strip
    out.append(label(254, 68, "操作系统", 16))
    target = tops[2] + 17
    out.append(arrow(104, 67, 198, target - 6, BLUE))
    out.append(arrow(104, 233, 198, target + 6, GREEN))
    out.append(label(170, 88, "写入 1", 15, BLUE))
    out.append(label(170, 214, "写入 2", 15, GREEN))
    out += tag(343, target, "冲突", BAD)
    save("physical-defects", W, H, out)


def time_sharing():
    """Time sharing (OS.pptx slide 55), with two cores where the slide had
    four: each core has a fixed range of memory, which holds the memory of the
    one process the core runs. The other processes' memory waits on the disk,
    and a switch saves the whole memory there and restores the next one."""
    W, H = 960, 152
    cy, ch = 62, 56                           # the row of cores and memories
    mid = cy + ch / 2
    dx, dw = 400, 160                         # the disk
    out = [title(dx + dw / 2, 12, "磁盘")]
    out += disk(dx, 26, dw, 122, "", KERN)
    out += cell(dx + 16, 58, dw - 32, 30, "进程 C 的内存", USED, size=15, font=FONT)
    out += cell(dx + 16, 96, dw - 32, 30, "进程 D 的内存", USED, size=15, font=FONT)
    for side, (core, mem, proc, style) in enumerate(
            (((4, "核心 0"), 166, "进程 A", VIRT), ((852, "核心 1"), 634, "进程 B", SECOND))):
        (kx, name), mw = core, 160
        out += node(kx, cy, 104, ch, name, PLAIN, sub=f"运行{proc}")
        out.append(title(mem + mw / 2, cy - 16, f"{name} 的内存"))
        out += cell(mem, cy, mw, ch, f"{proc} 的内存", style, size=15, font=FONT)
        near, far = (kx + 104, mem) if side == 0 else (mem + mw, kx)
        out.append(arrow(near + 2, mid, far - 2, mid, INK, both=True))
        inner, outer = (mem + mw, dx) if side == 0 else (mem, dx + dw)
        out += flow(inner + 4, mid - 12, outer - 4, "保存", INK)
        out += flow(outer - 4, mid + 12, inner + 4, "恢复", INK, below=True)
    save("time-sharing", W, H, out)


def virtual_addressing():
    """Virtual and physical memory (OS.pptx slide 59): the virtual address
    spaces of A and B on the two sides, physical memory between them. Each
    mapped run lies in physical memory where any free run was, so runs that
    are neighbours in A (the second and the third) are far apart there, and
    the rest of each space is not mapped."""
    W, H = 692, 258
    vw, pw = 172, 120
    ax, px, bx = 4, 286, 516
    top = 34
    out = [title(ax + vw / 2, 12, "进程 A 的虚拟地址空间"), title(px + pw / 2, 12, "物理内存"),
           title(bx + vw / 2, 12, "进程 B 的虚拟地址空间")]
    runs_a = (36, 30, 54, 30, 30, 40)         # unmapped, A1, unmapped, A2, A3, unmapped
    runs_b = (24, 30, 82, 30, 54)             # unmapped, B1, unmapped, B2, unmapped
    tops_a = [top + sum(runs_a[:k]) for k in range(len(runs_a))]
    tops_b = [top + sum(runs_b[:k]) for k in range(len(runs_b))]
    for k, h in enumerate(runs_a):
        out += cell(ax, tops_a[k], vw, h, "", VIRT) if k in (1, 3, 4) else unmapped(ax, tops_a[k], vw, h)
    for k, h in enumerate(runs_b):
        out += cell(bx, tops_b[k], vw, h, "", SECOND) if k in (1, 3) else unmapped(bx, tops_b[k], vw, h)
    owners = ("A", "B", "A", "B", "A")       # the five runs of physical memory in use
    ptop = top + 9
    out += cell(px, ptop, pw, 24, "", FREE)
    for k, who in enumerate(owners):
        out += cell(px, ptop + 24 + 30 * k, pw, 30, who, VIRT if who == "A" else SECOND,
                    font=FONT, size=16)
    out += cell(px, ptop + 24 + 30 * len(owners), pw, 24, "", FREE)

    def run(k):
        return ptop + 24 + 30 * k + 15

    for k, target in ((1, 2), (3, 0), (4, 4)):
        out.append(arrow(ax + vw + 2, tops_a[k] + 15, px - 2, run(target), BLUE))
    for k, target in ((1, 1), (3, 3)):
        out.append(arrow(bx - 2, tops_b[k] + 15, px + pw + 2, run(target), GREEN))
    out.append(label((px + pw + bx) / 2 + 22, tops_b[1] - 2, "映射", NOTE, GREEN))
    save("virtual-addressing", W, H, out)


def beyond_capacity():
    """Exceeding the physical capacity (OS.pptx slide 61): of A's virtual
    address space, two runs lie in physical memory, the data of a third wait
    on the disk, and the rest is not mapped and takes no physical memory."""
    W, H = 394, 302
    vw, ax = 172, 4
    px, pw = 270, 120
    top = 34
    runs = (40, 30, 50, 30, 50, 30, 36)       # unmapped, A1, unmapped, A2, unmapped, A3, unmapped
    tops = [top + sum(runs[:k]) for k in range(len(runs))]
    out = [title(ax + vw / 2, 12, "进程 A 的虚拟地址空间"), title(px + pw / 2, 12, "物理内存")]
    for k, h in enumerate(runs):
        out += cell(ax, tops[k], vw, h, "", VIRT) if k in (1, 3, 5) else unmapped(ax, tops[k], vw, h)
    strip, ptops = vstrip(px, top, pw, [(18, "", FREE), (30, "A", VIRT), (30, "", USED),
                                        (30, "A", VIRT), (42, "", FREE)])
    out += strip
    dy = 214
    out.append(title(px + pw / 2, dy - 14, "磁盘"))
    out += disk(px, dy, pw, 82, "", KERN)
    out += cell(px + 16, dy + 32, pw - 32, 30, "A 的数据", VIRT, size=15, font=FONT)
    out.append(arrow(ax + vw + 2, tops[1] + 15, px - 2, ptops[1] + 15, BLUE))
    out.append(arrow(ax + vw + 2, tops[3] + 15, px - 2, ptops[3] + 15, BLUE))
    out.append(arrow(ax + vw + 2, tops[5] + 15, px + 14, dy + 47, BLUE))
    out.append(label((ax + vw + px) / 2 + 4, tops[5] + 2, "暂存", NOTE, BLUE))
    save("beyond-capacity", W, H, out)


GB = 30                 # pixels per GB in base-bound


def base_bound():
    W, H = 496, 250
    x0 = 20
    out = [title(x0, 16, "进程 B 的虚拟地址空间", anchor="start")]
    out += cell(x0, 32, 4 * GB, 38, "B", SECOND, font=FONT)
    out.append(label(x0 + 4 * GB + 10, 51, "4 GB", 14, MUTED, anchor="start", font=MONO))
    # the two registers of the MMU
    out.append(rect(296, 12, 204, 110, FILL_PURPLE, PURPLE, rx=6, width=1.6))
    out.append(title(398, 31, "MMU"))
    out += cell(312, 46, 172, 30, "基址 = 6 GB", PLAIN, font=FONT, size=15, rx=4)
    out += cell(312, 82, 172, 30, "长度 = 4 GB", PLAIN, font=FONT, size=15, rx=4)
    # physical memory
    top = 176
    out.append(title(x0, top - 16, "物理内存", anchor="start"))
    strip, lefts = hstrip(x0, top, 42, [
        (6 * GB, "A", VIRT), (4 * GB, "B", SECOND), (4 * GB, "C", USED), (2 * GB, "空闲", FREE)])
    out += strip
    for index, name in ((0, "0"), (1, "6 GB"), (2, "10 GB")):
        out.append(label(lefts[index], top + 58, name, 14, MUTED, font=MONO,
                         anchor="start" if index == 0 else "middle"))
    out.append(label(lefts[4], top + 58, "16 GB", 14, MUTED, anchor="end", font=MONO))
    # the mapping is a shift by the base
    out.append(line(x0, 70, lefts[1], top, GREEN, 1.6, dash=DASH))
    out.append(line(x0 + 4 * GB, 70, lefts[2], top, GREEN, 1.6, dash=DASH))
    save("base-bound", W, H, out, left=12)


def base_defect():
    """Two processes whose lengths were fixed when they were loaded, to scale.
    B reserved 4 GB and uses 8 MB: the rest of its range is internal
    fragmentation, drawn as in object-in-page of part 4 (the owner's fill for the part in use,
    grey beyond it, a brace). A filled its 10 GB and needs 1 GB more: the
    memory right after it is B's, and the only free run (2 GB) cannot hold the
    11 GB that a move would need. A is framed, as the process whose request
    fails."""
    W, H = 980, 138
    scale, x0, top, high = 56, 42, 60, 42
    used = 8                    # B's 8 MB, wider than to scale (0.45 px) so that it shows

    def at(gb):
        return x0 + gb * scale

    out = [label(x0, top + high + 16, "0", 14, MUTED, anchor="start", font=MONO),
           label(at(16), top + high + 16, "16 GB", 14, MUTED, anchor="end", font=MONO)]
    out += cell(at(0), top, 10 * scale, high, "进程 A", hot(VIRT), font=FONT,
                weight="bold", width=HOT)
    bx, bw = at(10), 4 * scale
    out += [rect(bx, top, bw, high, USED[0], USED[0], rx=0, width=0),
            rect(bx, top, used, high, SECOND[0], SECOND[0], rx=0, width=0),
            line(bx + used, top, bx + used, top + high, SECOND[1], 1),
            rect(bx, top, bw, high, "none", SECOND[1], rx=0, width=1.4),
            label(at(12), top + high / 2, "进程 B", 16, INK, "normal")]
    out += cell(at(14), top, 2 * scale, high, "空闲 2 GB", FREE, font=FONT)
    out += brace(bx + used + 3, bx + bw - 3, top + high + 4, MUTED, "内部碎片", size=15,
                 depth=7)
    # A as it would have to be: 11 GB from its base. Growing in place runs into
    # B, and moving it needs a free run of 11 GB.
    out += cell(at(0), 2, 11 * scale, 24, "进程 A", VIRT, font=FONT, rx=4, dash=DASH)
    out.append(label(at(11) - 12, 14, "11 GB", 14, MUTED, anchor="end", font=MONO))
    out += [arrow(at(10.5), 28, at(10.5), top - 3, BLUE, dash=DASH),
            elbow([(at(11) + 2, 14), (at(15), 14), (at(15), top - 3)], BLUE, dash=DASH)]
    out += cross(at(10.5), 37, r=7) + cross(at(15), 33, r=7)
    save("base-defect", W, H, out)


def paging():
    """The two processes of base-defect under paging, one cell a page. A's
    virtual pages lie in physical pages that are not adjacent, among B's pages
    and free ones. VP 5, the page A needs next, goes into a free physical page
    (PP 14) next to none of A's other pages."""
    W, H = 900, 108
    cw, x0, top, high = 50, 50, 56, 32
    vx, vtop, vhigh = 320, 2, 30
    placed = (2, 3, 6, 8, 11, 14)               # VP n lies in PP placed[n]
    new = 5                                      # the virtual page just added
    others = (0, 4, 9, 13)                       # B's pages
    out = [title(vx - 14, vtop + vhigh / 2, "进程 A 的虚拟地址空间", anchor="end")]
    for index in range(len(placed)):
        if index == new:
            out += cell(vx + index * cw, vtop, cw, vhigh, f"VP {index}", hot(VIRT), size=14,
                        weight="bold", width=HOT)
        else:
            out += cell(vx + index * cw, vtop, cw, vhigh, f"VP {index}", VIRT, size=14)
    out.append(title(x0, top - 13, "物理内存", anchor="start"))
    for index in range(16):
        x = x0 + index * cw
        if index == placed[new]:
            out += cell(x, top, cw, high, "A", hot(VIRT), font=FONT, size=16, weight="bold",
                        width=HOT)
        elif index in placed:
            out += cell(x, top, cw, high, "A", VIRT, font=FONT, size=16)
        elif index in others:
            out += cell(x, top, cw, high, "B", SECOND, font=FONT, size=16)
        else:
            out += cell(x, top, cw, high, "", FREE)
        out.append(label(x + cw / 2, top + high + 12, f"PP {index}", 14, MUTED, font=MONO))
    for virtual, physical in enumerate(placed):
        out.append(arrow(vx + virtual * cw + cw / 2, vtop + vhigh, x0 + physical * cw + cw / 2,
                         top - 2, BLUE))
    save("paging", W, H, out)


def address_split():
    W, H = 860, 180
    left, mid, right = 200, 520, 700            # VPN | VPO boundaries of the virtual address
    pleft = 290                                  # the physical address is shorter
    top, low, high = 30, 126, 46
    out = [title(left - 16, top + high / 2, "虚拟地址", anchor="end"),
           title(left - 16, low + high / 2, "物理地址", anchor="end")]
    out += cell(left, top, mid - left, high, "虚拟页号 VPN", VIRT, font=FONT)
    out += cell(mid, top, right - mid, high, "虚拟页偏移 VPO", KERN, font=FONT)
    out += cell(pleft, low, mid - pleft, high, "物理页号 PPN", PHYS, font=FONT)
    out += cell(mid, low, right - mid, high, "物理页偏移 PPO", KERN, font=FONT)
    for x, name, anchor in ((left, "n − 1", "start"), (mid - 6, "p", "end"),
                            (mid + 6, "p − 1", "start"), (right, "0", "end")):
        out.append(label(x, top - 15, name, 14, MUTED, anchor=anchor, font=MONO))
    out.append(arrow((left + mid) / 2, top + high, (pleft + mid) / 2, low - 2, INK))
    out += tag((left + pleft + 2 * mid) / 4 + 70, (top + high + low) / 2, "映射", KERN)
    out.append(arrow((mid + right) / 2, top + high, (mid + right) / 2, low - 2, MUTED))
    out.append(label((mid + right) / 2 + 12, (top + high + low) / 2, "不变", NOTE, MUTED,
                     anchor="start"))
    out.append(label(right + 18, top + high / 2, "n 位", NOTE, MUTED, anchor="start"))
    out.append(label(right + 18, low + high / 2, "m 位", NOTE, MUTED, anchor="start"))
    save("address-split", W, H, out)


def page_table():
    W, H = 560, 360
    tx, ty, rh = 104, 50, 34
    mapping = {1: 3, 2: 6, 4: 1, 7: 4}          # VPN -> PPN
    out = [title(tx + 85, 16, "页表"),
           label(tx - 12, ty + rh / 2, "VPN", 14, MUTED, "bold", anchor="end", font=MONO)]
    rows = [["1", f"{mapping[vpn]}"] if vpn in mapping else ["0", "–"] for vpn in range(8)]
    styles = {(vpn, 1): PHYS for vpn in mapping}
    table, _ = grid(tx, ty, [80, 90], rows, rh=rh, header=["有效位", "PPN"], styles=styles,
                    size=16)
    out += table
    for vpn in range(8):
        out.append(label(tx - 12, ty + rh * (vpn + 1.5), str(vpn), 16, INK, anchor="end",
                         font=MONO))
    out += tag(40, 24, "CR3", HARD, font=MONO)
    out.append(arrow(64, 35, tx - 2, ty + 2, PURPLE))
    # physical memory, one row per page
    mx, mw = 392, 100
    holds = {ppn: vpn for vpn, ppn in mapping.items()}
    out.append(title(mx + mw / 2, 16, "物理内存"))
    for ppn in range(8):
        top = ty + rh * (ppn + 1)
        text_in = f"VP {holds[ppn]}" if ppn in holds else ""
        out += cell(mx, top, mw, rh, text_in, PHYS if ppn in holds else FREE, size=15, rx=0)
        out.append(label(mx + mw + 8, top + rh / 2, f"PP {ppn}", 14, MUTED, anchor="start",
                         font=MONO))
    for vpn, ppn in mapping.items():
        out.append(arrow(tx + 170, ty + rh * (vpn + 1.5), mx - 2, ty + rh * (ppn + 1.5),
                         ORANGE))
    save("page-table", W, H, out)


# The page table of the small system (14-bit virtual, 12-bit physical, 64-byte
# pages), first 16 entries.
SMALL_TABLE = {0x00: 0x28, 0x02: 0x33, 0x03: 0x02, 0x05: 0x16, 0x08: 0x13, 0x09: 0x17,
               0x0A: 0x09, 0x0D: 0x2D, 0x0E: 0x11, 0x0F: 0x0D}


def small_table_rows(first, count):
    return [[f"{vpn:02X}", f"{SMALL_TABLE[vpn]:02X}" if vpn in SMALL_TABLE else "–",
             "1" if vpn in SMALL_TABLE else "0"] for vpn in range(first, first + count)]


def translate():
    """The whole translation of 0x03D4 in one figure. The virtual address is
    split into VPN 0x0F and VPO 0x14, the VPN leads to entry 0x0F of the page
    table (its VPN, PPN and valid bit filled), and the PPN 0x0D and the offset
    form the physical address 0x354."""
    W, H = 1000, 348
    va, vpn, vpo = 0x03D4, 0x0F, 0x14
    ppn = SMALL_TABLE[vpn]
    pa = ppn << 6 | vpo
    bw, bits_x, vtop = 32, 510, 46
    split = bits_x + 8 * bw
    widths, rh, tx = [50, 52, 64], 28, (28, 206)
    ttop = 40
    row_y = ttop + rh * 8 + rh / 2                  # centre of the row of VPN 0x0F
    ptop = row_y + 7 - 19

    # the page table, entry 0x0F (row 7 of the right half) filled
    out = [title(tx[0] + 172, 18, "页表（前 16 项）")]
    for half in range(2):
        styles = {(7, 0): VIRT, (7, 1): PHYS, (7, 2): SECOND} if half == 1 else {}
        shapes, _ = grid(tx[half], ttop, widths, small_table_rows(half * 8, 8), rh=rh,
                         header=["VPN", "PPN", "有效位"], styles=styles, size=16)
        out += shapes
    # the virtual address and its split
    out.append(title(bits_x + 7 * bw, 22, f"虚拟地址 0x{va:04X}"))
    for index in range(14):
        bit = va >> (13 - index) & 1
        out += cell(bits_x + index * bw, vtop, bw, 38, str(bit), VIRT if index < 8 else KERN)
    out += brace(bits_x + 2, split - 2, vtop + 44, BLUE, f"VPN = 0x{vpn:02X}")
    out += brace(split + 2, bits_x + 14 * bw - 2, vtop + 44, MUTED, f"VPO = 0x{vpo:02X}")
    # the lookup: from the VPN to its entry
    out.append(elbow([(bits_x + 4 * bw - 66, vtop + 66), (424, vtop + 66), (424, row_y - 7),
                      (tx[1] + sum(widths) + 3, row_y - 7)], BLUE))
    # the physical address: the PPN of the entry and the offset
    out.append(title(split - 3 * bw, ptop - 16, f"物理地址 0x{pa:03X}"))
    for index in range(12):
        bit = pa >> (11 - index) & 1
        out += cell(split - 6 * bw + index * bw, ptop, bw, 38, str(bit),
                    PHYS if index < 6 else KERN)
    out += brace(split - 6 * bw + 2, split - 2, ptop + 44, ORANGE, f"PPN = 0x{ppn:02X}")
    out += brace(split + 2, split + 6 * bw - 2, ptop + 44, MUTED, f"PPO = 0x{vpo:02X}")
    out.append(arrow(split + 3 * bw, vtop + 82, split + 3 * bw, ptop - 3, MUTED))
    out.append(arrow(tx[1] + sum(widths) + 2, row_y + 7, split - 6 * bw - 3, row_y + 7, ORANGE))
    save("translate", W, H, out, left=-7)       # the ink spans x = 27..959: centre it


def step(x1, y, x2, n, s, color):
    """An arrow with its step number and its label side by side over the middle."""
    wide = 24 + 6 + tw(s, NOTE)
    left = (x1 + x2) / 2 - wide / 2
    return ([arrow(x1, y, x2, y, color)] + badge(left + 12, y - 18, n, color)
            + [label(left + 30, y - 18, s, NOTE, color, anchor="start")])


def translation_steps():
    W, H = 820, 206
    out = [rect(20, 20, 430, 166, WHITE, LINE, rx=8, width=1.6),
           label(36, 40, "CPU", TITLE, MUTED, "bold", anchor="start")]
    out += node(44, 74, 120, 64, "处理器", PLAIN)
    out += node(300, 52, 126, 110, "MMU", HARD)
    out.append(rect(640, 20, 160, 166, WHITE, LINE, rx=8, width=1.6))
    out.append(label(720, 40, "内存", TITLE, MUTED, "bold"))
    out += cell(656, 52, 128, 48, "页表", KERN, font=FONT, rx=4)
    out += cell(656, 117, 128, 46, "数据", PHYS, font=FONT, rx=4)
    out += step(164, 106, 298, 1, "虚拟地址", BLUE)
    out += step(426, 62, 654, 2, "PTE 的地址", INK)
    out += flow(654, 84, 428, "PTE", INK, below=True)
    out += step(426, 140, 654, 3, "物理地址", ORANGE)
    out.append(elbow([(720, 163), (720, 174), (104, 174), (104, 140)], ORANGE))
    out.append(label(540, 161, "数据", NOTE, ORANGE))
    save("translation-steps", W, H, out)


if __name__ == "__main__":
    process_layout()
    cores_alone()
    partition()
    hardware_overview()
    app_grid()
    llama_post()
    process_image()
    time_share()
    goal_isolation()
    goal_uniform()
    goal_capacity()
    virtual_physical("virtual-physical", 0.42, 122, 44, 158, NOTE, TITLE)
    terminal()
    # 404 wide (gap 35, first 42 and 418 wide): on slide 61 the left column then
    # holds 「操作系统可以将部分虚拟内存区域数据暂存到磁盘上」 on one line in a browser
    # that sets text 1 % wider, and the page, now with the post under the items
    # and a highlight below, does not overflow (2026-11-30).
    virtual_physical("virtual-physical-small", 0.25, 78, 50, 35, SMALL, SMALL)
    gpu_post()
    linux_layout()
    physical_addressing()
    memory_partition()
    physical_defects()
    time_sharing()
    virtual_addressing()
    beyond_capacity()
    base_bound()
    base_defect()
    paging()
    address_split()
    page_table()
    translate()
    translation_steps()
