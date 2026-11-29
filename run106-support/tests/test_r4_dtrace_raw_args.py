#!/usr/bin/env python3
"""Host-side regression for the RUN153 R4 raw SDT argument rewrite."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from r4_dtrace_raw_args import (
    rewrite_dtrace_args, validate_dtrace_consumers,
    test_negative_unstable_probe_description, test_negative_raw_arg_array,
    test_negative_out_of_range_arg, test_negative_wrong_raw_arg_cast,
)

SOURCE = r'''
int iwx_rx_pkt(struct iwx_softc *sc, struct iwx_rx_data *data) {
 DTRACE_PROBE2(iwx_rx_packet_header, uint8_t, raw_qid, uint32_t, code);
 return 0;
}
int
iwx_notif_intr(struct iwx_softc *sc) { return 0; }
int iwx_load_firmware(struct iwx_softc *sc) { return 0; }
'''
DTRACE = '''#pragma D option quiet
sdt:iwx:iwx_rx_pkt:iwx_rx_packet_header
{
    printf("RX raw_qid=0x%x code=0x%x\\n", args[0], args[1]);
}
'''
PROBES = {"iwx_rx_packet_header": 2}
REQUIRED = {"iwx_rx_packet_header"}


def main():
    rewritten = rewrite_dtrace_args(DTRACE, SOURCE, REQUIRED)
    assert "((uint8_t)arg0)" in rewritten
    assert "((uint32_t)arg1)" in rewritten
    assert "args[" not in rewritten
    validate_dtrace_consumers(rewritten, PROBES, SOURCE, REQUIRED)
    assert test_negative_unstable_probe_description(rewritten, PROBES, SOURCE, REQUIRED) == 1
    assert test_negative_raw_arg_array(rewritten, PROBES, SOURCE, REQUIRED) == 1
    assert test_negative_out_of_range_arg(rewritten, PROBES, SOURCE, REQUIRED) == 1
    assert test_negative_wrong_raw_arg_cast(rewritten, PROBES, SOURCE, REQUIRED) == 1
    print("R4_DTRACE_RAW_ARGS_POSITIVE=PASS")
    print("R4_DTRACE_RAW_ARGS_NEGATIVE_CONTROLS=4/4 PASS")


if __name__ == "__main__":
    main()
