set -eu
k=$(realpath "$1")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cd "$t"
unzip -q "$k/Sources.zip" -d current
cp -a current previous
(cd previous;git apply -R --whitespace=nowarn "$k/RC5.diff")
for tree in previous current;do
   /usr/bin/python3 -B "$k/loopback-only.py" "$k/compare-rc5.py" "$tree/ax101-run217"
done
