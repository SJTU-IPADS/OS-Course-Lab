# 实验三：四级页表、TLB 与大页

注意：本实验**计分**。

在本实验中，你将为 mini-cpu 实现 x86-64 架构下的四级页表、TLB 与 2 MiB 大页，替换此前由 `frame/cpu/pagemap.c` 与 `frame/os/pagemap.c` 提供的替代实现（它们用宿主机内存中的散列表维护映射，并没有将页表实际落在客户机模拟的物理内存中）。完成后，页表存放在客户机的物理内存中，CPU 的每次访存都需要经过地址翻译。启用命令行选项 `--huge-pages` 运行时，框架会尽量用 2 MiB 大页映射起始地址按 2 MiB 对齐的 2 MiB 区域，一个 TLB 表项即可覆盖 2 MiB。

你需要修改 `src/lab3/` 下的三个文件：`pagetable.h` 定义硬件与软件共用的页表格式，`mmu.c` 模拟硬件侧的地址翻译单元（MMU）与 TLB，`vm.c` 模拟操作系统侧建立页表映射的代码。实验分为三个部分，建议按顺序完成，共 100 分：

| 部分 | 文件 | 由你实现的内容 | 分值 |
| --- | --- | --- | --- |
| 第一部分 | `src/lab3/pagetable.h` | 页表格式：`pt_index`、`pte_addr`、`pte_read`、`pte_write` | 10 |
| 第二部分 | `src/lab3/mmu.c`、`src/lab3/vm.c` | 四级页表与 TLB：`mmu_translate`、`mmu_tlb_flush`、`mmu_tlb_invalidate`、`vm_map` | 60 |
| 第三部分 | `src/lab3/mmu.c`、`src/lab3/vm.c` | 2 MiB 大页：为 `mmu_translate` 与 `mmu_tlb_invalidate` 增加大页支持，并实现 `vm_map_huge` | 30 |

## 整体架构与访存路径

在 mini-cpu 中，硬件侧负责地址翻译，软件侧负责建立页表，完整的访存路径如下：

```
src/lab1/interp.c     取指与读写数据（使用虚拟地址）
frame/os/copy.c       系统调用复制缓冲区（使用虚拟地址）
       │
       v
frame/cpu/mem.c       CPU 访存单元：先按页调用 mmu_translate，再在页内按缓存行访存
       │
       v
src/lab3/mmu.c        MMU：先查 TLB，未命中时经缓存遍历四级页表
       │              得到物理地址（翻译失败则产生页错误，终止本次访存）
       v
src/lab2/cache.c      组相联缓存：服务普通访存与页表读写（使用物理地址）
       │
       v
frame/cpu/dram.c      模拟物理内存（dram.img）
```

在软件侧，程序启动前的装载代码（`frame/os/loader.c`）与运行时的系统调用（`frame/os/sysbase.c` 中的 `brk` 与 `mmap`）会调用 `vm.c` 的 `vm_map`，在物理内存中建立虚拟页到物理页的映射。启用 `--huge-pages` 时，它们还会调用 `vm_map_huge` 建立大页映射。程序访问未映射的页或向只读页写入时，MMU 会产生页错误。

### 文件与调用关系

硬件侧（`mmu.c`）与软件侧（`vm.c`）互相独立，无直接调用关系，两者只通过物理内存中的页表交互：`vm.c` 写入的表项由 `mmu_translate` 在遍历时读出，`mmu_translate` 置位的 `PTE_A` 与 `PTE_D` 留在表项中供操作系统读取。

```
frame/cpu/mem.c    ─┐
frame/os/loader.c  ─┼─> src/lab3/mmu.c ────────┬─> src/lab3/pagetable.h ─> src/lab2/cache.c
frame/cpu/cr3.c    ─┤                          │
frame/main.c       ─┘                          │
                                               │
frame/os/loader.c  ─┬─> src/lab3/vm.c ─────────┘
frame/os/sysbase.c ─┘         │
                              v
                    frame/os/physpage.c (alloc_phys_page)
```

下面三张表列出需要由你实现的 9 个函数的直接调用关系，表中的“直接调用者”统一写作「文件（函数）」。除表中所列外，单元测试 `tests/unit.c` 也会直接调用这些函数，仅当某个函数在框架运行程序时没有其他调用者时，才在表中直接列出 `tests/unit.c`。

**共用页表格式：`src/lab3/pagetable.h`**

