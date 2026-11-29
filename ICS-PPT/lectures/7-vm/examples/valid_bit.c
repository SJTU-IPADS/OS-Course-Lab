/* Two pages whose valid bit is 0: a page of memory the program requested
 * but has not accessed, and the page of address 0 (the null pointer), which
 * the program never requested. The program writes one byte to each. */
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

/* Valid bit of the page that holds address: bit 63 ("page present") of the
 * page's 64-bit entry in /proc/self/pagemap, one entry per 4096-byte page.
 * A process without privileges can read this bit, only the physical page
 * number is zeroed for it (kernel documentation, admin-guide/mm/pagemap.rst).
 * Outside the memory of the process the whole entry is 0
 * (pagemap_pte_hole() in fs/proc/task_mmu.c). */
static int valid_bit(const void *address)
{
    uint64_t entry = 0;
    int fd = open("/proc/self/pagemap", O_RDONLY);
    pread(fd, &entry, sizeof entry, (uintptr_t)address / 4096 * sizeof entry);
    close(fd);
    return entry >> 63;
}

int main(void)
{
    size_t gib = (size_t)1 << 30;
    char *requested = (char *)malloc(gib) + gib / 2;   /* middle of 1 GiB */
    /* Linux lets no process map memory below vm.mmap_min_addr (mm/Kconfig,
     * DEFAULT_MMAP_MIN_ADDR, at least 4096), so page 0 is never requested. */
    char *null_pointer = NULL;

    printf("requested, not accessed  valid bit %d\n", valid_bit(requested));
    printf("NULL, never requested    valid bit %d\n", valid_bit(null_pointer));
    *requested = 1;
    printf("write to requested page  done, valid bit %d\n", valid_bit(requested));
    printf("write to NULL\n");
    fflush(stdout);                 /* the next line ends the process */
    *null_pointer = 1;
    printf("write to NULL            done\n");
    return 0;
}
