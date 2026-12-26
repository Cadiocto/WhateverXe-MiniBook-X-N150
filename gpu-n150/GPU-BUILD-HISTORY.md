## GPU-RUN012 · RETRY-21 · 27.12.2026 00:09:47 +05 · одна изолированная сборка

Владелец дал прямой GO на одну нативную сборку A0/A1 в изолированной OpenIndiana с двумя публичными артефактами GitHub Actions. Доступ к Chuwi и запуск на оборудовании исключены. [Запуск 51994898521](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51994898521/job/160761373813) начался по единственному push в agent/oi-intel-n150-gpu, job 160761373813, workflow .github/workflows/oi-intel-n150-gpu-a0-a1.yml, run_attempt 1. Одноразовое разрешение использовано. При восстановлении только наблюдать. Не повторять запрос и не запускать rerun.

Проверенный HEAD c5ae5e22c06a551b9cc24819cc2b01667f86a6ee, последняя версия проверок b5219d38046345fd43d89ea47bf06eea7d48c73d. Запрос [477cbc97338d841771d9aa0455634d36dab746f0](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/477cbc97338d841771d9aa0455634d36dab746f0) добавляет только gpu-n150/ci/requests/run012-a01-retry-21.json с номером attempt 22. Старый request.json, нативные входы TL05 и ограничения сохранены. Экспериментальные деревья TL06–TL08 в сборку не входят.

Первые восемь шагов прошли, включая проверку происхождения запроса, KVM preflight и подготовку обоих деревьев. С 00:13:45 +05 выполняется этап 9 в единственной гостевой среде OpenIndiana 202610-build amd64, задано 4 CPU и 8192 МиБ. Итоговый KVM, результат раздельных A0 и A1 и оба артефакта будут проверены по завершении. Последняя успешная пара — RETRY-19, предыдущий отказ — RETRY-20 (51984179693, A0-independent-gate). P0 открыт. Установка и загрузка драйвера, probe, attach и GPU passthrough не разрешены. Статус можно получить командой `gh run view 51994898521 --repo Cadiocto/WhateverXe-MiniBook-X-N150`.

## GPU-RUN012 · TL08 · 27.12.2026 00:04 +0500 · проверка остановки завершена на стенде, P0 открыт

Ветка agent/oi-intel-n150-gpu. Последний коммит с тестами [b5219d38046345fd43d89ea47bf06eea7d48c73d](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/b5219d38046345fd43d89ea47bf06eea7d48c73d), первая сквозная проверка [25e28e2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/25e28e2266601732a15ac12263328f3c135b0954). База f4d4d0bc4ed726760180ca2ab66e2b1ecc370863. Изменены тесты и описание в gpu-n150/run012/tl08. Деревья драйвера TL07, нативная пара TL05, workflow и запросы при этом не менялись. Проверено восстановление из автономного комплекта без сети. С чистого дерева на Linux вновь пройдены аудит неизменённых архивов RETRY-20, применение и откат дельт, PCI, Gate, Iris, iHD, программные проверки графики, 27 тестов адаптеров и 61 тест инфраструктуры CI.

На каждом из A0 и A1 проверены 17 сценариев частного интерфейса и один без него, всего 36. Порядок и методика в [описании TL08](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/blob/b5219d38046345fd43d89ea47bf06eea7d48c73d/gpu-n150/run012/tl08/README-RU.md). Использован настоящий код LinuxKPI PCI, DMA, Gate и допуска i915n в одном процессе. События IDLE и DRAIN имитирует только стенд. При их отсутствии новый доступ закрыт, привязки сохранены. Для ACTIVE и LIVE i915n_retain сохраняет владельца, IRQ, MMIO и ссылки на запрос и scratch. Это проверенный отказ до остановки GT. Доказательств успешного завершения DMA на устройстве нет.

[RETRY-20](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51984179693/job/160727328673) остаётся последней нативной попыткой. Запрос 5a3c09ccf487c377e24ef48e7b5847ee1285cbf3, workflow oi-intel-n150-gpu-a0-a1.yml, run_attempt 1, результат FAIL на A0-independent-gate, код 1. Все шесть модулей A0 скомпилированы. A1 не начата. Последняя успешная пара — [RETRY-19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984). Хеши, сроки хранения и ссылки на артефакты 17928502267 и 17929110629 приведены в записи TL07 за 26.12.2026 23:48 +05. Проверка исправленного инспектора прошла локально. Активных запусков нет. Запрос RETRY-21 не создан. Для отдельной нативной сборки TL05 требуется новое прямое разрешение владельца.

Далее в отдельной копии проследить выдачу исключительного владения NPE и переход от UNITY при сохранении framebuffer. До появления независимого подтверждения IDLE и DRAIN, отзыва действующих PTE и сверки ABI остаётся HOLD. Команда из корня автономного комплекта — `bash verify.sh "$(mktemp -d)/review"`. Установка, attach, проверка 2D, 3D и VA-API на Chuwi не выполнялись. Gen12, ROTFB, USB, AX101 и тачпад без изменений.

## GPU-RUN012 · TL07 · 26.12.2026 23:48 +0500 · RETRY-20 не прошёл, проверка PCI исправлена

Последний коммит с кодом [c33800db5001cd3ad4ac46aaa68220dba104c72c](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/c33800db5001cd3ad4ac46aaa68220dba104c72c). Ветка agent/oi-intel-n150-gpu. [RETRY-20](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51984179693/job/160727328673) завершился с ошибкой. Шесть модулей A0 собраны, независимая проверка внутри гостя вернула 1. До A1 выполнение не дошло. Последняя успешная нативная пара — [RETRY-19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984). Активных запусков нет. Одноразовый GO для RETRY-20 использован. RETRY-21 только подготовлен, требуется отдельное решение владельца. P0 открыт, запуск на Chuwi остаётся на HOLD.

Запуск 51984179693, job 160727328673, workflow .github/workflows/oi-intel-n150-gpu-a0-a1.yml, push, run_attempt 1. Начало 26.12.2026 22:41:18 +05, завершение 23:34:37 +05. Исходники 14566e58bdc62d8632711f46fe8ac5f9f674f5e7, запрос 5a3c09ccf487c377e24ef48e7b5847ee1285cbf3, attempt 21. Первый отказ в inspect_a0_guest.py на шаге A0-independent-gate. Контрольная строка — `linuxkpi: missing or non-strong import mod_hold_dev_by_devi`. Остальные пять проверок этого этапа прошли. Все 19 последующих замечаний сборщика выходных файлов относятся к отсутствующей A1. Preflight QMP подтвердил KVM. Одна команда гостя с 4 CPU и 8192 МиБ, без проброса GPU. Итоговый шаг проверки бинарника QEMU и парный инспектор workflow пропущены.

Отдельно на неизменённых архивах сверены 1579 исходников A0, 1844 строки SDK c893, 81 значение DDI, 12 раскладок CTF одного drm_core, 536 пар объектных файлов и зависимостей, 6 карт ld, 12 членов DRM-архива и 8 путей Rust. В шести ELF нет неразрешённых сильных импортов. Разрешены 748 из 748 функций карты LinuxKPI, метка 0x4e150005. i915n headless содержит 158 TU, display 292 TU, соответственно 318 и 354 импорта LinuxKPI. В обоих нет attach и объектов ADL-N. Это контроль A0. Нативного сопоставления A0 с A1 нет.

| Архив | Байт | Файлов в манифесте | SHA-256 | Хранение до UTC |
|---|---:|---:|---|---|
| [evidence 17928502267](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51984179693/artifacts/17928502267) | 4527847 | 209 | a4809431fe2d6108d7373d36f2960749fc4b1f5fe61a054e3e5ca5b47bd59c0d | 2027-03-26 |
| [outputs 17929110629](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51984179693/artifacts/17929110629) | 110370423 | 1218 | 44c8b14b10c8b7e806a5e41be770d890bd76961facb55878236083b0ebcb5d23 | 2027-03-26 |

В TL05 проверка возможности отзыва на c893 возвращает отказ до удержания ссылки. Сборка обоих исходников при -O0 сохраняет вызов mod_hold_dev_by_devi, при -O2 устраняет недостижимый вызов. Старый инспектор требует семь импортов. Ошибка повторена на неизменённых lkpi_pci.o и linuxkpi из A0. Исправление be6e374e4436d59a370e70fef455bf72cb86bcc7 выделяет строгий профиль только для двух проверенных манифестов TL05. В нём обязательны все семь поставщиков SDK, шесть фактических импортов и четыре определения PCI в каждом ELF. Лишний hold и частные импорты NPE запрещены. Прежняя проверка остаётся для TL04. Локальный повтор на A0 прошёл, смесь TL04 и TL05 отклонена. Поддержка активной аренды этим не подтверждена.

На Linux с GCC и Rust nightly-2026-04-16 повторены 546 + 560 компиляций C и обе сборки Rust. Для каждого варианта PCI после ошибки FMA неправильные допуски уменьшились с 18 до 0 и с 12 до 0 между проверками. В памяти отклонены 8 несогласованных состояний при входе и 13 перед завершением на каждом варианте. Пройдены 27 тестов адаптеров и 61 тест управления CI. В отдельной группе KVM локально 5/6, создание AF_UNIX запрещено средой. В Actions до запуска гостя прошли 6/6 тех же проверок. Поворот и SSBO проверены на llvmpipe. Физических измерений нет.

