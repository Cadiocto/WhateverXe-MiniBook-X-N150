#!/bin/sh
# Read-only ACPI table acquisition for CHUWI MiniBook X N150 touchpad work.
# This intentionally does NOT use acpidump -b: -b writes one binary file per
# table, whereas -o redirects the text dump consumed by acpixtract.

set -u

PROG=${0##*/}
OUT=${1:-/var/tmp/chuwi-touchpad-acpi-$(date '+%Y%m%d-%H%M%S')}
case "$OUT" in
/*) ;;
*) OUT="$PWD/$OUT" ;;
esac
ACPIDUMP=${ACPIDUMP:-acpidump}
ACPIXTRACT=${ACPIXTRACT:-acpixtract}
IASL=${IASL:-iasl}
DIGEST=${DIGEST:-digest}
NAWK=${NAWK:-nawk}
SORT=${SORT:-sort}
FIND=${FIND:-find}
TMPDIR=${TMPDIR:-/var/tmp}
TMPFILES="$TMPDIR/${PROG}.$$.files"
TMPRAW="$TMPDIR/${PROG}.$$.raw"

fail()
{
	printf '%s\n' "$PROG: ERROR: $*" >&2
	exit 1
}

warn()
{
	printf '%s\n' "$PROG: WARNING: $*" >&2
}

cleanup()
{
	/bin/rm -f "$TMPFILES" "$TMPRAW"
}
trap cleanup 0
trap 'cleanup; exit 1' 1 2 15

if [ -f "$OUT/acpidump.txt" ] || [ -f "$OUT/SHA256SUMS.txt" ] || [ -d "$OUT/tables" ]; then
	fail "output path already contains ACPI collector outputs: $OUT"
fi

/bin/mkdir -p "$OUT/tables" || fail "cannot create output directory: $OUT"

printf '%s\n' "CHUWI ACPI TABLE COLLECTION" "MODE=READ_ONLY" "OUTPUT=$OUT" "NOTE=No I2C transactions, MMIO writes, device resets, or firmware writes are performed."

# Keep the raw textual dump. This is the input format required by acpixtract.
if "$ACPIDUMP" -o "$OUT/acpidump.txt" \
    >"$OUT/acpidump.stdout.log" 2>"$OUT/acpidump.stderr.log"; then
	:
else
	status=$?
	fail "acpidump text dump failed (exit $status); see acpidump.stderr.log"
fi

# Exit status alone is not evidence that the dump exists or contains tables.
[ -s "$OUT/acpidump.txt" ] || fail "acpidump returned success but produced an empty text dump"
if ! /usr/bin/grep -qi 'DSDT' "$OUT/acpidump.txt"; then
	fail "acpidump text dump does not identify a DSDT table"
fi

# A summary is useful during triage but is not a replacement for the full dump.
if "$ACPIDUMP" -s -o "$OUT/acpi-summary.txt" \
    >"$OUT/acpidump-summary.stdout.log" 2>"$OUT/acpidump-summary.stderr.log"; then
	[ -s "$OUT/acpi-summary.txt" ] || warn "acpidump summary is empty"
else
	status=$?
	warn "acpidump summary failed (exit $status); full text dump retained"
fi

# Extract binary ACPI tables from the text dump in a dedicated subdirectory.
if (cd "$OUT/tables" && "$ACPIXTRACT" -a "$OUT/acpidump.txt") \
    >"$OUT/acpixtract.stdout.log" 2>"$OUT/acpixtract.stderr.log"; then
	:
else
	status=$?
	fail "acpixtract failed (exit $status); see acpixtract logs"
fi

# Require non-empty binary output and a DSDT specifically. The diagnostic
# archive previously recorded EXIT_STATUS=0 while acpi-tables.bin was empty.
"$FIND" "$OUT/tables" -type f -name '*.dat' -size +0c -print >"$TMPFILES" \
    || fail "cannot enumerate extracted ACPI tables"
[ -s "$TMPFILES" ] || fail "acpixtract returned success but produced no non-empty .dat files"
if ! "$NAWK" 'tolower($0) ~ /\/dsdt[^/]*\.dat$/ { found=1 } END { exit(found ? 0 : 1) }' "$TMPFILES"; then
	fail "no non-empty DSDT binary was extracted"
fi

# Disassemble each extracted table for easy inspection of _HID, _CID, _CRS,
# I2CSerialBus, GpioInt, power resources, and related namespace objects.
IASL_STATUS=PASS
while IFS= read -r table; do
	base=${table##*/}
	base_lc=$(printf '%s' "$base" | tr '[:upper:]' '[:lower:]')
	case "$base_lc" in
	dsdt*.dat|ssdt*.dat)
		if (cd "$OUT/tables" && "$IASL" -d "$base"); then
			:
		else
			status=$?
			IASL_STATUS=PARTIAL
			warn "iasl could not disassemble $base (exit $status); binary table retained"
		fi
		;;
	esac
