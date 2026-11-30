#!/usr/bin/env python3
"""Part 1, second half: multi-level page tables, the TLB, the exercises.

Writes two-level-map, two-level, walk2, four-level, huge-page, four-level-tree, walk-cost, tlb,
context-switch, switch-tlb, tlb-flush, tlb-pcid, full-path, pipt, vipt, block-allocation and
ex-multilevel into ../assets. No page shows context-switch (its page was deleted on 2026-11-29)
or block-allocation (its sidebar was deleted on 2026-11-30); they stay until the lecturer
decides on them.
"""

from vmkit import *


def two_level_map():
    """The 32-bit example of address-split, and the page table it implies cut
    into level-2 tables of one page each, mapped by one level-1 table. Every
    table is drawn present: the figure shows the mapping only."""
    W, H = 560, 356
    left, mid, right = 92, 372, 540              # VPN | VPO, 20 : 12 bits
    top, high = 26, 40
    out = [title(left - 14, top + high / 2, "虚拟地址", anchor="end")]
    out += cell(left, top, mid - left, high, "VPN：20 位", VIRT, size=15, font=FONT)
    out += cell(mid, top, right - mid, high, "VPO：12 位", KERN, size=15, font=FONT)
    for x, name, anchor in ((left, "31", "start"), (mid - 6, "12", "end"),
                            (mid + 6, "11", "start"), (right, "0", "end")):
        out.append(label(x, top - 15, name, SMALL, MUTED, anchor=anchor, font=MONO))
    out.append(label((left + mid) / 2, top + high + 18, "单级页表：2²⁰ 个 PTE，4 MB", NOTE, INK))
    out.append(label((mid + right) / 2, top + high + 18, "页大小 4 KB", NOTE, INK))
    # the level-1 table and the level-2 tables it maps, row i to table i
    tx, tw_, ty, rh = 150, 100, 150, 40
    bx, bw, bh = 330, 140, 32
    out += [title(tx + tw_ / 2, ty - 18, "一级页表"), title(bx + bw / 2, ty - 18, "二级页表")]
    for row, index in enumerate(("0", "1", "2", "…", "1023")):
        y = ty + row * rh
        out += cell(tx, y, tw_, rh, "", KERN)
        out.append(label(tx - 8, y + rh / 2, index, SMALL, MUTED, anchor="end", font=MONO))
        if index == "…":
            out.append(label(bx + bw / 2, y + rh / 2, "⋮", NOTE, MUTED))
            continue
        out += node(bx, y + (rh - bh) / 2, bw, bh, "1024 个 PTE", KERN, size=15, weight="normal")
        out.append(arrow(tx + tw_, y + rh / 2, bx - 3, y + rh / 2, INK))
    save("two-level-map", W, H, out)


def two_level():
    W, H = 546, 372
    out = [title(94, 16, "一级页表"),
           title(286, 16, "二级页表"),
           title(485, 16, "虚拟地址空间")]
    # the level-1 table: five of its 1024 entries
    tx, ty, tw_, rh = 44, 99, 100, 40
    entries = [("0", "有效", KERN), ("1", "有效", KERN), ("2", "无效", FREE),
               ("…", "无效", FREE), ("1023", "有效", KERN)]
    for row, (index, state, style) in enumerate(entries):
        top = ty + row * rh
        out += cell(tx, top, tw_, rh, state, style, font=FONT, rx=0,
                    color=INK if style is KERN else MUTED)
        out.append(label(tx - 8, top + rh / 2, index, 14, MUTED, anchor="end", font=MONO))
    out += tag(94, 52, "CR3", HARD, font=MONO)
    out.append(arrow(94, 66, 94, ty - 3, PURPLE))
    # the level-2 tables: three exist, the rest are never allocated
    bx, bw = 226, 120
    tables = [(46, 56), (114, 56), (296, 56)]
    for top, high in tables:
        out += node(bx, top, bw, high, "1024 个 PTE", KERN, size=15, weight="normal")
    out.append(rect(bx, 186, bw, 94, WHITE, MUTED, rx=6, width=1.4, dash=DASH))
    out.append(label(bx + bw / 2, 224, "1021 张", 15, MUTED))
    out.append(label(bx + bw / 2, 244, "未分配", 15, MUTED))
    for row, (top, high) in zip((0, 1, 4), tables):
        out.append(arrow(tx + tw_, ty + row * rh + rh / 2, bx - 3, top + high / 2, INK))
    # the virtual address space each level-2 table covers
    sx, sw = 430, 110
    strip, tops = vstrip(sx, 40, sw, [
        (68, "代码与数据", VIRT, "1024 页"), (68, "代码与数据", VIRT, "1024 页"),
        (114, "未使用", FREE), (60, "未使用", FREE), (8, "", VIRT)], size=15)
    out += strip
    for (top, high), part in zip(tables, (0, 1, 3)):
        low, bottom = tops[part], tops[part + 2] if part == 3 else tops[part + 1]
        out.append(line(bx + bw, top + high / 2, sx, (low + bottom) / 2, MUTED, 1.4, dash=DASH))
    out.append(label(sx - 8, tops[4] + 4, "栈 1 页", 14, BLUE, anchor="end"))
    out.append(label((bx + bw + sx) / 2, 99, "各覆盖", 14, MUTED))
    out.append(label((bx + bw + sx) / 2, 117, "4 MB", 14, MUTED))
    save("two-level", W, H, out)


# The walk of the two-level table: virtual address 0x00403004.
WALK_VA = 0x00403004
WALK_L1 = [("0", "0x00A3F"), ("1", "0x00A40"), ("2", "–"), ("…", "…"), ("1023", "0x00A41")]
WALK_L2 = [("0", "0x01C33"), ("1", "0x00B07"), ("2", "–"), ("3", "0x00A51"), ("…", "…")]
WALK_PPN = 0x00A51


