#!/bin/sh
set -eu
WF="$(dirname "$0")/../../.github/workflows/build-touchpad-standalone.yml"
check() {
  grep -Fq 'runtime/perl-522' "$1" &&
  grep -Fq 'export PERL_VERSION="5.22"' "$1" &&
  grep -Fq 'export PERL_PKGVERS="-522"' "$1" &&
  grep -Fq "git describe --always --all --long --dirty" "$1"
}
check "$WF" || { echo "missing OpenIndiana illumos build prerequisites" >&2; exit 1; }
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT HUP INT TERM
sed '/PERL_VERSION="5.22"/d' "$WF" > "$TMP"
if check "$TMP"; then
  echo "negative control failed: missing Perl override was accepted" >&2
  exit 1
fi
echo "OpenIndiana build prerequisite checks passed (negative control rejected)"