Точка входа — gpu-n150/run012/tl07/README-RU.md. Из корня проекта восстановить отдельные исходники командой `python3 -IB gpu-n150/run012/tl07/stage.py "$PAIR" "$GATE" "$DEV"`. Проверка собранной A0 описана в gpu-n150/run012/tl07/audit/README-RU.md. Статус последней попытки доступен через `gh run view 51984179693 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. Следующая нативная проверка относится только к TL05 и исправленному инспектору.

До допуска устройства остаются переход от UNITY к отдельному домену с доказанной эксклюзивностью, выдача аренды при сохранении framebuffer, независимые подтверждения остановки GT, firmware и дисплея и завершения DMA, отзыв существующих PTE и проверка ABI целевого ядра. Пока выдачи lp_grant и nr_grant нет. Первым блокируется путь публикации BAR. Не подменять аппаратные события стендовыми. Сохранены запрет attach для всех ID, Gen12, aliases, ROTFB, USB, AX101 и тачпад. Нативные 2D, 3D и VA-API не подтверждены.

## GPU-RUN012 · TL05 · 26.12.2026 · Кандидат RETRY-20, нативная проверка ожидается

RETRY-19 принят отдельно. RETRY-20 до появления фактического результата имеет статус NOT RUN. Пара на одном non-DEBUG SDK c893, без экспериментального Gate.

- Общее промежуточное дерево 5ea54096a9e56f7e96f7152dda31df0e73fa1faf.
- A0 2d58822c3dd5d1eeb0098988ea56d4e0cf2455c7, 1579 файлов. Отдельная ветвь 0018, затем её точный откат.
- A1 4e5712ab1ef05081b571e06b5b77eb79de073f6f, 1594 файла. Только здесь 0001–0007, inventory, 0014, 0016 и 0019.
- DDI A1 a11e5592f13e2ec7975a7a5e804fefe023836494. A0 сохраняет исходный vendor. Cargo.lock обоих вариантов идентичен соответствующему варианту RETRY-19.

На хосте сверены файлы, режимы, SHA-256 и Git blob. Исправлены устаревшие ожидания порядка патчей, стенд PCI и пропуск проверки старого drm_kms. Выполнены 61 локальная проверка CI без VM и отдельный контроль смешения версий. Числа 158/292 и 165/299 для нового нативного запуска пока только ожидаются.

## GPU-RUN012 · TL04 · 26.12.2026 · RETRY-19 PASS · P0 открыт

Ветка agent/oi-intel-n150-gpu. После базы `904b19899cdbf4bd166b5916a706d626cb3da1b9` опубликован коммит кода `3843fe15cc7544198c26b7e3c0d73719e2c993e2` с точным деревом `f6a2af8c4fa03e785845c1cb08c0142d84e8f9a7`. Отдельный коммит запроса `092dc261ba8c84e33a1a3b4c5104996d3d9d21c5` запустил [RETRY-19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984). Задание 160573794723 завершилось успешно, 16/16 шагов. В запросе attempt 20, GitHub run_attempt 1. Разовый допуск исчерпан. Повтор и REPLAY запрещены.

Одна гостевая OpenIndiana Hipster 2026.10 amd64, illumos-b566148705. KVM подтверждён через QMP, 6/6 проверок, без TCG и проброса GPU. 10:34:55–11:34:30 UTC. Общий non-DEBUG SDK Gate c893fd03ad в private gate/proto/root_i386. Сначала A0 и независимая гостевая проверка A0, затем A1. Проверены оригиналы ZIP и 2749 путей манифестов. Ограниченный срок хранения в Actions.

- [outputs · 17910055154](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984/artifacts/17910055154) · 212047782 байт · SHA-256 `a3d5d0f61ec9e76a5988e0294aab0f1208ac76f3267084b3cc27931096ae9e8d`
- [evidence · 17909167958](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984/artifacts/17909167958) · 8018689 байт · SHA-256 `cba57a567830b8c1bc49755d6c3774e3ffc8184b6a2ec8f5f28233bfbba68997`

Независимо проверены 12 ELF KMOD, 12 карт линкера и обе статики Rust. Из 1086 пар объект и зависимости к i915n относятся 914. A0 headless/display 158/292, без ADL-N. A1 165/299, по 7 объектов и 17 функций ADL-N. В i915n отсутствует lkpi_pci_attach. Для каждого варианта разрешены все 735 объявлений карты LinuxKPI и проверены 311/347 сильных импортов i915n из этого модуля. Метка LinuxKPI 0x4e150004. Подтверждены 81 запись DDI и 12 пар раскладок CTF drm_core. ABI работающего ядра на N150 остаётся непроверенной.

По сравнению с RETRY-18 сохранены SDK, четыре поставщика символов, A0 drm_core и A0 drm_module.a. В drm_helpers и drm_kms отличается только порядок записей RELA при одинаковом составе. В LinuxKPI добавлены 24 экспорта, два импорта из DRM. В обоих i915n вместо ioremap используются lkpi_drmm_ioremap, lkpi_ggtt_ioremap и lkpi_ggtt_iounmap. В A1 изменены drm_core и Rust-архив. A0 использует vendor, A1 использует проверенную отдельную DDI с локальным config и четырьмя удалениями source только в сборочной копии. Проверены семь изменённых исходников Rust A0 и восемь A1.

Блокер P0 — в c893 нет подтверждаемого независимого отзыва DMA для всех requester ID при удерживаемой GGTT scratch и сохранении владельцев при отказе. При ошибке TLB требуется исключить преждевременное освобождение VMA и private BO. Локальная серия рассматривается отдельно, в эту сборку не входит. Установка, загрузка, probe, attach и испытания не проводились. Gen12 guard, запрет attach для всех ID, aliases, ROTFB и восстановление сохранены. Published HOLD. RUN013 закрыт.

## GPU-RUN012 · TL04 · 26.12.2026 · кандидат до отдельного RETRY-19

На базе `904b19899cdbf4bd166b5916a706d626cb3da1b9` принята нативная сборка TL03 [RETRY-18](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044). Восстановление исходных артефактов и проверка 2742 записей, 12 ELF, двух Rust-архивов и 914 объектов i915n успешны. Подтверждена ABI-метка LinuxKPI `0x4e150004`. Первый отказ внешнего инспектора в drm_helpers воспроизведён. Корректная последовательность prologue с `mov %rsp,%rbp` перед call теперь распознаётся с проверкой релокаций. Исправление инспектора локальное. Проверены 18 отрицательных случаев. Гость b566148705, целевой SDK c893, ABI ядра ноутбука остаётся открытым.

Контрольные Git trees экспортов A0 `1a6256723001788964ec245a8fa33259c3a0e371` и A1 `f4221a628bad18849726eb3f01a955f4cb965d18`. DDI A1 `12dd3971c0c38d2902564da5b4cc2c0312486038`. Шаблон `gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-19.json` содержит только PENDING. Для восстановления получить актуальный HEAD ветки `agent/oi-intel-n150-gpu`, проверить git log, четыре журнала, фактическое состояние Actions и pins. Не переотправлять прежние запросы.

Новая пара TL04 проверена только локально. Строгий INPUTS_ONLY, возврат к f65a9df3, 3173 файла, 1106 объектов C и две Rust staticlib на Linux с `--frozen`. Изменения C после первичной компиляции проверены повторной компиляцией затронутой единицы. В этой среде создание AF_UNIX запрещено, локальный QMP-тест завершился EPERM. Неизменённый тест обязателен на runner, на RETRY-18 он прошёл.

Отдельный request отсутствует в данном изменении. Перед новым запуском нужны прямой GO владельца, проверка удалённого родителя, полного tree и отсутствия активных запусков. На RETRY-19 будет допустим только новый `gpu-n150/ci/requests/run012-a01-retry-19.json`, attempt 20, run_attempt 1. REPLAY не менять. Установка, загрузка, probe, attach, GPU passthrough и аппаратура запрещены. Published HOLD. RUN013 запрещён.

## GPU-RUN012 · TL03 · 26.12.2026 14:31 +05 · RETRY-18 завершён

Ветка `agent/oi-intel-n150-gpu`. От `9da6063ea3a0c4751b9ab913ebb4d6794202e122` опубликован [код TL03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/a91864c3498df091b5e528d294f37b82efbd73f5) `a91864c3498df091b5e528d294f37b82efbd73f5`, дерево `6b7f73c5c289a7110400f9d2dc1aba608ad6affd`. Отдельный [запрос](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/7d8633372ff6b278a4a1dc95f85e37c07ef73e3d) `7d8633372ff6b278a4a1dc95f85e37c07ef73e3d` добавил только `gpu-n150/ci/requests/run012-a01-retry-18.json`, attempt 19. [Run 51923223044](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044) · [job 160535191774](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044/job/160535191774) · push · run_attempt 1 · 16/16 success. Время с 13:41:23 до 14:22:23 +05. Единственный GO на CI израсходован.

Нативная сборка и статический инспектор CI прошли для A0 и A1. В одной OpenIndiana Hipster 2026.10 amd64, ядро illumos-b566148705, KVM, 4 vCPU, 8192 МиБ, Gate c893fd03ad в private proto. Для A0 и затем A1 собраны и слинкованы drm_core с Rust, linuxkpi, drm_helpers, drm_kms, i915n headless и display. Инвентари i915n составляют 158/292 и 165/299. В каждом варианте A1 добавлены семь объектов ADL-N. LinuxKPI ABI `0x4e150004U` должен сохраняться во всём комплекте.

В квитанциях GCC 14.3.0-oi-4, Solaris ld 5.11-1.1793, rustc 1.97.0-nightly e8e4541ff и cargo 1.97.0-nightly eb94155a9. Дата toolchain 2026-04-16. Отдельный запрос версии dmake сообщил об отсутствии аргументов. Установлен пакет developer/build/make 0.5.11-2026.0.0.23356, SHA-256 `/usr/bin/dmake` равен `fa7a2174d48d8c06c6ef4674bd6308eb7df5b4a350eb2c8603035f2ea76d66b8`. Предыдущая успешная сборка этого workflow [RETRY-17](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212), последняя неудачная [RETRY-15](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653126549).

Оба оригинальных ZIP скачаны. Сверены размеры и SHA-256 по API запуска. Указанный GitHub срок хранения до 26.03.2027 08:41:23 UTC.

- [evidence 17903694653](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044/artifacts/17903694653) · 7996128 байт · `680cc58afef0beb9c3cc03a0e97d8f675acde1bc00be4ece4d741bc415b7bbbb`
- [outputs 17903484250](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044/artifacts/17903484250) · 211511607 байт · `941cf5d7526cabb3630d04b13aa615749fb70b65cb0cfd87f7e175287aa65423`

Статус PASS относится к CI. При передаче TL отдельно проверить окончание `checks/verify18.py` по исходным ZIP в пустом каталоге, включая ABI потребителей, SDK, dep-info и ELF. Во время чтения локального результата оборвалась связь со средой. Для восстановления проверить `git fetch origin refs/heads/agent/oi-intel-n150-gpu` и `git log -3 --oneline FETCH_HEAD`. Новую сборку не запускать. Установка, загрузка, probe/attach, аппаратная проверка и REPLAY не выполнялись. Target runtime ABI UNVERIFIED, Published HOLD, RUN013 PROHIBITED. Все защиты, ROTFB и резервное восстановление сохранены.

## GPU-RUN012 · TL03 · 26.12.2026 13:16 +05 · подготовка к отдельной сборке

Ветка `agent/oi-intel-n150-gpu`. На базе `9da6063ea3a0c4751b9ab913ebb4d6794202e122` проверен [RETRY-17](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212) для исходного кода `8069851bf12415c2fe21fdbe1b6195ff06b23b70`. Принята нативная сборка и статическая проверка TL02. Результат ограничен предыдущей парой. Запуск RETRY-18 ещё не выполнен. Активного запроса TL03 в этом изменении нет. Установка, загрузка, attach и доступ к GPU закрыты. Published HOLD, RUN013 PROHIBITED.

Повторно проверены SHA обоих артефактов и 2740 внутренних сумм, 12 ELF, 914 объектов i915n, 7 TU и 17 функций ADL-N в каждом A1. Версии SDK и CTF сверены в границах TL02. Последняя успешная сборка RETRY-17 и последний отказ RETRY-15 с идентификаторами приведены ниже.

`gpu-n150/patches/0013-lkpi-pci-dma-irq-abi.patch` применяется последним общим для A0 и A1. `0014-gem-reservation-commit.patch` применяется только к A1 после инвентаря. Сохранять единый комплект LinuxKPI ABI `0x4e150004U`, смешивание с ABI 3 недопустимо. Изменены `gpu-n150/ci`, тест PCI, описание серии и фильтр push в `.github/workflows/oi-intel-n150-gpu-a0-a1.yml`. Старые запросы и REPLAY сохранены.

Хост Linux. Строгий INPUTS_ONLY и полный reverse прошли. A0 `0307958b34f7c01ca257a639857ec86caa6ccba8` и A1 `09eccf6e160e8f6af8c1fd5d3857419c601fdf5b` совпали с индексами локальной разработки TL02 по всем 3173 файлам. После нормализации абсолютного пути исходников совпали SHA-256 всех 546 + 560 объектов GCC. 61 проверка скриптов и 3 Cargo check на Linux успешны, включая отдельный SysMem. Это подготовка входов. Нативная совместимость нового состава не проверена.

## GPU-RUN012 · TL02 · 2026-12-26T12:20:46+05:00 · RETRY-17 завершён

Ветка `agent/oi-intel-n150-gpu`. Код [8069851bf12415c2fe21fdbe1b6195ff06b23b70](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/8069851bf12415c2fe21fdbe1b6195ff06b23b70), дерево `9ad4b9cc6794e0e635296bd07ee838747e8ac3b3`. Следующий коммит [26c5c2a31dda211a051213b788ab37f0d7fe5890](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/26c5c2a31dda211a051213b788ab37f0d7fe5890) добавил только `gpu-n150/ci/requests/run012-a01-retry-17.json` (attempt 18). [Run 51907555212](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212), run_attempt 1, [job 160485069122](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/job/160485069122) **SUCCESS**. Отказов в RETRY-17 нет. Одноразовый GO исчерпан.

Workflow `.github/workflows/oi-intel-n150-gpu-a0-a1.yml`, push, 26.12.2026 11:12:06–11:51:25 +05. QMP подтвердил KVM. Одна VM Hipster 2026.10 amd64 (b566148705), 4 vCPU, 8192 MiB, без passthrough. Один временный non-DEBUG SDK Gate c893fd03ad в private gate/proto/root_i386. GCC 14.3.0-oi-4, Solaris ld, Rust nightly-2026-04-16, locked. DDI map `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. Деревья A0 `1390247b0c8127912305225443f16abed5c9492c`, A1 `44f0cae79e95a90a41344fe1b30bcb4b695d6789`.

В изолированной OpenIndiana A0 → A1 успешно прошли сборку и линковку drm_core с Rust, linuxkpi, drm_helpers, drm_kms и i915n headless/display. A0 дал 158/292 объекта i915n и 0 функций ADL-N, A1 дал 165/299 и по 7 объектов с 17 функциями ADL-N. В 914 объектах и четырёх i915n отсутствует ссылка на lkpi_pci_attach. В обоих linuxkpi есть сильное определение. Проверены 12 ELF, карты линковки, DDI-провайдеры, CTF drm_core и 2740 внутренних SHA-256 двух скачанных ZIP.

Артефакты доступны до 2027-03-26 06:12:07 UTC по сведениям GitHub. Размер в байтах и SHA-256 приведены для исходных ZIP.

- [evidence 17898055565](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/artifacts/17898055565) · 7995193 · `f59f5ce9f36f28659743ceed5eb8a2644f81dadc5a9b3d5ff729c89c4661cbfc`
- [outputs 17897567199](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/artifacts/17897567199) · 211332833 · `f1bd72b42d30a2617a421e9ebe008508d17b5cc18cd8ad963c5fcfe5a4d0a701`

SHA-256 нативных файлов по результатам повторного чтения.

| Пара | Модуль или архив | SHA-256 |
|---|---|---|
| A0 | drm_core | `c5c30163d26c556b265af233fa61395542632c0ba6baa8e69cefa80a327700fc` |
| A0 | linuxkpi | `5b676444d3f18794d6cc920ba64036302acb566f69411125ed7a9444e9c9615d` |
| A0 | drm_helpers | `b4bcd551aba40270170e4b840ee0d4d09b1b3018ee22ed2ada1dc87a9970911b` |
| A0 | drm_kms | `aaf0a5bdc92d694b6345de3300770fdc18834e37b81bb1755c47c751258e2d74` |
| A0 | headless | `07267de985819769f81e6cd977c395bee88e9270af1cc3fe1d571b79e14aac57` |
| A0 | display | `cd6c2a4b96f84f1f9b5ee29d8ed85a2613e71ab5943224a721ed69e2d2877ab7` |
| A0 | drm_module.a | `e1a2d938561f1aa307752437f1a8a7af6e7f79238d5f33ecc6c4198ed0018d82` |
| A1 | drm_core | `df7a5a9bb298b3802c7d65927f211ad519f2c068d09988ac5aa769e4cee98e36` |
| A1 | linuxkpi | `cd2d948dd0cbce3cd2ecfb727af291bd7379583e80626d12cdff85b853cdda8e` |
| A1 | drm_helpers | `4d5504f47619938e57864ccb20e74e70e416b37712584b5d52f9734318114df4` |
| A1 | drm_kms | `117bbd924c0e45de9a82899a7ac4a8797df8e93087cc640bf009ab95f7f8e42e` |
| A1 | headless | `c1cd480d1e1690daaf396c4e5121cc856d30772e877b492c58ce0d48941dfca0` |
| A1 | display | `e907fe556fa32c2e863294296efc0a476790e05c68ff5cc3e57c83999daa63ef` |
| A1 | drm_module.a | `df63703f1fc1242f5a9baf89a62285d70f6d376b37199b02650e57a5e8c0f083` |

Других активных запусков при сверке нет. Предыдущий нативный отказ [RETRY-15](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653126549) на шаге 8 связан с отсутствием /usr/gnu/bin/ln, [RETRY-16](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012) прошёл. В отдельной серии подготовки [№44](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51823159695) отказал на шаге 5 при наложении патча private.d/pci.txt:6 (exit 1), [№45](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51823981691) прошёл. Локальный запрет AF_UNIX не помешал проверке QMP на runner. После потери временного каталога восстановлены копии, повторены скачивание и локальные проверки без запуска Actions. Часть ранних логов настройки локальных стендов утрачена.

P0 открыт. У родительского NPE нет доказанного контракта удержания и отзыва с независимой изоляцией DMA для 8086:46D4. Attach закрыт. Gen12, aliases, ROTFB и консоль сохранены. C/FFI и runtime ABI целевого ядра не подтверждены. На Chuwi драйвер не устанавливался и не загружался, аппаратное ускорение, KMS/DSI и видео не испытывались. C08 BLOCKED, C13 RELRO FAIL, C15 runtime UNVERIFIED. Published HOLD, REPLAY и RUN013 запрещены.

## GPU-RUN012 · TL02 · 2026-12-26T10:56:35+05:00 · приёмка исходников и подготовка RETRY-17

Новый native A0/A1 NOT RUN. Из архивов RETRY-16 (run 51654331012, artifacts 17797773771 и 17798652918) перепроверены 12 исторических ELF. Семь новых импортов объектов lkpi_pci.o GCC Linux соответствуют сильным определениям в прежнем SDK. В четырёх оптимизированных объектах i915_illumos.o прежней ссылки на lkpi_pci_attach нет. Дополнительно сопоставлены 64 объекта затронутых TU и их исторические аналоги. 61 проверка скриптов прошла, 5 из 6 тестов предварительной проверки KVM прошли, обмен QMP локально остановлен EPERM при создании AF_UNIX. На runner оставить все проверки. Один запрос допустим только после GO.

На момент подготовки GitHub 1ccb2f9c, изменений в удалённой ветке и запуска нет. Только OFFLINE. Для публикации и одного нового запроса требуется решение владельца. P0 открыт, установка и переход к B запрещены. Published HOLD, RUN013 PROHIBITED.

## GPU-RUN012 · TL01 · 2026-12-26T10:36:03+05:00 · локально, не опубликовано

