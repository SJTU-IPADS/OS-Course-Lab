/* Two pages whose valid bit is 0: a page of memory the program requested
 * but has not accessed, and the page of address 0 (the null pointer), which
 * the program never requested. The program prints the valid bit of each
 * page, then writes one byte to each.
 *
 * A process cannot read its page table. The page tables are kernel data,
 * kept in pages that only the kernel may access (U/S = 0; Intel SDM,
 * Volume 3A, "Restricting Addressable Domain"). The program reads the file
 * /proc/self/pagemap instead: for each read of this file the kernel walks
 * the page table of the process and returns one 64-bit entry per virtual
 * page, in a format of its own that differs from a PTE. */
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

/* Valid bit of the page that holds address, as the kernel reports it.
 * Entry n of /proc/self/pagemap describes virtual page n, so the entry of
 * this page starts at byte address / 4096 * 8 of the file (4096-byte
 * pages, 8-byte entries). Bit 63 of the entry, "page present", is 1 when
 * the page table maps the page to a physical page, that is, when its valid
 * bit is 1. A process without privileges reads this bit, only the physical
 * page number in bits 0-54 is zeroed for it (since Linux 4.2, kernel
 * documentation admin-guide/mm/pagemap.rst). An address outside the memory
 * of the process has the entry 0 (pagemap_pte_hole() in
 * fs/proc/task_mmu.c). */
static int valid_bit(const void *address)
{
    uint64_t entry = 0;
    off_t offset = (uintptr_t)address / 4096 * sizeof entry;
    int fd = open("/proc/self/pagemap", O_RDONLY);
    if (fd < 0 || pread(fd, &entry, sizeof entry, offset) != (ssize_t)sizeof entry) {
        perror("/proc/self/pagemap");
        exit(1);
    }
    close(fd);
    return entry >> 63;
}

int main(void)
{
    size_t gib = (size_t)1 << 30;
    /* Request 1 GiB and take the byte in its middle. Its page is requested,
     * and nothing has accessed it: malloc writes only at the start. */
    char *requested = (char *)malloc(gib) + gib / 2;
    /* The null pointer is address 0. Linux lets no process without
     * privileges map memory below vm.mmap_min_addr (admin-guide/sysctl/vm.rst,
     * 4096 by DEFAULT_MMAP_MIN_ADDR in mm/Kconfig), and this program maps
     * nothing there, so page 0 is never requested. */
    char *null_pointer = NULL;

    /* Both pages have no physical page yet: valid bit 0. */
    printf("requested, not accessed  valid bit %d\n", valid_bit(requested));
    printf("NULL, never requested    valid bit %d\n", valid_bit(null_pointer));

    /* The write causes a page fault. The handler gives the page a physical
     * page, the write runs again and completes, and the valid bit is 1. */
    *requested = 1;
    printf("write to requested page  done, valid bit %d\n", valid_bit(requested));

    /* This write causes a page fault as well, and the process is ended:
     * the shell reports a Segmentation fault, and the last line is never
     * printed. */
    printf("write to NULL\n");
    fflush(stdout);                 /* print the line before the process ends */
    *null_pointer = 1;
    printf("write to NULL            done\n");
    return 0;
}