def walk2():
    """One figure of the whole walk: the address split, the level-1 entry,
    the PTE's address, the PTE and the physical address. The level-2 table is
    a physical page, so the PTE's address is the page the level-1 entry gives
    with VPN2 x 4 as the offset."""
    W, H = 923, 332
    left = 68                                       # centres the drawing on the canvas
    vpn1, vpn2, vpo = WALK_VA >> 22, WALK_VA >> 12 & 0x3FF, WALK_VA & 0xFFF
    table_page = int(WALK_L1[vpn1][1], 16)         # the page that holds the level-2 table
    pte_offset = vpn2 * 4                           # 4-byte PTEs
    bar_y, bar_h = 24, 34
    f1, f2, f3, f4 = 180, 430, 680, 980           # field boundaries of the virtual and physical address
    widths = [46, 114]
    rh = 22
    t1, tab_y = 225, 94                             # level-1 table: left edge, top of its header
    entry1_y = tab_y + rh * (vpn1 + 1) + rh / 2
    # the PTE's address: under VPN2, level with the level-1 table's header, 20 : 12 bits
    p1, p2, p3 = 430, 586, 680
    pte_y = tab_y
    t2, tab2_y = 490, pte_y + bar_h + 18            # level-2 table
    entry3_y = tab2_y + rh * (vpn2 + 1) + rh / 2
    pa_y = tab2_y + rh * (len(WALK_L2) + 1) + 16

    def virtual():
        out = [title(f1 - 12, bar_y + 9, "虚拟地址", anchor="end"),
               label(f1 - 12, bar_y + 28, f"0x{WALK_VA:08X}", 15, INK, anchor="end", font=MONO)]
        out += cell(f1, bar_y, f2 - f1, bar_h, f"VPN1 = {vpn1}", VIRT, rx=0)
        out += cell(f2, bar_y, f3 - f2, bar_h, f"VPN2 = {vpn2}", VIRT, rx=0)
        out += cell(f3, bar_y, f4 - f3, bar_h, f"VPO = 0x{vpo:03X}", KERN, rx=0)
        for x, name, anchor in ((f1 + 2, "31", "start"), (f2 + 4, "21", "start"),
                                (f3 + 4, "11", "start"), (f4 - 2, "0", "end")):
            out.append(label(x, bar_y - 12, name, 14, MUTED, anchor=anchor, font=MONO))
        return out

    def table(left, top, rows, chosen):
        shapes, _ = grid(left, top, widths, [list(r) for r in rows], rh=rh,
                         header=["下标", "PPN"], styles={(chosen, 0): VIRT, (chosen, 1): PHYS},
                         size=15)
        return shapes

    pte_address = [title(p1, pte_y - 16, "PTE 的物理地址", anchor="start")]
    pte_address += cell(p1, pte_y, p2 - p1, bar_h, f"PPN = 0x{table_page:05X}", PHYS, rx=0)
    pte_address += cell(p2, pte_y, p3 - p2, bar_h, f"0x{pte_offset:03X}", VIRT, rx=0)
    pte_address.append(label(p3 + 12, pte_y + bar_h / 2,
                             f"= 0x{table_page << 12 | pte_offset:08X}", 15, INK,
                             anchor="start", font=MONO))

    level1 = [title(t1 + widths[0] + 14, tab_y - 16, "一级页表", anchor="start")]
    level1 += tag(118, tab_y + rh / 2, "CR3", HARD, font=MONO)
    level1.append(arrow(144, tab_y + rh / 2, t1 - 3, tab_y + rh / 2, PURPLE))
    level2 = [title(t2 + sum(widths) + 12, tab2_y + 13, "二级页表", anchor="start"),
              label(t2 + sum(widths) + 12, tab2_y + 37, f"物理页 0x{table_page:05X}", 15, INK,
                    anchor="start")]
    index1 = [arrow(t1 + widths[0] / 2, bar_y + bar_h, t1 + widths[0] / 2, tab_y - 3, BLUE)]
    # the level-1 entry gives the page of the level-2 table, the high part
    high = [arrow(t1 + sum(widths) + 2, entry1_y, p1 - 3, pte_y + bar_h - 8, INK)]
    # VPN2 x 4 is the offset in that page; the address selects entry 3
    vpn2_x = (p2 + p3) / 2
    low = [arrow(vpn2_x, bar_y + bar_h, vpn2_x, pte_y - 3, BLUE),
           label(vpn2_x + 12, (bar_y + bar_h + pte_y) / 2, "× 4", NOTE, INK, anchor="start")]
    down = p1 + 18
    low.append(elbow([(down, pte_y + bar_h), (down, entry3_y), (t2 - 3, entry3_y)], INK))
    physical = [title(f1 - 12, pa_y + 9, "物理地址", anchor="end"),
                label(f1 - 12, pa_y + 28, f"0x{WALK_PPN << 12 | vpo:08X}", 15, INK,
                      anchor="end", font=MONO)]
    physical += cell(f1, pa_y, f3 - f1, bar_h, f"PPN = 0x{WALK_PPN:05X}", PHYS, rx=0)
    physical += cell(f3, pa_y, f4 - f3, bar_h, f"PPO = 0x{vpo:03X}", KERN, rx=0)
    turn = t2 + sum(widths) + 14
    physical.append(elbow([(t2 + sum(widths) + 2, entry3_y), (turn, entry3_y),
                           (turn, pa_y - 3)], ORANGE))
    keep_x = 860
    physical.append(arrow(keep_x, bar_y + bar_h, keep_x, pa_y - 3, MUTED))
    physical.append(label(keep_x + 12, (bar_y + bar_h + pa_y) / 2, "不变", NOTE, MUTED,
                          anchor="start"))

    out = (virtual() + level1 + table(t1, tab_y, WALK_L1, vpn1) + index1 + high + pte_address
           + low + table(t2, tab2_y, WALK_L2, vpn2) + level2 + physical)
    save("walk2", W, H, out, left=left)