Контрольная точка передачи RUN012 TL01. База 1ccb2f9c, последний удалённый код b659cf56, на 2026-12-26 10:34:40 +05:00 активных запусков нет. Старая история №44/45 сохранена. Итоговая общая 0012 SHA-256 3a046e599c1872bc76dc1d19d3c0d3975ac9775e71dbdd74f410a3e5344b6eb9. A0 1390247b0c8127912305225443f16abed5c9492c, A1 44f0cae79e95a90a41344fe1b30bcb4b695d6789. После распаковки восстановлены Git, staged WIP и TL01, повторены обе подготовки, все 3173 файла, тесты функций, Rust, ABI и 996 TU. Сводка в gpu-n150/docs/GPU-RUN012-TL01-RU.md. P0 открыт. Без контракта c893 закрыты все новые attach i915n. Общие PCI записи без гранта запрещены. GEM review отдельно. Сборка OI, runtime и N150 не запускались. Не устанавливать. Из корня ZIP продолжить командами 00-START-RU.md, начиная с bash restore.sh "$dest" на новом пути. После приёмки TL нужен отдельный допуск на изолированный цикл нативной сборки и линковки без установки и passthrough. До него только offline, Published HOLD, RUN013 запрещён.

## GPU-RUN012 · TL01 · 2026-12-26T10:30:52+05:00 · локально, не опубликовано

Независимая сверка CTF выявила, что потребитель ранее принимал 21/21 противоречивых отчётов с перепутанными source, object, depfile, неверными типами, макросом и пропуском -MF. Усилены чтение JSON и сверка обоих argv, включая путь и типы. Теперь 0/21. Повторный запуск без четырёх pins остановлен. Повторены discovery и строгий INPUTS_ONLY на обновлённом stage_pair.py, сравнение 3173 экспортированных файлов, деревья идентичны. Восстановление проверяет зеркала из review и обратимость WIP.

## GPU-RUN012 · TL01 · 2026-12-26T10:28:29+05:00 · локально, не опубликовано

Соединил защищённый scanout и BO в scan_check_bo. Проверяются совпадение домена и поколения, предел PA, исключение обоих BAR и всей stolen, привязка всех 24 страниц к независимому преобразованию в трёх снимках при шести удержаниях. Первый интегральный прогон остановился на первом resolve. Фикстура задала PA для DMA 4096 как для 0. Исправлен расчёт тестового преобразователя. Пройдены 23+27+48+16 сценариев на A1. Снимки синтетические, повторный вход запрещён, scan_drop снимает только удержания копии. Ключи пары DRM не менялись.

## GPU-RUN012 · TL01 · 2026-12-26T10:27:01+05:00 · локально, не опубликовано

После сверки gen8_init_scratch, setup_scratch_page и TGL_CACHELEVEL снято ограничение стенда на пустые соседние записи. На Gen12 scratch допускает запись. Реализована проверка закрытой копии всех семи таблиц и 4/64 КиБ scratch на каждом этапе. 48 дополнительных сценариев ASan/UBSan прошли. Закрытая схема предполагает непрерывные интервалы и нулевое начальное заполнение. Следом связываю наблюдения BO с сохранённой областью scanout.

## GPU-RUN012 · TL01 · 2026-12-26T10:24:53+05:00 · локально, не опубликовано

На A0/A1 сопоставлены 729 фактов UAPI, проверены Rust minor, open/permit/close, 19 основных и по 15 команд i915 для headless/display. Первые 699 строк не включали compat. Добавлена вторая таблица. Заголовки libdrm 2.4.134 и c893 показывают четыре расширенных на 8 байт ioctl синхронизации, возврат исходного хвоста и отказ при усечении проверены отдельно. Семантика новых полей и реальный ioctl открыты. Независимый обратный и прямой git apply TL01 на чистой копии восстановил d82c70b5 и ce14c9f0. Далее повтор всей цепочки из пакета.

## GPU-RUN012 · TL01 · 2026-12-26T10:21:05+05:00 · локально, не опубликовано

После первой распаковки копия tl сохранила устаревшие stat индекса. git update-index --refresh перед git apply устранил отказ, повторены восстановление Git, discovery, strict, все стенды, 996 TU из ZIP. Затем объединены тела LinuxKPI PCI, i915_pci, GT и GEM в одном бинарном стенде с подменой владельца только в тестовом конструкторе. Подтверждены 17 сценариев на режим и дерево. Получены libdrm 2.4.134 с SHA ac5e74d1, перехожу к сверке ABI маршрутизации.

## GPU-RUN012 · TL01 · 2026-12-26T10:16:46+05:00 · локально, не опубликовано

Независимый повтор на обоих экспортах прошёл после завершения интеграции реальных early/late/release. 23 контрольных и 25 новых сценариев GT на режим, проверки финального put и двухпоточный ioctl. Пройдено сравнение C и Rust с facade_layout.illumos.out, 41 размер и 277 смещений. Firmware: на c893 16/16 коротких чтений выглядят успешными, в отдельной дельте 0/16. J02 повторно подтвердил C13 FAIL в двух DDX. Git HEAD 1ccb2f9c, активных запусков нет. Ошибка GitHub API с экранированной веткой устранена прямым путём и сверена ls-remote.

## GPU-RUN012 · TL01 · 2026-12-26T10:15:08+05:00 · локально, не опубликовано

0012 v2 3a046e59, 21 путь. Новый discovery, независимая сверка и строгая пара 1390247b и 44f0cae7 прошли все 3173 файла. Полнофайловая проверка 996 TU без ошибок. Первый общий прогон прерван внутри обновляемого теста GT, в подменах не было тел early_probe, late_release и release. Результат не засчитан. Проверяю также layout C/Rust.

## GPU-RUN012 · TL01 · 2026-12-26T10:13:51+05:00 · локально, не опубликовано

На v1 воспроизведён ложный успех pci_enable_device при 0xffff. Проверены исправления отказа по декодеру, безопасного завершения при смене COMMAND до первой записи и адресной арифметики scatterlist. Второе ревью GT добавило блокировку ioctl через SRCU, разделение shrinker и PM, контроль повторного retire и маскирование IRQ при timeout с подтверждённым владельцем. Новый путь intel_gt_requests.c требует нового discovery.

## GPU-RUN012 · TL01 · 2026-12-26T10:12:21+05:00 · локально, не опубликовано

Подготовлен отдельный пассивный разбор одной страницы BO без команд. Прошли 27 случаев с кодировщиками PDE/PTE из A1. Проверяет четыре уровня, домен, временной предел, инвалидацию снимка при ошибке, адреса, отрицательный контроль, fence/IRQ, сравнение 1024 слов. Успешное сравнение не освобождает память. Узкий профиль пока отвергает scratch-соседей реального PPGTT.

## GPU-RUN012 · TL01 · 2026-12-26T10:11:03+05:00 · локально, не опубликовано

На Linux nightly-2026-04-16 повторены четыре сочетания Rust A1, review/0008 и отдельной CAS-доработки, обычный и инструментированный варианты. После двух гонок вставки исходный учёт оставляет 8192 байт и 4 сегмента, review/0008 возвращает нули. Предельный искусственный reserve переполняет временное значение, CAS это исключает. Обе дельты только review. Проверены 82 перехода Git в обе стороны, 16 ZIP, J01/J02 softpipe и точное media.json. C08 открыт из-за неполноты исходного набора.

## GPU-RUN012 · TL01 · 2026-12-26T10:10:36+05:00 · локально, не опубликовано

На A1 реализованы две отдельные стадии проверки scanout, с явной идентичностью Chuwi, без включения регистраций. 23 сценария host прошли поверх исходников из экспорта. Наблюдавшиеся reg 1/2/3 использованы без фиксированных PA в коде. Модельный кадр 2250 страниц. Подтверждение домена, epoch и обратный порядок 6 удержаний обязательны. Сохранённые свойства не доказывают реального mapping.

## GPU-RUN012 · TL01 · 2026-12-26T10:08:46+05:00 · локально, не опубликовано

После устранения скрытия pfn макросом стенда TL01 принимает десять ошибочных наборов DMA, актуальный код отвергает все десять и отвязывает каждый из восьми ошибочных полных bind. Контракты 33+1+5, Present и медиа 4 пройдены. Далее составной путь NPE → stolen → проверка защищённого scanout.

## GPU-RUN012 · TL01 · 2026-12-26T10:07:39+05:00 · локально, не опубликовано

Перенесены проверки PCI на фактические тела 34 функций и структуру 0012 с pthreads. Исправлены конфликт имени id в макросе и unused dip подмены. Прошли ASan/UBSan, восемь конкурентов, FMA, удержание при ошибке release и повтор отказа без второго devres. Отдельно N02 распакован статически, media.json совпал.

## GPU-RUN012 · TL01 · 2026-12-26T10:05:52+05:00 · локально, не опубликовано

На пробном составе 0012 22ed5a62 строгий INPUTS_ONLY совпал с discovery. Host GCC syntax прошёл 41+158+292 и 41+165+299 единиц компиляции, предупреждения сохранены. Повторно доступны точные N02 и J02, после первой ошибки определения пути восстановлены из MASTER. Проверяю старые ELF без исполнения и модель DDI.

## GPU-RUN012 · TL01 · 2026-12-26T10:05:02+05:00 · локально, не опубликовано

Первая интеграция GT и контрактов на 20 путях 0012. Строгий запуск при пустых pins остановлен. Отдельная пересборка индекса и сравнение всех файлов discovery подтверждают 23 и 42 изменения, возврат к 5b76c9ff, 14 зеркал и 3 негативных контроля. Пробные корни 30844b8e и 79dd3261, начаты строгая локальная сверка и проверка TU.

## GPU-RUN012 · TL01 · 2026-12-26T10:01:53+05:00 · локально, не опубликовано

На контрольной версии вновь подтверждён разрыв сигнатуры intel_pci_set_io_decode, строка 335. Исправлен вызов, возврат ссылки VGA, отказ до writes при неизвестном decode, запрещены изменения MCHBAR. DMA проверяет перенос адреса, полноту cookies, маску и длину при сохранении более строгого порога c893 rootnex. На целых TU host GCC -fsyntax-only без ошибки.

## GPU-RUN012 · TL01 · 2026-12-26T09:57:58+05:00 · локально, не опубликовано

После смены среды временная копия предыдущего сеанса и её локальные checkpoints недоступны. Сохранилась история работы. Новый ZIP идентичен 04e112a3… 277/277 и baseline 258/258. На неизменном 1ccb2f9c и f65a9df3 восстановлены полные checkout, TL01 и дельта журналов. Контроль 12/14 → 2/14 → 0/14 совпал с host.log, ce14c9f0… подтверждено повторно. Восстанавливаем незавершённые изменения, прежние pins и временные результаты не подставляем. В предыдущем сеансе были отказы TLS, stat-кеша Git, LSan, ошибка вызова intel_pci_set_io_decode, учёт GEM 8192 байт и 4 сегмента, неверные cookie, раннее освобождение GT, незавершённая v3. Далее проверка на итоговых байтах.

## GPU-RUN012 · TL01 · 26.12.2026 · 03:00 UTC+05:00 · host, без нативной сборки

- Нового Run ID нет. Текущая ветка 1ccb2f9c, подтверждён прошлый host №45. TL01 не входит в нативный RETRY-16.
- Из корня пакета TL01, `python3 -I -B checks/verify.py`, GNU C11, GCC 14.2, UBSan. Исходный №45 даёт 12 ожидаемых отказов, P0-A два на расширенном наборе, TL01 0 из 14 в каждом из режимов headless/display. Проверены обращения внешнего attach к заглушкам, 183 штатных ID и отсев 46D4. Старая проверка проекта, 6 методов с вложенными 21 сценариями и 97 проверками, проходит. Обратное применение восстановило начальные байты выборки. См. proof/host.log и proof/INDEX-ONLY.json в TL01.
- Строгий INPUTS_ONLY нового состава, сборка активной пары, runtime ABI и GPU не проверены. P0 OPEN.

## GPU-RUN012 snapshot rescan — 26 December 2026 (no new build)

- Current remote documentation HEAD before this entry: `344918629f290d34568e307bdfcf3e35cdeb0990`; last code HEAD: `b659cf561f85ed407162fbe4592a029c61b8e30c`.
- Last host run remains #45 / 51823981691 / attempt 1 / job 160217200419 / SUCCESS / DISCOVERY_ONLY. It applied and reverse-applied 0010→0011, discovered A0/A1 trees and passed the extracted-function host harness. It is not a strict INPUTS_ONLY qualification.
- #44 / 51823159695 remains FAIL: step 5 `git apply --check` for 0011 at `usr/src/uts/common/io/linuxkpi/private.d/pci.txt:6`, exit 1; step 6 skipped; no artifact. #45 fixed patch application but did not erase this record.
- No new build, Actions, replay, VM or hardware test was run during this snapshot task. Native RETRY-16 remains for the older source set only.
- #43 artifact 17840838308 expires 2027-01-24T09:52:33Z; #45 artifact 17863572448 expires 2027-01-24T17:45:30Z; native RETRY-16 evidence/output artifacts 17798652918 and 17797773771 expire 2027-03-24T19:37:52Z. Save before expiry if raw evidence is still required.

---

## GPU-RUN012 · Host source-pair candidate 0011 · 25 декабря 2026

Последние host runs после строгого Run #43:

### Run #43 — SUCCESS / INPUTS_ONLY baseline for 0010
[Run 51766052586](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51766052586) · run #43 · attempt 1 · job 160032142998 · head 2dd089b33b26dc7dfc1f650e458d4f5b0a95ef60.
Strict INPUTS_ONLY; production FMA checked-config 15/15, standalone Bus Master model 19/19, A01 contracts 29/29, CTF flags 5/5 and auxiliary host suites passed. Artifact 17840838308, 154,658 bytes, SHA-256 f3f1e7524bdf56c880ac5fc3a0ca078be4f100fbe9abd9516b401a0b162cee9c, expiry 2027-01-24T09:52:33Z. This accepted run qualifies patch 0010 and the #43 source pair only; it does not qualify 0011.

### Run #44 — FAILURE, retained
[Run 51823159695](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51823159695) · run #44 · attempt 1 · job 160214581665 · head d1f6a847ab034b9a63b8a093061eef8568bb8b2a.
Step 5 Validate YAML, exact native CTF command replay and host-only negative-control shim: git apply --check of 0011-linuxkpi-pci-busmaster-owner-teardown.patch failed at usr/src/uts/common/io/linuxkpi/private.d/pci.txt:6, exit code 1. Step 6 skipped; no artifact. Failure was corrected in the next commit; this historical FAIL is not erased.

