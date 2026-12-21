#include <linux/pci.h>
#include "adln_stolen_memory.h"
#include "adln_illumos_pci_config_adapter.h"

#define ADLN_INTEL_VENDOR 0x8086u
#define ADLN_ALDERLAKE_N_46D4 0x46d4u

struct adln_lkpi_config_context {
	struct pci_dev *pdev;
	int access_error;
};

static int
adln_lkpi_read16(void *context, uint16_t offset, uint16_t *value)
{
	struct adln_lkpi_config_context *cfg = context;
	u16 raw = 0xffff;
	int error;

	if (cfg == NULL || cfg->pdev == NULL || value == NULL)
		return (ADLN_EINVAL);
	error = pci_read_config_word(cfg->pdev, (int)offset, &raw);
	if (error != 0) {
		cfg->access_error = error;
		return (error);
	}
	*value = (uint16_t)raw;
	return (0);
}

static int
adln_lkpi_read32(void *context, uint16_t offset, uint32_t *value)
{
	struct adln_lkpi_config_context *cfg = context;
	u32 raw = UINT32_MAX;
	int error;

	if (cfg == NULL || cfg->pdev == NULL || value == NULL)
		return (ADLN_EINVAL);
	error = pci_read_config_dword(cfg->pdev, (int)offset, &raw);
	if (error != 0) {
		cfg->access_error = error;
		return (error);
	}
	*value = (uint32_t)raw;
	return (0);
}

int
adln_illumos_pci_decode_stolen(struct pci_dev *pdev,
    uint64_t phys_addr_limit_exclusive, struct adln_range *out)
{
	struct adln_lkpi_config_context cfg;
	struct adln_pci_cfg_reader reader;
	int error;

	if (pdev == NULL || out == NULL)
		return (ADLN_EINVAL);
	out->start = out->size = out->end_exclusive = 0;
	if (pdev->vendor != ADLN_INTEL_VENDOR ||
	    pdev->device != ADLN_ALDERLAKE_N_46D4)
		return (ADLN_EINVAL);
	if (phys_addr_limit_exclusive == 0)
		return (ADLN_ERANGE);

	cfg.pdev = pdev;
	cfg.access_error = 0;
	reader.context = &cfg;
	reader.read16 = adln_lkpi_read16;
	reader.read32 = adln_lkpi_read32;
	error = adln_stolen_decode(&reader, out);
	if (error != ADLN_OK) {
		if (cfg.access_error != 0)
			return (cfg.access_error);
		return (error);
	}
	error = adln_range_validate(out, phys_addr_limit_exclusive,
	    ADLN_BSM_ALIGN);
	if (error != ADLN_OK)
		out->start = out->size = out->end_exclusive = 0;
	return (error);
}
