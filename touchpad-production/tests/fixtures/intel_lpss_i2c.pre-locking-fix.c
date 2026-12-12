/*
 * CDDL HEADER START
 *
 * Copyright 2026 CHUWI MiniBook X N150 touchpad driver contributors.
 *
 * This file and its contents are supplied under the terms of the
 * Common Development and Distribution License ("License").
 * CDDL HEADER END
 */
#include <sys/types.h>
#include <sys/errno.h>
#include <sys/conf.h>
#include <sys/modctl.h>
#include <sys/ddi.h>
#include <sys/sunddi.h>
#include <sys/pci.h>
#include <sys/systm.h>
#include <sys/mutex.h>
#include <sys/kmem.h>
#include <sys/cmn_err.h>
#include <sys/acpi/acpi.h>
#include <sys/acpica.h>
#include <sys/i2c/controller.h>
#include <sys/i2c/firmware.h>

#include "dw_i2c_exec.h"
#include "dw_i2c_probe.h"
#include "dw_i2c_timing.h"
#include "dw_i2c_retarget.h"
#include "tp_acpi_i2c_acpica.h"

#define LPSS_VENDOR_ID                 0x8086
#define LPSS_DEVICE_ID                 0x54eb
#define LPSS_BAR0_RNUMBER              1
#define LPSS_BAR0_MIN_SIZE              0x300

/* Intel LPSS private block: exact offsets from Linux intel-lpss.c. */
#define LPSS_PRIV_OFFSET                0x200
#define LPSS_PRIV_RESETS                0x204
#define LPSS_PRIV_RESETS_FUNC           0x3
#define LPSS_PRIV_RESETS_IDMA           (1U << 2)
#define LPSS_PRIV_REMAP_ADDR            0x240
#define LPSS_PRIV_CAPS                  0x2fc
#define LPSS_PRIV_CAPS_TYPE_MASK        0xf0
#define LPSS_PRIV_CAPS_TYPE_SHIFT       4
#define LPSS_PRIV_CAPS_TYPE_I2C         0

/* Generic DW_apb_i2c 2.02a register offsets. */
#define DW_IC_CON                       0x00
#define DW_IC_TAR                       0x04
#define DW_IC_DATA_CMD                  0x10
#define DW_IC_SS_SCL_HCNT               0x14
#define DW_IC_SS_SCL_LCNT               0x18
#define DW_IC_FS_SCL_HCNT               0x1c
#define DW_IC_FS_SCL_LCNT               0x20
#define DW_IC_RAW_INTR_STAT             0x34
#define DW_IC_INTR_MASK                 0x30
#define DW_IC_CLR_INTR                  0x40
#define DW_IC_ENABLE                    0x6c
#define DW_IC_STATUS                    0x70
#define DW_IC_ENABLE_STATUS             0x9c
#define DW_IC_SDA_HOLD                   0x7c

#define DW_IC_CON_MASTER                (1U << 0)
#define DW_IC_CON_SPEED_STD             (1U << 1)
#define DW_IC_CON_SPEED_FAST            (2U << 1)
#define DW_IC_CON_RESTART_EN            (1U << 5)
#define DW_IC_CON_SLAVE_DISABLE         (1U << 6)
#define DW_IC_TAR_10BITADDR_MASTER      (1U << 12)
#define DW_IC_ENABLE_ENABLE             (1U << 0)
#define DW_IC_ENABLE_STATUS_ENABLED     (1U << 0)
#define DW_IC_STATUS_ACTIVITY           (1U << 0)
#define DW_IC_STATUS_MST_ACTIVITY       (1U << 5)
#define DW_IC_STATUS_BUSY_MASK          (DW_IC_STATUS_ACTIVITY | \
                                         DW_IC_STATUS_MST_ACTIVITY)

#define LPSS_I2C_INPUT_CLOCK_HZ         133000000U
#define LPSS_I2C_SCL_FALL_NS            208U
#define LPSS_I2C_SDA_FALL_NS            171U
#define LPSS_I2C_SDA_HOLD_NS            42U
#define LPSS_I2C_POLL_LIMIT             20000U
#define LPSS_I2C_POLL_DELAY_US          5U
#define LPSS_I2C_MAX_XFER               DW_I2C_REQ_MAX
#define LPSS_I2C_CONTROLLER_NAME        "chuwii2c3"
#define LPSS_I2C_EXPECTED_ACPI_PATH     "\\_SB.PC00.I2C3"

/* The Intel N-Series 54EB PCI function is the BXT I2C LPSS profile. */
#define LPSS_CLOCK_PROFILE_BXT_I2C      1

static void *lpss_soft_state;

typedef struct lpss_i2c {
        dev_info_t *sc_dip;
        int sc_instance;
        ddi_acc_handle_t sc_pci_cfg;
        boolean_t sc_pci_cfg_open;
        ddi_acc_handle_t sc_reg_handle;
        caddr_t sc_regs;
        off_t sc_regs_size;
        uint64_t sc_bar_phys;
        boolean_t sc_regs_mapped;
        kmutex_t sc_mutex;
        boolean_t sc_mutex_init;
        boolean_t sc_ready;
        boolean_t sc_suspended;
        boolean_t sc_lpccaps_valid;
        boolean_t sc_hw_initialized;
        boolean_t sc_attach_complete;
        uint32_t sc_lpss_caps;
        uint32_t sc_bus_speed_hz;
        uint32_t sc_enable_command;
        uint32_t sc_enable_status_last;
        boolean_t sc_enable_command_valid;
        boolean_t sc_enable_status_valid;
        uint64_t sc_request_seq;
        uint64_t sc_active_request_id;
        dw_i2c_probe_info_t sc_probe;
        dw_i2c_exec_config_t sc_exec_cfg;
        dw_i2c_exec_io_t sc_exec_io;
        dw_i2c_exec_state_t sc_exec_state;
        i2c_ctrl_hdl_t *sc_ctrl_hdl;
        i2c_fw_client_hdl_t *sc_fw_hdl;
        tp_acpi_discovered_client_t sc_client;
} lpss_i2c_t;

static uint32_t
lpss_mmio_read(lpss_i2c_t *sc, uint32_t offset)
{
        VERIFY3U(offset + sizeof (uint32_t), <=, sc->sc_regs_size);
        return (ddi_get32(sc->sc_reg_handle,
            (uint32_t *)(void *)(sc->sc_regs + offset)));
}

static void
lpss_mmio_write(lpss_i2c_t *sc, uint32_t offset, uint32_t value)
{
        VERIFY3U(offset + sizeof (uint32_t), <=, sc->sc_regs_size);
        ddi_put32(sc->sc_reg_handle,
            (uint32_t *)(void *)(sc->sc_regs + offset), value);
}

static bool
lpss_probe_read32(void *arg, uint32_t offset, uint32_t *value)
{
        lpss_i2c_t *sc = arg;

        if (value == NULL || offset > (uint32_t)sc->sc_regs_size - 4U)
                return (B_FALSE);
        *value = lpss_mmio_read(sc, offset);
        return (ddi_check_acc_handle(sc->sc_reg_handle) == DDI_SUCCESS);
}

static bool
lpss_exec_read32(void *arg, uint32_t offset, uint32_t *value)
{
        lpss_i2c_t *sc = arg;

        if (value == NULL || sc->sc_regs_size < sizeof (uint32_t) ||
            offset > (uint32_t)sc->sc_regs_size - sizeof (uint32_t))
                return (B_FALSE);
        *value = lpss_mmio_read(sc, offset);
        return (ddi_check_acc_handle(sc->sc_reg_handle) == DDI_SUCCESS);
}

static bool
lpss_exec_write32(void *arg, uint32_t offset, uint32_t value)
{
        lpss_i2c_t *sc = arg;

        if (sc->sc_regs_size < sizeof (uint32_t) ||
            offset > (uint32_t)sc->sc_regs_size - sizeof (uint32_t))
                return (B_FALSE);
        lpss_mmio_write(sc, offset, value);
        return (ddi_check_acc_handle(sc->sc_reg_handle) == DDI_SUCCESS);
}

static void
lpss_exec_delay(void *arg)
{
        (void)arg;
        drv_usecwait(1);
}

