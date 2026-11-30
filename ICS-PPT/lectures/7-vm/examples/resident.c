/* Report the memory of this process at three moments: at the start, after
 * malloc(1 GiB), and after writing to the first 256 MiB of that memory.
 * Each report is one line of three numbers:
 *   virtual   the virtual memory size: the total size of the virtual
 *             addresses the process may use, accessed or not
 *             (VmSize in /proc/self/status)
 *   resident  the resident set size (RSS): the total size of the virtual
 *             pages of the process that have a physical page, that is, the
 *             physical memory the process occupies (VmRSS)
 *   faults    the page faults since the start, minor and major faults
 *             together (getrusage)
 * The two sizes are printed in MiB, rounded down. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>

static long faults_at_start;

/* Page faults of this process so far. The kernel counts the two kinds
 * apart: ru_minflt counts the faults served without reading the disk
 * (minor faults), ru_majflt those that read a page from the disk (major
 * faults). */
static long page_faults(void)
{
    struct rusage usage;
    getrusage(RUSAGE_SELF, &usage);
    return usage.ru_minflt + usage.ru_majflt;
}

/* Print one report. /proc/self/status is a text file that the kernel writes
 * when it is read, one field per line, such as "VmSize:   2580 kB". The
 * loop keeps the numbers of the two lines it needs, in kB. */
static void report(const char *moment)
{
    char line[128];
    long virtual_kb = 0, resident_kb = 0;
    FILE *status = fopen("/proc/self/status", "r");
    while (fgets(line, sizeof line, status)) {
        sscanf(line, "VmSize: %ld", &virtual_kb);
        sscanf(line, "VmRSS: %ld", &resident_kb);
    }
    fclose(status);
    printf("%-22s virtual %5ld MiB   resident %4ld MiB   faults %6ld\n",
           moment, virtual_kb / 1024, resident_kb / 1024,
           page_faults() - faults_at_start);
}

int main(void)
{
    size_t gib = (size_t)1 << 30;
    faults_at_start = page_faults();
    report("start");

    /* Request 1 GiB. The kernel records the new virtual addresses as usable
     * and gives them no physical pages: the virtual size grows by 1 GiB and
     * the resident size stays. malloc itself writes only a few bytes at the
     * start of the memory, one page. */
    char *buffer = malloc(gib);
    report("after malloc(1 GiB)");

    /* Write the first 256 MiB, 65536 pages of 4 KiB. The first write to
     * each page causes a page fault, and the handler gives the page a
     * physical page without reading the disk, a minor fault, so the
     * resident size grows by 256 MiB. The other 768 MiB are never written
     * and get no physical page. Where transparent huge pages are on for
     * this memory (/sys/kernel/mm/transparent_hugepage/enabled), one fault
     * can map 2 MiB and the count of faults is smaller. */
    memset(buffer, 1, gib / 4);
    report("after writing 256 MiB");
    free(buffer);
    return 0;
}