| 函数 | 直接调用者 | 需调用的接口 | 读写的数据 |
| --- | --- | --- | --- |
| `pt_index` | `src/lab3/mmu.c`（`mmu_translate`）、`src/lab3/vm.c`（`vm_map`、`vm_map_huge`） | 无 | 无 |
| `pte_addr` | `src/lab3/mmu.c`（`mmu_translate`）、`src/lab3/vm.c`（`vm_map`、`vm_map_huge`） | 无 | 无 |
| `pte_read` | `src/lab3/mmu.c`（`mmu_translate`）、`src/lab3/vm.c`（`vm_map`、`vm_map_huge`） | `cache_read` | 读物理内存中的页表项 |
| `pte_write` | `src/lab3/mmu.c`（`mmu_translate`）、`src/lab3/vm.c`（`vm_map`、`vm_map_huge`） | `cache_write` | 写物理内存中的页表项 |

**硬件侧：`src/lab3/mmu.c`**

| 函数 | 直接调用者 | 需调用的接口 | 读写的数据 |
| --- | --- | --- | --- |
| `mmu_translate` | `frame/cpu/mem.c`（`mem_access`）、`frame/os/loader.c`（`ensure`、`put`） | `mmu_cr3`、`pagetable.h` 中的四个函数 | 读页表项，写页表项标志位，读写 TLB，更新 `tlb_hits`、`tlb_misses`、`page_faults` |
| `mmu_tlb_flush` | `frame/cpu/cr3.c`（`mmu_set_cr3`）、`frame/main.c`（`main`） | 无 | 写 TLB（清空全部表项） |
| `mmu_tlb_invalidate` | `tests/unit.c`（`t_mmu`、`t_mmu_huge`） | 无 | 写 TLB（使对应表项失效） |

注：`mmu_tlb_invalidate` 供软件在改写原本带有 `PTE_P` 的表项后调用。本实验的 `frame/os/loader.c` 与 `frame/os/sysbase.c` 只为未映射的页建立映射，因此运行客户机程序时框架不会直接调用它。在本实验中，该函数由 `tests/unit.c` 直接测试。

**软件侧：`src/lab3/vm.c`**

| 函数 | 直接调用者 | 需调用的接口 | 读写的数据 |
| --- | --- | --- | --- |
| `vm_map` | `frame/os/loader.c`（`ensure`，装载程序）、`frame/os/sysbase.c`（`sys_brk`、`sys_mmap`） | `mmu_cr3`、`alloc_phys_page`、`pagetable.h` 中的四个函数 | 读写物理内存中的页表项 |
| `vm_map_huge` | `frame/os/loader.c`（`ensure`，装载程序）、`frame/os/sysbase.c`（`sys_brk`、`sys_mmap`） | `mmu_cr3`、`alloc_phys_page`、`pagetable.h` 中的四个函数 | 读写物理内存中的页表项 |

注：`vm_map_huge` 仅在启用 `--huge-pages` 时被上述函数调用。`vm_map` 与 `vm_map_huge` 要映射的物理页（4 KiB 页或 2 MiB 大页）均由调用者提前分配并通过参数 `pa` 传入，这两个函数只在需要新建中间级页表时调用 `alloc_phys_page()`。

### 物理地址空间布局

模拟机器的常规物理内存（对应 `dram.img`）为 64 MiB。此外，框架还从 `0x40000000`（`ROM_BASE`，1 GiB）起单独划出一段物理地址空间，用于映射可能大于 64 MiB 的只读文件。物理地址空间的划分如下：

| 物理地址 | 用途 |
| --- | --- |
| `0x1000`（4 KiB） | 第 1 级页表（占 4 KiB），程序启动前由框架清零并写入 CR3，可通过 `mmu_cr3()` 获取 |
| `0x100000`（1 MiB）起向上 | 由 `alloc_phys_page()` 顺序分配的 4 KiB 物理页，存放程序代码、数据、栈、堆与各级页表 |
| `0x4000000`（64 MiB）起向下 | 由 `alloc_huge_phys_page()` 分配的 2 MiB 物理页，仅在启用 `--huge-pages` 时使用 |
| `0x40000000`（1 GiB）起 | 经 `mmap` 映射的只读文件区域（`ROM_BASE`），独立于上述 64 MiB 内存，比如 `guest/mini-ollama` 读入的模型文件 |

`alloc_phys_page()` 与 `alloc_huge_phys_page()` 定义在 `frame/os/physpage.c` 中，两者分配的物理页均已清零且不再释放。`alloc_phys_page()` 每次返回一个 4 KiB 物理页，物理内存耗尽时返回 0。`alloc_huge_phys_page()` 从 64 MiB 顶端向下分配，每次返回一个起始地址按 2 MiB 对齐的 2 MiB 物理页，与 `alloc_phys_page()` 的分配位置相遇时返回 0；该函数由框架自行调用，你不需要在 `src/lab3/` 中调用它。

## 第一部分：页表格式（`src/lab3/pagetable.h`）

硬件侧（`mmu.c`）需要读取页表项并更新标志位，软件侧（`vm.c`）需要建立和改写页表项，两者按约定共用同一套页表格式。因此，本实验将计算下标、提取物理地址与读写页表项的四个函数放在 `src/lab3/pagetable.h` 中，供 `mmu.c`、`vm.c` 与单元测试共同调用。