static int
lpss_poll_reg(lpss_i2c_t *sc, uint32_t offset, uint32_t mask,
    uint32_t expected, uint32_t *last_value, boolean_t *last_valid)
{
        if (last_valid != NULL)
                *last_valid = B_FALSE;
        for (uint32_t i = 0; i < LPSS_I2C_POLL_LIMIT; i++) {
                uint32_t value = lpss_mmio_read(sc, offset);
                if (ddi_check_acc_handle(sc->sc_reg_handle) != DDI_SUCCESS)
                        return (DDI_FAILURE);
                if (last_value != NULL)
                        *last_value = value;
                if (last_valid != NULL)
                        *last_valid = B_TRUE;
                if ((value & mask) == expected)
                        return (DDI_SUCCESS);
                drv_usecwait(LPSS_I2C_POLL_DELAY_US);
        }
        return (DDI_FAILURE);
}

static int
lpss_get_bar0_phys(lpss_i2c_t *sc)
{
        uint32_t low, high = 0;
        uint32_t type;
        uint64_t base;
        uint16_t vendor, device;

        if (pci_config_setup(sc->sc_dip, &sc->sc_pci_cfg) != DDI_SUCCESS)
                return (DDI_FAILURE);
        sc->sc_pci_cfg_open = B_TRUE;
        vendor = pci_config_get16(sc->sc_pci_cfg, PCI_CONF_VENID);
        device = pci_config_get16(sc->sc_pci_cfg, PCI_CONF_DEVID);
        if (ddi_check_acc_handle(sc->sc_pci_cfg) != DDI_SUCCESS ||
            vendor != LPSS_VENDOR_ID || device != LPSS_DEVICE_ID)
                return (DDI_FAILURE);
        low = pci_config_get32(sc->sc_pci_cfg, PCI_CONF_BASE0);
        if (ddi_check_acc_handle(sc->sc_pci_cfg) != DDI_SUCCESS)
                return (DDI_FAILURE);
        if ((low & PCI_BASE_SPACE_M) != PCI_BASE_SPACE_MEM)
                return (DDI_FAILURE);
        type = low & PCI_BASE_TYPE_M;
        if (type == PCI_BASE_TYPE_ALL) {
                high = pci_config_get32(sc->sc_pci_cfg, PCI_CONF_BASE1);
                if (ddi_check_acc_handle(sc->sc_pci_cfg) != DDI_SUCCESS)
                        return (DDI_FAILURE);
        } else if (type != PCI_BASE_TYPE_MEM) {
                return (DDI_FAILURE);
        }
        base = ((uint64_t)high << 32) | (low & PCI_BASE_M_ADDR_M);
        if (base == 0 || (base & 0xfU) != 0)
                return (DDI_FAILURE);
        sc->sc_bar_phys = base;
        return (DDI_SUCCESS);
}

static int
lpss_map_bar0(lpss_i2c_t *sc)
{
        ddi_device_acc_attr_t attr = {
                DDI_DEVICE_ATTR_V0,
                DDI_STRUCTURE_LE_ACC,
                DDI_STRICTORDER_ACC
        };

        if (ddi_dev_regsize(sc->sc_dip, LPSS_BAR0_RNUMBER,
            &sc->sc_regs_size) != DDI_SUCCESS)
                return (DDI_FAILURE);
        if (sc->sc_regs_size < LPSS_BAR0_MIN_SIZE)
                return (DDI_FAILURE);
        if (ddi_regs_map_setup(sc->sc_dip, LPSS_BAR0_RNUMBER,
            &sc->sc_regs, 0, sc->sc_regs_size, &attr,
            &sc->sc_reg_handle) != DDI_SUCCESS)
                return (DDI_FAILURE);
        sc->sc_regs_mapped = B_TRUE;
        return (DDI_SUCCESS);
}

/*
 * Exact N-Series PCI match profile from Linux intel-lpss-pci.c:
 * 8086:54EB -> bxt_i2c_info -> 133 MHz fixed LPSS input clock.
 * Linux intel-lpss.c uses private reset 0x204, reset value 0 then 0x7,
 * and remap register 0x240. These are LPSS-private offsets, not DW offsets.
 */
static int
lpss_write32_checked(lpss_i2c_t *sc, uint32_t offset, uint32_t value)
{
        lpss_mmio_write(sc, offset, value);
        if (ddi_check_acc_handle(sc->sc_reg_handle) != DDI_SUCCESS)
                return (DDI_FAILURE);
        if (offset == DW_IC_ENABLE) {
                sc->sc_enable_command = value;
                sc->sc_enable_command_valid = B_TRUE;
        }
        return (DDI_SUCCESS);
}

static int
lpss_init_private_block(lpss_i2c_t *sc)
{
        uint32_t caps, type;

        caps = lpss_mmio_read(sc, LPSS_PRIV_CAPS);
        if (ddi_check_acc_handle(sc->sc_reg_handle) != DDI_SUCCESS)
                return (DDI_FAILURE);
        type = (caps & LPSS_PRIV_CAPS_TYPE_MASK) >>
            LPSS_PRIV_CAPS_TYPE_SHIFT;
        if (type != LPSS_PRIV_CAPS_TYPE_I2C)
                return (DDI_FAILURE);
        sc->sc_lpss_caps = caps;
        sc->sc_lpccaps_valid = B_TRUE;

        /*
         * From this point the controller may be reset/deasserted even if a
         * later private-block write fails. Cleanup must retain MMIO and prove
         * the DesignWare core disabled before releasing its access handle.
         */
        sc->sc_hw_initialized = B_TRUE;

        /* Linux intel_lpss_init_dev(): assert then deassert FUNC|IDMA. */
        if (lpss_write32_checked(sc, LPSS_PRIV_RESETS, 0) != DDI_SUCCESS ||
            lpss_write32_checked(sc, LPSS_PRIV_RESETS,
            LPSS_PRIV_RESETS_FUNC | LPSS_PRIV_RESETS_IDMA) != DDI_SUCCESS)
                return (DDI_FAILURE);

        /* Remap the LPSS window to this PCI BAR (64-bit low/high writes). */
        if (lpss_write32_checked(sc, LPSS_PRIV_REMAP_ADDR,
            (uint32_t)(sc->sc_bar_phys & UINT32_MAX)) != DDI_SUCCESS ||
            lpss_write32_checked(sc, LPSS_PRIV_REMAP_ADDR + 4,
            (uint32_t)(sc->sc_bar_phys >> 32)) != DDI_SUCCESS)
                return (DDI_FAILURE);
        return (DDI_SUCCESS);
}

static int lpss_prepare_target(void *, dw_i2c_address_type_t, uint16_t);

static int
lpss_probe_component(lpss_i2c_t *sc)
{
        dw_i2c_probe_io_t probe_io = { sc, lpss_probe_read32 };
        dw_i2c_probe_status_t ps;

        ps = dw_i2c_probe_readonly(&probe_io,
            (uint32_t)sc->sc_regs_size, &sc->sc_probe);
        if (ps != DW_I2C_PROBE_OK) {
                dev_err(sc->sc_dip, CE_WARN,
                    "DesignWare component probe rejected: status=%u (%s) "
                    "BAR0_SIZE=0x%x read-mask=0x%x failed-offset=0x%x "
                    "COMP_TYPE=0x%08x COMP_VERSION=0x%08x "
                    "COMP_PARAM_1=0x%08x TX_FIFO=%u RX_FIFO=%u "
                    "APB_WIDTH=%u MAX_SPEED=%u",
                    (uint_t)ps, dw_i2c_probe_status_name(ps),
                    (uint_t)sc->sc_regs_size,
                    sc->sc_probe.read_valid_mask,
                    sc->sc_probe.failed_offset,
                    sc->sc_probe.component_type,
                    sc->sc_probe.component_version,
                    sc->sc_probe.component_parameters,
                    (uint_t)sc->sc_probe.tx_fifo_depth,
                    (uint_t)sc->sc_probe.rx_fifo_depth,
                    (uint_t)sc->sc_probe.apb_data_width_code,
                    (uint_t)sc->sc_probe.max_speed_mode_code);
                return (DDI_FAILURE);
        }
        return (DDI_SUCCESS);
}

