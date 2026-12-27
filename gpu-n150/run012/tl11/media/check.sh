#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Usage: check.sh DESKTOP_CHECK_OUT NEW_OUT [LINUX_HEADER_CHECKOUT [MESA XCB_INCLUDE]]
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
desktop=$(cd "$1" && pwd)
(cd "$desktop/tl11" && sha256sum --quiet -c "$m/../desktop/tl11.sha256")
bash "$m/build.sh" "$desktop/tl11/gpu-n150/run012/tl06" "${@:2}"
python3 -IB "$m/check.py" "$2/probe" "$desktop" --avsync "$2/avsync"
python3 -IB "$m/colors.py" "$2/libn150video.so" "$desktop"
