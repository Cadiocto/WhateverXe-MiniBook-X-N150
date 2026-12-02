# Read-only ACPI collection for CHUWI MiniBook X N150

The first hardware diagnostic archive did not contain usable ACPI tables: its
collector invoked `acpidump -b -o acpi-tables.bin`, then trusted exit status 0
although the output file was empty. On the target OpenIndiana build, `acpidump
-h` documents `-b` as writing separate binary table files and `-o` as redirecting
the textual dump. `acpixtract` consumes that textual dump to create individual
binary tables.

## Run on the target laptop

Run as root (or through `pfexec`) because the firmware table interface may
require elevated privileges:

```sh
pfexec ./collect-acpi-tables.ksh /var/tmp/chuwi-touchpad-acpi
```

The output path must not already contain `acpidump.txt`, `SHA256SUMS.txt`, or a
`tables/` directory. The script refuses to reuse stale output.

The collector is read-only with respect to the hardware. It does not scan I2C
addresses, access I2C clients, write MMIO registers, reset the controller,
change device power, load a module, or modify firmware. It writes files only to
the selected output directory.

It requires all of the following before reporting collection success:

- successful `acpidump -o acpidump.txt`;
- a non-empty text dump that identifies DSDT;
- successful `acpixtract -a`;
- a non-empty extracted DSDT binary;
- a SHA-256 manifest containing both hashes and relative filenames, verified
  against the generated files.

`iasl -d` is best-effort: if disassembly fails, the binary tables are retained
and the result is reported as `IASL_DISASSEMBLY=PARTIAL`. The raw text and binary
tables remain the source of truth.

After collection, archive the complete output directory without editing its
contents. Inspect `tables/*.dsl` for the actual I2C3 child `_HID`/`_CID`/`_CRS`,
`I2CSerialBus`, `GpioInt`, and power-resource declarations. Do not use the
unverified `XXXX0000`, `0x2C`, `0911:5288`, or `TPD0` leads until the dump
confirms them.

## Local deterministic tests

On a development host with Python 3 and a POSIX shell:

```sh
/bin/sh -n collect-acpi-tables.ksh
python3 test-collector.py
```

The tests use stub `acpidump`, `acpixtract`, `iasl`, and `digest` commands. They
do not read firmware or contact hardware.
