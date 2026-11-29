/* Report the memory of this process at three moments: at the start,
 * after malloc(1 GiB), and after writing to the first 256 MiB.
 *   virtual   size of the address ranges the process may use
 *   resident  physical memory the process occupies
 *   faults    page faults since the start */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>

static long faults_at_start;

static long page_faults(void)
{
    struct rusage usage;
    getrusage(RUSAGE_SELF, &usage);
    return usage.ru_minflt + usage.ru_majflt;
}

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
    char *buffer = malloc(gib);
    report("after malloc(1 GiB)");
    memset(buffer, 1, gib / 4);
    report("after writing 256 MiB");
    free(buffer);
    return 0;
}