模拟机器沿用 x86-64 的四级页表结构。虚拟地址的低 48 位按如下方式划分为四级页表下标与页内偏移，第 48 到 63 位不属于任何一级下标：

```
63..48 (16 位)  47..39 (9 位)   38..30 (9 位)   29..21 (9 位)   20..12 (9 位)   11..0 (12 位)
不参与索引      第 1 级下标     第 2 级下标     第 3 级下标     第 4 级下标     页内偏移
                PML4 (lvl = 3)  PDPT (lvl = 2)  PD (lvl = 1)    PT (lvl = 0)
```

下文统一称这四级页表为第 1 级到第 4 级页表，它们依次对应 x86-64 的 PML4、PDPT、PD、PT，在代码中对应的参数 `lvl` 依次为 3 到 0，比如第 3 级页表（PD）对应 `lvl` 为 1。

每一级页表占一个 4 KiB 物理页，是由 512 个 8 字节页表项组成的数组，起始物理地址按 `PAGE_SIZE`（4 KiB）对齐。单个页表项的 64 位布局如下：

```
63..52 (12 位)  51..12 (40 位)              11..0 (12 位)
不属于地址      物理地址（第 12 到 51 位）  标志位（PTE_*）
```

页表与 4 KiB 物理页的起始物理地址均按 4 KiB 对齐，低 12 位恒为 0，页表项的第 12 到 51 位直接保存该物理地址的第 12 到 51 位。页表项的第 52 到 63 位不属于物理地址，第 0 到 11 位保存标志位（常量定义在 `include/mcpu.h` 中）：

| 标志位 | 位序号 | 含义 |
| --- | --- | --- |
| `PTE_P` | 0 | 有效位，为 1 表示该表项指向的下一级页表或物理页在内存中 |
| `PTE_W` | 1 | 可写位，为 1 表示允许写入该页 |
| `PTE_U` | 2 | 用户态位，为 1 表示用户态可访问。本机器只运行用户态代码，翻译时无需检查这一位 |
| `PTE_A` | 5 | 访问位，MMU 遍历页表找到该页时置位 |
| `PTE_D` | 6 | 脏位，写访问遍历页表且表项带有 `PTE_W` 时由 MMU 置位 |
| `PTE_PS` | 7 | 页大小位，仅在第 3 级页表（PD）的表项中有效，为 1 表示该表项映射一个 2 MiB 大页（第三部分） |

第 1 级到第 3 级页表中指向下一级页表的表项统一使用 `PTE_P | PTE_W | PTE_U`。页面的实际读写权限由映射该页的表项决定，即第 4 级页表项，或映射大页的第 3 级页表项。

你需要在 `src/lab3/pagetable.h` 中实现以下四个函数：

| 函数 | 作用 |
| --- | --- |
| `pt_index(va, lvl)` | 返回虚拟地址 `va` 在第 `lvl` 级页表中的下标（0 到 511），`lvl` 从 3 到 0 依次对应第 1 级到第 4 级页表 |
| `pte_addr(entry)` | 返回页表项 `entry` 中保存的物理地址，由第 12 到 51 位给出，低 12 位标志位与第 52 到 63 位不属于该地址 |
| `pte_read(table, idx)` | 经缓存读出起始物理地址为 `table` 的页表中的第 `idx` 个页表项（0 到 511） |
| `pte_write(table, idx, entry)` | 经缓存把 `entry` 写入起始物理地址为 `table` 的页表中的第 `idx` 个页表项，其余页表项保持不变 |

页表存放在模拟机器的物理内存中，因此 `pte_read` 与 `pte_write` 必须通过实验二实现的缓存（`cache_read`、`cache_write`）按物理地址读写页表项，页表访问也随之计入缓存统计。

## 第二部分：四级页表与 TLB

第二部分实现 4 KiB 页的地址翻译、TLB 与页表映射，分属硬件侧的 `src/lab3/mmu.c` 与软件侧的 `src/lab3/vm.c`。

### 硬件侧：MMU 与 TLB（`src/lab3/mmu.c`）

`mmu.c` 模拟硬件地址翻译单元。你需要在该文件中用 `static` 变量定义 TLB 的数据结构，并实现以下三个函数：

| 函数 | 作用 |
| --- | --- |
| `mmu_translate(va, acc, pa)` | 按访问类型 `acc`（`MEM_FETCH`、`MEM_READ` 或 `MEM_WRITE`）将虚拟地址 `va` 翻译为物理地址并写入 `*pa`，成功返回 0，发生页错误时返回 -1 |
| `mmu_tlb_flush()` | 清空整个 TLB，使全部表项失效 |
| `mmu_tlb_invalidate(va)` | 仅使包含虚拟地址 `va` 的那一页在 TLB 中的表项失效，其余表项保持不变 |