def level_walk(name, levels, last, offset):
    """The walk of a 48-bit virtual address that ends at the given level: four
    levels map a 4 KB page, three a 2 MB page. The fields keep their places in
    both figures, so the offset of the 2 MB page takes the columns of VPN4 and
    the VPO, and the two figures compare column by column. last labels the
    entry that gives the page, offset the offset field of the virtual address."""
    W, H = 935, 272
    bar_y, bar_h = 26, 36
    x0, fw = 85, 170
    right = x0 + 4 * fw + 160                       # the right end of both addresses
    tab_y, rh, tab_w = 98, 22, 100
    chosen = (1, 2, 0, 3)                           # the entry each index selects
    pa_y = 226
    out = [title(x0 - 12, bar_y + bar_h / 2, "虚拟地址", anchor="end")]
    for level in range(levels):
        left = x0 + level * fw
        out += cell(left, bar_y, fw, bar_h, f"VPN{level + 1}", VIRT, rx=0)
        out.append(label(left + 3, bar_y - 12, str(47 - 9 * level), 14, MUTED, anchor="start",
                         font=MONO))
    vpo_x = x0 + levels * fw
    vpo_w = right - vpo_x
    out += cell(vpo_x, bar_y, vpo_w, bar_h, offset, KERN, rx=0)
    out.append(label(vpo_x + 3, bar_y - 12, str(47 - 9 * levels), 14, MUTED, anchor="start",
                     font=MONO))
    out.append(label(vpo_x + vpo_w - 2, bar_y - 12, "0", 14, MUTED, anchor="end", font=MONO))
    for level in range(levels):
        left = x0 + level * fw + (fw - tab_w) / 2
        for row in range(4):
            hit = row == chosen[level]
            out += cell(left, tab_y + row * rh, tab_w, rh,
                        last if hit and level == levels - 1 else "", PHYS if hit else KERN,
                        size=14, rx=0, width=1.2)
        out.append(label(left + tab_w / 2, tab_y + 4 * rh + 16, f"第 {level + 1} 级页表", 15))
        out.append(arrow(left + tab_w / 2, bar_y + bar_h, left + tab_w / 2, tab_y - 3, BLUE))
        row_y = tab_y + chosen[level] * rh + rh / 2
        if level < levels - 1:
            out.append(arrow(left + tab_w + 2, row_y, left + fw - 3, tab_y + 6, INK))
        else:
            out.append(elbow([(left + tab_w + 2, row_y), (left + tab_w + 18, row_y),
                              (left + tab_w + 18, pa_y - 3)], ORANGE))
    first = x0 + (fw - tab_w) / 2
    out += tag(first - 62, tab_y + 6, "CR3", HARD, font=MONO)
    out.append(arrow(first - 36, tab_y + 6, first - 3, tab_y + 6, PURPLE))
    # the physical address: the PPN ends where the offset starts
    ppn_x = vpo_x - 300
    out.append(title(ppn_x - 12, pa_y + bar_h / 2, "物理地址", anchor="end"))
    out += cell(ppn_x, pa_y, 300, bar_h, "PPN", PHYS, rx=0)
    out += cell(vpo_x, pa_y, vpo_w, bar_h, "PPO", KERN, rx=0)
    out.append(arrow(vpo_x + vpo_w / 2, bar_y + bar_h, vpo_x + vpo_w / 2, pa_y - 3, MUTED))
    save(name, W, H, out)


def four_level():
    level_walk("four-level", 4, "PTE", "VPO")


def huge_page():
    """A 2 MB page: the entry of the third level has PS = 1 and gives the page,
    and the low 21 bits are the offset (Intel SDM, Vol. 3A, Section 5.5.4)."""
    level_walk("huge-page", 3, "PS = 1", "VPO：21 位")


def four_level_tree():
    W, H = 640, 344
    centres = [60, 190, 320, 450, 584]
    high, low = 110, 270                            # the two chains
    nw, nh = 84, 40
    out = []
    for level, cx in enumerate(centres[:4]):
        out.append(title(cx, 16, f"第 {level + 1} 级"))
    out.append(title(centres[4], 16, "数据页"))

    def table(cx, cy):
        return node(cx - nw / 2, cy - nh / 2, nw, nh, "页表", KERN, size=15, weight="normal")

    out += table(centres[0], (high + low) / 2)
    root_right = centres[0] + nw / 2
    for cy, shift in ((high, -8), (low, 8)):
        out.append(arrow(root_right, (high + low) / 2 + shift, centres[1] - nw / 2 - 3, cy, INK))
        for cx in centres[1:4]:
            out += table(cx, cy)
        for cx in centres[1:3]:
            out.append(arrow(cx + nw / 2, cy, cx + 130 - nw / 2 - 3, cy, INK))
    dw, dh = 96, 32
    dx = centres[4] - dw / 2
    leaf = centres[3] + nw / 2
    for name, cy, start in (("VP 0", high - 20, high - 6), ("VP 1", high + 20, high + 6),
                            ("VP 2³⁶−1", low, low)):
        out += cell(dx, cy - dh / 2, dw, dh, name, PHYS, size=14)
        out.append(arrow(leaf, start, dx - 3, cy, ORANGE))
    for cx, count in zip(centres, ("1 张", "2 张", "2 张", "2 张", "3 页")):
        out.append(label(cx, 322, count, TITLE, INK, weight="bold"))
    out.append(line(20, 300, 620, 300, LINE, 1.2))
    save("four-level-tree", W, H, out)


def walk_cost():
    W, H = 900, 116
    bw, gap, x0, top, bh = 140, 36, 28, 12, 52
    out = []
    for index in range(5):
        left = x0 + index * (bw + gap)
        name = f"读第 {index + 1} 级页表" if index < 4 else "读数据"
        out += node(left, top, bw, bh, name, KERN if index < 4 else PHYS, weight="normal")
        if index < 4:
            out.append(arrow(left + bw, top + bh / 2, left + bw + gap - 3, top + bh / 2, INK))
    out += brace(x0, x0 + 4 * bw + 3 * gap, top + bh + 12, MUTED, "地址翻译")
    save("walk-cost", W, H, out)


def tlb():
    W, H = 1000, 300
    out = [title(890, 14, "内存")]

    def row(top, hit):
        mid = top + 65
        shapes = tag(72, top + 46, "TLB hit" if hit else "TLB miss", SECOND if hit else BAD)
        shapes.append(label(72, top + 80, "访存 1 次" if hit else "访存 5 次", NOTE, INK))
        shapes += node(150, top + 35, 100, 60, "处理器", PLAIN)
        shapes.append(rect(400, top + 8, 210, 114, FILL_PURPLE, PURPLE, rx=6, width=1.6))
        shapes.append(title(438, mid, "MMU"))
        shapes.append(rect(478, top + 30, 120, 70, WHITE, PURPLE, rx=4, width=1.6))
        shapes.append(title(538, mid, "TLB"))
        shapes += flow(250, mid, 398, "虚拟地址", BLUE)
        shapes += cell(815, top + 8, 150, 50, "页表", KERN, font=FONT, rx=4)
        shapes += cell(815, top + 72, 150, 50, "数据", PHYS, font=FONT, rx=4)
        shapes += flow(610, top + 97, 813, "物理地址", ORANGE)
        if not hit:
            shapes.append(arrow(610, top + 33, 813, top + 33, INK, both=True))
            shapes.append(label(712, top + 18, "读 4 次", NOTE, INK))
        return shapes

    out += row(30, True)
    out.append(line(16, 164, 984, 164, LINE, 1.2, dash=DASH))
    out += row(170, False)
    save("tlb", W, H, out)


