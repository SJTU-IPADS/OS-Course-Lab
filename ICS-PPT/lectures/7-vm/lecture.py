"""虚拟内存。

五个部分：物理内存管理，虚拟地址与页表，虚拟内存管理，动态内存分配，换页。
第一部分从物理内存这个字节数组开始，说明内核怎样记录空闲的内存、怎样满足大小不同的请求。第二部分的问题是同一个程序的
两个进程在同一个地址上读到不同的值，回答是虚拟地址与页表。第三部分说明操作系统怎样利用页错误管理每个进程的地址空间，
第四部分说明 malloc 怎样在堆上分配任意大小的块，第五部分说明程序不断申请内存、物理页全部在使用时怎样空出物理页。
以 lectures/ICS2/2-17-vm-part1、2-18-vm-part2、2-19-vm-part3 为素材，取舍记在 README.md。

页面函数在 pages.py 中，顺序与本文件中页面的顺序相同。函数名把下划线换成连字符就是页面的 id。
"""

from lecturekit.dsl import Lecture

import pages


lecture = Lecture(
    id="ics-ex-vm",
    title="物理内存与虚拟内存",
    ratio="16:9",
)

lecture.cover(
    "物理内存与虚拟内存",
    author="古金宇 · 廖承凡",
    time="上海交通大学 IPADS",
)

lecture.bridge(
    "第一部分：物理内存管理",
    id="bridge-part1",
)

with lecture.section("第一部分：物理内存管理", id="part1") as s:
    with s.section("物理页与空闲链表", id="physical-page-section") as ss:
        ss.page("memory-requests", body=pages.memory_requests)
        ss.page("variable-size", body=pages.variable_size)
        ss.page("free-pages", body=pages.free_pages)
    with s.section("伙伴系统", id="buddy-section") as ss:
        ss.page("contiguous-pages", body=pages.contiguous_pages)
        ss.page("buddy", body=pages.buddy)
        ss.page("buddy-address", body=pages.buddy_address)
    with s.section("slab 分配器", id="slab-section") as ss:
        ss.page("small-objects", body=pages.small_objects)
        ss.page("slab", body=pages.slab)
        ss.page("slab-pool", body=pages.slab_pool)
    s.page("allocation-layers", body=pages.allocation_layers)
    s.page("ex-buddy", body=pages.ex_buddy)
    s.page("ex-buddy-answer", body=pages.ex_buddy_answer)

lecture.bridge(
    "第二部分：虚拟地址与页表",
    id="bridge-part2",
)

with lecture.section("第二部分：虚拟地址与页表", id="part2") as s:
    with s.section("虚拟地址", id="virtual-address-section") as ss:
        ss.page("same-address", body=pages.same_address)
        ss.page("physical-addressing", body=pages.physical_addressing)
        ss.page("physical-defects", body=pages.physical_defects)
        ss.page("virtual-addressing", body=pages.virtual_addressing)
    with s.section("分页与页表", id="paging-section") as ss:
        ss.page("base-bound", body=pages.base_bound)
        ss.page("base-defect", body=pages.base_defect)
        ss.page("paging", body=pages.paging)
        ss.page("address-split", body=pages.address_split)
        ss.page("page-table", body=pages.page_table)
        ss.page("translate-example", body=pages.translate_example)
        ss.page("translation-steps", body=pages.translation_steps)
    with s.section("多级页表", id="multilevel-section") as ss:
        ss.page("table-size", body=pages.table_size)
        ss.page("address-usage", body=pages.address_usage)
        ss.page("two-level", body=pages.two_level)
        ss.page("two-level-sparse", body=pages.two_level_sparse)
        ss.page("two-level-walk", body=pages.two_level_walk)
        ss.page("four-level", body=pages.four_level)
        ss.page("four-level-size", body=pages.four_level_size)
    with s.section("TLB", id="tlb-section") as ss:
        ss.page("walk-cost", body=pages.walk_cost)
        ss.page("tlb", body=pages.tlb)
        ss.page("switch-tlb", body=pages.switch_tlb)
        ss.page("tlb-flush", body=pages.tlb_flush)
        ss.page("tlb-pcid", body=pages.tlb_pcid)
        ss.page("tlb-reach", body=pages.tlb_reach)
        ss.page("huge-page", body=pages.huge_page)
        ss.page("full-path", body=pages.full_path)
    s.page("sidebar-pipt", body=pages.sidebar_pipt)
    s.page("sidebar-vipt", body=pages.sidebar_vipt)
    s.page("sidebar-blocks", body=pages.sidebar_blocks)
    s.page("ex-multilevel", body=pages.ex_multilevel)
    s.page("ex-multilevel-answer", body=pages.ex_multilevel_answer)

