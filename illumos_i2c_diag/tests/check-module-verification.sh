#!/bin/sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
VERIFY="$HERE/verify-kernel-module.sh"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT HUP INT TERM

mkdir -p "$TMP/bin" "$TMP/out"
printf 'mock kernel module\n' > "$TMP/intel_lpss_i2c"

cat > "$TMP/bin/file" <<'FILE_EOF'
#!/bin/sh
set -eu
printf 'ELF 64-bit LSB relocatable AMD64 Version 1\n'
FILE_EOF

cat > "$TMP/bin/elfdump" <<'ELFDUMP_EOF'
#!/bin/sh
set -eu
case "$1" in
-e)
  printf 'ei_class: %s\n' "${MOCK_ELF_CLASS:-ELFCLASS64}"
  printf 'e_machine: %s\n' "${MOCK_ELF_MACHINE:-EM_AMD64}"
  ;;
-c)
  if [ "${MOCK_CTF:-present}" = present ]; then
    printf '[ 9] .SUNW_ctf SHT_PROGBITS\n'
  else
    printf '[ 9] .symtab SHT_SYMTAB\n'
  fi
  ;;
-s)
  printf 'Name: _init\nName: _fini\n'
  if [ "${MOCK_ENTRY_SYMBOL:-present}" = present ]; then
    printf 'Name: _info\n'
  fi
  ;;
*)
  echo "unexpected elfdump invocation: $*" >&2
  exit 2
  ;;
esac
ELFDUMP_EOF

cat > "$TMP/bin/digest" <<'DIGEST_EOF'
#!/bin/sh
set -eu
printf '0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef  %s\n' "$3"
DIGEST_EOF
chmod +x "$TMP/bin/file" "$TMP/bin/elfdump" "$TMP/bin/digest"

run_verify() {
  FILE_CMD="$TMP/bin/file" \
  ELFDUMP_CMD="$TMP/bin/elfdump" \
  DIGEST_CMD="$TMP/bin/digest" \
  sh "$VERIFY" "$1" "$TMP/out"
}
reset_out() {
  rm -rf "$TMP/out"
  mkdir -p "$TMP/out"
}

# Positive control: an ELF64 AMD64 module with CTF and driver entry points.
run_verify "$TMP/intel_lpss_i2c" > "$TMP/positive.log"
test -s "$TMP/out/intel_lpss_i2c.ko"
grep -Fq 'ELFCLASS64' "$TMP/out/module-elf-header.txt"
grep -Fq 'EM_AMD64' "$TMP/out/module-elf-header.txt"
grep -Fq '.SUNW_ctf' "$TMP/out/module-elf-sections.txt"
grep -Fq '_info' "$TMP/out/module-elf-symbols.txt"
grep -Eq '[0-9a-f]{64}' "$TMP/out/module-sha256.txt"

# Negative control 1: ELF32 must not be accepted.
reset_out
if MOCK_ELF_CLASS=ELFCLASS32 run_verify "$TMP/intel_lpss_i2c" >/dev/null 2>&1; then
  echo 'negative control failed: ELF32 module was accepted' >&2
  exit 1
fi

# Negative control 2: non-AMD64 machine must not be accepted.
reset_out
if MOCK_ELF_MACHINE=EM_386 run_verify "$TMP/intel_lpss_i2c" >/dev/null 2>&1; then
  echo 'negative control failed: non-AMD64 module was accepted' >&2
  exit 1
fi

# Negative control 3: missing CTF metadata must not be accepted.
reset_out
if MOCK_CTF=missing run_verify "$TMP/intel_lpss_i2c" >/dev/null 2>&1; then
  echo 'negative control failed: module without CTF was accepted' >&2
  exit 1
fi

# Negative control 4: missing module entry point must not be accepted.
reset_out
if MOCK_ENTRY_SYMBOL=missing run_verify "$TMP/intel_lpss_i2c" >/dev/null 2>&1; then
  echo 'negative control failed: module without _info was accepted' >&2
  exit 1
fi

# Negative control 5: missing build output must not be accepted.
reset_out
if run_verify "$TMP/does-not-exist" >/dev/null 2>&1; then
  echo 'negative control failed: missing module output was accepted' >&2
  exit 1
fi

echo 'kernel-module verification tests passed (positive control and 5 negative controls)'
