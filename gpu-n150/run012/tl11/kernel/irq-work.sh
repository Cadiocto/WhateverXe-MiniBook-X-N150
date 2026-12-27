#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
here=$(dirname "$(realpath "$0")")
file=$(realpath "$1")/usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_breadcrumbs.c
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
mode=()
if [[ ${2:-after} == before ]]; then mode=(-DBEFORE); fi
sed -n '/^static struct llist_node \*$/,/^}/p; /^static void signal_irq_work(/,/^}/p' "$file" > "$t/irq-work.h"
[[ $(grep -c '^static void signal_irq_work(' "$t/irq-work.h") == 1 ]]
"${CC:-cc}" -std=gnu11 -Wall -Wextra -Werror -Wno-unused-function -O1 -g \
    -fsanitize=undefined -fno-sanitize-recover=all -I"$t" "${mode[@]}" \
    "$here/irq-work.c" -o "$t/check"
timeout 10s "$t/check"
