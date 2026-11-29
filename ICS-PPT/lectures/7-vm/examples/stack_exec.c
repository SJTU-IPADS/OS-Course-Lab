/* Put a few bytes of machine code into a local array, which lives on the stack, and call them. */
#include <stdio.h>

int main(void)
{
    /* machine code of: movl $42, %eax; ret */
    unsigned char code[] = { 0xb8, 0x2a, 0x00, 0x00, 0x00, 0xc3 };
    int (*func)(void) = (int (*)(void))code;    /* func points into the stack */
    printf("func() = %d\n", func());            /* execute the bytes */
}