static int
lpss_dw_configure(lpss_i2c_t *sc, uint32_t bus_speed_hz,
    const char **failure_stage)
{
        dw_i2c_timing_input_t timing_input;
        dw_i2c_timing_result_t timing;
        dw_i2c_timing_status_t timing_status;
        uint32_t con;

        if (failure_stage != NULL)
                *failure_stage = "component-capability-validation";

        if (sc->sc_probe.component_version == 0 ||
            sc->sc_probe.apb_data_width_code != 2 ||
            sc->sc_probe.tx_fifo_depth == 0 ||
            sc->sc_probe.rx_fifo_depth == 0 ||
            sc->sc_probe.tx_fifo_depth > DW_I2C_REQ_MAX ||
            sc->sc_probe.rx_fifo_depth > DW_I2C_REQ_MAX)
                return (DDI_FAILURE);
        if (failure_stage != NULL)
                *failure_stage = "bus-speed-capability-validation";
        /* COMP_PARAM_1.MAX_SPEED_MODE: 1=Standard, 2=Fast, 3=High. */
        if ((bus_speed_hz == 100000 &&
            sc->sc_probe.max_speed_mode_code < 1) ||
            (bus_speed_hz == 400000 &&
            sc->sc_probe.max_speed_mode_code < 2))
                return (DDI_FAILURE);

        timing_input.input_clock_hz = LPSS_I2C_INPUT_CLOCK_HZ;
        timing_input.bus_speed_hz = bus_speed_hz;
        timing_input.scl_fall_ns = LPSS_I2C_SCL_FALL_NS;
        timing_input.sda_fall_ns = LPSS_I2C_SDA_FALL_NS;
        timing_input.sda_hold_ns = LPSS_I2C_SDA_HOLD_NS;
        timing_input.component_version = sc->sc_probe.component_version;
        timing_status = dw_i2c_timing_compute(&timing_input, &timing);
        if (timing_status != DW_I2C_TIMING_OK) {
                cmn_err(CE_WARN, "%s%d: BXT timing rejected: %s "
                    "(COMP_VERSION=0x%08x)", LPSS_I2C_CONTROLLER_NAME,
                    sc->sc_instance, dw_i2c_timing_status_name(timing_status),
                    sc->sc_probe.component_version);
                return (DDI_FAILURE);
        }

        /* Disable and verify the generic DW controller before programming. */
        if (failure_stage != NULL)
                *failure_stage = "disable-write";
        if (lpss_write32_checked(sc, DW_IC_ENABLE, 0) != DDI_SUCCESS)
                return (DDI_FAILURE);
        if (failure_stage != NULL)
                *failure_stage = "disable-status-poll";
        if (lpss_poll_reg(sc, DW_IC_ENABLE_STATUS,
                DW_IC_ENABLE_STATUS_ENABLED, 0,
                &sc->sc_enable_status_last,
                &sc->sc_enable_status_valid) != DDI_SUCCESS)
                return (DDI_FAILURE);
        cmn_err(CE_NOTE, "%s%d: LPSS_CONTROLLER_CONFIG stage=disable "
            "result=pass IC_ENABLE=UNAVAILABLE "
            "IC_ENABLE_STATUS_cached_valid=%u IC_ENABLE_STATUS_cached=0x%x",
            LPSS_I2C_CONTROLLER_NAME, sc->sc_instance,
            sc->sc_enable_status_valid, sc->sc_enable_status_last);
        if (failure_stage != NULL)
                *failure_stage = "disable-idle-check";
        if (ddi_check_acc_handle(sc->sc_reg_handle) != DDI_SUCCESS ||
            (lpss_mmio_read(sc, DW_IC_STATUS) & DW_IC_STATUS_BUSY_MASK) != 0)
                return (DDI_FAILURE);

        if (failure_stage != NULL)
                *failure_stage = "interrupt-mask";
        if (lpss_write32_checked(sc, DW_IC_INTR_MASK, 0) != DDI_SUCCESS)
                return (DDI_FAILURE);
        if (failure_stage != NULL)
                *failure_stage = "clear-interrupts";
        (void)lpss_mmio_read(sc, DW_IC_CLR_INTR);
        if (ddi_check_acc_handle(sc->sc_reg_handle) != DDI_SUCCESS)
                return (DDI_FAILURE);

        if (failure_stage != NULL)
                *failure_stage = "program-scl-timing";
        if (bus_speed_hz == 100000) {
                if (lpss_write32_checked(sc, DW_IC_SS_SCL_HCNT,
                    timing.hcnt) != DDI_SUCCESS ||
                    lpss_write32_checked(sc, DW_IC_SS_SCL_LCNT,
                    timing.lcnt) != DDI_SUCCESS)
                        return (DDI_FAILURE);
        } else {
                if (lpss_write32_checked(sc, DW_IC_FS_SCL_HCNT,
                    timing.hcnt) != DDI_SUCCESS ||
                    lpss_write32_checked(sc, DW_IC_FS_SCL_LCNT,
                    timing.lcnt) != DDI_SUCCESS)
                        return (DDI_FAILURE);
        }

        /* DW_IC_SDA_HOLD is only writable while the controller is disabled. */
        if (failure_stage != NULL)
                *failure_stage = "program-sda-hold";
        if (!timing.sda_hold_supported ||
            lpss_write32_checked(sc, DW_IC_SDA_HOLD,
            timing.sda_hold_register) != DDI_SUCCESS)
                return (DDI_FAILURE);

        if (failure_stage != NULL)
                *failure_stage = "program-controller-config";
        con = DW_IC_CON_MASTER | timing.con_speed_bits |
            DW_IC_CON_RESTART_EN | DW_IC_CON_SLAVE_DISABLE;
        if (lpss_write32_checked(sc, DW_IC_CON, con) != DDI_SUCCESS)
                return (DDI_FAILURE);

        /* Fail closed if timing programming did not stick before enable. */
        if (failure_stage != NULL)
                *failure_stage = "verify-scl-timing";
        if (bus_speed_hz == 100000) {
                if (lpss_mmio_read(sc, DW_IC_SS_SCL_HCNT) != timing.hcnt ||
                    lpss_mmio_read(sc, DW_IC_SS_SCL_LCNT) != timing.lcnt)
                        return (DDI_FAILURE);
        } else {
                if (lpss_mmio_read(sc, DW_IC_FS_SCL_HCNT) != timing.hcnt ||
                    lpss_mmio_read(sc, DW_IC_FS_SCL_LCNT) != timing.lcnt)
                        return (DDI_FAILURE);
        }
        if (failure_stage != NULL)
                *failure_stage = "verify-sda-hold";
        if (lpss_mmio_read(sc, DW_IC_SDA_HOLD) !=
            timing.sda_hold_register ||
            ddi_check_acc_handle(sc->sc_reg_handle) != DDI_SUCCESS)
                return (DDI_FAILURE);

        /* A failed access check does not prove that the enable write missed. */
        sc->sc_hw_initialized = B_TRUE;
        if (failure_stage != NULL)
                *failure_stage = "enable-write";
        if (lpss_write32_checked(sc, DW_IC_ENABLE,
            DW_IC_ENABLE_ENABLE) != DDI_SUCCESS)
                return (DDI_FAILURE);
        if (failure_stage != NULL)
                *failure_stage = "enable-status-poll";
        if (lpss_poll_reg(sc, DW_IC_ENABLE_STATUS,
                    DW_IC_ENABLE_STATUS_ENABLED, DW_IC_ENABLE_STATUS_ENABLED,
                    &sc->sc_enable_status_last,
                    &sc->sc_enable_status_valid) != DDI_SUCCESS)
                return (DDI_FAILURE);
        cmn_err(CE_NOTE, "%s%d: LPSS_CONTROLLER_CONFIG stage=enable "
            "result=pass command=0x%x IC_ENABLE=UNAVAILABLE "
            "IC_ENABLE_STATUS_cached_valid=%u IC_ENABLE_STATUS_cached=0x%x",
            LPSS_I2C_CONTROLLER_NAME, sc->sc_instance,
            sc->sc_enable_command, sc->sc_enable_status_valid,
            sc->sc_enable_status_last);
        if (failure_stage != NULL)
                *failure_stage = "complete";

        sc->sc_bus_speed_hz = bus_speed_hz;
        sc->sc_exec_cfg.regs = (dw_i2c_regmap_t)DW_I2C_DW_V2_REGMAP_INITIALIZER;
        sc->sc_exec_cfg.tx_fifo_depth = sc->sc_probe.tx_fifo_depth;
        sc->sc_exec_cfg.rx_fifo_depth = sc->sc_probe.rx_fifo_depth;
        sc->sc_exec_cfg.poll_budget = LPSS_I2C_POLL_LIMIT;
        sc->sc_exec_cfg.bar_size = (uint32_t)sc->sc_regs_size;
        sc->sc_exec_cfg.max_write = LPSS_I2C_MAX_XFER;
        sc->sc_exec_cfg.max_read = LPSS_I2C_MAX_XFER;
        sc->sc_exec_io.arg = sc;
        sc->sc_exec_io.read32 = lpss_exec_read32;
        sc->sc_exec_io.write32 = lpss_exec_write32;
        sc->sc_exec_io.prepare_target = lpss_prepare_target;
        sc->sc_exec_io.delay = lpss_exec_delay;
        dw_i2c_exec_state_init(&sc->sc_exec_state);
        return (DDI_SUCCESS);
}

