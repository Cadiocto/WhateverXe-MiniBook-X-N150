# TL73–74 · Tray 1.4.20 · HOLD

Кандидат 1e126f11cb8990b6d0e6dd8c622d7c4f58f3f6d3. Текущее задание и источник указаны в RUN217-STATE.md. Документы проверки находятся в review/tl74, карта в review/TL01-TL74.tsv. Для повтора с историческими контролями использовать полный ZIP и его REPLAY-RU.md. Без новой сборки драйвера, развёртывания на аппаратуре и публикации релиза.

---

# TL72 · Tray 1.4.19 · INSTALLATION HOLD

Исходники 4668c6b1e037b1d12049a62f5bc1ddb9b2ab65a0. Состояние в RUN217-STATE.md. Сборка и повтор по review/tl72/README.md и review/TL72-REPLAY-RU.md. В едином архиве начинать с 00-START-HERE-RU.md. Таблица переходов в review/TL72-DHCP-RU.md, карта TL01–72 в review/TL01-TL72.tsv. Восстановление установленной TL66 только по штатной транзакции до TL42 после отдельного решения. Исторические указания ниже не являются командой сборки драйвера или установки.

---

# TL70 · Tray 1.4.18 · INSTALLATION HOLD

Исходники из Git cc13df1007f31d425aea7368da446535dcb74d73. Состояние квалификации в корневом RUN217-STATE.md, команды сборки в review/tl70/README.md. Для единого проверенного ZIP после сверки внешнего SHA использовать его REPLAY-RU.md и Rebuild/verify-final.sh. Реестр TL01–70 в review/TL01-TL70.tsv, решения в review/TL70-CONTRACT-RU.md. Точка возврата — TL42. Если установлена TL66, после отдельного решения требуется возврат через её штатную транзакцию. Старые команды ниже приведены для воспроизведения предыдущего этапа.

---

# RUN217

Отправная точка GitHub — коммит 9736c0c4a3353559dce46621dfbc54497444048f. Каталоги ax101-run216 и ax101-tray-143 остаются неизменными. Рабочие файлы выпуска находятся в ax101-run217. Исходная Firmware 77 должна уже стоять на ноутбуке.

Для повторения проверки используйте .github/workflows/ax101-run217.yml из дерева данного выпуска. Предварительно требуется исходный артефакт 46583251326 (offline ZIP с SHA-256 cc0ba42a280050861005e8afd9f564940ff84e2252a21881513c7de4cb77a7b8), комплект R5 с частями Base64, каталог wifi-ax101 и run106-support из того же репозитория. Сначала выполняется ax101-run216/ci/qualify.sh, затем ax101-run217/ci/qualify.sh с прежними аргументами и пятым аргументом ax101-run216. Обе проверки используют реальную Firmware и заголовки c893fd03ad8b8be59f62b9f3a1573835ff5b1b67. Изменения драйвера применяются после базовой генерации через driver/apply.py, проверяются SHA-256 и два повторных прохода. Старый стенд имитирует новый вызов ax217_request тем же способом, что ax216_control. Сам вызов проверяется в tests/scan217.py на производственном коде.

Проверки пользовательской части из корня репозитория можно повторить через bash ax101-run217/tests/regress.sh ax101-run216 и python3 -B ax101-run217/tests/test217.py. Тесты GTK требуют изолированный X11, GTK3 и PyGObject. tests/transaction217.py принимает каталоги RUN215 App, RUN215 Diagnostics, RUN106 offline, RC3 Installer, TL13, RUN217-RC3 Installer, TL14 Installer, RUN217-RC2 Installer именно в таком порядке. Запускать стендовые испытания установщика без прав root. Для сборки ZIP запустите python3 -B ax101-run217/package.py OUT SHA_APP PATH_TO_NATIVE_IWX SHA_DRIVER RUN_ID на чистом дереве после проверки нативной сборки. Точки входа и правила отката описаны в update/UPDATE-RU.md.

Версия драйвера привязана к исходным хешам в driver/source.json и результатам нативной сборки. Приложение имеет отдельную версию 1.4.6. Ни один программный прогон не подтверждает работу радиомодуля на ноутбуке.

## Дополнительные проверки после восстановления

