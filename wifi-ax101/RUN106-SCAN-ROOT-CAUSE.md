# AX101 RUN106 — scan failure source findings and repair

## Scope and immutable inputs

This report applies only to the RUN106 baseline. Hardware, PCI identity, target kernel, pinned upstreams and API-77 firmware are unchanged. The native module produced by the historical RUN106 build is byte-identical to the physically installed baseline:

- /kernel/drv/amd64/iwx, 426696 bytes
- SHA-256: 8fa07fedbf0e4549979f5e8ddeb3f8410b4083e3b4428653bb7f763d5458b049
- Firmware: iwx-so-a0-hr-b0-77, API 77
- Firmware SHA-256: bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8

Exact source build provenance: source commit dc295a86d786f3b693e944a5e61b6b2a4c9e8f37, Actions run 46059925320, October 30 OpenIndiana ISO SHA-256 c5cd9572219f49975c333ac8339b18989e5477ab2e81844b0b84c3ae776a6e1a, builder 25a7144f849eec4c6c31303b41dfd2593ef59cfd, Solnix 1cee7021091f3df92b7816ece2902ff59b37f1be, illumos-gate 098e95820891f8a83fae679daece7fcf58b7b3a4.

## What RUN500 establishes

The physical trace proves that the host requested a scan, the call path reached iwx_umac_scan_v14(), the command submission returned 0, and the command-queue response qid=0 idx=11 code=0x10d was processed. It does not prove RF scan completion. The trace did not observe either IWX_SCAN_COMPLETE_UMAC or IWX_SCAN_ITERATION_COMPLETE_UMAC, iwx_endscan(), ieee80211_end_scan(), a management MPDU through iwx_rx_mpdu_mq(), or a BSS node publication.

Thus the first runtime edge not evidenced is firmware scan request/command ACK → scan-completion notification. RUN500 does not tell us whether the firmware did not emit a completion, a notification was lost before dispatch, or the capture missed a path. It also does not establish the caller of the observed second iwx_prepare_card_hw().

## Confirmed source defects

### 1. Scan-completion admission race

In the pre-fix generated production source, iwx_scan() called iwx_initiate_scan() before setting IWX_FLAG_SCANNING. The synchronous command wait in iwx_send_cmd() sleeps for the firmware command response; under the module's giant-lock model, sleeping releases the giant so the interrupt path can run. The RX dispatcher has distinct cases for IWX_SCAN_COMPLETE_UMAC and IWX_SCAN_ITERATION_COMPLETE_UMAC, both calling iwx_endscan(). That handler discards a completion unless IWX_FLAG_SCANNING or IWX_FLAG_BGSCAN is already set.

This is a real source-level race: a sufficiently early completion can be dropped between command submission and the late flag assignment. RUN500 did not observe the completion handler at all, so the trace does not prove this race was the physical run's actual cause. The patch arms IWX_FLAG_SCANNING before the synchronous command and clears it if command submission fails.

### 2. False-success scan waiter

Pre-fix iwm_il_scan() waited at most 100 × 100 ms while ic_scan_count stayed unchanged and the interface remained running in SCAN-or-earlier state. It ignored every tsleep_nsec() return value. After the loop it always collected current nodes and returned 0.

Consequently, timeout, interface stop, or a return to INIT could be reported to WL_SCAN as a successful scan with an empty BSS list. This directly explains why dladm scan-wifi may exit 0 while the trace contains no proof of scan completion. It does not by itself explain why no BSS was received.

The patch now treats a changed net80211 scan counter as completion (including an empty completed scan), a transition beyond SCAN as a selected-BSS path, stop/INIT as interruption, and an unchanged state at the existing 10-second bound as ETIMEDOUT. Non-timeout sleep errors are propagated. The command ACK is not used as a scan-completion signal.

## Changes

- iwx/build/if_iwx_illumos.c: arm the scan flag before the synchronous UMAC request; clear it on request error.
- iwx/iwx_glue.c: make WL_SCAN distinguish completion from interruption/timeout.
- iwx/iwx_scan_wait.h: shared deterministic state classifier used by production and host tests.
- wifi-ax101/tests/run106-scan-wait-model.c and run106-scan-contract.py: exercise completed-empty, counter wrap, pending/ACK-only, selected-state, stop, INIT and timeout contracts; check source integration and retained RX descriptor/length/DMA/MPDU guards; verify both old defects are caught by negative controls.

No channel/regulatory flags, passive/active scan policy, API version, firmware image, RX DMA ownership, RX mbuf bounds, attach/detach lifecycle, GLDv3 publisher, or pinned dependency was changed.

## Remaining unresolved cause

The source fixes close two confirmed contract defects, but the actual reason RUN500 did not observe a firmware completion or any beacon/probe-response is not proven by the supplied capture. Channel/NVM/MCC/antenna runtime values and scan notification packet payloads were not captured. RX transport and MPDU guards were inspected and are regression-checked, not rewritten. Physical Wi-Fi acceptance remains open until the fixed module is independently installed and the laptop demonstrates SSID/BSSID, WPA2, DHCP, DNS and Internet connectivity.
