set -eu
: "${OUT:?Set OUT to a writable output directory}"
mkdir -p "$OUT"
out=$(cd "$OUT" && pwd)
cd ax101-run217
for theme in light dark;do
  mkdir -p "$out/$theme"
  export GTK_THEME=Adwaita
  if test "$theme" = dark;then export GTK_THEME=Adwaita:dark;fi
  for suite in gtk217 gtk-tl42 gtk-test gtk-tl12;do
    echo "$theme $suite"
    python3 -B "tests/$suite.py" "$out/$theme"
  done
done
export GTK_THEME=Adwaita
python3 -B tests/xembed.py "$out/light"
python3 -B tests/desktop-test.py