Повторите шаги workflow в чистом дереве конкретного коммита. Обе проверки ci/qualify.sh работают в собственных временных каталогах. Вторая запускает также tests/tx217.py с ASan/UBSan и tests/test_resume.py. Для проверки двоичного расположения полей WLAN и вывода profiles возьмите из того же illumos-gate два файла, путь к usr/src задайте в H.

    python3 -B ax101-run217/tests/wlan_layout.py "$H/lib/libdladm/common/libdlwlan.h"
    python3 -B ax101-run217/tests/tl13-illumos.py ax101-run217/update "$H/cmd/profiles/profiles.c"

Уточнение идентификатора 46583251326 — это номер запуска Actions. В нём нужен артефакт AX101-OpenIndiana-RUN106-46583251326 и вложенный AX101-OpenIndiana-RUN106-OFFLINE.zip. Для повторения GTK в отдельном X11 c PyGObject выполните в ax101-run217 для обеих тем Adwaita и Adwaita:dark с разными каталогами OUT.

    mkdir -p "$OUT"
    for suite in gtk217 gtk-test gtk-tl12 xembed; do /usr/bin/python3 -B tests/$suite.py "$OUT" || exit 1; done
    /usr/bin/python3 -B tests/desktop-test.py

Стенд tests/launch217.py получает каталог с командой, ZIP и одноимённой распакованной папкой рядом. tests/box217.sh требует Linux и bubblewrap с изолированным UID. Оба выполняются обычным пользователем. В OpenIndiana CI дополнительно работает ci/guest_transaction.py с нативным iwx и искусственной родительской транзакцией во временной папке. Полный откат через исходные установщики проверяет tests/transaction217.py отдельно.

## TL14

После генерации C воспроизвести блокировку и проверить весь цикл можно отдельно.

    python3 -B ax101-run217/tests/test_tl14_scan_slot.py "$SRC/src/ports/wifi/iwx/build/if_iwx_illumos.c"
    python3 -B ax101-run217/tests/tl14.py "$SRC"

Первый тест получен от Team Lead без изменений. Второй компилирует функции C драйвера, два обработчика уведомлений и участок публикации команды. События устройства, ожидания, callbacks net80211 и stop на стенде управляются тестом. На Linux включены ASan и UBSan, на OpenIndiana используется системный GCC 14. Тесты командной очереди и формата запроса используют производственные заголовки через tests/umac217.py. Старая проверка RUN106 подтверждает только свой прежний контракт. Реакцию RX на итерацию и final определяет tests/tl14.py. Упаковка требует TL14_LIFECYCLE=PASS в нативном run217-replay.log.

Одна операция владеет UMAC до валидного terminal COMPLETE со своим UID или успешной остановки устройства. ACK и ITERATION не закрывают операцию. Для API 77 с UMAC v15 используются по очереди допустимые индексы 0–3. Это отсекает соседние повторы. Повтор с идентичным UID после полного оборота индексов на проводе неотличим от нового завершения. Протокольная граница — финальное уведомление либо stop. Проверка на реальной AX101 остаётся обязательной после разрешения Team Lead.

## RC2

Контрольная точка установленного TL14 — 5b55fad8f2b2d32cecb30b3398c51d6642333bb1, первая сборка после него — 04ab1f9c9a6459305ca38238169a30f4ebede4e5. Сборочный SHA получать через git log -1 --format=%H -- ax101-run217/ci/BUILD. Номер запуска сверять по head_sha, branch, attempt и job из evidence/run-*.json. Права root на Linux не требуются.

    python3 -B ax101-run217/tests/test_rc2.py
    python3 -B ax101-run217/diagnostics/analysis_test.py
    python3 -B ax101-run217/tests/rc2_radio.py "$GENERATED"
    python3 -B ax101-run217/tests/rc2_negative.py "$GENERATED"
    OUT=/tmp/ax101-gtk bash ax101-run217/review/gui-tests.sh