### Run #45 — SUCCESS / DISCOVERY_ONLY, not strict
[Run 51823981691](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51823981691) · run #45 · attempt 1 · job 160217200419 · head b659cf561f85ed407162fbe4592a029c61b8e30c.
The patch-order and source replay succeeded; stage DISCOVERY_ONLY. Common overlay execution order before A0: 0008 → 0009 → 0010 → 0011. A0 tree d82c70b5ba53dfaba70f5d5c983448a154b3a554, 1579 paths, manifest SHA-256 6d12b5d31f35332bfad4064905117c5ec7ceea6085182fe94bbda2432d561fe6. A1 tree aa97d4fe63b8226402c1a35d44535b156e5b3ab4, 1594 paths, manifest SHA-256 eec0e0a403ceb19eb11c6ad7cdac1afc5286d9f84291a357100b6c2e54760e26. Reverse proof returned the pinned base tree 5b76c9ffaa7515e765dc6e778c56b5c35d144f21.
CTF flags validation PASS; host GCC smoke is explicitly PASS_NON_NATIVE; native compiler not run. The Bus Master production-function harness reports 6 unittest methods, 21 nested C scenarios and 97 nested assertions, all passing. These are nested counts, not 124 independent tests; test harness uses extracted functions and deterministic host stubs, not a full native LKPI/i915 runtime. Artifact 17863572448, 156,009 bytes, SHA-256 8f04d249a318fc798be4c624ac47ee51c949846c3c5dda0151a1d1a2c640964f, expiry 2027-01-24T17:45:30Z.

### Native history is a separate axis
RETRY-16 native A0/A1 Run 51654331012 / attempt 1 / job 159667841653 remains SUCCESS for an older source input containing common CTF patches 0008/0009, before 0010 and 0011. It is not a native qualification of the candidate. Evidence artifact 17798652918 (7,894,598 bytes, SHA-256 bfbb75e6bf19518ac5f14cd61ad1eeda4f9ec8a60111b899859bbfed608658fc); outputs artifact 17797773771 (210,952,943 bytes, SHA-256 918ecae8019ef6df3c482820d8450af2c7954cb3d14d0a48aad550c6decf6ff0); both expire 2027-03-24T19:37:52Z. Scope is isolated compile/link/static inspection only; runtime ABI UNVERIFIED, load/attach/probe/hardware NOT AUTHORIZED / NOT RUN.

See [ACTIONS reconciliation](docs/GPU-RUN012-ACTIONS-RECONCILIATION-2026-12-26.json) and [full technical review](docs/GPU-RUN012-MASTER-SNAPSHOT-2026-12-26-RU.md).

---

# OI-Intel-N150 · История GitHub Actions

## GPU-RUN012 · OpenIndiana amd64 в изолированной VM

Ветка agent/oi-intel-n150-gpu. [Идентификаторы и шаги](evidence/run012/actions.json). В архиве сохранены оригиналы и журналы jobs. Время истечения по UTC. Зелёный статус задания относится к выполнению протокола. Результаты компонентов приведены отдельно.

### R12-J02 · SUCCESS

[Run 50594757269](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50594757269) · [job 156116211818](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50594757269/job/156116211818) · attempt 1 · source a8405bffd32b9dc6795789de669037b898dff148.

12/12 шагов. Два независимых MATE-сеанса на собственном Xorg прошли. Present 16/16. GL_FRONT дал 20/20 корректных немедленных чтений и 20/20 синхронизированных чтений. Закрытие обоих клиентов прошло без BadShmSeg; повторная привязка GLX, события XI2 и CORE, отпускание кнопки второго источника ввода подтверждены. Renderer остаётся softpipe, DRI3=0; это не подтверждает Iris, Glamor или аппаратное исполнение на 46D4.

