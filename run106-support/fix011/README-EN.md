
## Strict PCI Node preflight

Before installation, `preflight.sh` parses `prtconf -pv` as separate `Node` blocks. All AX101 properties must belong to one node: `vendor-id=00008086`, `device-id=000054f0`, `subsystem-vendor-id=00008086`, `subsystem-id=00000244`, `unit-address=14,3`, and compatible `pciex8086,54f0.8086.244.0`. illumos eight-digit hexadecimal values are normalized numerically. Properties from neighboring PCI devices are never combined. This preflight requires `python3`; missing, incomplete or conflicting evidence stops installation before `install-manual.sh`.
