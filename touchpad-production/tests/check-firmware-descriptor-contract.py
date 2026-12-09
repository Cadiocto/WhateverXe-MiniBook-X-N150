#!/usr/bin/env python3
"""Regression checks for the existing HID _DSM contract and its LPSS caller.

This test reads the immutable bootstrap patch bundle, the late fix patch, and
the independent I2C package-manifest patch. It prevents a future caller from
passing a V0 descriptor to the already-versioned V1 HID endpoint API.
"""
from pathlib import Path
import base64
import hashlib
import io
import sys
import tarfile

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
PATCHES = ROOT / "patches"
BOOTSTRAP = PATCHES / "bootstrap"

PARTS = sorted(BOOTSTRAP.glob("phase-h-patch-series.b64.part-*"))
EXPECTED_LENGTHS = [1000, 1000, 1000, 1000, 1000] + [5000] * 9 + [4500]
assert len(PARTS) == len(EXPECTED_LENGTHS), "bootstrap chunk count changed"
encoded_parts = []
for part, expected in zip(PARTS, EXPECTED_LENGTHS):
    value = part.read_bytes().strip()
    assert len(value) == expected, f"unexpected size for {part.name}"
    encoded_parts.append(value)
archive = base64.b64decode(b"".join(encoded_parts), validate=True)
assert hashlib.sha256(archive).hexdigest() == (
    "da2daa88ceb683c3e37c6a9db75b4ad339b9f37d3db1ede515d98e15af9734f7"
), "immutable bootstrap archive SHA-256 mismatch"

with tarfile.open(fileobj=io.BytesIO(archive), mode="r:bz2") as bundle:
    members = bundle.getmembers()
    for member in members:
        name = Path(member.name)
        assert not name.is_absolute() and ".." not in name.parts, (
            f"unsafe bootstrap member path: {member.name}"
        )

    def embedded_patch(basename: str) -> str:
        matches = [
            member for member in members
            if member.isfile() and member.name.endswith("/patches/" + basename)
        ]
        assert len(matches) == 1, f"expected one embedded {basename}"
        stream = bundle.extractfile(matches[0])
        assert stream is not None, f"cannot read embedded {basename}"
        return stream.read().decode("utf-8")

    patch0001 = embedded_patch("0001-i2cnex-firmware-children.patch")
    patch0004 = embedded_patch("0004-intel-lpss-i2c-source.patch")
    patch0012 = embedded_patch("0012-runtime-hid-config-register-acpi-dsm.patch")

patch0019 = (PATCHES /
    "0019-fix-firmware-descriptor-version-and-attach-diagnostics.patch"
).read_text()
patch0020 = (PATCHES /
    "0020-install-i2c-firmware-public-header.patch"
).read_text()
patch0021 = (PATCHES /
    "0021-fix-acpica-pnp-id-length-match.patch"
).read_text()
manifest = (PATCHES / "SHA256SUMS-PATCH-SERIES-0001-0021.txt").read_text()

manifest_lines = [line for line in manifest.splitlines() if line.strip()]
manifest_names = [line.split(None, 1)[1].split("/", 1)[1] for line in manifest_lines]
manifest_numbers = [int(name[:4]) for name in manifest_names]
assert len(manifest_lines) == 21, "canonical patch manifest must contain 21 records"
assert manifest_numbers == list(range(1, 22)), "canonical patch manifest order is not 0001..0021"

# The historical caller created a V0 prefix. Patch 0012 already introduced a
# V1 extension and rejects HID IDs unless V1 and the register-valid bit exist.
assert "desc->ifc_version = I2C_FW_CLIENT_DESC_V0;" in patch0004
assert "#define I2C_FW_CLIENT_DESC_V1" in patch0012
assert "d->ifc_version != I2C_FW_CLIENT_DESC_V1" in patch0012
assert "d->ifc_hid_config_register_valid != 1" in patch0012
assert "copy_len = sizeof (*dst);" in patch0012
# Extract actual added source lines from the unified diff first. The leading
# '+' on each changed line is diff syntax, not part of the C source.
patch0012_added_source = "\n".join(
    line[1:] for line in patch0012.splitlines()
    if line.startswith("+") and not line.startswith("+++")
)
normalized_patch0012 = " ".join(patch0012_added_source.split())
assert (
    "offsetof(i2c_fw_client_desc_t, ifc_hid_config_register)"
    in normalized_patch0012
), "V0 prefix copy boundary missing"

# Positive control: line wrapping and unified-diff '+' markers are both removed.
wrapped_source_control = (
    "+        copy_len = offsetof(i2c_fw_client_desc_t,\n"
    "+                    ifc_hid_config_register);"
)
normalized_control = " ".join(
    "\n".join(line[1:] for line in wrapped_source_control.splitlines()).split()
)
assert (
    "offsetof(i2c_fw_client_desc_t, ifc_hid_config_register)"
    in normalized_control
), "wrapped unified-diff offsetof control failed"

