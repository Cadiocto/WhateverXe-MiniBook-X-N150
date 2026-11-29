#!/usr/bin/env python3
"""Run FIX-011 R2 regressions against the actual generated package tree."""
from __future__ import annotations
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

PARSER_CALL = 'python3 "$ROOT/verify-ax101-prtconf.py" "$TMP"'

def check(condition, message):
    if not condition:
        raise AssertionError(message)

def load_test_module(path):
    spec = importlib.util.spec_from_file_location("packaged_fix011_test", str(path))
    if spec is None or spec.loader is None:
        raise AssertionError("cannot load packaged FIX-011 test helpers")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def assert_r2_binding(root):
    root = Path(root)
    canonical = root / "source/fix011/verify-ax101-prtconf.py"
    active = root / "verify-ax101-prtconf.py"
    preflight = root / "preflight.sh"
    if not canonical.is_file() or not active.is_file() or not preflight.is_file():
        raise ValueError("missing FIX-011 R2 chain file")
    if active.read_bytes() != canonical.read_bytes():
        raise ValueError("active root parser is not byte-identical to canonical FIX-011 R2")
    if PARSER_CALL.encode("utf-8") not in preflight.read_bytes():
        raise ValueError("preflight does not call root-level R2 parser")
    return hashlib.sha256(active.read_bytes()).hexdigest()

def make_stubs(root):
    root = Path(root)
    bindir = root / "bin"
    bindir.mkdir(parents=True, exist_ok=True)
    stubs = {
        "id": "#!/bin/sh\necho 0\n",
        "uname": "#!/bin/sh\necho illumos-c893fd03ad\n",
        "isainfo": "#!/bin/sh\necho amd64\n",
        "prtconf": '#!/bin/sh\n[ "$1" = "-pv" ] || exit 9\ncat "$AX101_PRTCONF_FIXTURE"\n',
        "dladm": "#!/bin/sh\nexit 0\n",
        "dtrace": "#!/bin/sh\nexit 0\n",
        "devfsadm": "#!/bin/sh\nexit 0\n",
    }
    for name, body in stubs.items():
        p = bindir / name
        p.write_text(body, encoding="utf-8")
        p.chmod(0o755)
    env = os.environ.copy()
    env["PATH"] = str(bindir) + os.pathsep + "/usr/bin:/bin"
    env["TMPDIR"] = str(root)
    return env