- [Evidence 17354691728](https://github.com/Cadiocto/WhateverXe-MiniBook-X-150/actions/runs/50594757269/artifacts/17354691728) · 937,967 bytes · SHA-256 4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce · 145 внутренних сумм · до 2027-03-20T07:08:19Z.
- [Outputs 17354477559](https://github.com/Cadiocto/WhateverXe-MiniBook-X-150/actions/runs/50594757269/artifacts/17354477559) · 2,290 bytes · SHA-256 54bbd23d289eb2c246d3c8150532e1f6750564bdcfd59b52694cd128cabf96c2 · 2 внутренних сумм · до 2027-03-20T07:08:19Z.

65 путей библиотек сверены с N02 inventory. Все 131 обязательных импортов двух DDX разрешены по таблицам поставщиков VM (kbd 33/33, mouse 98/98). Оба модуля не имеют PT_GNU_RELRO; обычная линковка и -z now проходят без сегмента, -z now,-z relro завершается ошибкой — RELRO остаётся FAIL. Аппаратное оборудование и Chuwi не проверялись.

### R12-K01 · FAILURE

R12-K01 failure · 134add808f5dcbdfc2da13647ae9d1ae43f850e2 · [run 50551245819](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50551245819) · [job 155980622320](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50551245819/job/155980622320) · attempt 1 · 8 Seal evidence and retain original status · [17334389832](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50551245819/artifacts/17334389832) sha256:36e16b5236385fdccf8deede01046cf50483c33189dccad73ebb66e463d16eee до 2027-03-19T23:02:14Z (547 сумм)

Шаг 8, rc=1. Из 101 TU собрана 101, 219 объявлений. В proto.sha256 одна запись штатного proto/.gitignore, objects.sha256 пуст. Итогового архива outputs нет.

### R12-J01 · PASS

[Run 50548824258](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258) · [job 155973023614](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258/job/155973023614) · attempt 1 · 4a76024ad8edf85d83374a07414df6e7b6147aec

12/12 шагов. Сохранены два MATE PASS и Present 16/16. Оба исходных контроля GL_FRONT дали 20/20 неверных чтений. Исправление дало 20/20 немедленных, 20/20 с синхронизацией и два полных растра в каждом сеансе, но оба закрытия FAIL 1, MIT-SHM BadShmSeg X_ShmDetach после нового put. DDX в Xorg 82944/82944 в порядке, XI2 FAIL 2 при отпускании правой кнопки второго источника. Эти результаты требуют отдельных исправлений. В архиве J01 два пользовательских DDX и лицензии, общее описание manifest не учитывало их, исправлено для последующих заданий.

- [Outputs 17334678434](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258/artifacts/17334678434) · 2108 байт · SHA-256 80546274a1f7f21ff4154c375b1a7d4095b99266f313c511cae141b6818e2c84 · 2 сумм · до 2027-03-19T22:37:10Z
- [Evidence 17334464441](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258/artifacts/17334464441) · 934632 байт · SHA-256 0ab8bca0873a52097be2df416c78d010f1124c9adb82aa5496e7b5fa166c5f48 · 142 сумм · до 2027-03-19T22:37:10Z

### R12-D01 · PASS

[Run 50547571566](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566) · [job 155969121015](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566/job/155969121015) · attempt 1 · 6be575364c3bfe0ebfbc09a9d66d45ef2a0f3d69

12/12 шагов. Восстановлен отсутствующий VM-профиль без Mesa и iHD. UID 60001, два запуска MATE с новым Xorg. Present 16 кадров. Динамически загружены все четыре модуля в обоих процессах, mouse и kbd XInput 24.4. Системный GI FAIL, частный 3.54.3 PASS. На малом объекте системный ld отвергает relro, один now не создаёт сегмент. Отдельно локальная сборка оригинальных функций с патчем дала lost 10 → 0, gets 11 → 1, puts 0 → 1. LSan на стенде несовместим с ptrace, ASan/UBSan включены.

- [Evidence 17333813318](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566/artifacts/17333813318) · 782928 байт · SHA-256 88a07a120a75b26cae15ac8c177ff89610fa996ac40d008ab107543556a9aa21 · 105 сумм · до 2027-03-19T22:24:41Z
- [Outputs 17333394030](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566/artifacts/17333394030) · 1750 байт · SHA-256 100854fd6ec7ebc1e162abbe4b511c6ca14ebd7322ac205b9f918c8181089ebd · 2 сумм · до 2027-03-19T22:24:41Z

## GPU-RUN011 · Изолированные проверки OpenIndiana amd64

Ветка agent/oi-intel-n150-gpu. Единственная попытка каждого запроса зафиксирована по имени и манифесту артефакта. [Идентификаторы, шаги и адреса](evidence/run011/actions.json). В архиве для TL сохранены оригиналы, включая журналы jobs. Время истечения указано по UTC. Доступность проверена при получении. Каждый FAIL остаётся в истории.

### R11-P11 · PASS

[Run 50541692448](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50541692448) · [job 155950770958](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50541692448/job/155950770958) · attempt 1 · c16cf654762be65d93d7e4732825b8ae1c28883a

12/12 шагов. Два независимых MATE на Xvfb PASS. Согласованы 7 XML, нет ошибок меню, один владелец панели, выход без остаточных процессов. XEmbed из C и частного PyGObject 3.54.3 PASS. Штатный gi в VM FAIL. N02 и физическая система не изменены.

- [Outputs 17331308141](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50541692448/artifacts/17331308141) · 1412 байт · SHA-256 976c4d1429697555463a28bb6e825c471577afd3a415e55fcce1f3afbfe6d0ab · 2 внутренних сумм · до 2027-03-19T21:25:45Z
- [Evidence 17330754440](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50541692448/artifacts/17330754440) · 656730 байт · SHA-256 bfb7d1ae72bcaa87dc26621caf7c13d1dfdd8c7ac86dc52947a1c5ec1c4e8c95 · 81 внутренних сумм · до 2027-03-19T21:25:45Z

### R11-P10 · PASS

[Run 50540440442](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50540440442) · [job 155946844246](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50540440442/job/155946844246) · attempt 1 · 36b40a2c3abd48d040e87b763358e41685c98d42

12/12 шагов. 81 и 2 суммы. Приватная Caja собрана, middle_click устранён, SVG загружен. Обе сессии BLOCKED. XML с командами снимков IPS не совпали с набором действий исходной Caja. В клиенте GI getcwd вернул EACCES в приватном дереве.

- [Outputs 17331590295](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50540440442/artifacts/17331590295) · 1427 байт · SHA-256 9d396b27f5e04decd1025c1372904c7fc216b63671ed224bb41df2e732c58527 · 2 внутренних сумм · до 2027-03-19T21:13:26Z
- [Evidence 17330663019](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50540440442/artifacts/17330663019) · 657619 байт · SHA-256 1c16017b5b57b494b3ba6bdab645f22d5de2a8cd455819af15c1a2a8867afea0 · 81 внутренних сумм · до 2027-03-19T21:13:26Z

### R11-P09 · PASS

[Run 50538877956](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50538877956) · [job 155941926125](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50538877956/job/155941926125) · attempt 1 · ea92c9ca14842517116ef79d2da2ff9916cfa05d

12/12 шагов. Marco завершился, Caja снялась с регистрации до выхода, оба раза без принудительной очистки. У сборки частной Caja не найден -lnotify. Стандартная Caja сохранила middle_click, оба MATE BLOCKED.

- [Outputs 17331160056](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50538877956/artifacts/17331160056) · 1406 байт · SHA-256 89f62afa1e358181e5734cf39becc64099726bc7bc5497f7199e678152333274 · 2 внутренних сумм · до 2027-03-19T20:58:06Z
- [Evidence 17330716458](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50538877956/artifacts/17330716458) · 673741 байт · SHA-256 2100c6e4d6ea5572cd7fcad6ca8a285906b503ba60ed8038b5a0fa8ed147a9b2 · 87 внутренних сумм · до 2027-03-19T20:58:06Z

### R11-P08 · PASS

[Run 50537711013](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50537711013) · [job 155938251462](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50537711013/job/155938251462) · attempt 1 · 73bcbaba394599a1c493e1007d54f2eb7cf6dca9

12/12 шагов. Все 11 пинов получены, проверены 155 файлов на Python 3.9.25. Два запуска Xvfb прошли оконные и XEmbed проверки. Оба MATE BLOCKED. Ошибка middle_click в Caja, не завершился Marco, неполный gi.

- [Evidence 17330117669](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50537711013/artifacts/17330117669) · 550937 байт · SHA-256 4a3f1676d68b49f554c29afbdb1d65d30e3273470df4c27db2ddb30bc79583f2 · 71 внутренних сумм · до 2027-03-19T20:46:00Z
- [Outputs 17329423817](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50537711013/artifacts/17329423817) · 1422 байт · SHA-256 9df750ccfdc5d37f832f72f50340a15df6ddbb698fed44bb291fe37d8c316a08 · 2 внутренних сумм · до 2027-03-19T20:46:00Z

### R11-P07 · FAIL

[Run 50535532843](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535532843) · [job 155931473782](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535532843/job/155931473782) · attempt 1 · e251bed0e4f15c0e7d389d4f3d7a6a38e605fabb

Отказ на шагах 4, 8. PREPARE. Сервер и XKB недоступны на всех исходных адресах. Остальные девять архивов проверены. Переработка загрузок и отчётности в 402bc535.

- [Evidence 17328408353](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535532843/artifacts/17328408353) · 9795 байт · SHA-256 2f4a81e52fc007e71cbe5bd97fbffccc367fa0a7670ce8479823d4ca2391b4e7 · 11 внутренних сумм · до 2027-03-19T20:24:19Z

### R11-P06 · FAIL

[Run 50535007885](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885) · [job 155929804105](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885/job/155929804105) · attempt 1 · 19de3a92accdfaffb52dcd0e367ad293a016913a

Отказ на шагах 5, 7, 8. VM. 155 файлов получены, Python 3.9 не имеет hashlib.file_digest. В 5213ead добавлена потоковая проверка SHA-256.

- [Evidence 17328347851](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885/artifacts/17328347851) · 442196 байт · SHA-256 7095a42e15babe06fc9c248d64fb2daae4db0714d6b855cc747d4e8c5dc3cc54 · 41 внутренних сумм · до 2027-03-19T20:19:11Z

### R11-P05 · FAIL

[Run 50534683518](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518) · [job 155928780162](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518/job/155928780162) · attempt 1 · 0d18ba03df8e65fce9b22570ee5ad43c626ceeaa

Отказ на шагах 4, 8. PREPARE. На чистом runner отсутствует родитель inputs/components. Исправлено в 881f436.

- [Evidence 17328362211](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518/artifacts/17328362211) · 7530 байт · SHA-256 e4625b2fb7670a7535eee818345c5d0c028017cce75a7757cd97e430bb757599 · 9 внутренних сумм · до 2027-03-19T20:15:58Z

### R11-P04 · FAIL

[Run 50534047973](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973) · [job 155926809982](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973/job/155926809982) · attempt 1 · 9a1696bd217754e24445772e95b99c6ad6cfb5a4

Отказ на шагах 4, 8. PREPARE. Xorg недоступен при общей загрузке. Выделен профиль Xvfb с двумя деревьями и 11 архивами.

- [Evidence 17328506404](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973/artifacts/17328506404) · 8713 байт · SHA-256 7990f4fa1d6a8fa69ca0cb41497bbd9a9cd26290af03d586b9ec1ff60d7817c6 · 10 внутренних сумм · до 2027-03-19T20:09:54Z

### R11-N02 · PASS

[Run 50527483578](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578) · [job 155906274022](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/job/155906274022) · attempt 1 · 3941b4a806ce533dfb8306d52200fbbef5acbe27

12/12 шагов. Два сеанса Xorg, основная проверка Present и явно синхронизированного GLX. Немедленное чтение FAIL, MATE BLOCKED. Единственный профиль Chuwi для ревью, установка запрещена.

- [Outputs 17328195734](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/artifacts/17328195734) · 137032585 байт · SHA-256 db1ac42a15f11d1dcb644b66ced6d1ce1a487cad757df78e228c5305b2cacb3c · 4 внутренних сумм · до 2027-03-19T19:05:08Z
- [Evidence 17327089589](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/artifacts/17327089589) · 1237096 байт · SHA-256 5419461e1cde8ee5e40f70ca8c5f6a754c36eaf21e05bdd4284a28c26b780904 · 166 внутренних сумм · до 2027-03-19T19:05:08Z

### R11-P03 · PASS

[Run 50526004176](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176) · [job 155901674848](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/job/155901674848) · attempt 1 · f2aaa181bd7dc61fa5c225b7cd6082afc19879a4

12/12 шагов. Сопоставление поставщиков CTF, проверка GEM и VUID на C. Аппаратурой не проверялось.

- [Evidence 17325196271](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/artifacts/17325196271) · 1124869 байт · SHA-256 ecb461415c22f6fad95a7f64736d190aa5fb149737c656f0e37dc2a53edb81f1 · 35 внутренних сумм · до 2027-03-19T18:50:37Z
- [Outputs 17324822301](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/artifacts/17324822301) · 1239 байт · SHA-256 3a97688e4a75f26f6d61545e8691a91c0ce2e8ba130a74c3cd5e6a2035c5bff5 · 2 внутренних сумм · до 2027-03-19T18:50:37Z

### R11-N01 · FAIL

[Run 50520566842](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842) · [job 155884797703](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842/job/155884797703) · attempt 1 · 4d1da5050cc39ae8f250f402773af3469a792b42

Отказ на шагах 7, 8. Отказ сеанса при первом сравнении scissor и отсутствие sys/hid.h. Промежуточный набор сохранён только для разбора.

- [Evidence 17325165658](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842/artifacts/17325165658) · 138175971 байт · SHA-256 7c8b6b77927fd2679f6250b2a149371b2cfee9f9145c86cae4898c381bd5c307 · 142 внутренних сумм · до 2027-03-19T17:59:20Z

### R11-P02 · PASS

[Run 50519405587](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587) · [job 155881150739](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/job/155881150739) · attempt 1 · 39b07572a59d8e4fc4269ed917a8d93bf8882a78

12/12 шагов. Выделены версии 23344 и 23356. Не хватает libtdb.so.1 и libdconf.so.1 в первом профиле рабочего стола.

- [Evidence 17322870203](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/artifacts/17322870203) · 2635144 байт · SHA-256 2269280677552aa4d326e8ab010176465e2c4ea337bafe3d05502e6e9a620ad4 · 70 внутренних сумм · до 2027-03-19T17:47:44Z
- [Outputs 17321759596](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/artifacts/17321759596) · 918 байт · SHA-256 47e3f51b19bb32a1d68ba68a53d5a1a58739a0bff6af7fff9d649621dab50692 · 2 внутренних сумм · до 2027-03-19T17:47:44Z

### R11-P01 · PASS

[Run 50518759131](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131) · [job 155879131143](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/job/155879131143) · attempt 1 · ba7171156143e33a2571e66c007b83f7f38adfd7

12/12 шагов. Инвентаризация издателей IPS и источников ввода.

- [Evidence 17322675095](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/artifacts/17322675095) · 1164246 байт · SHA-256 76005aec728059ab1a8644b019a445c5e3315a794ed9c33369713614bca19f74 · 46 внутренних сумм · до 2027-03-19T17:41:26Z
- [Outputs 17322097949](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/artifacts/17322097949) · 802 байт · SHA-256 617bc059b5e3bbbce054969fef2603c236e5cd343096044c229e1cfc33ad6684 · 2 внутренних сумм · до 2027-03-19T17:41:26Z

## GPU-RUN010 · Проверка профилей ядра и частного сервера

### R10-X03 · PASS

[R10-X03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832) run 50496595832 attempt 1 [job 155810574785](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832/job/155810574785) · a346bc9f420ed2911c6734275716d9424892d4e9 · PASS. 12/12 шагов. 27/27 стадий, 123/123 hosted, ASan, UBSan и LSan для lfp9.c. Два запуска частного Xorg 21.1.25 с UID 60001, dummy, void, одним ModulePath и одним вызовом xkbcomp на сеанс. Обе карты совпали со всеми 13 120 байтами эталона US/RU. События XTEST, Shift, Caps Lock, Alt+Shift, GLX 1.4, softpipe OpenGL 3.3, RGB и XGetImage пройдены, оба клиента и сервера закрыты с rc=0. R9-B02 закрыт в стенде. DRI3 отсутствует, MATE BLOCKED. На GPU ничего не исполнялось.

[17315421139](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832/artifacts/17315421139) 616417 байт, sha256:5752c9d84851917ea1808bc7567e17aacd7f92cb45489a9cdebef36b9c9c674d, 110 внутренних сумм, до 2027-03-19T14:04:47Z · [17314873473](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832/artifacts/17314873473) 10307 байт, sha256:d8eb328c720b736b279283278b8913a90922502eb0590ea0e4571f0f461a2382, 2 внутренних сумм, до 2027-03-19T14:04:47Z

### R10-X02 · FAIL

[R10-X02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50491909188) run 50491909188 attempt 1 [job 155796164325](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50491909188/job/155796164325) · b818decff1a409990be8cd3b36a10677a8664cdb · FAIL. 27/27 стадий, 113/113 hosted, lfp9.c с ASan, UBSan и detect_leaks=1. В Mesa нет предупреждений компилятора, отдельно остаётся сообщение конфигуратора Lua. Первый клиент UID 60001 получил XKB 1.0, GLX, Present, Composite, RANDR и XTEST, DRI3 отсутствует. Сигнал 11 не повторился. Загрузочная карта 13120 байт совпала с эталоном. XkbGetKeyboard вызвал вторую компиляцию. Строгий cmp отверг разницу с байта 33, клиент rc=1, сервер завершён штатно. Инспекция FAIL restart, второй пуск отсутствует.

[17312727606](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50491909188/artifacts/17312727606) 586202 байт, sha256:2bfce154d9c0b65d827c0eed43c873a058aaea8f88cba8d4026745ab91ab2b9c, 98 внутренних сумм, до 2027-03-19T13:15:46Z

### R10-X01 · FAIL

[R10-X01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50484943995) run 50484943995 attempt 1 [job 155774834230](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50484943995/job/155774834230) · 90ad682293316b179347260b029f7be9f2379c28 · FAIL. OpenIndiana и hosted PASS, 27/27 стадий, 84 теста. Проверка и итоговый статус FAIL. Xorg запущен с UID 60001, GLX DRISWRAST и XKB. При первом подключении SIGSEGV в EstablishNewConnections+0x140. Клиент завершился с кодом 1 до теста событий. Независимая ошибка инспектора при преобразовании X01 в целое в ninja_review.py. Сеанс и перезапуск не пройдены.

[17310637274](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50484943995/artifacts/17310637274) 501954 байт, sha256:c6d515be74cf111dde2a95b3d645df2cd8df72d0b44f7677b6a550f9bb1c1b94, 96 внутренних сумм, до 2027-03-19T12:02:49Z

### R10-K02 · PASS

[R10-K02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50477305481) run 50477305481 attempt 1 [job 155751484526](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50477305481/job/155751484526) · 62979af4781ef7416d59694345f3d2d27968e8ae · PASS. 12 шагов Actions, 43 этапа с rc=0. Заголовки до VM и при инспекции совпали. По 59 строк и 118 релокаций на каждый из двух статических профилей. Вызова реального драйвера нет.

[17305922164](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50477305481/artifacts/17305922164) 8215693 байт, sha256:cd3d78c1e28e93c18b1a0bfea2d2d5993e6e170f35f9bdff66e9e8ace4af8500, 374 внутренних сумм, до 2027-03-19T10:39:19Z · [17305662858](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50477305481/artifacts/17305662858) 3249 байт, sha256:373157ee99bc9701615ff1037bab8438b357bd35706c7d4b7fc4501fd0b64f8a, 7 внутренних сумм, до 2027-03-19T10:39:19Z

### R10-K01 · FAIL

[R10-K01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50473607839) run 50473607839 attempt 1 [job 155740019456](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50473607839/job/155740019456) FAIL на ab9aaffb840be88dc456cc3561b7ba9c4ccd6189. Шаги с отказом · 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. VM и hosted PASS. Статическая инспекция FAIL TABLE_CHECK. Ubuntu не нашла linux/bits.h при обработке drm_mode.h.

Артефакты · [17304980603](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50473607839/artifacts/17304980603) sha256:3929c5f27465f7006605e5b1d16485788de3f72f35a140fc0d7549caa354074d до 2027-03-19T09:59:25Z. Загрузки сверены по размеру, CRC, SHA-256, ссылке на ревизию и внутренним суммам. 43/43 строк этапов rc=0, 372/372 внутренних сумм. Ошибка до чтения команд. Текст отказа сохранён в evidence/run010/K01-inspection.log.

## GPU-RUN009 · UNIFIED

[Все статусы и артефакты](evidence/run009/actions.json). Предыдущие сборки не перезапускались. Сведения о пакетах, журналах, ELF и доступных частях проверок сохраняет [ведомость](run009/ledger9.py).

### R9-U01 · FAIL

[R9-U01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50395637669) run 50395637669 attempt 1 [job 155484774601](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50395637669/job/155484774601) FAIL на 21a574667f04a34cd86b5167e4a6526dd7d5a678. Шаги с отказом · 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. 26/27. На relocate утилита GNU elfedit не понимает опцию -e illumos, rc=1. Перенос и загрузка не выполнены.

Артефакты · [17275080143](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50395637669/artifacts/17275080143) sha256:d70c3db8fbee5e60115806962a840e296d58f32b9dba8cc3fe4c3d61483f0473 до 2027-03-18T21:50:15Z. Загрузки сверены по размеру, CRC, SHA-256, ссылке на ревизию и внутренним суммам. Общий линк завершён. Встроенный ld 5.11-1.1793 отверг -z relro. Сохранены исходный отказ и контрольная проба без этой опции.

### R9-U02 · FAIL

[R9-U02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50404989949) run 50404989949 attempt 1 [job 155516754140](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50404989949/job/155516754140) FAIL на 63b23833d33341a229aef6a84af9c18721b57b37. Шаги с отказом · 5 Build in disposable OpenIndiana amd64 guest / 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. Инфраструктура. В 22:51 UTC последняя запись anyvm при получении вспомогательного файла запуска, затем тайм-аут 290 минут. Контрольные суммы VM и launcher совпадают с U01. Нативных этапов нет.

Артефакты · [17289936423](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50404989949/artifacts/17289936423) sha256:2ad653ab2d1df0231320b57d08759a0d567c51fe957a275dbb11b238b9d1bfb0 до 2027-03-18T22:49:54Z. Загрузки сверены по размеру, CRC, SHA-256, ссылке на ревизию и внутренним суммам. 47/47 проверок хоста, отказ инспектора MISSING_TRIALS подтверждён.

### R9-U03 · FAIL

[R9-U03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50439502257) run 50439502257 attempt 1 [job 155632101234](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50439502257/job/155632101234) FAIL на 99395ff2c9d39ddb070b3b8b269330b88a089a3f. Шаги с отказом · 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. 26/27. relocate остановлена на binding replay. В обоих процессах после открытия 14 объектов и поиска 18 символов произошёл SIGABRT в glsl_type_singleton_decref, glsl_types.c:496. Нативный редактор отработал для 25 ELF.

Артефакты · [17291701811](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50439502257/artifacts/17291701811) sha256:9ce270b14a9cf9888b98602b3faa2c2ecba0b58b27cc71a2b640660cdca527c4 до 2027-03-19T03:46:32Z. Загрузки сверены по размеру, CRC, SHA-256, ссылке на ревизию и внутренним суммам. 51/51 проверок хоста. Пакеты до и после совпали. IPS MATCH в госте. Установлен поставщик drmIoctl через LD_DEBUG, но полный цикл загрузки и выгрузки не прошёл.

### R9-U04 · FAIL

[R9-U04](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50444441623) run 50444441623 attempt 1 [job 155648113586](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50444441623/job/155648113586) FAIL на b520e0ec09073364f1cce1cd98dca1924dcf3d61. Шаги с отказом · 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. 26/27. Оба xkbcomp завершились успешно, но SHA-256 map9.xkm и moved9.xkm различаются. Оригиналы XKM в артефакт не входили.

Артефакты · [17294048280](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50444441623/artifacts/17294048280) sha256:d6fa16385f2403f39e6dcfe13b40f895917406be4186acefca6a5689305affa8 до 2027-03-19T04:39:13Z. Загрузки сверены по размеру, CRC, SHA-256, ссылке на ревизию и внутренним суммам. Хост 59/59. Проверены 25 ELF, в двух порядках 14 открытий, 18 символов и 14 закрытий. 310/310 адресов GL и три привязки iHD к частному libdrm прошли. Сверены IPS и исправление R9-B03.

### R9-U05 · PASS

[R9-U05](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366) run 50465589366 attempt 1 [job 155714901577](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366/job/155714901577) PASS на e740edd1233ffdeab5e572fed3eb1be244d6bc2b. 27/27 в VM. Единая сборка, линковка, перенос, загрузка и завершение на стенде прошли. Снимки 990 строк IPS до и после побайтно совпали.

Артефакты · [17302311923](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366/artifacts/17302311923) sha256:7515f2f225f7535237c0e1c16b03b436f3c30ca7e8c37a36c395020be6b2ff94 до 2027-03-19T08:30:52Z. [17301609803](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366/artifacts/17301609803) sha256:431a1f2bd9ded482259726b9f24b76c93133a73b5e7050850eb579cec9c8facf до 2027-03-19T08:30:52Z. Загрузки сверены по размеру, CRC, SHA-256, ссылке на ревизию и внутренним суммам. Хост 66/66. После переноса 25 ELF, два порядка открытия и закрытия 14 библиотек с 18 символами, 310 адресов GL и три привязки iHD проверены. XKM 8/8 по 2208 байт, обе исходные карты в артефакте. Независимый XkmReadFile подтвердил полное совпадение декодированных записей.

## GPU-RUN008 · Прикладной стек без KMOD

Жизненный цикл проверок сохранён в [индексе](evidence/run008/actions.json) и [матрице](docs/RUN008-STACK.md). На каждой ревизии запрошен один запуск, attempt 1. Каждый SHA запроса отделён от кода и записей о ходе разработки. Имена, размеры, ссылки, контрольные суммы и сроки хранения указаны в индексе. Полные исходные журналы находятся в составе ZIP. Последний успешный запуск до серии S — R7-F03, успешная сборка модулей до неё — R7-R01. Это исторические данные.

### R8-S01 · FAIL подготовки

[Run 50333997181](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50333997181) · [job 155268818132](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50333997181/job/155268818132). Запрос 711aece6018e24ac050b6a2989561310dacf1244, код 909443692acd44b63a16c4182e7b32e2197ea10d. [Четыре тайм-аута curl 28](evidence/run008/R8-S01-errors.log) при загрузке libdrm. Гостевой шаг пропущен. Артефакт 17243997931, 9 контрольных сумм. В 5dec1868cecda3ddce9beb19da6e98ac91bc1c98 добавлены источники с обязательной проверкой исходного SHA-256. Неверный хеш прерывает подготовку.

### R8-S02 · FAIL компонентов

[Run 50334724503](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50334724503) · [job 155271420025](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50334724503/job/155271420025). Запрос 27246004b38b7835f6a734f3206df3a920847c5b, код 5dec1868cecda3ddce9beb19da6e98ac91bc1c98. Исходный сервер libdrm ответил. Нативный шаг и контроль хоста завершились, четыре записи ведомости имеют код 0. [18 из 23](evidence/run008/R8-S02-trials.json) проверок успешны, libxkbfile, xkbcomp, Xorg, Mesa и media завершились отказами. Инспектор вернул 1, seal сохранил FAIL. Артефакт 17245034333, 55 контрольных сумм. Исправления 6c5cfb4be73d229aff942bf60547e5dee8134be0 проверены локально перед S03.

### R8-S03 · FAIL двух компонентов, нативная Mesa PASS

[Run 50340139070](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50340139070) · [job 155290204344](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50340139070/job/155290204344). Запрос 0abaebbe2b6b2078ba6675dd1007ed5249b4b6b6, код 6c5cfb4be73d229aff942bf60547e5dee8134be0. Входные архивы проходят проверку по прежним хешам. Завершены все три цепочки. [21 из 23](evidence/run008/R8-S03-trials.json), FAIL на инспекции Xorg и iHD. Пройдены [1580 шагов Ninja Mesa](evidence/run008/R8-S03-mesa.json), ELFs проверены статически, все решения по патчам прослежены. Артефакт 17246864530, 56 контрольных сумм. Исправления B и C на ee8b5105a6d723c64c7ae3dd357f5aace72dd3f2.

### R8-S04 · Отдельный профиль B/C

[Run 50345446740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50345446740) · [job 155308692203](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50345446740/job/155308692203). Запрос b049af0dbb224444d1164aaf5f7139e697f3b556, код ee8b5105a6d723c64c7ae3dd357f5aace72dd3f2. Повтор только B и C без пересборки Mesa. [18 из 19](evidence/run008/R8-S04-trials.json). Xorg, modesetting и Glamor собраны. Остановка INSPECT на iHD. Артефакт 17250981755, 52 контрольные суммы. Исправление C на 9dcd8aa5a7b2fd17d539b2f5a3597b890cd1cbb6.

### R8-S05 · Адресная квалификация C

[Run 50350638097](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50350638097) · [job 155326683666](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50350638097/job/155326683666). Запрос 74f7a730c8c1ec9de52e6c026c3bc51a544abdf8, код 9dcd8aa5a7b2fd17d539b2f5a3597b890cd1cbb6. Без Mesa и Xorg. [8 из 9](evidence/run008/R8-S05-trials.json). R8-C04 · Ninja не принимает абсолютное имя объекта, rc=1. INSPECT FAIL. Артефакт 17250458288, 41 сумма. Исправление 50af70d1a51633102b787d56dede3215b896c69a.

### R8-S06 · Успешная совместная сборка A+B

[Run 50352416630](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50352416630) · [job 155332887424](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50352416630/job/155332887424). Запрос d95fee0c2bb2e9e9d664daeab2b7445d5c9c1e7b, сценарий b513583abef803589dfacdc67260d4465edb6153. [19 из 19](evidence/run008/R8-S06-trials.json). Проверены 47 сумм evidence 17253576949 и 2 суммы outputs 17254450639, оба внешних SHA-256, соответствие r8-review.json. [R8-B02](evidence/run008/R8-S06-desktop.json) устранён в профиле сборки. Исполнение NOT TESTED.

### R8-S07 · 7 из 9, FAIL UAPI и media

[Run 50358992075](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50358992075) · [job 155355771909](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50358992075/job/155355771909). Запрос 23721d7fa3fd6b3ed5102740e6b02696d56b42e1, профиль C. [Пробы](evidence/run008/R8-S07-trials.json) и [диагностика](evidence/run008/R8-S07-errors.log). На двух этапах rc=1. R8-C04 исправлен в 50af70d1a51633102b787d56dede3215b896c69a, сопоставлены 20/20 целей, успешно скомпилированы 18. R8-C05 · GCC требует скобки в двух раскрытиях GETPARAM. R8-C06 · Два объекта mos_bufmgr.c не видят определения SET_PAT в gfx-drm. Артефакт 17255586988 проверен, 42 суммы. Полная компиляция iHD не начиналась. На S01–S06 дополнительно сверены семь метаданных архивов и шесть заданий через Actions.

### R8-S08 · 8 из 9, FAIL media

[Run 50361087984](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50361087984) · [job 155363055636](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50361087984/job/155363055636). Запрос 8abae99f8ec2ead142b636093c5ab936b48acea5 на коде 81512cefe61472273166ccc0403b91589cdfc38d. [Все 20 адресных объектов PASS](evidence/run008/R8-S08-media.json). GETPARAM в объекте 0x80106446 и 0xc0106446. SET_PAT проверен статически. Совпадает отпечаток заголовка. Девять ошибок компиляции объектов на следующих 1527 шагах. Линковка не началась. [Первичные сообщения](evidence/run008/R8-S08-errors.log). Ninja rc=1, INSPECT FAIL. Артефакт 17257966231, 44 суммы.

### R8-S09 · 8 из 9, FAIL линковки

[Run 50367022061](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50367022061) · [job 155383708389](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50367022061/job/155383708389). Запрос a695d2a5c1ce945abb63c2a453c82059f9131447, исходники 1717c46d1f2b50db49b3f1340c06f636acc6f3d5. [Сверены](evidence/run008/R8-S09-media.json) 29/29 адресных входов, 1547/1547 заданий компиляции и отдельный C-объект. Контрольная библиотека bdf-link.so имеет зависимость libdrm.so.2. R8-C07–C10 устранены на уровне компиляции. [R8-C11](evidence/run008/R8-S09-errors.log) · линковщик не разрешил 17 символов CodechalDecodeVc1 и CodechalDecodeVc1G12, ошибка media, rc=1, INSPECT FAIL. Отдельно предупреждение о двойном -z defs. Артефакт 17261001479, 44 суммы. Ведомость успеха не создавалась.

### R8-S10 · Успешная сборка C

[Run 50373607450](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50373607450) · [job 155406642341](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50373607450/job/155406642341). Запрос dcfc864c980e97526da1818d95fe4140b67201d0, исходники ec06fdce0b48b6f2791372cb2c49e3fef3d6d29a. [Все 9 проб](evidence/run008/R8-S10-trials.json) пройдены. [Сверка iHD](evidence/run008/R8-S10-media.json) подтвердила 29 адресных входов, 1543 задания компиляции и динамическую библиотеку iHD_drv_video.so с __vaDriverInit_1_22. Ровно четыре объекта VC-1 отсутствуют относительно S09. R8-C11 закрыт в этом профиле. Evidence 17261099871 и outputs 17263200915, оба SHA-256 и все 43+2 внутренние суммы совпали. Ведомости идентичны. Восемь прежних отказов зафиксированы, повторных попыток одного Run ID нет. Результат ограничен сборкой. Драйвер не загружался, ABI не подтверждён.

## GPU-RUN007 · Раздельные серии

### R7-R01 · PASS 42/42, 190 Rust, отдельные FAIL компонентов

[Run 50310419739](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50310419739) / 1 · [job 155187008673](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50310419739/job/155187008673) · запрос 4032c24b5e754de259997806d14fbd3488e177f6, код bcd4e0dade2eb3cdbce1a56fee5d687c1673bd63. OpenIndiana Hipster 2026.10 amd64. Одна VM. В [индексе](evidence/run007/actions.json) сохранены метаданные, срок доступности, ссылки и SHA-256 архивов 17234776599 и 17235300326. Они проверены после скачивания, 378 + 7 записей. [Сравнение с R5](evidence/run007/R7-R01.json) охватывает исходные ELF, SDK, relocations, CTF и hosted. Дополнительно к 40 этапам R6-R02 выполнены batch-lifetime и components. [Отдельно](docs/RUN007-STACK.md) сохранены отказы GmmLib, iHD, Mesa и Xorg.

### R7-F02 · FAIL до исполнения проб

[Run 50314852176](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50314852176) / 1 · [job 155202162562](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50314852176/job/155202162562) · запрос 330a1f8a54429b3835009c4ca2cbd562bec82c57, код 1226ec891f6ba8886a5576d000f37180446ee079. 15 записей SHA-256 в артефакте 17234693681. [Фрагмент журнала](evidence/run007/R7-F02-runner.log) фиксирует таймаут старта и отказ KVM при автоматическом повторе. Причина первого таймаута не установлена. Подготовка входов и три hosted-теста правки прошли. Гостевой журнал и components.json не получены. Инспекция и финальный контроль закономерно вернули FAIL. Состояние восьми нативных проб этой попытки — NOT TESTED. Разрешения хоста не менялись.

### R7-F03 · PASS 4/4 в профиле F, отдельные FAIL 3/8

[Run 50317118203](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50317118203) / 1 · [job 155209986042](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50317118203/job/155209986042) · запрос fda46dd952284d3e5f56b6807f908a1dc29fb848, код dca75cea6ac77cb7526ceb085086f6a2c90e9e1a. 12 внешних шагов, 4 внутренних проверки. Гость OpenIndiana Hipster 2026.10 amd64, illumos-b566148705-dirty. Артефакты 17236870250 и 17234998575 содержат 34 и 2 проверенные записи. Сроки и SHA-256 в [индексе](evidence/run007/actions.json). Восемь проб выполнены после сбоя старта F02. Временная установка инструментов и библиотек в частный префикс, [список пакетов совпал](evidence/run007/stack-check.json).

Собраны libdrm core, Ninja, libva DRM, GmmLib с изменениями SunOS и libva X11/GLX. [Отказы iHD, Mesa и Xorg](docs/RUN007-STACK.md) сохранены. Обязательные этапы профиля F — проверка установленных инструментов, пользовательская сборка, неизменность пакетов и три hosted-теста правки. Отдельно проверены все журналы и зависимости, ELF GmmLib обязателен. KMOD и Rust не пересобирались. Новая сверка macOS-профиля и коррекция стенда Python выполнялись вне нативных сборок.

## GPU-RUN006

Ветка agent/oi-intel-n150-gpu, workflow oi-intel-n150-gpu.yml. Все внешние шаги, коды внутренних этапов, попытки, адреса и сроки хранения доступны в [индексе R6](evidence/run006/actions.json). В артефактах только журналы и ведомости. Версия Guest — OpenIndiana Hipster 2026.10 amd64, illumos-b566148705. Целевое ядро Chuwi остаётся отдельной задачей.

### R6-R01 · PASS 39/39, отдельный FAIL штатного клиента libdrm

[Run 50287340480](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50287340480) / 1 · [job 155108483265](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50287340480/job/155108483265) · [запрос eef6c79dcd756949d3f41005b7d8429d92b1b722](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/eef6c79dcd756949d3f41005b7d8429d92b1b722), проверяемый код 2fb268e88768359b37871064fc7b53c591c01f05.

12/12 шагов Actions, 39 кодов 0, 190 Rust, гостевая сборка и сбор ведомостей завершены с кодом 0. [Сверка R6-R01](evidence/run006/R6-R01.json) подтверждает сохранение 6 контрольных и обеих экспериментальных сборок. Гостевой шаг stack-inventory отвечает за наличие результатов 16 проб. Внутри 9 успешных линковок, отказ при включении xf86drm.h и 6 отсутствующих совпадений по pkg-config. [Причина и границы](docs/RUN006-DESKTOP.md).

| Артефакт | Внутренних сумм | SHA-256 исходного ZIP | Хранение до UTC |
|---|---:|---|---|
| [Evidence 17222829955](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50287340480/artifacts/17222829955) | 368 | `7b7d8e2363e53eed8f37044d694b226c547c69d9b66e77815d0420ade7b9de54` | 2027-03-18T11:37:43Z |
| [Outputs 17224056974](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50287340480/artifacts/17224056974) | 7 | `d635b73020c9cf744d3a681948498caceb65efa76d6a33b241f9a7a8b10c2c44` | 2027-03-18T11:37:43Z |

### R6-R02 · PASS 40/40 и три изолированных клиента

[Run 50291659171](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50291659171) / 1 · [job 155123050490](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50291659171/job/155123050490) · [запрос 89a0cbeb9205d717f6f5ebef48088cf538bd6792](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/89a0cbeb9205d717f6f5ebef48088cf538bd6792), проверяемый код 75b54d3caec81bca4721e3b4abfbcbdd3b5a40c7.

После линковки клиентских программ проверены символы и записи NEEDED. Штатный stack.json одинаков в двух запусках, отказ штатного libdrm сохранён. [Ведомость R6-R02](evidence/run006/R6-R02.json) содержит дополнительные clients, пять контрольных сумм заголовков и признак executed=false. Предыдущие условия сохранены. 12/12 шагов Actions, 40 кодов 0, 190 Rust. Сравнение C11 и Python даёт те же 20 797 переходов в VM и hosted.

| Артефакт | Внутренних сумм | SHA-256 исходного ZIP | Хранение до UTC |
|---|---:|---|---|
| [Evidence 17226332201](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50291659171/artifacts/17226332201) | 369 | `e494fd89f15bf64aa65110093c5eed4a0c5d6f0c918c3d4ab45af8432806e671` | 2027-03-18T12:05:37Z |
| [Outputs 17226072718](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50291659171/artifacts/17226072718) | 7 | `6a58d5b382c9dd3fe077ef3334c3774cdba23489889a79f3dd69016aeaee6262` | 2027-03-18T12:05:37Z |

## GPU-RUN005

[Индекс R5](evidence/run005/actions.json) содержит коды внутренних этапов и внешние шаги GitHub Actions, адреса, идентификаторы и SHA-256 артефактов. Ветка agent/oi-intel-n150-gpu, workflow oi-intel-n150-gpu.yml. Состав выхода ограничен описями и журналами.

### R5-R01 · FAIL

[Run 50275677701](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50275677701) · попытка 1 · [job 155068854155](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50275677701/job/155068854155). Запрос `8c17e13295255ea7e3a317301652c9a35177b587`, код `f1acae9039ae667bd4a96bdf13ad1985c1918eb8`. [Evidence 17219000028](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50275677701/artifacts/17219000028) · 300 файлов по ведомости · SHA-256 `42a9a2940ed5da7010e437acb45dff86bca0928c56f3f015881938211ce63ec5` · до 2027-03-18T10:24:50Z. Outputs отсутствует.

На шаге 5 isolated-link вернул 1. В 32 внутренних записях один ненулевой код. Контрольный i915_illumos.o совпал, при повторной линковке headless итоговый SHA изменился. [Разбор аргументов](evidence/run005/R5-R01-diagnosis.json) показал два изменённых пути при одинаковых флагах и порядке объектов. Локальный символ ELF №1 FILE хранит значение ld -o. До сборки экспериментального варианта программа не дошла. На шагах 7 и 8 отсутствовали входы для проверки и положительного заключения. Полный комплект из шести исходных модулей совпал с R4-R03. Этап hosted завершился успешно, включая 190 исходных тестов Rust и проверки C с санитайзерами.

### R5-R02 · PASS в изолированной среде

[Run 50278544129](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50278544129) · попытка 1 · [job 155078616274](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50278544129/job/155078616274). Запрос `6c341cd5f433f25efffeefdf2de3dee0220c4b32`, исправление `ea8bd304f7d38696b726be91f3fed717dce4b527`.

В одноразовом каталоге сборки оригинальный файл перемещается на время линковки и возвращается в finally с проверкой SHA. Контроль и вариант имеют одинаковый выходной путь. Отдельная проверка меняет только имя результата при тех же объектах. Сохранены контроль байтового тождества, запрет изменения proto кандидатом и требование отдельного статического анализа. Проверены три сценария восстановления синтетических файлов.

Все 12 шагов GitHub и 33 внутренних этапа завершились успешно. Гостевой процесс и collect вернули 0. В Ubuntu прошли 190 тестов исходных пакетов Rust, ASan, UBSan и проверка с detect_leaks=1. Три прогона отдельного кандидата Published по 2 теста успешны. Сравнение STT_FILE при замене только ld -o воспроизвело отличие. При прежнем пути 2/2 контрольных ELF совпали побайтово. [Проверенные результаты](evidence/run005/R5-R02.json) и [сверка релокаций](evidence/run005/R5-R02-relocations.json).

| Артефакт | Записей в ведомости | SHA-256 оригинального ZIP | Срок хранения UTC |
|---|---|---|---|
| [Evidence 17219831141](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50278544129/artifacts/17219831141) | 367 | `75688e771a25f78a6e6dc51a158748fa362da3018b5b08fa5186a5fb1527f7d8` | 2027-03-18T10:42:43Z |
| [Outputs 17219636562](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50278544129/artifacts/17219636562) | 7 | `e92059046a930440dc7ac7e6ab06a7cb6cc304ab87c471bbde5bca4f89b4ea06` | 2027-03-18T10:42:43Z |

В Evidence есть отдельные ведомости isolated для обеих копий. Outputs содержит шесть исходных описаний ELF и манифест. В состав артефактов не входят исполняемые модули.

## GPU-RUN004

[Журнал, сборочные коммиты и контрольные суммы](docs/RUN004-BUILDS.md) · [Машиночитаемый индекс](evidence/run004/actions.json). Попытка 1 для каждого запроса.

| Этап | Run | Job | Состояние | Результат |
|---|---|---|---|---|
| R4-R01 | [50237934130](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130) | [154943285121](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130/job/154943285121) | failure | Гость прошёл. Тайм-аут hosted. Код Cargo отсутствует |
| R4-R02 | [50242039770](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770) | [154956693305](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770/job/154956693305) | success | Весь набор Rust и отдельный эксперимент прошли |
| N4-R01 | [50244297657](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657) | [154964114658](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657/job/154964114658) | success | Чистый non-DEBUG SDK. Шесть ELF совпали с A1-R02 |
| R4-R03 | [50250384606](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606) | [154984062715](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606/job/154984062715) | success | Итоговый контроль A0-R06, заполнение CTF и версия unix |

## GPU-RUN003

Сборочный SHA включает запрос `gpu-n150/ci/request.json`. Следующий коммит состояния фиксирует запуск. Ссылки job открывают журналы. Все попытки ниже запускались отдельными push в `agent/oi-intel-n150-gpu`.

| Этап | Run / попытка | Job | Сборочный SHA | Итог Actions | Последняя точка гостя |
|---|---|---|---|---|---|
| A0-R01 | [50140159640](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640) / 1 | [154610176474](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640/job/154610176474) | [aabe5c53bd47c50dc26ccdb680bc83698c8f882a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/aabe5c53bd47c50dc26ccdb680bc83698c8f882a) | failure | transfer / 127 |
| A0-R02 | [50142077816](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816) / 1 | [154616797644](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816/job/154616797644) | [2a41734ffda09ed209d9eb2cd2f12c3e87cd1c0f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/2a41734ffda09ed209d9eb2cd2f12c3e87cd1c0f) | failure | toolchain / 137 |
| A0-R03 | [50143111866](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866) / 1 | [154620452877](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866/job/154620452877) | [fe57703d3898004023272e168c8538e5843472ec](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/fe57703d3898004023272e168c8538e5843472ec) | failure | uapi-rust / 1 |
| A0-R04 | [50145664414](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50145664414) / 1 | [154629493061](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50145664414/job/154629493061) | [9b6fd7377cf15bebae0447c1e0c1aeefb65dccae](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/9b6fd7377cf15bebae0447c1e0c1aeefb65dccae) | failure | supplemental-failure / 101 |
| A0-R05 | [50148979518](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518) / 1 | [154641188867](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518/job/154641188867) | [b1548eba6d6a73429d0624998b1932d05f4ba277](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/b1548eba6d6a73429d0624998b1932d05f4ba277) | failure | supplemental-failure / 1 |
| A0-R06 | [50152252293](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293) / 1 | [154652742548](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/job/154652742548) | [6e13bd1ec90ed519a1c07f8d665d3c61ad48b36f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/6e13bd1ec90ed519a1c07f8d665d3c61ad48b36f) | success | complete / 0 |
| A1-R01 | [50155249865](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865) / 1 | [154663295344](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865/job/154663295344) | [c8b5652d8ff75b3f3d3df54147259d2593bcf43a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/c8b5652d8ff75b3f3d3df54147259d2593bcf43a) | success | complete / 0 |
| A1-R02 | [50164333482](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482) / 1 | [154695384043](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/job/154695384043) | [be8b145e97255fb7edfcc0d756421c1050608196](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/be8b145e97255fb7edfcc0d756421c1050608196) | success | complete / 0 |

## Команды и фактические коды возврата

Значение 4 для pkg install в OpenIndiana означает отсутствие изменений. Отсутствие команды в списке не считается прохождением.

- **A0-R01** — install-tools=0, refresh=0. Сбор данных MISSING. Проверки на хосте failure.

- **A0-R02** — installed-tools=0. Сбор данных 0. Проверки на хосте failure.

- **A0-R03** — check=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=1. Сбор данных 0. Проверки на хосте failure.

- **A0-R04** — check=0, ddi-abi=1, facade-rust=0, hosted-drm=101, hosted-virtio=101, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

- **A0-R05** — check=0, ddi-abi=1, facade-rust=0, hosted-drm=0, hosted-virtio=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

- **A0-R06** — check=0, ddi-abi=0, facade-rust=0, hosted-drm=0, hosted-virtio=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

- **A1-R01** — check=0, ddi-abi=0, facade-rust=0, facade-sdk=0, facade-sdk-rust=0, gate-bootstrap=0, gate-setup=0, gate-uts=0, hosted-drm=0, hosted-virtio=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

- **A1-R02** — check=0, ddi-abi=0, facade-rust=0, facade-sdk=0, facade-sdk-rust=0, gate-bootstrap=0, gate-setup=0, gate-uts=0, hosted-drm=0, hosted-virtio=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

Команды восстановления — в [GPU-STATE.md](../GPU-STATE.md). См. также [разбор ошибок](docs/BUILD_FAILURES_AND_FIXES.md) и [хеши результатов](docs/BUILD_ARTIFACTS_MANIFEST.md).

## R11-P01 · RUN011 · success

[R11-P01 · 50518759131 · job 155879131143](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/job/155879131143) · attempt 1 · ba7171156143e33a2571e66c007b83f7f38adfd7. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17322675095](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/artifacts/17322675095) · sha256:76005aec728059ab1a8644b019a445c5e3315a794ed9c33369713614bca19f74 · 46 сумм · 2027-03-19T17:41:26Z
- [17322097949](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/artifacts/17322097949) · sha256:617bc059b5e3bbbce054969fef2603c236e5cd343096044c229e1cfc33ad6684 · 2 сумм · 2027-03-19T17:41:26Z

## R11-P02 · RUN011 · success

[R11-P02 · 50519405587 · job 155881150739](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/job/155881150739) · attempt 1 · 39b07572a59d8e4fc4269ed917a8d93bf8882a78. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17322870203](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/artifacts/17322870203) · sha256:2269280677552aa4d326e8ab010176465e2c4ea337bafe3d05502e6e9a620ad4 · 70 сумм · 2027-03-19T17:47:44Z
- [17321759596](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/artifacts/17321759596) · sha256:47e3f51b19bb32a1d68ba68a53d5a1a58739a0bff6af7fff9d649621dab50692 · 2 сумм · 2027-03-19T17:47:44Z