static bool
lpss_retarget_read32(void *arg, uint32_t offset, uint32_t *value)
{
        lpss_i2c_t *sc = arg;

        if (value == NULL || offset > (uint32_t)sc->sc_regs_size - 4U)
                return (B_FALSE);
        *value = lpss_mmio_read(sc, offset);
        return (ddi_check_acc_handle(sc->sc_reg_handle) == DDI_SUCCESS);
}

static bool
lpss_retarget_write32(void *arg, uint32_t offset, uint32_t value)
{
        lpss_i2c_t *sc = arg;

        if (offset > (uint32_t)sc->sc_regs_size - 4U)
                return (B_FALSE);
        lpss_mmio_write(sc, offset, value);
        return (ddi_check_acc_handle(sc->sc_reg_handle) == DDI_SUCCESS);
}

static void
lpss_retarget_delay(void *arg)
{
        (void)arg;
        drv_usecwait(LPSS_I2C_POLL_DELAY_US);
}

static int
lpss_prepare_target(void *arg, dw_i2c_address_type_t type, uint16_t address)
{
        lpss_i2c_t *sc = arg;
        dw_i2c_retarget_io_t io;
        dw_i2c_retarget_status_t status;

        if (type != DW_I2C_ADDR_7BIT)
                return (-1);
        io.arg = sc;
        io.read32 = lpss_retarget_read32;
        io.write32 = lpss_retarget_write32;
        io.delay = lpss_retarget_delay;
        status = dw_i2c_retarget(&io, address, LPSS_I2C_POLL_LIMIT);
        if (status != DW_I2C_RETARGET_OK) {
                cmn_err(CE_WARN, "%s%d: LPSS_TARGET_PREPARE_FAIL req=%llu "
                    "stage=prepare-target address=0x%x status=%s",
                    LPSS_I2C_CONTROLLER_NAME, sc->sc_instance,
                    (u_longlong_t)sc->sc_active_request_id, address,
                    dw_i2c_retarget_status_name(status));
                return (-1);
        }
        return (0);
}

static int
lpss_reinitialize_locked(lpss_i2c_t *sc, uint64_t reqid,
    const char *trigger, dw_i2c_exec_error_t original_error)
{
        int ret;
        const char *stage = "LPSS-capabilities";

        cmn_err(CE_NOTE, "%s%d: LPSS_RECOVERY req=%llu trigger=%s "
            "stage=entry original=%s ready=%u suspended=%u",
            LPSS_I2C_CONTROLLER_NAME, sc->sc_instance,
            (u_longlong_t)reqid, trigger,
            dw_i2c_exec_error_name(original_error), sc->sc_ready,
            sc->sc_suspended);
        if (!sc->sc_lpccaps_valid) {
                ret = DDI_FAILURE;
                goto fail;
        }
        stage = "private-block-init";
        ret = lpss_init_private_block(sc);
        if (ret != DDI_SUCCESS)
                goto fail;
        cmn_err(CE_NOTE, "%s%d: LPSS_RECOVERY req=%llu trigger=%s "
            "stage=private-block-init result=pass",
            LPSS_I2C_CONTROLLER_NAME, sc->sc_instance,
            (u_longlong_t)reqid, trigger);
        stage = "DesignWare-component-probe";
        ret = lpss_probe_component(sc);
        if (ret != DDI_SUCCESS)
                goto fail;
        cmn_err(CE_NOTE, "%s%d: LPSS_RECOVERY req=%llu trigger=%s "
            "stage=DesignWare-component-probe result=pass COMP_TYPE=0x%08x "
            "COMP_VERSION=0x%08x COMP_PARAM_1=0x%08x",
            LPSS_I2C_CONTROLLER_NAME, sc->sc_instance,
            (u_longlong_t)reqid, trigger, sc->sc_probe.component_type,
            sc->sc_probe.component_version, sc->sc_probe.component_parameters);
        stage = "DesignWare-controller-configure";
        ret = lpss_dw_configure(sc, sc->sc_bus_speed_hz, &stage);
        if (ret != DDI_SUCCESS)
                goto fail;
        cmn_err(CE_NOTE, "%s%d: LPSS_RECOVERY req=%llu trigger=%s "
            "stage=DesignWare-controller-configure result=pass",
            LPSS_I2C_CONTROLLER_NAME, sc->sc_instance,
            (u_longlong_t)reqid, trigger);
        sc->sc_exec_io.prepare_target = lpss_prepare_target;
        sc->sc_ready = B_TRUE;
        sc->sc_suspended = B_FALSE;
        cmn_err(CE_NOTE, "%s%d: LPSS_RECOVERY req=%llu trigger=%s "
            "original=%s recovery=complete ready=1", LPSS_I2C_CONTROLLER_NAME,
            sc->sc_instance, (u_longlong_t)reqid, trigger,
            dw_i2c_exec_error_name(original_error));
        return (DDI_SUCCESS);

fail:
        sc->sc_ready = B_FALSE;
        cmn_err(CE_WARN, "%s%d: LPSS_RECOVERY req=%llu trigger=%s "
            "original=%s stage=%s result=failed ready=0",
            LPSS_I2C_CONTROLLER_NAME, sc->sc_instance,
            (u_longlong_t)reqid, trigger,
            dw_i2c_exec_error_name(original_error), stage);
        return (DDI_FAILURE);
}

static i2c_ctrl_error_t
lpss_map_exec_error(dw_i2c_exec_error_t error)
{
        switch (error) {
        case DW_I2C_EXEC_EBUSY: return (I2C_CTRL_E_BUS_BUSY);
        case DW_I2C_EXEC_EADDR_NACK: return (I2C_CTRL_E_ADDR_NACK);
        case DW_I2C_EXEC_EDATA_NACK: return (I2C_CTRL_E_DATA_NACK);
        case DW_I2C_EXEC_EBAD_ACK: return (I2C_CTRL_E_BAD_ACK);
        case DW_I2C_EXEC_EARB_LOST: return (I2C_CTRL_E_ARB_LOST);
        case DW_I2C_EXEC_ETIMEOUT: return (I2C_CTRL_E_REQ_TO);
        case DW_I2C_EXEC_EINVAL:
        case DW_I2C_EXEC_EPLAN: return (I2C_CTRL_E_DRIVER);
        case DW_I2C_EXEC_EPROTO:
        case DW_I2C_EXEC_EFAULTED:
        case DW_I2C_EXEC_ECONTROLLER:
        default: return (I2C_CTRL_E_INTERNAL);
        }
}

static void
lpss_log_api_reject(lpss_i2c_t *sc, uint64_t reqid, const char *api,
    const char *reason, const i2c_addr_t *addr, i2c_req_flags_t flags,
    const uint8_t *wdata, uint32_t wlen, uint8_t *rdata, uint32_t rlen,
    uint32_t max_xfer, const i2c_error_t *error)
{
        cmn_err(CE_WARN, "%s%d: LPSS_API_REJECT req=%llu api=%s "
            "stage=provider-validation reason=%s callback=entered "
            "addr_type=%u addr=0x%x flags=0x%x write=%u read=%u "
            "write_buf=%u read_buf=%u provider_limit=%u config=%u/%u "
            "fifo=%u/%u poll_budget=%u ready=%u suspended=%u "
            "core=%d ctrl=%d",
            LPSS_I2C_CONTROLLER_NAME, sc->sc_instance,
            (u_longlong_t)reqid, api, reason,
            addr != NULL ? (uint_t)addr->ia_type : 0xffffU,
            addr != NULL ? (uint_t)addr->ia_addr : 0,
            (uint_t)flags, (uint_t)wlen, (uint_t)rlen,
            wdata != NULL, rdata != NULL, max_xfer,
            (uint_t)sc->sc_exec_cfg.max_write,
            (uint_t)sc->sc_exec_cfg.max_read,
            (uint_t)sc->sc_exec_cfg.tx_fifo_depth,
            (uint_t)sc->sc_exec_cfg.rx_fifo_depth,
            sc->sc_exec_cfg.poll_budget, sc->sc_ready, sc->sc_suspended,
            error != NULL ? (int)error->i2c_error : -1,
            error != NULL ? (int)error->i2c_ctrl : -1);
}

