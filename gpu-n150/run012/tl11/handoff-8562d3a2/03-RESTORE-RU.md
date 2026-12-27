# Восстановление для исполнителя

## Шаг 1. Сверь Git и снимок

В ZIP лежат промпт и задание, карта текущего состояния, скрипты проверки, восстановленный патч, срез исходников и последние записи журналов. Это компактный комплект для старта. Компиляторы, дерево полной ОС, зависимости и двоичные результаты остаются во внешних источниках. Файлы в source даны для сверки с d1238e15. Не заменяй ими свежую ветку.

Из корня распакованного комплекта в Bash на Linux x86-64 с Python 3.11+ и Git запусти следующие команды. В качестве альтернативы открой в GitHub каталог gpu-n150/run012/tl11/handoff-8562d3a2. Если репозиторий уже есть, укажи его путь в repo и пропусти clone. Сначала сохрани незакоммиченные правки. Используй чистую копию или отдельное рабочее дерево Git. Не делай reset --hard и force push.

```bash
set -euo pipefail
snap=$PWD
sha256sum --quiet -c SHA256SUMS.txt
branch=agent/oi-intel-n150-gpu
job=$(mktemp -d)
repo=$job/project
git clone --branch "$branch" --single-branch https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150.git "$repo"
python3 -IB "$snap/04-VERIFY.py" "$repo"
v=$repo/gpu-n150/run012/tl11
git -C "$repo" fetch --no-tags origin "refs/heads/$branch"
git -C "$repo" log -5 --format='%H %T %s' FETCH_HEAD
git -C "$repo" diff --stat d1238e1511c5e516381eedde1383f32ddeae0f1a FETCH_HEAD
```

Каталог job должен быть на разделе с достаточным местом и правом выполнения. При ограниченном tmpfs выбери рабочий диск. Если Git по сети недоступен, используй подключение GitHub. Получи точное дерево и историю. Архив кода без истории недостаточен для проверки родителя запроса. Для чтения статуса достаточно GitHub API и вложенного снимка.

Прочитай `AGENTS.md`, `gpu-n150/AGENTS.md`, актуальные документы и все четыре журнала именно в текущей ветке. Обнови статус активных jobs перед планированием. Для Active/Queued родительский статус workflow бывает менее точным, чем состояние jobs. Никогда не дублируй уже отправленный запрос.

## Шаг 2. Проверь четыре восстановленных файла

Передача содержит изменения из рабочей папки прерванной сессии, которых на момент сверки не было в d1238e15. Скрипт 04 проверяет применимость без изменения файлов. Если обратное применение уже возможно, проверь эквивалентность и не применяй второй раз. Если совпали лишь отдельные части, перенеси только недостающую логику. Патч не даёт разрешения публиковать непроверенные результаты под новым SHA.

```bash
patchfile=$snap/recovered/TL11-lkpi-maps.patch
git -C "$repo" apply --stat "$patchfile"
git -C "$repo" apply --check --whitespace=error-all "$patchfile"
```

При чистой прямой проверке и после чтения патча примени его в рабочей копии. Проверь командой `git -C "$repo" apply --reverse --check "$patchfile"`. В коммит включи новый файл evidence/lkpi-maps.log явно. Это журнал прошлой проверки. Запиши собственные результаты отдельно. Обнови проверки ABI на обеих системах. Не смешивай патч с отдельным запросом CI.

Для дополнительных отрицательных тестов после сборки используй `python3 -IB "$snap/recovered/recheck_maps.py" "$v" "$stock_native_zip" "$export" "$groups" "$drm_groups"`. В историческом логе патча сохранён прогон stock №1. Для независимого повтора использовался stock №2. Вход stock_native_zip — проверенный нативный stock из №2, ID 17985602555, SHA-256 `0cd2f22092f0dfbe678d14e569ab16c72a0a9d6a58bc4ebc0572f4a18eb4098f`. Если истёк, не выдавай иной вход за исходный. export содержит обычные A0 и A1 после stage.py. В groups нужны `{stock,paired}/{A0,A1}/{linuxkpi,headless,display,drm_helpers,drm_kms}.host.o` и в drm_groups соответствующие `drm_core.host.o`. В качестве источника DRM используй проверенные частичные линки iommu/linked.sh. Этот тест частично моделирует вывод nm на Solaris. Полная проверка mapfile производится на нативных результатах.

## Шаг 3. Получи исходники и тяжелые зависимости самостоятельно