GENERATED указывает на корень временной копии R5 после driver/apply.py. Оба теста C требуют GCC и ASan/UBSan. Для GUI нужен отдельный Xorg, тесты выполняют синтетические клики. Повторить с GDK_DPI_SCALE=1.25. Папка review содержит сценарии для отдельной офлайн-поставки. Для её восстановления используются проверенные архивы предыдущего ревью без личных материалов, исходники конкретного SHA и оригиналы CI. В каталоге поставки выполнить bash replay.sh. В Git хранить только сценарии и сводки. Первый установщик RC2 не допущен к тестам владельца.

Воспроизведение отрицательных контролей вне поставки выполняется через git archive выбранного базового коммита, без его изменения. См. review/Controls/negative.sh. Патчи RC2.diff и first.diff формируются командой git diff --binary --full-index с указанного выше родителя и первой сборки соответственно до SHA итогового запуска. Обратное применение восстанавливает код с дефектом. Замена только tests/test_rc2.py и запуск подлинных функций показывают различие.

## Повторное ревью TL22 и TL23

    X=ax101-run217
    python3 -B "$X/tests/repro_scan_after_dhcp.py" "$X"
    python3 -B "$X/tests/test_tl22.py"
    python3 -B "$X/tests/tl23_radio.py" "$GENERATED"
    python3 -B "$X/tests/tl23_negative.py" "$GENERATED"
    python3 -B "$X/tests/tx217.py" "$GENERATED"

На 335cd5f исходный repro_scan_after_dhcp.py должен отказать. Для исходного repro_radio_watchdog.py нужны run106-generated-iwx-source.c и run106-generated-iwxvar.h из каталога гостя 50180273429 либо их точные копии после восстановления патча 335cd5f. Исходный тест описывает старый отказ. Положительные критерии на исправленной версии задаёт tl23_radio.py. В поставке bash replay.sh local выполняет весь цикл, включая оба отрицательных контроля на старом коде. Граница теста и решение по каждой ветви описаны в review/ENGINEERING-RU.md.

## RUN217-RC3

Отправная точка TL24–30 — 49cf4bb3d0e2477ac54a67d825f559409a6dcec9. Её архив установщика имеет SHA-256 ac5e76e78594e3460d492101b4d17cf913e6e259d28d768db28228417b7a234f. Для независимого повтора в распакованном проверенном комплекте используйте bash replay.sh. В GitHub каталог review хранит исходные сценарии без копий бинарных артефактов. В комплекте в сценарии подставлены SHA и номер запуска. Дерево кода сверяется через SOURCE-BLOBS.tsv. Сведения о запуске хранит evidence/run-<ID>.json.

Новые тесты отдельно из ax101-run217 (SRC содержит полный патч поверх RUN216, как в ci/qualify.sh)

    python3 -B tests/test_stability.py
    python3 -B tests/rc3_join.py "$SRC"
    python3 -B tests/rc3_mutations.py "$SRC"
    python3 -B review/Controls/tl14-stack.py "$PWD" "$SRC"

При отрицательном контроле приложения переносить только test_stability.py в исходные tests RC2. Имена семи проверок перечислены в review/Controls/negative.sh. Несовместимость отсутствующих API старой версии не засчитывать. Исторические номера тестов выше относятся к своим срезам.

## Повторное ревью TL31

Использовать точный код b27ccf28252da47834a0bb10434ce411d12c20ac и проверенный iwx из 17232536534.zip. Хеши в evidence/tl31-package.json и evidence/run-50302259848.json. Актуальная ветка содержит также записи о готовности и повторной проверке. Из корня репозитория в чистых исходниках приложения выполнить

    python3 -B ax101-run217/tests/profile-check.py ax101-run217
    python3 -B ax101-run217/tests/test_tl31.py
    python3 -B ax101-run217/review/Controls/rc3-long.py ax101-run217 --duplicates
    python3 -B ax101-run217/package.py out b27ccf28252da47834a0bb10434ce411d12c20ac /path/to/iwx 6359f873338ed8f34dec27e2a610e9058fc02c9a 50302259848

Указать путь к проверенному iwx. Оригинальный контроль на 6359f87 должен дать код 1 и evidence/tl31-original.log. Для полной проверки из распакованного TEAMLEAD-HANDOFF запустить bash replay.sh. Варианты local, package и evidence можно выполнить по отдельности. Прежний установщик из Actions сохранён для отрицательного контроля. На ноутбук его не устанавливать.
