/* Host-only synthetic layout witness. No kernel or platform headers. */
#include <stdint.h>
#include <stdio.h>
#include <stddef.h>
#include <string.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
#ifndef __packed
#define __packed __attribute__((packed))
#endif
#include "upstream/intel_dsi_vbt_defs.h"

int main(void)
{
    struct mipi_config cfg = {0};
    unsigned char bytes[sizeof cfg];

    cfg.panel_id = 0x1234;
    cfg.video_transfer_mode = NON_BURST_SYNC_EVENTS;
    cfg.videomode_color_format = PIXEL_FORMAT_RGB888;
    cfg.rotation = ENABLE_ROTATION_90;
    cfg.lane_cnt = 3;
    memcpy(bytes, &cfg, sizeof cfg);
    printf("%zu %zu %zu %d %d\n", sizeof cfg, sizeof(struct mipi_pps_data),
        offsetof(struct mipi_config, target_burst_mode_freq),
        MIPI_SEQ_MAX, MIPI_SEQ_ELEM_MAX);
    return fwrite(bytes, 1, sizeof cfg, stdout) == sizeof cfg ? 0 : 1;
}
