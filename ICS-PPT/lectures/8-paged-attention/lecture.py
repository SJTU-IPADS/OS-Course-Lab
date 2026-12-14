"""PagedAttention：大模型推理服务的 KV cache 管理。

三个部分：KV cache 的连续存放，KV cache 的分页管理，物理块耗尽时的抢占。内容取自 Kwon 等，Efficient Memory
Management for Large Language Model Serving with PagedAttention（SOSP 2023），一节课（90 分钟）讲完。
第一部分用两页说明注意力与 KV cache，把 kvcache 实验中 mini-ollama 连续分配的思路用于 Qwen3-32B。
从等待的请求看按上限预留造成的内部碎片，再对照操作系统的内存分配。第二部分给出 PagedAttention，小节按操作系统的
机制命名：分页与页表，按需页面调度，写时复制。第三部分处理按需分配带来的新问题：物理块耗尽时的抢占、换出与重新
计算。本节没有练习。取舍记在 README.md。

页面函数在 pages.py 中，顺序与本文件中页面的顺序相同，函数名把下划线换成连字符就是页面的 id。
"""

from lecturekit.dsl import Lecture

import pages


lecture = Lecture(
    id="ics-ex-paged-attention",
    title="PagedAttention",
    subtitle="大模型推理服务的 KV cache 管理",
    ratio="16:9",
)

lecture.cover(
    "PagedAttention",
    author="古金宇 · 廖承凡",
    time="上海交通大学 IPADS",
)

lecture.bridge("第一部分：KV cache 的连续存放", id="bridge-part1")

with lecture.section("第一部分：KV cache 的连续存放", id="part1") as s:
    with s.section("KV cache", id="kv-cache-section") as ss:
        ss.page("kv-cache", body=pages.kv_cache)
        ss.page("kv-size", body=pages.kv_size)
        ss.page("kv-region", body=pages.kv_region)
    with s.section("连续预留", id="reserve-section") as ss:
        ss.page("gpu-memory", body=pages.gpu_memory)
        ss.page("internal-fragmentation", body=pages.internal_fragmentation)
        ss.page("paging-inspiration", body=pages.paging_inspiration)

lecture.bridge("第二部分：KV cache 的分页管理", id="bridge-part2")

with lecture.section("第二部分：KV cache 的分页管理", id="part2") as s:
    with s.section("分页与页表", id="paging-section") as ss:
        ss.page("paging-analogy", body=pages.paging_analogy)
        ss.page("block-attention", body=pages.block_attention)
        ss.page("block-table", body=pages.block_table)
        ss.page("paged-kernel", body=pages.paged_kernel)
    with s.section("按需页面调度", id="demand-paging-section") as ss:
        ss.page("paged-alloc", body=pages.paged_alloc)
        ss.page("block-manager", body=pages.block_manager)
        ss.page("paged-waste", body=pages.paged_waste)
        ss.page("block-size", body=pages.block_size)
    with s.section("写时复制", id="cow-section") as ss:
        ss.page("no-sharing", body=pages.no_sharing)
        ss.page("shared-prompt", body=pages.shared_prompt)
        ss.page("block-cow", body=pages.block_cow)

lecture.bridge("第三部分：物理块耗尽时的抢占", id="bridge-part3")

with lecture.section("第三部分：物理块耗尽时的抢占", id="part3") as s:
    s.page("out-of-blocks", body=pages.out_of_blocks)
    s.page("swapping", body=pages.swapping)
    s.page("recomputation", body=pages.recomputation)
    s.page("swap-vs-recompute", body=pages.swap_vs_recompute)
