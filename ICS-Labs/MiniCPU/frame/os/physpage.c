/* Software: the allocator of physical pages, shared by every lab.
 *
 * Physical pages are handed out upwards from 1 MiB and never freed. The
 * first megabyte holds the root page table (0x1000) and the block device
 * ring (0x800).
 *
 * From lab 3 on, huge physical pages of HUGE_PAGE_SIZE bytes for the huge
 * pages of mini-cpu --huge-pages are handed out downwards from the top of
 * physical memory, each from a multiple of HUGE_PAGE_SIZE, and never
 * freed either. The pages of alloc_phys_page end where the huge pages
 * begin, so without --huge-pages alloc_phys_page gives the same pages as
 * before lab 3.
 */
#include <stdio.h>
#include <string.h>

#include "mcpu.h"

static uint64_t next_phys_page = 0x00100000;

#if LAB >= 3
int opt_huge_pages;

static uint64_t huge_floor = GUEST_RAM;     /* the lowest huge page handed out */

#define PHYS_TOP huge_floor
#else
#define PHYS_TOP GUEST_RAM
#endif

uint64_t alloc_phys_page(void)
{
    uint64_t phys_page = next_phys_page;
    if (phys_page + PAGE_SIZE > PHYS_TOP) {
        fprintf(stderr, "out of physical memory\n");
        return 0;
    }
    next_phys_page += PAGE_SIZE;
    /* A physical page is never accessed before it is allocated, so no
       cache line can hold it yet and clearing it directly is safe. */
    uint8_t *page = dram_ptr(phys_page, PAGE_SIZE);
    if (page)
        memset(page, 0, PAGE_SIZE);
    return phys_page;
}

#if LAB >= 3
/* No message when none is left: the caller maps pages of PAGE_SIZE
   bytes instead. */
uint64_t alloc_huge_phys_page(void)
{
    uint64_t huge_page = (huge_floor - HUGE_PAGE_SIZE) & ~(uint64_t)(HUGE_PAGE_SIZE - 1);
    if (huge_floor < HUGE_PAGE_SIZE || huge_page < next_phys_page)
        return 0;
    huge_floor = huge_page;
    /* Cleared directly, as a physical page above. */
    uint8_t *bytes = dram_ptr(huge_page, HUGE_PAGE_SIZE);
    if (bytes)
        memset(bytes, 0, HUGE_PAGE_SIZE);
    return huge_page;
}
#endif
