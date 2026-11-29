#!/usr/bin/env python3
"""Node-scoped AX101 prtconf regression and fail-closed installer test."""
from __future__ import annotations
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SUPPORT = HERE.parent
OVERLAY_OFFLINE = SUPPORT / "offline"
FIXTURE = HERE / "fixtures/prtconf-ax101-node-000009.txt"
PARSER = (OVERLAY_OFFLINE / "verify-ax101-prtconf.py"
          if (OVERLAY_OFFLINE / "verify-ax101-prtconf.py").is_file()
          else SUPPORT / "verify-ax101-prtconf.py")
PREFLIGHT = (OVERLAY_OFFLINE / "preflight.sh"
             if (OVERLAY_OFFLINE / "preflight.sh").is_file()
             else SUPPORT / "preflight.sh")
INSTALL = (OVERLAY_OFFLINE / "install.sh"
           if (OVERLAY_OFFLINE / "install.sh").is_file()
           else HERE / "fixtures/install.sh")
EXPECTED_INSTALL_SHA256 = "ec0ffd2e02a88216c6809451ab1518c51565bde90af29b1a0bf5b87a3a2fca15"

def run(args, env, success=True):
    p = subprocess.run(args, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if success and p.returncode != 0:
        raise AssertionError(f"expected success {args}: {p.stdout}")
    if not success and p.returncode == 0:
        raise AssertionError(f"expected closed failure {args}: {p.stdout}")
    return p

def make_legacy():
    props = {
        "compatible": "'pciex8086,54f0.8086.244.0'",
        "unit-address": "'14,3'", "subsystem-id": "00000244",
        "subsystem-vendor-id": "00008086", "device-id": "000054f0",
        "vendor-id": "00008086",
    }
    lines = ["Node 0x000009"]
    for key, value in props.items():
        lines.extend((f"    name='{key}' type=0x1", f"        value={value}"))
    return "\n".join(lines) + "\n"

def make_command_stubs(root):
    bindir = root / "bin"
    bindir.mkdir()
    stubs = {
        "id": "#!/bin/bash\necho 0\n",
        "uname": "#!/bin/bash\necho illumos-c893fd03ad\n",
        "isainfo": "#!/bin/bash\necho amd64\n",
        "prtconf": '#!/bin/bash\n[ "${1:-}" = -pv ] || exit 9\ncat "$AX101_PRTCONF_FIXTURE"\n',
        "dladm": "#!/bin/bash\nexit 0\n",
        "dtrace": "#!/bin/bash\nexit 0\n",
        "devfsadm": "#!/bin/bash\nexit 0\n",
    }
    for name, body in stubs.items():
        path = bindir / name
        path.write_text(body)
        path.chmod(0o755)
    env = os.environ.copy()
    env["PATH"] = str(bindir) + os.pathsep + "/usr/bin:/bin"
    env["TMPDIR"] = str(root)
    return env



def target_node_span(source):
    lines = source.splitlines(keepends=True)
    start_line = next(
        (index for index, line in enumerate(lines)
         if line.lstrip(" \t").startswith("Node 0x000009")),
        None,
    )
    if start_line is None:
        raise AssertionError("prtconf fixture has no target Node 0x000009")
    end_line = next(
        (index for index in range(start_line + 1, len(lines))
         if lines[index].lstrip(" \t").startswith("Node 0x")),
        len(lines),
    )
    start = sum(len(line) for line in lines[:start_line])
    end = sum(len(line) for line in lines[:end_line])
    return start, end


def replace_node_property(source, prop, value):
    start, end = target_node_span(source)
    block_lines = source[start:end].splitlines(keepends=True)
    matches = [index for index, line in enumerate(block_lines)
               if line.lstrip(" \t").startswith(prop + ":")]
    if len(matches) != 1:
        raise AssertionError(
            "expected exactly one target Node property " + prop +
            ", found " + str(len(matches))
        )
    index = matches[0]
    line = block_lines[index]
    indent = line[:len(line) - len(line.lstrip(" \t"))]
    ending = "\r\n" if line.endswith("\r\n") else "\n" if line.endswith("\n") else ""
    block_lines[index] = indent + prop + ": " + value + ending
    return source[:start] + "".join(block_lines) + source[end:]


def remove_node_property(source, prop):
    start, end = target_node_span(source)
    block_lines = source[start:end].splitlines(keepends=True)
    matches = [index for index, line in enumerate(block_lines)
               if line.lstrip(" \t").startswith(prop + ":")]
    if len(matches) != 1:
        raise AssertionError(
            "expected exactly one target Node property to remove " + prop +
            ", found " + str(len(matches))
        )
    del block_lines[matches[0]]
    return source[:start] + "".join(block_lines) + source[end:]


def parser_negative_controls(source):
    # Mutate exact Node 0x000009 property lines while preserving real illumos
    # spacing (two spaces after the colon) and never edit a neighbouring Node.
    mutations = [
        replace_node_property(source, "vendor-id", "000010ec"),
        replace_node_property(source, "device-id", "000051f0"),
        replace_node_property(source, "subsystem-vendor-id", "000010ec"),
        replace_node_property(source, "subsystem-id", "00000245"),
        replace_node_property(source, "unit-address", "'14,2'"),
        replace_node_property(source, "unit-address", "'15,3'"),
    ]
    for prop in ("vendor-id", "device-id", "subsystem-vendor-id",
                 "subsystem-id", "compatible", "unit-address"):
        mutations.append(remove_node_property(source, prop))

    start, end = target_node_span(source)
    target = source[start:end]
    before, after = source[:start], source[end:]

    # No aggregation across nodes: each half alone is insufficient.
    mutations.append("\n".join((
        "Node 0x000009",
        "    compatible: 'pciex8086,54f0.8086.244.0'",
        "    unit-address: '14,3'",
        "    vendor-id: 00008086",
        "    device-id: 000054f0",
        "Node 0x00000b",
        "    subsystem-vendor-id: 00008086",
        "    subsystem-id: 00000244",
        "",
    )))

    # Ambiguous duplicate AX101 node must fail closed.
    mutations.append(source + target)

    # Neighbouring Intel PCI nodes (54ef, 54e8, ...) must not substitute for CNVW.
    mutations.append(before + after)

    # The property is an alias list: only a complete subsystem-qualified alias
    # proves identity. Generic-only, wrong-subsystem, partial and wrong-device
    # lists all fail closed.
    start, end = target_node_span(source)
    target = source[start:end]
    compatible_line = next(line for line in target.splitlines()
                           if line.strip().startswith("compatible:"))
    mutations.append(replace_node_property(
        source, "compatible", "'pciex8086,54f0' + 'pciexclass,028000'"))
    mutations.append(replace_node_property(
        source, "compatible", "'pciex8086,54f0.8086.245.0'"))
    mutations.append(replace_node_property(
        source, "compatible", "'pciex8086,54f0.8086.24'"))
    mutations.append(replace_node_property(
        source, "compatible", compatible_line.split(":", 1)[1].strip().replace("54f0", "51f0")))

    # Empty and damaged prtconf output cannot be interpreted as absence of a
    # required property from a different device; both are an explicit failure.
    mutations.extend(("", "prtconf output is truncated/corrupt and has no Node blocks\n"))

    with tempfile.TemporaryDirectory(prefix="ax101-node-negative-") as td:
        base = Path(td)
        rejected = 0
        for index, mutant in enumerate(mutations):
            path = base / ("mutant-" + str(index) + ".txt")
            path.write_text(mutant, encoding="utf-8")
            result = run([sys.executable, str(PARSER), str(path)],
                         os.environ.copy(), success=False)
            if "AX101_IDENTITY=NOT_PROVEN" not in result.stdout:
                raise AssertionError(
                    "mutant " + str(index) + " did not fail closed: " + result.stdout
                )
            rejected += 1
    if rejected != 21:
        raise AssertionError("expected 21 PCI negative controls, caught " + str(rejected))
    return rejected


def preflight_and_install_fail_closed(source):
    with tempfile.TemporaryDirectory(prefix="ax101-preflight-integraty-") as td:
        root = Path(td)
        env = make_command_stubs(root)
        good = root / "good-prtconf.txt"
        good.write_text(source)
        env["AX101_PRTCONF_FIXTURE"] = str(good)
        positive = run(["bash", str(PREFLIGHT)], env)
        if "PREFLIGHT=PASS" not in positive.stdout:
            raise AssertionError( positive.stdout)

        bad = root / "foreign-prtconf.txt"
        bad.write_text(replace_node_property(source, "device-id", "000051f0"))
        env["AX101_PRTCONF_FIXTURE"] = str(bad)
        install_root = root / "installer"
        install_root.mkdir()
        for source_path, name in ((INSTALL, "install.sh"), (PREFLIGHT, "preflight.sh"), (PARSER, 'verify-ax101-prtconf.py')):
            shutil.copy2(source_path, install_root / name)
        (install_root / "verify-bundle.sh").write_text("#!/usr/bin/bash\nexit 0\n")
        post_actions = ("install-manual.sh", "register-driver.sh",
                        "load-and-verify-attach.sh", "physical-ax101-validation.sh")
        for name in post_actions:
            (install_root / name).write_text(
                "#!/usr/bin/bash\nprintf '%s\\n' '" + name +
                "' >> \"$AX101_POST_PREFLIGHT_ACTIONS\"\n"
            )
        for path in install_root.iterdir():
            path.chmod(0o755)
        action_log = root / "post-preflight-actions.log"
        env["AX101_POST_PREFLIGHT_ACTIONS"] = str(action_log)
        result = run(["bash", str(install_root / "install.sh"), str(root / "evidence")],
                    env, success=False)
        if "PREFLIGHT=NOT_PROVEN" not in result.stdout or action_log.exists():
            raise AssertionError("install.sh ran a manual/registration/load/scan action after failed preflight: " + result.stdout)
    return 2


def main():
    if not all(path.is_file() for path in (FIXTURE, PARSER, PREFLIGHT, INSTALL)):
        raise SystemExit("FIX-011 regression input missing")
    if hashlib.sha256(INSTALL.read_bytes()).hexdigest() != EXPECTED_INSTALL_SHA256:
        raise SystemExit("installer regression fixture differs from the reviewed production install.sh")
    source = FIXTURE.read_text(encoding="utf-8")
    run([sys.executable, "-m", "py_compile", str(PARSER)], os.environ.copy())
    run(["bash", "-n", str(PREFLIGHT)], os.environ.copy())
    positive = run([sys.executable, str(PARSER), str(FIXTURE)], os.environ.copy())
    if "AX101_NODE=0x000009" not in positive.stdout or "AX101_IDENTITY=PASS" not in positive.stdout:
        raise AssertionError(positive.stdout)

    # The actual prtconf compatible property contains many aliases. A complete
    # subsystem-qualified PCI alias must still be recognized when it is not first.
    start = source.index("Node 0x000009")
    end = source.index("Node 0x00000a", start)
    block = source[start:end]
    compatible_line = next(line for line in block.splitlines()
                           if line.strip().startswith("compatible:"))
    reordered = source.replace(
        compatible_line,
        "            compatible: 'pciex8086,54f0' + 'pci8086,54f0.8086.244.0'",
        1,
    )
    reordered_path = FIXTURE.parent / "prtconf-reordered-compatible.tmp"
    try:
        reordered_path.write_text(reordered, encoding="utf-8")
        reordered_result = run([sys.executable, str(PARSER), str(reordered_path)], os.environ.copy())
        if "AX101_IDENTITY=PASS" not in reordered_result.stdout:
            raise AssertionError("subsystem-compatible alias after generic alias was rejected: " + reordered_result.stdout)
    finally:
        reordered_path.unlink(missing_ok=True)

    legacy_fd, legacy_name = tempfile.mkstemp(prefix="ax101-legacy-")
    os.close(legacy_fd)
    legacy = Path(legacy_name)
    try:
        legacy.write_text(make_legacy(), encoding="utf-8")
        old = run([sys.executable, str(PARSER), str(legacy)], os.environ.copy())
        if "AX101_IDENTITY=PASS" not in old.stdout:
            raise AssertionError("legacy name/value prtconf format rejected: " + old.stdout)
    finally:
        legacy.unlink(missing_ok=True)
    negative = parser_negative_controls(source)
    integration = preflight_and_install_fail_closed(source)
    print("AX101_PRTCONF_NODE_SCOPE=PASS")
    print(f"AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS={negative}/21 PASS")
    print(f"AX101_PREFLIGHT_INSTALL_FAIL_CLOSED={integration}/2 PASS")


if __name__ == "__main__":
    main()
