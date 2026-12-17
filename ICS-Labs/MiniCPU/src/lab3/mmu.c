/* Lab 3: the MMU, the hardware side of four-level page tables, with a TLB.
 *
 * The tables and their entries are laid out as pagetable.h describes. The
 * software of vm.c fills the tables, and mmu_translate walks them.
 *
 * Who calls the functions of this file:
 *
 *   mmu_translate        frame/cpu/mem.c, the memory access unit of the
 *                        CPU, once for every page an access touches:
 *                        fetches, loads and stores of the guest, and the
 *                        copies of frame/os/copy.c for the system calls;
 *                        frame/os/loader.c, to find the physical page of a
 *                        page it has mapped
 *   mmu_tlb_flush        mmu_set_cr3 (frame/cpu/cr3.c), and frame/main.c
 *                        before the program starts
 *   mmu_tlb_invalidate   software that changed an entry that had PTE_P,
 *                        as with the instruction invlpg of x86
 *
 * What they use:
 *
 *   pagetable.h          pt_index, pte_read, pte_write, pte_addr, written
 *                        by you
 *   mcpu.h               mmu_cr3(), the physical address of the PML4; the
 *                        counters tlb_hits, tlb_misses and page_faults
 *                        (frame/cpu/cr3.c); PTE_PS and HUGE_PAGE_SIZE for
 *                        huge pages (part 3)
 *
 * The tables live in guest physical memory, so a walk costs up to four
 * memory accesses. pte_read and pte_write go through the cache of lab 2
 * like any other access, which makes the cost of a TLB miss part of the
 * counts of --stats. Do not reach the tables with dram_ptr: the cache
 * holds lines of memory, so a write that bypasses the cache is not seen
 * by a read through it, and the other way round.
 *
 * The TLB is the data structure of this file: define it here, as static
 * variables. mcpu.h has the contract of every function below.
 *
 * Part 2 of the lab uses pages of PAGE_SIZE bytes only. Part 3 adds huge
 * pages: an entry of level 1 with PTE_PS maps a huge page, and the TLB
 * holds pages of both sizes. The contracts in mcpu.h say what part 3 adds.
 */
#include "mcpu.h"
#include "pagetable.h"

void mmu_tlb_flush(void)
{
    /* TODO: empty the TLB, as the contract of mmu_tlb_flush in mcpu.h
     * requires. */
    todo("mmu_tlb_flush");
}

void mmu_tlb_invalidate(uint64_t va)
{
    /* TODO: remove the page that holds va from the TLB, a page of either
     * size, as the contract of mmu_tlb_invalidate in mcpu.h requires. */
    (void)va;
    todo("mmu_tlb_invalidate");
}

int mmu_translate(uint64_t va, int acc, uint64_t *pa)
{
    /* TODO: translate va as the contract of mmu_translate in mcpu.h
     * requires: the result and the page faults, the TLB and its counters,
     * PTE_A and PTE_D. The size and the replacement of the TLB are yours
     * to choose, for example 64 entries, fully associative, replaced by
     * LRU. */
    (void)va; (void)acc; (void)pa;
    todo("mmu_translate");
}
