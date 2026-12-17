# AX101 Wi-Fi Tray 1.4.3 RC2 · TL13

Самостоятельная директория исходников. База пользовательской части взята из ax101-run216/app на 4e4c47d493c8103fc84bb3bcb5973c586d044774. Исходный RC3, дерево драйвера и его workflow не входят в область записи. Установщик использует только список FILES из update/update.py. Вложенный UPDATE-RU.md содержит операции с реальной системой. Следующие проверки предназначены для непривилегированного пользователя на изолированном стенде.

## Пакет и тесты

Войти в каталог этих исходников. В переменную HEAD143 записать идентификатор выпуска из BUILD.txt либо взять SHA опубликованного коммита. B указывает на распакованный эталон ax101-run216, I на каталог AX101-RUN216-RC3-Installer. Использовать именно контрольные архивы Team Lead. Для идентичного ZIP использовать CPython и zlib тех же версий, которые указаны в журнале build.log. Внешний Git SHA передаётся, так как не может быть записан внутрь собственного коммита. Верифицировать его по списку blob.

```sh
export PYTHONDONTWRITEBYTECODE=1
python3 -B package.py result "$HEAD143"
unzip -t result/AX101-TL13.zip
unzip result/AX101-TL13.zip -d result
python3 -B tests/rc3-negative.py "$B"
bash tests/regress.sh "$B"
python3 -B tests/test_manager.py
python3 -B tests/tl12_manual_failure.py .
python3 -B tests/test_tl12_recovery.py
python3 -B tests/test_tl12_desktop.py result/AX101-TL13
python3 -B tests/tl13-platform.py result/AX101-TL13
python3 -B tests/tl13-launch.py result
bash tests/tl13-box.sh result
python3 -B tests/tl13-illumos.py result/AX101-TL13 "$PROFILES_C"
```

PROFILES_C указывает на usr/src/cmd/profiles/profiles.c из illumos-gate c893fd03ad8b8be59f62b9f3a1573835ff5b1b67. Тест сверяет blob и компилирует только вывод утилиты с заданным набором записей вместо NSS. Для tl13-box.sh нужны Linux с непривилегированным пространством имён пользователя и bwrap. Изоляция допускает один UID, поэтому ожидается отказ при попытке перейти к отдельному admin уже после доверенной распаковки. Файлы хоста этому процессу для записи не предоставляются. Сценарий tl13-transaction.py использует временную файловую систему прежнего теста, подставляет ответы платформы и beadm, проверяет порядок резервирования и обработку отказов.

regress.sh копирует оригинальные тесты и установочный код в одноразовый каталог, подставляя app 1.4.3. Содержимое исходных тестов не редактируется. Часть исходных контрактов использует базовый Controller. Новая GTK-точка входа всегда создаёт Manager. Поведение рабочего наследника проверяется отдельно в test_manager.py на настоящих хранилищах с синтетическими сетевыми ответами. Для воспроизведения исторических отрицательных контролей использовать bash extra/negative-controls.sh из подлинного полного архива RC3 в его корневом каталоге. Процедура проверяет старые отрицательные случаи и вызывает отдельные стендовые фрагменты C. Нативную сборку запускать не требуется.

Для стенда установки T — исходный пользовательский пакет Tray 1.3.1 с install.sh из RUN215, D — каталог AX101-Diagnostics-RUN215 с ax101-diag.py, R — каталог с подкаталогом payload и исходными iwx и firmware RUN215. Оригинальные бинарные файлы используются только в одноразовом имитаторе файловой системы. Нужны GI и GTK3 также для проверки зависимостей старого установщика.

```sh
python3 -B tests/update-test.py "$T" "$D" "$R" "$I" result/AX101-TL13
python3 -B tests/tl13-transaction.py "$T" "$D" "$R" "$I" result/AX101-TL13
```

Для GTK использовать выделенный пустой DISPLAY X11 с XTEST, без другого системного трея и открытых окон, размер от 1366×1024. Доступ к устройству iwx0 не нужен. XEmbed-тест создаёт только свой временный контейнер значка, перемещает указатель и эмулирует два клика на этом дисплее. Не выполнять на рабочем экране. Нужны PyGObject, GTK 3.24, svg-загрузчик GdkPixbuf, libX11, libXtst и Gio. В gtk-test.py счётчики ресурсов читаются через Linux /proc. Эти зависимости тестовой машины не устанавливаются в OpenIndiana.

```sh
export GDK_BACKEND=x11 NO_AT_BRIDGE=1 GTK_THEME=Adwaita G_DEBUG=fatal-criticals
/usr/bin/python3 -B tests/gtk-test.py shots
GTK_THEME=Adwaita:dark GDK_DPI_SCALE=1.2 /usr/bin/python3 -B tests/gtk-test.py shots-dark
/usr/bin/python3 -B tests/gtk-tl12.py shots
/usr/bin/python3 -B tests/xembed.py shots
/usr/bin/python3 -B tests/desktop-test.py
```

В desktop-test.py меняется путь Exec в копии ярлыка для входа в launch.py из временного HOME. Адаптер заменяет системные вызовы к сети, оставляя настоящий tray.main, блокировку, GTK, обработчики и выход. Для настоящего запуска установленной версии тестовых флагов нет. Приложение не поставляет тестовых профилей, механизма имитации, службы автоподключения или собственной копии драйвера.