## R11-N01 · RUN011 · failure

[R11-N01 · 50520566842 · job 155884797703](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842/job/155884797703) · attempt 1 · 4d1da5050cc39ae8f250f402773af3469a792b42. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17325165658](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842/artifacts/17325165658) · sha256:7c8b6b77927fd2679f6250b2a149371b2cfee9f9145c86cae4898c381bd5c307 · 142 сумм · 2027-03-19T17:59:20Z

## R11-P03 · RUN011 · success

[R11-P03 · 50526004176 · job 155901674848](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/job/155901674848) · attempt 1 · f2aaa181bd7dc61fa5c225b7cd6082afc19879a4. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17325196271](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/artifacts/17325196271) · sha256:ecb461415c22f6fad95a7f64736d190aa5fb149737c656f0e37dc2a53edb81f1 · 35 сумм · 2027-03-19T18:50:37Z
- [17324822301](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/artifacts/17324822301) · sha256:3a97688e4a75f26f6d61545e8691a91c0ce2e8ba130a74c3cd5e6a2035c5bff5 · 2 сумм · 2027-03-19T18:50:37Z

## R11-N02 · RUN011 · success

[R11-N02 · 50527483578 · job 155906274022](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/job/155906274022) · attempt 1 · 3941b4a806ce533dfb8306d52200fbbef5acbe27. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17328195734](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/artifacts/17328195734) · sha256:db1ac42a15f11d1dcb644b66ced6d1ce1a487cad757df78e228c5305b2cacb3c · 4 сумм · 2027-03-19T19:05:08Z
- [17327089589](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/artifacts/17327089589) · sha256:5419461e1cde8ee5e40f70ca8c5f6a754c36eaf21e05bdd4284a28c26b780904 · 166 сумм · 2027-03-19T19:05:08Z

