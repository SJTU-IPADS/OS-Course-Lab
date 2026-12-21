#!/usr/bin/env python3
"""Who calls the functions of lab 3.

Two grey regions, as in cache-chain of tut-cache-lab: the hardware
(frame/cpu/ and src/lab3/mmu.c) and the software (frame/os/ and
src/lab3/vm.c). frame/main.c, the main program on the host, belongs to
neither: it stands between the regions, outside both, under a 主程序 chip.
It loads the program, empties the TLB and lets the CPU run the program;
only its call into src/lab3/ is drawn. Every file is a white band headed
by its path, the files the student writes have a dark outline and a TODO
chip.

Calls, from the lab 3 README and the code:
  mem_access (frame/cpu/mem.c)      -> mmu_translate, once per page
  mmu_set_cr3 (frame/cpu/cr3.c)     -> mmu_tlb_flush
  main (frame/main.c)               -> mmu_tlb_flush, before the program runs
  software that changed an entry
  with PTE_P                        -> mmu_tlb_invalidate (named so, as in the README)
  loader_exec (frame/os/loader.c)   -> mmu_set_cr3, writing CR3 before it maps
                                       the program; vm_map, vm_map_huge; mmu_translate, to find
                                       the physical page of a page it mapped (a caption)
  sys_brk, sys_mmap (frame/os/sysbase.c) -> vm_map, vm_map_huge
  vm_map, vm_map_huge               -> alloc_phys_page, for new tables
  the loader and brk                -> alloc_huge_phys_page (a caption)
  mmu.c, vm.c                       -> pagetable.h -> cache_read, cache_write
                                       -> the page tables in physical memory
No arrow joins mmu.c and vm.c, since neither calls the other. The software
side calls the hardware: the arrow from loader_exec to mmu_set_cr3, and
the two captions in mmu.c.
Run this script to refresh ../assets/paging-calls.svg.
"""

from paging_kit import *

W, H = 1080, 428
HW = (4, 516)
SW = (652, 1076)
REG_Y, REG_B = 46, 278
R1, R2, R3 = 60, 132, 206           # the tops of the rows inside the regions
BH = 54                             # the height of a plain band
FLUSH = 396                         # mmu_tlb_flush and mmu_tlb_invalidate
CR3 = 396                           # mmu_set_cr3, over mmu_tlb_flush
LOADER = 741                        # loader_exec
MAIN = 584                          # main, between the regions


def region(x0, x1, name):
    return [rect(x0, REG_Y, x1 - x0, REG_B - REG_Y, FILL_GREY, MUTED, rx=10, width=1.4)
            ] + chip((x0 + x1) / 2, REG_Y, name, "frame", size=14)


def band(x0, y0, x1, y1, path_, kind="frame", chip_label=None, head=17):
    """A file: its path centred at the top. No arrow crosses the path."""
    edge, width = {"frame": (MUTED, 1.3), "student": (INK, 2.6)}[kind]
    out = [rect(x0, y0, x1 - x0, y1 - y0, WHITE, edge, rx=8, width=width),
           mono((x0 + x1) / 2, y0 + head, path_, 13,
                INK if kind == "student" else MUTED, "bold" if kind == "student" else "normal",
                anchor="middle")]
    if chip_label:
        out += chip(x1 - 34, y0, chip_label, "student")
    return out


def down(x0, y0, x1, y1, color=INK, width=1.6):
    return arrow(x0, y0, x1, y1 - 3, color, width)


def hardware():
    out = region(*HW, "硬件")
    # callers
    out += band(18, R1, 196, R1 + BH, "frame/cpu/mem.c")
    out += frame_fn(107, R1 + 36, "mem_access", 14, "middle")[0]
    out += band(CR3 - 106, R1, HW[1] - 14, R1 + BH, "frame/cpu/cr3.c")
    out += frame_fn(CR3, R1 + 36, "mmu_set_cr3", 14, "middle")[0]
    # mmu.c
    out += band(18, R2, HW[1] - 14, REG_B - 14, "src/lab3/mmu.c", "student", "TODO")
    tr, tlb_x = 107, 235
    out += fn(tr, R2 + 44, "mmu_translate", 14, "middle")[0]
    out += fn(FLUSH, R2 + 44, "mmu_tlb_flush", 14, "middle")[0]
    out += fn(FLUSH, R2 + 90, "mmu_tlb_invalidate", 14, "middle")[0]
    out.append(label(tr, R2 + 70, "每页一次", 13, INK, "bold"))
    out.append(label(tr, R2 + 89, "装载时也用它查找", 12, MUTED))
    out.append(label(tr, R2 + 105, "已映射的页的物理页", 12, MUTED))
    out.append(label(FLUSH, R2 + 114, "改写带有 PTE_P 的表项的软件调用", 12, MUTED))
    out.append(rect(tlb_x - 48, R2 + 30, 96, 40, FILL_PURPLE, PURPLE, rx=6, width=1.6))
    out.append(label(tlb_x, R2 + 50, "TLB", 15, PURPLE, "bold"))
    out.append(down(107, R1 + 48, tr, R2 + 32))
    out.append(down(CR3, R1 + 48, FLUSH, R2 + 32))
    return out


