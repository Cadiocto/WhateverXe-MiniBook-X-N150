/* SPDX-License-Identifier: CDDL-1.0 */
#include "adln_busmaster_owner.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ARRAY_SIZE(a) (sizeof (a) / sizeof ((a)[0]))
#define CHECK(x) do { if (!(x)) { \
    (void) fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #x); \
    return (1); } } while (0)

struct fake_pci {
    uint16_t command;
    unsigned int reads;
    unsigned int writes;
    unsigned int checks;
    unsigned int fail_read_at;
    unsigned int fail_write_at;
    unsigned int fail_check_at;
    bool ignore_master_write;
    bool force_master_on_clear;
    bool mutate_non_master;
};

static int
fake_read(void *context, uint16_t *value)
{
    struct fake_pci *fake = context;
    fake->reads++;
    if (fake->fail_read_at == fake->reads)
        return (-1);
    *value = fake->command;
    return (0);
}

static int
fake_write(void *context, uint16_t value)
{
    struct fake_pci *fake = context;
    fake->writes++;
    if (fake->fail_write_at == fake->writes)
        return (-1);
    if (fake->ignore_master_write &&
        (value & ADLN_PCI_COMMAND_MASTER) != 0)
        value &= (uint16_t)~ADLN_PCI_COMMAND_MASTER;
    if (fake->force_master_on_clear &&
        (value & ADLN_PCI_COMMAND_MASTER) == 0)
        value |= ADLN_PCI_COMMAND_MASTER;
    if (fake->mutate_non_master)
        value ^= 0x0100u;
    fake->command = value;
    return (0);
}

static int
fake_check(void *context)
{
    struct fake_pci *fake = context;
    fake->checks++;
    return (fake->fail_check_at == fake->checks ? -1 : 0);
}

static struct adln_busmaster_io
make_io(struct fake_pci *fake, bool owned)
{
    struct adln_busmaster_io io;
    io.context = fake;
    io.owned_device = owned;
    io.read_command = fake_read;
    io.write_command = fake_write;
    io.check_access = fake_check;
    return (io);
}

static int
claim_success_and_release_preserves_command(void)
{
    struct fake_pci f = { .command = 0x0143u };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    uint16_t non_master = (uint16_t)(f.command & ~ADLN_PCI_COMMAND_MASTER);

    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == 0);
    CHECK(owner.state == ADLN_BM_CLAIMED);
    CHECK((f.command & ADLN_PCI_COMMAND_MASTER) != 0);
    CHECK((f.command & (uint16_t)~ADLN_PCI_COMMAND_MASTER) == non_master);
    CHECK(f.reads == 2 && f.writes == 1 && f.checks == 3);

    CHECK(adln_busmaster_release(&owner, &io) == 0);
    CHECK(owner.state == ADLN_BM_UNCLAIMED);
    CHECK((f.command & ADLN_PCI_COMMAND_MASTER) == 0);
    CHECK((f.command & (uint16_t)~ADLN_PCI_COMMAND_MASTER) == non_master);
    CHECK(f.reads == 4 && f.writes == 2 && f.checks == 6);
    return (0);
}

static int
preexisting_master_is_not_claimed_or_cleared(void)
{
    struct fake_pci f = { .command = 0x0147u };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;

    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == -EBUSY);
    CHECK(owner.state == ADLN_BM_UNCLAIMED);
    CHECK(f.writes == 0 && f.command == 0x0147u);
    CHECK(adln_busmaster_release(&owner, &io) == 0);
    CHECK(f.writes == 0 && f.command == 0x0147u);
    return (0);
}

static int
foreign_wrapper_never_touches_config(void)
{
    struct fake_pci f = { .command = 0x0143u };
    struct adln_busmaster_io io = make_io(&f, false);
    struct adln_busmaster_owner owner;

    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == -EPERM);
    CHECK(adln_busmaster_release(&owner, &io) == -EPERM);
    CHECK(owner.state == ADLN_BM_UNCLAIMED);
    CHECK(f.reads == 0 && f.writes == 0 && f.checks == 0);
    return (0);
}

static int
claim_read_failure_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .fail_read_at = 1 };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    CHECK(f.writes == 0);
    CHECK(adln_busmaster_release(&owner, &io) == -EIO);
    CHECK(f.reads == 1 && f.writes == 0);
    return (0);
}

static int
claim_access_check_failure_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .fail_check_at = 1 };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    CHECK(f.writes == 0 && f.checks == 1);
    return (0);
}

static int
claim_write_failure_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .fail_write_at = 1 };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    CHECK(f.reads == 1 && f.writes == 1);
    return (0);
}

