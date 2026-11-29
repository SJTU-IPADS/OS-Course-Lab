/* Print the address and the value of one global variable.
 * Two processes of this program run at the same time. */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

long value;

int main(int argc, char **argv)
{
    value = atol(argv[1]);
    sleep(1);                   /* both processes are running here */
    printf("pid %d: &value = %p, value = %ld\n", getpid(), (void *)&value, value);
    return 0;
}