def full_path():
    W, H = 1040, 290
    mid, low = 104, 218
    out = node(20, mid - 30, 110, 60, "处理器", PLAIN)
    # the MMU: the TLB and the page walk
    out.append(rect(290, 44, 160, 232, FILL_PURPLE, PURPLE, rx=6, width=1.6))
    out.append(title(370, 59, "MMU"))
    out += cell(310, mid - 30, 120, 60, "TLB", (WHITE, PURPLE), font=FONT, weight="bold", rx=4,
                width=1.6)
    out += cell(310, low - 28, 120, 56, "逐级读页表", (WHITE, PURPLE), font=FONT, rx=4,
                width=1.6)
    out += flow(130, mid, 308, "虚拟地址", BLUE)
    out.append(arrow(345, mid + 30, 345, low - 31, RED))
    out.append(label(339, (mid + low) / 2 + 1, "miss", 14, RED, anchor="end"))
    out.append(arrow(395, low - 28, 395, mid + 33, INK))
    out.append(label(401, (mid + low) / 2 + 1, "PTE", 14, INK, anchor="start", font=MONO))
    # the cache and the memory use physical addresses
    out += node(620, mid - 30, 120, 60, "缓存", PHYS)
    out += flow(430, mid, 618, "物理地址", ORANGE)
    out.append(label(524, mid + 16, "TLB hit", 14, GREEN))
    out.append(elbow([(430, low), (680, low), (680, mid + 33)], INK))
    out.append(label(555, low - 14, "PTE 的物理地址", NOTE, INK))
    out.append(rect(876, mid - 60, 150, 120, WHITE, LINE, rx=8, width=1.6))
    out.append(label(951, mid - 43, "内存", TITLE, MUTED, "bold"))
    out += cell(886, mid - 26, 62, 60, "页表", KERN, font=FONT, rx=4)
    out += cell(954, mid - 26, 62, 60, "数据", PHYS, font=FONT, rx=4)
    out += flow(740, mid, 874, "缓存 miss", RED)
    out.append(elbow([(680, mid - 30), (680, 26), (75, 26), (75, mid - 33)], ORANGE))
    out.append(label(378, 13, "数据", NOTE, ORANGE))
    save("full-path", W, H, out)


def pipt():
    """A physically indexed, physically tagged L2 cache, laid out as vipt so the
    two pages compare at a glance. The set index and the block offset take 16
    bits, more than the 12-bit page offset, so the 4 high bits of the set index
    lie in the PPN: the set index leaves from the physical address, after the
    TLB. The numbers are those of the slide: 4 KB pages, 1024 sets of 16 lines,
    64-byte blocks, a 40-bit PPN."""
    W, H = 1040, 324
    fx, fh = 96, 40                            # where the address fields start, their height
    tag_w, high_w, low_w, off_w = 230, 40, 90, 82   # tag, set index (4 bits in the PPN, 6 not), block offset
    vpn_w = tag_w + high_w                     # the VPN ends where the PPN ends
    pa_y, va_y = 70, 248
    out = []
    out.append(title(4, pa_y + fh / 2, "物理地址", anchor="start"))
    out.append(title(4, va_y + fh / 2, "虚拟地址", anchor="start"))
    # the physical address: the high bits of the set index are filled as the PPN
    index_x0 = fx + tag_w
    out += cell(fx, pa_y, tag_w, fh, "标记", PHYS, size=NOTE, width=1.4)
    out.append(rect(index_x0, pa_y, high_w, fh, PHYS[0], "none", rx=0, width=0))
    out.append(rect(index_x0 + high_w, pa_y, low_w, fh, KERN[0], "none", rx=0, width=0))
    out.append(rect(index_x0, pa_y, high_w + low_w, fh, "none", KERN[1], rx=0, width=1.4))
    out.append(label(index_x0 + high_w + low_w / 2, pa_y + fh / 2, "组索引", NOTE, INK, font=MONO))
    off_x0 = index_x0 + high_w + low_w
    out += cell(off_x0, pa_y, off_w, fh, "块偏移", KERN, size=NOTE, width=1.4)
    for x0, x1, bits in ((fx, index_x0, "36 位"), (index_x0, off_x0, "10 位"),
                         (off_x0, off_x0 + off_w, "6 位")):
        out.append(label((x0 + x1) / 2, pa_y - 12, bits, SMALL, MUTED))
    shapes, va = fields(fx, va_y, [(vpn_w, "VPN", VIRT), (low_w + off_w, "页偏移", KERN)],
                        h=fh, size=NOTE)
    out += shapes
    for (left, right), bits in zip(zip(va, va[1:]), ("36 位", "12 位")):
        out.append(label((left + right) / 2, va_y + fh + 14, bits, SMALL, MUTED))
    tlb_x, tlb_w, tlb_y, tlb_h = fx + vpn_w / 2 - 60, 120, 140, 50
    out += cell(tlb_x, tlb_y, tlb_w, tlb_h, "TLB", (FILL_PURPLE, PURPLE), font=FONT,
                weight="bold", rx=4, width=1.6)
    out.append(arrow(fx + vpn_w / 2, va_y - 2, fx + vpn_w / 2, tlb_y + tlb_h + 3, BLUE))
    out.append(arrow(fx + vpn_w / 2, tlb_y - 2, fx + vpn_w / 2, pa_y + fh + 3, ORANGE))
    keep_x = va[1] + 12                        # the page offset goes up unchanged
    out.append(arrow(keep_x, va_y - 2, keep_x, pa_y + fh + 3, MUTED))
    out.append(label(keep_x - 8, (pa_y + fh + va_y) / 2, "不变", NOTE, MUTED, anchor="end"))
    # the L2 cache: a few sets drawn, the one the set index picks is hot
    cx, cy, cw, ch = 610, 120, 426, 196
    out.append(rect(cx, cy, cw, ch, FILL_ORANGE, ORANGE, rx=8, width=1.6))
    out.append(title(cx + 16, cy + 20, "L2 缓存", anchor="start"))
    out.append(label(cx + cw - 16, cy + 20, "共 1024 组，每组 16 行", NOTE, INK, anchor="end"))
    lw, lh = 22, 26
    gx = cx + (cw - 16 * lw) / 2
    rows_y = [cy + 50, cy + 50 + lh + 10, cy + 50 + 2 * (lh + 10)]
    picked = 0
    for index, y in enumerate(rows_y):
        hot_row = index == picked
        for way in range(16):
            out += cell(gx + way * lw, y, lw, lh, "", hot(FREE) if hot_row else FREE,
                        width=HOT if hot_row else 1.4)
            if hot_row:
                out.append(circle(gx + way * lw + lw / 2, y + lh / 2, 4, INK, INK))
    out.append(label(cx + cw / 2, rows_y[-1] + lh + 20, "…", NOTE, MUTED))
    pick_y = rows_y[picked] + lh / 2
    # the set index of the physical address selects a set once the TLB has translated
    index_x = index_x0 + high_w + low_w / 2    # under the name of the field
    out.append(elbow([(index_x, pa_y + fh), (index_x, pick_y), (gx - 4, pick_y)], INK,
                     dash=DASH))
    out.append(label((index_x + gx) / 2, pick_y - 14, "组索引：选出一组", NOTE, INK))
    # the tag check: the tag of the physical address against the 16 tags of that set
    kx, ky, kw, kh = cx + cw / 2 - 80, 14, 160, 44
    out += cell(kx, ky, kw, kh, "标记比较", PLAIN, font=FONT, weight="bold", rx=6, width=1.6)
    out.append(arrow(cx + cw / 2, rows_y[picked] - 2, cx + cw / 2, ky + kh + 3, INK))
    out.append(label(cx + cw / 2 + 10, cy - 12, "16 行的标记", NOTE, INK, anchor="start"))
    out.append(elbow([(fx + vpn_w / 2 + 40, pa_y), (fx + vpn_w / 2 + 40, ky + kh / 2),
                      (kx - 3, ky + kh / 2)], ORANGE))
    out.append(label((fx + vpn_w / 2 + 40 + kx) / 2, ky + kh / 2 - 13, "标记", NOTE, ORANGE))
    save("pipt", W, H, out)


