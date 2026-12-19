Сохранены контрольные суммы, описание, стенд и обезличенные доказательства. Все 40 файлов reference целиком находятся в неизменённом AX101-TL64-HOLD-TL65-TL66.zip. В Git те же байты можно восстановить с помощью команд ниже из корня ветки. Сравнение по манифесту обязательно.

```bash
set -eu
d=$(mktemp -d)
cp -R ax101-run217/review/TL65-66/. "$d/"
while read -r hash file; do
    case "$file" in
        reference/source/*|reference/installer/*) src=ax101-run217/app/${file##*/} ;;
        reference/ax101-run217/*) src=${file#reference/} ;;
        *) continue ;;
    esac
    mkdir -p "$d/$(dirname "$file")"
    git show "761a2fc3d5fbb6c49a66145093c7ae3a1a151bd4:$src" >"$d/$file"
done <"$d/SHA256SUMS"
(cd "$d" && sha256sum --quiet -c SHA256SUMS)
```