def execute_preflight(preflight, env, cwd):
    return subprocess.run(
        ["bash", str(preflight)], cwd=str(cwd), env=env,
        text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: test-run207-packaging-recovery.py PACKAGE_ROOT")
    root = Path(sys.argv[1]).resolve()
    parser = root / "verify-ax101-prtconf.py"
    preflight = root / "preflight.sh"
    install = root / "install.sh"
    fixture = root / "source/fix011/tests/fixtures/prtconf-ax101-node-000009.txt"
    fix_test = root / "source/fix011/tests/test-ax101-prtconf.py"
    check(all(p.is_file() for p in (parser, preflight, install, fixture, fix_test)),
          "actual package tree is missing required FIX-011 R2 inputs")

    parser_sha = assert_r2_binding(root)
    fixture_text = fixture.read_text(encoding="utf-8")

    # The R2 negative-control helper is repointed at the active packaged parser,
    # the same path invoked by the working root preflight.
    helpers = load_test_module(fix_test)
    helpers.PARSER = parser
    helpers.PREFLIGHT = preflight
    helpers.FIXTURE = fixture
    rejected = helpers.parser_negative_controls(fixture_text)
    check(rejected == 21, "active package parser did not catch all 21 negative controls")

    # The full real Node 0x000009 fixture, including Nodes 8 and A, must pass.
    with tempfile.TemporaryDirectory(prefix="ax101-r2-package-preflight-") as td:
        work = Path(td)
        good = work / "prtconf-full.txt"
        good.write_text(fixture_text, encoding="utf-8")
        env = make_stubs(work)
        env["AX101_PRTCONF_FIXTURE"] = str(good)
        result = execute_preflight(preflight, env, work)
        check(result.returncode == 0 and "PREFLIGHT=PASS" in result.stdout
              and "AX101_NODE=0x000009" in result.stdout,
              "real full Node 0x000009 failed through packaged preflight: " + result.stdout)

        # Generic alias first, subsystem-qualified alias second: still PASS.
        lines = fixture_text.splitlines()
        found = False
        for index, line in enumerate(lines):
            if line.lstrip().startswith("compatible:") and "54f0" in line.lower():
                indent = line[:len(line) - len(line.lstrip())]
                lines[index] = (indent + "compatible: 'pciex8086,54f0' + "
                                "'pci8086,54f0.8086.244.0'")
                found = True
                break
        check(found, "target Node compatible list not found")
        reordered = work / "prtconf-compatible-reordered.txt"
        reordered.write_text("\n".join(lines) + "\n", encoding="utf-8")
        env["AX101_PRTCONF_FIXTURE"] = str(reordered)
        result = execute_preflight(preflight, env, work)
        check(result.returncode == 0 and "AX101_IDENTITY=PASS" in result.stdout,
              "generic-first compatible aliases rejected by packaged preflight: " + result.stdout)

        # Caller cwd is outside the bundle directory.
        env["AX101_PRTCONF_FIXTURE"] = str(good)
        other_cwd = work / "unrelated-working-directory"
        other_cwd.mkdir()
        result = execute_preflight(preflight, env, other_cwd)
        check(result.returncode == 0 and "PREFLIGHT=PASS" in result.stdout,
              "preflight depends on caller working directory: " + result.stdout)

        # Both wrong PCI device and changed subsystem must fail through preflight.
        mutations = (
            helpers.replace_node_property(fixture_text, "device-id", "000051f0"),
            helpers.replace_node_property(fixture_text, "subsystem-id", "00000245"),
        )
        preflight_closed = 0
        for index, mutant in enumerate(mutations):
            bad = work / ("bad-prtconf-%d.txt" % index)
            bad.write_text(mutant, encoding="utf-8")
            env["AX101_PRTCONF_FIXTURE"] = str(bad)
            result = execute_preflight(preflight, env, work)
            if result.returncode != 0 and "PREFLIGHT=NOT_PROVEN" in result.stdout:
                preflight_closed += 1
        check(preflight_closed == 2, "wrong PCI/subsystem was not rejected by packaged preflight")

    # Check the actual production installer bytes against the FIX-011 fixture.
    install_fixture = root / "source/fix011/tests/fixtures/install.sh"
    check(install.read_bytes() == install_fixture.read_bytes(),
          "working installer differs from identity-checked production installer")
    install_text = install.read_text(encoding="utf-8")
    pre_idx = install_text.find('"$ROOT/preflight.sh"')
    manual_idx = install_text.find('"$ROOT/install-manual.sh"')
    check(pre_idx >= 0 and manual_idx > pre_idx,
          "install.sh does not run preflight before install-manual")

    # Exercise actual install.sh with a wrong PCI identity. Post-preflight
    # scripts are marker stubs; none may run when preflight fails.
    fail_closed = 0
    for index, property_name, bad_value in (
        (0, "device-id", "000051f0"),
        (1, "subsystem-id", "00000245"),
    ):
        with tempfile.TemporaryDirectory(prefix="ax101-r2-installer-negative-") as td:
            work = Path(td)
            for name in ("install.sh", "preflight.sh", "verify-ax101-prtconf.py"):
                shutil.copy2(root / name, work / name)
            (work / "verify-bundle.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            actions = ("install-manual.sh", "register-driver.sh",
                       "load-and-verify-attach.sh", "physical-ax101-validation.sh")
            action_log = work / "post-preflight-actions.log"
            for action in actions:
                body = ("#!/bin/sh\nprintf '%s\\n' '" + action +
                        "' >> \"$AX101_POST_PREFLIGHT_ACTIONS\"\n")
                (work / action).write_text(body, encoding="utf-8")
            for path in work.iterdir():
                if path.suffix == ".sh":
                    path.chmod(0o755)
            bad_data = helpers.replace_node_property(fixture_text, property_name, bad_value)
            bad = work / "bad-prtconf.txt"
            bad.write_text(bad_data, encoding="utf-8")
            env = make_stubs(work / "stub-root")
            env["AX101_PRTCONF_FIXTURE"] = str(bad)
            env["AX101_POST_PREFLIGHT_ACTIONS"] = str(action_log)
            result = subprocess.run(
                ["bash", str(work / "install.sh"), str(work / "evidence")],
                cwd=str(work.parent), env=env, text=True,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
            if (result.returncode != 0 and "PREFLIGHT=NOT_PROVEN" in result.stdout
                    and not action_log.exists()):
                fail_closed += 1
    check(fail_closed == 2, "installer continued after failed preflight")

    # Adversarial package: canonical R2 remains in source/fix011, but the
    # active root parser is replaced with a deterministic legacy first-token
    # parser stub. The preflight still points at that root path, so the binding
    # guard must catch the stale installed copy.
    stale_caught = False
    with tempfile.TemporaryDirectory(prefix="ax101-stale-parser-negative-") as td:
        mutant_root = Path(td)
        (mutant_root / "source/fix011").mkdir(parents=True)
        shutil.copy2(root / "preflight.sh", mutant_root / "preflight.sh")
        shutil.copy2(root / "source/fix011/verify-ax101-prtconf.py",
                     mutant_root / "source/fix011/verify-ax101-prtconf.py")
        legacy_parser = (
            "#!/usr/bin/env python3\\n"
            "# simulated obsolete FIX-011 single-compatible-token parser\\n"
            "import sys\\n"
            "print('AX101_IDENTITY=NOT_PROVEN: legacy parser')\\n"
            "raise SystemExit(2)\\n"
        )
        (mutant_root / "verify-ax101-prtconf.py").write_text(
            legacy_parser, encoding="utf-8")
        try:
            assert_r2_binding(mutant_root)
        except ValueError:
            stale_caught = True
    check(stale_caught, "stale root parser negative control was not caught")

    print("AX101_PRTCONF_NODE_SCOPE=PASS")
    print("AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS=21/21 PASS")
    print("AX101_GENERIC_ALIAS_REORDER=PASS")
    print("AX101_PREFLIGHT_CWD_INDEPENDENCE=PASS")
    print("AX101_PREFLIGHT_INSTALL_FAIL_CLOSED=2/2 PASS")
    print("R2_ACTIVE_PARSER_SHA256=" + parser_sha)
    print("STALE_PARSER_NEGATIVE_CONTROL=CAUGHT")
    print("RUN207_PACKAGING_RECOVERY_INSTALL_CHAIN=PASS")

if __name__ == "__main__":
    main()