def vipt():
    """A virtually indexed, physically tagged L1 cache. The set index and the
    block offset lie in the page offset, so the cache picks a set while the
    TLB translates the VPN, and the PPN is compared with the tags of that set.
    The numbers are those of the slide: 4 KB pages, 64 sets of 12 lines, 64-byte
    blocks, a 40-bit PPN."""
    W, H = 1040, 350
    fx, fh = 96, 40                            # where the address fields start, their height
    vpn_w, idx_w, off_w = 250, 82, 82
    pa_y, va_y = 70, 248
    out = []
    # the physical address on top, the virtual address below, the TLB between them
    out.append(title(4, pa_y + fh / 2, "物理地址", anchor="start"))
    out.append(title(4, va_y + fh / 2, "虚拟地址", anchor="start"))
    shapes, pa = fields(fx, pa_y, [(vpn_w, "PPN = 标记", PHYS), (idx_w, "组索引", KERN),
                                   (off_w, "块偏移", KERN)], h=fh, size=NOTE)
    out += shapes
    shapes, va = fields(fx, va_y, [(vpn_w, "VPN", VIRT), (idx_w, "组索引", KERN),
                                   (off_w, "块偏移", KERN)], h=fh, size=NOTE)
    out += shapes
    for (left, right), bits in zip(zip(pa, pa[1:]), ("40 位", "6 位", "6 位")):
        out.append(label((left + right) / 2, pa_y - 12, bits, SMALL, MUTED))
    for (left, right), bits in zip(zip(va, va[1:]), ("36 位", "6 位", "6 位")):
        out.append(label((left + right) / 2, va_y + fh + 14, bits, SMALL, MUTED))
    out += brace(va[1], va[3], va_y + fh + 26, MUTED, "页偏移 12 位", size=SMALL)
    tlb_x, tlb_w, tlb_y, tlb_h = fx + vpn_w / 2 - 60, 120, 140, 50
    out += cell(tlb_x, tlb_y, tlb_w, tlb_h, "TLB", (FILL_PURPLE, PURPLE), font=FONT,
                weight="bold", rx=4, width=1.6)
    out.append(arrow(fx + vpn_w / 2, va_y - 2, fx + vpn_w / 2, tlb_y + tlb_h + 3, BLUE))
    out.append(arrow(fx + vpn_w / 2, tlb_y - 2, fx + vpn_w / 2, pa_y + fh + 3, ORANGE))
    keep_x = va[1] + 24                        # the page offset goes up unchanged
    out.append(arrow(keep_x, va_y - 2, keep_x, pa_y + fh + 3, MUTED))
    out.append(label(keep_x - 8, (pa_y + fh + va_y) / 2, "不变", NOTE, MUTED, anchor="end"))
    # the L1 cache: a few sets drawn, the one the set index picks is hot
    cx, cy, cw, ch = 610, 120, 426, 196
    out.append(rect(cx, cy, cw, ch, FILL_ORANGE, ORANGE, rx=8, width=1.6))
    out.append(title(cx + 16, cy + 20, "L1 数据缓存", anchor="start"))
    out.append(label(cx + cw - 16, cy + 20, "共 64 组，每组 12 行", NOTE, INK, anchor="end"))
    lw, lh = 30, 26
    gx = cx + (cw - 12 * lw) / 2
    rows_y = [cy + 50, cy + 50 + lh + 10, cy + 50 + 2 * (lh + 10)]
    picked = 0
    for index, y in enumerate(rows_y):
        hot_row = index == picked
        for way in range(12):
            out += cell(gx + way * lw, y, lw, lh, "", hot(FREE) if hot_row else FREE,
                        width=HOT if hot_row else 1.4)
            if hot_row:
                out.append(circle(gx + way * lw + lw / 2, y + lh / 2, 4, INK, INK))
    out.append(label(cx + cw / 2, rows_y[-1] + lh + 20, "…", NOTE, MUTED))
    pick_y = rows_y[picked] + lh / 2
    # the set index selects a set while the TLB translates
    index_x = va[2] - 20
    out.append(elbow([(index_x, va_y), (index_x, pick_y), (gx - 4, pick_y)], INK, dash=DASH))
    out.append(label((index_x + gx) / 2, pick_y - 14, "组索引：选出一组", NOTE, INK))
    # the tag check: the PPN against the 12 tags of that set
    kx, ky, kw, kh = cx + cw / 2 - 80, 14, 160, 44
    out += cell(kx, ky, kw, kh, "标记比较", PLAIN, font=FONT, weight="bold", rx=6, width=1.6)
    out.append(arrow(cx + cw / 2, rows_y[picked] - 2, cx + cw / 2, ky + kh + 3, INK))
    out.append(label(cx + cw / 2 + 10, cy - 12, "12 行的标记", NOTE, INK, anchor="start"))
    out.append(elbow([(fx + vpn_w / 2 + 40, pa_y), (fx + vpn_w / 2 + 40, ky + kh / 2),
                      (kx - 3, ky + kh / 2)], ORANGE))
    out.append(label((fx + vpn_w / 2 + 40 + kx) / 2, ky + kh / 2 - 13, "PPN", NOTE, ORANGE, font=MONO))
    save("vipt", W, H, out)


