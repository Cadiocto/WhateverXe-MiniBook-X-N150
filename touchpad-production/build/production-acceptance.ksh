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


# Run nightly with live mirrors of its private build_noise stream and the
# actual log/nightly.log progress file. The build remains local to the guest;
# only append-only evidence is streamed back over the shared workspace.
production_capture_nightly_live()
{
    _production_live_console=$1
    _production_live_noise=$2
    _production_live_resources=$3
    _production_live_nightly_source=$4
    _production_live_nightly_target=$5
    shift 5

    _production_live_done="${_production_live_noise}.done"
    _production_live_status="${_production_live_noise}.status"
    : > "$_production_live_noise"
    : > "$_production_live_resources"
    : > "$_production_live_nightly_target"
    rm -f "$_production_live_done" "$_production_live_status"

    # exec preserves the child PID used by nightly for its TMPDIR name.
    set +e
    ( exec "$@" > "$_production_live_console" 2>&1 ) &
    _production_live_pid=$!
    _production_live_source="/tmp/nightly.tmpdir.${_production_live_pid}/build_noise"

    (
        _production_live_offset=0
        _production_live_nightly_offset=0
        _production_live_sample=0
        while [ ! -f "$_production_live_done" ]; do
            if [ -f "$_production_live_source" ]; then
                _production_live_size=$(wc -c < "$_production_live_source" | tr -d '[:space:]')
                case "$_production_live_size" in
                    ''|*[!0-9]*) ;;
                    *)
                        if [ "$_production_live_size" -gt "$_production_live_offset" ]; then
                            _production_live_delta=$((_production_live_size - _production_live_offset))
                            _production_live_start=$((_production_live_offset + 1))
                            if tail -c "+$_production_live_start" "$_production_live_source" \
                                | head -c "$_production_live_delta" >> "$_production_live_noise"; then
                                _production_live_offset=$_production_live_size
                            else
                                echo "NIGHTLY_NOISE_MIRROR_READ=FAIL" >> "$_production_live_resources"
                            fi
                        fi
                        ;;
                esac
            fi

            if [ -f "$_production_live_nightly_source" ]; then
                _production_live_nightly_size=$(wc -c < "$_production_live_nightly_source" | tr -d '[:space:]')
                case "$_production_live_nightly_size" in
                    ''|*[!0-9]*) ;;
                    *)
                        if [ "$_production_live_nightly_size" -gt "$_production_live_nightly_offset" ]; then
                            _production_live_nightly_delta=$((_production_live_nightly_size - _production_live_nightly_offset))
                            _production_live_nightly_start=$((_production_live_nightly_offset + 1))
                            if tail -c "+$_production_live_nightly_start" "$_production_live_nightly_source" \
                                | head -c "$_production_live_nightly_delta" >> "$_production_live_nightly_target"; then
                                _production_live_nightly_offset=$_production_live_nightly_size
                            else
                                echo "NIGHTLY_LOG_MIRROR_READ=FAIL" >> "$_production_live_resources"
                            fi
                        fi
                        ;;
                esac
            fi

            _production_live_sample=$((_production_live_sample + 1))
            if [ $((_production_live_sample % 10)) -eq 0 ]; then
                {
                    echo "=== GUEST_RESOURCE_SAMPLE $(date) ==="
                    if command -v swap >/dev/null 2>&1; then
                        swap -s
                    fi
                    if command -v vmstat >/dev/null 2>&1; then
                        vmstat 1 2
                    fi
                } >> "$_production_live_resources" 2>&1
            fi
            sleep 1
        done

        # Final tails in case nightly appended between the last poll and exit.
        if [ -f "$_production_live_source" ]; then
            _production_live_size=$(wc -c < "$_production_live_source" | tr -d '[:space:]')
            case "$_production_live_size" in
                ''|*[!0-9]*) ;;
                *)
                    if [ "$_production_live_size" -gt "$_production_live_offset" ]; then
                        _production_live_delta=$((_production_live_size - _production_live_offset))
                        _production_live_start=$((_production_live_offset + 1))
                        tail -c "+$_production_live_start" "$_production_live_source" \
                            | head -c "$_production_live_delta" >> "$_production_live_noise"
                        _production_live_offset=$_production_live_size
                    fi
                    ;;
            esac
        fi
        if [ -f "$_production_live_nightly_source" ]; then
            _production_live_nightly_size=$(wc -c < "$_production_live_nightly_source" | tr -d '[:space:]')
            case "$_production_live_nightly_size" in
                ''|*[!0-9]*) ;;
                *)
                    if [ "$_production_live_nightly_size" -gt "$_production_live_nightly_offset" ]; then
                        _production_live_nightly_delta=$((_production_live_nightly_size - _production_live_nightly_offset))
                        _production_live_nightly_start=$((_production_live_nightly_offset + 1))
                        tail -c "+$_production_live_nightly_start" "$_production_live_nightly_source" \
                            | head -c "$_production_live_nightly_delta" >> "$_production_live_nightly_target"
                        _production_live_nightly_offset=$_production_live_nightly_size
                    fi
                    ;;
            esac
        fi
        {
            echo "NIGHTLY_CHILD_PID=$_production_live_pid"
            echo "NIGHTLY_BUILD_NOISE_SOURCE=$_production_live_source"
            echo "NIGHTLY_BUILD_NOISE_MIRRORED_BYTES=$_production_live_offset"
            echo "NIGHTLY_LOG_SOURCE=$_production_live_nightly_source"
            echo "NIGHTLY_LOG_MIRRORED_BYTES=$_production_live_nightly_offset"
        } > "$_production_live_status"
    ) &
    _production_live_monitor_pid=$!

    wait "$_production_live_pid"
    _production_live_rc=$?
    : > "$_production_live_done"
    wait "$_production_live_monitor_pid"
    _production_live_monitor_rc=$?
    rm -f "$_production_live_done"
    set -e

    PRODUCTION_NIGHTLY_RC=$_production_live_rc
    echo "NIGHTLY_CHILD_EXIT_CODE=$_production_live_rc" >> "$_production_live_status"
    echo "NIGHTLY_MIRROR_MONITOR_EXIT_CODE=$_production_live_monitor_rc" >> "$_production_live_status"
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
