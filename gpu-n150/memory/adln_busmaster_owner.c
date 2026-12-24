/* SPDX-License-Identifier: CDDL-1.0 */
#include "adln_busmaster_owner.h"

#include <errno.h>
#include <stddef.h>

static void
adln_bm_transition(struct adln_busmaster_owner *owner,
    enum adln_busmaster_state state)
{
    owner->state = state;
    owner->transitions++;
}

static bool
adln_bm_io_valid(const struct adln_busmaster_io *io)
{
    return (io != NULL && io->context != NULL &&
        io->read_command != NULL && io->write_command != NULL &&
        io->check_access != NULL);
}

static int
adln_bm_read(const struct adln_busmaster_io *io, uint16_t *value)
{
    uint16_t raw = UINT16_MAX;

    if (io->read_command(io->context, &raw) != 0)
        return (-EIO);
    if (io->check_access(io->context) != 0)
        return (-EIO);
    *value = raw;
    return (0);
}

static int
adln_bm_write(const struct adln_busmaster_io *io, uint16_t value)
{
    if (io->write_command(io->context, value) != 0)
        return (-EIO);
    if (io->check_access(io->context) != 0)
        return (-EIO);
    return (0);
}

void
adln_busmaster_owner_init(struct adln_busmaster_owner *owner)
{
    if (owner == NULL)
        return;
    owner->state = ADLN_BM_UNCLAIMED;
    owner->command_at_claim = 0;
    owner->transitions = 0;
}

/*
 * Claim only when MASTER was observed clear.  If it was already set, it
 * belongs to firmware/another actor: do not claim it and do not clear it.
 * Any failed operation after starting the transaction is uncertain and
 * transitions permanently to QUARANTINED.
 */
int
adln_busmaster_claim(struct adln_busmaster_owner *owner,
    const struct adln_busmaster_io *io)
{
    uint16_t command, desired, readback;
    int error;

    if (owner == NULL || !adln_bm_io_valid(io))
        return (-EINVAL);
    if (!io->owned_device)
        return (-EPERM);
    if (owner->state == ADLN_BM_CLAIMED)
        return (0); /* idempotent; do not issue another config transaction */
    if (owner->state == ADLN_BM_QUARANTINED)
        return (-EIO);
    if (owner->state != ADLN_BM_UNCLAIMED)
        return (-EBUSY);

    adln_bm_transition(owner, ADLN_BM_CLAIM_IN_PROGRESS);
    error = adln_bm_read(io, &command);
    if (error != 0) {
        adln_bm_transition(owner, ADLN_BM_QUARANTINED);
        return (error);
    }

    if ((command & ADLN_PCI_COMMAND_MASTER) != 0) {
        /* Pre-existing MASTER is not this driver's ownership. */
        adln_bm_transition(owner, ADLN_BM_UNCLAIMED);
        return (-EBUSY);
    }

    desired = command | ADLN_PCI_COMMAND_MASTER;
    error = adln_bm_write(io, desired);
    if (error != 0) {
        adln_bm_transition(owner, ADLN_BM_QUARANTINED);
        return (error);
    }

    error = adln_bm_read(io, &readback);
    if (error != 0 ||
        (readback & ADLN_PCI_COMMAND_MASTER) == 0 ||
        (readback & (uint16_t)~ADLN_PCI_COMMAND_MASTER) !=
        (command & (uint16_t)~ADLN_PCI_COMMAND_MASTER)) {
        adln_bm_transition(owner, ADLN_BM_QUARANTINED);
        return (-EIO);
    }

    owner->command_at_claim = command;
    adln_bm_transition(owner, ADLN_BM_CLAIMED);
    return (0);
}

/*
 * The caller must first stop submission, quiesce every GT, retire/disable
 * requests and ensure no DMA-capable context remains active.  This routine
 * only verifies and clears PCI_COMMAND_MASTER; it does not quiesce hardware.
 */
int
adln_busmaster_release(struct adln_busmaster_owner *owner,
    const struct adln_busmaster_io *io)
{
    uint16_t command, desired, readback;
    int error;

    if (owner == NULL || !adln_bm_io_valid(io))
        return (-EINVAL);
    if (!io->owned_device)
        return (-EPERM);
    if (owner->state == ADLN_BM_UNCLAIMED)
        return (0); /* idempotent; never clear a bit we did not claim */
    if (owner->state == ADLN_BM_QUARANTINED)
        return (-EIO);
    if (owner->state != ADLN_BM_CLAIMED)
        return (-EBUSY);

    adln_bm_transition(owner, ADLN_BM_RELEASE_PENDING);
    error = adln_bm_read(io, &command);
    if (error != 0) {
        adln_bm_transition(owner, ADLN_BM_QUARANTINED);
        return (error);
    }

    /* Another actor may already have disabled MASTER after quiesce. */
    if ((command & ADLN_PCI_COMMAND_MASTER) == 0) {
        adln_bm_transition(owner, ADLN_BM_UNCLAIMED);
        return (0);
    }

    desired = command & (uint16_t)~ADLN_PCI_COMMAND_MASTER;
    error = adln_bm_write(io, desired);
    if (error != 0) {
        adln_bm_transition(owner, ADLN_BM_QUARANTINED);
        return (error);
    }

    error = adln_bm_read(io, &readback);
    if (error != 0 ||
        (readback & ADLN_PCI_COMMAND_MASTER) != 0 ||
        (readback & (uint16_t)~ADLN_PCI_COMMAND_MASTER) !=
        (desired & (uint16_t)~ADLN_PCI_COMMAND_MASTER)) {
        adln_bm_transition(owner, ADLN_BM_QUARANTINED);
        return (-EIO);
    }

    adln_bm_transition(owner, ADLN_BM_UNCLAIMED);
    return (0);
}
