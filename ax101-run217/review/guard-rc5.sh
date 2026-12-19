set -eu
d=$(realpath "$1")
x=$(realpath "$2")/ax101-run217
for i in replay_tl43 replay_tl44; do /usr/bin/python3 -B "$d/loopback-only.py" "$x/review/TL43-49/$i.py" "$x"; done
/usr/bin/python3 -B "$d/loopback-only.py" "$x/tests/test_rc5.py"
/usr/bin/python3 -B "$d/loopback-only.py" "$x/review/Controls/rc4-loopback.py" "$x"
/usr/bin/python3 -B "$d/loopback-only.py" "$x/tests/tls217.py"
echo GUARDED_PARENT_PROCESSES=PASS