def block_allocation():
    """One way of handing out a resource in three places: a request of unknown
    length is cut into blocks, the blocks lie apart in the resource, and a
    record says where each block went. Rows: memory (pages, the page table),
    the network (packets on a link, the packet header), a file system (disk
    blocks, the block numbers of a file). Columns: the request, its blocks in
    the resource, the record. The request and its blocks are orange, what
    belongs to other requests and the unused end of a last block grey, free
    room white, the records grey."""
    W, H = 1000, 254
    row_x, req_x, res_x, rec_x = 8, 96, 328, 830      # column starts
    bh, pitch, top = 34, 74, 36                          # block height, row pitch, first row
    req_w, res_w, rec_w = 48, 44, 40                     # one block in each column
    frag_used = {0: 0.5, 2: 0.6}                         # row -> used part of its last block
    out = [title(req_x + 2 * req_w, 14, "请求"),
           title(res_x + 9 * res_w / 2, 14, "资源中的块"),
           title((772 + rec_x + 4 * rec_w) / 2, 14, "记录")]

    def block(x, y, w, name, used=1.0):
        """A block of the request: orange, and grey beyond the part in use."""
        shapes = [rect(x, y, w, bh, PHYS[0], "none", rx=0, width=0)]
        if used < 1:
            shapes.append(rect(x + w * used, y, w * (1 - used), bh, USED[0], "none", rx=0,
                               width=0))
        shapes.append(rect(x, y, w, bh, "none", PHYS[1], rx=0, width=1.4))
        shapes.append(label(x + w * used / 2, y + bh / 2, name, 16, INK, font=MONO))
        return shapes

    def request(row, y):
        """The request cut into four equal blocks, the last one partly used."""
        shapes = []
        for index in range(4):
            used = frag_used[row] if index == 3 else 1.0
            shapes += block(req_x + index * req_w, y, req_w, str(index), used)
        start = req_x + 3 * req_w + req_w * frag_used[row]
        shapes += brace(start + 2, req_x + 4 * req_w - 2, y + bh + 3, MUTED, "内部碎片",
                        size=SMALL, depth=7)
        return shapes

    def resource(row, y, holds):
        """Nine blocks of the resource. holds maps a position to the request's
        block in it, "used" marks another request's block, the rest is free."""
        shapes, mine = [], []
        for position in range(9):
            x = res_x + position * res_w
            held = holds.get(position)
            if held in (None, "used"):
                shapes += cell(x, y, res_w, bh, "", USED if held else FREE)
            else:
                used = frag_used[row] if held == 3 else 1.0
                mine += block(x, y, res_w, str(held), used)      # drawn last, edges on top
            shapes.append(label(x + res_w / 2, y + bh + 14, str(position), SMALL, MUTED,
                                font=MONO))
        return shapes + mine

    def record(y, name, numbers):
        """The record of one request: entry i names the block that holds block i."""
        shapes = [label(rec_x - 12, y + bh / 2, name, NOTE, INK, "bold", anchor="end")]
        for index, number in enumerate(numbers):
            x = rec_x + index * rec_w
            shapes += cell(x, y, rec_w, bh, str(number), KERN)
            shapes.append(label(x + rec_w / 2, y + bh + 14, str(index), SMALL, MUTED,
                                font=MONO))
        return shapes

    # memory: four pages of a process in pages 6, 1, 8, 3 of physical memory
    y = top
    out.append(title(row_x, y + bh / 2, "内存", anchor="start"))
    out += request(0, y)
    pages = {0: 6, 1: 1, 2: 8, 3: 3}
    holds = {page: block for block, page in pages.items()}
    holds.update({0: "used", 4: "used", 5: "used"})
    out += resource(0, y, holds)
    out += record(y, "页表", [pages[block] for block in range(4)])

    # the network: the data in three packets, the last one shorter, sent over
    # one link between the packets of other senders; every packet has a header
    y = top + pitch
    out.append(title(row_x, y + bh / 2, "网络", anchor="start"))
    parts, head = (76, 76, 40), 12
    x = req_x
    for index, width in enumerate(parts):
        out += block(x, y, width, str(index))
        x += width
    link = [("packet", 0), ("other", 48), ("packet", 1), ("other", 36), ("other", 52),
            ("packet", 2)]
    x, gap = res_x, 6                                  # packets follow one another on the link
    for kind, what in link:
        if kind == "packet":
            out += cell(x, y, head, bh, "", KERN)
            out += block(x + head, y, parts[what], str(what))
            x += head + parts[what] + gap
        else:
            out += cell(x, y, what, bh, "", USED)
            x += what + gap
    out.append(label(rec_x - 12, y + bh / 2, "分组头", NOTE, INK, "bold", anchor="end"))
    out += cell(rec_x, y, 2 * rec_w, bh, "地址", KERN, size=NOTE, font=FONT)
    out += cell(rec_x + 2 * rec_w, y, 2 * rec_w, bh, "序号", KERN, size=NOTE, font=FONT)

    # a file system: four blocks of a file in disk blocks 4, 7, 2, 0
    y = top + 2 * pitch
    out.append(title(row_x, y + bh / 2, "文件系统", anchor="start"))
    out += request(2, y)
    blocks = {0: 4, 1: 7, 2: 2, 3: 0}
    holds = {disk: block for block, disk in blocks.items()}
    holds.update({1: "used", 5: "used", 6: "used"})
    out += resource(2, y, holds)
    out += record(y, "块号", [blocks[block] for block in range(4)])
    save("block-allocation", W, H, out)


