/* SPDX-License-Identifier: CDDL-1.0 */
#ifndef ADLN_BUSMASTER_OWNER_H
#define ADLN_BUSMASTER_OWNER_H

#include <stdbool.h>
#include <stdint.h>

#define ADLN_PCI_COMMAND_MASTER 0x0004u

/*
 * The state describes ownership by this driver instance, not merely the
 * observed value of PCI_COMMAND_MASTER.  QUARANTINED is terminal: callers
 * must retain device resources and must not retry teardown as if ownership
 * were known.
 */
enum adln_busmaster_state {
    ADLN_BM_UNCLAIMED = 0,
    ADLN_BM_CLAIM_IN_PROGRESS,
    ADLN_BM_CLAIMED,
    ADLN_BM_RELEASE_PENDING,
    ADLN_BM_QUARANTINED
};

struct adln_busmaster_owner {
    enum adln_busmaster_state state;
    uint16_t command_at_claim;
    uint32_t transitions;
};

/*
 * Callbacks represent the checked DDI config-access transaction boundary.
 * read_command/write_command perform exactly one PCI config operation;
 * check_access must call ddi_check_acc_handle() for a FLAGERR handle and
 * return nonzero on any access fault.  For host tests it is fault-injected.
 */
struct adln_busmaster_io {
    void *context;
    bool owned_device;
    int (*read_command)(void *context, uint16_t *value);
    int (*write_command)(void *context, uint16_t value);
    int (*check_access)(void *context);
};

void adln_busmaster_owner_init(struct adln_busmaster_owner *owner);
int adln_busmaster_claim(struct adln_busmaster_owner *owner,
    const struct adln_busmaster_io *io);
int adln_busmaster_release(struct adln_busmaster_owner *owner,
    const struct adln_busmaster_io *io);

#endif /* ADLN_BUSMASTER_OWNER_H */