done < "$TMPFILES"

if "$ACPIDUMP" -v >"$OUT/acpidump-version.txt" 2>&1; then
	:
else
	warn "could not capture acpidump version"
fi
if "$IASL" -v >"$OUT/iasl-version.txt" 2>&1; then
	:
else
	warn "could not capture iasl version"
fi

DAT_COUNT=$(wc -l < "$TMPFILES" | "$NAWK" '{print $1}')
DSL_COUNT=$("$FIND" "$OUT/tables" -type f -name '*.dsl' -size +0c -print | wc -l | "$NAWK" '{print $1}')

# Create a standard, verifiable manifest containing both hashes and relative
# filenames. digest(1) format is "SHA256 (path) = hex" on illumos.
"$FIND" "$OUT" -type f ! -name 'SHA256SUMS.txt' -print > "$TMPRAW" \
    || fail "cannot enumerate files for SHA-256 manifest"
"$SORT" "$TMPRAW" > "$TMPFILES" || fail "cannot sort manifest file list"
: > "$OUT/SHA256SUMS.txt"
while IFS= read -r file; do
	case "$file" in
	"$OUT"/*) rel=${file#"$OUT"/} ;;
	*) fail "manifest path escaped output directory: $file" ;;
	esac
	line=$("$DIGEST" -a sha256 "$file" 2>/dev/null) \
	    || fail "digest failed for $rel"
	hash=$(printf '%s\n' "$line" | "$NAWK" '{print $NF}')
	[ "${#hash}" -eq 64 ] || fail "digest returned malformed SHA-256 for $rel"
	case "$hash" in *[!0123456789abcdefABCDEF]*) fail "digest returned non-hex SHA-256 for $rel" ;; esac
	printf '%s  %s\n' "$hash" "$rel" >> "$OUT/SHA256SUMS.txt"
done < "$TMPFILES"

# Verify every generated entry before declaring the collection usable.
while read -r expected rel; do
	[ -n "$expected" ] && [ -n "$rel" ] || fail "malformed SHA256SUMS.txt entry"
	[ -f "$OUT/$rel" ] || fail "manifest target is missing: $rel"
	line=$("$DIGEST" -a sha256 "$OUT/$rel" 2>/dev/null) \
	    || fail "digest verification failed for $rel"
	actual=$(printf '%s\n' "$line" | "$NAWK" '{print $NF}')
	[ "$actual" = "$expected" ] || fail "SHA-256 mismatch: $rel"
done < "$OUT/SHA256SUMS.txt"

printf '%s\n' "ACPI_TEXT_DUMP=PASS" "ACPI_DSDT_BINARY=PASS" "ACPI_DAT_TABLE_COUNT=$DAT_COUNT" "ACPI_DSL_TABLE_COUNT=$DSL_COUNT" "IASL_DISASSEMBLY=$IASL_STATUS" "SHA256_MANIFEST=PASS" "ACPI_COLLECTION=PASS" "NEXT=Inspect tables/*.dsl for the I2C3 child _HID/_CID/_CRS and GPIO/power resources." "OUTPUT=$OUT"
exit 0
