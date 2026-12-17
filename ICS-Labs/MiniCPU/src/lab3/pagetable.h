/* Lab 3: the format of the page tables, the part that hardware and
 * software share.
 *
 * The low 48 bits of a virtual address are split as on x86-64:
 *
 *     47..39  PML4 index     38..30  PDPT index    29..21  PD index
 *     20..12  PT index       11..0   page offset
 *
 * Bits 63..48 of a virtual address belong to no index. Level 3 is the
 * PML4, level 2 the PDPT, level 1 the PD and level 0 the PT.
 *
 * Each level is a 4 KiB table at a physical address that is a multiple
 * of PAGE_SIZE: an array of 512 eight-byte entries, entry 0 first. An
 * entry is laid out as
 *
 *     63..52  not part of the address    51..12  physical address
 *     11..0   flags (PTE_* in mcpu.h)
 *
 * Bits 51..12 hold the physical address of the next table or of the
 * physical page, a multiple of PAGE_SIZE, whose low 12 bits are therefore
 * 0. An entry of the PD that maps a huge page (PTE_PS, part 3) holds the
 * address of the huge physical page in the same bits; it is a multiple of
 * HUGE_PAGE_SIZE, so bits 20..12 are 0.
 *
 * Who uses these functions: the MMU of mmu.c reads entries to walk the
 * tables and writes the entry where a walk ends, to set PTE_A and PTE_D;
 * the software of vm.c reads and writes entries to build the tables; the
 * checks of mini-unit build and read tables with them as well. mmu.c and
 * vm.c depend on them, so they are part 1 of the lab.
 *
 * The tables live in guest physical memory, so pte_read and pte_write
 * reach an entry through the cache of lab 2 (cache_read and cache_write),
 * like every other access to guest memory. Do not reach the tables with
 * dram_ptr: the cache holds lines of memory, so a write that bypasses the
 * cache is not seen by a read through it, and the other way round.
 *
 * The functions are static inline: every file that includes this header
 * gets its own copy, which the compiler can expand at each call.
 */
#ifndef PAGETABLE_H
#define PAGETABLE_H

#include "mcpu.h"

/* The index of va in the table of level lvl, from 3 (PML4) down to 0
   (PT): a number from 0 to 511. */
static inline unsigned pt_index(uint64_t va, int lvl)
{
    /* TODO: the index that the layout of a virtual address above gives. */
    (void)va; (void)lvl;
    todo("pt_index");
}

/* The physical address that entry holds, where the layout of an entry
   above places it. The flags and bits 63..52 are no part of it. */
static inline uint64_t pte_addr(uint64_t entry)
{
    /* TODO: the address part of entry, as stated above. */
    (void)entry;
    todo("pte_addr");
}

/* Entry idx of the table at physical address table, read through the
   cache. */
static inline uint64_t pte_read(uint64_t table, unsigned idx)
{
    /* TODO: entry idx of the table, as stated above. */
    (void)table; (void)idx;
    todo("pte_read");
}

/* Write entry into entry idx of the table at physical address table,
   through the cache. The other entries of the table stay as they are. */
static inline void pte_write(uint64_t table, unsigned idx, uint64_t entry)
{
    /* TODO: entry idx of the table becomes entry, as stated above. */
    (void)table; (void)idx; (void)entry;
    todo("pte_write");
}

#endif
