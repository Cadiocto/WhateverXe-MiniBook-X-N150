# CHUWI MiniBook X N150 — OpenIndiana driver offline package

This directory supplies the configuration and installer scripts included in the production driver ZIP. The ZIP is a **driver package**, not a self-contained OpenIndiana IPS repository.

Target: OpenIndiana Hipster 2026.10, x86_64/amd64.

Exact kernel commit:
`c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`

Exact kernel tree:
`9d4100ed5e07833d4ccabb21341749c11dbfb6ee`

Exact runtime `uname -v` guard:
`illumos-c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`

The archive contains `i2cnex`, `intel_lpss_i2c`, and `tp_iichid`, the PCI/driver configuration, DACF rules, build identity, SHA-256 manifest, and install/uninstall/rollback/verification scripts. Installation is fail-closed on kernel identity and file checksum. It does not load modules or perform I2C/MMIO/GPIO operations.

See `INSTALL-RU.md` for the Russian installation and rollback procedure.