lecture.bridge(
    "第三部分：虚拟内存管理",
    id="bridge-part3",
)

with lecture.section("第三部分：虚拟内存管理", id="part3") as s:
    with s.section("按需页面调度", id="demand-paging-section") as ss:
        ss.page("demand-allocation", body=pages.demand_allocation)
        ss.page("page-fault", body=pages.page_fault)
        ss.page("fault-return", body=pages.fault_return)
        ss.page("demand-paging", body=pages.demand_paging)
        ss.page("demand-paging-run", body=pages.demand_paging_run)
    with s.section("区域", id="areas-section") as ss:
        ss.page("valid-bit-zero", body=pages.valid_bit_zero)
        ss.page("areas", body=pages.areas)
        ss.page("process-areas", body=pages.process_areas)
        ss.page("fault-cases", body=pages.fault_cases)
    with s.section("内存映射", id="mmap-section") as ss:
        ss.page("mmap-call", body=pages.mmap_call)
        ss.page("shared-mapping", body=pages.shared_mapping)
        ss.page("mmap-model", body=pages.mmap_model)
        ss.page("private-naive", body=pages.private_naive)
        ss.page("private-cow", body=pages.private_cow)
    s.page("pte-bits", body=pages.pte_bits)
    s.page("ex-fault", body=pages.ex_fault)
    s.page("ex-fault-answer", body=pages.ex_fault_answer)

lecture.bridge(
    "第四部分：动态内存分配",
    id="bridge-part4",
)

with lecture.section("第四部分：动态内存分配", id="part4") as s:
    with s.section("分配器", id="allocator-section") as ss:
        ss.page("malloc-free", body=pages.malloc_free)
        ss.page("heap-brk", body=pages.heap_brk)
        ss.page("bump-allocator", body=pages.bump_allocator)
    with s.section("隐式空闲链表", id="implicit-section") as ss:
        ss.page("block-header", body=pages.block_header)
        ss.page("implicit-list", body=pages.implicit_list)
        ss.page("split-block", body=pages.split_block)
        ss.page("placement", body=pages.placement)
        ss.page("free-coalesce", body=pages.free_coalesce)
        ss.page("boundary-tag", body=pages.boundary_tag)
    with s.section("显式与分离空闲链表", id="explicit-section") as ss:
        ss.page("explicit-list", body=pages.explicit_list)
        ss.page("segregated-list", body=pages.segregated_list)
        ss.page("allocator-compare", body=pages.allocator_compare)
    s.page("ex-heap", body=pages.ex_heap)
    s.page("ex-heap-answer", body=pages.ex_heap_answer)

lecture.bridge(
    "第五部分：换页",
    id="bridge-part5",
)

with lecture.section("第五部分：换页", id="part5") as s:
    with s.section("换出与换入", id="swap-section") as ss:
        ss.page("memory-exhausted", body=pages.memory_exhausted)
        ss.page("swapping", body=pages.swapping)
        ss.page("swap-cost", body=pages.swap_cost)
    with s.section("页替换策略", id="replacement-section") as ss:
        ss.page("policy-opt", body=pages.policy_opt)
        ss.page("policy-fifo", body=pages.policy_fifo)
        ss.page("policy-lru", body=pages.policy_lru)
        ss.page("lru-cost", body=pages.lru_cost)
        ss.page("clock", body=pages.clock)
        ss.page("policy-compare", body=pages.policy_compare)
    s.page("sidebar-reclaim", body=pages.sidebar_reclaim)
    s.page("belady", body=pages.belady)
    s.page("ex-replace", body=pages.ex_replace)
    s.page("ex-replace-answer", body=pages.ex_replace_answer)
