# ICS 辅导课 · MiniCPU Lab3: Paging

本讲义是 mini-cpu 实验三（四级页表、TLB 与 2 MiB 大页）的说明，在实验发布后讲给学生，有三个部分：访存路径与文件，页表格式与一次翻译，大页。

讲义 id 是 `tut-paging-lab`，与目录名相同。封面与讲义的标题是「MiniCPU Lab3: Paging」，副标题「mini-cpu 实验三」，PDF 与 PPTX 的文件名由标题得到。2026-12-16 新建，结构与画法以 `tut-cache-lab` 为样板。

2026-12-17 按你的决定删去第 32 页及其之后的全部页面：第三部分的 `paging-huge-where`（`--huge-pages` 映射的区域）与 `paging-huge-demo`（案例：`guest/stride` 的 TLB 缺失次数），以及整个第四部分「评测」（衔接页、`paging-grade`、`paging-check`）。讲义由 36 张变为 31 张，`--huge-pages` 的含义在 `paging-calls` 的讲稿中用一句话写明。删去的页面、脚本、图与译文在 `../../build/removed-tut-paging-lab-32-36/`。同日按你的决定删去 `paging-fault`（第 26 页）的两个演示（运行 `guest/deep` 与 `guest/readonly`），页面内容改为垂直居中，原来的页面函数在 `../../build/removed-tut-paging-lab-fault-demos/`。讲义中不再有演示。

2026-12-21 按你的决定删去 `paging-calls`（第 5 页）的正文，即 `mmu.c` 与 `vm.c` 只通过物理内存中的页表交互的那一句，因为软件也调用硬件的操作。这一页只有标题与图，图垂直居中。图中的 `frame/main.c` 移到两块灰色区域之间，标为「主程序」，并加上从 `loader_exec` 到 `mmu_set_cr3` 的箭头，表示装载程序时由软件写 CR3。实验三 README 中的同一说法记在 `../PENDING.md`。

2026-12-21 按你的决定删去 `paging-fault`（第 26 页，页错误的两种情况），因为这一页放在第二部分末尾没有前因后果。讲义由 31 张变为 30 张，第二部分以 `paging-map` 结束，没有其他页面接替它的内容。删去的页面函数、脚本、图与译文在 `../../build/removed-tut-paging-lab-paging-fault/`。

## 构建

```bash
python3 -m lecturekit.cli inspect lectures/tut-paging-lab
python3 -m lecturekit.cli view    lectures/tut-paging-lab --watch
python3 -m lecturekit.cli render  lectures/tut-paging-lab --to pdf
python3 -m lecturekit.cli render  lectures/tut-paging-lab --to pptx
sh lectures/tut-paging-lab/diagrams/render.sh
```

## 两种语言

中文是基线（写在 Python 里），英文是 `i18n/en.toml` 翻译覆盖层。

## 结构

封面之后是三个部分，每个部分以只有标题的衔接页（`lecture.bridge(...)`）开始，衔接页写作「第一部分：访存路径与文件」。共 30 张幻灯片（动画的每一帧各占一张）。页面函数在 `pages.py` 中，顺序与 `lecture.py` 相同，函数名把下划线换成连字符就是页面的 id。辅助函数与常量以 `_paging_` 开头。`pages.py` 以一段注释开头，写明讲义的设计与材料的来源，每个部分另以一段注释开头，每个页面函数的注释写明它承接上一页的方式。

| 部分 | 幻灯片 | 内容 |
| --- | --- | --- |
| 第一部分 · 访存路径与文件 | 2–6 | 衔接页（2）· 实验二的访存路径（`paging-lab2`，3）· 实验三的访存路径（`paging-path`，4）· `src/lab3/` 中函数的调用关系（`paging-calls`，5）· 物理内存的布局（`paging-phys`，6） |
| 第二部分 · 页表格式与一次翻译 | 7–25 | 衔接页（7）· 虚拟地址的划分（`paging-split`，8）· 页表项的格式（`paging-pte`，9）· 案例：第一条指令的地址翻译（`paging-walk`，6 帧，10–15）· TLB 的命中与缺失（`paging-tlb`，2 帧，16–17）· 写访问与脏位（`paging-dirty`，2 帧，18–19）· 案例：为栈建立映射（`paging-map`，6 帧，20–25） |
| 第三部分 · 大页 | 26–30 | 衔接页（26）· TLB 的覆盖范围（`paging-reach`，27）· 大页的地址翻译（`paging-huge`，2 帧，28–29）· 大页的 TLB 表项（`paging-huge-tlb`，30） |

页码随修改变化，以上是 2026-12-21 删去 `paging-fault` 之后的页码。

## 实验说明与不给答案

材料是实验目录 `../../labs/mini-cpu`（`src/lab3/README.md`、`include/mcpu.h` 中实验三的注释、`src/lab3/` 的框架代码、`frame/`、`guest/`、`tests/lab3/run.sh`），讲义的措辞以实验三的 README 为准：四级页表称为第 1 级到第 4 级页表，标志位写作 P、W、U、A、D、PS。一页是一张为实验画的图或一段动画，配一两句话，解释写在讲稿（`p.notes`）中。