static void
lpss_log_exec_failure(lpss_i2c_t *sc, uint64_t reqid, const char *api,
    const i2c_addr_t *addr, i2c_req_flags_t flags, uint32_t wlen,
    uint32_t rlen, const dw_i2c_exec_result_t *result)
{
        const dw_i2c_exec_result_t *r = result;
        const char *plan = dw_i2c_plan_error_name(r->plan_error);

        cmn_err(CE_WARN,
            "%s%d: LPSS_EXEC_FAIL req=%llu executor_req=%llu api=%s stage=%s error=%s(%u) "
            "reject=%s plan=%s addr_type=%u addr=0x%x flags=0x%x "
            "write=%u read=%u limit=%u/%u fifo=%u/%u poll_budget=%u "
            "wait_idle=%u idle_initial_polls=%u idle_after_target_polls=%u "
            "planner=%u prepare=%u prepare_rc=%d "
            "tx_started=%u commands_attempted=%u planned=%u written=%u "
            "rx_started=%u bytes_rx=%u restart_planned=%u "
            "stop_planned=%u stop_seen=%u polls=%u "
            "IC_TX_ABRT_SOURCE_valid=%u IC_TX_ABRT_SOURCE=0x%08x "
            "IC_RAW_INTR_STAT_valid=%u IC_RAW_INTR_STAT=0x%08x "
            "IC_STATUS_valid=%u IC_STATUS=0x%08x "
            "IC_TXFLR_valid=%u IC_TXFLR=%u IC_RXFLR_valid=%u IC_RXFLR=%u "
            "failed_reg_valid=%u failed_reg=0x%x "
            "IC_INTR_STAT=UNAVAILABLE IC_ENABLE=UNAVAILABLE "
            "enable_command_valid=%u "
            "enable_command=0x%x IC_ENABLE_STATUS_cached_valid=%u "
            "IC_ENABLE_STATUS_cached=0x%x "
            "bar=0x%llx/0x%x COMP_TYPE=0x%08x COMP_VERSION=0x%08x "
            "COMP_PARAM_1=0x%08x probe_mask=0x%x probe_fail=0x%x "
            "APB_WIDTH=%u MAX_SPEED=%u activity=%u ready=%u suspended=%u",
            LPSS_I2C_CONTROLLER_NAME, sc->sc_instance,
            (u_longlong_t)reqid, (u_longlong_t)r->request_id, api,
            dw_i2c_exec_stage_name(r->stage),
            dw_i2c_exec_error_name(r->error), (uint_t)r->error,
            dw_i2c_exec_reject_name(r->reject), plan,
            addr != NULL ? (uint_t)addr->ia_type : 0xffffU,
            addr != NULL ? (uint_t)addr->ia_addr : 0,
            (uint_t)flags, wlen, rlen,
            (uint_t)sc->sc_exec_cfg.max_write,
            (uint_t)sc->sc_exec_cfg.max_read,
            (uint_t)sc->sc_exec_cfg.tx_fifo_depth,
            (uint_t)sc->sc_exec_cfg.rx_fifo_depth,
            sc->sc_exec_cfg.poll_budget,
            r->wait_idle_entered, r->wait_idle_initial_polls,
            r->wait_idle_after_target_polls, r->planner_entered,
            r->target_prepare_entered, r->target_prepare_result,
            r->tx_submission_started, r->commands_attempted,
            r->commands_planned, r->commands_written,
            r->rx_drain_started, r->bytes_received,
            r->restart_planned, r->stop_planned, r->stop_seen, r->polls,
            r->abort_source_valid, r->abort_source,
            r->raw_intr_valid, r->last_raw_intr_stat,
            r->status_valid, r->last_status, r->txflr_valid,
            r->last_txflr, r->rxflr_valid, r->last_rxflr,
            r->failed_reg_offset_valid, r->failed_reg_offset,
            sc->sc_enable_command_valid, sc->sc_enable_command,
            sc->sc_enable_status_valid, sc->sc_enable_status_last,
            (u_longlong_t)sc->sc_bar_phys, (uint_t)sc->sc_regs_size,
            sc->sc_probe.component_type, sc->sc_probe.component_version,
            sc->sc_probe.component_parameters, sc->sc_probe.read_valid_mask,
            sc->sc_probe.failed_offset,
            (uint_t)sc->sc_probe.apb_data_width_code,
            (uint_t)sc->sc_probe.max_speed_mode_code,
            r->status_valid ?
            ((r->last_status & DW_I2C_STATUS_BUSY_MASK) != 0) : 0,
            sc->sc_ready, sc->sc_suspended);
}

static void
lpss_i2c_transfer(lpss_i2c_t *sc, uint32_t port, const i2c_addr_t *addr,
    i2c_req_flags_t flags, const uint8_t *wdata, uint32_t wlen,
    uint8_t *rdata, uint32_t rlen, uint32_t max_xfer,
    const char *api, uint64_t request_id, i2c_error_t *req_error)
{
        dw_i2c_message_t msg;
        dw_i2c_exec_result_t result;
        dw_i2c_exec_error_t error;
        uint64_t reqid;
        uint32_t limit;
        i2c_errno_t core_error;

        (void)port;
        if (req_error == NULL)
                return;
        req_error->i2c_error = I2C_CORE_E_OK;
        req_error->i2c_ctrl = I2C_CTRL_E_OK;
        if (sc == NULL) {
                i2c_ctrl_io_error(req_error, I2C_CORE_E_CONTROLLER,
                    I2C_CTRL_E_INTERNAL);
                return;
        }
        if (request_id != 0) {
                reqid = request_id;
        } else {
                mutex_enter(&sc->sc_mutex);
                reqid = ++sc->sc_request_seq;
                mutex_exit(&sc->sc_mutex);
        }
        limit = MIN(max_xfer, LPSS_I2C_MAX_XFER);

        if (addr == NULL) {
                i2c_ctrl_io_error(req_error, I2C_CORE_E_BAD_ADDR,
                    I2C_CTRL_E_DRIVER);
                lpss_log_api_reject(sc, reqid, api, "address-null", addr,
                    flags, wdata, wlen, rdata, rlen, limit, req_error);
                return;
        }
        if (addr->ia_type != I2C_ADDR_7BIT) {
                i2c_ctrl_io_error(req_error, I2C_CORE_E_UNSUP_ADDR_TYPE,
                    I2C_CTRL_E_UNSUP_CMD);
                lpss_log_api_reject(sc, reqid, api, "address-type-unsupported",
                    addr, flags, wdata, wlen, rdata, rlen, limit, req_error);
                return;
        }
        if (addr->ia_addr > 0x7f) {
                i2c_ctrl_io_error(req_error, I2C_CORE_E_BAD_ADDR,
                    I2C_CTRL_E_DRIVER);
                lpss_log_api_reject(sc, reqid, api, "address-out-of-range",
                    addr, flags, wdata, wlen, rdata, rlen, limit, req_error);
                return;
        }
        if ((flags & ~I2C_IO_REQ_F_POLL) != 0) {
                i2c_ctrl_io_error(req_error, I2C_CORE_E_BAD_I2C_REQ_FLAGS,
                    I2C_CTRL_E_UNSUP_CMD);
                lpss_log_api_reject(sc, reqid, api, "flags-unsupported", addr,
                    flags, wdata, wlen, rdata, rlen, limit, req_error);
                return;
        }
        if (wlen == 0 && rlen == 0) {
                i2c_ctrl_io_error(req_error, I2C_CORE_E_NEED_READ_OR_WRITE,
                    I2C_CTRL_E_UNSUP_CMD);
                lpss_log_api_reject(sc, reqid, api, "request-empty", addr,
                    flags, wdata, wlen, rdata, rlen, limit, req_error);
                return;
        }
        if (wlen > limit || rlen > limit) {
                core_error = wlen > limit ?
                    I2C_CORE_E_BAD_I2C_REQ_WRITE_LEN :
                    I2C_CORE_E_BAD_I2C_REQ_READ_LEN;
                i2c_ctrl_io_error(req_error, core_error, I2C_CTRL_E_DRIVER);
                lpss_log_api_reject(sc, reqid, api,
                    wlen > limit ? "write-length-exceeds-provider-limit" :
                    "read-length-exceeds-provider-limit", addr, flags,
                    wdata, wlen, rdata, rlen, limit, req_error);
                return;
        }
        if ((wlen != 0 && wdata == NULL) || (rlen != 0 && rdata == NULL)) {
                core_error = (wlen != 0 && wdata == NULL) ?
                    I2C_CORE_E_BAD_I2C_REQ_WRITE_LEN :
                    I2C_CORE_E_BAD_I2C_REQ_READ_LEN;
                i2c_ctrl_io_error(req_error, core_error, I2C_CTRL_E_DRIVER);
                lpss_log_api_reject(sc, reqid, api,
                    wlen != 0 && wdata == NULL ? "write-buffer-null" :
                    "read-buffer-null", addr, flags, wdata, wlen,
                    rdata, rlen, limit, req_error);
                return;
        }

        (void)memset(&msg, 0, sizeof (msg));
        msg.request_id = reqid;
        msg.address_type = (dw_i2c_address_type_t)addr->ia_type;
        msg.address = addr->ia_addr;
        msg.write_data = wdata;
        msg.write_length = (uint16_t)wlen;
        msg.read_data = rdata;
        msg.read_length = (uint16_t)rlen;

        /*
         * The generic raw API permits 4096-byte buffers. This LPSS executor
         * deliberately accepts at most DW_I2C_REQ_MAX (256) per direction.
         * Reject before narrowing the raw 32-bit request lengths.
         */
        if (dw_i2c_exec_validate_lengths(wlen, rlen) !=
            DW_I2C_REJECT_NONE) {
                core_error = wlen > DW_I2C_REQ_MAX ?
                    I2C_CORE_E_BAD_I2C_REQ_WRITE_LEN :
                    I2C_CORE_E_BAD_I2C_REQ_READ_LEN;
                i2c_ctrl_io_error(req_error, core_error, I2C_CTRL_E_DRIVER);
                lpss_log_api_reject(sc, reqid, api,
                    "request-exceeds-designware-executor-limit", addr,
                    flags, wdata, wlen, rdata, rlen, DW_I2C_REQ_MAX,
                    req_error);
                return;
        }

        mutex_enter(&sc->sc_mutex);
        if (!sc->sc_ready || sc->sc_suspended) {
                mutex_exit(&sc->sc_mutex);
                i2c_ctrl_io_error(req_error, I2C_CORE_E_CONTROLLER,
                    I2C_CTRL_E_INTERNAL);
                lpss_log_api_reject(sc, reqid, api,
                    sc->sc_suspended ? "controller-suspended" :
                    "provider-not-ready", addr, flags, wdata, wlen,
                    rdata, rlen, limit, req_error);
                return;
        }
        sc->sc_active_request_id = reqid;
        error = dw_i2c_exec_transfer(&sc->sc_exec_cfg, &sc->sc_exec_io,
            &sc->sc_exec_state, &msg, &result);
        sc->sc_active_request_id = 0;
        if (ddi_check_acc_handle(sc->sc_reg_handle) != DDI_SUCCESS &&
            error == DW_I2C_EXEC_OK) {
                error = DW_I2C_EXEC_ECONTROLLER;
                result.error = error;
                result.stage = DW_I2C_STAGE_MMIO_CHECK;
        }
        if (error != DW_I2C_EXEC_OK) {
                lpss_log_exec_failure(sc, reqid, api, addr, flags,
                    wlen, rlen, &result);
                /* Pure software validation never faults or resets the bus. */
                if (result.wait_idle_entered || result.target_prepare_entered ||
                    result.commands_attempted != 0 || result.abort_source_valid) {
                        sc->sc_ready = B_FALSE;
                        (void)lpss_reinitialize_locked(sc, reqid,
                            "transfer-failure", error);
                }
        }
        mutex_exit(&sc->sc_mutex);

        if (error == DW_I2C_EXEC_OK)
                i2c_ctrl_io_success(req_error);
        else
                i2c_ctrl_io_error(req_error, I2C_CORE_E_CONTROLLER,
                    lpss_map_exec_error(error));
}