def ex_multilevel():
    W, H = 1000, 92
    top, bh, bw = 12, 50, 110
    lefts = (20, 180, 340)
    out = []
    for level, left in enumerate(lefts):
        out += node(left, top, bw, bh, f"第 {level + 1} 级", KERN, sub="1 张", weight="normal")
        if level:
            out.append(arrow(lefts[level - 1] + bw, top + bh / 2, left - 3, top + bh / 2, INK))
    gx, sw, sg = 520, 30, 5
    out.append(arrow(lefts[2] + bw, top + bh / 2, gx - 3, top + bh / 2, INK))
    out.append(label((lefts[2] + bw + gx) / 2, top + bh / 2 - 13, "8 项", 14, MUTED))
    for index in range(8):
        out += cell(gx + index * (sw + sg), top, sw, bh, "", KERN, rx=4)
    right = gx + 8 * sw + 7 * sg
    out.append(label((gx + right) / 2, top + bh + 18, "8 张第 4 级页表", NOTE, INK))
    out.append(arrow(right, top + bh / 2, right + 50, top + bh / 2, ORANGE))
    out += cell(right + 52, top, 110, bh, "4096 页", PHYS, font=FONT, rx=4)
    save("ex-multilevel", W, H, out)


# The process switch (moved here from virtual memory management, now part 2, on 2026-11-29 with its pages,
# which now follow tlb). The example is the two processes of vm1 and vm2, A
# and B (2026-11-30, the programs of the new opening): the global variables
# val1 and val2 lie at 0x404020, 1 in A and 2 in B. That page is PP 8 in A and PP 9 in
# B, the stack PP 5 and PP 6 (numbers chosen for the figures). The code page
# is left out.
# A TLB entry is drawn as a pair of cells: the virtual page in the colour of
# the process whose page table it came from, the PPN in orange.
SWITCH_PAGES = (("栈", "5", "6"), ("数据", "8", "9"))   # page, process A, process B
SWITCH_NAMES = ("进程 A", "进程 B")


def tlb_box(x, y, w, h):
    """The TLB as a container: purple, as the TLB and the MMU of tlb."""
    return [rect(x, y, w, h, FILL_PURPLE, PURPLE, rx=8, width=1.6)]


def entry(x, y, name, ppn, style, nw=72, pw=52, high=34, strong=False):
    """One translation: the virtual page and its PPN. strong draws it hot()."""
    edge = HOT if strong else 1.4
    weight = "bold" if strong else "normal"
    return (cell(x, y, nw, high, name, hot(style) if strong else style, size=15, font=FONT,
                 width=edge, weight=weight)
            + cell(x + nw, y, pw, high, ppn, hot(PHYS) if strong else PHYS, size=16,
                   width=edge, weight=weight))


def context_switch():
    """Process A and process B take turns on one CPU. A run is a bar in the
    row of its process, a dashed line marks each context switch, and the CR3
    row says whose page table CR3 holds the address of during each run."""
    W, H = 900, 164
    x0, seg = 112, 190                      # x of the first run, length of one run
    runs = (0, 1, 0, 1)                     # A, B, A, B
    names = SWITCH_NAMES
    rows = (44, 80)                         # centre y of the rows of A and B
    bar_h, cr3_y, cr3_h, axis_y = 28, 102, 32, 152
    lx = 50                                 # centre of the row names
    out = tag(lx, rows[0], names[0], VIRT) + tag(lx, rows[1], names[1], SECOND)
    out += tag(lx, cr3_y + cr3_h / 2, "CR3", HARD, font=MONO)
    out.append(label(lx, axis_y, "时间", NOTE, MUTED))
    for index, who in enumerate(runs):
        left = x0 + index * seg
        out += cell(left, rows[who] - bar_h / 2, seg, bar_h, "运行", (VIRT, SECOND)[who],
                    size=15, font=FONT)
        out += cell(left, cr3_y, seg, cr3_h, f"{names[who]} 页表的地址", HARD, size=15,
                    font=FONT)
    for index in range(1, len(runs)):
        x = x0 + index * seg
        out.append(line(x, 22, x, cr3_y + cr3_h + 6, INK, 1.6, dash=DASH))
        out.append(label(x, 12, "上下文切换", NOTE, INK))
    out.append(arrow(x0, axis_y, x0 + len(runs) * seg + 16, axis_y, MUTED))
    save("context-switch", W, H, out, left=3)


