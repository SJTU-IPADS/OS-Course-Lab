/* Print the address and the value of one global variable.
 * vm2.c is the same program with val2 = 2. */
#include <stdio.h>
#include <unistd.h>

int val1 = 1;

int main(void)
{
    printf("val1 addr: %p, value: %d\n",
           &val1, val1);
    sleep(1);           /* keep running */
    return 0;
}
