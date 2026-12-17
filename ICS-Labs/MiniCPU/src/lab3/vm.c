/* Lab 3: the software side of the page tables, what the operating system
 * does with them. vm_map enters the mapping of one page into the tables,
 * vm_map_huge (part 3) the mapping of one huge page; the MMU of mmu.c
 * walks what they wrote.
 *
 * Who calls the functions of this file:
 *
 *   vm_map               frame/os/loader.c before the program runs (code,
 *                        data and stack), frame/os/sysbase.c while it runs
 *                        (brk and mmap)
 *   vm_map_huge          the same callers, only under mini-cpu --huge-pages
 *
 * What they use:
 *
 *   pagetable.h          pt_index, pte_read, pte_write, pte_addr, written
 *                        by you
 *   mcpu.h               mmu_cr3(), the physical address of the PML4;
 *                        alloc_phys_page(), a zeroed physical page;
 *                        PTE_PS and HUGE_PAGE_SIZE for huge pages (part 3)
 *
 * The tables are read and written through the cache, as in mmu.c: brk
 * calls vm_map while the program runs, when lines of the tables are
 * already cached, so a write with dram_ptr would not be seen by the walk.
 * Both functions only write entries. A caller that replaces an entry
 * that had PTE_P removes the old translation from the TLB itself. mcpu.h
 * has the contract of every function below.
 */
#include "mcpu.h"
#include "pagetable.h"

int vm_map(uint64_t va, uint64_t pa, uint64_t flags)
{
    /* TODO: enter the mapping of the page of va to pa into the page
     * tables, as the contract of vm_map in mcpu.h requires. */
    (void)va; (void)pa; (void)flags;
    todo("vm_map");
}

int vm_map_huge(uint64_t va, uint64_t pa, uint64_t flags)
{
    /* TODO (part 3): enter the mapping of the huge page at va to pa into
     * the page tables, as the contract of vm_map_huge in mcpu.h requires. */
    (void)va; (void)pa; (void)flags;
    todo("vm_map_huge");
}
