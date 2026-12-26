#!/usr/bin/env python3
"""Pure host tests for A0/A1 request and pin guards; no GitHub or QEMU calls."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from a01_contracts import (EXPECTED, REQUEST_PATH, REQUEST_ID, REQUEST_ATTEMPT, STAGE_PAIR_SHA256, HISTORICAL_RETRY16_STAGE_PAIR_SHA256,
                           STAGE_PAIR_TREES, STAGE_PAIR_A0_TREE, STAGE_PAIR_MANIFESTS, regular_request_blob,
                           OWNER_AUTHORIZATION, PRIVATE_GATE_PROTO_AUTHORIZATION,
                           ARTIFACT_ACCESS_AUTHORIZATION, is_full_commit_sha, stage_pair_manifests_match,
                           GUEST_ONBLD_FMRI_PREFIX)
import a01_contracts as contract
import stage_pair
from prepare_a01 import read_request
from prepare_a01 import stage_pair_environment
REQUEST_TEMPLATE = HERE / "request-templates/RUN012-A0-A1-ONE-SHOT.json"
RETRY_NUMBER = REQUEST_ATTEMPT - 1
RETRY_TEMPLATE = HERE / f"request-templates/RUN012-A0-A1-RETRY-{RETRY_NUMBER}.json"


class TreeEntryTests(unittest.TestCase):
    def test_accepts_exact_regular_blob(self):
        entry = "100644 blob 0123456789abcdef0123456789abcdef01234567\t" + REQUEST_PATH
        self.assertTrue(regular_request_blob(entry))

    def test_rejects_executable_symlink_and_wrong_path(self):
        sha = "0123456789abcdef0123456789abcdef01234567"
        for entry in (
            f"100755 blob {sha}\t{REQUEST_PATH}",
            f"120000 blob {sha}\t{REQUEST_PATH}",
            f"100644 blob {sha}\tother/path.json",
            f"100644 tree {sha}\t{REQUEST_PATH}",
            f"100644 blob {sha}\tother/{REQUEST_PATH}",
            f"100644 blob not-a-sha\t{REQUEST_PATH}",
            "",
        ):
            with self.subTest(entry=entry):
                self.assertFalse(regular_request_blob(entry))


class GateProviderTests(unittest.TestCase):
    def test_gfx_private_provider_uses_platform_root(self):
        expected = "platform/i86pc/kernel/misc/amd64/gfx_private"
        gate_script = (HERE / "gate_sdk_a01.sh").read_text(encoding="utf-8")
        collector = (HERE / "collect_a01.py").read_text(encoding="utf-8")
        self.assertIn(expected, gate_script)
        self.assertIn('"gfx_private": ["' + expected + '"]', collector)
        self.assertNotIn("    kernel/misc/amd64/gfx_private", gate_script)


class GuestBuildDependencyTests(unittest.TestCase):
    def test_compile_overrides_reach_the_actual_build_all_target(self):
        guest = (HERE / "guest_a01.sh").read_text(encoding="utf-8")
        commands = [line for line in guest.splitlines()
                    if 'step ' in line and 'dmake build-all' in line]
        self.assertEqual(len(commands), 2,
                         "shared module loop and i915n variant loop must both invoke the final target directly")
        for command in commands:
            with self.subTest(command=command):
                self.assertIn("BUILD_STATE=.build", command)
                self.assertIn("COMPILE=$(COMPILE.tu)", command)
                self.assertIn("DEPFLAGS=-MD -MF", command)
                self.assertNotIn("dmake all", command)

    def test_outputs_artifact_retains_hidden_cargo_fingerprint_receipts(self):
        workflow = (HERE.parents[1] / ".github/workflows/oi-intel-n150-gpu-a0-a1.yml").read_text(encoding="utf-8")
        start = workflow.index("Archive native object and ELF outputs when the guest ran")
        outputs_step = workflow[start:]
        self.assertIn("path: outputs/", outputs_step)
        self.assertIn("include-hidden-files: true", outputs_step)

    def test_guest_onbld_fmri_matches_verified_builder_2106_image(self):
        guest = (HERE / "guest_a01.sh").read_text(encoding="utf-8")
        self.assertEqual(GUEST_ONBLD_FMRI_PREFIX,
                         "developer/build/onbld@0.5.11-2026.0.0.23356:")
        self.assertIn(GUEST_ONBLD_FMRI_PREFIX, guest)
        self.assertIn('pkg info developer/build/onbld', guest)
        self.assertIn('guest-build-tools.sha256', guest)
        self.assertNotIn('23349', guest)
        self.assertIn('sha256sum;', guest)

    def test_a01_vm_uses_prepared_pinned_anyvm_builder_not_stock_action(self):
        workflow = (HERE.parents[1] / ".github/workflows/oi-intel-n150-gpu-a0-a1.yml").read_text(encoding="utf-8")
        prepare_a01 = (HERE / "prepare_a01.py").read_text(encoding="utf-8")
        prepare = (HERE / "prepare.py").read_text(encoding="utf-8")
        pins = json.loads((HERE / "pins.json").read_text(encoding="utf-8"))
        vm_start = workflow.index("Build A0 then A1 in one disposable OpenIndiana amd64 guest")
        vm_end = workflow.index("Verify the actual VM used KVM without TCG fallback", vm_start)
        vm_step = workflow[vm_start:vm_end]
        self.assertIn("uses: ./.gpu-vm", vm_step)
        self.assertNotIn("uses: vmactions/openindiana-vm@", vm_step)
        self.assertIn('common.machine("A1-R01")', prepare_a01)
        self.assertLess(workflow.index("python3 -u gpu-n150/ci/prepare_a01.py 2>&1 | tee evidence/prepare-a01.log"),
                        vm_start)
        self.assertEqual(pins["release"], "2.1.6")
        self.assertIn("action = Path('.gpu-vm')", prepare)
        self.assertIn("BUILDER_VERSION=2.1.5", prepare)
        self.assertIn("'BUILDER_VERSION='+P['release']", prepare)
        self.assertIn("fs.copyFileSync(path.join(__dirname, 'verified.py'), anyvmPath);", prepare)

    def test_guest_sdk_target_is_pinned_independently_of_booted_kernel(self):
        guest = (HERE / "guest_a01.sh").read_text(encoding="utf-8")
        gate = (HERE / "gate_sdk_a01.sh").read_text(encoding="utf-8")
        self.assertIn('uname -srvmp', guest)
        self.assertIn('expected_gate=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67', gate)
        self.assertIn('export VERSION=illumos-c893fd03ad8b8be59f62b9f3a1573835ff5b1b67', gate)


    def test_native_facade_fixture_is_generated_before_rust_comparison(self):
        guest = (HERE / "guest_a01.sh").read_text(encoding="utf-8")
        flags = guest.index('. "$REPO/usr/src/uts/common/io/drm/drm_core/ctf/flags.sh"')
        compile_c = guest.index('step facade-c ')
        extract = guest.index("> target/check/facade-gcc.out")
        require_nonempty = guest.index("test -s target/check/facade-gcc.out")
        compare_rust = guest.index("step facade-rust ")
        sdk_compile = guest.index("step facade-sdk ")
        self.assertLess(flags, compile_c)
        self.assertLess(compile_c, extract)
        self.assertLess(extract, require_nonempty)
        self.assertLess(require_nonempty, compare_rust)
        self.assertLess(compare_rust, sdk_compile)
        self.assertIn('read -r -a facade_flags <<< "$FACADE_CHECK_FLAGS"', guest)
        self.assertIn('usr/src/tools/facade/facade_layout.c', guest)



    def test_a0_independent_guest_gate_precedes_a1_build(self):
        guest = (HERE / "guest_a01.sh").read_text(encoding="utf-8")
        inspector = (HERE / "inspect_a0_guest.py").read_text(encoding="utf-8")
        workflow = (HERE.parents[1] / ".github/workflows/oi-intel-n150-gpu-a0-a1.yml").read_text(encoding="utf-8")
        a0 = guest.index("build_one A0")
        gate = guest.index('step A0-independent-gate python3 -I -B "$C/inspect_a0_guest.py"')
        a1 = guest.index("build_one A1")
        self.assertLess(a0, gate)
        self.assertLess(gate, a1)
        self.assertIn("CI = Path(__file__).resolve().parent", inspector)
        self.assertIn("sys.path.insert(0, str(CI))", inspector)
        self.assertIn("scan_tree(intel)", inspector)
        self.assertIn("check_link_object_inputs", inspector)
        self.assertIn("A0-all-module-object-files.sha256", inspector)
        self.assertIn("A0-all-module-dependency-files.sha256", inspector)
        self.assertIn("allowed_prefixes", inspector)
        self.assertIn("unexpected_objects", inspector)
        self.assertIn("unexpected_depfiles", inspector)
        self.assertIn("A0-rust-trace.json", inspector)
        self.assertIn("A0-independent-acceptance.json", inspector)
        self.assertIn("SUNW_KMOD", inspector)
        self.assertIn(".SUNW_ctf", inspector)
        self.assertIn("inspect_a0_guest.py", workflow)
        host_inspector = (HERE / "inspect_a01.py").read_text(encoding="utf-8")
        self.assertIn("A0-independent-acceptance.json", host_inspector)
        self.assertIn("A0 did not pass its independent guest gate before A1 was allowed to start", host_inspector)
        self.assertIn('"independent_a0_guest_acceptance": a0_gate', host_inspector)


class DrmCoreCtfFlagsTests(unittest.TestCase):
    def test_patch_only_restores_source_fragment_flags_and_keeps_ctf_pipeline(self):
        patch_path = HERE.parent / "patches/0008-drm-core-ctf-basename-depfile-flags.patch"
        patch = patch_path.read_text(encoding="utf-8")
        target = "usr/src/uts/common/io/drm/drm_core/ctf/flags.sh"
        diff_paths = [line for line in patch.splitlines() if line.startswith("diff --git ")]
        self.assertEqual(diff_paths, [f"diff --git a/{target} b/{target}"])
        self.assertIn("+BASENAME_CPPFLAG='-DKBUILD_BASENAME='", patch)
        self.assertIn("+DEPFLAGS='-MD -MF'", patch)
        self.assertNotIn("drm_facade_ctf.c", patch)
        self.assertNotIn("Makefile", patch)

        inspector = (HERE / "inspect_a0_guest.py").read_text(encoding="utf-8")
        guest = (HERE / "guest_a01.sh").read_text(encoding="utf-8")
        self.assertIn(".SUNW_ctf", inspector)
        self.assertIn("A0-independent-acceptance.json", inspector)
        self.assertIn("build_one A0", guest)
        self.assertIn("A0-independent-gate", guest)
        self.assertIn("build_one A1", guest)

    def test_ctf_make_compile_argv_has_basename_define_and_real_depfile_target(self):
        make = shutil.which("make")
        bash = shutil.which("bash")
        git = shutil.which("git")
        if not make or not bash or not git:
            self.skipTest("GNU make, bash and git are required for the host argv fixture")

        patch_path = HERE.parent / "patches/0008-drm-core-ctf-basename-depfile-flags.patch"
        patch_text = patch_path.read_text(encoding="utf-8")
        # Preserve real source line boundaries so git apply validates the pinned hunk context.
        original = (
            "# SPDX-License-Identifier: MIT\n"
            "# Copyright 2026 The illumos-drm authors\n"
            "# Sourced by the independent builder and the make flag generator.\n"
            'CFLAGS="-m64 -std=gnu99 -O0 -gdwarf-4 -fno-eliminate-unused-debug-types"\n'
            'CFLAGS="$CFLAGS -ffreestanding -mcmodel=kernel -mno-red-zone -fno-builtin"\n'
            'CPPFLAGS="-D_KERNEL -D_SYSCALL32 -D_ELF64 -D_DDI_STRICT -Dsun -D__sun -D__SVR4"\n'
            'CPPFLAGS="$CPPFLAGS -nostdinc -I$REPO/usr/src/uts/common -I$SYSINC"\n'
            'FACADE_CHECK_FLAGS="-m64 -D_KERNEL -std=gnu99 -I$REPO/usr/src/uts/common"\n'
        )
        with tempfile.TemporaryDirectory(prefix="gpu-drm-core-ctf-argv-") as td:
            root = Path(td)
            flags = root / "usr/src/uts/common/io/drm/drm_core/ctf/flags.sh"
            flags.parent.mkdir(parents=True)
            flags.write_text(original, encoding="utf-8")
            subprocess.run([git, "init", "-q"], cwd=root, check=True)
            subprocess.run([git, "add", "."], cwd=root, check=True)
            subprocess.run([git, "-c", "user.name=GPU test", "-c",
                            "user.email=gpu-test@example.invalid", "commit", "-qm", "fixture base"],
                           cwd=root, check=True)
            patch_file = root / "0008.patch"
            patch_file.write_text(patch_text, encoding="utf-8")
            subprocess.run([git, "apply", "--check", str(patch_file)], cwd=root, check=True)
            subprocess.run([git, "apply", str(patch_file)], cwd=root, check=True)

            source_flags = subprocess.run(
                [bash, "-ec", f'REPO="{root}"; SYSINC="{root}/sdk"; '
                 f'. "{flags}"; printf "%s\\n%s\\n" "$BASENAME_CPPFLAG" "$DEPFLAGS"'],
                check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            flag_values = source_flags.stdout.splitlines()
            self.assertEqual(flag_values, ["-DKBUILD_BASENAME=", "-MD -MF"])

            bindir = root / "bin"
            bindir.mkdir()
            fake_cc = bindir / "fake-gcc"
            fake_cc.write_text(
                "#!/usr/bin/env python3\n"
                "import json, os, pathlib, sys\n"
                "args = sys.argv[1:]\n"
                "pathlib.Path(os.environ['ARGV_LOG']).write_text(json.dumps(args))\n"
                "out = pathlib.Path(args[args.index('-o') + 1])\n"
                "out.write_bytes(b'host-test object\\n')\n"
                "dep = pathlib.Path(args[args.index('-MF') + 1])\n"
                "dep.write_text(str(out) + ': drm_facade_ctf.c\\n')\n",
                encoding="utf-8")
            fake_cc.chmod(0o755)
            (root / "drm_facade_ctf.c").write_text("/* CTF TU fixture */\n", encoding="utf-8")
            (root / "Makefile").write_text(
                f"CC = {fake_cc}\n"
                "CFLAGS = -m64 -std=gnu99 -O0 -gdwarf-4\n"
                "CPPFLAGS = -D_KERNEL -nostdinc\n"
                f"BASENAME_CPPFLAG = {flag_values[0]}\n"
                f"DEPFLAGS = {flag_values[1]}\n"
                "COMPILE.c = $(CC) $(CFLAGS) $(CPPFLAGS)\n"
                r'COMPILE.tu = $(COMPILE.c) $(BASENAME_CPPFLAG)\"$(@F:%.o=%)\" $(DEPFLAGS) $(@:%.o=%.d)' + "\n"
                "COMPILE = $(COMPILE.c)\n"
                "all: drm_facade_ctf.o\n"
                "drm_facade_ctf.o: drm_facade_ctf.c\n"
                "\t$(COMPILE) -c $< -o $@\n",
                encoding="utf-8")
            env = dict(os.environ, ARGV_LOG=str(root / "argv.json"))
            make_result = subprocess.run(
                [make, "-s", "-C", str(root), "-f", "Makefile", "all",
                 "COMPILE=$(COMPILE.tu)", "DEPFLAGS=-MD -MF"],
                env=env, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(make_result.returncode, 0,
                             make_result.stdout + make_result.stderr)
            argv = json.loads((root / "argv.json").read_text(encoding="utf-8"))
            self.assertIn('-DKBUILD_BASENAME="drm_facade_ctf"', argv)
            self.assertNotIn('"drm_facade_ctf"', argv)
            self.assertEqual(argv[argv.index("-c") + 1], "drm_facade_ctf.c")
            self.assertEqual(argv[argv.index("-o") + 1], "drm_facade_ctf.o")
            self.assertEqual(argv[argv.index("-MD") + 1], "-MF")
            self.assertEqual(argv[argv.index("-MF") + 1], "drm_facade_ctf.d")
            self.assertGreater((root / "drm_facade_ctf.o").stat().st_size, 0)
            self.assertGreater((root / "drm_facade_ctf.d").stat().st_size, 0)



    def test_discovery_fetches_exact_gate_ddi_blob_from_pinned_git_object(self):
        workflow = (HERE.parents[1] / ".github/workflows/oi-n150-stage-pair-discovery.yml").read_text(
            encoding="utf-8")
        gate_step_start = workflow.index("Prepare the exact pinned Gate DDI mapfile")
        gate_step_end = workflow.index("Validate YAML, exact native CTF command replay", gate_step_start)
        gate_step = workflow[gate_step_start:gate_step_end]
        self.assertIn('gate_commit=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67', gate_step)
        self.assertIn('gate_tree=9d4100ed5e07833d4ccabb21341749c11dbfb6ee', gate_step)
        self.assertIn('expected_blob_sha=532cb24737bdb839db000d7c969592e23f6b52dd', gate_step)
        self.assertIn('git -C "$gate_repo" -c protocol.version=2 fetch --no-tags --depth=1 --filter=blob:none origin "$gate_commit"', gate_step)
        self.assertIn('rev-parse "$fetched_commit^{tree}"', gate_step)
        self.assertIn('rev-parse "$fetched_commit:$gate_path"', gate_step)
        self.assertIn('git -C "$gate_repo" show "$fetched_commit:$gate_path" > "$mapfile"', gate_step)
        self.assertIn('3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b', gate_step)
        self.assertNotIn('api.github.com/repos/illumos/illumos-gate', gate_step)
        self.assertNotIn('raw.githubusercontent.com/illumos/illumos-gate', gate_step)
        self.assertNotIn('base64 --decode', gate_step)
        self.assertNotIn('tr -d', gate_step)

    def test_native_runner_installs_gnu_ln_before_prepare_a01(self):
        workflow = (HERE.parents[1] / ".github/workflows/oi-intel-n150-gpu-a0-a1.yml").read_text(
            encoding="utf-8")
        prepare_step = workflow.index("Verify request, pinned sources, full A0/A1 trees and VM inputs")
        gnu_ln = workflow.index("sudo install -d /usr/gnu/bin", prepare_step)
        prepare = workflow.index("python3 -u gpu-n150/ci/prepare_a01.py 2>&1 | tee evidence/prepare-a01.log")
        self.assertLess(gnu_ln, prepare)
        self.assertIn('sudo ln -sfn "$(command -v ln)" /usr/gnu/bin/ln', workflow)
        self.assertIn("test -x /usr/gnu/bin/ln", workflow)

class RequestTemplateTests(unittest.TestCase):
    def test_template_has_exact_reviewed_pins_but_no_launch_approval(self):
        request = json.loads(REQUEST_TEMPLATE.read_text(encoding="utf-8"))
        expected = {k: v for k, v in EXPECTED.items() if k != "stage_pair_sha256"}
        self.assertEqual(request["pins"], expected)
        self.assertEqual(request["stage_pair_sha256"], HISTORICAL_RETRY16_STAGE_PAIR_SHA256)
        self.assertEqual(request["attempt"], 1)
        self.assertEqual(request["approved_head"], "REPLACE_WITH_EXPERT_APPROVED_CODE_HEAD")
        self.assertEqual(request["owner_authorization"], "PENDING-SEPARATE-OWNER-GO")
        self.assertEqual(request["private_gate_proto_authorization"], "PENDING-EXPLICIT-OWNER-APPROVAL")
        self.assertEqual(request["artifact_access_authorization"], "PENDING-EXPLICIT-OWNER-APPROVAL")

    def test_retry_contract_path_id_and_attempt_are_monotonic(self):
        self.assertEqual(REQUEST_PATH,
                         f"gpu-n150/ci/requests/run012-a01-retry-{RETRY_NUMBER}.json")
        self.assertEqual(REQUEST_ID, f"RUN012-A01-OWNER-GO-RETRY-{RETRY_NUMBER}")
        self.assertEqual(REQUEST_ATTEMPT, RETRY_NUMBER + 1)
        self.assertTrue(RETRY_TEMPLATE.is_file())

    def test_retry_template_matches_current_contract_and_pins(self):
        retry = json.loads(RETRY_TEMPLATE.read_text(encoding="utf-8"))
        expected = {k: v for k, v in EXPECTED.items() if k != "stage_pair_sha256"}
        self.assertEqual(retry["schema"], "OI-N150-GPU-RUN012-A01-1")
        self.assertEqual(retry["stage"], "A0-A1")
        self.assertEqual(retry["request_id"], REQUEST_ID)
        self.assertEqual(retry["attempt"], REQUEST_ATTEMPT)
        self.assertEqual(retry["approved_head"], "REPLACE_WITH_EXPERT_APPROVED_CODE_HEAD")
        self.assertEqual(retry["pins"], expected)
        self.assertEqual(retry["stage_pair_sha256"], STAGE_PAIR_SHA256)
        self.assertEqual(retry["owner_authorization"], "PENDING-SEPARATE-OWNER-GO")
        self.assertEqual(retry["private_gate_proto_authorization"], "PENDING-EXPLICIT-OWNER-APPROVAL")
        self.assertEqual(retry["artifact_access_authorization"], "PENDING-EXPLICIT-OWNER-APPROVAL")

    def test_approved_head_requires_lowercase_full_git_sha(self):
        self.assertTrue(is_full_commit_sha("0123456789abcdef0123456789abcdef01234567"))
        for value in (None, "", "0123456789", "g123456789abcdef0123456789abcdef01234567",
                      "0123456789ABCDEF0123456789ABCDEF01234567"):
            with self.subTest(value=value):
                self.assertFalse(is_full_commit_sha(value))

    def test_prepare_enforces_one_shot_parent_and_immutable_request_path(self):
        prepare = (HERE / "prepare_a01.py").read_text(encoding="utf-8")
        self.assertIn('request["approved_head"] == parent', prepare)
        self.assertIn("parents == [head, parent]", prepare)
        self.assertIn('changed == ["A\\t" + REQUEST_PATH]', prepare)
        self.assertIn("absent.returncode != 0", prepare)
        self.assertIn('remote_rows[0].split()[0] == head', prepare)
        self.assertIn('request["attempt"] == REQUEST_ATTEMPT', prepare)

    def test_prepare_enforces_all_three_separate_owner_approvals(self):
        prepare = (HERE / "prepare_a01.py").read_text(encoding="utf-8")
        self.assertIn("request[\"owner_authorization\"] == OWNER_AUTHORIZATION", prepare)
        self.assertIn("request[\"private_gate_proto_authorization\"] == PRIVATE_GATE_PROTO_AUTHORIZATION", prepare)
        self.assertIn("request[\"artifact_access_authorization\"] == ARTIFACT_ACCESS_AUTHORIZATION", prepare)
        self.assertEqual(OWNER_AUTHORIZATION, "GO-A0-A1-CI-ONE-SHOT")
        self.assertEqual(PRIVATE_GATE_PROTO_AUTHORIZATION, "GO-PRIVATE-GATE-UTS-PROTO-INSTALL")
        self.assertEqual(ARTIFACT_ACCESS_AUTHORIZATION, "GO-PUBLIC-ACTIONS-ARTIFACTS")

    def test_prepare_cli_help_does_not_require_base_helper_import(self):
        import subprocess
        result = subprocess.run([sys.executable, str(HERE / "prepare_a01.py"), "--help"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--validate-only", result.stdout)

    def test_owner_request_validation_precedes_qemu_setup(self):
        workflow = (HERE.parents[1] / ".github/workflows/oi-intel-n150-gpu-a0-a1.yml").read_text(encoding="utf-8")
        self.assertLess(workflow.index("Checkout the exact request commit and its parent"),
                        workflow.index("Initialise one-shot evidence"))
        self.assertLess(workflow.index("Initialise one-shot evidence"),
                        workflow.index("Validate new host-side control scripts (no VM)"))
        self.assertLess(workflow.index("prepare_a01.py --validate-only"),
                        workflow.index("qemu_runtime"))
        self.assertIn("if: steps.request.outcome == 'success'", workflow)
        self.assertLess(workflow.index("apt-get update"), workflow.index("apt-get install"))
        self.assertIn("Acquire::Retries=3", workflow)
        self.assertIn("'" + REQUEST_PATH + "'", workflow)

    def test_stage_pair_runs_after_locked_vendor_and_before_checkout_removal(self):
        prepare = (HERE / "prepare_a01.py").read_text(encoding="utf-8")
        vendor = prepare.index('cargo vendor --locked')
        stage = prepare.index('str(CI / "stage_pair.py")')
        remove = prepare.index('shutil.rmtree(B / "drm")')
        self.assertLess(vendor, stage)
        self.assertLess(stage, remove)
        self.assertIn("receipt.get(\"trees\") == STAGE_PAIR_TREES", prepare)
        self.assertIn("stage_pair_manifests_match(receipt.get(\"manifests\"))", prepare)
        self.assertIn('receipt.get("a0_tree") == STAGE_PAIR_A0_TREE', prepare)
        self.assertIn('ctf_receipt.get("result") == "PASS"', prepare)
        self.assertIn('ctf_receipt.get("host_smoke") == "PASS_NON_NATIVE"', prepare)

    def test_stage_pair_json_manifest_arrays_match_exact_pinned_pairs(self):
        expected_json = {name: list(pair) for name, pair in STAGE_PAIR_MANIFESTS.items()}
        observed = json.loads(json.dumps(expected_json))
        self.assertTrue(stage_pair_manifests_match(observed))

        wrong_count = json.loads(json.dumps(expected_json))
        wrong_count["A1"][0] += 1
        self.assertFalse(stage_pair_manifests_match(wrong_count))

        wrong_digest = json.loads(json.dumps(expected_json))
        wrong_digest["A0"][1] = "0" * 64
        self.assertFalse(stage_pair_manifests_match(wrong_digest))

        missing = json.loads(json.dumps(expected_json))
        del missing["A1"]
        self.assertFalse(stage_pair_manifests_match(missing))

        extra = json.loads(json.dumps(expected_json))
        extra["unexpected"] = [1, "0" * 64]
        self.assertFalse(stage_pair_manifests_match(extra))

        malformed = json.loads(json.dumps(expected_json))
        malformed["A0"] = [True, expected_json["A0"][1]]
        self.assertFalse(stage_pair_manifests_match(malformed))

    def test_stage_pair_applies_common_ctf_flags_before_a0_export(self):
        stage = (HERE / "stage_pair.py").read_text(encoding="utf-8")
        common = stage.index("shared_tree=apply_common_overlay(tmp,common_patches,args.discover_final_tree)")
        a0_export = stage.index('a0_root=export(tmp,out,"A0",a0_tree,args.discover_final_tree)')
        ctf_preflight = stage.index("ctf_validation=verify_ctf_flags_pipeline(")
        a1_changes = stage.index("changes,final_tree=apply_index(tmp,gpu,a1_changes,common_patches,shared_tree,")
        self.assertLess(common, a0_export)
        self.assertLess(a0_export, ctf_preflight)
        undo = stage.index("0018 reverse changed shared tree")
        self.assertLess(ctf_preflight, undo)
        self.assertLess(undo, a1_changes)
        self.assertIn('ordered=common_patches+[folder/name for name in A0_FINAL_PATCHES]+a1_changes', stage)
        self.assertIn('for patch in reversed(common_patches)', stage)
        self.assertIn('reverse_index(tmp,a1_changes,common_patches,shared_tree)', stage)
        self.assertIn('verify_exports(pair_dir, receipt)', (HERE / "prepare_a01.py").read_text())
        self.assertIn('a0_tree=a0_tree', stage)
        validation = (HERE / "ctf_flags_validation.py").read_text(encoding="utf-8")
        for module in ("drm_core", "linuxkpi", "drm_helpers"):
            self.assertIn('"' + module + '"', validation)
        self.assertIn('GENERATOR_REL = "usr/src/tools/build/gen-flags.sh"', validation)
        self.assertIn('COMPILE.tu', validation)
        self.assertIn('DEPFLAGS=-MD -MF', validation)
        self.assertIn('PASS_NON_NATIVE', validation)
        self.assertIn('original naked ', validation)

    def test_stage_pair_patch_series_order_and_exact_hashes(self):
        a1_changes, common_patches, ordered = stage_pair.inputs(HERE.parent)
        self.assertEqual([p.name[:4] for p in a1_changes[:-4]],
                         [f"{i:04d}" for i in range(1, 8)])
        self.assertEqual(a1_changes[-4].name, "A1-inventory.diff")
        self.assertEqual(a1_changes[-3].name, "0014-gem-reservation-commit.patch")
        self.assertEqual(a1_changes[-2].name, "0016-drm-sysmem-owned-ddi.patch")
        self.assertEqual(a1_changes[-1].name, "0019-a1-drm-private-bo-stop.patch")
        self.assertEqual([p.name[:4] for p in common_patches], ["0008", "0009", "0010", "0011", "0012", "0013", "0015", "0017"])
        self.assertEqual(ordered, common_patches + [HERE.parent / "patches" / next(iter(contract.A0_FINAL_PATCHES))] + a1_changes)
        self.assertEqual(len(ordered), 20)
        self.assertEqual([p.name for p in ordered], list(contract.PATCHES))
        self.assertEqual({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in ordered},
                         contract.PATCHES)
        self.assertEqual(len(contract.A1_ONLY), 25)
        self.assertFalse(set(contract.COMMON_CHANGES) & set(contract.A1_ONLY))
        self.assertIn("usr/src/uts/intel/io/i915n/illumos/i915_illumos.c", contract.PATCH_0012_PATHS)

    def test_patch_check_rejects_modified_0013_and_extra_patch(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for original in stage_pair.inputs(HERE.parent)[2]:
                path = root / original.relative_to(HERE.parent)
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(original, path)
            rogue = root / "patches/0020-not-approved.patch"
            rogue.touch()
            with self.assertRaisesRegex(ValueError, "exact production"):
                stage_pair.inputs(root)
            rogue.unlink()
            stage_pair.inputs(root)[1][-1].write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "pin mismatch"):
                stage_pair.inputs(root)

    def test_export_rebuild_detects_mode_bytes_extras_and_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            root = Path(td) / "export"
            repo.mkdir()
            (root / "nested").mkdir(parents=True)
            file = root / "nested/tool"
            file.write_bytes(b"payload")
            file.chmod(0o644)
            (root / "nested.txt").write_bytes(b"sort order")
            stage_pair.git(repo, "init", "-q", "--object-format=sha1")
            stage_pair.git(repo, "--work-tree=" + str(root), "add", "-A")
            tree, count, text = stage_pair.measure_export(root)
            self.assertEqual(tree, stage_pair.oid(repo, "write-tree"))
            self.assertEqual(count, 2)
            file.chmod(0o755)
            self.assertNotEqual(stage_pair.measure_export(root)[0], tree)
            file.chmod(0o644)
            file.write_bytes(b"changed")
            self.assertNotEqual(stage_pair.measure_export(root)[2], text)
            (root / "unexpected").touch()
            self.assertEqual(stage_pair.measure_export(root)[1], 3)
            (root / "link").symlink_to(file)
            with self.assertRaisesRegex(ValueError, "symlink"):
                stage_pair.measure_export(root)

    def test_a1_cannot_change_common_mode_or_contents(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            file = root / contract.ILLUMOS
            file.parent.mkdir(parents=True)
            file.write_bytes(b"common")
            file.chmod(0o644)
            stage_pair.git(root, "init", "-q", "--object-format=sha1")
            stage_pair.git(root, "add", "-A")
            tree = stage_pair.oid(root, "write-tree")
            stage_pair.check_a1_delta(root, tree)
            with self.assertRaisesRegex(ValueError, "incomplete"):
                stage_pair.check_a1_delta(root, tree, complete=True)
            for mode, data in ((0o755, b"common"), (0o644, b"modified")):
                file.chmod(mode)
                file.write_bytes(data)
                stage_pair.git(root, "add", "-A")
                with self.assertRaisesRegex(ValueError, "protected A0"):
                    stage_pair.check_a1_delta(root, tree)

    def test_consumed_request_not_reusable(self):
        with mock.patch("prepare_a01.REQUEST_ATTEMPT", 20), \
                self.assertRaisesRegex(RuntimeError, "RETRY-19 already consumed"):
            read_request()

    def test_native_push_has_one_eligible_path(self):
        workflows = HERE.parents[1] / ".github/workflows"
        native = (workflows / "oi-intel-n150-gpu-a0-a1.yml").read_text()
        self.assertEqual(native.split("    paths:", 1)[1].split("permissions:", 1)[0].strip(),
                         "- '" + REQUEST_PATH + "'")
        host = (workflows / "oi-n150-stage-pair-discovery.yml").read_text()
        self.assertGreater(host.index("'!gpu-n150/ci/requests/**'"), host.index(" - gpu-n150/ci/**"))
        self.assertIn("fetch-depth: 0", native)

    def test_pending_template_refused_before_git(self):
        with tempfile.TemporaryDirectory() as d:
            event = Path(d) / "event"
            event.write_text("{}")
            with mock.patch.dict(os.environ, {"GITHUB_EVENT_PATH": str(event)}), \
                    mock.patch("prepare_a01.REQUEST", RETRY_TEMPLATE), \
                    mock.patch("prepare_a01.git", side_effect=AssertionError), \
                    self.assertRaisesRegex(RuntimeError, "approved_head"):
                read_request()

    def test_prepare_passes_pinned_ddi_mapfile_to_isolated_stage_pair(self):
        original_ddi_mapfile = os.environ.get("DDI_MAPFILE")
        with tempfile.TemporaryDirectory(prefix="gpu-ddi-map-env-") as td:
            mapfile = Path(td) / "ddi.mapfile"
            mapfile.write_text("pinned ddi mapfile fixture\\n", encoding="utf-8")
            env = stage_pair_environment(
                mapfile, {"PATH": "/usr/bin", "DDI_MAPFILE": "/wrong/mapfile"})
            self.assertEqual(env["DDI_MAPFILE"], str(mapfile.resolve()))
            self.assertEqual(env["PATH"], "/usr/bin")
            self.assertEqual(os.environ.get("DDI_MAPFILE"), original_ddi_mapfile)
        prepare = (HERE / "prepare_a01.py").read_text(encoding="utf-8")
        self.assertIn("stage_env = stage_pair_environment(mapfile)", prepare)
        self.assertIn("check=True, env=stage_env", prepare)
        self.assertIn('common.verify(mapfile, EXPECTED["ddi_map_sha256"])', prepare)

    def test_stage_pair_imports_sibling_validator_under_isolated_python(self):
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(HERE / "stage_pair.py"), "--help"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("--discover-final-tree", result.stdout)

    def test_stage_pair_constants_match_expert_tree_and_manifest_proof(self):
        self.assertEqual(len(STAGE_PAIR_TREES), 13)
        self.assertEqual(STAGE_PAIR_TREES[0], EXPECTED["drm_tree"])
        self.assertEqual(STAGE_PAIR_TREES[-2], "1ccc05bcd0364a47797103d414b5f3a0a1dfc248")
        self.assertEqual(STAGE_PAIR_TREES[-3], "affe0c97ada4c14fbf7772c9752f7d5495a3603d")
        self.assertEqual(STAGE_PAIR_TREES[-4], "b5ce05e211a853d3014d652edd9ea3c824abfb47")
        self.assertEqual(STAGE_PAIR_TREES[-5], "ee8cd81a8dc79747a0c4893eb556ff1a697ce125")
        self.assertTrue(contract.strict_pins_ready())
        self.assertNotEqual(STAGE_PAIR_TREES[-1], "bf86a620e7bdea3e45cdf5bca846d790825b8cd4")
        self.assertNotEqual(STAGE_PAIR_A0_TREE, "16ccd96dff936c97b258690c33a2453c8400f9ed")
        self.assertEqual(STAGE_PAIR_SHA256, hashlib.sha256((HERE / "stage_pair.py").read_bytes()).hexdigest())
        self.assertEqual({k: v[0] for k, v in STAGE_PAIR_MANIFESTS.items()}, {"A0": 1579, "A1": 1594})


if __name__ == "__main__":
    unittest.main(verbosity=2)