Сначала работай из GitHub. Скрипты `tl11/linux/prepare.py`, `tl11/ci/stage.py` и `tl11/ci/host.py` получают закреплённые версии illumos-drm, Gate, Rust и DDI для конкретных профилей. Для локальной матрицы при наличии сети запускай из корня нового checkout с отсутствующим каталогом inputs и доступными Cargo и Git. Выбери новый out. Сначала проверь, нет ли успешной матрицы на том же SHA и не нужна ли лишь точечная проверка.

```bash
cd "$repo"
export CC=gcc-14
command -v "$CC"
test -x /usr/gnu/bin/ln
python3 -IBu "$v/linux/prepare.py"
out=$job/matrix
mkdir -p "$out"/{paired,stock}
for profile in paired stock
do
  for a in A0 A1
  do
    python3 -IBu "$v/linux/matrix.py" "inputs/pair/$a" inputs/gate "$profile" "$out/$profile/$a"
  done
done
```

Если отсутствует gcc-14 или путь /usr/gnu/bin/ln, используй подготовленное окружение Linux workflow. Не меняй для этого настройки ноутбука. Путь inputs/gate указывает на полный Gate c893fd03ad8b8be59f62b9f3a1573835ff5b1b67. Подкаталог gate в локальном экспорте TL11 является только набором изменённых исходников.

Для локального стенда integrate.sh есть отдельные входы. Используй проверенную распаковку TL10 из среды, если она сохранилась. Иначе найди самостоятельно в Библиотеке `OI-N150-GPU-RUN012-TL10-REVIEW-TL11-RU.zip` с SHA-256 `fda752409a642732d005f15532b077059e01ac2f09b909ab85d731fb6b2c7699`. Из него нужен только `OI-N150-GPU-RUN012-TL10-RESULTS-RU.zip`. Старое поручение из него уже заменено. Ни архив, ни его приватные адреса не передавай в CI. Если в среде нет Библиотеки, продолжай с доступными GitHub workflow и переносимыми стендами. Не жди ручной пересылки.

## Шаг 4. Локальная интеграция

Нужны GCC, G++, binutils, Git, Python, GNU tar, xz, unzip, patch, ASan/UBSan, Mesa llvmpipe, EGL, GLES, X11, FFmpeg и используемые кодеки. Сначала проверь ресурсы. Задай outer абсолютным путём к ранее найденному комплекту, а job — новым каталогом за пределами репозитория без пробелов. При наличии сверенных kit и work пропусти распаковку.

```bash
echo "fda752409a642732d005f15532b077059e01ac2f09b909ab85d731fb6b2c7699  $outer" | sha256sum -c -
unzip -p "$outer" OI-N150-GPU-RUN012-TL10-RESULTS-RU.zip > "$job/tl10.zip"
echo "c241f303ea657d02d327cba76361d33bb429c5e5cfb36f5cdaff4dec0233ffce  $job/tl10.zip" | sha256sum -c -
kit=$job/kit
work=$job/work
unzip -q "$job/tl10.zip" -d "$kit"
(cd "$kit" && sha256sum --quiet -c SHA256SUMS.txt)
bash "$kit/restore.sh" "$work"
bash "$kit/toolchain.sh" "$job/rust"
export PATH="$job/rust/prefix/bin:$PATH" CARGO_BUILD_JOBS=1 CARGO_NET_OFFLINE=true
bash "$snap/05-LINUX.sh" focus "$repo" "$work" "$kit" "$job/focus"
bash "$snap/05-LINUX.sh" full "$repo" "$work" "$kit" "$job/all"
```

`work/repo` — старая копия TL10, её не используй для продолжения разработки. Новая версия `v/integrate.sh` уже вызывает desktop/check.sh с текущим view. Повторный запуск графической части ради заголовков TL09 больше не нужен. При наличии полного результата для текущего неизменного дерева переходи к исправлениям. Для повторной интеграции всегда выбирай новый output.

Отдельно проверяй полные Rust-архивы, модули и сочетание с C. Для следующих команд `out` соответствует собранной выше матрице, `job/all/integration` создаётся режимом full. Режим focus ограничен проверкой частной регистрации и демонтажа.

```bash
integration=$job/all/integration
bash "$v/../tl09/rust.sh" "$work/basekit/base" "$integration/view/work" "$kit/input/inputs/cargo.tar.gz" "$job/rust-objects"
bash "$v/iommu/rust.sh" "$integration" "$job/rust-objects" "$job/rust-tests"
bash "$v/iommu/linked.sh" "$job/rust-objects" "$out/stock" "$out/paired" "$job/links"
(cd "$v/package" && python3 -IB test_review.py -v)
```

