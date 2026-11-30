/* Print the address and the value of one global variable.
 * vm1.c is the same program with val1 = 1. */
#include <stdio.h>
#include <unistd.h>

int val2 = 2;

int main(void)
{
    printf("val2 addr: %p, value: %d\n",
           &val2, val2);
    sleep(1);           /* keep running */
    return 0;
}
