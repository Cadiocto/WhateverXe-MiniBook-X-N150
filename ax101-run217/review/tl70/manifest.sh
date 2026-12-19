set -eu
cd "$1"
find . -type f ! -path ./SHA256SUMS -printf "%P\n"|LC_ALL=C sort|xargs -d '\n' sha256sum >SHA256SUMS
python3 -IB verify-rc5.py