def software():
    out = region(*SW, "软件")
    out += band(666, R1, 816, R1 + BH, "frame/os/loader.c")
    out += frame_fn(LOADER, R1 + 36, "loader_exec", 14, "middle")[0]
    out += band(828, R1, 1062, R1 + BH, "frame/os/sysbase.c")
    out += frame_fn(890, R1 + 36, "sys_brk", 14, "middle")[0]
    out += frame_fn(1000, R1 + 36, "sys_mmap", 14, "middle")[0]
    out += band(666, R2, 1062, R2 + 58, "src/lab3/vm.c", "student", "TODO")
    out += fn(790, R2 + 38, "vm_map", 14, "middle")[0]
    out += fn(935, R2 + 38, "vm_map_huge", 14, "middle")[0]
    out += band(696, R3, 1062, REG_B - 14, "frame/os/physpage.c")
    out += frame_fn(780, R3 + 36, "alloc_phys_page", 14, "middle")[0]
    out += frame_fn(957, R3 + 36, "alloc_huge_phys_page", 14, "middle")[0]
    for x, to in ((LOADER, LOADER), (890, 925), (1000, 985)):
        out.append(down(x, R1 + 48, to, R2 + 2))
    out.append(down(790, R2 + 50, 780, R3 + 24))
    return out


def main_program():
    """frame/main.c between the regions, and its call of mmu_tlb_flush."""
    x0, x1, y0 = MAIN - 56, MAIN + 56, R2 - 8
    out = band(x0, y0, x1, y0 + 70, "frame/main.c", head=27)
    out += chip(MAIN, y0, "主程序", "frame")
    pill, left, _ = frame_fn(MAIN, y0 + 52, "main", 14, "middle")
    out += pill
    out.append(arrow(left, R2 + 44, FLUSH + pill_width("mmu_tlb_flush", 14) / 2 + 3, R2 + 44,
                     INK, 1.6))
    return out


def crossing():
    """loader_exec writes CR3 after loading: software calls the hardware."""
    _, left, _ = frame_fn(LOADER, R1 + 36, "loader_exec", 14, "middle")
    _, _, right = frame_fn(CR3, R1 + 36, "mmu_set_cr3", 14, "middle")
    return [arrow(left, R1 + 36, right + 3, R1 + 36, INK, 1.6)]


def shared():
    """pagetable.h, the cache, and the page tables in physical memory."""
    out = []
    y0, y1 = 306, 360
    out += band(160, y0, 920, y1, "src/lab3/pagetable.h", "student", "TODO")
    for x, name in ((343, "pt_index"), (473, "pte_addr"), (603, "pte_read"), (735, "pte_write")):
        out += fn(x, y0 + 36, name, 14, "middle")[0]
    out.append(down(300, REG_B - 12, 300, y0 + 2, INK, 2))
    out.append(down(681, R2 + 60, 681, y0 + 2, INK, 2))
    out.append(label(310, (REG_B + y0) / 2 - 3, "读表项，置 A 与 D", 13, INK, "bold", "start"))
    out.append(label(691, (REG_B + y0) / 2 - 3, "读写表项", 13, INK, "bold", "start"))
    # the cache and memory
    cy0, cy1 = 388, 444
    out.append(rect(160, cy0, 420, cy1 - cy0, WHITE, INK, rx=8, width=1.8))
    out.append(mono(370, cy0 + 17, "src/lab2/cache.c", 13, INK, anchor="middle"))
    out += lab_fn(303, cy0 + 37, "cache_read", 14, "middle")[0]
    out += lab_fn(433, cy0 + 37, "cache_write", 14, "middle")[0]
    out.append(down(500, y1, 500, cy0 + 2, INK, 1.8))
    out.append(rect(660, cy0, 260, cy1 - cy0, WHITE, GREEN, rx=8, width=2))
    out.append(label(790, cy0 + 16, "物理内存中的页表", 14, GREEN, "bold"))
    for k in range(10):
        g = k in (1, 2, 3, 6)
        out.append(rect(700 + k * 18, cy0 + 30, 16, 14, FILL_GREY if g else FILL_GREEN,
                        MUTED if g else GREEN, rx=0, width=1))
    out.append(arrow(582, (cy0 + cy1) / 2, 657, (cy0 + cy1) / 2, RED, 2.4, both=True))
    return out


def build():
    return hardware() + software() + main_program() + crossing() + shared()


if __name__ == "__main__":
    save("paging-calls", W, H, build(), top=26)