## R11-P04 · RUN011 · failure

[R11-P04 · 50534047973 · job 155926809982](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973/job/155926809982) · attempt 1 · 9a1696bd217754e24445772e95b99c6ad6cfb5a4. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17328506404](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973/artifacts/17328506404) · sha256:7990f4fa1d6a8fa69ca0cb41497bbd9a9cd26290af03d586b9ec1ff60d7817c6 · 10 сумм · 2027-03-19T20:09:54Z

## R11-P05 · RUN011 · failure

[R11-P05 · 50534683518 · job 155928780162](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518/job/155928780162) · attempt 1 · 0d18ba03df8e65fce9b22570ee5ad43c626ceeaa. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17328362211](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518/artifacts/17328362211) · sha256:e4625b2fb7670a7535eee818345c5d0c028017cce75a7757cd97e430bb757599 · 9 сумм · 2027-03-19T20:15:58Z

## R11-P06 · RUN011 · failure

[R11-P06 · 50535007885 · job 155929804105](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885/job/155929804105) · attempt 1 · 19de3a92accdfaffb52dcd0e367ad293a016913a. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17328347851](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885/artifacts/17328347851) · sha256:7095a42e15babe06fc9c248d64fb2daae4db0714d6b855cc747d4e8c5dc3cc54 · 41 сумм · 2027-03-19T20:19:11Z

## R12-K02 · RUN012 · success

R12-K02 success · 8777fcc210f03aeb3ed15469bc691db8b717960c · [run 50587984869](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869) · [job 156095401458](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869/job/156095401458) · attempt 1 · 12/12. [17350637484](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869/artifacts/17350637484) sha256:3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c до 2027-03-20T05:50:47Z (549 сумм). [17350144008](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869/artifacts/17350144008) sha256:7ade0ee1c9d5b48c87fce0b38a4e34cdfe98eb74d3187dacfc69975e409ab157 до 2027-03-20T05:50:47Z (2 сумм).


## R12-REPLAY · RUN012 continuation · 21.12.2026

### Attempt 1 — infrastructure failure before guest boot
- Run 50674426561 · job 156365616133 · attempt 1 · request/source 2b30babdd315c80a928c1c8cc9dbcc603333adf7.
- Host preflight SUCCESS. RUN011 source-only snapshot recovered from exact accepted commit/tree a40a4ea9d5807eb0521639d48c67463cc0d875b2 / d75e05beb88b828e806740dee1b4a3fdd888075b.
- Baseline TAR: 448 files, 2,641,920 bytes, SHA-256 b89488643dcd3b1939d039dd656963fdf182ed3bda8fda00f8023928f2004a95.
- Host contract suites: 10 Actions tests + 7 replay-request tests = 17/17 PASS.
- VM failure: nested Azure runner reported KVM False; QEMU refused KVM kernel-module access (Permission denied). OpenIndiana guest did not boot; 374/103 suites NOT RUN.
- Evidence artifact 17384809840, 10,226 bytes, SHA-256 f1ddbc35d118ec5362669383ad0571fd9cc9c982e27c8aedd63d5960acf5d758, ZIP CRC PASS, 16/16 inner hashes PASS.
- Optional K02/J02 artifact downloads in runner returned HTTP 401 and were recorded BLOCKED, no substitution.

### Attempt 2 — TCG fallback, in progress at last update
- Run 50679625274 · job 156381993836 · attempt 1 · source/request 7cf6e114fc0032e1cf1cb8bf0935e6baf519f685.
- Host preflight SUCCESS: pinned AnyVM v0.7.5 has --tcg and --boot-timeout-sec; forced TCG + 1800 seconds, node --check; all Python compile checks; bash -n guest/hosted; 10 Actions + 7 request + 4 TCG override tests = 21/21.
- KVM requirement and local action /dev/kvm access/chmod bypass are conditional only for R12-REPLAY. Other workflow stages retain KVM requirement.
- Guest VM step still in_progress at last check. No regression/TL result yet. No GPU component build, KMOD, driver load or hardware pass-through.