`include/mcpu.h` 声明了读取页表根地址的 `mmu_cr3()`，以及三个全局计数器 `tlb_hits`、`tlb_misses` 与 `page_faults`。以下是 `mmu.c` 的规则与框架约定：

- **TLB 的结构与基本要求**：TLB 的容量、相联度与替换策略由你自行选择，只需要满足以下基本约定：刚完成翻译的页在下一次查找该页内任意地址时应当命中，并在经历 `mmu_tlb_flush`、针对该页内任意地址的 `mmu_tlb_invalidate` 或被其他页替换之前保持有效。同一页在 TLB 中最多占一个表项。TLB 初始为空，空表项不匹配任何地址。
- **查询、权限检查与页错误**：每次调用 `mmu_translate` 查询一次 TLB，计入 `tlb_hits` 或 `tlb_misses` 之一。命中时直接使用 TLB 中的映射，未命中时从 `mmu_cr3()` 出发，经缓存遍历页表。沿途任一表项缺少 `PTE_P`，或 `MEM_WRITE` 访问的页缺少 `PTE_W`，均会产生页错误，使 `page_faults` 加一并返回 -1。写权限检查同时适用于 TLB 命中与遍历页表的结果，`PTE_U` 无需检查。
- **访问位与脏位**：操作系统根据 `PTE_A` 判断一页近期是否被访问，根据 `PTE_D` 判断一页自映射以来是否被修改。遍历页表找到映射该页的表项后，该表项需置位 `PTE_A`，如果本次是 `MEM_WRITE` 且该表项带有 `PTE_W`，还需置位 `PTE_D`。因缺少 `PTE_W` 而引发页错误的写访问仅置位 `PTE_A`，`PTE_D` 保持不变。如果表项原本已经带有这次遍历需要置位的位，MMU 不应调用 `pte_write` 写回，避免产生多余的缓存写访问。遍历完成后，放入 TLB 的标志位应为更新后的值。
- **写访问命中干净页时的脏位维护**：为了保证写过的页一定带有 `PTE_D`，当 `MEM_WRITE` 在 TLB 中找到对应页、且该表项带有 `PTE_W` 但缺少 `PTE_D` 时，比如程序先读后写同一页，这次查询按 TLB 缺失处理并计入 `tlb_misses`。此时 MMU 重新遍历页表，在内存中置位 `PTE_D` 并更新对应的 TLB 表项。如果 `MEM_WRITE` 找到的 TLB 表项缺少 `PTE_W`，则仍计入 `tlb_hits`，并直接产生页错误。
- **TLB 与页表的一致性**：TLB 只保存遍历页表得到的有效翻译（沿途表项均带有 `PTE_P`），因此为原本未映射的页建立映射时，不需要调用 `mmu_tlb_invalidate` 或 `mmu_tlb_flush`。软件改写原本带有 `PTE_P` 的表项后，TLB 中可能残留旧翻译，此时由软件负责清理：修改单页后调用 `mmu_tlb_invalidate(va)`，修改多页后可以调用一次 `mmu_tlb_flush()`。通过 `mmu_set_cr3` 修改页表根时，框架同样会调用 `mmu_tlb_flush()` 清空整个 TLB。
- **程序开始运行时 TLB 为空**：框架装载程序时通过 `mmu_translate` 查找各页的物理页，这些查找会在 TLB 中留下表项。为了使 `--stats` 只统计程序自身的访存，`frame/main.c` 在程序开始运行之前调用 `mmu_tlb_flush()` 清空 TLB，缓存也从空开始。这一次清空是 mini-cpu 为统计设置的约定，Linux 中没有对应的操作。

下表汇总了 `mmu_translate` 在各种情形下的约定结果：

| 情形 | TLB 计数 | 是否遍历页表 | 标志位与 TLB 更新 | 返回值 |
| --- | --- | --- | --- | --- |
| TLB 中有该页，`MEM_FETCH` 或 `MEM_READ` | `tlb_hits` 加一 | 否 | 无 | 0 |
| TLB 中有该页，`MEM_WRITE`，有 `PTE_W` 且有 `PTE_D` | `tlb_hits` 加一 | 否 | 无 | 0 |
| TLB 中有该页，`MEM_WRITE`，有 `PTE_W` 且无 `PTE_D` | `tlb_misses` 加一 | 是 | 置位 `PTE_A` 与 `PTE_D`，更新 TLB | 0 |
| TLB 中有该页，`MEM_WRITE`，无 `PTE_W` | `tlb_hits` 加一 | 否 | 无 | -1，`page_faults` 加一 |
| TLB 中无该页，沿途存在缺少 `PTE_P` 的表项 | `tlb_misses` 加一 | 是 | 无 | -1，`page_faults` 加一 |
| TLB 中无该页，找到映射页且权限满足 | `tlb_misses` 加一 | 是 | 置位 `PTE_A`（`MEM_WRITE` 还置位 `PTE_D`），填入 TLB | 0 |
| TLB 中无该页，找到映射页，`MEM_WRITE` 且无 `PTE_W` | `tlb_misses` 加一 | 是 | 仅置位 `PTE_A`，`PTE_D` 保持不变，填入 TLB | -1，`page_faults` 加一 |