def switch_tlb():
    """After the switch to process B: the TLB still holds the entry process A
    left for the page of val1 (PP 8), and CR3 holds the address of B's page
    table, where that page is PP 9. B's read uses the old entry.
    The TLB and the page table are two containers of one width, the entry at
    the same x in both."""
    W, H = 820, 158
    nw, pw, high = 72, 52, 36
    bx, bw = 200, 290                       # the two containers
    tx = 340                                # left of the entry, in the TLB and in the page table
    tlb_y, pt_y = 30, 112                   # top of the TLB entry and of the page-table entry
    mx, mw = 680, 130                       # the column of physical pages
    out = tlb_box(bx, 10, bw, 86)
    out.append(title(bx + 18, tlb_y + high / 2, "TLB", anchor="start"))
    out.append(label(tx + nw + pw / 2, 20, "PPN", SMALL, MUTED, font=MONO))
    out += entry(tx, tlb_y, "数据", "8", VIRT, nw, pw, high)
    out.append(label(tx + (nw + pw) / 2, tlb_y + high + 15, "进程 A 留下的条目", SMALL, BLUE))
    out.append(rect(bx, pt_y - 6, bw, high + 12, FILL_GREY, MUTED, rx=8, width=1.6))
    out.append(title(bx + 18, pt_y + high / 2, "进程 B 的页表", anchor="start"))
    out += entry(tx, pt_y, "数据", "9", SECOND, nw, pw, high)
    # B reads val2, and CR3 holds the address of B's page table
    out += tag(50, tlb_y + high / 2, "进程 B", SECOND)
    out.append(arrow(90, tlb_y + high / 2, bx - 2, tlb_y + high / 2, GREEN))
    out += label_line(112, tlb_y + high / 2 - 14 + NOTE * 0.36,
                      [("读 ", FONT, GREEN, "normal"), ("val2", MONO, GREEN, "normal")], NOTE)
    out += tag(134, pt_y + high / 2, "CR3", HARD, font=MONO)
    out.append(arrow(158, pt_y + high / 2, bx - 2, pt_y + high / 2, PURPLE))
    # physical memory: the page of val1 in A and of val2 in B
    out.append(title(mx + mw / 2, 14, "物理内存"))
    out += pager(mx, tlb_y, pt_y - tlb_y, high, mw,
                 [("PP 8", "val1 = 1", PHYS), ("PP 9", "val2 = 2", PHYS)])
    right = tx + nw + pw
    out.append(arrow(right + 2, tlb_y + high / 2, mx - 2, tlb_y + high / 2, RED))
    out.append(label((bx + bw + mx) / 2, tlb_y + high / 2 - 14, "读到 1", NOTE, RED))
    out.append(arrow(right + 2, pt_y + high / 2, mx - 2, pt_y + high / 2, GREEN))
    save("switch-tlb", W, H, out, left=3)


def tlb_flush():
    """The TLB around a switch from process A to process B when the switch
    flushes it: A's entries, no entry once CR3 is written, and B's entries,
    each put in by a TLB miss."""
    count = len(SWITCH_PAGES)
    nw, pw, high, pitch = 72, 52, 32, 38
    bw, bh, top = nw + pw + 36, (count - 1) * pitch + high + 40, 30
    W, H = 900, top + bh + 8
    gap = (W - 40 - 3 * bw) / 2
    captions = ("进程 A 运行时", "切换之后", "进程 B 运行一段时间之后")
    states = ([(name, ppn_a, VIRT) for name, ppn_a, _ in SWITCH_PAGES],
              [("", "", FREE)] * count,
              [(name, ppn_b, SECOND) for name, _, ppn_b in SWITCH_PAGES])
    out = []
    for index, (caption_, rows) in enumerate(zip(captions, states)):
        left = 20 + index * (bw + gap)
        out.append(title(left + bw / 2, 12, caption_))
        out += tlb_box(left, top, bw, bh)
        out.append(label(left + bw / 2, top + 15, "TLB", TITLE, INK, "bold"))
        for row, (name, ppn, style) in enumerate(rows):
            y = top + 30 + row * pitch
            if style is FREE:
                out += cell(left + 18, y, nw + pw, high, "", FREE)
            else:
                out += entry(left + 18, y, name, ppn, style, nw, pw, high)
    mid = top + 30 + (count - 1) * pitch / 2 + high / 2
    for index, text_ in enumerate(("写入 CR3", "每页一次 TLB miss")):
        x1 = 20 + bw + index * (bw + gap) + 8
        out += flow(x1, mid, x1 + gap - 16, text_, INK)
    save("tlb-flush", W, H, out, left=3)


def tlb_pcid():
    """A TLB whose entries carry an ASID: the entries of process A (1) and of
    process B (2) side by side. B's access to the page of val2 matches the
    entry with the same page and the same ASID. The column is headed ASID
    (2026-11-29): the slide no longer names x86-64's PCID."""
    widths = (64, 72, 52)                   # ASID, virtual page, PPN
    tx, high, pitch = 166, 34, 40
    key_y, box_y = 18, 78
    count = len(SWITCH_PAGES)
    rows = [("1", name, ppn_a, VIRT) for name, ppn_a, _ in SWITCH_PAGES]
    rows += [("2", name, ppn_b, SECOND) for name, _, ppn_b in SWITCH_PAGES]
    hit = len(rows) - 1
    # the access: B's ASID, taken from CR3, and the virtual page
    out = [label(tx - 14, key_y + high / 2, "进程 B 的访问", TITLE, INK, "bold", anchor="end")]
    out += cell(tx, key_y, widths[0], high, "2", SECOND, size=16)
    out += cell(tx + widths[0], key_y, widths[1], high, "数据", SECOND, size=15, font=FONT)
    out.append(label(tx + widths[0] / 2, key_y + high + 14, "取自 CR3", SMALL, MUTED))
    # the TLB
    bw = sum(widths) + 32
    bh = 60 + len(rows) * pitch
    W, H = 428, box_y + bh
    out += tlb_box(tx - 16, box_y, bw, bh)
    out.append(label(tx - 16 + bw / 2, box_y + 16, "TLB", TITLE, INK, "bold"))
    heads = (("ASID", MONO), ("虚拟页", FONT), ("PPN", MONO))
    x = tx
    for w, (name, font) in zip(widths, heads):
        out.append(label(x + w / 2, box_y + 40, name, SMALL, MUTED, font=font))
        x += w
    first = box_y + 54
    for index, (asid, name, ppn, style) in enumerate(rows):
        y = first + index * pitch
        strong = index == hit
        edge = HOT if strong else 1.4
        out += cell(tx, y, widths[0], high, asid, hot(style) if strong else style, size=16,
                    width=edge, weight="bold" if strong else "normal")
        out += entry(tx + widths[0], y, name, ppn, style, widths[1], widths[2], high, strong)
    out += tag(tx + sum(widths) + 26, first + hit * pitch + high / 2, "TLB hit", SECOND,
               anchor="start")
    # which process each group of entries came from
    out += vbrace(tx - 24, first, first + (count - 1) * pitch + high, BLUE, SWITCH_NAMES[0],
                  right=False)
    out += vbrace(tx - 24, first + count * pitch, first + hit * pitch + high, GREEN,
                  SWITCH_NAMES[1], right=False)
    save("tlb-pcid", W, H, out, left=42, top=8)


if __name__ == "__main__":
    two_level_map()
    two_level()
    walk2()
    four_level()
    huge_page()
    four_level_tree()
    walk_cost()
    tlb()
    context_switch()
    switch_tlb()
    tlb_flush()
    tlb_pcid()
    full_path()
    pipt()
    vipt()
    block_allocation()
    ex_multilevel()
