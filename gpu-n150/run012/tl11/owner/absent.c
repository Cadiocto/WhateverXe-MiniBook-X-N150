
/* The generic PCI fixtures must never consult a vgatext binding. */
void *ddi_get_driver_private(dev_info_t *d)
{
    __builtin_trap();
}
