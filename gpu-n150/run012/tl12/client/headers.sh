#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Syntax check under Linux against source headers, no guest or ABI claim.
set -euo pipefail
export LC_ALL=C
here=$(dirname "$(realpath "$0")")
gate=$(realpath -e "$1")
mesa=$(realpath -e "$2")
[[ $(git -C "$gate" rev-parse HEAD) == c893fd03ad8b8be59f62b9f3a1573835ff5b1b67 ]]
(cd "$mesa" && sha256sum -c "$here/headers.sha256")
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
bash "$here/stage.sh" "$dir/src"
cd "$dir/src"
g=$gate/usr/src
i=$(gcc-14 -print-file-name=include)
a=tl11/first
cc=(gcc-14 -m64 -std=gnu11 -O2 -Wall -Wextra -Werror -DCHECK3_QUALIFICATION -DCHECK3_CAPTURE
    -I"$a" -Itl12/stop -D__EXTENSIONS__ -DEGL_NO_X11 -include sys/ioccom.h -fsyntax-only
    -D__sun -D__SVR4 -D__illumos__ -D__unix -D__amd64 -D_LP64 -U__linux__ -Ulinux -nostdinc
    -isystem "$mesa" -isystem "$g/head" -isystem "$g/uts/common" -isystem "$g/uts/intel" -isystem "$i")
"${cc[@]}" abi.c
"${cc[@]}" -fPIC tl11/first/{providers,first,no_context}.c
"${cc[@]}" -DCHECK3_FIXTURE -DCHECK3_LINK_IRIS -Dioctl=__wrap_ioctl tl11/first/{providers,first,transport_test}.c
"${cc[@]}" -D_REENTRANT tl12/stop/matrix.c
echo 'Linux syntax only, illumos c893 and Mesa 21.3.9 headers.'
