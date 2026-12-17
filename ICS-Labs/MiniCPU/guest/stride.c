/* Reads and writes one int in each page of an array of 8 MiB, one page
 * after another, in four passes.
 *
 *     mini-cpu guest/stride [heap]
 *
 * The array spans 2048 pages of 4 KiB, far more pages than a TLB has
 * entries, and each access goes to the page after the one before, so with
 * pages of 4 KiB every access to the array misses in the TLB. The array
 * starts at a multiple of 2 MiB and fills four huge pages of 2 MiB: with
 * mini-cpu --huge-pages it takes four entries of the TLB. The first pass
 * reads the pages, the second writes them, the last two read them again.
 * The output is the total of what the reads found.
 *
 * The array is in .bss, or with the argument heap in memory that brk
 * adds: 2 MiB more than the array, of which the array takes the part from
 * the first multiple of 2 MiB on. */
#include "mini.h"

#define PAGE_BYTES 4096
#define HUGE_BYTES (2 << 20)
#define PAGES      2048
#define PASSES     4

typedef int page_ints[PAGE_BYTES / sizeof(int)];

static page_ints pages[PAGES] __attribute__((aligned(HUGE_BYTES)));

int guest_main(int argc, char **argv)
{
    page_ints *array = pages;
    if (argc > 1 && argv[1][0] == 'h') {
        char *lo = (char *)brk(0);              /* query the current break */
        char *hi = (char *)brk(lo + PAGES * PAGE_BYTES + HUGE_BYTES);
        if (hi < lo + PAGES * PAGE_BYTES + HUGE_BYTES) {
            puts("brk returned too little memory\n");
            return 1;
        }
        unsigned long start = ((unsigned long)lo + HUGE_BYTES - 1) & ~(unsigned long)(HUGE_BYTES - 1);
        array = (page_ints *)start;
    }
    long total = 0;
    for (int pass = 0; pass < PASSES; ++pass)
        for (int page = 0; page < PAGES; ++page) {
            if (pass == 1)
                array[page][0] = page + 1;
            else
                total += array[page][0];
        }
    puts("sum = ");
    putint(total);
    return 0;
}