static void
lpss_i2c_io(void *arg, uint32_t port, i2c_req_t *req)
{
        if (req == NULL)
                return;
        lpss_i2c_transfer(arg, port, &req->ir_addr, req->ir_flags,
            req->ir_wdata, req->ir_wlen, req->ir_rdata, req->ir_rlen,
            LPSS_I2C_MAX_XFER, "legacy", 0, &req->ir_error);
}

static void
lpss_i2c_io_raw(void *arg, uint32_t port, i2c_raw_req_t *req)
{
        if (req == NULL)
                return;
        lpss_i2c_transfer(arg, port, &req->irr_addr, req->irr_flags,
            req->irr_wdata, req->irr_wlen, req->irr_rdata,
            req->irr_rlen, LPSS_I2C_MAX_XFER, "raw-v1", 0,
            &req->irr_error);
}

static void
lpss_i2c_io_raw_v2(void *arg, uint32_t port, i2c_raw_req_v2_t *v2)
{
        i2c_raw_req_t *req;

        if (v2 == NULL || v2->irr2_request == NULL)
                return;
        req = v2->irr2_request;
        lpss_i2c_transfer(arg, port, &req->irr_addr, req->irr_flags,
            req->irr_wdata, req->irr_wlen, req->irr_rdata,
            req->irr_rlen, LPSS_I2C_MAX_XFER, "raw-v2",
            v2->irr2_request_id, &req->irr_error);
}

static i2c_errno_t
lpss_prop_info(void *arg, i2c_prop_t prop, i2c_prop_info_t *info)
{
        lpss_i2c_t *sc = arg;
        switch (prop) {
        case I2C_PROP_BUS_SPEED:
                i2c_prop_info_set_def_u32(info,
                    sc->sc_bus_speed_hz == 400000 ?
                    I2C_SPEED_FAST : I2C_SPEED_STD);
                i2c_prop_info_set_pos_bit32(info,
                    I2C_SPEED_STD | I2C_SPEED_FAST);
                break;
        case I2C_PROP_MAX_READ:
        case I2C_PROP_MAX_WRITE:
                break;
        default:
                return (I2C_PROP_E_UNSUP);
        }
        i2c_prop_info_set_perm(info, I2C_PROP_PERM_RO);
        return (I2C_CORE_E_OK);
}

static i2c_errno_t
lpss_prop_get(void *arg, i2c_prop_t prop, void *buf, size_t buflen)
{
        lpss_i2c_t *sc = arg;
        uint32_t value;

        if (buf == NULL || buflen < sizeof (value))
                return (I2C_PROP_E_SMALL_BUF);
        switch (prop) {
        case I2C_PROP_BUS_SPEED:
                value = sc->sc_bus_speed_hz == 400000 ?
                    I2C_SPEED_FAST : I2C_SPEED_STD;
                break;
        case I2C_PROP_MAX_READ:
        case I2C_PROP_MAX_WRITE:
                value = LPSS_I2C_MAX_XFER;
                break;
        default:
                return (I2C_PROP_E_UNSUP);
        }
        bcopy(&value, buf, sizeof (value));
        return (I2C_CORE_E_OK);
}

static const i2c_ctrl_ops_t lpss_i2c_ops = {
        .i2c_port_name_f = i2c_ctrl_port_name_portno,
        .i2c_io_i2c_f = lpss_i2c_io,
        .i2c_io_raw_f = lpss_i2c_io_raw,
        .i2c_io_raw_v2_f = lpss_i2c_io_raw_v2,
        .i2c_prop_info_f = lpss_prop_info,
        .i2c_prop_get_f = lpss_prop_get
};

