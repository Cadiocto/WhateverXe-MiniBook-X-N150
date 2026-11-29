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

def parser_negative_controls(source):
    # Each single-property deletion is rejected, as are foreign/mismatched IDs.
    start = source.index("Node 0x000009")
    end = source.index("Node 0x00000a", start)
    target = source[start:end]
    before = source[:start]
    after = source[end:]
    mutations = [
        before + target.replace("vendor-id: 00008086", "vendor-id: 000010ec", 1) + after,
        before + target.replace("device-id: 000054f0", "device-id: 000051f0", 1) + after,
        before + target.replace("subsystem-vendor-id: 00008086", "subsystem-vendor-id: 000010ec", 1) + after,
        before + target.replace("subsystem-id: 00000244", "subsystem-id: 00000245", 1) + after,
        before + target.replace("pciex8086,54f0.8086.244.0", "pciex8086,51f0.8086.244.0", 1) + after,
        before + target.replace("unit-address: '14,3'", "unit-address: '14,2'", 1) + after,
    ]
    for prop in ("vendor-id", "device-id", "subsystem-vendor-id", "subsystem-id", "compatible", "unit-address"):
        start = source.index("Node 0x000009")
        end = source.index("Node 0x00000a", start)
        block = source[start:end]
        line = next(line for line in block.splitlines() if line.strip().startswith(prop + ":"))
        mutations.append(before + block.replace(line + "\n", "", 1) + source[end:])
    # A different bus/function and PCI data split between nodes must not be pooled.
    mutations.append(before + target.replace("unit-address: '14,3'", "unit-address: '15,3'", 1) + after)
    mutations.append("\n".join((
        "Node 0x000009", "    compatible: 'pciex8086,54f0.8086.244.0' + ...",
        "    unit-address: '14,3'", "    vendor-id: 00008086", "    device-id: 000054f0",
        "Node 0x00000b", "    subsystem-vendor-id: 00008086", "    subsystem-id: 00000244", "")))
    target = source[source.index("Node 0x000009"):source.index("Node 0x00000a")]
    mutations.append(source + target)
    with tempfile.TemporaryDirectory(prefix="ax101-node-negative-") as td:
        base = Path(td)
        rejected = 0
        for i, mutant in enumerate(mutations):
            path = base / f"mutant-{i}.txt"
            path.write_text(mutant)
            result = run([sys.executable, str(PARSER), str(path)], os.environ.copy(), success=False)
            if "AX101_IDENTITY=NOT_PROVEN" not in result.stdout:
                raise AssertionError(f"mutant {i} lacked fail-closed identity result: {result.stdout}")
            rejected += 1
    if rejected != 15:
        raise AssertionError(f"expected 15 PCI negative controls, caught {rejected}")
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
        bad.write_text(source.replace("device-id: 000054f0", "device-id: 000051f0", 1))
        env["AX101_PRTCONF_FIXTURE"] = str(bad)
        install_root = root / "installer"
        install_root.mkdir()
        for source_path, name in ((INSTALL, "install.sh"), (PREFLIGHT, "preflight.sh"), (PARSER, 'verify-ax101-prtconf.py')):
            shutil.copy2(source_path, install_root / name)
        (install_root / "verify-bundle.sh").write_text("#!/usr/bin/bash\nexit 0\n")
        (install_root / "install-manual.sh").write_text("#!/usr/bin/bash\nprintf 'RAN\\n' > \"$AX101_INSTALL_MARKER\"\n")
        for name in ("register-driver.sh", "load-and-verify-attach.sh", "physical-ax101-validation.sh"):
            (install_root / name).write_text("#!/usr/bin/bash\nexit 0\n")
        for path in install_root.iterdir():
            path.chmod(0o755)
        marker = root / "manual-install-was-run"
        env["AX101_INSTALL_MARKER"] = str(marker)
        result = run(["bash", str(install_root / "install.sh"), str(root / "evidence")],
                    env, success=False)
        if "PREFLIGHT=NOT_PROVEN" not in result.stdout or marker.exists():
            raise AssertionError("install.sh did not stop before manual installation: " + result.stdout)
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
    print(f"AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS={negative}/15 PASS")
    print(f"AX101_PREFLIGHT_INSTALL_FAIL_CLOSED={integration}/2 PASS")


if __name__ == "__main__":
    main()
