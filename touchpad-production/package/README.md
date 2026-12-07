# OpenIndiana install package

The production workflow creates this directory structure from the actual target
build output. It contains the native illumos kernel modules (not source files
or Linux .ko objects), the Intel LPSS I2C controller configuration, DACF rules,
installer, uninstaller, rollback helper, package manifest and PACKAGE.SHA256.

Before installation, verify the package on the laptop and confirm uname -v is
illumos-c893fd03ad. The installer refuses a different kernel, verifies all
checksums, backs up replaced files and registers driver aliases. It does not
load modules or issue I2C transactions. Reboot / driver activation and physical
touchpad testing are separate steps requiring explicit authorization.

The package is not considered available until the production Actions artifact
has been generated and its clean extraction check passes.