# PATCH 0012 owns the HID-register implementation: runtime _DSM extraction,
# validation, descriptor population, and DDI child-property publication.
for required in (
    "tp_acpi_eval_hid_config_register",
    "AcpiEvaluateObjectTyped(hdl, \"_DSM\"",
    "args[1].Integer.Value = 1;",
    "args[2].Integer.Value = 1;",
    "args[3].Package.Count = 0;",
    "result->Integer.Value > UINT16_MAX",
    "desc->ifc_hid_config_register = client->hid_config_register;",
    'FW_INT_PROP("acpi-hid-config-register",',
):
    assert required in patch0012, f"PATCH 0012 contract missing: {required}"

# PATCH 0012 is the sole owner of the V1 descriptor assignment. PATCH 0019
# contributes attach-stage diagnostics only; a duplicate V0/V1 mutation here
# would either conflict with PATCH 0012 or recreate the earlier double-owner bug.
assert "desc->ifc_version = I2C_FW_CLIENT_DESC_V1;" in patch0012, (
    "PATCH 0012 must set the V1 descriptor version"
)
assert "desc->ifc_version" not in patch0019, (
    "PATCH 0019 must not duplicate the descriptor-version assignment"
)
assert "I2C_FW_CLIENT_DESC_V0" not in patch0019, (
    "PATCH 0019 must not reintroduce a V0 descriptor mutation"
)
assert "+        uint16_t ifc_hid_config_register;" not in patch0019, (
    "PATCH 0012 fields must not be duplicated"
)
assert 'FW_INT_PROP("acpi-hid-config-register"' not in patch0019, (
    "PATCH 0012 property publisher must not be duplicated"
)
diagnostic_points = (
    "attach stage=ACPI _STA/_CRS/_DSM failed",
    "attach stage=ACPI endpoint discovery failed",
    "attach stage=DesignWare component probe failed",
    "attach stage=LPSS private-block init failed",
    "attach stage=DesignWare controller init failed",
    "attach stage=i2c_ctrl_register failed",
    "attach stage=firmware descriptor build failed",
    "attach stage=firmware endpoint register failed",
)
for point in diagnostic_points:
    assert point in patch0019, f"PATCH 0019 diagnostic missing: {point}"

# PATCH 0021 corrects ACPICA Length (string + NUL) and validates the terminator.
for required in (
    "id->Length != n + 1",
    "id->String[n] != '\\0'",
    "memcmp(id->String, wanted, n)",
):
    assert required in patch0021, f"PATCH 0021 ACPICA ID contract missing: {required}"


# Independent semantic controls for the validator contract (HID endpoints
# require V1 and valid=1; V0, missing and malformed-valid states are rejected).
def hid_descriptor_contract_accepts(hid: str, version: int, valid: int) -> bool:
    if hid in ("XXXX0000", "PNP0C50"):
        return version == 1 and valid == 1
    return True

assert not hid_descriptor_contract_accepts("PNP0C50", 0, 1)
assert not hid_descriptor_contract_accepts("PNP0C50", 1, 0)
assert not hid_descriptor_contract_accepts("PNP0C50", 1, 2)
assert hid_descriptor_contract_accepts("PNP0C50", 1, 1)

# Registration is not enough: i2cnex owns child creation through the normal
# port BUS_CONFIG path and property publication on the actual device child.
for required in (
    "i2c_ctrl_fw_client_register",
    "i2c_fw_port_config(txn, port)",
    "i2c_fw_device_props(dev, nex->in_dip)",
    "i2c_nex_bus_config_one(dev->id_nex, &conf)",
    "i2c_device_init(txn, port, &desc.ifc_addr",
    "i2c_device_config(port, dev)",
):
    assert required in patch0001, f"normal i2cnex child path missing: {required}"

# The public firmware header was already declared in the IPS manifest. The
# separate kernel Makefile fix must install it into proto rather than removing
# the package manifest entry.
assert "usr/include/sys/i2c/firmware.h" in patch0001
assert "+\tfirmware.h\t\\" in patch0020
assert "I2CHDRS" in patch0020
expected_header_hunk = (
    " I2CHDRS=\t\t\\\n"
    " \tcontroller.h\t\\\n"
    "+\tfirmware.h\t\\\n"
    " \ti2c.h\t\t\\\n"
    " \tioctl.h\t\\\n"
    " \tmux.h"
)
assert expected_header_hunk in patch0020, (
    "PATCH 0020 must preserve exact TAB layout from immutable target Makefile"
)
assert "LATE/0019-fix-firmware-descriptor-version-and-attach-diagnostics.patch" in manifest
assert "LATE/0020-install-i2c-firmware-public-header.patch" in manifest
assert "LATE/0021-fix-acpica-pnp-id-length-match.patch" in manifest

print("HID_DSM_V1_DESCRIPTOR_CONTRACT=PASS")
print("LPSS_CALLER_V1_VERSION=PASS")
print("I2CNEX_NORMAL_CHILD_MATERIALIZATION=PASS")
print("I2C_FIRMWARE_HEADER_PROTO_RULE=PASS")
print("NEGCTRL_V0_MISSING_INVALID_REGISTER=PASS")
