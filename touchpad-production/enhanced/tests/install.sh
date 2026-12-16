#!/bin/bash
set -euo pipefail
cmp ../post36/package/transaction.py package/transaction.py
cmp ../post36/package/chuwipad.fdi package/chuwipad.fdi
python3 -B ../post36/tests/install.py
python3 -B tests/upgrade.py
