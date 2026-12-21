"""ICS 辅导课：mini-cpu 实验三（四级页表、TLB 与 2 MiB 大页）的说明（目录与讲义 id 是 tut-paging-lab）。

三个部分：访存路径与文件，页表格式与一次翻译，大页，每个部分以只有标题的衔接页开始。
以为实验画的图与动画说明实验的结构与机器的状态，解释写在讲稿中。

页面函数在 pages.py 中，顺序与本文件中页面的顺序相同。函数名把下划线换成连字符就是页面的 id。
"""

from lecturekit.dsl import Lecture

import pages


lecture = Lecture(
    id="tut-paging-lab",
    title="MiniCPU Lab3: Paging",
    subtitle="mini-cpu 实验三",
    ratio="16:9",
)

lecture.cover(
    "MiniCPU Lab3: Paging",
    author="古金宇 · 廖承凡",
    time="上海交通大学 IPADS",
)

lecture.bridge("第一部分：访存路径与文件", id="bridge-paging-sec-path")

with lecture.section("第一部分：访存路径与文件", id="paging-sec-path") as s:
    s.page("paging-lab2", body=pages.paging_lab2)
    s.page("paging-path", body=pages.paging_path)
    s.page("paging-calls", body=pages.paging_calls)
    s.page("paging-phys", body=pages.paging_phys)

lecture.bridge("第二部分：页表格式与一次翻译", id="bridge-paging-sec-walk")

with lecture.section("第二部分：页表格式与一次翻译", id="paging-sec-walk") as s:
    s.page("paging-split", body=pages.paging_split)
    s.page("paging-pte", body=pages.paging_pte)
    s.page("paging-walk", body=pages.paging_walk)
    s.page("paging-tlb", body=pages.paging_tlb)
    s.page("paging-dirty", body=pages.paging_dirty)
    s.page("paging-map", body=pages.paging_map)

lecture.bridge("第三部分：大页", id="bridge-paging-sec-huge")

with lecture.section("第三部分：大页", id="paging-sec-huge") as s:
    s.page("paging-reach", body=pages.paging_reach)
    s.page("paging-huge", body=pages.paging_huge)
    s.page("paging-huge-tlb", body=pages.paging_huge_tlb)
