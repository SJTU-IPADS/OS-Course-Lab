#!/usr/bin/env python3
"""Part 2, first half: from physical addressing to one page table.

Writes physical-addressing, physical-defects, virtual-addressing, base-bound,
base-defect, paging, address-split, page-table, translate and
translation-steps into ../assets.
"""

from vmkit import *


def physical_addressing():
    W, H = 464, 240
    out = node(20, 96, 110, 62, "CPU", PLAIN)
    out.append(title(314, 16, "内存"))
    strip, tops = vstrip(254, 34, 120, [
        (38, "⋮", FREE), (38, "", FREE), (38, "value", PHYS), (38, "", FREE), (38, "⋮", FREE)],
        font=MONO)
    out += strip
    for row, address in ((1, "0x404030"), (2, "0x404038"), (3, "0x404040")):
        out.append(label(382, tops[row] + 19, address, 14, MUTED if row != 2 else INK,
                         anchor="start", font=MONO))
    out += flow(130, 129, 252, "物理地址", ORANGE, sub="0x404038")
    save("physical-addressing", W, H, out)


def physical_defects():
    W, H = 430, 300
    out = node(12, 40, 108, 54, "进程 A", VIRT) + node(12, 206, 108, 54, "进程 B", SECOND)
    out.append(title(292, 16, "物理内存"))
    strip, tops = vstrip(238, 34, 108, [
        (68, "", KERN), (34, "", FREE), (34, "0x404038", BAD), (34, "", FREE),
        (34, "", FREE), (34, "", FREE)], size=14, font=MONO)
    out += strip
    out.append(label(292, 68, "操作系统", 16))
    target = tops[2] + 17
    out.append(arrow(120, 67, 236, target - 6, BLUE))
    out.append(arrow(120, 233, 236, target + 6, GREEN))
    out.append(label(200, 86, "写入 100", 15, BLUE))
    out.append(label(200, 216, "写入 200", 15, GREEN))
    out += tag(390, target, "冲突", BAD)
    save("physical-defects", W, H, out)


def virtual_addressing():
    W, H = 850, 196
    row_a, row_b = 68, 144
    out = node(20, row_a - 24, 112, 48, "进程 A", VIRT)
    out += node(20, row_b - 24, 112, 48, "进程 B", SECOND)
    # the MMU with one mapping per process
    out.append(rect(338, 28, 204, 160, FILL_PURPLE, PURPLE, rx=6, width=1.6))
    out.append(title(440, (row_a + row_b) / 2, "MMU"))
    out += cell(358, row_a - 19, 164, 38, "进程 A 的映射", VIRT, font=FONT, rx=4)
    out += cell(358, row_b - 19, 164, 38, "进程 B 的映射", SECOND, font=FONT, rx=4)
    out += flow(132, row_a, 356, "虚拟地址", BLUE, sub="0x404038")
    out += flow(132, row_b, 356, "虚拟地址", GREEN, sub="0x404038")
    # physical memory: the two addresses are two cells
    out.append(title(790, 12, "物理内存"))
    strip, tops = vstrip(730, row_a - 40, 120, [
        (22, "", FREE), (36, "100", VIRT), (row_b - row_a - 36, "⋮", FREE), (36, "200", SECOND),
        (22, "", FREE)], font=MONO)
    out += strip
    out += flow(522, row_a, 728, "物理地址", BLUE, sub="0x1F4038")
    out += flow(522, row_b, 728, "物理地址", GREEN, sub="0x7A2038")
    save("virtual-addressing", W, H, out, left=10)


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
    fragmentation, drawn as in part 1 (the owner's fill for the part in use,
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
    physical_addressing()
    physical_defects()
    virtual_addressing()
    base_bound()
    base_defect()
    paging()
    address_split()
    page_table()
    translate()
    translation_steps()