注：表中“置位”均遵守前文约定，若内存中的表项原本已带有对应位，则不再调用 `pte_write` 写回。

这三个函数的完整约定见 `include/mcpu.h` 中 `mmu_translate`、`mmu_tlb_flush` 与 `mmu_tlb_invalidate` 的注释。

### 软件侧：页表映射（`src/lab3/vm.c`）

`vm.c` 模拟操作系统建立页表的软件逻辑。程序启动前映射代码、数据与栈，运行中通过 `brk` 扩展堆、通过 `mmap` 映射只读文件，都会调用 `vm_map(va, pa, flags)`。在第二部分中，你需要在 `src/lab3/vm.c` 中实现 `vm_map`，约定如下：

- **中间页表（第 1 级到第 3 级）**：成功返回 0 时，从 `mmu_cr3()` 出发沿各级页表能够到达 `va` 对应的第 4 级页表。沿途原本缺少 `PTE_P` 的表项需指向由 `alloc_phys_page()` 新分配的页表，标志位设为 `PTE_P | PTE_W | PTE_U`。沿途原本已带有 `PTE_P` 的表项保持不变，只在缺少页表时分配新页。
- **第 4 级页表**：成功返回 0 时，`va` 对应的表项记录从 `va` 所在的虚拟页到 `pa` 所在的物理页的映射。这个表项的地址部分是该物理页的起始地址，`pa` 的低 12 位是页内偏移，不写入表项。标志位部分是参数 `flags` 中的各位，并且一定带有 `PTE_P`。表项原来的地址与标志位都不保留。这张页表中的其他表项保持不变。
- **返回值**：映射成功返回 0。需要新页表而 `alloc_phys_page()` 返回 0（物理内存耗尽）时，返回 -1。
- **TLB 职责**：`vm_map` 仅修改页表。程序启动前的映射、`brk` 与 `mmap` 映射的页原本均未映射，TLB 中没有它们的翻译，因此之后无需 flush TLB。如果调用者用 `vm_map` 改写了原本带有 `PTE_P` 的表项，需要由调用者在 `vm_map` 返回后自行调用 `mmu_tlb_invalidate`。
- **调用前提**：框架传给 `vm_map` 的 `va` 均不落在已映射的大页内。

`vm_map` 的完整约定见 `include/mcpu.h` 中的注释。

## 第三部分：2 MiB 大页（`src/lab3/mmu.c`、`src/lab3/vm.c`）

TLB 的表项数较少，一个表项只保存一个页的翻译，因此 TLB 能覆盖的内存大小等于表项数乘以页大小，比如 `guest/stride` 会依次访问一个 8 MiB 数组中的 2048 个 4 KiB 页，远超常见 TLB 的表项数，结果是每次访问都在 TLB 中缺失。Linux 除了 4 KiB 页，还另外支持 2 MiB 的大页——一个 TLB 表项即可覆盖一个大页的 2 MiB，是 4 KiB 页的 512 倍。

### 大页的页表项

第 3 级页表（PD，代码中 `lvl` 为 1）的表项中 `PTE_PS` 为 1 时，该表项直接给出一个 2 MiB 物理页的起始地址，翻译在第 3 级结束，少读一级页表。此时虚拟地址的低 21 位是大页内偏移：

```
63..48 (16 位)  47..39 (9 位)   38..30 (9 位)   29..21 (9 位)   20..0 (21 位)
不参与索引      第 1 级下标     第 2 级下标     第 3 级下标     大页内偏移
                PML4 (lvl = 3)  PDPT (lvl = 2)  PD (lvl = 1)
```

物理地址的低 21 位直接取自虚拟地址，因此 2 MiB 物理页必须按 2 MiB 对齐，由 512 个连续的 4 KiB 物理页组成。表项的第 12 到 51 位保存这个起始地址，其中第 12 到 20 位为 0，因此 `pte_addr` 可以直接复用，无需修改。mini-cpu 只支持 2 MiB 大页，其余各级页表项的第 7 位没有意义。

### MMU 对大页的处理

在 `src/lab3/mmu.c` 中，你需要按以下规则扩展大页支持：