static int
lpss_build_fw_desc(const tp_acpi_discovered_client_t *client,
    i2c_fw_client_desc_t *desc)
{
        const tp_acpi_i2c_endpoint_t *ep = &client->endpoint;

        (void) memset(desc, 0, sizeof (*desc));
        desc->ifc_version = I2C_FW_CLIENT_DESC_V1;
        desc->ifc_port = 0; /* The 54EB provider exposes one physical port. */
        desc->ifc_addr.ia_type = I2C_ADDR_7BIT;
        desc->ifc_addr.ia_addr = ep->address;
        (void) strlcpy(desc->ifc_name, "XXXX0000", sizeof (desc->ifc_name));
        (void) strlcpy(desc->ifc_acpi_path, client->acpi_path,
            sizeof (desc->ifc_acpi_path));
        (void) strlcpy(desc->ifc_acpi_hid, client->hid,
            sizeof (desc->ifc_acpi_hid));
        desc->ifc_hid_config_register = client->hid_config_register;
        desc->ifc_hid_config_register_valid =
            client->hid_config_register_valid ? 1 : 0;
        (void) strlcpy(desc->ifc_i2c_controller_path, ep->controller_path,
            sizeof (desc->ifc_i2c_controller_path));
        desc->ifc_i2c_source_index = ep->controller_source_index;
        desc->ifc_serial_revision = ep->serial_revision;
        desc->ifc_serial_type_revision = ep->serial_type_revision;
        desc->ifc_producer_consumer = ep->producer_consumer;
        desc->ifc_slave_mode = ep->slave_mode;
        desc->ifc_access_mode = ep->access_mode;
        desc->ifc_connection_sharing = ep->connection_sharing;
        desc->ifc_bus_speed_hz = ep->speed_hz;
        desc->ifc_compatible_count = 2;
        (void) strlcpy(desc->ifc_compatible[0], "XXXX0000",
            sizeof (desc->ifc_compatible[0]));
        (void) strlcpy(desc->ifc_compatible[1], "PNP0C50",
            sizeof (desc->ifc_compatible[1]));
        if (ep->gpio_count > I2C_FW_MAX_GPIO)
                return (DDI_FAILURE);
        desc->ifc_gpio_count = ep->gpio_count;
        for (size_t i = 0; i < ep->gpio_count; i++) {
                const tp_acpi_gpio_interrupt_t *src = &ep->gpio[i];
                i2c_fw_gpio_t *dst = &desc->ifc_gpio[i];
                if (src->pin_count > I2C_FW_MAX_GPIO_PINS)
                        return (DDI_FAILURE);
                (void) strlcpy(dst->ifg_controller_path,
                    src->controller_path, sizeof (dst->ifg_controller_path));
                dst->ifg_source_index = src->source_index;
                dst->ifg_pin_config = src->pin_config;
                dst->ifg_sharing = src->sharing;
                dst->ifg_wake_capable = src->wake_capable;
                dst->ifg_triggering = src->triggering;
                dst->ifg_polarity = src->polarity;
                dst->ifg_drive_strength = src->drive_strength;
                dst->ifg_debounce_timeout = src->debounce_timeout;
                dst->ifg_pin_count = (uint16_t)src->pin_count;
                for (size_t p = 0; p < src->pin_count; p++)
                        dst->ifg_pins[p] = src->pins[p];
        }
        return (DDI_SUCCESS);
}

static int
lpss_discover_firmware_client(lpss_i2c_t *sc,
    tp_acpi_discovered_client_t *client)
{
        ACPI_HANDLE dip_handle = NULL;
        ACPI_HANDLE expected = NULL;
        ACPI_STATUS status;

        status = acpica_get_handle(sc->sc_dip, &dip_handle);
        if (ACPI_FAILURE(status))
                return (DDI_FAILURE);
        status = AcpiGetHandle(NULL, LPSS_I2C_EXPECTED_ACPI_PATH, &expected);
        if (ACPI_FAILURE(status) || expected != dip_handle)
                return (DDI_FAILURE);
        status = tp_acpica_discover_i2c_client(LPSS_I2C_EXPECTED_ACPI_PATH,
            client);
        if (ACPI_FAILURE(status)) {
                dev_err(sc->sc_dip, CE_WARN,
                    "attach stage=ACPI _STA/_CRS/_DSM failed: endpoint=%s "
                    "controller=%s status=0x%x",
                    client->acpi_path[0] != '\0' ? client->acpi_path :
                    "<unresolved>", LPSS_I2C_EXPECTED_ACPI_PATH, status);
                return (DDI_FAILURE);
        }
        return (DDI_SUCCESS);
}

static int
lpss_cleanup(lpss_i2c_t *sc)
{
        int hw_ret = DDI_SUCCESS;

        if (sc == NULL)
                return (DDI_FAILURE);

        /*
         * Framework handles are ownership roots. Never unmap MMIO, destroy
         * the provider mutex, or free soft state while either handle exists.
         * A BUS_CONFIG race may make firmware unregister transiently fail;
         * leave the complete state intact so a later detach/attach retry can
         * attempt teardown again.
         */
        if (sc->sc_fw_hdl != NULL) {
                if (i2c_ctrl_fw_client_unregister(sc->sc_fw_hdl) !=
                    I2C_CORE_E_OK)
                        return (DDI_FAILURE);
                sc->sc_fw_hdl = NULL;
        }
        if (sc->sc_ctrl_hdl != NULL) {
                if (i2c_ctrl_unregister(sc->sc_ctrl_hdl) != I2C_CTRL_REG_E_OK)
                        return (DDI_FAILURE);
                sc->sc_ctrl_hdl = NULL;
        }

        if (sc->sc_hw_initialized && sc->sc_regs_mapped) {
                if (sc->sc_mutex_init)
                        mutex_enter(&sc->sc_mutex);
                if (lpss_write32_checked(sc, DW_IC_ENABLE, 0) !=
                    DDI_SUCCESS || lpss_poll_reg(sc, DW_IC_ENABLE_STATUS,
                    DW_IC_ENABLE_STATUS_ENABLED, 0,
                    &sc->sc_enable_status_last,
                    &sc->sc_enable_status_valid) != DDI_SUCCESS) {
                        hw_ret = DDI_FAILURE;
                } else {
                        sc->sc_hw_initialized = B_FALSE;
                }
                if (sc->sc_mutex_init)
                        mutex_exit(&sc->sc_mutex);
                if (hw_ret != DDI_SUCCESS) {
                        cmn_err(CE_WARN, "%s%d: cleanup cannot confirm "
                            "controller disabled; retaining MMIO and soft "
                            "state for retry", LPSS_I2C_CONTROLLER_NAME,
                            sc->sc_instance);
                        return (DDI_FAILURE);
                }
        }

        if (sc->sc_regs_mapped) {
                ddi_regs_map_free(&sc->sc_reg_handle);
                sc->sc_regs_mapped = B_FALSE;
                sc->sc_regs = NULL;
                sc->sc_regs_size = 0;
        }
        if (sc->sc_pci_cfg_open) {
                pci_config_teardown(&sc->sc_pci_cfg);
                sc->sc_pci_cfg_open = B_FALSE;
        }
        if (sc->sc_mutex_init) {
                mutex_destroy(&sc->sc_mutex);
                sc->sc_mutex_init = B_FALSE;
        }
        return (DDI_SUCCESS);
}

