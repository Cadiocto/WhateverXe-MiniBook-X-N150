#!/bin/sh
set -eu

if [ "$#" -ne 2 ]; then
	echo "usage: $0 built-module output-directory" >&2
	exit 2
fi

MODULE_SRC=$1
OUTPUT_DIR=$2
FILE_CMD=${FILE_CMD:-/usr/bin/file}
ELFDUMP_CMD=${ELFDUMP_CMD:-/usr/bin/elfdump}
DIGEST_CMD=${DIGEST_CMD:-/usr/bin/digest}

MODULE_OUT="$OUTPUT_DIR/intel_lpss_i2c.ko"
mkdir -p "$OUTPUT_DIR"

if [ ! -s "$MODULE_SRC" ]; then
	echo "missing or empty built kernel module: $MODULE_SRC" >&2
	exit 1
fi

cp -p "$MODULE_SRC" "$MODULE_OUT"
[ -s "$MODULE_OUT" ] || {
	echo "module copy is empty: $MODULE_OUT" >&2
	exit 1
}

"$FILE_CMD" "$MODULE_OUT" > "$OUTPUT_DIR/module-file.txt"
"$ELFDUMP_CMD" -e "$MODULE_OUT" > "$OUTPUT_DIR/module-elf-header.txt"
"$ELFDUMP_CMD" -c "$MODULE_OUT" > "$OUTPUT_DIR/module-elf-sections.txt"
"$ELFDUMP_CMD" -s "$MODULE_OUT" > "$OUTPUT_DIR/module-elf-symbols.txt"

if ! grep -Eq 'ELFCLASS64|ELF 64-bit' "$OUTPUT_DIR/module-elf-header.txt"; then
	echo "module is not verified as ELF64" >&2
	exit 1
fi
if ! grep -Eq 'EM_AMD64|EM_X86_64|AMD64' "$OUTPUT_DIR/module-elf-header.txt"; then
	echo "module is not verified as AMD64" >&2
	exit 1
fi
if ! grep -Fq '.SUNW_ctf' "$OUTPUT_DIR/module-elf-sections.txt"; then
	echo "module is missing the expected .SUNW_ctf section" >&2
	exit 1
fi
for symbol in _init _fini _info; do
	if ! grep -Fq "$symbol" "$OUTPUT_DIR/module-elf-symbols.txt"; then
		echo "module is missing kernel module entry symbol: $symbol" >&2
		exit 1
	fi
done

"$DIGEST_CMD" -a sha256 "$MODULE_OUT" > "$OUTPUT_DIR/module-sha256.txt"
ls -l "$MODULE_OUT" > "$OUTPUT_DIR/module-ls.txt"
printf 'driver kernel module verification passed\n'
printf 'module=%s\n' "$MODULE_OUT"
cat "$OUTPUT_DIR/module-sha256.txt"