- **大页表项的翻译**：第 3 级表项同时带有 `PTE_P` 与 `PTE_PS` 时，翻译在这一级结束，该表项就是映射 `va` 的表项。`PTE_W` 检查以及 `PTE_A`、`PTE_D` 的置位规则均作用于该表项，物理地址由它保存的大页起始地址与 `va` 的低 21 位（大页内偏移）组成。如果第 3 级表项缺少 `PTE_P`，即使带有 `PTE_PS`，也是无效表项并产生页错误。
- **两种大小的 TLB 表项**：TLB 表项需要记录页的大小（`PAGE_SIZE` 或 `HUGE_PAGE_SIZE`）：一个大页在 TLB 中占一个表项，填入后，访问该 2 MiB 范围内的任意 4 KiB 页都命中这个表项，边界之外的相邻地址则不会命中。写访问命中带有 `PTE_W` 且缺少 `PTE_D` 的大页表项时，同样按 TLB 缺失处理并重新遍历页表。
- **失效与清空**：`mmu_tlb_invalidate(va)` 使包含 `va` 的表项失效，无论该表项映射的是 4 KiB 页还是 2 MiB 大页，且 `va` 可以是大页内的任意地址。`mmu_tlb_flush()` 需要清空全部表项，涵盖两种页大小。

### 建立大页映射

你需要在 `src/lab3/vm.c` 中实现 `vm_map_huge(va, pa, flags)`，约定如下：

- **第 1、2 级页表**：按 `vm_map` 的规则补齐沿途缺少的页表。需要新页表而 `alloc_phys_page()` 返回 0 时返回 -1。
- **第 3 级页表**：`va` 对应的表项保存 `pa`、给定的 `flags`、`PTE_P` 与 `PTE_PS`，直接覆盖原有内容。其余表项保持不变。
- **TLB 职责**：与 `vm_map` 相同，`vm_map_huge` 仅修改页表。
- **调用前提**：框架保证传入的 `va` 与 `pa` 均为 `HUGE_PAGE_SIZE`（2 MiB）的倍数，且该 2 MiB 区域内没有已映射的 4 KiB 页，因此第 3 级表项不会指向现有的第 4 级页表。

### `--huge-pages` 选项与效果

运行 `./mini-cpu --huge-pages 程序` 时，框架会在三处尝试使用大页：程序启动前映射代码与数据（`frame/os/loader.c`）、`brk` 扩展堆与 `mmap` 映射文件（`frame/os/sysbase.c`）。每次映射时，只要映射范围内存在起始地址按 2 MiB 对齐、且完整落在该范围内的 2 MiB 区间，框架就用一个大页映射它，其余的页仍由 `vm_map` 逐页映射。其中，程序启动前的映射与 `brk` 通过 `alloc_huge_phys_page()` 获取 2 MiB 物理页（若已耗尽则回退为 `vm_map` 逐页映射），`mmap` 则使用文件在 `0x40000000` 起的对应部分。栈的大小只有 256 KiB，因此不使用大页。`brk` 每次只检查本次新增的页，因此如果每次扩展不足 2 MiB，不会使用大页。

无论是否启用 `--huge-pages`，被映射的虚拟页及其权限完全相同，因此程序的输出、执行的指令数与总地址翻译次数保持不变，变化的只有 TLB 命中数与缺失数的分布，以及遍历页表引起的缓存访问次数。作为参考，使用 64 项全相联加 LRU 替换的参考实现运行 `guest/stride` 时，结果如下：

```
$ ./mini-cpu --stats guest/stride
sum = 4196352
insns 75997  syscalls 3  exit 0
tlb   hits 76014  misses 8197  page faults 0
cache accesses 145725  hits 136714  misses 9011  hit rate 93.82%  writebacks 2335
dram  line reads 9011  line writes 2335

$ ./mini-cpu --huge-pages --stats guest/stride
sum = 4196352
insns 75997  syscalls 3  exit 0
tlb   hits 84199  misses 12  page faults 0
cache accesses 110933  hits 102692  misses 8241  hit rate 92.57%  writebacks 2054
dram  line reads 8241  line writes 2054
```

该程序的数组位于 `.bss` 中，起始地址按 2 MiB 对齐，占 4 个大页。程序共遍历数组四遍（第 1 遍读，第 2 遍写，后两遍再读）。未启用大页时，四遍访问 2048 个 4 KiB 页每次都在 TLB 中缺失，数组部分共缺失 8192 次（加上其余页共 8197 次）。启用大页后，第 1 遍读为 4 个大页各缺失 1 次，第 2 遍写为置位 `PTE_D` 再为每个大页重新遍历 1 次，后两遍读全部命中，数组部分共缺失 8 次（加上其余页共 12 次），遍历页表的缓存访问次数也随之减少。运行 `guest/stride heap` 会把数组放在 `brk` 扩展的堆中，TLB 缺失次数同样从 8197 次减少到 12 次。

## 运行与调试

你可以使用以下命令编译并运行客户机程序，观察 TLB 统计信息（尚未实现的函数会通过 `todo` 在 stderr 上打印提示并以状态 3 退出）：

