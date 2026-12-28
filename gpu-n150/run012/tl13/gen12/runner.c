/* SPDX-License-Identifier: MIT */
#include <stdio.h>
#include <stdlib.h>
/* Trap-only linker endpoints. GMD-ID platforms are skipped before IP reads. */
unsigned int drm_debug;
void lkpi_drm_vprintk(void) { abort(); }
void lkpi_warn(void) { abort(); }
void pci_iomap_range(void) { abort(); }
void pci_iounmap(void) { abort(); }
void lkpi_dev_dip(void) { abort(); }
void display_case(unsigned idx, unsigned id, unsigned a, unsigned b,
    unsigned g, unsigned m)
{
	printf("%u %u %u %u %u %u\n",idx,id,a,b,g,m);
}
extern int inspect(int);
int main(int argc, char **argv)
{
	if (argc != 2 || argv[1][1] || (argv[1][0] != '0' && argv[1][0] != '1'))
		return 2;
	return inspect(argv[1][0] == '1');
}
