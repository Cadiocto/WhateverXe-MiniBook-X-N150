# CDDL HEADER START
#
# The contents of this file are subject to the terms of the
# Common Development and Distribution License (the "License").
# You may not use this file except in compliance with the License.
#
# A copy of the License is available at http://www.illumos.org/license/CDDL.
#
# CDDL HEADER END
#
# Shared fail-closed shell control used by the production build and host tests.
# Keep this syntax POSIX-compatible so the host can exercise it with bash and
# OpenIndiana can source it from ksh93.

production_capture_nightly()
{
    _production_nightly_log=$1
    shift

    # The only non-fatal command in the production flow. Capture its real exit
    # value before restoring errexit, with no command between $? and capture.
    set +e
    "$@" > "$_production_nightly_log" 2>&1
    PRODUCTION_NIGHTLY_RC=$?
    set -e
    return 0
}

production_require_nightly_success()
{
    _production_nightly_rc=$1
    if [ "$_production_nightly_rc" -ne 0 ]; then
        echo "PRODUCTION_ACCEPTANCE=FAIL_FULL_NIGHTLY"
        echo "FULL_NIGHTLY_EXIT_CODE=$_production_nightly_rc"
        return 1
    fi
    echo "PRODUCTION_ACCEPTANCE=PASS_BUILD_AND_FULL_NIGHTLY"
    return 0
}
