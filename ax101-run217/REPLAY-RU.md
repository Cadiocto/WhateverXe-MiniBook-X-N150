# RUN217

Отправная точка GitHub — коммит 9736c0c4a3353559dce46621dfbc54497444048f. Каталоги ax101-run216 и ax101-tray-143 остаются неизменными. Рабочие файлы выпуска находятся в ax101-run217. Исходная Firmware 77 должна уже стоять на ноутбуке.

Для повторения проверки используйте .github/workflows/ax101-run217.yml из дерева данного выпуска. Предварительно требуется исходный артефакт 46583251326 (offline ZIP с SHA-256 cc0ba42a280050861005e8afd9f564940ff84e2252a21881513c7de4cb77a7b8), комплект R5 с частями Base64, каталог wifi-ax101 и run106-support из того же репозитория. Сначала выполняется ax101-run216/ci/qualify.sh, затем ax101-run217/ci/qualify.sh с прежними аргументами и пятым аргументом ax101-run216. Обе проверки используют реальную Firmware и заголовки c893fd03ad8b8be59f62b9f3a1573835ff5b1b67. Изменения драйвера применяются после базовой генерации через driver/apply.py, проверяются SHA-256 и два повторных прохода. Старый стенд имитирует новый вызов ax217_request тем же способом, что ax216_control. Сам вызов проверяется в tests/scan217.py на производственном коде.

Проверки пользовательской части из корня репозитория можно повторить через bash ax101-run217/tests/regress.sh ax101-run216 и python3 -B ax101-run217/tests/test217.py. Тесты GTK требуют изолированный X11, GTK3 и PyGObject. tests/transaction217.py принимает каталоги RUN215 App, RUN215 Diagnostics, RUN106 offline, RC3 Installer, TL13, RUN217 Installer именно в таком порядке. Запускать стендовые испытания установщика без прав root. Для сборки ZIP запустите python3 -B ax101-run217/package.py OUT SHA_APP PATH_TO_NATIVE_IWX SHA_DRIVER RUN_ID на чистом дереве после проверки нативной сборки. Точки входа и правила отката описаны в update/UPDATE-RU.md.

Версия драйвера привязана к исходным хешам в driver/source.json и результатам нативной сборки. Приложение имеет отдельную версию 1.4.4. Ни один программный прогон не подтверждает работу радиомодуля на ноутбуке.

## Дополнительные проверки после восстановления

Повторите шаги workflow в чистом дереве конкретного коммита. Обе проверки ci/qualify.sh работают в собственных временных каталогах. Вторая запускает также tests/tx217.py с ASan/UBSan и tests/test_resume.py. Для проверки двоичного расположения полей WLAN и вывода profiles возьмите из того же illumos-gate два файла, путь к usr/src задайте в H.

    python3 -B ax101-run217/tests/wlan_layout.py "$H/lib/libdladm/common/libdlwlan.h"
    python3 -B ax101-run217/tests/tl13-illumos.py ax101-run217/update "$H/cmd/profiles/profiles.c"

Уточнение идентификатора 46583251326 — это номер запуска Actions. В нём нужен артефакт AX101-OpenIndiana-RUN106-46583251326 и вложенный AX101-OpenIndiana-RUN106-OFFLINE.zip. Для повторения GTK в отдельном X11 c PyGObject выполните в ax101-run217 для обеих тем Adwaita и Adwaita:dark с разными каталогами OUT.

    mkdir -p "$OUT"
    for suite in gtk217 gtk-test gtk-tl12 xembed; do /usr/bin/python3 -B tests/$suite.py "$OUT" || exit 1; done
    /usr/bin/python3 -B tests/desktop-test.py

Стенд tests/launch217.py получает каталог с командой, ZIP и одноимённой распакованной папкой рядом. tests/box217.sh требует Linux и bubblewrap с изолированным UID. Оба выполняются обычным пользователем. В OpenIndiana CI дополнительно работает ci/guest_transaction.py с нативным iwx и искусственной родительской транзакцией во временной папке. Полный откат через исходные установщики проверяет tests/transaction217.py отдельно.