```bash
make LAB=3
./mini-cpu --stats guest/matmul
./mini-cpu --stats guest/stride
./mini-cpu --huge-pages --stats guest/stride
```

从实验三开始，`--stats` 会在 `insns` 一行之后增加 `tlb` 统计行，报告 TLB 命中数、缺失数与页错误次数。由于 TLB 的容量、相联度与替换策略由你自行设计，命中数与缺失数可能与参考实现不同，但两者之和（总地址翻译次数）以及程序的输出和指令数保持不变，比如使用 64 项全相联加 LRU 替换的参考实现运行 `guest/matmul` 时，结果为 `tlb   hits 245535  misses 8  page faults 0`。

此外，你可以运行 `./mini-cpu guest/deep`（栈溢出）与 `./mini-cpu guest/readonly`（向只读代码页写入）来检查页错误与写保护行为，两者都应当在预期位置产生页错误并退出。调试地址翻译与缓存访问计数时，还可以配合 `--memtrace` 选项输出访存轨迹（用法见 [`../../README.md`](../../README.md)）。

### 单元测试

在所有函数全部完成之前，你可以使用 `make LAB=3` 一并编译出的 `mini-unit` 分组测试。五个测试组分别检查 `pagetable.h`、`mmu.c`、`vm_map`、`mmu.c` 的大页支持与 `vm_map_huge`。后四组依赖 `pagetable.h` 的四个函数，因此在 `pagetable` 组通过之后才能通过。`vm` 与 `vm-huge` 两组独立于 `mmu.c`，直接读出 `vm.c` 建立的页表加以检查：

```bash
./mini-unit pagetable  # 测试 pt_index、pte_addr、pte_read 与 pte_write
./mini-unit mmu        # 测试 mmu_translate、mmu_tlb_flush 与 mmu_tlb_invalidate
./mini-unit vm         # 测试 vm_map
./mini-unit mmu-huge   # 测试大页的 mmu_translate、mmu_tlb_invalidate 与 mmu_tlb_flush
./mini-unit vm-huge    # 测试 vm_map_huge
```

## 评测

```bash
make check                 # 完整评测（含源文件检查与随机种子）
sh tests/lab3/run.sh       # 仅运行实验三的测试项
```

`tests/lab3/run.sh` 满分 100 分，评测项目按三个部分排列，每个部分的项目之前有一行以 `--` 开头的标题：

| 部分 | 分值 | 项目 | 评测内容 |
| --- | --- | --- | --- |
| 第一部分 | 10 | `unit: pt_index, pte_addr, pte_read, pte_write` | `./mini-unit pagetable` 全部通过 |
| 第二部分 | 20 | `unit: mmu_translate, mmu_tlb_flush, mmu_tlb_invalidate` | `./mini-unit mmu` 全部通过 |
| 第二部分 | 10 | `unit: vm_map` | `./mini-unit vm` 全部通过 |
| 第二部分 | 5 | `programs: output and instruction counts unchanged` | 常见客户机程序的输出与指令数保持不变 |
| 第二部分 | 5 | `translations: hits + misses, no page faults` | 正常程序的总地址翻译次数正确且无页错误 |
| 第二部分 | 5 | `TLB: matmul has fewer than 32 misses` | `guest/matmul` 的 TLB 缺失次数少于 32 次，验证 TLB 生效 |
| 第二部分 | 5 | `page faults: past the stack, store to a read-only page` | `guest/deep` 与 `guest/readonly` 在正确位置产生页错误 |
| 第二部分 | 10 | `tinytf: random seed, output and translations` | 随机种子运行 `guest/tinytf`，输出与总地址翻译次数正确 |
| 第三部分 | 10 | `unit: mmu_translate, mmu_tlb_invalidate with huge pages` | `./mini-unit mmu-huge` 全部通过 |
| 第三部分 | 5 | `unit: vm_map_huge` | `./mini-unit vm-huge` 全部通过 |
| 第三部分 | 10 | `huge-pages: output, instruction counts and translations unchanged` | 启用 `--huge-pages` 时，各程序的输出、指令数、总地址翻译次数与页错误位置保持不变 |
| 第三部分 | 5 | `huge-pages: stride has a tenth of the TLB misses` | `guest/stride` 与 `guest/stride heap` 启用 `--huge-pages` 时的 TLB 缺失次数不超过未启用时的十分之一 |

如果第一部分未取得满分，评测会跳过第二、三部分的全部项目，每项打印 `SKIP` 并计 0 分，比如 `pte_addr` 误保留了第 63 位时实验三的输出如下：