## R12-REPLAY · attempt 2 · failure with test-harness causes
Run 50679625274 · job 156381993836 · attempt 1 · source/request SHA 7cf6e114fc0032e1cf1cb8bf0935e6baf519f685.
- OpenIndiana Hipster 2026.10 amd64 guest booted successfully under TCG. Host preflight 21/21; exact RUN011 source snapshot 448 files, 2,641,920 bytes, SHA-256 b89488643dcd3b1939d039dd656963fdf182ed3bda8fda00f8023928f2004a95.
- run011 75/75 PASS; run012 26/26 PASS; test_actions12 10/10 PASS; replay_request 7/7 PASS; historical TL003/004 PASS.
- TL005/006 baseline: 103 cases, 18 +17 preserved deviations. Fixed replay: 54+49, 0 deviations twice; identical log SHA-256 130099c3ceddf45465b9b2d55f34e41d536ef158f859bdcfc5d40941c4bb7f4.
- legacy-299 failed only after run004 51/51 and run005 25/25 had passed. ci/ suite: two assembler errors (test_ci.py uses Sun as --64, not GNU gas) and 14 failed assertions due hashlib.file_digest not available in OpenIndiana Python 3.9. Remaining run006–run010 suites were not reached. This is an identified existing test-harness portability defect; 299 remains FAIL until replayed green.
- Attempt2 evidence artifact 17388486673, 55,922 bytes, SHA-256 643c65b9d2253b7a1ded92450c6fc951e394cd82ba72df8e9cea1cf7523a0eb5; CRC PASS; internal 35/35.


## R12-REPLAY attempt 2 · portability correction published
Implementation correction commit f186055ac3de0dc220ae15a7b515b2187003ef58:
- gpu-n150/ci/test_ci.py: both assembler probes use /usr/gcc/14/bin/gcc -m64 -x assembler, not system Sun as --64.
- gpu-n150/ci/seal.py: replace hashlib.file_digest with streaming digest_file() compatible with guest Python 3.9.
- Existing test_transfer now checks digest_file without adding/changing historical test-method count.
- prepare.py preflight compiles test_ci.py before VM startup.
- Next: a single third R12-REPLAY request after verifying no active GPU Actions job.


## R12-REPLAY · attempt 3 · portability fix validation · in progress
Run 50682177638 · job 156390046120 · attempt 1 · source/request f952e1b5ec69b28c603661c79ce354c754c902e1.
- Request: replay legacy 299 + RUN011 75 + RUN012 26 and TL-005/006 baseline/fixed scenarios in one disposable OpenIndiana guest, with no component build.
- Implementation includes portable Python 3.9 SHA and GCC14 assembler tests (commit f186055ac3de0dc220ae15a7b515b2187003ef58).
- Checkout/evidence initialization succeeded; host preflight in progress at last check; guest pending. TCG-only, no KVM, no hardware passthrough.


## R12-REPLAY attempt 3 · OpenIndiana test-harness compatibility

Run 50682177638 / job 156390046120 / source/request f952e1b5ec69b28c603661c79ce354c754c902e1. TCG guest boot and preflight PASS. RUN004 51/51, RUN005 25/25, CI 9/9, RUN006 12/12 PASS. RUN007 26/27 PASS; one ERROR in test_mipi_layout_against_pinned_header: system sys/ccompile.h already defines __packed; layout.c redefines it and -Werror stops compile. RUN008–RUN010 were not reached; legacy 299/374 remains FAIL. RUN011 75/75 and RUN012 26/26 pass; TL005/006 baseline/fixed replay passes 103 cases. Attempt3 evidence 17389126901, 56,154 bytes, SHA-256 d7455d540a529f8e38c8d0551549eaee064c614a03d25f77aa055d841f184590; CRC PASS; internal 35/35. Next one-line source fix: guard only the synthetic fallback __packed macro with #ifndef; do not suppress Werror or remove layout assertions.


## R12-REPLAY attempt 3 corrective WIP

Commit 6027173cb8ebd53a885ff4064a6d0a8985012bcc guards the synthetic layout witness fallback __packed macro. Two local GCC -Werror smoke paths pass (platform macro already defined / fallback definition). Attempt3 itself remains FAILURE and is preserved; attempt4 is required.


## R12-REPLAY attempt 4 · in progress

Run 50684356686 · attempt 1 · source/request SHA 2b256466b66e37f69be001904166984eefab8b92. Tests the guarded fallback __packed macro fix from commit 6027173cb8ebd53a885ff4064a6d0a8985012bcc alongside Python3.9 seal and GCC14 assembler portability changes. Only one active R12-REPLAY TCG VM. Host preflight/guest results pending.


## R12-REPLAY attempt 4 · RUN008 GNU nm selection failure

Run 50684356686 / job 156396898018 / request source 2b256466b66e37f69be001904166984eefab8b92. Artifact 17390530939: 56,641 bytes; SHA-256 6dde74fffb379e0af4e1fd096fe5b293a1eb11044aa1b2843bc1c19759372af1; CRC PASS; internal 35/35.
- RUN004 51/51, RUN005 25/25, CI 9/9, RUN006 12/12, RUN007 27/27 PASS.
- RUN008: 48 tests, 47 pass, one ERROR: test_media_abi.py::test_native_constant_record invoked unqualified nm -C --defined-only; /usr/bin/nm is native Solaris nm because guest PATH places /usr/bin before /usr/gnu/bin. GNU binutils 2.46.1 and /usr/gnu/bin/nm are already present and explicitly checked by guest bootstrap.
- RUN009/010 not reached; legacy 299 and aggregate 374 remain FAIL.
- RUN011 75/75; RUN012 26/26; Actions10, request7, TL003/004 pass; TL005/006 baseline/fixed replay passes 103 cases with expected 18+17 baseline violations and zero in two repeatable fixed runs.
- Next: explicitly select GNU nm and test its --version before applying GNU-only flags; keep all existing constant/symbol assertions and test count unchanged.


## R12-REPLAY attempt 4 · GNU nm selector correction WIP

Attempt4 showed RUN008 test_media_abi.py::test_native_constant_record failed because bare nm resolved native /usr/bin/nm while GNU-only -C/--defined-only flags were passed. GNU nm is present at /usr/gnu/bin/nm and package developer/gnu-binutils 2.46.1 is installed. WIP change explicitly locates /usr/gnu/bin/nm first and validates --version contains GNU; PATH fallback is permitted only for a GNU executable. A local Linux targeted smoke passed 1/1 using GNU nm 2.44. This does not close the OpenIndiana test; a fresh replay is required, with RUN009/010 still outstanding.


## R12-REPLAY attempt 5 · GNU nm fix verification · IN PROGRESS

Run 50736390079 / attempt 1 / job 156561489927 / request/source SHA 85f6f3426f838a88b80304356c55848e7bdf24e5. Code fix SHA: 41ecd402f29a4152f252be75dfaf19a84422162c. Request only the fifth sequential R12-REPLAY. At launch checkout/evidence initialization succeeded; preflight was in progress and guest pending. Subsequent checkpoint records host preflight SUCCESS (21/21 contracts, compile/shell/launcher/TCG/image checks) and guest step IN PROGRESS. This is the only active GPU job. TCG only, no driver/kernel component build, no module load, no device access.


Attempt 5 preflight result · Run 50736390079 / job 156561489927 / source 85f6f3426f838a88b80304356c55848e7bdf24e5. Host preflight passed: 21/21 contracts; Python syntax and shell syntax; AnyVM v0.7.5 TCG + 1800s timeout support; node --check; VM image verified/staged. Guest step is active; results pending.


## R12-REPLAY attempt 5 · completed FAILURE · 21.12.2026

Run 50736390079 / attempt 1 / job 156561489927 / source/request SHA 85f6f3426f838a88b80304356c55848e7bdf24e5; [Actions run](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50736390079). Evidence artifact 17411153779, 57,971 bytes, SHA-256 3e36a25096f5d1f54cefc56c4910360a006452c033ca7af4b778d81a9860d276; CRC PASS and internal manifest 35/35 PASS. Guest booted OpenIndiana Hipster 2026.10 amd64 with pinned AnyVM v0.7.5 TCG; kernel illumos-b566148705. Tool inventory confirms `developer/gcc-14` 14.3.0 and `/usr/gcc/14/bin/gcc`.

- Host preflight 21/21 PASS. RUN004 51/51, RUN005 25/25, CI 9/9, RUN006 12/12, RUN007 27/27, RUN008 48/48, RUN009 70/70 PASS (242 previous tests).
- RUN010 ran 52 tests and failed at `test_tables10.Tables.setUpClass`: `FileNotFoundError: [Errno 2] No such file or directory: 'cc'` at `gpu-n150/run010/test_tables10.py:21`. Five Tables methods did not execute. This is a test harness portability failure; legacy 299 and aggregate 374 remain FAIL.
- RUN011 75/75, RUN012 26/26, Actions10/10, request7/7, TL003/004 PASS. TL005/006 baseline 103 repeats 18+17 historical deviations; fixed 103 has zero deviations twice, identical SHA-256 130099c3ceddf45465b9b2d55f34e41d536ef158f859bdcfc5d40941c4bb7f4.
- GCC14 RUN010 fix published at commit 4a1a92b34c159a86ca9fd0db323c9facf2190073. No target test claimed until next TCG guest. One Actions job at a time; no hardware.


## Immutable R12-K02 / R12-J02 evidence restored · 21.12.2026

The original GitHub Actions evidence artifacts were reacquired via their original artifact IDs (no repacking/substitution):

- K02: ID 17350637484, 3129012 bytes, SHA-256 3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c, ZIP CRC PASS, 550 members.
- J02: ID 17354691728, 937967 bytes, SHA-256 4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce, ZIP CRC PASS, 146 members.

The hashes/sizes match the strict action identity in `gpu-n150/run012/actions12.py`. The old runner-side HTTP 401 is historical; local original artifact retrieval is now PASS. Full-checkout link12 CLI is not yet executed and remains NOT YET QUALIFIED; the earlier narrow helper replay is not promoted. Full verify12 remains BLOCKED by the exact missing RUN011 baseline/history package.


## R12-REPLAY · attempt 6 · GCC14 portability/regression replay · completed SUCCESS

- Run 50748654368 / attempt 1 / job 156600232392 (`native`), source/request SHA 683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6; branch agent/oi-intel-n150-gpu. [Actions run](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50748654368). Completed SUCCESS.
- Evidence artifact 17415209698 (73,450 bytes), SHA-256 c14a7c3d9f76937558dced171c6a032acbafa137819506a441b4552b543643f6; CRC PASS; internal SHA256SUMS 37/37. Outputs artifact 17416217252 (1,050 bytes), SHA-256 8a1ad3f7dda49673a9594c653c199b804dca8b5684f697e309e8ff8d7e8cba95; CRC PASS; internal checksum 2/2.
- Guest OpenIndiana Hipster 2026.10 amd64 under pinned AnyVM v0.7.5 QEMU TCG, boot timeout 1800 seconds, no KVM/hardware passthrough. GCC 14.3.0 PASS; RUN010 Tables 5/5; RUN004 51/51; RUN005 25/25; CI9/9; RUN006 12/12; RUN007 27/27; RUN008 48/48; RUN009 70/70; RUN010 57/57; legacy 299/299 with exact counters `previous 242 new 57 skipped 0`; RUN011 75/75; RUN012 26/26; Actions contracts 10/10; request contracts 7/7; TL003/004 PASS.
- TL005/006 baseline 103 scenarios reproduced expected 18 + 17 deviations; fixed 103 scenarios had zero deviations in two byte-identical runs, each output SHA-256 130099c3ceddf45465b9b2d55f34e41d536ef158f859bdcfc5d40941c4bb7f4f. RUN012 replay JSON: overall PASS, failures empty.
- This SUCCESS qualifies the regression replay only. link12-full-cli remained BLOCKED inside attempt 6 because exact K02/J02 archives were not included in its guest transfer; later artifact recovery is a separate subsequent event. verify12-full remains BLOCKED. No kernel build, KMOD, driver load or hardware testing.
- The current branch HEAD at handoff is bd676ef7fc2bf850bba312c7c3b9ccebdf8583f7, not the attempt source/request SHA. The next check is the full-checkout link12 CLI using the recovered exact original K02/J02 archives; retain RELRO FAIL.


## Post-replay continuation · full link12 CLI status and ABI source coverage · 21.12.2026

K02/J02 original artifacts remain verified. Full-checkout link12.py was not run because no project checkout was mounted and the execution container could not resolve github.com. No unauthorized workflow or permission change was made. Status is BLOCKED / NOT EXECUTED; earlier helper replay is partial only. The exact execution contract is recorded in gpu-n150/docs/RUN012-LINK12-CLI-BLOCKER.md.

The drm_core zero caller replay is now attributed to C-only coverage: units12.json includes the CTF shadow translation unit only; the pinned file explicitly says it adds CTF for a Rust module and defines no code/data used by it. K02 consumers records 187 symbols, 202 declarations and zero sites for that TU. This is not absence-of-calls evidence. Rust object/source-bound callsite mapping is still required; runtime ABI remains UNVERIFIED.


---

## 2026-12-24 · GPU-RUN012 RETRY-12 host source-pair qualification · PASS_NON_NATIVE

- Host-only Actions: [51566961025](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51566961025), source commit `633a027ee6c268eacbedbe1600d99a337caf62cf`, job `159375878387`; SUCCESS.
- 51/51 host tests PASS; YAML parse, py_compile, bash syntax, readelf/objdump checks PASS.
- CTF patch 0008 now enters common source tree before A0 export. A0 tree `572a49a1f6603b0f3b3d0505800638da48401ef6`, 1579 paths, manifest SHA-256 `46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1`.
- Actual pinned `gen-flags.sh`, `Makefile.uts` and `COMPILE.tu` were exercised through make argv capture. Positive host GCC smoke: correct `-DKBUILD_BASENAME="drm_facade_ctf"`, exact `-MD -MF <.d>`, nonempty object 1480 bytes and depfile 137 bytes. Negative baseline retained naked quoted basename and reproduced `linker input file not found` under host-only `-fno-pie` compatibility shim. CTF host check = PASS_NON_NATIVE, not native CTF qualification.
- A1 replay tree `292fe8aa08455f31e5641fce7ca18dc7aed7b0b7`, 1594 paths, unchanged manifest SHA-256 `9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b`. All 8 intermediate source roots and full A1→A0→pristine reverse proof PASS.
- Artifact ID `17760118722`, 149721 bytes, outer SHA-256 `7e8b23d516867b49d17f4fd64a84381f9a83c1fa5ac81ce67aad9aa91c027928`; local downloaded SHA verified. Machine receipt: `gpu-n150/evidence/run012/host-only/51566961025.json`.
- Last native attempt remains RETRY-11 / Run `51451803844` FAIL at A0 drm_core compile. No native build was performed in this host run. RETRY-12 / attempt 13 is next; immutable request not yet committed at this history update.
- PCI Bus Master ownership/teardown remains P0 OPEN; no physical attach/probe. Driver KMOD acceptance, load/attach, display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain NOT TESTED.

