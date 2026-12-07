/*
 * CHUWI MiniBook X N150 — illumos native I2C client adapter.
 *
 * The adapter maps the Phase G HID wire operation shape onto the versioned
 * illumos raw client transfer API. It supports the exact message forms used
 * by tp_ihid_wire: one read/write, write+repeated-start+read, and write plus
 * NOSTART continuation (coalesced into one write). Other message sequences
 * fail closed instead of being silently approximated.
 */
#ifndef TP_IHID_ILLUMOS_ADAPTER_H
#define TP_IHID_ILLUMOS_ADAPTER_H

#include "tp_ihid_wire.h"

#include <sys/i2c/client.h>

typedef struct tp_ihid_illumos_bus {
    i2c_client_t *client;
    uint16_t address7;
} tp_ihid_illumos_bus_t;

int tp_ihid_illumos_bus_init(tp_ihid_illumos_bus_t *bus,
    i2c_client_t *client, uint16_t address7);
void tp_ihid_illumos_bus_ops_init(tp_ihid_illumos_bus_t *bus,
    tp_ihid_bus_ops_t *ops);
int tp_ihid_illumos_transfer(void *context, uint16_t address7,
    const tp_ihid_message_t *messages, size_t message_count);

#endif /* TP_IHID_ILLUMOS_ADAPTER_H */