```
-- part 1: pagetable.h, 10 points
FAIL   0/10  unit: pt_index, pte_addr, pte_read, pte_write
        | pagetable: pte_addr(0x8000000012345007), bit 63 set, is 0x8000000012345000, expected 0x12345000
        | pagetable: pte_addr(0xffffffffffffffff), every bit set, is 0x800ffffffffff000, expected 0xffffffffff000
        | pagetable: 97 checks, 2 failed
-- part 2: mmu.c and vm_map, page tables and the TLB, 60 points
        | part 1 did not get full marks: the items after it are skipped and score 0 until it does
SKIP   0/20  unit: mmu_translate, mmu_tlb_flush, mmu_tlb_invalidate
SKIP   0/10  unit: vm_map
SKIP   0/5   programs: output and instruction counts unchanged
SKIP   0/5   translations: hits + misses, no page faults
SKIP   0/5   TLB: matmul has fewer than 32 misses
SKIP   0/5   page faults: past the stack, store to a read-only page
SKIP   0/10  tinytf: random seed, output and translations
-- part 3: huge pages in mmu.c and vm_map_huge, 30 points
SKIP   0/10  unit: mmu_translate, mmu_tlb_invalidate with huge pages
SKIP   0/5   unit: vm_map_huge
SKIP   0/10  huge-pages: output, instruction counts and translations unchanged
SKIP   0/5   huge-pages: stride has a tenth of the TLB misses
lab 3 score 0/100
```

评测时还有三项注意事项：

- **随机种子**：部分测试项使用随机参数，你可以用 `make check` 首行打印的种子通过 `SEED=种子 make check` 复现。单独运行 `sh tests/lab3/run.sh` 不会打印种子，也不会执行源文件检查。
- **页表遍历检查**：除单元测试外，其余测试项还会检查地址翻译确实经缓存遍历了模拟机器物理内存中的页表（从 `mmu_cr3()` 出发读取），不能用宿主机上的数据结构替代页表。
- **源文件检查**：`make check` 运行前会执行 `tests/srccheck.sh`，检查源文件使用的符号（规则见 [`../../README.md`](../../README.md) 的“源文件检查”）。除 `libc` 一行列出的库函数与 `src/lab3/` 内自行定义的名字外，你在实验三中只能使用 `tests/symbols.txt` 中 `lab3` 一行列出的框架符号：`cache_read`、`cache_write`、`alloc_phys_page`、`mmu_cr3`、`tlb_hits`、`tlb_misses` 与 `page_faults`（不含 `dram_ptr` 与 `alloc_huge_phys_page`）。`pagetable.h` 中的函数会随包含它的 `mmu.c` 与 `vm.c` 一起编译和检查。

## 附：与本实验相关的文件

| 文件 | 作用 |
| --- | --- |
| `src/lab3/pagetable.h` | 需要实现的页表格式：`pt_index`、`pte_addr`、`pte_read`、`pte_write`，由 `mmu.c` 与 `vm.c` 共用 |
| `src/lab3/mmu.c` | 需要实现的硬件侧代码：TLB、`mmu_translate`、`mmu_tlb_flush` 与 `mmu_tlb_invalidate` |
| `src/lab3/vm.c` | 需要实现的软件侧代码：`vm_map` 与 `vm_map_huge` |
| `include/mcpu.h` | 除 `pagetable.h` 外本实验各函数的接口声明、标志位常量、`HUGE_PAGE_SIZE`、框架辅助函数与完整约定注释 |
| `frame/cpu/cr3.c` | 页表根寄存器读写函数 `mmu_cr3`、`mmu_set_cr3` 与 MMU 计数器定义 |
| `frame/cpu/mem.c` | CPU 访存单元：先按页调用 `mmu_translate`，再按缓存行访问缓存 |
| `frame/os/physpage.c` | 物理页分配函数 `alloc_phys_page` 与 2 MiB 物理页分配函数 `alloc_huge_phys_page` |
| `frame/os/loader.c` | 程序装载代码：映射代码、数据与栈，调用 `vm_map`（启用 `--huge-pages` 时还调用 `vm_map_huge`）与 `mmu_translate` |
| `frame/os/sysbase.c` | 系统调用实现：其中 `brk` 与 `mmap` 调用 `vm_map`（启用 `--huge-pages` 时还调用 `vm_map_huge`） |
| `frame/os/copy.c` | 系统调用缓冲区复制函数 `guest_read`、`guest_write`，按缓存行调用 `frame/cpu/mem.c` |
| `frame/main.c` | 主程序：解析 `--huge-pages` 等选项，在程序启动前调用 `mmu_tlb_flush` 并重置计数器，结束时输出 `--stats` |
| `guest/stride.c` | 依次访问 8 MiB 数组中每一页的客户机程序，用于比较是否启用大页时的 TLB 缺失次数 |
| `frame/cpu/pagemap.c` | 本实验之前硬件侧的替代实现，可作为 `mmu.c` 的接口参考 |
| `frame/os/pagemap.c` | 本实验之前软件侧的替代实现，可作为 `vm.c` 的接口参考 |