Для проверки mapfile в рабочей копии с применённым патчем укажи `stock_native_zip`. В переменной `out` оставь путь к матрице C, в `integration` — полный локальный прогон. Отдельная линковка Rust повторяет правила `linux/drm_abi.py`. Не подставляй общий объект PCI и DRM в качестве drm_core.

```bash
echo "0cd2f22092f0dfbe678d14e569ab16c72a0a9d6a58bc4ebc0572f4a18eb4098f  $stock_native_zip" | sha256sum -c -
drm_groups=$job/drm-groups
mkdir "$drm_groups"
for profile in stock paired
do
  suffix=""
  if [[ $profile == paired ]]; then suffix=-private; fi
  for a in A0 A1
  do
    mkdir -p "$drm_groups/$profile/$a"
    lib="$job/rust-objects/$a$suffix/x86_64-unknown-linux-gnu/debug/libdrm_module.a"
    ld -r -o "$drm_groups/$profile/$a/drm_core.host.o" --whole-archive "$lib" --no-whole-archive
  done
done
python3 -IB "$snap/recovered/recheck_maps.py" "$v" "$stock_native_zip" "$integration/view/work" "$out" "$drm_groups"
```

## Шаг 5. GitHub Actions

Нужные проверки и повторные сборки разрешены владельцем. Перед отправкой оцени доступность локальной проверки, запущенные работы, SHA и состояние очереди. Нативный прогон требует изолированной OpenIndiana. На ноутбуке ничего не выполняй.

| Что проверяется | Workflow в .github/workflows | Единственный файл запроса относительно gpu-n150/run012/tl11 |
|---|---|---|
| C, Linux и карты линковки | oi-n150-tl11-linux.yml | linux/request.txt |
| Marco, Present и видео на Xvfb | oi-n150-tl11-present.yml | marco/request.txt |
| OpenIndiana A0/A1 | oi-intel-n150-tl11.yml | ci/request.txt |

Для проверки без запуска открой ссылки из 02 и evidence/ci.json через GitHub. Если в среде доступна настроенная GitHub CLI, подойдут следующие команды.

```bash
r=Cadiocto/WhateverXe-MiniBook-X-N150
gh run list -R "$r" --branch "$branch" --limit 12
gh run view 52129015514 -R "$r" --json headSha,status,conclusion,attempt,jobs,url
gh api "repos/$r/actions/runs/52129015514/artifacts" --jq '.artifacts[] | [.id,.name,.digest,.expired,.expires_at]'
```

Сначала сохрани код и журналы в рабочей ветке, убедись в правильном удалённом SHA. Для нужного запуска используй отдельный коммит, где изменён ровно один требуемый request.txt. Его единственная строка должна содержать полный SHA непосредственного родителя. Проверь это до отправки и прочитай условия конкретного workflow. Не добавляй [skip ci] в коммит запуска. Не отправляй объединённый запрос. Журнал с run ID сохраняй отдельно. При конкурирующем обновлении ветки заново проверь родителя. Не переиспользуй старые запросы TL05. Не отменяй выполняющийся нативный прогон ради нового.

По завершении сверяй каждый job и отдельно evidence и native для обоих профилей. Не смешивай разные попытки и SHA. Используй `package/README-RU.md` и `package/review.py`. Даже успешный №3 относится к более ранним исходникам. Сохрани различие между сборкой, готовностью к загрузке и аппаратным подтверждением.

## Шаг 6. Возобновляемые журналы

- `GPU-STATE.md` — первая команда для продолжения, SHA кода и состояние очереди.
- `gpu-n150/GPU-CHANGELOG.md` — реализованные изменения и устранённые причины.
- `gpu-n150/GPU-BUILD-HISTORY.md` — платформа, профиль, SHA исходников и запроса, номера попыток, job ID, артефакты, результаты и первая ошибка.
- `gpu-n150/docs/GPU-RUN012-CURRENT-STATE.md` — блокеры и точная следующая техническая задача.

Сохраняй сразу после значимого события. При изменениях не оставляй более 10 минут несохранённой работы. Отдельно фиксируй неудачи, успешные повторы и изменение статуса. Для обычных контрольных точек применяй [skip ci]. Сверяй удалённый HEAD, дерево и историю Actions после каждой публикации. Не публикуй персональные сведения, ключи, большие двоичные зависимости и необработанные логи устройства.
