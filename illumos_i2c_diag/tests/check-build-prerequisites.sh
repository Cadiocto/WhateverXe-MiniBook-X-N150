#!/bin/sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
WF="$HERE/../../.github/workflows/build-touchpad-standalone.yml"
VERIFY="$HERE/verify-kernel-module.sh"
VERIFY_TEST="$HERE/check-module-verification.sh"
SAFETY_TEST="$HERE/check-stage1-safety.py"

check_workflow() {
	workflow=$1
	grep -Fq 'group: touchpad-standalone-openindiana' "$workflow" &&
	grep -Fq 'cancel-in-progress: false' "$workflow" &&
	grep -Fq 'sync: sshfs' "$workflow" &&
	grep -Fq 'release: "202610-build"' "$workflow" &&
	grep -Fq 'arch: x86_64' "$workflow" &&
	grep -Fq 'c893fd03ad8b8be59f62b9f3a1573835ff5b1b67' "$workflow" &&
	grep -Fq '9d4100ed5e07833d4ccabb21341749c11dbfb6ee' "$workflow" &&
	grep -Fq "NIGHTLY_OPTIONS='-FnCDAmprt'" "$workflow" &&
	grep -Fq 'VERSION=illumos-c893fd03ad' "$workflow" &&
	grep -Fq 'git describe --always --all --long --dirty' "$workflow" &&
	grep -Fq 'runtime/perl-522' "$workflow" &&
	grep -Fq 'PERL_VERSION="5.22"' "$workflow" &&
	grep -Fq 'PERL_PKGVERS="-522"' "$workflow" &&
	! grep -Fq 'runtime/perl-544' "$workflow" &&
	grep -Fq 'verify-kernel-module.sh' "$workflow" &&
	grep -Fq 'python3 illumos_i2c_diag/tests/check-stage1-safety.py' "$workflow" &&
	grep -Fq 'intel_lpss_i2c-build-context.txt' "$workflow" &&
	grep -Fq 'NIGHTLY_LOG="$CODEMGR_WS/log/latest/nightly.log"' "$workflow" &&
	grep -Fq '"$LOGDIR/nightly.log"' "$workflow" &&
	grep -Fq 'nightly-exit-code.txt' "$workflow" &&
	grep -Fq 'proto/root_i386/kernel/drv/amd64/intel_lpss_i2c' "$workflow"
}

check_workflow "$WF" || {
	echo "workflow is missing a target-kernel, one-build, or module-verification invariant" >&2
	exit 1
}

test -s "$VERIFY" || {
	echo "missing kernel module verifier" >&2
	exit 1
}
test -x "$VERIFY" || {
	echo "kernel module verifier is not executable" >&2
	exit 1
}
test -s "$VERIFY_TEST" || {
	echo "missing kernel module verifier regression test" >&2
	exit 1
}
test -s "$SAFETY_TEST" || {
	echo "missing Stage 1 safety regression test" >&2
	exit 1
}

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT HUP INT TERM

# Negative control 1: a different source commit must be rejected.
sed 's/c893fd03ad8b8be59f62b9f3a1573835ff5b1b67/1111111111111111111111111111111111111111/' "$WF" > "$TMP/wrong-commit.yml"
if check_workflow "$TMP/wrong-commit.yml"; then
	echo "negative control failed: wrong illumos commit was accepted" >&2
	exit 1
fi

# Negative control 2: a different source tree must be rejected.
sed 's/9d4100ed5e07833d4ccabb21341749c11dbfb6ee/2222222222222222222222222222222222222222/' "$WF" > "$TMP/wrong-tree.yml"
if check_workflow "$TMP/wrong-tree.yml"; then
	echo "negative control failed: wrong illumos tree was accepted" >&2
	exit 1
fi

# Negative control 3: changing the VM architecture must be rejected.
sed 's/arch: x86_64/arch: i386/' "$WF" > "$TMP/wrong-arch.yml"
if check_workflow "$TMP/wrong-arch.yml"; then
	echo "negative control failed: wrong guest architecture was accepted" >&2
	exit 1
fi

# Negative control 4: removing the module-verification gate must be rejected.
sed '/verify-kernel-module.sh/d' "$WF" > "$TMP/no-module-verification.yml"
if check_workflow "$TMP/no-module-verification.yml"; then
	echo "negative control failed: missing module verification was accepted" >&2
	exit 1
fi

# Negative control 5: removing the 5.22 package pin must be rejected.
sed '/runtime\/perl-522/d' "$WF" > "$TMP/no-perl-package.yml"
if check_workflow "$TMP/no-perl-package.yml"; then
	echo "negative control failed: missing Perl package was accepted" >&2
	exit 1
fi

# Negative control 6: disabling sshfs log/module synchronization must be rejected.
sed 's/sync: sshfs/sync: rsync/' "$WF" > "$TMP/wrong-sync.yml"
if check_workflow "$TMP/wrong-sync.yml"; then
	echo "negative control failed: non-sshfs guest synchronization was accepted" >&2
	exit 1
fi

# Negative control 7: enabling cancellation in the concurrency group must be rejected.
sed 's/cancel-in-progress: false/cancel-in-progress: true/' "$WF" > "$TMP/cancel-running.yml"
if check_workflow "$TMP/cancel-running.yml"; then
	echo "negative control failed: cancel-in-progress=true was accepted" >&2
	exit 1
fi

# Negative control 8: the rotated nightly log path must be used after cleanup.
sed '/log\/latest\/nightly\.log/d' "$WF" > "$TMP/no-rotated-nightly-log.yml"
if check_workflow "$TMP/no-rotated-nightly-log.yml"; then
	echo "negative control failed: unrotated nightly log path assumption was accepted" >&2
	exit 1
fi

# Negative control 9: the Stage 1 read-only safety gate must run before the VM.
sed '/check-stage1-safety\.py/d' "$WF" > "$TMP/no-stage1-safety-gate.yml"
if check_workflow "$TMP/no-stage1-safety-gate.yml"; then
	echo "negative control failed: missing Stage 1 safety gate was accepted" >&2
	exit 1
fi

sh "$VERIFY_TEST"
echo "OpenIndiana workflow prerequisite checks passed (positive control and 9 negative controls)"
