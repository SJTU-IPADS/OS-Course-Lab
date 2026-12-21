#!/usr/bin/env python3
"""The next translations of the program, after the walk of paging_walk.py.

The run is mini-cpu --max 4 --stats guest/stride (build/scratch-pagingdeck),
the first four instructions of _start in guest/start.S:

    401000  mov (%rsp),%rdi     fetch: miss, walk (paging-walk); read 0x7fffffffefc0: miss, walk
    401004  lea 0x8(%rsp),%rsi  fetch: hit
    401009  and $-16,%rsp       fetch: hit
    40100d  call guest_main     fetch: hit; write 0x7fffffffefb8: the page is in the TLB
                                with PTE_W and without PTE_D, a miss, walk, PTE_D set

which ends with tlb hits 3, misses 3, as --stats prints it. The stack page
0x7fffffffe000 is the physical page 0x94c000, its entry is entry 510 of the
table of level 4 at 0x90d000: 0x94c027 (P W U A, PTE_A from the loader,
which put argc there) before the call, 0x94c067 after it. The walk of the
stack reads the entries at 0x17f8, 0x90bff8, 0x90cff8 and 0x90dff0, the
second walk writes 0x90dff0 too (--memtrace). The return address 0x401012
lands at 0x94cfb8.

paging-tlb-1, -2: the read of the stack, a miss; the fetches, three hits.
paging-dirty-1, -2: the write of call, a hit on an entry without PTE_D;
the second walk sets PTE_D in memory and in the TLB.
"""

from paging_kit import *
from paging_walk import CODE, H, W, scene

STACK_VA = "0x7fffffffefc0"
STACK_IDX = (255, 511, 511, 510)
PUSH_VA = "0x7fffffffefb8"

CODE_CALL = [(s, k == 3) for k, (s, _) in enumerate(CODE[:3] + [("f0 e8 e9 00", False),
                                                                   ("…", False)])]
ENTRY_CODE = ("0x401000", "0x104000", "P U A")
ENTRY_STACK = ("0x7fffffffe000", "0x94c000", "P W U A")
ENTRY_STACK_D = ("0x7fffffffe000", "0x94c000", "P W U A D")


def stack_tables(read, l4="0x94c027", l4_kind="sel", l4_tag=("读", "0x90dff0")):
    kind = "sel" if read else "off"
    return [
        dict(addr="0x1000", rows=[(0, "0x101007", "off"), (1, "", "off"), (None, "", "gap"),
                                  (255, "0x90b007", kind), (None, "", "gap")],
             tag=("读", "0x17f8") if read else None),
        dict(addr="0x90b000", rows=[(0, "", "off"), (None, "", "gap"), (509, "", "off"),
                                    (510, "", "off"), (511, "0x90c007", kind)],
             tag=("读", "0x90bff8") if read else None),
        dict(addr="0x90c000", rows=[(0, "", "off"), (None, "", "gap"), (509, "", "off"),
                                    (510, "", "off"), (511, "0x90d007", kind)],
             tag=("读", "0x90cff8") if read else None),
        dict(addr="0x90d000", rows=[(447, "0x90a007", "off"), (448, "0x90e007", "off"),
                                    (None, "", "gap"), (510, l4, l4_kind if read else "off"),
                                    (511, "", "off")],
             tag=l4_tag if read else None),
    ]


STACK_LINKS = ((0, 255), (1, 511), (2, 511), (3, 510))


def stack_page(rows, tag_=None, state="plain"):
    return dict(addr="0x94c000", rows=rows, tag=tag_, state=state)


ARGC = [("…", False), ("", False), ("", False), ("01 00 00 00", True), ("…", False)]
RET = [("…", False), ("", False), ("12 10 40 00", True), ("01 00 00 00", False), ("…", False)]


def tlb_frames():
    yield scene(1, [("mov (%rsp),%rdi", True), (" 读 ", False), (STACK_VA, True),
                    ("：TLB 中没有这一页，缺失，遍历", False)],
                STACK_VA, STACK_IDX, "0xfc0", stack_tables(True),
                page=stack_page(ARGC, ("读", "0x94cfc0")), links=STACK_LINKS,
                tlb_rows=[ENTRY_CODE, ENTRY_STACK], tlb_hot={1: RED}, counts=(0, 2, 0),
                hot_counts=("tlb_misses",), pa=("0x94c000", "0xfc0"))
    dim = [dict(addr="0x1000", rows=[(0, "0x101007", "off"), (1, "", "off"), (2, "", "off"),
                                     (None, "", "gap"), (255, "0x90b007", "off")], dim=True),
           dict(addr="0x101000", rows=[(0, "0x102007", "off"), (1, "", "off"), (2, "", "off"),
                                       (None, "", "gap"), (511, "", "off")], dim=True),
           dict(addr="0x102000", rows=[(1, "", "off"), (2, "0x103007", "off"),
                                       (3, "0x107007", "off"), (None, "", "gap"),
                                       (511, "", "off")], dim=True),
           dict(addr="0x103000", rows=[(0, "0x100025", "off"), (1, "0x104025", "off"),
                                       (2, "0x105025", "off"), (None, "", "gap"),
                                       (511, "", "off")], dim=True)]
    yield scene(2, [("取指 ", False), ("0x401004", True), ("、", False), ("0x401009", True),
                    ("、", False), ("0x40100d", True), ("：TLB 命中 3 次", False)],
                "0x40100d", (0, 0, 2, 1), "0x00d", dim,
                page=dict(addr="0x104000", rows=CODE_CALL, tag=("读", "0x10400d")),
                tlb_rows=[ENTRY_CODE, ENTRY_STACK], tlb_hot={0: GREEN}, counts=(3, 2, 0),
                hot_counts=("tlb_hits",), pa=("0x104000", "0x00d"))


def dirty_frames():
    tables = stack_tables(False)
    yield scene(1, [("call", True), (" 把返回地址写入 ", False), (PUSH_VA, True),
                    ("：TLB 中的表项有 W、缺少 D，按缺失处理", False)],
                PUSH_VA, STACK_IDX, "0xfb8", tables,
                page=stack_page([(r, False) for r, _ in ARGC]),
                tlb_rows=[ENTRY_CODE, ENTRY_STACK], tlb_hot={1: RED}, counts=(3, 3, 0),
                hot_counts=("tlb_misses",))
    yield scene(2, [("重新遍历：第 4 级页表的第 510 项置 D，", False), ("0x94c027", True),
                    (" 变为 ", False), ("0x94c067", True)],
                PUSH_VA, STACK_IDX, "0xfb8",
                stack_tables(True, l4="0x94c067", l4_kind="new", l4_tag=("读、写", "0x90dff0")),
                page=stack_page(RET, ("写", "0x94cfb8")), links=STACK_LINKS,
                tlb_rows=[ENTRY_CODE, ENTRY_STACK_D], tlb_hot={1: INK}, counts=(3, 3, 0),
                pa=("0x94c000", "0xfb8"))


if __name__ == "__main__":
    save_frames("paging-tlb", W, H, tlb_frames())
    save_frames("paging-dirty", W, H, dirty_frames())