static int
claim_post_write_access_fault_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .fail_check_at = 2 };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    CHECK((f.command & ADLN_PCI_COMMAND_MASTER) != 0);
    CHECK(f.reads == 1 && f.writes == 1 && f.checks == 2);
    return (0);
}

static int
claim_readback_failure_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .fail_read_at = 2 };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    CHECK(f.writes == 1 && f.reads == 2);
    return (0);
}

static int
claim_readback_master_mismatch_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .ignore_master_write = true };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    return (0);
}

static int
claim_readback_non_master_mismatch_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .mutate_non_master = true };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    return (0);
}

static int
claim_and_release_are_idempotent_after_success(void)
{
    struct fake_pci f = { .command = 0x0143u };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    unsigned int reads, writes, checks;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == 0);
    reads = f.reads; writes = f.writes; checks = f.checks;
    CHECK(adln_busmaster_claim(&owner, &io) == 0);
    CHECK(f.reads == reads && f.writes == writes && f.checks == checks);
    CHECK(adln_busmaster_release(&owner, &io) == 0);
    reads = f.reads; writes = f.writes; checks = f.checks;
    CHECK(adln_busmaster_release(&owner, &io) == 0);
    CHECK(f.reads == reads && f.writes == writes && f.checks == checks);
    return (0);
}

static int
release_read_failure_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .fail_read_at = 3 };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == 0);
    CHECK(adln_busmaster_release(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    CHECK((f.command & ADLN_PCI_COMMAND_MASTER) != 0);
    return (0);
}

static int
release_access_check_failure_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .fail_check_at = 4 };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == 0);
    CHECK(adln_busmaster_release(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    return (0);
}

static int
release_write_failure_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .fail_write_at = 2 };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == 0);
    CHECK(adln_busmaster_release(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    CHECK((f.command & ADLN_PCI_COMMAND_MASTER) != 0);
    return (0);
}

static int
release_post_write_access_fault_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .fail_check_at = 5 };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == 0);
    CHECK(adln_busmaster_release(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    CHECK((f.command & ADLN_PCI_COMMAND_MASTER) == 0);
    return (0);
}

static int
release_readback_failure_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .fail_read_at = 4 };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == 0);
    CHECK(adln_busmaster_release(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    return (0);
}

static int
release_readback_master_mismatch_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u, .force_master_on_clear = true };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == 0);
    CHECK(adln_busmaster_release(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    return (0);
}

static int
release_readback_non_master_mismatch_quarantines(void)
{
    struct fake_pci f = { .command = 0x0143u };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == 0);
    f.mutate_non_master = true;
    CHECK(adln_busmaster_release(&owner, &io) == -EIO);
    CHECK(owner.state == ADLN_BM_QUARANTINED);
    return (0);
}

static int
externally_cleared_master_is_verified_without_second_write(void)
{
    struct fake_pci f = { .command = 0x0143u };
    struct adln_busmaster_io io = make_io(&f, true);
    struct adln_busmaster_owner owner;
    unsigned int writes;
    adln_busmaster_owner_init(&owner);
    CHECK(adln_busmaster_claim(&owner, &io) == 0);
    f.command &= (uint16_t)~ADLN_PCI_COMMAND_MASTER;
    writes = f.writes;
    CHECK(adln_busmaster_release(&owner, &io) == 0);
    CHECK(owner.state == ADLN_BM_UNCLAIMED);
    CHECK(f.writes == writes);
    return (0);
}

int
main(void)
{
    static int (*const tests[])(void) = {
        claim_success_and_release_preserves_command,
        preexisting_master_is_not_claimed_or_cleared,
        foreign_wrapper_never_touches_config,
        claim_read_failure_quarantines,
        claim_access_check_failure_quarantines,
        claim_write_failure_quarantines,
        claim_post_write_access_fault_quarantines,
        claim_readback_failure_quarantines,
        claim_readback_master_mismatch_quarantines,
        claim_readback_non_master_mismatch_quarantines,
        claim_and_release_are_idempotent_after_success,
        release_read_failure_quarantines,
        release_access_check_failure_quarantines,
        release_write_failure_quarantines,
        release_post_write_access_fault_quarantines,
        release_readback_failure_quarantines,
        release_readback_master_mismatch_quarantines,
        release_readback_non_master_mismatch_quarantines,
        externally_cleared_master_is_verified_without_second_write
    };
    size_t i;

    for (i = 0; i < ARRAY_SIZE(tests); i++) {
        if (tests[i]() != 0)
            return (1);
    }
    (void) printf("adln_busmaster_owner: %zu/%zu PASS\n",
        ARRAY_SIZE(tests), ARRAY_SIZE(tests));
    return (0);
}