页面、图与讲稿只写函数的约定（接收什么、返回什么、结果满足什么、谁调用谁）。你实现的函数的代码、伪代码、函数内部的步骤与一行即是答案的公式都不出现。动画画的是机器的状态：页表项、TLB、`tlb_hits`、`tlb_misses`、`page_faults` 三个计数器与经缓存的每一次读写，按一次真实运行的顺序逐帧给出。图中的下标由二进制位直接读出（`paging_split.py` 用字符串切出各段）。

## 数字的来源

所有数字录自实验目录在 `build/` 下的副本，`labs/` 下的文件没有改动，也没有在其中编译：

- 副本 `../../build/scratch-pagingdeck/mini-cpu/`（2026-12-16）：用 `rsync` 复制 `../../labs/mini-cpu`，不含编译出的 `mini-cpu`、`mini-jit`、`mini-unit`、`.lab`、`*.o`、`dram.img` 与 `lab*.zip`，客户机程序（`guest/`、`tests/binary/`）照原样复制。`src/lab1/` 到 `src/lab3/` 换成 `../../labs/mini-cpu-ta/lab1/` 到 `lab3/` 的参考实现（参考实现的 TLB 是 64 项全相联加 LRU 替换），再 `make -s LAB=3`。
- 计数录自副本中的 `./mini-cpu --stats`：`guest/stride` 不启用与启用 `--huge-pages` 两次（`paging-reach`、`paging-huge-tlb` 讲稿中的 8197、8192、12、8），`guest/matmul`（`paging-tlb` 讲稿中的 `hits 245535  misses 8`）。
- 动画中的访存顺序与地址录自 `./mini-cpu --max 4 --stats --memtrace ../trace4.txt guest/stride`：第一条指令的取指（`paging-walk`，读 `0x1000`、`0x101000`、`0x102010`、`0x103008`，再读 `0x104000`），读栈（`paging-tlb` 第 1 帧，读 `0x17f8`、`0x90bff8`、`0x90cff8`、`0x90dff0`），三次取指命中（第 2 帧），`call` 的压栈（`paging-dirty`，重新遍历，读、写 `0x90dff0`，写 `0x94cfb8`），这四条指令的计数是 `tlb   hits 3  misses 3  page faults 0`。第一次遍历没有写页表项：装载程序时框架用 `mmu_translate(MEM_READ)` 查找各页，已经置位了 A。
- 页表的内容在运行结束后从副本的 `dram.img` 读出（`../../build/scratch-pagingdeck/tools/ptdump.py`，从 `0x1000` 起遍历四级页表并打印表项）：`paging-walk`、`paging-tlb`、`paging-dirty` 中各级页表的表项，`paging-map` 中栈的三级页表（`0x90b000`、`0x90c000`、`0x90d000`）与第 447、448 项，`paging-huge` 中 `0x605000` 的两种翻译（4 KiB 的页经第 4 级页表 `0x107000` 的第 5 项 `0x10c067`，大页是第 3 级页表的第 3 项 `0x3e000e7`），`paging-huge-tlb` 中四个大页的物理地址（`0x3e00000`、`0x3c00000`、`0x3a00000`、`0x3800000`）。

实验的 README 或框架改动后，按上面的方式重新建立副本、重录数字，并核对 `pages.py`、`diagrams/*.py` 与 `i18n/en.toml` 中的相应数字。

## 插图

插图的源文件在 `diagrams/`，`diagrams/render.sh` 运行全部脚本，生成 `assets/*.svg`，再用 `check_bounds.py` 检查文字与矩形是否超出画布（2026-12-16 起也检查 `top` 偏移的画布）。`margins.py` 打印每张图四边的空白，供居中时核对。`assets/` 中的图不手改。全部图共用 `diagrams/svgkit.py`（取自 `tut-cache-lab`，加了粉、青与浅棕三种颜色），`save()` 同时生成深色方案的 `<图名>.dark.svg`。

| 前缀 | 脚本 | 说明 |
| --- | --- | --- |
| `paging_` | 每页一个脚本，公用画法在 `paging_kit.py` | 四级页表与虚拟地址中对应的下标同色：第 1 级粉、第 2 级棕、第 3 级青、第 4 级橙，页内偏移灰色，第 48 到 63 位白底。缓存浅蓝，物理内存是绿色虚线框，物理页绿色，MMU、TLB 与 CR3 紫色。经缓存的一次读写是浅蓝的标签（「读 0x1000」）。遍历选中的表项用这一级的颜色填底并加边框，刚写入的表项同样填底、边框深色，缺少 P 的表项是这一级颜色的虚线边框。你实现的函数是深色胶囊，实验二中你实现的函数是白底深色框的胶囊，框架的函数是白底灰框，图例在 `paging-path` 与 `paging-path-lab2` 的右上角 |

动画（`paging-walk`、`paging-tlb`、`paging-dirty`、`paging-map`、`paging-huge`）由 `paging_walk.py` 的 `scene()` 画出，各帧画布相同、各部分位置相同，上方一行写这一步的说明。`paging-path-lab2` 与 `paging-path` 画布相同，换页时右上一块由框架的散列表换成 `mmu.c`。