static int
lpss_attach(dev_info_t *dip, ddi_attach_cmd_t cmd)
{
        int instance = ddi_get_instance(dip);
        lpss_i2c_t *sc;
        i2c_ctrl_register_t *reg = NULL;
        i2c_ctrl_reg_error_t rerr;
        i2c_errno_t fwerr;
        i2c_fw_client_desc_t desc;
        int vendor, device;
        int ret = DDI_FAILURE;

        if (cmd == DDI_RESUME) {
                sc = ddi_get_soft_state(lpss_soft_state, instance);
                if (sc == NULL)
                        return (DDI_FAILURE);
                mutex_enter(&sc->sc_mutex);
                ret = lpss_reinitialize_locked(sc, 0, "resume",
                    DW_I2C_EXEC_OK);
                mutex_exit(&sc->sc_mutex);
                return (ret == DDI_SUCCESS ? DDI_SUCCESS : DDI_FAILURE);
        }
        if (cmd != DDI_ATTACH)
                return (DDI_FAILURE);
        if (ddi_soft_state_zalloc(lpss_soft_state, instance) != DDI_SUCCESS) {
                /*
                 * A previous failed attach may have retained soft state
                 * because unregister or hardware-disable cleanup failed.
                 * Retry that teardown before allocating a fresh instance.
                 */
                sc = ddi_get_soft_state(lpss_soft_state, instance);
                if (sc == NULL || sc->sc_dip != dip ||
                    sc->sc_attach_complete || lpss_cleanup(sc) != DDI_SUCCESS)
                        return (DDI_FAILURE);
                ddi_soft_state_free(lpss_soft_state, instance);
                if (ddi_soft_state_zalloc(lpss_soft_state, instance) !=
                    DDI_SUCCESS)
                        return (DDI_FAILURE);
        }
        sc = ddi_get_soft_state(lpss_soft_state, instance);
        sc->sc_dip = dip;
        sc->sc_instance = instance;

        vendor = ddi_prop_get_int(DDI_DEV_T_ANY, dip, DDI_PROP_DONTPASS,
            "vendor-id", -1);
        device = ddi_prop_get_int(DDI_DEV_T_ANY, dip, DDI_PROP_DONTPASS,
            "device-id", -1);
        if (vendor != LPSS_VENDOR_ID || device != LPSS_DEVICE_ID)
                goto fail;
        if (lpss_get_bar0_phys(sc) != DDI_SUCCESS ||
            lpss_map_bar0(sc) != DDI_SUCCESS)
                goto fail;
        mutex_init(&sc->sc_mutex, NULL, MUTEX_DRIVER, NULL);
        sc->sc_mutex_init = B_TRUE;

        if (lpss_discover_firmware_client(sc, &sc->sc_client) != DDI_SUCCESS) {
                dev_err(dip, CE_WARN,
                    "attach stage=ACPI endpoint discovery failed: controller=%s",
                    LPSS_I2C_EXPECTED_ACPI_PATH);
                goto fail;
        }
        /*
         * Prepare the LPSS private block before reading DesignWare component
         * registers: reset deassertion and BAR remapping are prerequisites.
         */
        if (lpss_init_private_block(sc) != DDI_SUCCESS) {
                dev_err(dip, CE_WARN,
                    "attach stage=LPSS private-block init failed: controller=%s",
                    LPSS_I2C_EXPECTED_ACPI_PATH);
                goto fail;
        }
        if (lpss_probe_component(sc) != DDI_SUCCESS) {
                dev_err(dip, CE_WARN,
                    "attach stage=DesignWare component probe failed: controller=%s",
                    LPSS_I2C_EXPECTED_ACPI_PATH);
                goto fail;
        }
        {
                const char *configure_stage = "unknown";
                if (lpss_dw_configure(sc, sc->sc_client.endpoint.speed_hz,
                    &configure_stage) != DDI_SUCCESS) {
                        dev_err(dip, CE_WARN,
                            "attach stage=DesignWare controller init failed "
                            "substage=%s endpoint=%s controller=%s",
                            configure_stage, sc->sc_client.acpi_path,
                            LPSS_I2C_EXPECTED_ACPI_PATH);
                        goto fail;
                }
        }
        sc->sc_exec_io.prepare_target = lpss_prepare_target;
        sc->sc_ready = B_TRUE;

        rerr = i2c_ctrl_register_alloc(I2C_CTRL_PROVIDER_V2, &reg);
        if (rerr != I2C_CTRL_REG_E_OK)
                goto fail;
        reg->ic_type = I2C_CTRL_TYPE_I2C;
        reg->ic_name = LPSS_I2C_CONTROLLER_NAME;
        reg->ic_nports = 1;
        reg->ic_dip = dip;
        reg->ic_drv = sc;
        reg->ic_ops = &lpss_i2c_ops;
        rerr = i2c_ctrl_register(reg, &sc->sc_ctrl_hdl);
        i2c_ctrl_register_free(reg);
        reg = NULL;
        if (rerr != I2C_CTRL_REG_E_OK) {
                dev_err(dip, CE_WARN,
                    "attach stage=i2c_ctrl_register failed: controller=%s status=0x%x",
                    LPSS_I2C_EXPECTED_ACPI_PATH, rerr);
                goto fail;
        }

        if (lpss_build_fw_desc(&sc->sc_client, &desc) != DDI_SUCCESS) {
                dev_err(dip, CE_WARN,
                    "attach stage=firmware descriptor build failed: endpoint=%s controller=%s",
                    sc->sc_client.acpi_path, LPSS_I2C_EXPECTED_ACPI_PATH);
                goto fail;
        }
        fwerr = i2c_ctrl_fw_client_register(sc->sc_ctrl_hdl, &desc,
            &sc->sc_fw_hdl);
        if (fwerr != I2C_CORE_E_OK) {
                dev_err(dip, CE_WARN,
                    "attach stage=firmware endpoint register failed: endpoint=%s controller=%s version=%u hid-config-valid=%u status=0x%x",
                    desc.ifc_acpi_path, desc.ifc_i2c_controller_path,
                    desc.ifc_version, desc.ifc_hid_config_register_valid,
                    fwerr);
                goto fail;
        }

        sc->sc_attach_complete = B_TRUE;
        ddi_report_dev(dip);
        return (DDI_SUCCESS);
fail:
        if (reg != NULL)
                i2c_ctrl_register_free(reg);
        if (lpss_cleanup(sc) != DDI_SUCCESS)
                return (DDI_FAILURE); /* retained for a later safe retry */
        ddi_soft_state_free(lpss_soft_state, instance);
        return (ret);
}

static int
lpss_detach(dev_info_t *dip, ddi_detach_cmd_t cmd)
{
        lpss_i2c_t *sc = ddi_get_soft_state(lpss_soft_state,
            ddi_get_instance(dip));

        if (sc == NULL)
                return (DDI_FAILURE);
        if (cmd == DDI_SUSPEND) {
                uint32_t status, txflr, rxflr;

                mutex_enter(&sc->sc_mutex);
                if (!sc->sc_ready || !sc->sc_regs_mapped) {
                        mutex_exit(&sc->sc_mutex);
                        return (DDI_FAILURE);
                }
                status = lpss_mmio_read(sc, DW_IC_STATUS);
                txflr = lpss_mmio_read(sc, DW_I2C_RETARGET_IC_TXFLR);
                rxflr = lpss_mmio_read(sc, DW_I2C_RETARGET_IC_RXFLR);
                if (ddi_check_acc_handle(sc->sc_reg_handle) != DDI_SUCCESS ||
                    (status & DW_IC_STATUS_BUSY_MASK) != 0 || txflr != 0 ||
                    rxflr != 0) {
                        mutex_exit(&sc->sc_mutex);
                        return (DDI_FAILURE);
                }
                if (lpss_write32_checked(sc, DW_IC_ENABLE, 0) !=
                    DDI_SUCCESS || lpss_poll_reg(sc, DW_IC_ENABLE_STATUS,
                    DW_IC_ENABLE_STATUS_ENABLED, 0,
                    &sc->sc_enable_status_last,
                    &sc->sc_enable_status_valid) != DDI_SUCCESS) {
                        mutex_exit(&sc->sc_mutex);
                        return (DDI_FAILURE);
                }
                sc->sc_ready = B_FALSE;
                sc->sc_suspended = B_TRUE;
                sc->sc_hw_initialized = B_FALSE;
                mutex_exit(&sc->sc_mutex);
                return (DDI_SUCCESS);
        }
        if (cmd != DDI_DETACH)
                return (DDI_FAILURE);

        if (lpss_cleanup(sc) != DDI_SUCCESS)
                return (DDI_FAILURE);
        ddi_soft_state_free(lpss_soft_state, ddi_get_instance(dip));
        return (DDI_SUCCESS);
}

static int
lpss_getinfo(dev_info_t *dip, ddi_info_cmd_t cmd, void *arg, void **result)
{
        (void)arg;
        if (cmd == DDI_INFO_DEVT2INSTANCE) {
                *result = (void *)(uintptr_t)ddi_get_instance(dip);
                return (DDI_SUCCESS);
        }
        if (cmd == DDI_INFO_DEVT2DEVINFO) {
                *result = dip;
                return (DDI_SUCCESS);
        }
        return (DDI_FAILURE);
}

static struct dev_ops lpss_dev_ops = {
        .devo_rev = DEVO_REV,
        .devo_refcnt = 0,
        .devo_identify = nulldev,
        .devo_getinfo = lpss_getinfo,
        .devo_probe = nulldev,
        .devo_attach = lpss_attach,
        .devo_detach = lpss_detach,
        .devo_reset = nodev,
        .devo_cb_ops = NULL,
        .devo_bus_ops = NULL,
        .devo_power = NULL,
        .devo_quiesce = ddi_quiesce_not_supported
};

static struct modldrv lpss_modldrv = {
        .drv_modops = &mod_driverops,
        .drv_linkinfo = "Intel N-Series LPSS I2C3 controller",
        .drv_dev_ops = &lpss_dev_ops
};

static struct modlinkage lpss_modlinkage = {
        .ml_rev = MODREV_1,
        .ml_linkage = { &lpss_modldrv, NULL }
};

int
_init(void)
{
        int ret;

        if ((ret = ddi_soft_state_init(&lpss_soft_state,
            sizeof (lpss_i2c_t), 1)) != 0)
                return (ret);
        i2c_ctrl_mod_init(&lpss_dev_ops);
        ret = mod_install(&lpss_modlinkage);
        if (ret != 0) {
                i2c_ctrl_mod_fini(&lpss_dev_ops);
                ddi_soft_state_fini(&lpss_soft_state);
        }
        return (ret);
}

int
_fini(void)
{
        int ret = mod_remove(&lpss_modlinkage);
        if (ret != 0)
                return (ret);
        i2c_ctrl_mod_fini(&lpss_dev_ops);
        ddi_soft_state_fini(&lpss_soft_state);
        return (0);
}

int
_info(struct modinfo *modinfop)
{
        return (mod_info(&lpss_modlinkage, modinfop));
}
