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

- b1965f7586aa2d995351004194744c51a9c12eff сохраняет раздельные дельты TL06 от проверенных исходников TL05 и Gate c893.
- a1611b5b62b086d2bb0551815cb86cad8f97f98e закрывает допуск с первой ошибки FMA, исправляет порядок cap9 в Unified и согласованность VCS/VECS, добавляет локальные проверки Iris, Present, SSBO и поворота.
- be6e374e4436d59a370e70fef455bf72cb86bcc7 исправляет проверки PCI в госте и на хосте. Сохранены нативные исходники TL05 и их pins. Шаблон следующего запроса не является разрешением.
- c33800db5001cd3ad4ac46aaa68220dba104c72c добавляет проверку слота и слова завершения перед выдачей последней квитанции, восстановление TL07 и проверку исходного отказа CI без повторного запуска.

В TL05 проверка возможности отзыва на c893 возвращает отказ до удержания ссылки. Сборка обоих исходников при -O0 сохраняет вызов mod_hold_dev_by_devi, при -O2 устраняет недостижимый вызов. Старый инспектор требует семь импортов. Ошибка повторена на неизменённых lkpi_pci.o и linuxkpi из A0. Исправление be6e374e4436d59a370e70fef455bf72cb86bcc7 выделяет строгий профиль только для двух проверенных манифестов TL05. В нём обязательны все семь поставщиков SDK, шесть фактических импортов и четыре определения PCI в каждом ELF. Лишний hold и частные импорты NPE запрещены. Прежняя проверка остаётся для TL04. Локальный повтор на A0 прошёл, смесь TL04 и TL05 отклонена. Поддержка активной аренды этим не подтверждена.

На Linux с GCC и Rust nightly-2026-04-16 повторены 546 + 560 компиляций C и обе сборки Rust. Для каждого варианта PCI после ошибки FMA неправильные допуски уменьшились с 18 до 0 и с 12 до 0 между проверками. В памяти отклонены 8 несогласованных состояний при входе и 13 перед завершением на каждом варианте. Пройдены 27 тестов адаптеров и 61 тест управления CI. В отдельной группе KVM локально 5/6, создание AF_UNIX запрещено средой. В Actions до запуска гостя прошли 6/6 тех же проверок. Поворот и SSBO проверены на llvmpipe. Физических измерений нет.

Точка входа — gpu-n150/run012/tl07/README-RU.md. Из корня проекта восстановить отдельные исходники командой `python3 -IB gpu-n150/run012/tl07/stage.py "$PAIR" "$GATE" "$DEV"`. Проверка собранной A0 описана в gpu-n150/run012/tl07/audit/README-RU.md. Статус последней попытки доступен через `gh run view 51984179693 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. Следующая нативная проверка относится только к TL05 и исправленному инспектору.

До допуска устройства остаются переход от UNITY к отдельному домену с доказанной эксклюзивностью, выдача аренды при сохранении framebuffer, независимые подтверждения остановки GT, firmware и дисплея и завершения DMA, отзыв существующих PTE и проверка ABI целевого ядра. Пока выдачи lp_grant и nr_grant нет. Первым блокируется путь публикации BAR. Не подменять аппаратные события стендовыми. Сохранены запрет attach для всех ID, Gen12, aliases, ROTFB, USB, AX101 и тачпад. Нативные 2D, 3D и VA-API не подтверждены.

## GPU-RUN012 · TL05 · 26.12.2026 · Кандидат RETRY-20, нативная проверка ожидается

Задача P0 остаётся приоритетной во время проверки нативной пары. В c893 check_gfx задаёт UNITY для распознанного дисплея. Проверять конечный dip после agpgart, ранние отображения и совместимость с сохранением консоли. Без доказательства изоляции и завершения DMA не освобождать адреса, страницы, таблицы и ссылки. Не считать отказ провайдера гарантией отсутствия перехода в core DMA.

При повторном запросе после ошибки attach экспериментальный Gate мог повторно вызвать драйвер в DS_PROBED. Получено локальное исправление удержания конфигурации, которое требует независимой доработки и не применяется в SDK. Следующий результат должен содержать проверяемую реализацию управления владельцем и отзывом либо конкретный несовместимый путь и работоспособный вариант его замены. Аппаратные действия не разрешены.

## GPU-RUN012 · TL04 · 26.12.2026 · RETRY-19 PASS · P0 открыт

Ветка agent/oi-intel-n150-gpu. После базы `904b19899cdbf4bd166b5916a706d626cb3da1b9` опубликован коммит кода `3843fe15cc7544198c26b7e3c0d73719e2c993e2` с точным деревом `f6a2af8c4fa03e785845c1cb08c0142d84e8f9a7`. Отдельный коммит запроса `092dc261ba8c84e33a1a3b4c5104996d3d9d21c5` запустил [RETRY-19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984). Задание 160573794723 завершилось успешно, 16/16 шагов. В запросе attempt 20, GitHub run_attempt 1. Разовый допуск исчерпан. Повтор и REPLAY запрещены.

Независимо проверены 12 ELF KMOD, 12 карт линкера и обе статики Rust. Из 1086 пар объект и зависимости к i915n относятся 914. A0 headless/display 158/292, без ADL-N. A1 165/299, по 7 объектов и 17 функций ADL-N. В i915n отсутствует lkpi_pci_attach. Для каждого варианта разрешены все 735 объявлений карты LinuxKPI и проверены 311/347 сильных импортов i915n из этого модуля. Метка LinuxKPI 0x4e150004. Подтверждены 81 запись DDI и 12 пар раскладок CTF drm_core. ABI работающего ядра на N150 остаётся непроверенной.

Блокер P0 — в c893 нет подтверждаемого независимого отзыва DMA для всех requester ID при удерживаемой GGTT scratch и сохранении владельцев при отказе. При ошибке TLB требуется исключить преждевременное освобождение VMA и private BO. Локальная серия рассматривается отдельно, в эту сборку не входит. Установка, загрузка, probe, attach и испытания не проводились. Gen12 guard, запрет attach для всех ID, aliases, ROTFB и восстановление сохранены. Published HOLD. RUN013 закрыт.

## GPU-RUN012 · TL04 · 26.12.2026 · кандидат до отдельного RETRY-19

На базе `904b19899cdbf4bd166b5916a706d626cb3da1b9` принята нативная сборка TL03 [RETRY-18](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044). Восстановление исходных артефактов и проверка 2742 записей, 12 ELF, двух Rust-архивов и 914 объектов i915n успешны. Подтверждена ABI-метка LinuxKPI `0x4e150004`. Первый отказ внешнего инспектора в drm_helpers воспроизведён. Корректная последовательность prologue с `mov %rsp,%rbp` перед call теперь распознаётся с проверкой релокаций. Исправление инспектора локальное. Проверены 18 отрицательных случаев. Гость b566148705, целевой SDK c893, ABI ядра ноутбука остаётся открытым.

P0 открыт. При живой scratch SG снятие Bus Master требует нулевого числа DMA-удержаний раньше освобождения scratch. Нужна остановка при удержанной памяти с независимым подтверждением в Gate. При ошибке invalidate TLB фактические тела функций на стенде продвигают seqno и доходят до освобождения объекта. У private BO i915 нет гарантии через Rust BackingLease. Следующая работа — исправить отказ VMA и TLB до путей освобождения и реализовать запрет новых операций, удержание владельцев и безопасный отказ при отсутствии доказанного drain. Эксперименты TLB и NPE/IMMU из комплекта ревью исключены из этой сборки. Attach заблокирован для всех ID, Gen12 guard и aliases сохранены.

Новая пара TL04 проверена только локально. Строгий INPUTS_ONLY, возврат к f65a9df3, 3173 файла, 1106 объектов C и две Rust staticlib на Linux с `--frozen`. Изменения C после первичной компиляции проверены повторной компиляцией затронутой единицы. В этой среде создание AF_UNIX запрещено, локальный QMP-тест завершился EPERM. Неизменённый тест обязателен на runner, на RETRY-18 он прошёл.

Отдельный request отсутствует в данном изменении. Перед новым запуском нужны прямой GO владельца, проверка удалённого родителя, полного tree и отсутствия активных запусков. На RETRY-19 будет допустим только новый `gpu-n150/ci/requests/run012-a01-retry-19.json`, attempt 20, run_attempt 1. REPLAY не менять. Установка, загрузка, probe, attach, GPU passthrough и аппаратура запрещены. Published HOLD. RUN013 запрещён.

## GPU-RUN012 · TL03 · 26.12.2026 14:31 +05 · RETRY-18 завершён

Ветка `agent/oi-intel-n150-gpu`. От `9da6063ea3a0c4751b9ab913ebb4d6794202e122` опубликован [код TL03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/a91864c3498df091b5e528d294f37b82efbd73f5) `a91864c3498df091b5e528d294f37b82efbd73f5`, дерево `6b7f73c5c289a7110400f9d2dc1aba608ad6affd`. Отдельный [запрос](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/7d8633372ff6b278a4a1dc95f85e37c07ef73e3d) `7d8633372ff6b278a4a1dc95f85e37c07ef73e3d` добавил только `gpu-n150/ci/requests/run012-a01-retry-18.json`, attempt 19. [Run 51923223044](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044) · [job 160535191774](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044/job/160535191774) · push · run_attempt 1 · 16/16 success. Время с 13:41:23 до 14:22:23 +05. Единственный GO на CI израсходован.

Нативная сборка и статический инспектор CI прошли для A0 и A1. В одной OpenIndiana Hipster 2026.10 amd64, ядро illumos-b566148705, KVM, 4 vCPU, 8192 МиБ, Gate c893fd03ad в private proto. Для A0 и затем A1 собраны и слинкованы drm_core с Rust, linuxkpi, drm_helpers, drm_kms, i915n headless и display. Инвентари i915n составляют 158/292 и 165/299. В каждом варианте A1 добавлены семь объектов ADL-N. LinuxKPI ABI `0x4e150004U` должен сохраняться во всём комплекте.

Отдельная локальная разработка P0 не входит в RETRY-18. Испытана доработка освобождения BAR, GGTT и DRM с подтверждением финального Rust put, удержания SysMem и бюджета GEM при отказе unbind, обработки ошибок fence, shmem, VMA и stolen. На Linux собраны 546 и 560 объектных файлов. Сценарии с отказами DDI проверялись на стенде. В отключённом варианте Gate проверена блокировка до очистки DMA. Для дисплея c893 выбирает UNITY, а обычный unbind не доказывает независимого завершения транзакций. Владение GPU, изоляция DMA и передача консоли остаются открытыми.

Статус PASS относится к CI. При передаче TL отдельно проверить окончание `checks/verify18.py` по исходным ZIP в пустом каталоге, включая ABI потребителей, SDK, dep-info и ELF. Во время чтения локального результата оборвалась связь со средой. Для восстановления проверить `git fetch origin refs/heads/agent/oi-intel-n150-gpu` и `git log -3 --oneline FETCH_HEAD`. Новую сборку не запускать. Установка, загрузка, probe/attach, аппаратная проверка и REPLAY не выполнялись. Target runtime ABI UNVERIFIED, Published HOLD, RUN013 PROHIBITED. Все защиты, ROTFB и резервное восстановление сохранены.

## GPU-RUN012 · TL03 · 26.12.2026 13:16 +05 · подготовка к отдельной сборке

Ветка `agent/oi-intel-n150-gpu`. На базе `9da6063ea3a0c4751b9ab913ebb4d6794202e122` проверен [RETRY-17](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212) для исходного кода `8069851bf12415c2fe21fdbe1b6195ff06b23b70`. Принята нативная сборка и статическая проверка TL02. Результат ограничен предыдущей парой. Запуск RETRY-18 ещё не выполнен. Активного запроса TL03 в этом изменении нет. Установка, загрузка, attach и доступ к GPU закрыты. Published HOLD, RUN013 PROHIBITED.

P0 открыт. При закрытии BAR во время setup и при удержании отображения проверка времени жизни недостаточна. Разделить остановку новых операций и финальную проверку после освобождения DRM. В SysMem отказ unbind требует удержания памяти и учёта. В c893 `immu_unmap_dvmaseg` вызывает `dvma_unmap` только под DEBUG. Для N150 нет подтверждённого исключительного владения, независимого отзыва DMA или передачи консоли. Эксперименты BAR/DRM, GT, phys, GuC, fence, SysMem, NPE и IMMU остаются в отдельной копии. Защиты и ROTFB сохранить.

Для продолжения проверить `git fetch origin refs/heads/agent/oi-intel-n150-gpu`, `git log -3 --oneline FETCH_HEAD` и состояние Actions. Единственный следующий нативный шаг при новом явном GO владельца — отдельный запрос RETRY-18, attempt 19, run_attempt 1. Верифицировать ABI всех потребителей и исходники Rust по dep-info. При отклонениях сохранить первый отказ и продолжать локальную разработку P0.

## GPU-RUN012 · TL02 · 2026-12-26T12:20:46+05:00 · RETRY-17 завершён

Ветка `agent/oi-intel-n150-gpu`. Код [8069851bf12415c2fe21fdbe1b6195ff06b23b70](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/8069851bf12415c2fe21fdbe1b6195ff06b23b70), дерево `9ad4b9cc6794e0e635296bd07ee838747e8ac3b3`. Следующий коммит [26c5c2a31dda211a051213b788ab37f0d7fe5890](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/26c5c2a31dda211a051213b788ab37f0d7fe5890) добавил только `gpu-n150/ci/requests/run012-a01-retry-17.json` (attempt 18). [Run 51907555212](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212), run_attempt 1, [job 160485069122](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/job/160485069122) **SUCCESS**. Отказов в RETRY-17 нет. Одноразовый GO исчерпан.

В изолированной OpenIndiana A0 → A1 успешно прошли сборку и линковку drm_core с Rust, linuxkpi, drm_helpers, drm_kms и i915n headless/display. A0 дал 158/292 объекта i915n и 0 функций ADL-N, A1 дал 165/299 и по 7 объектов с 17 функциями ADL-N. В 914 объектах и четырёх i915n отсутствует ссылка на lkpi_pci_attach. В обоих linuxkpi есть сильное определение. Проверены 12 ELF, карты линковки, DDI-провайдеры, CTF drm_core и 2740 внутренних SHA-256 двух скачанных ZIP.

Артефакты доступны до 2027-03-26 06:12:07 UTC по сведениям GitHub. Размер в байтах и SHA-256 приведены для исходных ZIP.

- [evidence 17898055565](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/artifacts/17898055565) · 7995193 · `f59f5ce9f36f28659743ceed5eb8a2644f81dadc5a9b3d5ff729c89c4661cbfc`
- [outputs 17897567199](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/artifacts/17897567199) · 211332833 · `f1bd72b42d30a2617a421e9ebe008508d17b5cc18cd8ad963c5fcfe5a4d0a701`

Только в отдельном локальном пакете P0 исследованы NPE и отзыв владения, реализованы сверка BAR, удержание при ошибке DMA unbind, финальная маска IRQ, исправления GT и учёта GEM. Для кандидата LinuxKPI 0x4e150004 и его потребителей прошли хостовые проверки 996 TU, 1106 объектов с тестовыми модулями и несовместимости со старой версией. Нативно в RETRY-17 собрана версия 3 без этих дельт. Новая версия экспериментальная. Применение в системе запрещено.

P0 открыт. У родительского NPE нет доказанного контракта удержания и отзыва с независимой изоляцией DMA для 8086:46D4. Attach закрыт. Gen12, aliases, ROTFB и консоль сохранены. C/FFI и runtime ABI целевого ядра не подтверждены. На Chuwi драйвер не устанавливался и не загружался, аппаратное ускорение, KMS/DSI и видео не испытывались. C08 BLOCKED, C13 RELRO FAIL, C15 runtime UNVERIFIED. Published HOLD, REPLAY и RUN013 запрещены.

Для продолжения из корня проекта выполнить `git fetch origin refs/heads/agent/oi-intel-n150-gpu`, `git log -3 --oneline FETCH_HEAD`, `git show FETCH_HEAD:GPU-STATE.md`. Сверить Actions. Пакет OI-N150-GPU-RUN012-TL02-RESULTS-RU.zip хранит автономную копию и локальные дельты. После проверки его SHA256SUMS.txt выполнить `bash restore.sh /tmp/tl02-review` в распакованном каталоге с новым путём назначения. Продолжить локально проверку отказов PRE и удержания ресурсов до подтверждённого отзыва доступа. Для следующей нативной проверки потребуется отдельное решение владельца после ревью точной дельты. Повторять запрос RETRY-17 нельзя.

## GPU-RUN012 · TL02 · 2026-12-26T10:56:35+05:00 · приёмка исходников и подготовка RETRY-17

Источник TL01 0012 SHA-256 3a046e599c1872bc76dc1d19d3c0d3975ac9775e71dbdd74f410a3e5344b6eb9. A0 1390247b0c8127912305225443f16abed5c9492c, 1579 файлов. A1 44f0cae79e95a90a41344fe1b30bcb4b695d6789, 1594 файла. Оба включают изменённый LinuxKPI. Текущие импорты не доказывают ABI. До применения на системе нужны общий новый LINUXKPI_ABI для обеих сборок и проверка всех клиентов, реальные NPE/FMA и отзыв владения, связанный снимок reg/assigned, проверка coherent DMA, удержание после неуспешного unbind, закрытие гонки IRQ, остановка DMA, пропуск частичного запроса GT при ошибке emit и исправление учёта GEM. Тесты выделенного BO, DSI и видео не являются аппаратным результатом. Отдельный кандидат исправления GT из комплекта TL02 в A0/A1 не входит. C08 BLOCKED, C13 FAIL, C15 runtime UNVERIFIED.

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

## GPU-RUN012 · TL01 · 2026-12-26T10:00:20+05:00 · локально, не опубликовано

Восстановлены закрытый ранний допуск, две декларации private, межпоточное резервирование узла до конструктора, явный владелец, пред- и постконтроль FMA и общая проверка записи COMMAND. Ранний отказ сохраняет исходный MASTER. Новый источник гранта для c893 не создавался. Подтверждена Linux nightly 2026-04-16, получены заголовки c893. Следом проверяю код на полном наборе TU.

## GPU-RUN012 · TL01 · 2026-12-26T09:57:58+05:00 · локально, не опубликовано

После смены среды временная копия предыдущего сеанса и её локальные checkpoints недоступны. Сохранилась история работы. Новый ZIP идентичен 04e112a3… 277/277 и baseline 258/258. На неизменном 1ccb2f9c и f65a9df3 восстановлены полные checkout, TL01 и дельта журналов. Контроль 12/14 → 2/14 → 0/14 совпал с host.log, ce14c9f0… подтверждено повторно. Восстанавливаем незавершённые изменения, прежние pins и временные результаты не подставляем. В предыдущем сеансе были отказы TLS, stat-кеша Git, LSan, ошибка вызова intel_pci_set_io_decode, учёт GEM 8192 байт и 4 сегмента, неверные cookie, раннее освобождение GT, незавершённая v3. Далее проверка на итоговых байтах.

## GPU-RUN012 · TL01 · Локальная работа · 26.12.2026 · 03:00 UTC+05:00

- Владелец передал руководство TL и разрешил продолжать разработку локально. OFFLINE ONLY, Published HOLD, RUN013 PROHIBITED. База GitHub 1ccb2f9c034b939011d420559049db07aa4197bc, последний код b659cf561f85ed407162fbe4592a029c61b8e30c. Исходная сессия агента недоступна.
- Только в комплекте TL01 есть совокупная правка TL01-after-0011.diff к рабочей копии illumos-drm после 0011. SHA-256 48d4220a584ca1ff4957dd2fb5737a867260e580b9ebe5ee424f79a77e2c46e3. Заменяет прежнюю пробную дельту P0-A, не применяется поверх неё. В официальной серии кандидат отсутствует.
- Результат host-only на извлечённых функциях с подменёнными зависимостями. Исходный №45 нарушил 12/14 ожиданий в обоих режимах, опытная P0-A нарушила два дополнительных ожидания при искусственной подаче +1. TL01 выполнил 14/14 в каждом режиме. На фикстуре 46D4 ранний отказ предшествует вызовам консоли и LKPI. 183 ID из текущего списка сохранили порядок вызовов. Это фильтр заявленных свойств. Физическая идентичность, владение и FMA не подтверждены.
- Восстановлены пути и Git-индекс из метаданных. Для TL01 ожидаются 9/28 затронутых путей в A0/A1. Три исходника изменены относительно №45, guard и aliases сохранены. Полного строгого экспорта на этих байтах ещё нет. Новых CI, VM, build, install/load или аппаратных запусков нет. №45 остаётся DISCOVERY_ONLY, №44 остаётся исторической ошибкой, последний нативный RETRY-16 предшествует 0010/0011.
- Следующий разрешённый шаг в корне пакета TL01 — `python3 -I -B checks/verify.py`. Перенести кандидат в изолированную локальную копию после сверки, доработать P0 по NPE/FMA, раннему владению, GT/GEM и времени жизни ресурсов, затем согласовать входы пары. Ничего не отправлять в GitHub без отдельного GO.

---

## LIVE CHECKPOINT — MASTER SNAPSHOT supplement / source review 0011 · 2026-12-25T20:45:00Z

- **Current remote HEAD before this documentation commit:** 344918629f290d34568e307bdfcf3e35cdeb0990; tree `72b3cfafc53befaa209664f00c1e3d8fdbf2aa8c`. This is a documentation-only commit `[skip ci]` over code HEAD `b659cf561f85ed407162fbe4592a029c61b8e30c`, code tree `a57c1cdb0c3e11840825c2e28ea566301bcbc531`.
- Re-read and reconciled Run #43/#44/#45. #43 is strict INPUTS_ONLY for 0010 only; #44 historical FAIL (patch apply, private.d/pci.txt:6, step 5 rc=1); #45 SUCCESS is DISCOVERY_ONLY for candidate 0011 and not native qualification. No new builds, Actions, VM, replay or hardware operations were launched for this snapshot task.
- Independent static review confirms: (1) i915 primary probe errno can be overwritten by successful Bus Master/hardware cleanup; (2) positive `drv->probe()` values are accepted as DDI_SUCCESS; (3) current GT/GSC helper does not prove the prior late-suspend quiescence criterion; (4) duplicate claim can unwind DMA-capable resources before late quarantine; (5) `lkpi_pci_free()` destroys `lp_cmd_lock` twice; (6) quarantine module-hold failure logs but does not establish a driver-text hold.
- Run #45 harness: 6 unittest methods; nested 21 C scenarios/97 assertions, not additive. It does not execute full i915 probe/unwind, LKPI attach or free/destructor paths.
- Strict stage-pair remains DISCOVERY_ONLY in workflow. Code constants/tests still hold #43 A0/A1 tree/manifest pins; #45 discovered new values are not strict pins and are not to be adopted automatically, especially if 0011 changes.
- Agent-local worktree, unpublished changes and active process state remain UNKNOWN. No local cleanliness claim is made. P0 OPEN; Published HOLD; native/runtime/hardware NOT QUALIFIED.
- Full addendum: [0011 Independent P0 Review](gpu-n150/docs/GPU-RUN012-0011-INDEPENDENT-P0-REVIEW-ADDENDUM-2026-12-26-RU.md).

---

## LIVE CHECKPOINT — MASTER SNAPSHOT / Run #45 и P0-аудит · 2026-12-25T19:51:00Z

- **Verified code HEAD:** b659cf561f85ed407162fbe4592a029c61b8e30c; tree a57c1cdb0c3e11840825c2e28ea566301bcbc531. Code commit remains current. Last journal-only commit before this checkpoint: bc06193a63c84b99192ad590b92dbef335f11bfc; last code commit: b659cf56. The branch has no commits after b659cf56 as of this capture.
- **Last validated operation:** host Run #45 51823981691, attempt 1, job 160217200419, SUCCESS, **DISCOVERY_ONLY**. It applies/reverses candidate 0011 and exports A0/A1 trees; this is not strict INPUTS_ONLY and not native qualification.
- **Last accepted strict baseline remains Run #43** 51766052586, attempt 1, job 160032142998, INPUTS_ONLY PASS for 0010 only. Run #44 51823159695 / job 160214581665 is retained FAIL (step 5, patch check exit 1, private.d/pci.txt:6).
- **P0-A confirmed by static source analysis:** successful cleanup overwrites the original negative return in i915_driver_hw_probe() and i915_driver_probe(); positive probe values are accepted as success by LKPI attach. Duplicate claim can unwind resources before late quarantine.
- **P0-B unresolved:** helper GSC flush + wedge + wait_for_idle does not prove completion of i915_gem_suspend_late()/intel_gt_suspend_late() before Bus Master release. Previous teardown acceptance criterion has not been superseded.
- 0011 SHA-256: fa1480476cbf7a6635ed14bf82708e16b93acb572adf31caf92e781834ce5133. P0 remains OPEN. Runtime ABI, module load, hardware and Published remain HOLD.
- No local git worktree/status or external agent process state was available; these are UNKNOWN, not claimed clean. No source, patch, test, workflow, request or pin was changed by this documentation checkpoint.
- Full review: [GPU-RUN012 Master Snapshot](gpu-n150/docs/GPU-RUN012-MASTER-SNAPSHOT-2026-12-26-RU.md). Action identities/expiry: [ACTIONS snapshot](gpu-n150/docs/GPU-RUN012-ACTIONS-RECONCILIATION-2026-12-26.json).
- Next engineering gate after separate Owner authorization: preserve primary errno/cleanup errno separately and test actual probe/unwind flow; then settle GT late-suspend-before-MASTER-off safety criterion. No new build, CI, VM or hardware activity is authorized by this checkpoint.

---

## LIVE CHECKPOINT — OWNER RESUME DIRECTIVE · 2026-12-25T09:39:34.366Z

- **OWNER RESUME DIRECTIVE:** Project Owner cancelled the previous intention to transfer this project to another coding agent. The current Coding Agent remains the active executor and must continue the unfinished implementation on this existing branch and project. No handoff, new agent, or project restart is authorized.
- Authorized repository/branch: `Cadiocto/WhateverXe-MiniBook-X-N150` / `agent/oi-intel-n150-gpu`. Remote HEAD at the start of this continuation: `d4bca0d7234a562cd287ab21b5f9610ba04b850b`.
- The earlier 2026-12-25 “Owner stop / switching to new session/agent” checkpoint remains below unchanged as historical context. This new owner directive supersedes its transfer/stop interpretation.
- Accepted baselines remain accepted: RETRY-16 native qualification Run `51654331012` PASS; Run #37 host qualification `51681215008` PASS (61/61 existing host cases, 19/19 Bus Master standalone-model cases, 10/10 FMA candidate contract cases). Run #37 was INPUTS_ONLY; native build was NOT RUN in that run.
- Current engineering phase is implementation, beginning with LinuxKPI FMA/checked PCI config and continuing into in-wrapper PCI Bus Master ownership, i915 quiesce/release, and quarantine. These P0 items remain OPEN; hardware attach/probe remains BLOCKED.
- Pinned source references remain `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710` and `illumos/illumos-gate@c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`.
- At this checkpoint, this resume directive changes project governance/status only. No native build, DDI runtime, PCI write, DMA, GPU submission, or physical hardware operation is claimed.


## LIVE CHECKPOINT — Run #43 strict host/source-pair qualification PASS · 2026-12-25T09:55:32.923Z

- Run [#43 / 51766052586](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51766052586) **SUCCESS** on source commit `2dd089b33b26dc7dfc1f650e458d4f5b0a95ef60`. Strict `INPUTS_ONLY`; no OpenIndiana guest/native A0/A1 build was launched.
- Pinned illumos DRM checkout and illumos Gate DDI mapfile PASS. Production LinuxKPI FMA checked-config static suite **15/15 PASS**; standalone Bus Master owner regression **19/19 PASS**; QEMU/KVM host controls **6/6 PASS**; A0/A1 request/source contracts **29/29 PASS**; CTF flags validation **5/5 PASS**; partial collection **1/1**, linker capture **3/3**, Rust trace **2/2**, object dependency **9/9**, independent object inspector **4/4**, and seal **2/2** PASS.
- Production patch application and strict source-pair replay PASS. The stage script SHA-256 is `a049a4312e0cbbf0cde19c0882dc8dcf5295ada9029be9e1e9669ec3d8ccd54d`; A0 tree `16ccd96dff936c97b258690c33a2453c8400f9ed`; A1 final tree `bf86a620e7bdea3e45cdf5bca846d790825b8cd4`; manifests A0 1579 / `418ed1688597f4e917332959812ee4a21651f60347d1bc246c27b6b336f3550c`, A1 1594 / `bdb4636dcc2f90b67953d39f833671831dbee1761274257b0d7ed914923400d1`.
- Artifact [17840838308](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51766052586/artifacts/17840838308), SHA-256 `f3f1e7524bdf56c880ac5fc3a0ca078be4f100fbe9abd9516b401a0b162cee9c`. This is a host evidence package, not a native binary qualification.
- Historical host workflow failures #38–#42 remain recorded above; their isolated test-contract mismatches are corrected, and Run #43 is the first strict INPUTS_ONLY PASS with production patch 0010 and refreshed pins.
- Current phase: production LinuxKPI FMA/checked-config overlay is now host-qualified; **real in-wrapper Bus Master ownership and teardown quarantine remain P0 OPEN**. i915 hardware attach, ABI/runtime load, physical CHUWI and native OpenIndiana build remain NOT QUALIFIED.
- Next: add per-owned-device Bus Master state and a serialized, FMA-checked PCI_COMMAND API to the actual `lkpi_pdev`; route i915's unique master claim and its probe/remove unwind through checked result handling; retain devres/config/BAR/wrapper/module on quarantine.

---

## LIVE CHECKPOINT — Run #42 isolated remaining stale A0/manifest expectations · 2026-12-25T09:52:06.636Z

- Run [#42 / 51765866803](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51765866803) passed pinned source preparation and all preceding host suites, then failed **1/29** A01 contract tests. The remaining assertion compared active A0 tree `16ccd96d...` with the old pre-0010 A0 tree `0cefb013...`; the same test still contained old A0/A1 manifest digests.
- The A1 final-tree assertion was already refreshed, so the exact next stale values are now updated: A0 tree `16ccd96dff936c97b258690c33a2453c8400f9ed`; A0 manifest `418ed1688597f4e917332959812ee4a21651f60347d1bc246c27b6b336f3550c` (1579 files); A1 manifest `bdb4636dcc2f90b67953d39f833671831dbee1761274257b0d7ed914923400d1` (1594 files).
- Production source and source-pair code are unchanged. Run #42 remains FAIL; corrected contract test is pending Run #43. No native build is claimed.
- Next: strict host pass, then implement Bus Master state inside the real LinuxKPI PCI wrapper.

---

## LIVE CHECKPOINT — Run #41 stale A1 tree assertion corrected · 2026-12-25T09:50:35.583Z

- Run [#41 / 51765716309](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51765716309) reached the A01 contract suite after the production FMA and overlay pins were updated. The complete validation step passed through the pinned source-pair replay and all exports/reverse checks, but the A01 contract suite failed **1/29** on a single leftover expected final tree literal `49b829...` from the pre-0010 series. All other 28 A01 contract tests passed; the preceding FMA/static/host suites in the same step passed.
- This commit updates only that stale test literal to the discovered A1 tree `bf86a620e7bdea3e45cdf5bca846d790825b8cd4`. Production patch, A0/A1 pins, manifest hashes and source-pair script are unchanged.
- Run #41 is retained as FAIL, not re-labelled. The corrected test is pending strict host Run #42.
- Next: confirm strict host qualification success; then implement per-device Bus Master ownership in the real LinuxKPI PCI wrapper and checked quarantine-aware teardown.

---

## LIVE CHECKPOINT — FMA overlay A0/A1 tree and manifest pins discovered; strict replay restored · 2026-12-25T09:49:18.365Z

- Run [#40 / 51765474336](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51765474336) completed the substantive host checks before failing its final receipt assertion. Pinned DRM checkout and Gate DDI mapfile passed; FMA contract tests **15/15 PASS**; Bus Master model **19/19 PASS**; QEMU/KVM controls **6/6 PASS**; A01 contracts **29/29 PASS**; CTF flags validation **5/5 PASS**; collection **1/1**, linker capture **3/3**, Rust trace **2/2**, object-dependency **9/9**, independent object-dependency inspection **4/4**, and seal **2/2** PASS.
- Source-pair replay applied all production overlays including 0010; exported A0 and A1; ran CTF argv smoke for all three targets as PASS_NON_NATIVE; checked each legacy A1 tree transition and completed reverse proof back to base `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`. The final failure was only the receipt wrapper expecting 1580/1595 files. The checked patch modifies the existing `lkpi_pci.c`, so actual counts correctly remain 1579/1594. The replay itself did not report a patch/tree failure.
- Discovered exact source pins: A0 tree `16ccd96dff936c97b258690c33a2453c8400f9ed`; A1 final tree `bf86a620e7bdea3e45cdf5bca846d790825b8cd4`; A0 manifest SHA-256 `418ed1688597f4e917332959812ee4a21651f60347d1bc246c27b6b336f3550c` (1579 files); A1 manifest SHA-256 `bdb4636dcc2f90b67953d39f833671831dbee1761274257b0d7ed914923400d1` (1594 files).
- The staging script's pre-pin discovery SHA-256 was `6bec00270917eafe0c54fc9c585bfeac1e43def505afa341da6fe4e5bee39bae`; this commit updates its embedded tree/manifest pins and recalculates the new strict script hash `a049a4312e0cbbf0cde19c0882dc8dcf5295ada9029be9e1e9669ec3d8ccd54d`. The historic RETRY-16 request-template hash is retained separately and unchanged; it is not reused for the new source state.
- The one-time discovery mode is removed from the workflow. The next host run returns to strict `INPUTS_ONLY`, checks exact 0010 patch SHA, new tree and manifest pins, and the recomputed stage-pair script digest. No native guest was run; this is still host/source qualification only.
- P0 remains OPEN. Next after strict source-pair acceptance: implement the Bus Master ownership state in the real owned LinuxKPI wrapper and wire checked release/quarantine before i915 devres cleanup.

---

## LIVE CHECKPOINT — Run #39 isolated stale A0/A1 series contract assertions · 2026-12-25T09:47:23.983Z

- Run [#39 / 51765327059](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51765327059) reached the A01 contract suite after the FMA test correction.
- **15/15 production FMA contract tests PASS**; pinned upstream patch application in the workflow step PASS; **6/6** QEMU/KVM host-control tests PASS. The A01 contract suite ran 29 tests: 27 PASS, 2 FAIL.
- Both failures were stale test expectations, not patch-application errors: the contract test still expected `common_patches=numbered[7:9]`, common patch names `0008/0009`, a 10-element patch/hash inventory, and 22 changed source paths. The actual production sequence now correctly has common overlays `0008/0009/0010`, 11 ordered patch/inventory inputs, and 23 A1 changed paths including the new checked LinuxKPI PCI source.
- Corrective change in this commit updates those exact contract expectations. Source patch 0010 and the staging implementation are unchanged.
- Host replay did not run because the A01 contract suite stops the workflow under `set -e`; no new tree/manifest receipt was produced. Run #39 is preserved as FAIL, not PASS; native build remains NOT RUN.
- Next: rerun the same host-only discovery workflow. It must pass the full contract set, then apply/reverse all production overlays and export A0/A1 to calculate new pinned trees/manifests.

---

## LIVE CHECKPOINT — Run #38 caught and isolated a host-test assertion defect · 2026-12-25T09:46:13.138Z

- Run [#38 / 51765128143](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51765128143) failed in step `Validate YAML, exact native CTF command replay and host-only negative-control shim`.
- The pinned illumos-drm checkout and pinned illumos Gate mapfile checks both passed. The new production FMA contract suite ran 15 tests: **14 PASS, 1 ERROR**. The error was in test navigation only: it searched the patch text for the full `static void lkpi_pci_release()` declaration, which is not present in that unified-diff hunk, instead of anchoring on the exact `@@ -1242,8 +1345,9 @@` release hunk. No source compile or runtime test was reached; Bus Master tests and source-pair replay were skipped.
- Corrective test change in this commit: anchor the release-cleanup assertion on that exact diff hunk and require the added `lkpi_pci_fm_fini(lp)` call there. The production patch bytes and source-pair logic are unchanged by this correction.
- This is a preserved historical FAIL, not a qualification PASS. The corrected test is pending the next host Run #39.
- Next: verify all FMA tests pass, then let the same run proceed through the 19-case Bus Master model and discovery replay to obtain the updated A0/A1 tree and manifest hashes. Native A0/A1 remains untriggered.

---

## LIVE CHECKPOINT — FMA checked-config patch promoted to production overlay · 2026-12-25T09:45:15.910Z

- Source implementation commit: `27c87b2e18876487a6749d4361da02835cbe1535`.
- Promoted production patch: `gpu-n150/patches/0010-linuxkpi-ddi-fma-checked-pci-config.patch`; SHA-256 `6c9afa901b24463aa999b635d28f9290343bf97143eb9216641c6eca75496df9`. The review copy remains untouched as historical provenance.
- The production source-pair stage now includes 0010 as a common overlay after 0008/0009, on both A0 and A1. The host workflow was changed for a one-time `DISCOVERY_ONLY` replay to derive the new source trees and manifests; strict tree/hash pins will be restored immediately after the run. The old RETRY-16 request/template was not rewritten.
- Pinned DDI conclusions used by the implementation: `ddi_fm_init()` is a `void` function with an in/out capability mask; the child ACCCHK mask is checked; `pci_config_setup()` selects `DDI_FLAGERR_ACC` from the device capability; every central config read/write checks `ddi_check_acc_handle()` and latches a sticky fault. Owned wrapper FMA init/fini is confined to the DDI attach/detach lifecycle; foreign wrappers only observe existing FMA capability. Destructor asserts no owned FMA handle remains.
- Host regression source now targets the production patch and adds checks for the void/out-mask contract, parent capability gate, sticky fault, and exactly-once cleanup paths. These new tests are **pending Run #38**, not yet PASS.
- Host workflow Run #38 / `51765128143` is IN_PROGRESS on the source commit above. It is intentionally host-only, uses `DISCOVERY_ONLY`, and does not launch an OpenIndiana guest. No native build or runtime qualification is claimed.
- Accepted baselines are unchanged: RETRY-16 native Run `51654331012` PASS; previous Run #37 host Run `51681215008` PASS (61/61 suite, 19/19 Bus Master model, 10/10 old FMA review contract tests). The prior Run #37 does not validate production patch 0010 or the new tests.
- P0 remains OPEN: real LinuxKPI PCI_COMMAND ownership integration, checked MASTER release and quarantine lifetime, i915 quiesce/error propagation before devres release, native qualification of the new source pair, ABI/runtime load/attach, and hardware CHUWI qualification.
- Next action: inspect Run #38 jobs/logs/artifact; use its discovered A0/A1 tree/manifests and stage-pair SHA to pin strict replay, run a strict host qualification, then implement Bus Master state inside the real owned LinuxKPI wrapper.

---

# GPU-RUN012 — CURRENT TECHNICAL STATE · 2026-12-25

## LIVE CHECKPOINT — Run #37 strict host PASS: FMA patch apply + Bus Master model + A0/A1 source replay · 2026-12-25

- Run [#37 / 51681215008](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51681215008) SUCCESS on `6dbab31ffb7f380c6b4417b53022aca77670c4b2`; strict INPUTS_ONLY, no VM/native build.
- FMA review patch: 10/10 static tests PASS; pinned-upstream `git apply --check` PASS; patch SHA-256 `6c9afa901b24463aa999b635d28f9290343bf97143eb9216641c6eca75496df9`.
- Bus Master standalone model: 19/19 GCC C99/UBSan PASS. All existing strict host groups: 61/61 PASS. Canonical 14 C/H mirror guard passed after relocating model files to `gpu-n150/p0/`.
- A0 tree/manifest 1579 / `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 tree/manifest 1594 / `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`; reverse proof PASS to `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`; `INPUTS_ONLY SOURCE-PAIR RECEIPT PASS`.
- Artifact [17807122359](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51681215008/artifacts/17807122359), 154,592 bytes, SHA-256 `a8b9a1b3dc7f6844dce9812c7e36688f560a2869f4b666e92e443be42d5d530b`; local ZIP digest/size recomputed and match GitHub; 15 files. `INPUTS.json` says `native=NOT RUN`.
- Run #35 static harness failure and Run #36 C/H path guard failure are retained in history; both corrections are verified by Run #37.
- Full Run #37 report: [GPU-RUN012-RUN37-HOST-PASS-FMA-PATCH-APPLY-BUSMASTER-MODEL-2026-12-25-RU.md](gpu-n150/docs/GPU-RUN012-RUN37-HOST-PASS-FMA-PATCH-APPLY-BUSMASTER-MODEL-2026-12-25-RU.md).
- P0 remain OPEN: model not wired into LinuxKPI; FMA patch not native-compiled; i915 quiesce/release/error propagation and permanent quarantine lifetime not implemented. Hardware attach remains blocked.

---

# GPU-RUN012 — CURRENT TECHNICAL STATE · 2026-12-25

## LIVE CHECKPOINT — Run #36 STOP C/H mirrors; isolated model relocation queued for Run #37 · 2026-12-25

- Run #36 [51680577609](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51680577609) failed closed at `STOP C/H mirrors`. Before stop: FMA review contract tests 10/10 PASS, pinned upstream `git apply --check` PASS, existing nine host test groups 61/61 PASS, A0 CTF/source preflight PASS_NON_NATIVE.
- Cause: standalone Bus Master `.c/.h` files were under `gpu-n150/memory/`, where strict source-pair replay requires exactly 14 canonical A1 C/H mirrors. This was an incorrect candidate directory, not an upstream source mismatch.
- Correction: relocate unchanged model blobs to `gpu-n150/p0/adln_busmaster_owner.c/.h`; update runner to compile from `p0/`; strict host workflow now runs model 19-case UBSan test before stage-pair replay. A1 source staging and upstream remain unchanged.
- Run #37 pending. Expect 10/10 FMA tests, pinned `git apply --check`, 19/19 Bus Master tests, then complete 14-mirror A0/A1/reverse gate. P0 remains OPEN; no native build or hardware attach.

---

## LIVE CHECKPOINT — Run #35 test-selector FAIL retained; Run #36 trigger enabled · 2026-12-25

- Failed host run: [51680180794](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51680180794), source commit `6b9ce1dc478fbe379c946df38fb7b67e837d2ca7`. Failure occurred in step 5 before `git apply --check` and source-pair replay.
- Eight of ten FMA review static tests passed. Two failed because tests searched for function labels omitted from the compact diff hunks. Test selectors were corrected in commit `397ff0b5f065125c3547d506141e7759b5c65956` using actual call strings and hunk content; source patch unchanged.
- The host workflow path filter now includes `gpu-n150/tests/**`, so future test-only corrections actually trigger strict host qualification. The next push is expected to start Run #36.
- Detailed historical record: [Run #35 test harness report](gpu-n150/docs/GPU-RUN012-LKPI-FMA-REVIEW-RUN35-TEST-HARNESS-FAIL-2026-12-25-RU.md). FMA/config and Bus Master teardown P0 remain OPEN; no native compile or physical attach/probe.

---

# GPU-RUN012 — CURRENT TECHNICAL STATE · 2026-12-25

## LIVE CHECKPOINT — Run #35 test-selector FAIL recorded; host test selectors corrected · 2026-12-25

- Failed host run: [51680180794](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51680180794), source commit `6b9ce1dc478fbe379c946df38fb7b67e837d2ca7`. Failure occurred in step 5 before `git apply --check` and source-pair replay.
- Eight of ten new FMA/config static tests passed. Two failed because tests looked for function names not included in the unified-diff context; test selectors now use actual added call sites / ID mismatch hunk. Source review patch itself was unchanged.
- Historical Run #35 FAIL retained in [Run #35 report](gpu-n150/docs/GPU-RUN012-LKPI-FMA-REVIEW-RUN35-TEST-HARNESS-FAIL-2026-12-25-RU.md). Run #36 will validate corrected tests and pinned upstream `git apply --check`.
- FMA/config and Bus Master teardown P0 remain OPEN; no native compile or physical attach/probe. 

---

# GPU-RUN012 — CURRENT TECHNICAL STATE · 2026-12-25

## LIVE CHECKPOINT — LinuxKPI FMA/checked-config review patch staged; host runner pending · 2026-12-25

- Parent HEAD: `faa84bd72d8018a50d30e195488e7ad0a75a8a3e`; upstream remains read-only at `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`.
- Review candidate: `gpu-n150/patches/review/0010-linuxkpi-ddi-fma-checked-pci-config.patch`, targets source blob `4db7e88cb24f92705c2c4cf1809e7347c1b350c4`; not in A1 production patch sequence.
- Candidate adds owned-device FMA ACCCHK initialization before `pci_config_setup()`, checked FLAGERR read/write accessors with sticky error latch, replaces two direct config reads, and explicit FMA cleanup in attach/detach paths.
- Added 10 static contract tests and strict host workflow steps for test execution plus `git apply --check` against the pinned DRM checkout. Run #35 result pending; this checkpoint is NOT a P0 pass.
- Remaining integration work: Bus Master model wiring/serialization; checked claim/release and i915 quiesce-before-free; teardown quarantine of devres/BAR/DMA/config/wrapper/module lifetime; native OpenIndiana ABI/build. Hardware attach remains blocked.

---

# GPU-RUN012 — CURRENT TECHNICAL STATE · 2026-12-25

## LIVE CHECKPOINT — Bus Master model implementation commit and reproducible host test result · 2026-12-25

- **Implementation commit:** `9367494e4549e96ff8ba30ed1ad769552b232a43` (parent `c11ff531fc804375148e83213937703214c63102`). Files are committed on `agent/oi-intel-n150-gpu`; upstream `isoriano1968/illumos-drm` remains unchanged.
- **Reproduction:** from repository root run `gpu-n150/tests/run-adln-busmaster-owner-tests.sh`. Exact compiler flags: `-std=c99 -Wall -Wextra -Werror -pedantic -fsanitize=undefined`. Output: `adln_busmaster_owner: 19/19 PASS`.
- **File SHA-256:** `gpu-n150/memory/adln_busmaster_owner.c` = `cb0b67705ea232f84ae3cc07320020e209c7701b7268f6e8b3f19988072efbc6`; `.h` = `038b697534071b8b4bf8da878330cab5bd6213179bea8f5152e7e20164d84dc6`; test = `5dc7fa33720ee629c6985a1f8428e9ea1431fd057c2ff462b4678f7f714c93b5`; runner = `1c1b0399cec8895f91d4a243ccd183bc84f4dbc19cfe17f170ea6655c717451a`.
- **Coverage:** successful claim/release and preservation of non-MASTER bits; firmware/pre-existing MASTER not adopted or cleared; foreign wrapper rejected without I/O; read/write/access-check/readback errors in claim and release; MASTER and non-MASTER readback mismatch; idempotence; permanent quarantine; already-cleared MASTER during release.
- **Boundary:** isolated pure-C ownership primitive only. It is not in A1 `tus.txt`, not wired to LinuxKPI/i915, not a native OpenIndiana build, and does not close PCI/FMA/lifetime P0. Next source change: DDI FMA initialization and central FLAGERR config-access contract; replace the two direct reads at `lkpi_pci_new()` lines 1003 and 1009; add per-instance config-fault latch and then integrate checked claim/release with i915 teardown/quarantine.

---

# GPU-RUN012 — CURRENT TECHNICAL STATE · 2026-12-25

## LIVE CHECKPOINT — P0 Bus Master ownership model implemented; host fault injection PASS

- Added target-independent five-state PCI Bus Master ownership primitive, 19-case fault-injection test and GCC/UBSan runner. Host result 19/19 PASS.
- Pre-existing MASTER is preserved and not adopted; foreign wrappers prohibited; checked access/readback faults produce terminal quarantine.
- Full report: [GPU-RUN012-BUSMASTER-OWNER-MODEL-FAULT-INJECTION-2026-12-25-RU.md](GPU-RUN012-BUSMASTER-OWNER-MODEL-FAULT-INJECTION-2026-12-25-RU.md).
- This model is not yet wired into LinuxKPI/i915, not part of the current native A1 inventory and does not close P0. FMA/FLAGERR, PCI config access, i915 release ordering, teardown quarantine and native ABI verification remain OPEN. Physical attach/probe remains BLOCKED.

---

# GPU-RUN012 — CURRENT TECHNICAL STATE · 2026-12-25

## PROJECT OWNER — COMPLETE RETRY-16 / RUN #33–#34 TECHNICAL REPORT

- Full report: [GPU-RUN012-RETRY16-FULL-OWNER-REPORT-2026-12-25-RU.md](GPU-RUN012-RETRY16-FULL-OWNER-REPORT-2026-12-25-RU.md)
- RETRY-16 native A0/A1 accepted: Run `51654331012` SUCCESS, A0 → independent A0 → A1, six modules per generation, 12/12 inspections, 0 unresolved symbols; guest exit 0.
- Artifacts: evidence `17798652918` / `bfbb75e6bf19518ac5f14cd61ad1eeda4f9ec8a60111b899859bbfed608658fc`; outputs `17797773771` / `918ecae8019ef6df3c482820d8450af2c7954cb3d14d0a48aad550c6decf6ff0`.
- Host Run #33 `51654331001` failed only at external GitHub REST Gate blob retrieval (HTTP 403 / curl 22); no server response body/headers were saved, so precise cause remains unknown.
- Host Run #34 `51674321672` SUCCESS verified exact Gate commit/tree/blob and mapfile SHA via Git protocol; 61/61 host tests PASS; artifact `17803872664`, SHA-256 `55e7fad8ab71666c4d3ba5cc46e90494bf9dfb92e50a7fcd977bddfc92e88a21`.
- Runtime remains unqualified: no driver load/probe, runtime ABI proof, GPU passthrough, KMS/2D/3D/VA-API, installer or CHUWI test.
- P0 still open: Bus Master ownership and release; FMA ACCCHK/FLAGERR; config access checks/direct bypasses; teardown quarantine; i915 quiesce-before-free ordering. Next is fault-injected ownership state machine → LinuxKPI FMA/config integration → i915 safe teardown → OpenIndiana native ABI/build. Hardware attach remains CLOSED.

---

# GPU-RUN012 — CURRENT TECHNICAL STATE · 2026-12-24T22:00:30Z

## LIVE CHECKPOINT — Run #34 strict host PASS; Run #33 Gate HTTP 403 workaround verified · 2026-12-24T22:00:30Z

- **Branch / Run #34:** `agent/oi-intel-n150-gpu`; host run [51674321672](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51674321672), SUCCESS on source HEAD `a50f4b7d97a381174587921d5cf46f8a5caad247`. Strict `INPUTS_ONLY`, no VM/native guest launched by this run.
- **Gate DDI retrieval:** Git protocol v2 fetch succeeded for exact illumos-gate commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`; tree verified as `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`; path `usr/src/uts/common/mapfiles/ddi.mapfile` resolved to blob `532cb24737bdb839db000d7c969592e23f6b52dd`; extracted original file SHA-256 verified as `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. This confirms the Git-object replacement works in the actual Actions runner.
- **Run #33 closure:** the old anonymous REST endpoint failed HTTP 403. Its log did not record response body or rate-limit headers, so exact server reason remains unknown. The workflow now avoids this endpoint entirely; Run #34 verified immutable Git fetch + commit/tree/blob identity + file content hash. No substitute/stub introduced.
- **Regression / host tests:** `test_discovery_fetches_exact_gate_ddi_blob_from_pinned_git_object` passed. Nine test groups total **61/61 PASS**: host controls 6, A01 contracts 29, CTF validator 5, partial collection 1, linker-map 3, Rust trace 2, object/dep pairs 9, independent inspector 4, seal 2.
- **Strict source-pair replay:** `INPUTS_ONLY`, native `NOT RUN`; 10 exact tree OIDs, 22 changed paths, reverse proof to pristine base `5b76c9ffaa7515e765dc6e778c56b5c35d144f21` PASS. A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`. A0 manifest 1,579 / SHA `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 manifest 1,594 / SHA `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`; `stage_pair.py` SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- **CTF smoke:** drm_core/linuxkpi/drm_helpers all `PASS_NON_NATIVE`; positive/negative controls passed. Host GCC probes do not count as native build. No driver load or physical access performed.
- **Run #34 artifact:** [17803872664](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51674321672/artifacts/17803872664), 154,595 B, outer SHA-256 `55e7fad8ab71666c4d3ba5cc46e90494bf9dfb92e50a7fcd977bddfc92e88a21`, matches GitHub and local download. ZIP contains 15 files; A0/A1 source manifests independently re-counted/rehashed and exact pins match.
- **Next engineering phase:** start PCI Bus Master ownership and DDI FMA P0 source implementation and fault-injection tests on the authorized branch. No physical attach/probe until safe claim/release, read/write/readback, FMA ACCCHK/FLAGERR, direct-access audit and teardown quarantine are independently accepted. Runtime ABI remains UNVERIFIED; KMS/2D/3D/VA-API and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — Run #33 HTTP 403 isolated; host Gate DDI retrieval moved to pinned Git object · 2026-12-24T21:58:36Z

- **Branch parent:** `7d67562ce220f44892cedc8c705021560fa94d2e`. RETRY-16 native Run #16 remains SUCCESS and its immutable request/evidence are unchanged.
- **Run #33:** [51654331001](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331001), FAILURE at host workflow step 4, `Prepare the exact pinned Gate DDI mapfile`. Step 3 pinned DRM checkout passed; host validation/source-pair tests were skipped. Native Run #16 is independent and remains PASS.
- **Observed request:** log records an anonymous `curl -fsSL` request to `https://api.github.com/repos/illumos/illumos-gate/git/blobs/532cb24737bdb839db000d7c969592e23f6b52dd`; curl exit 22 / HTTP 403. The prior `git/commits/{gate_commit}` request succeeded. The failed curl captured neither HTTP headers nor response body; rate-limit headers/permissions are therefore UNKNOWN, not attributed to a specific GitHub policy. The workflow token permission is `contents: read` for the calling repository; the curl did not send an Authorization header to the external illumos repository.
- **Correction committed:** removed the cross-repository REST blob fetch, raw endpoint, JSON/base64 decode. The step now initializes a partial Git checkout, fetches the exact immutable illumos-gate commit via Git protocol v2 with `--depth=1 --filter=blob:none`, checks commit SHA, tree SHA and path blob SHA, then streams the original blob from that commit with `git show`; the final mapfile content SHA-256 remains mandatory. Expected values are commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`, blob `532cb24737bdb839db000d7c969592e23f6b52dd`, file SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`.
- **Regression:** replaced the previous REST-blob test with `test_discovery_fetches_exact_gate_ddi_blob_from_pinned_git_object`; it checks exact commit/tree/blob pins, partial Git fetch, tree/blob verification, Git object extraction and content SHA, and rejects API/raw/base64 fallbacks. This is source/test change only; real Gate Git retrieval will be qualified by the automatically triggered strict host run.
- **Next:** inspect strict host Run #34. Only after its successful fetch, host tests, source replay, reverse proof, artifact SHA and A0/A1 manifests pass will the Run #33 retrieval issue be considered resolved. No native workflow is triggered by this host-only change.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN; no physical attach/probe. RETRY-16 does not change runtime ABI/hardware status.

---

## LIVE CHECKPOINT — RETRY-16 native A0/A1 compile+link acceptance PASS; runtime remains blocked · 2026-12-24T21:56:11Z

- **Authorized branch / tested source HEAD:** `agent/oi-intel-n150-gpu` / `4b744524663df3d6158b2b886872a5ccf244623b`. This is the exact immutable RETRY-16 request commit and the source revision tested by Run #16. The present publication commit advances the branch only to add this journal/report; it does not rewrite the request.
- **Immutable request:** RETRY-16 / attempt 17, commit `4b744524663df3d6158b2b886872a5ccf244623b`, parent/approved_head `da570f7be38b7c0eda4e7544109abcbe0318524a`, one changed path `gpu-n150/ci/requests/run012-a01-retry-16.json`. Request and Owner authorization validation passed.
- **Native OpenIndiana result:** [Actions Run #16 / 51654331012](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012), SUCCESS, attempt 1, 2026-12-24T19:37:52Z–20:21:55Z. Job `native-a01`; steps 1–14 all completed SUCCESS. Guest reported `guest-a01-complete`, exit 0. A0 native build PASS; independent in-guest A0 acceptance PASS; only then A1 native build PASS; final KVM-only verification PASS; independent host inspection PASS; final evidence seal PASS.
- **A0/A1 ordering:** guest timeline `A0-build-complete 20:17:46Z` → `A0-independent-gate 20:17:46Z` → `A1-build-start 20:17:48Z` → `A1-build-complete 20:20:10Z` → ADL headless/display checks return 0 → `guest-a01-complete 20:20:24Z`. No A1 started before independent A0 acceptance.
- **KVM:** `/dev/kvm`, API v12, QEMU 8.2.2; KVM preflight PASS, QMP KVM PASS, actual VM launch count 1, accelerator `KVM ONLY`, `TCG NOT USED`. This was a real KVM-accelerated OpenIndiana guest build, not a CHUWI GPU passthrough test.
- **Independent A0 gate:** `A0-independent-acceptance.json` result PASS, failures empty; source export, linker argv/maps, ELF/CTF, object/depfile inventory and Rust source-archive link trace all PASS against pinned Gate `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` / tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
- **Six KMOD/ELF outputs per generation:** `drm_core`, `linuxkpi`, `drm_helpers`, `drm_kms`, `headless`, `display`; all six A0 and all six A1 inspector records PASS. AMD64, KMOD metadata, NEEDED dependencies, _init/_info/_fini entries, instructions, strong imports and relocation validation passed. Unresolved symbols 0 for every module. `drm_core` has the expected `.SUNW_ctf` section in both A0 and A1; other modules are reported without that section. Aggregate static review PASS.
- **Native object/dependency evidence:** A0 536 objects + 536 depfiles / 536 valid pairs; A1 550 + 550 / 550 valid pairs. No empty, orphan, duplicate, missing, symlink or invalid entries. A0 headless 158 objects, display 292; A1 headless 165, display 299.
- **Linker maps:** six invocations/maps for A0 and six for A1. Both sets account for every expected linked object: drm_core 1, linuxkpi 41, drm_helpers 3, drm_kms 41, headless 158/165, display 292/299; no missing, extra, duplicate, untracked or unresolved object entries.
- **Pinned source manifests:** A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`, 1,579 entries, manifest SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`, 1,594 entries, manifest SHA-256 `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`. Both source manifests independently re-counted/re-hashed from the outputs ZIP.
- **Native module hashes:** A0 headless `772e8cb1993be8cc6faa00aa37e90be6c77d875c553195b85e5e1877acd78de4`; A0 display `d02c7561dfc32cc17579f56bc2ef8bbadd5ba170cbef87e5dd3390aae4839e07`; A1 headless `f95b5dadbd09acf344466c37e26ea3e66613496d223bbf5e91f7c48861a83067`; A1 display `7080a90cea3ee3c1b1445de8a1876ac2ac07746d715a021011fda04b2ef05dc8`. Other six-generation module hashes and ELF metadata are tabulated in the dated report.
- **Artifacts / outer integrity:** evidence artifact [17798652918](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012/artifacts/17798652918), 7,894,598 B, SHA-256 `bfbb75e6bf19518ac5f14cd61ad1eeda4f9ec8a60111b899859bbfed608658fc`; outputs artifact [17797773771](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012/artifacts/17797773771), 210,952,943 B, SHA-256 `918ecae8019ef6df3c482820d8450af2c7954cb3d14d0a48aad550c6decf6ff0`. Both outer SHA-256 values match GitHub's published digest and were recomputed from downloaded ZIPs. Internal manifests: evidence 327/327 PASS; outputs 2,383/2,383 PASS.
- **Final seal / exact limitations:** seal `result=PASS`, `acceptance=PASS`, prepare/vm/KVM/inspection success, collection exit 0, guest exit 0. It explicitly states GPU hardware NOT PASSTHROUGH / NOT TESTED; driver load NOT AUTHORIZED / NOT RUN; probe/attach NOT AUTHORIZED / NOT RUN; runtime ABI UNVERIFIED; display NOT TESTED; Mesa/VA-API NOT TESTED. Therefore this is native compile/link acceptance only, not a working/runtime-qualified GPU driver.
- **Host Run #33 (separate failure):** [51654331001](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331001) failed at the Gate DDI blob retrieval step. The log shows anonymous `curl -fsSL` to `https://api.github.com/repos/illumos/illumos-gate/git/blobs/532cb24737bdb839db000d7c969592e23f6b52dd` returned HTTP 403; the previous commit metadata endpoint succeeded. The log did not record response body or HTTP headers, so it does not establish whether the rejection was rate limit, secondary abuse policy or permission policy. The native Run #16 used its independent pinned Gate preparation and completed PASS; Run #33 does not invalidate it. The REST fetch will be replaced by pinned Git-object retrieval with commit/tree/blob SHA and final file SHA-256 checks; no stub/substitute.
- **Historical failures remain:** RETRY-13 prepare failed because Python `-I` could not import sibling CTF validator; RETRY-14 prepare failed to pass DDI_MAPFILE to child environment; RETRY-15 failed because native runner lacked `/usr/gnu/bin/ln`. Host Runs #28/#29/#33 failed separately at external Gate DDI mapfile acquisition (HTTP 403 / corrupted base64 / HTTP 403). These entries are retained below as historical checkpoints, not rewritten as passes.
- **Open P0 / next stage:** PCI Bus Master ownership/claim/release/foreign MASTER preservation/readback and DDI FMA ACCCHK/FLAGERR/config-access checking/teardown quarantine remain OPEN; runtime ABI/private layout also UNVERIFIED. Next work is a dedicated fault-injected PCI/FMA ownership patch with host regression suite and native OpenIndiana compile/ABI verification. No physical attach/probe until those P0 are closed. After P0: safe load/attach/detach, DMA/IOMMU, GGTT/PPGTT, GEM/BO, submission/fences/retirement, IRQ/reset/recovery/quarantine, then KMS, hardware 2D, Mesa/OpenGL 3D, VA-API, installer/rollback and finally physical CHUWI qualification.

---

## LIVE CHECKPOINT — strict host Run #32 PASS; RETRY-15 native prepare FAIL isolated; RETRY-16 ready · 2026-12-24T19:36:55Z

- **Branch / HEAD:** `agent/oi-intel-n150-gpu` / `17615674091de7aa4678f36ac7e296b9d8fcb3da`. No native guest job is active at this checkpoint.
- **Strict host Run #32:** [51653890422](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653890422), SUCCESS. Native workflow GNU `ln` regression passed; host workflow Gate Git Blob retrieval and source-pair gates passed.
- **Tests:** **61/61 PASS** across nine invocations: host controls 6, A01 contracts 29, CTF target tests 5, partial collection 1, linker-map 3, Rust trace 2, object/dep pairs 9, independent inspector 4, seal 2.
- **Strict source-pair:** `INPUTS_ONLY`, native `NOT RUN`; 10 tree OIDs, 22 changed paths and reverse proof to pristine base all PASS. A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`; A0 1,579 / SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 1,594 / SHA-256 `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`; `stage_pair.py` SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- **CTF host preflight:** drm_core 2,928 B object/151 B depfile; linuxkpi 1,000 B/327 B; drm_helpers 1,000 B/328 B. All PASS_NON_NATIVE with exact generator/argv positive/negative controls. These are not OpenIndiana native objects or KMOD acceptance.
- **Gate DDI map input:** immutable Gate commit/tree checks, blob SHA `532cb24737bdb839db000d7c969592e23f6b52dd`, base64 decode and file SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b` all passed in Run #32. `prepare_a01.py` child environment test confirms DDI_MAPFILE propagation.
- **Run #32 artifact:** `17795626786`, 154,584 B, outer SHA-256 `cc24838378ce7391e3999697e3951b5330bab76591928f74661a7fa65f2df019` matches GitHub and local download. 15 files. A0/A1 manifests independently re-counted/rehashed from extracted archive and match receipt exactly.
- **Immutable RETRY-15 / native Run #15:** request `55fa32e3609e420fa513c6f2475f998ea4b84aca`; [Run 51653126549](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653126549) FAILED step 8 after exact request authorization, host controls, QEMU and KVM preflight. Stage-pair passed isolated import and DDI_MAPFILE, applied both common overlays, then stopped because native runner lacked `/usr/gnu/bin/ln`. VM/A0/A1 guest build, post-VM KVM, inspection and seal skipped. Artifact `17795264303`, 15,618 B, SHA-256 `119231421a4799d710794e5dca57f569e97466a3832601e00a868ef7a62f6f51`, 27/27 inner checksums verified.
- **Fix:** native workflow now provisions `/usr/gnu/bin/ln` before `prepare_a01.py` and verifies it executable. The host test `test_native_runner_installs_gnu_ln_before_prepare_a01` asserts order and command wiring; Run #32 passed it.
- **RETRY-16 / attempt 17:** contract/template ready for `gpu-n150/ci/requests/run012-a01-retry-16.json`, ID `RUN012-A01-OWNER-GO-RETRY-16`, attempt 17. Exact pins and three Owner authorization identifiers retained. Immutable request not yet created; next request commit will add only that JSON with approved_head equal to the exact parent after this journal checkpoint.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI, detach and rollback remain unqualified. KMS/display, 2D, Mesa/OpenGL 3D, VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — native RETRY-15 failed before VM; GNU ln compatibility fix staged for RETRY-16 · 2026-12-24T19:34:32Z

- **Branch / HEAD:** `agent/oi-intel-n150-gpu` / `55fa32e3609e420fa513c6f2475f998ea4b84aca`. Remote verification found no active native job. RETRY-15 request is immutable and will not be edited.
- **Native RETRY-15 / Run #15:** request commit `55fa32e3609e420fa513c6f2475f998ea4b84aca`; [Run 51653126549](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653126549) ended FAILURE at step 8 (`Verify request, pinned sources, full A0/A1 trees and VM inputs`). Steps 1–7 passed: exact request/parent and all Owner authorization checks, native control tests, QEMU install, KVM API/preflight and fail-closed TCG guard.
- **Exact failure:** pinned `gen-flags.sh` stopped with `STOP host-only runner prerequisite missing: /usr/gnu/bin/ln must point to a usable ln`. Step 8 had already verified source checkouts and Cargo lock/vendor inputs, passed the isolated Python import and the injected `DDI_MAPFILE` path; source replay applied both common CTF overlays and reported A0 common tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`. CTF generator then required `/usr/gnu/bin/ln`, which exists in strict host workflow but native workflow had not provisioned. A1 export, VM step 9, A0/A1 native build, post-VM KVM, independent inspection and seal were skipped. This is a runner preparation failure, not a native compiler result.
- **Native evidence:** artifact `17795264303`, 15,618 B, outer SHA-256 `119231421a4799d710794e5dca57f569e97466a3832601e00a868ef7a62f6f51`, downloaded and verified; all 27 inner checksum entries pass. Status: `FAIL_OR_INCOMPLETE`, prepare failure, VM skipped, acceptance NOT RUN, no driver load/attach.
- **Fix:** native workflow step 8 now creates `/usr/gnu/bin`, symlinks it to the runner's resolved `ln`, and verifies executable availability immediately before `prepare_a01.py`. This mirrors the strict host workflow's runner-local compatibility setup and does not change pinned upstream source or disable any check. New regression `test_native_runner_installs_gnu_ln_before_prepare_a01` asserts exact ordering and symlink verification.
- **Next request:** contract/template advance to RETRY-16 / attempt 17 / `gpu-n150/ci/requests/run012-a01-retry-16.json`, with unchanged strict source pins, stage_pair SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca` and all existing Owner authorization IDs. Immutable RETRY-16 request is not yet created.
- **Next gate:** commit the prepared workflow/test/contract/template change, run strict host-only qualification (60 prior host tests plus the new native workflow guard test; actual count from logs decides), verify artifact/checksums/manifests, then create an exact-parent one-file RETRY-16 request and launch exactly one native A0/A1 run.
- **Latest strict host baseline:** Run #30 [51652824234](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652824234) SUCCESS, 60/60 tests; A0/A1 trees and manifests pinned; 3 CTF host targets PASS_NON_NATIVE; exact reverse PASS. Artifact `17795436729`, 154,558 B, SHA-256 `43d06096a11812ef8a7bb661a7de970adf558dc21fb243e4dbb2f42958057243` verified.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI, detach and rollback are unqualified. KMS/display, 2D, Mesa/OpenGL 3D, VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — strict host Run #30 SUCCESS; RETRY-15 / attempt 16 ready · 2026-12-24T19:29:01Z

- **Branch / HEAD:** `agent/oi-intel-n150-gpu` / `5a8249650367001addd2ce0f42adf1609d2cf714`. No native guest job is active at this checkpoint.
- **Strict host Run #30:** [51652824234](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652824234), SUCCESS, exact HEAD `5a8249650367001addd2ce0f42adf1609d2cf714`. Pinned Gate DDI mapfile Git Blob API retrieval passed: pinned Gate commit/tree, Git blob SHA `532cb24737bdb839db000d7c969592e23f6b52dd`, base64 decode and resulting SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b` all verified. New `stage_pair_environment(mapfile)` child environment test and Git Blob API workflow regression passed.
- **Tests:** nine unittest invocations total **59/59 PASS**: host-control 6, A01 contracts 28, CTF validator 5, collection 1, linker-map 3, Rust trace 2, object/dep 9, independent inspector 4, seal 2.
- **Strict source-pair:** `INPUTS_ONLY`, native `NOT RUN`; 10 tree OIDs, 22 changed paths, full reverse PASS to pristine base. A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`; A0 1,579 / SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 1,594 / SHA-256 `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`; `stage_pair.py` SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- **CTF smoke:** drm_core 2,928 B object/151 B depfile; linuxkpi 1,000 B/327 B; drm_helpers 1,000 B/328 B. All PASS_NON_NATIVE with positive/negative controls. No OpenIndiana native compile or KMOD status inferred.
- **Run #30 artifact:** `17795436729`, 154,558 B, SHA-256 `43d06096a11812ef8a7bb661a7de970adf558dc21fb243e4dbb2f42958057243` matches GitHub. 15 files. Extracted A0/A1 manifests independently re-counted/rehashed and match receipt; stage_pair source hash matches contract.
- **Recent historical host FAILs preserved:** Run #28 [51652390495](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652390495) stopped at raw Gate mapfile HTTP 403; Run #29 [51652658416](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652658416) fetched Git Blob JSON but an over-escaped `tr` corrupted base64. Run #30 removed the raw endpoint and unnecessary `tr`, and passed.
- **Immutable RETRY-14 / native Run #14:** request commit `33d9cfad4f16d8405dfc6009752f3946df303dfb`; [Run 51651813740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651813740) FAILED at prepare after QEMU/KVM PASS, A0 source export succeeded, but stage_pair lacked DDI_MAPFILE in child env. VM/A0/A1 guest build, post-VM KVM, inspection and seal skipped. Artifact `17794687651`, 15,423 B, SHA `afa012cf8db8baaced1cd56f7de08d704c74378829ce923de32419ceebd76571`, 27/27 inner hashes verified. The exact env fix and regression passed in Run #30.
- **RETRY-15 / attempt 16:** contract/template ready for `gpu-n150/ci/requests/run012-a01-retry-15.json`, request ID `RUN012-A01-OWNER-GO-RETRY-15`, attempt 16, stage_pair SHA unchanged. Immutable request not yet created; after this journal checkpoint, it will be one-file exact-parent commit using the three existing Owner authorization IDs.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI, detach and rollback remain unqualified. KMS/display, 2D, Mesa/OpenGL 3D, VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — strict host Run #29 failed at base64 decode; whitespace-safe decoder committed for next run · 2026-12-24T19:27:15Z

- **Branch / parent:** `agent/oi-intel-n150-gpu` / `b8c09236da7608e9f31bdda28e2e602eb3833eb6`. No native guest was active.
- **Host Run #29:** [51652658416](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652658416), FAILURE at step 4, pinned Gate DDI mapfile. Exact Gate commit API metadata/tree checks passed; Git Blob API returned the expected blob SHA `532cb24737bdb839db000d7c969592e23f6b52dd` and `encoding=base64`. Decode then failed with `base64: invalid input` because the pipeline's `tr -d '\\\\n'` removed base64 characters rather than only line breaks. Test suites and source replay were skipped; no artifact was produced.
- **Correction:** removed `tr` entirely. GNU `base64 --decode` accepts the newlines in the API's wrapped base64 content, so workflow now runs `jq -r .content "$blob_json" | base64 --decode > "$mapfile"`; exact blob SHA and final DDI file SHA-256 checks remain. Added a unit assertion that the discovery workflow must not contain `tr -d` in the blob decoder.
- **Earlier native preparation state:** RETRY-14 / Run [51651813740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651813740) still fails at prepare because DDI_MAPFILE was not passed to child process. The `prepare_a01.py` fix is committed and will now reach host unit tests in the next run. Gate-file fetch and DDI child-env issues are separate blockers.
- **Next:** strict host Run #30 validates new unit test, Git Blob API decode and full replay. After successful run, verify the artifact and create RETRY-15 / attempt 16 one-file immutable request. No native run until strict host PASS.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN; no physical attach/probe. DMA/memory, IRQ/recovery, ABI/detach, KMS/2D/3D/VA-API, installer and physical CHUWI remain unqualified.

---

## LIVE CHECKPOINT — strict host Run #28 failed at raw Gate mapfile HTTP 403; pinned Git Blob API fix · 2026-12-24T19:26:01Z

- **Branch / HEAD:** `agent/oi-intel-n150-gpu` / `1f4578697d8755b3e4d74ec066d6e5f5e3fabef2`. No native guest was active when the failure was diagnosed.
- **Host Run #28:** [51652390495](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652390495), FAILURE at step 4, `Prepare the exact pinned Gate DDI mapfile`. Pinned DRM commit/tree checkout passed; the Gate commit API metadata and tree pin checks ran, but fetching the file from `raw.githubusercontent.com` returned HTTP 403. All YAML, host suites and source replay steps were skipped. No artifact was uploaded because no evidence files existed at the upload step.
- **Root cause / fix:** this is a raw GitHub content endpoint access failure, unrelated to CTF source or DDI_MAPFILE passing into native `stage_pair.py`. The host workflow now retrieves the exact pinned Git blob `532cb24737bdb839db000d7c969592e23f6b52dd` through GitHub REST `/git/blobs/{sha}`, checks the returned blob SHA and `encoding=base64`, decodes its content, then verifies Gate DDI map SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. Commit and tree metadata remain pinned to `c893fd03...` / `9d4100ed...`.
- **RETRY-14 native Run #14:** [51651813740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651813740) FAILURE at prepare step 8 after QEMU/KVM PASS and pinned source/Cargo staging. A0 tree/export was reproduced, then stage_pair failed closed because the verified DDI_MAPFILE path was not supplied to child environment. The corrective `prepare_a01.py` helper and regression test are in current source; they explicitly set `DDI_MAPFILE` for the child process while leaving parent environment unchanged.
- **RETRY-14 evidence:** artifact `17794687651`, 15,423 B, outer SHA-256 `afa012cf8db8baaced1cd56f7de08d704c74378829ce923de32419ceebd76571`, verified; all 27 inner checksum entries passed. Native status was `FAIL_OR_INCOMPLETE`, prepare failure, VM skipped, acceptance NOT RUN.
- **RETRY-15/attempt 16:** contract/template already target `gpu-n150/ci/requests/run012-a01-retry-15.json` and preserve existing Owner authorizations. Host workflow fix plus new Gate blob-fetch regression test are now committed for strict Run #29. Strict suite should total 60/60 (58 prior tests + DDI environment + Git blob workflow tests). Native request remains uncreated until strict host PASS.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI, detach and rollback are unqualified; KMS/2D/3D/VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — native RETRY-14 stopped at DDI_MAPFILE child environment; RETRY-15 fix prepared · 2026-12-24T19:24:21Z

- **Immutable RETRY-14 / native Run #14:** request commit `33d9cfad4f16d8405dfc6009752f3946df303dfb`, approved parent `767d6101dec24a2e6b8a6557a7ccd4430b61f069`; native [Run 51651813740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651813740) ended FAILURE at step 8 (prepare), before guest step 9. Steps 1–7 passed: checkout, host controls, request authorization, QEMU install and KVM-only preflight.
- **Root cause:** native `prepare_a01.py` verified the pinned Gate `ddi.mapfile` and completed Cargo vendoring. The child `stage_pair.py` invocation uses `python -I -B`; it successfully imported its sibling validator and produced A0 common-overlay tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d` plus A0 manifest 1,579 / SHA `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`. It then failed because `ctf_flags_validation` requires `DDI_MAPFILE`, but `prepare_a01.py` had not passed the already verified path into the child process environment. A1 export and full stage_pair reverse were not reached in this native prepare; no OpenIndiana guest/A0/A1 native build ran.
- **Evidence:** artifact `17794687651`, 15,423 B, outer SHA-256 `afa012cf8db8baaced1cd56f7de08d704c74378829ce923de32419ceebd76571` matches GitHub; downloaded archive contains 27 files and all 27 entries in `SHA256SUMS.txt` pass. `status.json`: `FAIL_OR_INCOMPLETE`, prepare failure, KVM preflight success, VM skipped, acceptance NOT RUN, runtime ABI UNVERIFIED, no driver load/attach.
- **Correction:** added `stage_pair_environment(mapfile, base_env=None)` to `prepare_a01.py`. It validates the mapfile is a regular non-symlink file and returns a copy of the selected environment with `DDI_MAPFILE` set to the exact resolved path. The earlier `common.verify(mapfile, EXPECTED["ddi_map_sha256"])` remains the content pin. The stage_pair subprocess now receives `env=stage_pair_environment(mapfile)`; the parent process environment is not mutated. Added a unit test for correct path injection, unrelated environment preservation, no parent mutation, and actual subprocess call wiring.
- **Retry contract:** immutable RETRY-14 remains untouched. Contract/template advance to RETRY-15 / attempt 16 / `gpu-n150/ci/requests/run012-a01-retry-15.json`; exact source pins and stage_pair SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca` remain unchanged because stage_pair source itself did not change. Native and host workflow paths include RETRY-15.
- **Next:** run strict host-only qualification with the new DDI_MAPFILE environment test; after PASS verify its full artifact, then create exact-parent one-file RETRY-15 request with the existing three Owner authorization identifiers. No native request until the strict host PASS.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI, detach and rollback are unqualified. KMS/display, 2D/3D, VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — strict host Run #26 PASS; RETRY-13 native prepare FAIL isolated; RETRY-14 queued · 2026-12-24T19:20:04Z

- **Branch / parent:** `agent/oi-intel-n150-gpu` / `4a6cbdf1a01044d242d2c8b4c755dd9784438de5`. No active Actions or native guest run at checkpoint time.
- **Strict host Run #26:** [51651258134](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651258134), SUCCESS, exact HEAD `4a6cbdf1a01044d242d2c8b4c755dd9784438de5`. Regression `test_stage_pair_imports_sibling_validator_under_isolated_python` passed. Nine unittest groups total **58/58**: host control 6, A01 contracts 26, CTF target tests 5, collection 1, linker-map 3, Rust trace 2, object/dep 9, independent inspector 4, seal 2.
- **Source-pair evidence:** strict `INPUTS_ONLY`, native `NOT RUN`; 10 tree OIDs, 22 changed paths, reverse PASS to pristine base. A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`; A0 1,579 / SHA `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 1,594 / SHA `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`; `stage_pair.py` SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- **CTF smoke:** drm_core/linuxkpi/drm_helpers all PASS_NON_NATIVE; exact generator and argv positive/negative controls. Host GCC probes are not OpenIndiana native compile or KMOD acceptance.
- **Run #26 artifact:** `17794103388`, 154,495 B, outer SHA-256 `9769dffe26ccf8e1106c5bb2c7550ab3e806a50480c62e9d27e4ac6d24dda308` matches GitHub. Downloaded archive has 15 files. A0 and A1 manifests were re-counted and rehashed locally; both match receipt and expected pins.
- **Immutable RETRY-13 / native Run #13:** request `4d186929c506774285901ccae2cf848bcd70134d`; native run [51650728722](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51650728722) FAILURE at prepare step 8. Exact-parent/request Owner auth passed; QEMU install and KVM-only preflight passed. Failure: `python3 -I -B .../stage_pair.py` couldn't import sibling `ctf_flags_validation`. VM/A0/A1 build, post-VM KVM, independent inspection and seal were skipped. Artifact `17793712981`, 15,319 B, SHA-256 `8994fc3f2d253cb7eec42751e2d5fa18e7a3efe2430a9c8473bd6eed6d32db6a`; all 27 inner entries passed.
- **Fix:** current code explicitly adds `Path(__file__).resolve().parent` to `sys.path`, retaining Python `-I`; dedicated isolated-mode regression passes in Run #26. New stage_pair SHA is `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- **RETRY-14 readiness:** request contract path/id/attempt and template are staged as `run012-a01-retry-14.json` / `RUN012-A01-OWNER-GO-RETRY-14` / 15 with exact source pins and unchanged Owner authorization identifiers. The immutable RETRY-14 request has not yet been created. Next commit will add only that JSON with approved_head equal to the exact current parent after this journal commit.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI, detach and rollback are unqualified. KMS/display, 2D, Mesa/OpenGL 3D, VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — native RETRY-13 stopped before VM; isolated-import fix queued for RETRY-14 · 2026-12-24T19:15:42Z

- **Immutable RETRY-13:** request `4d186929c506774285901ccae2cf848bcd70134d`, approved parent `5188cdea9285ec8a11495b62ef8baef002c721cd`, only changed path `gpu-n150/ci/requests/run012-a01-retry-13.json`. All three existing Owner authorization identifiers were accepted. Exactly one native workflow run was created: [Run #13 / 51650728722](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51650728722).
- **Native Run #13 result:** FAILURE at native workflow step 8, `Verify request, pinned sources, full A0/A1 trees and VM inputs`. Steps 1–7 passed: exact-parent checkout, host controls, request/authorization validation, QEMU 8.2.2 install, KVM preflight and fail-closed QEMU guard. `request-authorization.log` reports exact request/branch ancestry PASS. `kvm-preflight.json` reports `/dev/kvm`, API 12, QEMU KVM smoke PASS, QMP KVM PASS, TCG FORBIDDEN.
- **Root cause:** full `prepare_a01.py` reached its isolated `stage_pair.py` invocation `/usr/bin/python3 -I -B .../gpu-n150/ci/stage_pair.py`. The top-level `from ctf_flags_validation import ...` failed with `ModuleNotFoundError: No module named 'ctf_flags_validation'` because Python isolated mode omitted the script directory from `sys.path`. No source-pair replay was run in native preparation; no guest, A0, A1, KVM post-VM verification, independent inspection or seal ran. Do not count this as an OpenIndiana build failure or native source compile.
- **Evidence:** artifact `17793712981`, 15,319 B, outer SHA-256 `8994fc3f2d253cb7eec42751e2d5fa18e7a3efe2430a9c8473bd6eed6d32db6a` matches GitHub. All 27 entries in `SHA256SUMS.txt` were checked and passed. `status.json` says `FAIL_OR_INCOMPLETE`, acceptance NOT RUN, VM skipped, runtime ABI UNVERIFIED, display/GPU/Mesa-VAAPI NOT TESTED.
- **Corrective source change queued:** `stage_pair.py` now explicitly inserts only `Path(__file__).resolve().parent` into `sys.path` before importing its colocated validator. This keeps `python -I` and avoids removing the isolated-mode protection. Added `test_stage_pair_imports_sibling_validator_under_isolated_python`, which runs `[sys.executable, "-I", "-B", stage_pair.py, "--help"]` and requires success.
- **New request generation:** RETRY-13 is immutable and consumed by the failed attempt. Contract moves to RETRY-14 / attempt 15, path `gpu-n150/ci/requests/run012-a01-retry-14.json`; a new template is staged with existing source pins and the new `stage_pair.py` SHA-256 `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`. The immutable RETRY-14 request has not been created.
- **Host baseline:** Run #24 [51650534284](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51650534284) strict INPUTS_ONLY SUCCESS; Run #25 [51650728748](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51650728748) same strict host pass on RETRY-13 request commit. Both verified pinned trees/manifests, three CTF PASS_NON_NATIVE targets, 57/57 tests and exact reverse proof. Run #25 artifact `17794756230`, 154,461 B, outer SHA-256 `daa796065e8df0eb95e757b2515e013c89ed985f28f7d9dfe15de3bac5c8c906`, independently verified.
- **Next:** commit the isolated import regression/fix and new RETRY-14 contract/template, run strict host-only qualification, verify the artifact and exact stage_pair SHA, then create an exact-parent one-file RETRY-14 / attempt-15 request and launch exactly one native run. No native guest until strict host PASS.
- **Safety:** PCI Bus Master/DDI FMA P0 remain OPEN. No physical attach/probe. DMA, memory ownership, framebuffer, IRQ, reset/recovery, ABI/layout and detach remain unqualified. Display/KMS, 2D, Mesa/OpenGL 3D, VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — Run #23 pins promoted; strict INPUTS_ONLY gate committed for verification · 2026-12-24T19:11:12Z

- **Branch parent:** `37a0680979689e7aca19f1b206e1a59cee5c3a53`; the Run #23 verified values are now promoted into source-pair and RETRY-13 contracts. No immutable request JSON was created and no native job was triggered by this commit.
- **Exact pins:** A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`; A0 manifest (1,579, `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`); A1 manifest (1,594, `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`); 10-tree sequence ends at the exact A1 root; 22 changed paths.
- **stage_pair.py SHA-256:** `d22b6957abe572307aedd0be63c862b6b555c37946b3f2a10eb6ce9294d506e2`. Stored in `a01_contracts.py`, both request templates, and static tests; strict host workflow independently computes `sha256sum` and asserts it equals the contract.
- **Contract transition:** `a01_contracts.py` now identifies RETRY-13 / attempt 14 / `gpu-n150/ci/requests/run012-a01-retry-13.json`; exact tree and manifests replace old values. `prepare_a01.py` requires all three CTF target receipts with nonempty positive host objects/depfiles and negative controls, and expects exactly 22 changed paths. The immutable RETRY-12 request file and old RETRY-12 template remain unchanged.
- **Templates / triggers:** added `RUN012-A0-A1-RETRY-13.json` with exact target pins and existing authorization identifiers left pending until immutable request construction. Updated one-shot template to new source pins. Native workflow path filter includes only the new RETRY-13 immutable request path; no such request file exists yet.
- **Strict host workflow:** removed `--discover-final-tree`, expects `INPUTS_ONLY`, checks all ten tree OIDs, A0 root, exact A0/A1 manifest hashes/counts, all three CTF targets, 22 paths, and stage_pair file SHA. Artifact now includes A0/A1 exports' SHA manifests, CTF receipt, full logs and stage_pair source hash. This commit automatically queues host-only workflow; it does not start a VM.
- **Run #23 boundary remains:** host Run [51631338346](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51631338346) SUCCESS in `DISCOVERY_ONLY` mode, not strict mode and not native. Artifact `17787145429`, 154,338 B, SHA-256 `850061d0f51dcbf3bfd2b061920ad2279188e5b25732a3ca755836f96f78067c`, verified locally. Nine unittest logs total 57/57 PASS. Three target results remain PASS_NON_NATIVE only.
- **Next:** inspect the automatically triggered strict host run. On any failure, fix exact root cause and repeat. If full strict host PASS, recheck branch/contract/request path, create exact-parent one-file RETRY-13 request commit with the existing Owner authorizations, and verify exactly one native A0/A1 Actions run. No native run before strict host PASS.
- **Safety:** native RETRY-12 Run `51586046407` remains FAIL at A0 LinuxKPI. PCI Bus Master/DDI FMA P0 remains OPEN; no physical attach/probe. DMA, memory, IRQ, recovery, ABI and detach remain unqualified; KMS/2D/3D/VA-API, installer and physical CHUWI are NOT TESTED.

---

## LIVE CHECKPOINT — Run #23 discovery evidence verified; strict pinned replay is next · 2026-12-24T19:07:48Z

- **Branch / HEAD:** `agent/oi-intel-n150-gpu` / `4acdd109e836346b84648a1aaa05ce707e4bb2f2`. Remote verification found no commits after the Run #23 snapshot and no active native guest run. The current Actions inventory ends with host Run #23; native RETRY-12 remains the latest native attempt.
- **Run #23:** [51631338346](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51631338346), completed `success` at 2026-12-24T17:08:37Z. This was **host-only DISCOVERY_ONLY**: exact source replay and reverse proof succeeded, but strict normal-mode pins were not yet enforced. It is not native A0/A1 acceptance.
- **Artifact integrity:** artifact `17787145429`, 154,338 bytes; downloaded archive SHA-256 `850061d0f51dcbf3bfd2b061920ad2279188e5b25732a3ca755836f96f78067c`, matches GitHub's published digest. The ZIP contains 14 evidence files. A0 and A1 manifest files were extracted and independently rehashed: A0 1,579 rows / `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 1,594 rows / `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`. Both match `INPUTS.json`.
- **Source trees:** pristine base `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`; common overlays 0008+0009 A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`; changed-path count 22. All ten tree-sequence values are in the Run #23 artifact and will be promoted into contracts. The log shows each legacy transition root recovered by temporarily reversing both common overlays, exact overlay restoration, then full A1→A0→pristine reverse proof.
- **CTF flag/argv host smoke:** `drm_core` PASS_NON_NATIVE (2,928 B object / 151 B depfile); `linuxkpi` PASS_NON_NATIVE (1,000 B / 332 B); `drm_helpers` PASS_NON_NATIVE (1,000 B / 333 B). Each positive and pristine-negative argv/control passed; negative GCC reproduction rc=1. linuxkpi and drm_helpers used the explicitly logged empty LKPI prologue stub **only for tiny host GCC output smoke**; captured original pinned target argv was not changed. No OpenIndiana compiler/ctfconvert/KMOD claim is made by this host evidence.
- **Unit tests:** nine logged unittest invocations all returned `OK`: 6 host-control + 25 A01 contracts + 5 CTF validator + 1 collection + 3 linker-map + 2 Rust trace + 9 object/dep pairs + 4 independent inspector + 2 seal = **57/57 tests PASS**. YAML parse, py_compile, shell syntax and source-pair replay also passed in the workflow.
- **Historical FAILs preserved:** native RETRY-12 request `0ec7d719207215150e549aefee73d0db1f6fe7d6`, Run `51586046407`, FAILED at aggregate A0 LinuxKPI after drm_core sub-target compiled; A1/independent A0 receipt/KVM/final seal did not run. Host Runs #14–#17 failed old patch-series guard; #18 failed stale A0 pin test; #19 failed stale single-overlay assertion; #20 failed stale extracted-validator assertion; #21 failed Ubuntu absence of illumos `sys/types.h` in host smoke; #22 failed missing required `DDI_MAPFILE`. Run #23 corrected the latter two **host-only** blockers and passed its discovery workflow. Prior failures remain historical failures.
- **Immediate next gate:** populate exact A0/A1 tree, full 10-tree sequence, 22-path delta and both manifest checksums in `stage_pair.py`, `a01_contracts.py`, tests and `prepare_a01.py`; add RETRY-13/attempt-14 template and native workflow path trigger; convert host workflow from `--discover-final-tree` to strict pinned `INPUTS_ONLY`; print exact stage_pair SHA-256. Run strict host qualification, then seal the SHA in contract/template and run strict host qualification again. No immutable RETRY-13 request/native run until that complete strict host PASS.
- **Native / P0 / graphics:** PCI Bus Master ownership/teardown and DDI FMA/access-check P0 remain OPEN. Physical attach/probe remains blocked. DMA/IOMMU, GGTT/PPGTT, framebuffer ownership, IRQ, reset/recovery, ABI/private layout and detach/rollback are not qualified. Display/KMS, hardware 2D, Mesa/OpenGL 3D, VA-API and physical CHUWI are NOT TESTED.

---

## LIVE CHECKPOINT — Run #22 exposed pinned DDI_MAPFILE dependency; exact Gate input added · 2026-12-24T17:08:09Z

- **Host Run #22:** `51630960445` on commit `047cb7b36ed9489428af4cc75f9e4206a6ab7109` — FAILURE at `drm_helpers` generator setup. YAML, pinned DRM checkout, Python syntax, host suites and source tests passed. A0 overlay tree and manifest were reproduced exactly: tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`, 1,579 files, SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`.
- **CTF targets:** `drm_core` PASS_NON_NATIVE (2,928 B object / 151 B depfile, negative rc=1); `linuxkpi` PASS_NON_NATIVE (1,000 B object / 332 B depfile, negative rc=1). Both use the real pinned generator and the exact recorded positive/negative argv. LinuxKPI host smoke uses the documented empty prologue shim only for GCC output generation; the original target argv remains unchanged in evidence. `drm_helpers` did not generate flags because its pinned `flags.sh` requires `DDI_MAPFILE` and the discovery workflow had not supplied it.
- **Pinned Gate verification:** confirmed via GitHub API that `illumos/illumos-gate` commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` has tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`; its `usr/src/uts/common/mapfiles/ddi.mapfile` is the required file. The next host workflow downloads only that immutable raw file, verifies the Gate commit/tree via API and checks the exact pinned SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. This avoids a broad Gate clone and does not fabricate a stub mapfile.
- **Run #22 artifact:** `17784759870`, 74,667 B, outer SHA-256 `21ced50271e77619bda73a0e9bd1f5128483146210382a4abd97062e0cf9d514` independently verified. Includes A0.sha256 and logs; no A1 export, final tree or reverse-proof receipt due the missing DDI_MAPFILE stop.
- **Next:** run host-only qualification with the real pinned DDI mapfile in the environment. If all three target generator/argv controls pass, continue to A1 source export and full reverse proof. A0 pins remain intermediate until one complete clean run succeeds. No RETRY-13 immutable request/native guest yet.
- **Safety:** PCI Bus Master/DDI FMA P0 remains OPEN. No physical attach/probe; no GPU runtime/graphics claims.

---

## LIVE CHECKPOINT — Run #21 host smoke blocker isolated; shim fix prepared · 2026-12-24T17:05:48Z

- **Host Run #21:** `51630543714` on commit `82fb2d0be272596c8b9cdaa4ebb9ee4af299c4b2` — FAILURE during LinuxKPI host GCC smoke. Host-control suite, A01 contract suite (25/25), new CTF target table suite (3/3), and remaining host regression suites completed PASS. YAML, pinned checkout, py_compile and shell syntax checks also passed.
- **Actual replay progress:** patch-series exact hash/order test passed for all 10 ordered entries. Clean source replay applied both overlays and exported A0: tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`, 1,579 files, manifest SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`. Artifact A0 manifest has 1,579 lines and its SHA-256 was independently verified against the job log.
- **CTF result:** `drm_core` positive/negative generator/argv controls and tiny host GCC smoke passed `PASS_NON_NATIVE` (object 2,928 B, depfile 151 B, negative compiler rc=1). LinuxKPI generator/flag output and argv contract passed far enough to reach the GCC smoke, which then stopped because host Ubuntu lacks the illumos kernel header tree required by the real `lkpi/prologue.h` (`sys/types.h` unavailable under `-nostdinc`). `drm_helpers` smoke was not reached. No A1 export, final tree, reverse-proof receipt or complete CTF JSON receipt exists yet.
- **Evidence:** artifact `17785304422`, 74,663 B, outer SHA-256 verified against GitHub: `75060dceac356bc0e2e89792c05853a1e2d18ab2ccdc3de906a621ddd03993eb`. Contains A0.sha256, host suite logs and stage-pair log; no INPUTS.json/A1 manifest because the LinuxKPI smoke failed before A1.
- **Correction:** the host-only GCC smoke now replaces only the absolute illumos LKPI prologue include with an empty host compatibility header. It leaves the original generated argv captured unmodified in the receipt, preserves all target-specific options and macro/depfile/source/object checks, and records the shim explicitly. The smoke remains `PASS_NON_NATIVE`; it is not OpenIndiana source compilation or ABI proof.
- **Pins:** A0 tree/manifest above are intermediate replay evidence only. Do not update A0/A1 contract pins until all three targets, A1 export, all transition reverse proofs, and final return-to-pristine proof complete in one clean run.
- **Next:** run host-only qualification again; investigate LinuxKPI and drm_helpers results; obtain complete CTF JSON receipt plus A1/final tree/manifests. Native RETRY-13 remains blocked.
- **Safety:** PCI Bus Master/DDI FMA P0 remains OPEN. No physical attach/probe; no GPU runtime/graphics acceleration claims.

---

## LIVE CHECKPOINT — host Run #20 stale test assertion fixed · 2026-12-24T17:03:16Z

- Run #20 `51630367452` on commit `27da5496f9e9440cfcdda766483a9b89ca8748e7`: workflow YAML, pinned DRM checkout, Python syntax checks and the host-control tests passed. A01 test suite ran 25 tests: 24 PASS, one FAIL because a static test still expected the old `generator_rel` local string to remain in `stage_pair.py`; generator ownership now lives in `ctf_flags_validation.py`. The stage-pair replay did not run; this is a stale test assertion, not a generator/source failure.
- Artifact `17786985719`, 6,561 B, downloaded; outer ZIP SHA-256 verified against GitHub: `ab3c16c9140232699b3b79a81ecc850b7cd8b836f5eccd711384c4c910f6b76d`. Archive contains only the host-control and A01 contract logs because the suite stopped at the single failing assertion; three-target generator validation and source-pair replay are not yet evidenced.
- Corrective change: the assertion now checks exact pinned `GENERATOR_REL` constant in `ctf_flags_validation.py`. No source, patch, tree, manifest, native request or P0 safety code changed.
- Next: rerun the full host-only workflow. If A01 contracts and new three-target tests pass, inspect generator argv logs and source-pair discovery; update pins only from the actual artifact. No native RETRY-13 before complete host PASS.

---

## LIVE CHECKPOINT — three-target CTF generator/argv gate implemented; host runner next · 2026-12-24T17:02:09Z

- **Branch parent:** `b8110f2e1a0018f7f7b141c5411d2a31d99a55af`; no immutable native request file is modified or created. This change only updates host qualification code, tests, workflow, and live documentation.
- **Staging model:** the existing source replay keeps patches 0001–0007 plus the A1 inventory delta as A1-only; common overlays 0008 and 0009 apply in order to pristine source before A0. The transition proof reverses both common overlays, checks the exact legacy root, reapplies them, and checks exact tree restoration. The A1-only reverse must return to common-overlay A0 and then pristine base.
- **New validation:** `ctf_flags_validation.py` runs the pinned `gen-flags.sh` for `drm_core`, `linuxkpi`, and `drm_helpers`, compares A0 vs pristine baseline outputs, captures the pinned `Makefile.uts` `COMPILE.tu` argv via recorder, validates exact basename macro, source/object/depfile positions, and exercises positive/negative host GCC controls. Host GCC results are labelled `PASS_NON_NATIVE`; native build is `NOT RUN`.
- **Helpers staging:** validation invokes the pinned `usr/src/uts/common/io/drm_helpers/prepare-sources.sh` rather than copying one file. It checks the complete four-file staged subset, no symlinks, and exact staged/source bytes.
- **Fixes/tests:** `stage_pair.py` indentation is corrected; A1 tree output records the discovered A0 tree; changed path count includes both extra files from 0009 (22 expected pending replay). `test_a01_contracts.py` checks patch ordering and exact hashes; `test_ctf_flags_validation.py` checks all three target contracts and helpers staging. Discovery workflow provisions only runner-local `/usr/gnu/bin/ln` required by the pinned generator, runs new tests and py_compile, then full no-VM replay.
- **Still pending:** no A0/A1 tree or manifest pins were inferred from old values. They remain pending discovery from clean pinned replay. The native RETRY-12 result and all earlier host FAILs remain historical FAILs.
- **Source-rule nuance:** pinned `Makefile.uts` defines `COMPILE.tu`, while the current pinned module pattern recipes include `$(COMPILE)`. The host gate validates the exact requested `COMPILE.tu` expansion as a variable contract; this does not replace or claim a native module build. The relationship between RETRY-12 observed argv and checked-in recipe expansion remains an audit item.
- **Next:** push this host-only change, inspect its exact Actions run and logs, fix failures, obtain clean tree/manifests and full source-pair reverse proof. No native RETRY-13 until full host PASS.
- **Safety:** PCI Bus Master ownership/teardown and DDI FMA/access checking remain P0 OPEN. No physical attach/probe; runtime, graphics and physical CHUWI remain unqualified.

---

## LIVE CHECKPOINT — snapshot recovery and RETRY-13 staging triage · 2026-12-24T16:46:36Z

- **Branch:** `agent/oi-intel-n150-gpu`; verified remote HEAD: `d40cca313e552aaf574fc55187f9c5350754a7fd`. The handoff snapshot `ba5167bdbf54f7f8ddb88d5dbb360ee7568c14a5` is an ancestor, not the current tip. Four commits were found after it: `e365d9f2e2522ba0ed664de63dda9af5802e21b9`, `cf2fa368b326fc904bd97ed8641cdfed21052e63`, `6aa37a7bcb3258f78cf60cb2387abed91d5a1cdc`, and `d40cca313e552aaf574fc55187f9c5350754a7fd`. No rollback was made. Last 30 commit history was inspected; the four commits are a straight first-parent chain from the snapshot.
- **Local environment:** no local repository checkout or `.git` was present; outbound GitHub DNS from the container is unavailable. No local dirty changes were discarded. GitHub API readback is the source of the remote state; exact source execution remains delegated to GitHub-hosted runners. Latest Actions inventory shows no active native guest job.
- **Native RETRY-12 remains FAILURE:** immutable request `0ec7d719207215150e549aefee73d0db1f6fe7d6`, native Run [51586046407](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51586046407), failure at `A0-linuxkpi-all`. `drm_core` compiled and produced CTF/ELF subtarget evidence, but aggregate A0 acceptance failed; A1 did not start, and independent A0 receipt, post-VM KVM check, independent host inspection, and final seal were skipped. Do not treat partial LinuxKPI objects as accepted outputs.
- **Host-only failures retained:** Runs #14 `51613509968`, #15 `51613593729`, #16 `51613775382`, and #17 `51613873857` all failed at the old patch-series gate (`STOP unexpected patch series`). Run #18 `51627112203` reached the 24-test A01 contract suite but failed because a test still pinned the old A0 tree `572a49a1f6603b0f3b3d0505800638da48401ef6`; stage-pair replay did not run. Its artifact `17784738816` (9,104 B) was downloaded and SHA-256 verified against GitHub: `469fd8d24595a4937d162e2d2683826267b073e8b27d831118a85044145cd676`; ZIP contains only two test logs, no `INPUTS.json` or exports. Run #19 `51627177984` failed in `test_stage_pair_applies_common_ctf_flags_before_a0_export` with `ValueError: substring not found` because its test still searches the old single-overlay call string `apply_common_overlay(tmp,common_patch)`. Neither run qualifies dual-overlay staging.
- **Current source review:** `stage_pair.py` now models A1-specific patches 0001–0007 plus inventory delta, and common overlays 0008+0009 before A0; reverse proof temporarily removes and restores both overlays. However A0/final tree and manifests are still pending discovery; current code currently validates generated flags/argv only for `drm_core`, not LinuxKPI and `drm_helpers`. The current test suite retains stale single-overlay assertions and must be rewritten to assert ordering, exact hashes, tree/manifest discovery, and both-overlay reverse proof. A possible malformed indentation in the current A1 final-tree branch is also being checked with runner `py_compile` before proceeding.
- **Next:** correct the host test contract and staging implementation, add real pinned `gen-flags.sh` positive/negative argv validation for `drm_core`, `linuxkpi`, and `drm_helpers`, discover new A0/A1 tree and manifest pins from a clean source-pair replay, then run the full no-VM host suite. No RETRY-13 request and no native guest until that entire host gate passes.
- **Safety remains fail-closed:** PCI Bus Master ownership/teardown and DDI FMA/access-check P0 are OPEN. Physical attach/probe remains prohibited. DMA/IOMMU, GGTT/PPGTT, framebuffer ownership, IRQ, reset/recovery, runtime ABI/private layout and detach/rollback are not qualified; display/KMS, hardware 2D, Mesa/OpenGL 3D, VA-API and physical CHUWI are NOT TESTED.

---

**Authorized branch:** `agent/oi-intel-n150-gpu`; verified remote HEAD `ba5167bdbf54f7f8ddb88d5dbb360ee7568c14a5`. No local checkout/.git or active build process; downloaded evidence/outputs exist under `/mnt/data`.  
**Immutable native request:** RETRY-12 / attempt 13, commit `0ec7d719207215150e549aefee73d0db1f6fe7d6`, exact parent `81d89c819fde2572015259bff5a76fe8c6990f0f`.  
**Native result:** [51586046407](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51586046407), job `159439589670`, FAIL at A0 LinuxKPI. A1 was not started. Independent A0 guest receipt, KVM post-verification, host inspection and final seal were skipped.  
**Artifact identities:** evidence 17770613041 / 3,134,659 B / SHA-256 `620201e415c9502d57757a4db8a8e7ef7b32dd799334e60cc139619fad10a0ed`; outputs 17772010254 / 64,196,385 B / SHA-256 `d4e38d5845147550f91f6ec7ec721b403042063916b033da7c5fde7476ffb070`. Both downloaded outer hashes match GitHub; ZIP CRC clean; internal manifests 128/128 and 75/75 pass.  
**Native drm_core sub-target:** facade .o 58,400 B, .d 7,860 B; ctfconvert success; .SUNW_ctf in facade and final drm_core; CTF dump 306,388 B / 2,693 rows; real Solaris ld invocation and 9,249 B map. drm_core ELF 17,894,384 B. This is native sub-target PASS, not A0 acceptance.  
**Native LinuxKPI failure:** generated flags file SHA-256 `d582ee64436273c7bcac0c607a8dcd1d0d3eef7d3775fe839980c38522361b9f` has empty `BASENAME_CPPFLAG` and `DEPFLAGS`. Actual dmake command overrides DEPFLAGS to `-MD -MF`; GCC argv still contains standalone `"lkpi_cpu"` and `"lkpi_bitmap"`. Exit code 1. Partial ELF64 AMD64 relocatable .o/.d files exist, but failed compiler invocations make them unaccepted.  
**Root cause:** LinuxKPI `gen-flags.sh` selects `usr/src/uts/common/io/linuxkpi/flags.sh`; that source omits the generic CTF basename prefix. `Makefile.uts` uses global `COMPILE.tu`, which emits `$(BASENAME_CPPFLAG)"$(@F:%.o=%)"`. Empty prefix creates the invalid bare GCC input. This is not a recursive-make or dmake quoting defect; native argv and generated fragment establish the exact failure boundary.  
**Patch 0009 status:** blob `38b3d600c6a333003dd8ed667708a586cc59f89d` adds `BASENAME_CPPFLAG='-DKBUILD_BASENAME='` and `DEPFLAGS='-MD -MF'` to both LinuxKPI and drm_helpers `flags.sh`. Current staging has not consumed it: stage_pair expects 0001–0008 only and validates drm_core alone. README overstates integration.  
**Next:** update stage_pair to apply both common overlays before A0; verify actual `gen-flags.sh linuxkpi` and drm_helpers if built, exact COMPILE.tu argv, positive and pristine-negative controls; add regression tests; discover exact A0/A1 trees and manifests; reverse proof; run full host workflow. Only after host PASS prepare RETRY-13 / attempt 14 as one exact-parent immutable request and run one native guest.  
**P0:** PCI Bus Master ownership/teardown and DDI FMA/access error checking OPEN. No physical attach/probe. Gen12 early PCI writes, framebuffer ownership, ABI, DMA/IOMMU, GGTT/PPGTT, IRQ, reset/recovery, module lifecycle and rollback remain unqualified. Display/KMS, 2D, 3D, VA-API and physical CHUWI NOT TESTED.

---

## Archived prior snapshots (historical; Run #9 and earlier)
# GPU-RUN012 — CURRENT STATE · full host qualification PASS, RETRY-11 request next

**Timestamp UTC:** 2026-12-23T22:18:11Z  
**Branch HEAD before this journal update:** 2b01c54e94663fba4dcc75b2fe12be27ef111705  
**Latest host-only run:** 51451262366 / job 158993026314 — SUCCESS. 51/51 tests pass, py_compile/bash -n/tool checks pass, source pair replay A0/A1 exports/manifests/reverse proof pass. Artifact 17713360321 outer SHA-256 matches GitHub (a1187eabec254c23319fdffa46b18883a13fff1e12193517fa9713671909249c).
**Pinned values:** A0 1579 / 7d4264031055360fe46de9985c59bb24cf76eb272d040b1207e8a87b9acf4893; A1 1594 / 9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b; final tree 292fe8aa08455f31e5641fce7ca18dc7aed7b0b7; stage_pair SHA-256 b01c5704119f674200f8987433ec9da4aa14c22b1561d50c4612bcead5989c04.
**Request:** contract/template/workflow are synchronized to RETRY-11 / attempt 12. Immutable JSON-only request has not yet been created.
**Native:** Run #10 (51434382449) failed at A0 drm_core naked drm_facade_ctf GCC argument; patch 0008 fixes original flags source and remains pending native qualification. A1 not started in Run #10.
**Next:** record exact branch parent after journals, create one request-only commit with approved_head exactly equal to parent and all existing authorization tokens, verify exactly one Actions run, then poll host controls and A0 guest independent receipt before A1.
**Safety:** PCI Bus Master P0 unresolved; physical attach/probe prohibited. KMOD/runtime/attach/display/KMS/2D/3D/VA-API/CHUWI NOT TESTED.

---

## Archived prior snapshots (historical; Run #9 and earlier)
# GPU-RUN012 — CURRENT STATE · CTF source staging pinned; RETRY-11 host tests pending

**Timestamp UTC:** 2026-12-23T22:14:22Z  
**Branch HEAD before this update:** 6628cc818b63a6c6ddcde318a4b794c0a5b1b59e  
**Native Run #10:** 51434382449 / request 86a621e4bebf9f2cf1ef30c0c1e4249c7691e669 — FAILURE at A0 drm_core CTF compile. A1 did not start. Exact GCC naked argument root cause is documented in GPU-RUN012-RETRY10-CTF-FLAGS-ROOT-CAUSE-2026-12-24-RU.md.
**Host source-pair discovery:** Run 51449869179 SUCCESS; job 158988337734. Full source-pair replay, A0/A1 exports (1579 / 1594 files), pinned manifests and reverse proof PASS. Final tree after 0008: 292fe8aa08455f31e5641fce7ca18dc7aed7b0b7. Artifact 17712600761 downloaded; outer SHA-256 matches GitHub digest fb63cad1fca04e5fb550831a316df6443f930b477469c2b616d6eb3bf71f7229. CTF argv regression 2/2 PASS.
**Pins updated:** FINAL_ROOT 292fe8aa08455f31e5641fce7ca18dc7aed7b0b7; STAGE_PAIR_TREES exact 10 ordered commits; stage_pair.py SHA-256 b01c5704119f674200f8987433ec9da4aa14c22b1561d50c4612bcead5989c04; A1 manifest 1594 / 9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b.
**Request discipline:** contract and template are now RETRY-11 / attempt 12; main workflow trigger includes the unique request path. No RETRY-11 request file or native run has been created.
**Next:** execute complete host-only suites and syntax/py_compile via the discovery workflow; require PASS before creating the immutable request-only commit. Request approved_head must equal its exact parent.
**Safety:** PCI Bus Master ownership/teardown P0 remains unresolved; physical attach/probe NOT RUN and prohibited. Runtime/display/KMS/2D/3D/video decode/physical CHUWI NOT TESTED.

---

## Archived prior snapshots (historical; Run #9 and earlier)
# GPU-RUN012 — CURRENT STATE · Run #10 failed, patch 0008 in source staging

**Timestamp UTC:** 2026-12-23T22:03:55Z  
**Current branch HEAD before this update:** 3f719a9a06e6ec7eb644b0e77400d7faadbd4953  
**Completed attempt:** RETRY-10 / Run 51434382449; request 86a621e4bebf9f2cf1ef30c0c1e4249c7691e669; job 158935265936; FAILURE at A0 drm_core CTF compile.  
**First cause:** drm_core/ctf/flags.sh omitted BASENAME_CPPFLAG and DEPFLAGS; generic COMPILE.tu therefore passed a naked "drm_facade_ctf" input to GCC. Patch 0008 adds the missing source variables; it does not remove CTF generation or relax inspection.  
**Artifacts:** evidence 17709042306 with inner 113/113 PASS; outputs 17709986256 with inner 61/61 PASS. Outer SHA-256 values match GitHub metadata. A0 CTF object and .d exist, but .SUNW_ctf is absent and CTF acceptance is FAIL/NOT RUN. A1 did not start.  
**Host regression:** isolated patch/apply/argv fixture PASS; the new checked-in DrmCoreCtfFlagsTests is queued in the no-VM discovery workflow.  
**Source staging:** 0001–0007 → A1 inventory delta → 0008. A1 manifest: 1594 files, SHA-256 9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b. Final tree pin pending; normal A0/A1 request remains blocked until exact replay and reverse proof complete.  
**Next:** run host-only source tree discovery, pin the final tree and stage_pair SHA, run all host controls, then create immutable RETRY-11 / attempt 12 with exact-parent approved_head.  
**Safety:** PCI Bus Master ownership/teardown P0 unresolved; physical attach/probe NOT RUN and prohibited. Runtime/display/2D/3D/video decode/physical CHUWI NOT TESTED.

---

## Archived prior snapshots (historical; Run #9 and earlier)
# GPU-RUN012 · CURRENT STATE — RETRY-9 active; strict A0 pre-A1 gate ready for RETRY-10 · 2026-12-24

**Active request:** RETRY-9 / attempt 10.  
**Request SHA:** 867f418083b807c0a9a2126585f8266f990debb1.  
**Actions Run:** 51420503137.  
**Job:** 158887571367.  
**Root journal checkpoint:** 4a12c8393a7917b6018f0fc6608e4492d2c3017c.

At the latest GitHub poll, all host controls, request validation, QEMU install, KVM preflight and full source/SDK/VM input preparation are PASS. OpenIndiana guest build step remains IN PROGRESS; no artifacts have been uploaded. Logs endpoint currently reports BlobNotFound while the job remains active.

Run #9 was launched from its immutable request SHA before the A0 pre-accept gate was implemented. Therefore this run does not satisfy the explicit A0-independent-acceptance-before-A1 requirement.

## RETRY-10 correction published

A new fail-closed guest inspector has been added and wired between A0 and A1. It verifies source hashes, .o/.d completeness and regularity, A0 TU/object counts, A0-only negative controls, concrete linker argv/map inputs, ELF/KMOD dependencies/entry points/relocations, drm_core CTF and Rust archive/link trace. It emits its own acceptance JSON and per-file A0 object and dependency hash manifests.

The final host inspector requires that receipt to be PASS. Regression tests require the exact A0 → inspector → A1 order, include the inspector in host py_compile and verify the isolated Python import path.

Full technical description:
- gpu-n150/docs/GPU-RUN012-RETRY10-A0-PREACCEPT-GATE-RU.md

Representative implementation commits:
- 14c3a943bf45480250c80091a5c9d0ab58cc9bd1 — independent guest inspector.
- bd26f740bec6a76cd50c8679f0fa89316636d69b — wire gate before A1.
- 6dca205b120a41e30cd8139181dc4e491ca19d04 — Python isolated import path.
- 683f98d9c22dd0c1d32f8f168493285f0a29303f — final host inspector requires A0 guest receipt.
- c6ddc8274834d06ae2832e927b0dda2cb2e285dd / f7fee84bae7797028f44c23fc2e621fef1ca31d2 — A0 .o/.d manifests and newline correction.
- 18f3d42e8f783fd45edeef8ff56bbeb4554af12b — hash manifest regression.

The A0 gate is implemented but NOT YET EXECUTED. Do not start a parallel guest. After Run #9 completes and artifacts are inspected, create RETRY-10 / logical attempt 11 with exact-parent approved_head and no CI-skip commit marker. Only that fresh run can prove the new gate.

Native A0/A1 remains NOT PASS until real driver ELF outputs, object/dependency and linker evidence, independent A0 acceptance, full A0/A1 inspection and seal all pass. Runtime driver load/attach, RUN013, display/2D, 3D/Mesa, video decode and physical CHUWI remain NOT RUN / NOT TESTED.
---

# GPU-RUN012 · CURRENT STATE — RETRY-9 active; independent A0 gate added for RETRY-10 · 2026-12-24

**Active request:** RETRY-9 / attempt 10.  
**Request commit:** 867f418083b807c0a9a2126585f8266f990debb1.  
**Actions Run:** 51420503137.  
**Job:** 158887571367.  
**Root journal checkpoint:** 7ab2ba80c2208b9837bcd020cb3592666fe72fc3.

At the latest GitHub step poll, Run #9 had passed host controls, request validation, QEMU install, KVM preflight and pinned input preparation. The OpenIndiana guest step remained IN PROGRESS; no artifacts were available. The job log endpoint temporarily returned BlobNotFound while active. Run #9 uses its immutable request SHA, so later WIP commits do not change its checkout.

## New A0-before-A1 gate for the next run

The guest implementation previously built both A0 and A1 before the host static inspector ran. This was weaker than the Owner's explicit sequential acceptance order. A new independent guest inspector is now wired before A1:
`build_one A0 → inspect_a0_guest.py → build_one A1`.

The inspector produces `evidence/A0-independent-acceptance.json` and fails closed unless all of the following pass:
- original A0 source export manifest remains intact;
- exact nonempty, non-symlink .o/.d one-to-one inventory;
- A0 headless/display TU and object counts 158/292;
- no A1-only ADL-N C objects are present;
- exactly six successful Solaris `ld -m` invocations with concrete object argv exactly equal to fresh module inventories;
- nonempty link maps with matching SHA-256;
- six final ELF64 AMD64 relocatable kernel modules, expected SUNW_KMOD dependencies and module entry symbols;
- recognized x86_64 relocation types; drm_core .SUNW_ctf and drm_device CTF type;
- Rust archive, dep-info, rust-link argv/map and final drm_core SHA are tied together;
- A0 negative control excludes `gem_reservation_owner.rs`.

The final host-side `inspect_a01.py` also now requires the exact A0 guest receipt with PASS before it can produce overall A0/A1 acceptance. Host controls compile the new script; regression test enforces the A0 → gate → A1 order, isolated import path and final inspector requirement.

This gate is a published correction, not yet executed. Run #9 predates it. A new one-shot RETRY-10 / logical attempt 11 must run after Run #9 completes.

## Published source changes for next attempt

- 14c3a943bf45480250c80091a5c9d0ab58cc9bd1 — independent guest inspector.
- bd26f740bec6a76cd50c8679f0fa89316636d69b — guest calls inspector between A0 and A1.
- 709f5c4d8fa556e80c49fe27bc836e8c3a0538d3 — host workflow py_compile includes inspector.
- 112218b38895667cfc4452b5082be261769ac8b6 — ordering/check regression.
- f0ef6c202bb480b0cb5a8d911665efa9fb4a3865 — evidence root path correction.
- 6dca205b120a41e30cd8139181dc4e491ca19d04 — explicit sys.path for Python `-I`.
- d5f8af9b11b4ba816647be6f5fdeb93bfa047914 — import-path regression.
- 683f98d9c22dd0c1d32f8f168493285f0a29303f — final host inspector requires A0 guest PASS.
- 04809aceffb9907cea084ffd0ae20b4371a35905 — final acceptance regression.

## Next steps

1. Complete Run #9; inspect guest identity, facade-C/Rust checks, and any A0/A1 compiler/linker progress from evidence.
2. Verify evidence ZIP and internal checksums.
3. Issue a new immutable RETRY-10 request (attempt 11) only after Run #9 completes, with approved_head equal to its exact parent and no CI-skip commit marker.
4. Require the new A0 guest gate PASS before A1 starts; then require final host inspector and seal PASS.

Native A0/A1 remains NOT PASS until real driver ELF outputs, object/dependency and linker evidence, independent inspection and sealing all pass. Runtime driver load/attach, RUN013, display/2D, 3D/Mesa, video decode and physical CHUWI remain NOT RUN / NOT TESTED.
---

# GPU-RUN012 · CURRENT STATE — RETRY-9 active · 2026-12-24

**Request commit:** 867f418083b807c0a9a2126585f8266f990debb1.  
**Approved parent:** 22e86782294845a7d8b14ef1576a2d79b5d94f1c.  
**Run #9:** 51420503137.  
**Job:** 158887571367.  
**Root journal checkpoint:** e5d6359f5f3f87455e05bc7aa11fc0264dba9b63.

RETRY-9 / logical attempt 10 is immutable. It adds only `gpu-n150/ci/requests/run012-a01-retry-9.json`; exact parent and approved_head match. The push created Run #9.

At the latest GitHub job poll:
- Host-control tests: PASS.
- Owner request validation and ancestry: PASS.
- QEMU install: PASS.
- Actual runner KVM preflight: PASS.
- Full pinned source/SDK/VM input preparation: IN PROGRESS.
- Guest, KVM post-verification, independent ELF/CTF inspection and sealing: pending.

The guest fix being tested is the C facade fixture generation before Rust `facade-check`. Specifically, guest_a01.sh compiles `usr/src/tools/facade/facade_layout.c` using pinned `FACADE_CHECK_FLAGS`, extracts `@@` lines to `target/check/facade-gcc.out`, requires nonempty output, then runs the Rust checker. A separate target-SDK facade compile follows.

Next: poll existing Run #9 job; do not launch another request. On guest startup, verify ONBld .23356, GCC 14.3.0-oi-4, Gate SDK pins and facade outputs. If all pass, continue to A0 dmake compile/link, collect real .o/.d/link map/ELF/CTF evidence, independently inspect A0 before A1. Native A0/A1 is not yet PASS.

No driver load/attach, RUN013, display/2D, 3D/Mesa, hardware video decode or CHUWI physical test has been performed.
---

# GPU-RUN012 · CURRENT STATE — RETRY-9 contract published; request commit pending · 2026-12-24

**Root journal checkpoint:** 81ff859982f71df736545ebf5ae4d8b928a5cb66.  
**Latest source/test fix:** 19a0838939bb838fea0dcd36cdb525b466e4f476.

Run #8 (51399952849) completed FAIL_OR_INCOMPLETE at `facade-rust`. The real OpenIndiana guest booted successfully, verified ONBld .23356 and GCC 14.3.0-oi-4, built the pinned Gate SDK (bootstrap/setup/UTS rc=0), matched 81 DDI layout items and passed UAPI (111 sizes, 497 offsets, 121 ioctl values). The failure was caused by the guest script running xtask before generating the C-produced `target/check/facade-gcc.out`.

The fix now follows pinned illumos-drm check.sh: source FACADE_CHECK_FLAGS, compile facade_layout.c, extract `@@` records to the required file, verify nonempty, then call Rust facade-check. A separate target-SDK facade compile remains afterwards. Regression test checks this exact ordering.

Run #8 artifacts:
- Evidence 17695690917 / SHA-256 1354585c8e98c7c114d40c292de480844891c873e74c9c19ceb88d60953bfe23; 95/95 inner checksums pass.
- Outputs 17695456093 / SHA-256 7ccf9249fa082560b23fc82e4f97a68298e96e8090cd50d5728039e200852701; 31/31 inner checksums pass.
No A0/A1 driver modules compiled; per-module .o/.d lists are empty, no driver ELF exists.

RETRY-9 / attempt 10 is prepared:
- `gpu-n150/ci/requests/run012-a01-retry-9.json`;
- `RUN012-A01-OWNER-GO-RETRY-9`;
- contract commit 367f736ccc0e0b13a9b7354c768178150b8f3b1d;
- template commit 598926daee72996af3aa650a7191bfa8d147cf01;
- trigger commit de8bb6fd5efc5526ee5062cdc1744c5f35be87dd.

The next operation is to verify the remote branch tip and Actions list, then create exactly one new request-only commit. It must set `approved_head` to its exact parent, retain all pinned inputs/authorization, and omit [skip ci] / [ci skip]. No RETRY-9 request or run exists yet in this checkpoint.

**Next gate:** Run #9 must prove the host contracts, full source prep and the corrected facade C→Rust sequence in the OpenIndiana guest; only then should A0 dmake compile/link proceed. Native A0/A1 remains NOT PASS. Runtime driver load/attach, RUN013, display/2D, 3D/Mesa, video decode and physical CHUWI remain NOT RUN / NOT TESTED.
---

# GPU-RUN012 · CURRENT STATE — Run #8 guest/Gate SDK passed; facade fixture ordering fixed · 2026-12-24

**Source/test checkpoint:** 19a0838939bb838fea0dcd36cdb525b466e4f476.  
**Root journal checkpoint:** 9441b4dd8bba00af48e44aa95bbd91a91f47bc9b.  
**Actions Run #8:** 51399952849 / job 158816395671.  
**Request commit:** d774064393133616e1478f5c00a5c140e91e859f.

## Run #8 result

OpenIndiana Hipster 2026.10 amd64 booted with four CPUs and 8 GiB. ONBld FMRI .23356, GCC 14.3.0-oi-4, GCC 10.5.0-oi-3, Solaris ld 5.11-1.1793, dmake and onbld ELF/CTF tools were confirmed. Pinned Gate SDK bootstrap, setup and UTS install all returned 0. DDI C/Rust probe matched 81 items. UAPI matched 111 sizes, 497 offsets and 121 ioctl numbers (729 lines, zero differences). Both virtgpu layout variants and UAPI Rust check returned 0.

The first failure is the facade layout harness: the guest invoked xtask `facade-check target/check/facade-gcc.out` before generating that C fixture. Upstream pinned check.sh shows that the native C compile using FACADE_CHECK_FLAGS and extraction of `@@` lines must happen first. It is an orchestration defect; no ABI mismatch was reported.

## Fix published

Commit 41ed5b3cdc15ab63797c1a54bf6970de200a2730 creates `target/check/facade.s`, extracts non-empty `facade-gcc.out`, then runs Rust facade comparison. It follows the pinned check.sh recipe. Commit 19a0838939bb838fea0dcd36cdb525b466e4f476 adds regression coverage for exact command ordering and nonempty fixture. The extra sysroot-bound facade SDK compile remains separate and follows the baseline check.

Run #8 failed before A0 module compilation. Driver object/dependency inventories are empty; no driver ELF or CTF was produced. Independent inspector and post-VM KVM verification were skipped.

## Evidence

- Evidence artifact 17695690917, SHA-256 1354585c8e98c7c114d40c292de480844891c873e74c9c19ceb88d60953bfe23; downloaded ZIP and all 95 internal checksums pass.
- Outputs artifact 17695456093, SHA-256 7ccf9249fa082560b23fc82e4f97a68298e96e8090cd50d5728039e200852701; downloaded ZIP and all 31 internal checksums pass.
- Full report: GPU-RUN012-RUN8-FACADE-FIX-REPORT-RU.md.
- Evidence index: evidence/run012/51399952849/README.md.

## Next step

RETRY-9 / logical attempt 10 is the next one-shot request. Update only the request contract/template/trigger, preserve all old request files, then create the new request-only commit with exact-parent approved_head and no skip-ci marker. Verify its Actions run by exact SHA. After host controls, rerun the corrected OpenIndiana path, then proceed to A0 compile/link and independent inspection. No duplicate request while a run is active.

**Qualification:** Native A0/A1 NOT PASS. VM guest/runtime driver NOT RUN. Driver load/attach NOT RUN. RUN013, display/2D, 3D/Mesa, video decode and physical CHUWI NOT TESTED.
---

# GPU-RUN012 · CURRENT STATE — RETRY-8 OpenIndiana guest step active · 2026-12-23 23:00 +0500

**Source/workflow correction checkpoint:** 4ca19c9d2f5e38aac7d382bb05b339b5ce160f6f.  
**Root journal:** e7c0dbbca3a36e7e908d7ce97571dc92bac57e45.  
**Current Run:** 51399952849 / job 158816395671.  
**Request commit:** d774064393133616e1478f5c00a5c140e91e859f.

RETRY-8 has passed the host-control step, owner request/ancestry validation, QEMU install, real runner KVM preflight and full source/SDK/VM input preparation. Its OpenIndiana guest step is IN PROGRESS.

This is the first run using the corrected prepared local action ./.gpu-vm, produced by prepare_a01.py -> prepare.py::machine(), which patches the pinned AnyVM builder to 2.1.6. Job-log retrieval currently returns a transient BlobNotFound while the job runs. Builder version, guest package FMRI and native build result have therefore not yet been observed in this run.

Next evidence to verify from the guest:
1. AnyVM BUILDER_VERSION 2.1.6;
2. guest ONBld FMRI .23356;
3. GCC 14.3.0-oi-4 and required onbld tools;
4. gate SDK installation from pinned gate commit c893fd03ad;
5. actual A0 dmake compile/link with logs and object/dependency inventories;
6. A0 independent inspection PASS before A1.
Then verify A1, post-VM KVM and final sealing. No native PASS is yet claimed.

Run #7 exact root cause is documented in GPU-RUN012-RUN7-VM-BUILDER-MISMATCH-RU.md; its evidence index is gpu-n150/evidence/run012/51395923925/README.md. Older runs remain immutable.

**Native A0/A1:** NOT YET PASS. **Driver runtime/load/attach:** NOT RUN. **Display/2D, 3D, Mesa, video decode:** NOT TESTED. **Physical CHUWI:** NOT TESTED.
---

# GPU-RUN012 · CURRENT STATE — Run #7 root cause corrected; RETRY-8 source preparation active · 2026-12-23 22:58 +0500

**Verified remote HEAD before this journal update:** 1949ae146a589625df34af26faa3c206c541fa77.  
**Latest request:** RETRY-8 / attempt 9, commit d774064393133616e1478f5c00a5c140e91e859f, approved parent 66634d6b877d49b117276215b6b5a43120d5d4f1.  
**Actions Run #8:** https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51399952849, job 158816395671.

## Run #7 — precise failure and correction

Run #7 (51395923925; request 22e356825f08e8f5a395ed59f68e333ccae14633) passed all host suites, owner request validation, QEMU install, actual KVM preflight (API 12, QMP enabled/present) and pinned source/VM input preparation. The VM actually booted OpenIndiana Hipster 2026.10 x86_64, but guest identity failed before compilation.

The guest log showed onbld FMRI .23349. Root cause was not the pinned qcow2 bytes: the workflow directly invoked stock vmactions/openindiana-vm@b066..., which uses AnyVM BUILDER_VERSION 2.1.5. The established build pipeline first generates a local .gpu-vm from that pinned action and patches its conf to the reviewed AnyVM builder 2.1.6. Run #7 bypassed this generated launcher. Matched successful A0-R06 evidence from Run 50152252293 used --builder 2.1.6 and reported onbld .23356. The decompressed qcow2 hash in R06 and Run #7 matches exactly: 9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82. Historical ONBld package snapshot digest from R06: 3d7df320ab6be7d41acaa632e2af980b312cf7b1cba3e68b53c8fce058640ee7.

The fix therefore restores the locally prepared .gpu-vm workflow action and the .23356 identity pin; it does not lower the qualified toolchain floor or change source pins. Regression coverage asserts the workflow calls ./.gpu-vm, prepare_a01 invokes common.machine("A1-R01"), prepare.py replaces 2.1.5 with pins.json release 2.1.6, and the guest requires onbld .23356.

Published code commits:
- 6914c197d081c2d03c700041a2a2a4f36fbc9b12 — workflow uses prepared local AnyVM action, token='' and pinned builder configuration.
- 956b33fcd766e81e0506cc3ebf3d3b4a222411ee — guest ONBld FMRI restored to .23356.
- 0233580b911f46a9860460ee92e50adf66036c91 — shared contract constant .23356.
- 4ca19c9d2f5e38aac7d382bb05b339b5ce160f6f — regression for prepared builder and image/package consistency.

Run #7 artifacts:
- Evidence ID 17690420812, SHA-256 82d101059b4d7a223db424e06ca039db462726e9d167597e7738b29ad0da3fa8; ZIP/internal manifest verified.
- Outputs ID 17690081490, SHA-256 48896674c76b9d38c6088f75eef56982fa1e87eb93307624451c7b1ca7006995; only status/checksum metadata, no native ELF/object output.

## Run #8 live status

At last verified poll: checkout PASS; host-control step PASS; owner request validation PASS; QEMU package installation PASS; actual KVM preflight PASS. Source/SDK full input verification is IN PROGRESS; OpenIndiana guest step has not yet started. A job-log endpoint temporarily returned BlobNotFound while the job was still active; no guest-builder version or build result is asserted yet.

Do not create a duplicate RETRY-8 request. Monitor run 51399952849 / job 158816395671. Next proof must include AnyVM BUILDER_VERSION 2.1.6 and guest ONBld FMRI .23356 before running the native build.

**Native A0/A1:** NOT RUN as of this checkpoint. **ELF/CTF and OI .o/.d:** NOT RUN. **Module load/attach:** NOT RUN. **RUN013, display/2D, 3D, Mesa, video decode, physical CHUWI:** NOT TESTED.
---

# GPU-RUN012 — CURRENT STATE: Run #7 guest ONBld pin failure; RETRY-8 prepared — 2026-12-23 22:50 +0500

Run #7 request commit: 22e356825f08e8f5a395ed59f68e333ccae14633.
Actions Run: 51395923925; job 158802376298.
Latest source/workflow commit: 3957ee0e923338313f18e0e730891dc7800de822.
Root journal: fd0b314d6d2bcec004878a653823b0856a254ff5.

## Verified Run #7 result

Host suites passed: QMP 6/6; A01 contracts 15/15; collector 1/1; linker 3/3; Rust trace 2/2; object/dependency 9/9; inspector 4/4; sealing 2/2. Request ancestry/pin validation and source preparation passed. QEMU installation and runner KVM API 12 / QMP enabled-present preflight passed. qemu-guard.jsonl records the actual guest-launch command with accel=kvm accepted. The post-VM KVM verifier was skipped after the guest command failed.

The OpenIndiana 202610 guest reached guest-identity, reported amd64, 4 CPU and 8192 MiB. Required tool-path checks passed, including dmake, GCC 14.3.0, GCC 10 and onbld ELF/CTF utilities. The phase exited 1 because guest_a01.sh expected ONBld FMRI 23356 but the pinned qcow2 contains ONBld FMRI 23349. This was the sole failing gate. No Gate SDK build, guest Rust setup, UAPI/facade step, dmake, compilation or linking was invoked. Runtime kernel was illumos-336772c3cc; target source gate remains c893fd03ad8b8be59f62b9f3a1573835ff5b1b67. Runtime ABI remains UNVERIFIED.

## Evidence

Evidence artifact 17690420812; SHA-256 82d101059b4d7a223db424e06ca039db462726e9d167597e7738b29ad0da3fa8; all 36 internal checksum entries passed.
Outputs artifact 17690081490; SHA-256 48896674c76b9d38c6088f75eef56982fa1e87eb93307624451c7b1ca7006995.
Guest image SHA-256 9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82.

## Published correction

Guest preflight now requires the exact ONBld FMRI prefix 23349 supplied by the fixed 202610 qcow2, records pkg info, kernel/release, GCC 14 / GCC 10, dmake and linker versions, and SHA-256 for compiler/linker/dmake/onbld tools. Required executable paths and GCC 14.3.0 remain enforced. Target SDK generation remains pinned to gate source c893fd03ad. Runtime guest kernel is separately recorded and its ABI is not certified.

A01 contract tests now check the ONBld guest FMRI pin, tool SHA manifest recording and separation of running kernel identity from target Gate source pin.

## Next request

Current contract is RETRY-8 / logical attempt 9. Request path: gpu-n150/ci/requests/run012-a01-retry-8.json. approved_head must equal the exact parent of the one-file request commit. The request commit message must not contain a CI-skip marker. RETRY-7 and older request files remain immutable.

After Run #8, inspect guest identity/toolchain, Gate SDK build, UAPI/facade, A0 sequential dmake/link, independent A0 acceptance before A1, .o/.d, ELF/CTF, link maps and Rust trace. No native A0/A1 has passed yet.

A0/A1, driver install/load/attach, RUN013, display/2D, 3D, Mesa/OpenGL, hardware video decode and physical CHUWI remain NOT RUN / NOT TESTED.
---

# GPU-RUN012 · CURRENT STATE — RETRY-7 guest operation active · 2026-12-23 22:39 +0500

**Request commit:** 22e356825f08e8f5a395ed59f68e333ccae14633.  
**Actions Run:** 51395923925.  
**Job:** 158802376298.  
**Root journal checkpoint:** 96a28262336e2646cba9240a228e39e2a60a0c86.

Run #7 completed host controls, request/ancestry validation, QEMU install, actual KVM gate and the full pinned-source/SDK/VM-input preparation step. The OpenIndiana guest action is now IN PROGRESS.

The host suite and source preparation have only preliminary step-level PASS evidence until final logs/artifact are available. The next required evidence is:
- guest distro/release and toolchain confirmation;
- A0 native dmake compile/link output and exit code;
- A0 collector and independent ELF/CTF/object/dependency/link map inspection;
- A1 native compile/link and independent inspection;
- actual VM KVM verification;
- final seal and checksummed artifacts.

Do not mark native qualification PASS until the independent inspector and seal pass. Do not mark runtime or driver functionality from a build result.

Next action: monitor the existing Run #7 job; do not launch another request while it is active. After completion, record artifact hashes and exact stage results, then continue from A0/A1 or repair the first real failure.
---

# GPU-RUN012 · CURRENT STATE — RETRY-7 ready after Run #6 test correction · 2026-12-23 22:32 +0500

**Source/test checkpoint:** 7c3246cf3e19e98741b6e2bcc327357724045ad0.  
**Latest branch checkpoint before journal:** 5a38d8f62c9e8e75ec68454c200d7601147222e9.  
**Root journal checkpoint:** c70a61b366e95b1ea602657622742b9a4d1a6768.

Run #6 / 51394843909 / job 158798662431: KVM protocol 6/6 PASS; contract suite 14/15 PASS. The single failure was a stale source-text assertion expecting direct JSON list/tuple equality. The normalizer itself passed its positive JSON round-trip and negative mismatch cases. The test now checks for stage_pair_manifests_match(receipt.get("manifests")) while preserving Cargo-vendor → stage_pair → checkout cleanup ordering.

RETRY-7 / logical attempt 8 is prepared in code:
- request path gpu-n150/ci/requests/run012-a01-retry-7.json;
- ID RUN012-A01-OWNER-GO-RETRY-7;
- approved_head must equal the exact parent of the new one-file request commit;
- immutable template and workflow trigger are published.

No RETRY-7 request commit has yet been created. The next step is to re-check branch HEAD and create only that request file with a commit message free of CI-skip markers. Verify the associated run's head SHA, test steps, source preparation and KVM result. Native A0/A1 and all later qualification remain NOT RUN.

---
# GPU-RUN012 · CURRENT STATE — RETRY-7 prepared after stale assertion · 2026-12-23 22:31 +0500

**Source head:** 7c3246cf3e19e98741b6e2bcc327357724045ad0.  
**Root journal:** 5c21a7287660d969dcc363168e143faae8d77755.

Run #6 (51394843909) failed in A01 contract tests. KVM protocol controls 6/6 PASS; contract suite 14/15 PASS. The stage_pair normalizer JSON regression itself passed. Only test_stage_pair_runs_after_locked_vendor_and_before_checkout_removal used an obsolete assertion on removed direct manifest equality.

The test now asserts stage_pair_manifests_match(receipt.get("manifests")) while preserving source staging order. Current contract advanced to RETRY-7 / attempt 8 with a matching template and workflow trigger.

Next: create an immutable request-only commit with approved_head equal to its exact parent and no CI-skip marker. Re-run the host suite; then expect source preparation to verify the exact stage_pair A0/A1 file counts and manifest hashes without list/tuple false rejection.

No OpenIndiana guest or native build occurred in Run #6. All A0/A1, ELF/CTF, driver load/attach, RUN013, display/2D, 3D, Mesa, video decode and physical CHUWI stages remain NOT RUN / NOT TESTED.
---
# GPU-RUN012 · CURRENT STATE — Run #6 stale static assertion · 2026-12-23 22:29 +0500

**RETRY-6 request commit:** 34745d2be5de0dcd3b04d6ea8d5563ee9f70cdc8.  
**Actions Run #6:** 51394843909 / job 158798662431.  
**Status:** host-controls failure; no QEMU/KVM request validation or VM.

QMP/KVM host tests passed 6/6. A01 contract suite ran 15 tests, 14 passed. The JSON stage_pair normalizer regression passed all of its positive and negative checks. One old test still asserted that prepare_a01.py contained the removed direct tuple/list equality expression. Actual prepare code already calls stage_pair_manifests_match(receipt.get("manifests")). Replace only the obsolete test assertion; keep the vendor → stage_pair → checkout cleanup sequencing assertions.

The downloaded Run #6 artifact 17687059182 has SHA-256 fa5f4772296a956afe3139570b40f29e561b99eab13a8b024baf1f38edfe756c; all internal checksums pass.

Next: update the stale assertion; publish the fix and journals; then use a new immutable RETRY-7 / attempt 8 request with a non-skipped commit message and exact approved parent. RETRY-6 remains immutable.

No guest, A0/A1, native ELF/CTF, driver load/attach, RUN013 or physical CHUWI test occurred.---

# GPU-RUN012 · CURRENT STATE — Run #5 manifest type fix and RETRY-6 · 2026-12-23 22:26 +0500

**Source fix head:** 4b87cbb20e6a73cf3981be1eeef1e633c4a90132.  
**Root journal:** 848903666540c554705da998014e52380c213b5f.

Run #5 (51393329976) passed all host suites, owner request validation, QEMU install and the actual KVM gate. KVM API 12, KVM-only QEMU smoke and QMP enabled/present PASS. Preparation failed only because the JSON stage_pair receipt held list pairs while the expected table held tuple pairs; the measured file counts and manifest hashes were exact. No VM or native build started.

A strict stage_pair_manifests_match() now normalizes the JSON pair type and still rejects mismatched module sets, malformed arrays, boolean/non-integer counts, incorrect counts or digests. prepare_a01.py uses it. Regression tests cover exact JSON round-trip and wrong count/hash, missing key, extra key and invalid count type.

Current retry: RETRY-6 / attempt 7:
- request path gpu-n150/ci/requests/run012-a01-retry-6.json;
- ID RUN012-A01-OWNER-GO-RETRY-6;
- template request-templates/RUN012-A0-A1-RETRY-6.json;
- workflow trigger includes retry-6.

The next request-only commit will have approved_head equal to its exact parent and no [skip ci] / [ci skip] marker. After Actions, check all host suites and source preparation; only then should the guest start.

Artifact from Run #5: 17688317958, SHA-256 7e316c5c1deda81b1f7537fb4de5d225169457d456b65ca195b4480deec0087a. Its internal checksum manifest was independently verified.

Native OpenIndiana guest, A0, A1, ELF/CTF, actual dmake .o/.d generation, driver load/attach, RUN013, display/2D, 3D, Mesa, video decode and physical CHUWI all remain NOT RUN / NOT TESTED.
---
# GPU-RUN012 · CURRENT STATE — Run #5 KVM PASS / stage_pair manifest comparison defect · 2026-12-23 22:23 +0500

**Request commit:** c4324f73b2fa80aafbcb598e4981091b2c81afed.  
**Actions Run #5:** 51393329976 / job 158793386053.  
**Result:** FAIL_OR_INCOMPLETE in preparation step 8. The guest was skipped; no native build started.

## Passed in Run #5

- Host-control protocol tests: 6/6 PASS.
- A01 contract tests: 14/14 PASS.
- Collector fail-closed regression: 1/1 PASS.
- Linker map tests: 3/3 PASS.
- Rust trace tests: 2/2 PASS.
- Object/dependency tests: 9/9 PASS.
- Inspector object/dependency tests: 4/4 PASS.
- Evidence seal tests: 2/2 PASS.
- Python compilation, target tool presence checks and both shell syntax checks: step 4 PASS.
- Owner request validation: PASS.
- QEMU install: PASS.
- Actual runner KVM: PASS; API 12, KVM-only smoke and QMP enabled/present. TCG was forbidden.

## Preparation failure

The source stage_pair operation reported the expected A0 export (1579 files, SHA-256 7d4264031055360fe46de9985c59bb24cf76eb272d040b1207e8a87b9acf4893) and A1 export (1594 files, SHA-256 98383e0684c8213a5d175084bca3cc21dece667628683a66fc59fe924679b53d). Reverse replay returned the exact base DRM tree 5b76c9ffaa7515e765dc6e778c56b5c35d144f21.

prepare_a01.py then rejected receipt manifests because JSON parsing produces list pairs while the expected constant table uses tuple pairs. Counts and SHA values printed by stage_pair.py match the pinned values. Fix the data-shape comparison without weakening hashes or counts, and add tests for the correct JSON representation plus bad/missing/extra values.

## Evidence

Artifact 17688317958; ZIP SHA-256 7e316c5c1deda81b1f7537fb4de5d225169457d456b65ca195b4480deec0087a. Internal manifest verified. Run URL: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51393329976.

## Next step

Publish manifest normalizer, use it in prepare_a01.py, add unit regressions, update journals, then issue a new immutable RETRY-6 / attempt 7 request. The request commit must not carry a CI-skip marker. After preparation passes, continue to the real OpenIndiana guest and A0. The native .o/.d generator, ELF/CTF, VM build, driver load/attach and all display/3D/video/hardware milestones are NOT RUN.

---
# GPU-RUN012 · CURRENT STATE — RETRY-5 ready, RETRY-4 did not launch · 2026-12-23 22:16 +0500

**Source/test checkpoint:** 8e6ed66493d0e4294d799fd670fde4ccf2f6256e.  
**Root journal checkpoint:** 2b62410ac0c33e96e7fcc224fc39185936621e58.

RETRY-4 commit c05ea0961da13052d8a7239cbd576b630bebcd63 added only the required request file but the commit message contained [skip ci]. The exact SHA has no push-triggered workflow run. The request remains immutable and is recorded as NOT TRIGGERED.

The live contract has advanced to:
- request path: gpu-n150/ci/requests/run012-a01-retry-5.json;
- ID: RUN012-A01-OWNER-GO-RETRY-5;
- logical attempt: 6;
- approved_head: exact current remote HEAD at the new request commit.

The RETRY-5 template and dedicated workflow trigger have been published. The next request-only commit must not contain any CI-skip marker. Verify its Actions run by exact head SHA before any further action.

The corrected host tests and the added evidence-seal regression are NOT RUN until the next Actions request. Native OpenIndiana A0/A1 and all subsequent runtime/display/3D/video/hardware milestones remain NOT RUN / NOT TESTED.

---
# GPU-RUN012 · CURRENT STATE — RETRY-4 publication skipped by CI directive · 2026-12-23 22:15 +0500

**Remote source/request head:** c05ea0961da13052d8a7239cbd576b630bebcd63.  
**Journal checkpoint:** 5e2e97d438260135d079b28817128f8bfb606355.

RETRY-4 request commit is immutable and contains exactly one added path, gpu-n150/ci/requests/run012-a01-retry-4.json. Its commit message included [skip ci]. GitHub workflow-run lookup by that exact commit and push event returned no runs. Therefore no Actions workflow started; RETRY-4 is published but untriggered.

Next is RETRY-5 / logical attempt 6. Advance the request constants, add the matching pending template, add a dedicated trigger path, preserve all previous request files, then create the single-file request commit with approved_head equal to its exact parent. The request commit message must not contain any CI-skip directive. Confirm its workflow run exists by exact head SHA.

Host test correction and sealing tests remain pending their first Actions execution. Native guest, A0/A1, KVM, module runtime, RUN013, display/2D, 3D, Mesa, video decode and physical CHUWI are NOT RUN / NOT TESTED.

---
# GPU-RUN012 · CURRENT STATE — RETRY-4 host-suite checkpoint · 2026-12-23 22:13 +0500

**Source/test checkpoint:** a8d718ef3bedf74db856fdd1e58168f8de4cdad9.  
**Journal checkpoint:** 9c51f115fb9ed8ed21f02e65398ea0271a66bcf5.

## Run #4 failure and fix

Actions Run #4 51347852305 failed in host tests: QMP host protocol suite 6/6 PASS; A01 contract tests 10/11 PASS. The single failure read stale request-templates/RUN012-A0-A1-RETRY-2.json while the code/request had moved to RETRY-3 / attempt 4.

The regression test now derives the template number from REQUEST_ATTEMPT - 1 and asserts the exact contract path, ID, attempt, current template schema/pins/placeholders, full lowercase 40-hex approved_head, exact one-parent request ancestry, one-file addition, and nonexistence of the request path at its parent. The used RETRY-3 request is immutable.

## Published correction

- Contract now points at run012-a01-retry-4.json, ID RUN012-A01-OWNER-GO-RETRY-4, attempt 5.
- prepare_a01.py uses shared is_full_commit_sha().
- New template: request-templates/RUN012-A0-A1-RETRY-4.json, no live approval values.
- Dedicated workflow trigger includes only the newly added RETRY-4 request path in addition to prior one-shot paths.
- Added test_seal_a01.py: missing inspection acceptance must remain FAIL_OR_INCOMPLETE; explicit complete stage outcomes are required for PASS.
- Workflow host suite runs the sealing regression and includes it in Python compilation checks.

## Test status

NOT YET RUN for this correction. The current action will run QMP/KVM protocol tests, contract tests, collector tests, linker map tests, Rust trace tests, object/dependency tests, inspector tests, sealing tests, py_compile, command availability, Bash syntax and then request validation. Do not mark the suite PASS until Run #5 logs confirm every exit code.

## Next request

After this journal, add exactly one new request file:
- path gpu-n150/ci/requests/run012-a01-retry-4.json;
- request ID RUN012-A01-OWNER-GO-RETRY-4;
- attempt 5;
- approved_head equal to the exact parent of its request commit;
- all owner authorization fields and original pinned inputs unchanged.

The request commit must add no other path. Its push is the sole workflow trigger. Inspect Run #5 before any native build claim.

**Qualification:** KVM on actual runner, OpenIndiana guest, A0, A1, ELF/CTF, .o/.d, load/attach, RUN013, display/2D, 3D, Mesa, video decode and physical CHUWI all remain NOT RUN / NOT TESTED.
---

# GPU-RUN012 · CURRENT STATE — live recovery of RETRY-3 fixture mismatch · 2026-12-23 22:13 +0500

**Source base:** `9f02c7bae0116d35b829ed41f7c5e9e6673a8723`.  
**Journal checkpoint:** `306f8796717206f4a66687f0ce36022c564762e6`.  
**Last Actions result:** Run #4 `51347852305`, job `158635465479`, failed only at the stale request fixture in A01 contract tests. KVM protocol tests 6/6 PASS; contract suite 10/11 PASS. QEMU installation, runner KVM, input prep, guest and native build skipped.

**Cause:** test reads RETRY-2 template but constants and actual consumed request are RETRY-3 / attempt 4. No production/native defect was shown. Consumed requests remain immutable.

**Current operation:** revise contract regression coverage, synchronize fixture/template with constants, and prepare new immutable RETRY-4 / attempt 5. Existing source pin data, stage-pair proof and legacy replay request must remain unchanged.

**Next gate:** all host suites, Python/shell syntax, workflow trigger validation and request contract checks. Then an independent request-only RETRY-4 commit; monitor its Actions Run before claiming actual KVM or native work.

**Native A0/A1:** NOT RUN. **VM runtime:** NOT RUN. **RUN013:** NOT RUN. **2D/3D/video/hardware:** NOT TESTED.

---

# GPU-RUN012 · CURRENT STATE — RUN #4 fixture mismatch · 2026-12-23 21:05 +0500

**Remote source checkpoint:** `9f02c7bae0116d35b829ed41f7c5e9e6673a8723` (current source/request commit; parent `8d92ed0b9550fb88356a16a64718f6506f0623de`). The authorized branch matched this commit exactly at recovery start.

**Latest Actions:** Run #4 / `51347852305` / attempt 1 / job `158635465479`. FAILURE in host tests. QEMU/KVM host controls 6/6 PASS; contract suite 10/11 PASS. One failed test:
`test_retry_uses_a_fresh_one_shot_path_and_monotonic_attempt`.

**Cause:** test file loaded `request-templates/RUN012-A0-A1-RETRY-2.json` while active `a01_contracts.py` and the consumed immutable request use RETRY-3 and logical attempt 4. Assertion compared RETRY-2 to RETRY-3. Fix the fixture/test, not the contract constants and not the used request. Run #4 never reached QEMU install, KVM, source staging, OpenIndiana VM or native build.

**Artifact:** `17668347917`; size 2,935 bytes; SHA-256 `b65f216f062b599f97f535757723256268b8277e00ea8690a96f1d62808aeb1b`. ZIP and internal checksum manifest verified. Sealed result `FAIL_OR_INCOMPLETE`; KVM, prepare, VM, acceptance skipped; no ELF/CTF outputs.

**Next:** add regression coverage around the active `REQUEST_PATH/REQUEST_ID/REQUEST_ATTEMPT`, template and pin consistency, full SHA `approved_head`, one-shot ancestry and immutable consumed requests. Run all host checks and validate workflow before publication. Publish source/test fix and journal without triggering a VM. Then create a new request-only RETRY-4 / attempt 5 commit with `approved_head` equal to its exact parent. The prior requests remain immutable.

**Qualification matrix:** SOURCE/A0-A1 scripts: published; QEMU/KVM against actual runner: NOT RUN in Run #4; OpenIndiana guest: NOT RUN; native A0/A1: NOT RUN; module install/load/attach: NOT RUN; RUN013: NOT RUN; display/2D, 3D, Mesa/OpenGL, video decode and physical CHUWI: NOT TESTED.

**Safety:** preserve VT-d/DMA, EFI/DMAR/RMRR, PCI ownership/lease, GGTT/PPGTT, submission/retirement, quarantine, boot and recovery. No safety gate may be skipped to obtain a PASS.

---

# GPU-RUN012 · CURRENT STATE — RUN #3 RUNNER APT REFRESH · 2026-12-23

**Latest workflow/contract fix:** `20bf0d07eef361cf10e2a2b5aed9d45209a608ab` (parent `92ea35dd5fac9f75f44a6e63f604537b770a46cd`).  
**Actions Run #3:** [51346625027](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51346625027) — host controls and request validation PASS; QEMU package installation FAIL due stale apt indices and 404 package URLs.  
**Status:** retry-3 request path is prepared; request not yet triggered; native A0/A1 NOT RUN.

## Run #3 precise outcome

The runner completed checkout, evidence initialization, all host-side controls, object/dependency tests, QMP protocol tests, and exact owner request validation. During QEMU runtime installation, apt selected old noble-updates package versions ending `0ubuntu1.18`, but the remote package URLs returned HTTP 404. Installation exited 100. The job stopped before KVM preflight, input preparation, guest VM, A0 or A1. Partial evidence artifact `17668406473`, ZIP SHA-256 `84bd1455a0e0e883a5922fbbeed43504940aa06cbdb43b0473f31c4c379685ed`.

## Published repair

The dedicated workflow now explicitly refreshes apt metadata before installing QEMU:
- `apt-get update -y -q -o Acquire::Retries=3`;
- `apt-get install -y -q -o Acquire::Retries=3 --no-install-recommends`.

A regression in `test_a01_contracts.py` asserts apt update is ordered before install. The retry request path, ID and logical attempt are now:
- `gpu-n150/ci/requests/run012-a01-retry-3.json`;
- `RUN012-A01-OWNER-GO-RETRY-3`;
- attempt `4`.

The request is still a single-file commit, its approved head must equal its exact parent, and the Actions run must be attempt 1. Previous requests remain immutable.

## Qualification status

| Gate | Result |
|---|---|
| Host controls and request validation | PASS in Run #3 |
| QEMU runtime package install | FAIL in Run #3 (stale apt metadata / 404) |
| KVM/QMP against real QEMU | NOT RUN |
| Pinned source/SDK preparation | NOT RUN |
| OpenIndiana guest | NOT RUN |
| Native A0 / A1 | NOT RUN |
| Native dmake-generated `.o/.d` | NOT RUN |
| ELF / CTF / linker map acceptance | NOT RUN |
| Module install/load/attach | NOT RUN |
| RUN013 / physical CHUWI | NOT RUN |

The next attempt must prove QEMU install, actual KVM access and QMP enabled/present. No TCG fallback is allowed. Only after KVM and input preparation pass may OpenIndiana start. A0 must be inspected before A1 is attempted.

# GPU-RUN012 · CURRENT STATE — CHECKOUT/EVIDENCE ORDER FIX · 2026-12-23

**Latest workflow/source fix:** `fe605d85fec6eb05d7dcdd209afb6498d6b88c2e` (parent `8787a2875d2a01a05f37d06911b9f5785078eb30`).  
**Actions Run #2:** [51345329824](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51345329824) — QMP host tests 6/6 PASS, then workflow failed before remaining host controls because the evidence directory was removed by checkout clean.  
**Status:** fix published; retry-2 request pending; native A0/A1 NOT RUN.

## Run #2 precise failure

Checkout step used `clean: true`. The workflow had created `evidence/` before checkout; checkout removed it. The next step's first pipeline failed at `tee: evidence/host-control-tests.log: No such file or directory`. The QMP test script itself completed 6/6 PASS. The following test suites, request validation, QEMU, KVM and VM did not run. Partial evidence artifact ID `17668430560`, ZIP SHA-256 `2910abb0585da7197e6a06ac668a686bf4be37f9e1e07737799b868f68182544`.

Fix moved initialisation after checkout and added a regression check requiring exact step order. This prevents a repeated evidence-loss failure.

## Verification

| Check | Result | Scope |
|---|---:|---|
| Local Python unit suite | 36/36 PASS | Debian host only |
| Python compile | PASS | Local host |
| Both guest scripts `bash -n` | PASS | Syntax only |
| Workflow YAML, trigger and step order | PASS | Static parsing |
| Actions Run #2 QMP tests | 6/6 PASS | GitHub host; Unix socket fake-peer protocol |
| Remaining Actions host suites | NOT RUN | Step stopped at missing evidence path |
| KVM/QMP against real QEMU | NOT RUN | Next Actions attempt |
| OpenIndiana A0/A1 | NOT RUN | Native guest required |

## Retry sequence

The original request and retry-1 remain immutable and consumed. Current source validator expects retry-2:
- path: `gpu-n150/ci/requests/run012-a01-retry-2.json`;
- request ID: `RUN012-A01-OWNER-GO-RETRY-2`;
- logical attempt: `3`;
- parent: exact approved source+journal HEAD of the retry request commit;
- GitHub Actions `run_attempt`: must still be `1`.

The workflow trigger now includes the original request, retry-1 and retry-2 paths. A request commit must add exactly one new request file; no request is edited, overwritten or rerun.

## Remaining qualification state

No actual KVM preflight, QEMU VM, OpenIndiana guest, target dmake dependency generation, native A0/A1 ELF or CTF, module installation/load/attach, RUN013 or physical CHUWI test has occurred. Host success does not imply native qualification. TCG remains strictly forbidden.

# GPU-RUN012 · CURRENT STATE — FIRST A0/A1 WORKFLOW FAILURE AND FIX · 2026-12-23

**Latest code/CI fix:** `9d615254a1b9da8396151294027bcc585981d120` (parent `e674924a330fd93380b383a365e4bba5b002afec`).  
**First A0/A1 workflow run:** [51343716847](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51343716847), conclusion FAILURE in host QMP protocol test.  
**Status:** host fix published; retry request not yet published; A0/A1 native build still NOT RUN.

## Run #1 diagnosis

The job completed checkout and host-control tests. Five of six tests passed; `test_qmp_query_reads_real_protocol_exchange_and_requires_kvm` failed because the server thread remained alive after the QMP client function returned. The job-level seal correctly returned `FAIL_OR_INCOMPLETE` and uploaded a partial evidence archive (artifact ID `17666709096`; SHA-256 `24c3deb6f6bc5da58535a2b60277f67ae5c56753e4a22e64d8710b5406da3837`).

No request validation, QEMU installation, KVM test, guest boot, dmake or native compilation occurred in that run.

Root cause was resource lifetime: Python's `socket.makefile()` retains a reference to the underlying descriptor. Closing only the socket object left the server-side reader blocked. The fix explicitly closes the stream, then the socket, in `qmp_query_kvm()`'s `finally`.

## Fix verification

| Check | Result | Scope |
|---|---:|---|
| QMP protocol tests | 6/6 PASS | Local host; fake Unix QMP peer |
| Full Python unit suite | 36/36 PASS | Local Debian host only |
| Python `py_compile` | PASS | Local host |
| Guest shell scripts `bash -n` | PASS | Syntax only |
| Workflow YAML/trigger parse | PASS | Static only |
| Real QEMU QMP/KVM | NOT RUN | Actions gate pending |
| OpenIndiana A0/A1 | NOT RUN | Native guest pending |
| RUN013 / CHUWI | NOT RUN | Later stages |

The real Unix-socket protocol regression is meaningful for socket lifecycle but is not evidence that QEMU/KVM exists or works on the Actions runner.

## Immutable retry handling

The first request `gpu-n150/ci/requests/run012-a01.json` remains in history and is never edited or replayed. The corrected validator now points to a new path `gpu-n150/ci/requests/run012-a01-retry-1.json`, with request ID `RUN012-A01-OWNER-GO-RETRY-1` and logical request attempt `2`. A separate request commit will add exactly that one file; its `approved_head` must equal the commit's only parent. `github.run_attempt` must be `1`, so a GitHub Actions rerun remains forbidden. The new path is included in the dedicated workflow trigger.

The legacy REPLAY file `gpu-n150/ci/request.json` remains blob `e7178cc6425da1f333ecab381a3562a550268ef4`; the legacy workflow is unchanged.

## Next gate

Publish the journal and then publish the separate retry request. Verify the new run is attached to the request commit. If host controls pass, the next blocker is actual runner KVM access. The workflow must never silently use TCG. Only after KVM and SDK/source preparation gates pass can it start the OpenIndiana guest and proceed with sequential A0 then A1. Native build, load/attach, RUN013 and physical hardware results remain NOT TESTED.

# GPU-RUN012 · CURRENT STATE — A0/A1 WORKFLOW INTEGRATION · 2026-12-23

**Remote branch at this update:** `agent/oi-intel-n150-gpu`  
**Published source/workflow commit:** `6a5dba8c7f7d151af95d81742c72aa9c9d9a293f` (parent `12ca18aed641160c3749c2f8a59008b0ce043a8a`)  
**Owner-provided baseline:** `9bebefe0669ec758d509ce9955def8caf52d5bdd` — already an ancestor; three owner-order journal commits were preserved before this integration.  
**Decision:** proceed under the new Project Owner order. No force-push, reset, workflow execution or target-driver operation occurred in this publication commit.

## Delivered in the integration commit

24 new files were published with Git blob IDs verified against the locally computed manifest. The set includes:
- `.github/workflows/oi-intel-n150-gpu-a0-a1.yml`;
- `collect_a01.py`, `inspect_a01.py`, `seal_a01.py`, `prepare_a01.py`, `stage_pair.py`;
- `object_dep_pairs.py` and separate collector/inspector regression suites;
- `ld_capture.py`, Rust source/archive trace, pinned SDK gate and guest A0/A1 build scripts;
- request template and review/recovery documentation.

The recovery patch was never applied to the branch head. It was applied to the v3 package staging copy exactly as instructed. The resulting 10 recovery files were compared against the companion recovery ZIP.

## Host verification

| Check | Result | Scope |
|---|---:|---|
| Python unit tests | 35/35 PASS | Debian host only |
| Python `py_compile` | PASS | Debian host only |
| `bash -n gate_sdk_a01.sh` | PASS | Syntax only |
| `bash -n guest_a01.sh` | PASS | Syntax only |
| Workflow YAML/structure | PASS | Static parsing only |
| Actual OI dmake `.o/.d` generation | NOT RUN | Native guest required |
| Real linker map / ELF / CTF | NOT RUN | Native guest required |
| A0 / A1 | NOT RUN | Native guest required |
| KVM/QMP in Actions | NOT RUN | Actions request not yet triggered |
| Guest module install/load/attach | NOT RUN | Later gate |
| RUN013 / CHUWI hardware | NOT RUN | Later gate |

The host test set covers fail-closed partial collection, explicit tool failures, mandatory SDK/provider records, one-to-one sibling `.o/.d` checks, duplicate/missing/orphan/empty/symlink cases, exact linker object argv versus inventory, and KVM/QMP protocol validation. It does not prove that native dmake actually emits the dependency files on OpenIndiana. That must be checked in A0.

## Workflow/KVM corrections

The v3 workflow referenced missing `./.gpu-vm`; this was replaced with the immutable vmactions action pin `b0669479e0325a25198dc7ed2a4b6089e98f91b3`. Workflow trigger is isolated to the separate request path `gpu-n150/ci/requests/run012-a01.json`; ordinary source publication does not launch a build. Legacy REPLAY request and workflow are unchanged.

KVM is fail-closed:
1. `/dev/kvm` must exist and be usable;
2. KVM ioctl API must be v12;
3. a KVM-only QEMU smoke launch must succeed;
4. QMP `query-kvm` must report `enabled=true` and `present=true`;
5. the actual OpenIndiana VM launch must pass the guarded QEMU wrapper with explicit KVM;
6. post-run verification checks the QEMU binary hash and rejects TCG or unrecognized launch arguments.

Historical runner evidence remains a strong warning: #63 `50748654368` used TCG because `/dev/kvm` was not writable; #58 `50674426561` failed with KVM permission denied. New RUN012 A0/A1 must stop at preflight if runner KVM is unavailable.

## Current execution environment and exact status

The interactive container is Debian 13 x86_64 and does not have `/dev/kvm`, QEMU, OpenIndiana guest image, `dmake`, onbld `elfdump/ctfconvert/ctfdump/ctfmerge` or required Rust toolchain. It is not being used as a substitute build environment.

**No native build, OpenIndiana VM, Actions run, guest driver load/attach, RUN013, or physical CHUWI test has yet occurred.** A0/A1 qualification is still pending. No A0/A1 PASS is claimed.

## Next controlled steps

1. Publish this journal update, preserving historical records.
2. Add `gpu-n150/ci/requests/run012-a01.json` in a separate request-only commit. Set `approved_head` to its exact parent commit and use authorization values `GO-A0-A1-CI-ONE-SHOT`, `GO-PRIVATE-GATE-UTS-PROTO-INSTALL`, `GO-PUBLIC-ACTIONS-ARTIFACTS`.
3. Confirm the dedicated workflow run was created from that request commit. Review KVM preflight evidence before trusting any guest result.
4. Require A0 to complete and be independently inspected before considering A1. Check real dmake-generated `.o/.d`, linker argv/maps, SDK/provider hashes, native ELF, symbols and CTF.
5. Attempt RUN013 only after native gates and recovery/safety prerequisites pass. Driver module load/attach is not a functional PASS; target-device behavior must be observed separately.

# GPU-RUN012 — CURRENT RESTORATION CHECKPOINT · 2026-12-22

> **Уточнение 23.12.2026.** [Проверка исходных архивов и полного checkout](../evidence/run012/expert-baseline-recheck.txt) заменяет прежние статусы ниже. C07 PASS для полного RUN011, включая проверку records11. C08 BLOCKED только в части сквозной квалификации RUN012. Восстановлены входы RUN011, совпали данные consumer, DERIVED и отчёт ABI. C12 PASS для CLI R12-K02/J02 из полного checkout fdf2e00e. C13 FAIL. C15 имеет [сверку исторических экспортов и релокаций](../evidence/run012/adln-elf-baseline.txt), текущие runtime ABI и private layouts UNVERIFIED. [Текущий журнал](../../GPU-STATE.md).

## Историческая запись

**Latest source-code commit:** `bdfa87eeca8a791b8830a53b36e01ca29acbc436` (parent `6ce56cb52c301a2cbeefac5f278d264f0a845369`; tree `c0aef35b5d3651a3adb3a6c69d17fb0992c5e373`)  
**Audit starting branch HEAD:** `4395fd50084c6b61ae8388e52818276d3dfefaa2` (parent `9a4de2126f05f0a72824d019e7cef57de124bdb9`; tree `b49c86bff884333da2f7187484cf874d1e2e575c`)  
**Follow-up publication 1:** `e658444160868c355a1aa23703f8d9242c807737` (parent `4395fd50084c6b61ae8388e52818276d3dfefaa2`; tree `19a1e44006424134b6e6702c6b1128b656b7f236`)  
**Follow-up publication 2:** `052d6144350c244ac059eb55f422ed6cd65ce4bb` (parent `e658444160868c355a1aa23703f8d9242c807737`; tree `51bcd773cf8f4c3e4bfeb1095160942d74df99a6`)  
**Branch:** `agent/oi-intel-n150-gpu`  
**Repository:** `Cadiocto/WhateverXe-MiniBook-X-N150`  
**Status:** OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED

This separates the latest source-code checkpoint from later journal-only commits. The branch started this order at `4395fd50084c6b61ae8388e52818276d3dfefaa2` and advanced fast-forward through `e658444160868c355a1aa23703f8d9242c807737` to `052d6144350c244ac059eb55f422ed6cd65ce4bb`; the final journal reconciliation is a further fast-forward child of that verified checkpoint.

## Confirmed publication sequence after original recovery HEAD

- `46bc5b8944657231d241b8cfb84124f9067d1d67` — journal/current-state checkpoint.
- `f750f687d45e4fdff2943c0ec77a7caa821f1f0c` — published PCI resource parser, ranges parser, tests and corrected runners.
- `2c226c7d7764c01ed8acd4b7ff840bad8bd1f476` — published framebuffer PTE preflight/rollback model, tests and runner.
- `c6048ee218363af460f4ee3352bc0350b1e2f09d` — published production patch 0005 and patch-series README update.
- `435d8b23fb03de9295b824298be43d9636cacea9` — audited PCI reserved/relocation flags, corrected 0004/0005 parity, and changed framebuffer hold/PTE transaction order with new regressions.
- `8888ffbcf975b2f1589d6d6d2327337afedf4b4c` — documented the source audit and blockers.
- `6ce56cb52c301a2cbeefac5f278d264f0a845369` — corrected the current-state journal to the published source blobs and BLOCKED test status.
- `bdfa87eeca8a791b8830a53b36e01ca29acbc436` — latest source-code commit: rejected invalid PCI config tuple flags and restricted unknown prefetchability to proven native rootnex identity provenance.
- `9a4de2126f05f0a72824d019e7cef57de124bdb9` — journal-only commit after the source checkpoint.
- `4395fd50084c6b61ae8388e52818276d3dfefaa2` — branch/documentation checkpoint at follow-up start.
- `e658444160868c355a1aa23703f8d9242c807737` — first follow-up publication; initial archive draft superseded.
- `052d6144350c244ac059eb55f422ed6cd65ce4bb` — corrected source bundle/checksum sidecar and journal reconciliation.

## Published new source and test blobs

| File | Git blob SHA-1 |
|---|---|
| `gpu-n150/memory/adln_pci_resources.c` | `227911e637b81888a887910cca441d8e4eb5a41e` |
| `gpu-n150/memory/adln_pci_resources.h` | `4b3e244123a462fd3fe36ffd86f70b535b2d9393` |
| `gpu-n150/memory/adln_pci_ranges.c` | `0e49985656a11b86016b590c3ba50d9e6dcea8bb` |
| `gpu-n150/memory/adln_pci_ranges.h` | `9b96fbfa198e2b329b077fd31964b5d4b54d939d` |
| `gpu-n150/memory/adln_framebuffer_preserve.c` | `0487efd640675daa22732a8b327fae6988d155d4` |
| `gpu-n150/memory/adln_framebuffer_preserve.h` | `58db8a73dfa7cfa416cdb1dbdb4af17dd208aa55` |
| `gpu-n150/tests/adln_pci_resources_test.c` | `33ebef641925dc0b7419ccb9fec81c02312d7beb` |
| `gpu-n150/tests/adln_pci_ranges_test.c` | `84871e3199faf5f1ce9099e631915d37d961817b` |
| `gpu-n150/tests/adln_framebuffer_preserve_test.c` | `5e94cfb79aaa9dac367f8db3f934b4d9029019ce` |
| `gpu-n150/patches/0004-adln-amd64-pa-inventory.patch` | `3250e293978d1f5bb2196c640307444a17f086ab` |
| `gpu-n150/patches/0005-adln-pci-resources-ranges-framebuffer-preserve.patch` | `e13e5c5bc166d8cc3d5277a007b3b6888645711e` |

Corrected runner blobs and README blob are recorded in the root `GPU-STATE.md` checkpoint and the patch-series README. All published source/test/patch blobs listed above were fetched back from GitHub and matched the intended blob SHAs. `gpu-n150/ci/request.json` was re-read and remains `e7178cc6425da1f333ecab381a3562a550268ef4`.

## Host regression status after audit commit — BLOCKED / NOT RUN

The 83/83 PCI-resource, 69/69 ranges/nexus, and 151/151 framebuffer counts above are results from the pre-audit source blobs. They are historical and do not qualify source commit 435d8b23fb03de9295b824298be43d9636cacea9. New regression assertions were added for reserved PCI phys.hi bits, relocation parity, I/O-prefetch rejection, hold-before-PTE ordering, hold rollback, unknown PTE flags, and unknown hold-mask bits. However, the final GCC C99 and UBSan suites were not executed. The working environment has GCC 14.2.0 but no local project checkout; local GitHub access failed DNS resolution. No test count or exit code is claimed for the final blobs.

**Obsolete intermediate history:** 47,022-byte patch `db93824d6e58f5b858bd8a2c5d9a79bf898e9995` and 48,743-byte patch `d44c9beaf3564160a6348f23d2ada5799d262369` were superseded. **Current final patch 0005:** 49,008 bytes, blob `e13e5c5bc166d8cc3d5277a007b3b6888645711e`. All six added production-file bodies were compared to GitHub project mirrors byte-for-byte, 6/6 exact after the final trust-boundary refinement. Final patch parse/stat/apply/reverse was not rerun in this environment, and full pinned upstream checkout application is not proven.

## Still blocked

- All production patches 0001–0005 remain inactive; no active call site, Makefile/build wiring, probe/attach or device runtime.
- Owner CPU physical address width remains UNKNOWN. PA-width source research is closed; do not redo it or substitute DMA/PPGTT values.
- No real N150 PCI property/nexus capture or independent expected-resource manifest verification.
- Framebuffer helper uses only a supplied PTE callback and synthetic fake PTEs; no real GGTT PTE reader or actual resource ownership.
- GGTT BAR devmap cache policy, VMA ref/dup/partial unmap, suspend/resume and detach/revoke/surprise-removal lifetimes are not solved.
- Full 0001→0005 patch application against a complete pinned upstream worktree is not proven.
- Full RUN012/verify12, C12 full CLI, C13 RELRO, runtime ABI/private layout and real Rust two-GemCore test remain unresolved as separately documented.

## Immediate next gate

1. Verify and run the six-case sequential host bundle at `gpu-n150/qualification/GPU-RUN012-OFFLINE-HOST-BUNDLE.zip`; retain all `results/` stdout/stderr logs and exit codes.
2. Run current-byte `git apply --stat`, `--check`, apply, mirror byte comparison, reverse-check and reverse for 0004/0005 in a disposable local fixture; then attempt full 0001–0005 apply only against the complete exact pinned upstream checkout. FULL APPLY remains NOT PROVEN until then.
3. Keep the PCI manifest, native-rootnex ancestry, PA width, real GGTT PTE reader, DMA-to-CPU-PA translation and framebuffer hold implementation BLOCKED.
4. Keep target build/runtime/hardware, Rust two-GemCore test, DDI/devmap lifecycle and all RUN013 work prohibited.
No active driver call path, Makefile/build wiring, probe/attach, aliases/ID table or Gen12 guard change is authorized.

**Non-negotiable constraints:** OFFLINE ONLY, Published HOLD, RUN013 prohibited; no Actions, replay, build, install/load, BE mutation, PCI alias/ID/probe/attach/Gen12 change, firmware/panel/DSI/backlight/power operation, physical PTE/MMIO read, framebuffer takeover or hardware test. Preserve ROTFB Build #12, AX101, Wi-Fi Tray/API77, touchpad, USB, BE, macOS and unrelated project state.

---

## Archived earlier checkpoint

The original independently restored checkpoint `85f9d01d8793519916323e235729d2a94a07d02d` and its detailed forensic audit record follow unchanged for historical provenance.

# Архивный checkpoint GPU-RUN012 — исходный HEAD 85f9d01
**Срез:** 2026-12-22  
**Проект:** OI-Intel-N150 · CHUWI MiniBook X N150 · Intel ADL-N 8086:46D4  
**Repository:** `Cadiocto/WhateverXe-MiniBook-X-N150`  
**Branch:** `agent/oi-intel-n150-gpu`  
**Checkpoint HEAD:** `85f9d01d8793519916323e235729d2a94a07d02d`  
**Состояние публикации:** OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED

Этот документ — актуальная точка восстановления по GitHub. Он заменяет устаревшие статусы на начало корневого `GPU-STATE.md`, но не переписывает и не удаляет его исторический журнал. При расхождении датированных исторических записей с этим checkpoint действуют значения этого документа и более поздние проверенные коммиты.

## 1. Восстановление Git

На момент контрольной проверки GitHub API вернул:
- Branch HEAD: `85f9d01d8793519916323e235729d2a94a07d02d`.
- Parent текущего HEAD: `f5b95b14c40a3c4823123a25308a11eefd36241b`.
- Recursive tree: 1,432 entries, `truncated=false`.
- Последний commit: `Document PCI property and devmap DDI source contracts`, 2026-12-22T05:31:04Z.
- `GPU-STATE.md` blob: `96bcffaf8a20210102a4bbb9718ac5ce2428fb58`.
- `gpu-n150/ci/request.json` blob: `e7178cc6425da1f333ecab381a3562a550268ef4` — должен оставаться неизменным.
- Сравнение `73bcdfab1d48cec352115b69a2bf9ecbf20ecc11...85f9d01d8793519916323e235729d2a94a07d02d`: ahead 5, behind 0.
- В текущем tree до интеграции этого пакета parser/ranges/framebuffer modules не найдены.

Пять коммитов от audit HEAD к checkpoint, в хронологическом порядке:
1. `68b04f16d32b79bd579a90539b14ddc3ab953f93` — Integrate inactive ADL-N AMD64 PA and BAR code/tests.
2. `21c094fc5d88092a6beca04450c644bd049039f8` — Document ADL-N AMD64 PA and memory BAR preflight.
3. `f5b95b14c40a3c4823123a25308a11eefd36241b` — Add staged ADL-N AMD64 PA and BAR production patch 0004.
4. `74481f065343b011244ea83d4ff86454d4f0520d` — Preserve memory BAR prefetch attribute in PA inventory.
5. `85f9d01d8793519916323e235729d2a94a07d02d` — Document PCI property and devmap DDI source contracts.

Не применять reset/rebase/force push. Перед каждой публикацией перечитать текущий remote HEAD; использовать только GitHub API и обычный fast-forward с parent, равным проверенному HEAD.

## 2. Production patch series 0001–0004

Все четыре патча относятся к pinned read-only upstream `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`, tree `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`. Внешний upstream не изменять.

### 0001 — GEM reservation ownership guard
- Защищает API-инвариант: Reservation должна быть списана тем же `GemCore`, который её выдал; чужая Reservation отклоняется с `EINVAL`.
- Актуальный проверенный caller `new_backing()` резервирует и списывает в одном и том же GemCore. Достижимый cross-device misroute в этом caller не доказан; патч — defensive API guard, а не доказанное исправление реально достижимого дефекта caller.
- Историческая Python/source regression: 9/9. Это не Rust unit test.
- Настоящий тест с двумя живыми GemCore не выполнен: `rustc`/`cargo` отсутствуют; GemCore зависит от kernel/DDI инфраструктуры. Не заменять Python reference test заявлением о Rust PASS.

### 0002 — stolen-memory decoder / framebuffer interval guard
- Неактивные helpers читают GGC 0x50 и BSM DWORD 0xc0/0xc4, проверяют кодирование/границы/переполнения.
- Interval guard различает GGTT aperture, физический framebuffer, stolen interval и BAR inventory; не читает реальные GGTT PTE.
- Исторический host regression: 58/58 (строгий GCC C99). Не target build, не PTE validation и не framebuffer takeover.

### 0003 — LinuxKPI PCI-config adapter
- Неактивный adapter использует `pci_read_config_word()` для GGC и `pci_read_config_dword()` для двух BSM DWORD.
- Сохраняет accessor error semantics; не имеет active caller/probe/attach.
- Исторический host mock regression: 21/21. Не DDI target test и не hardware read.

### 0004 — AMD64 PA input / BAR inventory
- Опубликованы project mirrors `gpu-n150/memory/adln_amd64_pa.c/.h`, `adln_bar_inventory.c/.h`, тест и runner; production diff `gpu-n150/patches/0004-adln-amd64-pa-inventory.patch`.
- PA width — только явный вход; проверяется граница и необязательный independently observed highest PFN. Число PA bits для owner boot остаётся UNKNOWN. Исследование источников ширины закрыто; не повторять и не подменять DMA/PPGTT/BAR bits.
- BAR inventory принимает уже переведённые в CPU physical address ranges; parser свойств PCI и bus-to-CPU translation в 0004 отсутствуют.
- `prefetchable` сохранён и валидируется как 0/1 отдельным коммитом `74481f0...`.
- Audit 73bcdfab: 454/454 обычный host run и 454/454 UBSan. После prefetch revision локальная рабочая проверка сообщала 455/455; эти результаты — host-only, не target build/runtime/hardware.

Patch 0001–0004 не подключают ADL-N к active PCI probe/attach, не добавляют Makefile/build wiring, не меняют PCI aliases/ID table и не снимают Gen12 guard.

## 3. Проверки независимого аудита на точном HEAD 73bcdfab

Предыдущий независимый audit ZIP, включённый как reference в owner handoff:
- inner archive SHA-256: `8e19151082792c2ff88cc760547d4e72ebc7af6a471765f769415ee101ca1aa9`, CRC PASS;
- повторно проверены manifest contents audit package; сам архив содержит 30 entries;
- аудит относится к source HEAD `73bcdfab1d48cec352115b69a2bf9ecbf20ecc11`, не к повторному запуску на текущем HEAD.

Результаты, прямо указанные в независимом отчёте:
- ADL-N source list: 12/12;
- project source suite: 138/138;
- pinned OpenIndiana source: 68/68;
- pinned DRM source: 3/3;
- RUN012: 27/27;
- Actions contract checks: 10/10;
- replay-request: 7/7;
- seal diagnostics: 3/3;
- stolen-memory/framebuffer guard: 58/58;
- PCI config adapter: 21/21;
- PA/BAR candidate: 454/454 GCC и 454/454 UBSan.
Эти группы проверяют выбранные точные файлы/source contracts и не являются полным target build или runtime qualification.

Сохранить historical outcomes:
- C12 PASS только для узкого byte-exact link-output subgate: 4,958 bytes, SHA-256 `2ab7c40545161085d555a44eea551002df43db3166e5edeb834f6fa26d3a5af5`; полный C12 CLI не повышать до PASS без exact full-checkout rerun.
- C13 RELRO FAIL.
- C07/C08 не повышать на основании одного восстановления RUN011 ZIP; full verify12.py не запускался до PASS.
- runtime ABI и private layouts остаются UNVERIFIED.
- Historical RUN012 attempt 6 (26 tests) не переписывать и не смешивать с отдельными audit-группами.
- C12 link output subgate и любые другие host-only результаты не подтверждают Intel hardware acceleration.

## 4. Local candidate bundle — точная проверка

Candidate archive присутствует в рабочей среде и проверен по байтам:
- File: `OI-Intel-N150-LOCAL-C-HOST-CANDIDATES-2026-12-22.zip`.
- Size: **33,670 bytes**.
- SHA-256: `4cfdb4ea2c942f4d625c00cad4c8bdb3d8a8eb0f362c4777823aa76160b6fc92`.
- Git blob SHA-1, рассчитанный строго как SHA1(`"blob " + decimal_length + NUL + bytes`): `236d75d3941b1b87410bbc98bb52ab027e30a120`. Это вычисленный object ID для этих байтов; сам ZIP не добавлялся как Git blob в project branch.
- ZIP CRC: PASS (`testzip() == None`).
- 30 ZIP entries: 25 regular files + 5 directory entries.
- Внутреннего `SHA256SUMS`/manifest в candidate ZIP нет. Поэтому archive integrity и file extraction проверены, но не заявляется проверка отсутствующего внутреннего manifest.
- README и host-regression log изучены; 25 файлов перечислены в handoff package.

Git object IDs, рассчитанные локально из точных байтов для **новых локальных кандидатов** (на момент этого checkpoint ещё не опубликованы):
| Файл в candidate | Git blob SHA-1 |
|---|---|
| `adln_pci_resources.c` | `f30440538fcbb8202ef06d65c75d2826b5bd9043` |
| `adln_pci_resources.h` | `7b1058e6d555fd9e5e98bcf6d991b147c19ca7d4` |
| `adln_pci_ranges.c` | `1e4ca2331367f457199b5c93914a50e799b5ba24` |
| `adln_pci_ranges.h` | `9b96fbfa198e2b329b077fd31964b5d4b54d939d` |
| `adln_framebuffer_preserve.c` | `d90c90b3ca595b97d1e4779611985a679b8aba6b` |
| `adln_framebuffer_preserve.h` | `c48fc4e53ae5e7ee136c434d397ea8c98c9a9648` |
| `tests/adln_pci_resources_test.c` | `1aa8ae5c9cf597559135c61b7580ad1de44f8be7` |
| `tests/adln_pci_ranges_test.c` | `596b867506a419a2f1ea45596e140e9994331327` |
| `tests/adln_framebuffer_preserve_test.c` | `7f3ef09f5a3785ee7e02bd5d1833986c4a65db34` |

Candidate ZIP additionally contains four already-published dependency copies. They must not overwrite remote files:
- Exact matches: `adln_stolen_memory.c` blob `6a9db0bb40f4b1823cd1667b427aade51a0c3ffc`; `adln_bar_inventory.c` `76bd0e5e7bcfc308121e765cdea3a7040ffabf7a`; `adln_bar_inventory.h` `88d5ec06216d3df71245bcd1551fcc52663edc46`; `tests/adln_amd64_pa_test.c` `b5d008600dfbcf41751782a2b31a3c4d72941e99`.
- Stale/nonmatching candidate copies: `adln_amd64_pa.c/.h`, `adln_illumos_pci_config_adapter.c/.h`, `adln_stolen_memory.h`. The current branch versions are newer and are authoritative. Do not copy these candidate versions into project tree.
- The PA bundle runner is local auxiliary material; the existing remote PA runner and sources remain authoritative.

### Candidate host tests performed during this continuation
The three new suites were compiled directly with the intended strict C99 flags and source paths corrected (the archive's three parser/ranges/framebuffer shell runners incorrectly resolve source files inside `tests/` although sources are one directory above):
- PCI reg/assigned-addresses parser: GCC strict 83/83; UBSan 83/83.
- PCI ranges/nexus composition: GCC strict 69/69; UBSan 69/69.
- framebuffer PTE/rollback model: GCC strict 123/123; UBSan 123/123.
- Candidate PA/BAR dependency snapshot: 455/455 GCC strict and UBSan. Some PA/adapter/header copies in this bundle are stale versus current remote; do not treat this as a fresh qualification of current branch PA sources.
These checks are local synthetic host tests. No target build, module load, device attach, actual GGTT PTE read, framebuffer takeover or hardware test occurred.

## 5. Current implementation boundary / unresolved blockers

- `adln_pci_resources`, `adln_pci_ranges`, and `adln_framebuffer_preserve` are **not present in GitHub at checkpoint HEAD**. They exist only in the verified local candidate ZIP and temporary extracted work area.
- Three candidate test runners for parser/ranges/framebuffer have incorrect relative source paths and must be fixed before publication.
- Framebuffer helper is a synthetic callback/ownership model. It does not read actual GGTT PTEs, acquire actual DDI/GEM resources or establish the true cache type. Expected memory type and PTE source are caller-provided.
- PCI parser requires independently sourced expected BAR masks/counts and verified translation windows. It does not itself authenticate the caller's independent manifest or the parent-nexus provenance flag.
- Range composition is source-model code; no actual N150 PCI properties were captured in this run.
- GGTT BAR devmap is not implemented. Cache policy, pending mapping references, dup/partial munmap state, suspend/resume, revoke, surprise-removal and detach lifetime remain unresolved. Do not map the BAR while cache policy is unproven.
- Patch 0005 does not yet exist at checkpoint. Its boundary is new, inactive parser/ranges/framebuffer source/header files only; no Makefile/build wiring or caller/probe/attach.
- Full 0001→0005 apply/reverse against complete pinned upstream worktree is not proven. Sparse new-file fixtures and patch syntax checks must not be described as a full upstream checkout.
- Real two-GemCore Rust accounting test remains blocked by unavailable toolchain and DDI fixture.
- Full RUN012/verify12.py remains not accepted; C07/C08/C12/C13 statuses above stay as recorded.

## 6. Exact next step and completion conditions

**Next stage: integrate real parser/ranges sources and tests, then framebuffer rollback.**

Stage A — parser/ranges:
1. Re-read remote branch HEAD; only continue if based on the latest branch.
2. Add only new `adln_pci_resources.c/.h` and `adln_pci_ranges.c/.h` under `gpu-n150/memory/`.
3. Add their two tests under `gpu-n150/tests/`; publish corrected test runners under the same directory.
4. Keep current published PA/BAR, adapter and stolen-memory dependency files unchanged.
5. Run direct strict GCC C99 and UBSan commands using the current remote dependency contents; expected 83/83 and 69/69 with zero failures.
6. Publish one ordinary fast-forward commit; check each Git blob by GitHub readback and confirm new branch HEAD + unchanged request.json.

Stage B — framebuffer rollback:
1. Review and harden hold-state reuse so a second acquire/prepare cannot erase ownership of previously acquired holds.
2. Add the source/header, synthetic PTE/rollback test and corrected runner.
3. Test strict GCC C99 + UBSan; expected baseline 123/123 plus explicit state-reuse coverage.
4. Publish as a separate fast-forward commit and read back.

Stage C — production patch 0005:
1. Create a unified patch adding the six new inactive production files under `usr/src/uts/intel/io/i915n/illumos/`, with dependencies on patch 0002/0004, preserving current source APIs.
2. Verify patch syntax, exact file bytes, apply/reverse in a disposable new-file fixture; do not claim a full upstream tree apply.
3. Update `gpu-n150/patches/README.md`, publish patch and tests/metadata in a separate commit and read back.
4. Keep it inactive: no build source list/Makefile, PCI ID/alias, probe/attach, Gen12, device operation or hardware path changes.

**Completion requires** source modules, tests, patch 0005 and project journal published in GitHub; strict host suites pass and readback verifies exact intended bytes. It does **not** require or authorize target build/runtime/hardware qualification. OFFLINE ONLY, Published HOLD, RUN013 prohibited.

## 7. Unchanged constraints

- Only writable project branch: `agent/oi-intel-n150-gpu`.
- Only writable paths: `gpu-n150/**` and root `GPU-STATE.md`.
- `gpu-n150/ci/request.json` must stay at blob `e7178cc6425da1f333ecab381a3562a550268ef4`.
- No GitHub Actions, CI, RUN013, replay, target build, driver/module build/install/load/unload, BE create/mutate/activate, PCI alias/ID/probe/attach/Gen12 change, firmware/DSI/panel/backlight/power operation, physical PTE read, framebuffer takeover or hardware experiment.
- External upstream repositories are READ-ONLY.
- Preserve ROTFB Build #12, Wi-Fi AX101/Firmware API 77, Wi-Fi Tray, touchpad, USB, штатную графику/MATE, BE, macOS and all unrelated branches/projects.


## Post-publication source-level API compatibility check — 2026-12-22

After patch 0005 publication, the exact branch headers were fetched and checked against the symbols/types consumed by the new files:
- Patch 0002 mirror `gpu-n150/memory/adln_stolen_memory.h` blob `62d26d7e6543763a2de3e16af26229c23088484e` defines `enum adln_status` (including `ADLN_EINVAL`, `ADLN_EOVERFLOW`, `ADLN_ERANGE`, `ADLN_EOVERLAP`, `ADLN_ENOTCONTAINED`), `struct adln_range`, page size/alignment constants and `adln_range_validate()`. Resource/ranges/framebuffer sources use these existing names and signatures.
- Patch 0004 mirror `gpu-n150/memory/adln_bar_inventory.h` blob `88d5ec06216d3df71245bcd1551fcc52663edc46` defines `struct adln_memory_bar` with `slot`, `prefetchable` and `cpu` range members. The 0005 resource parser populates these exact fields for memory BAR entries.
- The 0004 header includes the pinned PA/config adapter header chain and the 0002 stolen-memory definitions; the 0005 include chain therefore follows patch order 0002 → 0004 → 0005.
- No enum, struct-member or called-prototype mismatch was found in the inspected source contracts. This is a read-only text/API compatibility review only, not a target/compiler build and not proof of actual N150 PCI properties.

The next gate is a separate offline integration review of the full staged 0001–0005 patch ordering and trust boundaries. No new caller/build integration is authorized by this review.

### Final trust-boundary refinement — bdfa87e

The final source commit added two more checks: the PCI config identity tuple rejects alias/prefetch/relocation/reserved resource flags; and a translation window with unknown prefetchability (-1) is accepted only when provenance is NATIVE_X86_ROOTNEX, not when it claims an ordinary RANGES mapping. Regression cases were added for invalid config tuple flags, RANGES/-1 rejection and explicitly native rootnex/-1 acceptance.

Final updated blobs:
- adln_pci_resources.c: 227911e637b81888a887910cca441d8e4eb5a41e
- tests/adln_pci_resources_test.c: 33ebef641925dc0b7419ccb9fec81c02312d7beb
- patch 0005: e13e5c5bc166d8cc3d5277a007b3b6888645711e (49,008 bytes).

Patch 0005 parity was rechecked after this refinement: all six production file bodies exactly match the six GitHub project mirrors. The final patch parser/apply/reverse commands and host GCC/UBSan tests remain NOT RUN in this environment. No new test counts or exit codes are claimed.


## GPU-RUN012 follow-up qualification — source-only bundle

Published source-only bundle: `gpu-n150/qualification/GPU-RUN012-OFFLINE-HOST-BUNDLE.zip` — 111,830 bytes, archive SHA-256 `c79d1ef0177f3a645d923bfcd41a9ed385be1f7e48fc228c896eed23e1b276f6`, Git blob SHA-1 `50f92c2d254a6a00e46e9dee4441e350a95118b7`. Sidecar `GPU-RUN012-OFFLINE-HOST-BUNDLE.zip.sha256` stores the same digest. It contains 17 source/header/test/original-runner files, a sequential six-case runner, README, per-file SOURCE-MANIFEST.tsv and SHA256SUMS. All 17 original Git blobs matched GitHub SHA-1 and recomputed Git blob SHA-1 during capture. The first archive draft `f073c86e7ee5de8239e1dbc0bf575ea7be2ce427` was superseded; use only the corrected archive identified above. Verified archive contents: 21 entries, all CRC checks valid, 19 manifest rows match Git blob SHA-1/SHA-256/size, 20 SHA256SUMS rows match, and external sidecar equals archive SHA-256.

The six final GCC C99/UBSan tests remain **NOT EXECUTED** in this environment. GCC 14.2.0 is present, but no project checkout is mounted and DNS resolution to GitHub failed. The bundle contains no fabricated output, test count or exit code. Historical 83/69/151 results remain historical only.

Current-byte patch 0004/0005 commands (`git apply --stat`, `--check`, apply, byte compare, reverse check/reverse) were **NOT EXECUTED**. Full 0001–0005 apply against the exact pinned full upstream checkout remains **NOT PROVEN**.

Framebuffer contract analysis: `gpu-n150/docs/GPU-RUN012-FRAMEBUFFER-API-CONTRACT.md`. The current six-hold API does not model pinned i915 object, page, VMA, fence and runtime-PM lifetime accurately. No caller or PTE reader was implemented.


Checksum correction note: do not use initial archive `f073c86e7ee5de8239e1dbc0bf575ea7be2ce427`. Corrected bundle: Git blob `50f92c2d254a6a00e46e9dee4441e350a95118b7`, archive SHA-256 `c79d1ef0177f3a645d923bfcd41a9ed385be1f7e48fc228c896eed23e1b276f6`; `SOURCE-MANIFEST.tsv` blob `13cead405d3db17226988a97c3c1811c29b1bbc6`; `SHA256SUMS` blob `56db79496899298d27fc8d5ea6f1c30bd7edfedd`. All 19 manifest rows and all 20 checksums were independently verified against readback ZIP. Original 17 source blobs were not changed.


## Stage A corrected retest and publication — 2026-12-22

The prior status note saying the final six host suites were NOT EXECUTED is superseded by this verified retest record. The sequential corrected retest completed 6/6 PASS, 756 checks, zero failures, and six exit codes 0 using GCC 14.2.0 with strict C99 and UBSan configurations.

Corrected test fixtures: adln_pci_resources_test.c blob a541ea18274073b3e56ecd40f7b4a9772ac34404; adln_pci_ranges_test.c blob f54f5411a04ed83ec88e46f94fc276a5e64023b1. Production parser code, framebuffer production helper and patches 0001–0005 were not changed.

Binary artifacts are published under gpu-n150/qualification/: GPU-RUN012-OFFLINE-HOST-BUNDLE-RETEST.zip (31,594 bytes, Git blob 35e4d26ed41e5178f3d618648164c3de55679fa8, SHA-256 7a97994dbbed885691c77a305ae9f51829584e3589083bb824aa70d7db9eb81b) and GPU-RUN012-STAGE-A-RESULTS-RETEST.zip (7,126 bytes, Git blob a684bbe59b32b6ba941da06e664140f65255bd2d, SHA-256 791e03bfc08faf982f201dcbc11e6666865149c17d01d4a2251a5bf257b5e545). Sidecars accompany both. These are native binary ZIP Git objects. Handoff: gpu-n150/docs/GPU-RUN012-STAGE-A-HANDOFF.md.

Stage A host retest and evidence publication are recorded. This does not constitute hardware qualification, target integration, framebuffer caller acceptance, or full GPU-RUN012 acceptance. Framebuffer API remains BLOCKED. RUN013 remains PROHIBITED. No CI was manually triggered; request.json remains unchanged at blob e7178cc6425da1f333ecab381a3562a550268ef4.

Current state: OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED.


---

# 23 декабря 2026 — новое распоряжение владельца: продолжать до рабочего драйвера

**Действующее решение:** все прежние операционные запреты OFFLINE ONLY / Published HOLD / RUN013 PROHIBITED superseded. Владелец прямо распорядился снять процессные ограничения и продолжать разработку до рабочего драйвера либо конкретного существенного технического результата. Все native builds и qualification выполняются на GitHub Actions runners, не на локальном Linux контейнере.

## Разрешённый путь

1. Восстановить A0/A1 из сохранённых review/recovery пакетов, reconcile с текущим checkout и опубликовать выделенный workflow.
2. Запустить на GitHub Actions настоящий OpenIndiana native build A0 → A1. Предпочитать runner с подтверждённым KVM; при недоступности — подобрать другой GitHub Actions runner либо выполнить ограниченный по времени QEMU/TCG OpenIndiana guest run. TCG допустим только как CPU emulation для настоящей OpenIndiana guest toolchain. Linux substitute build запрещён.
3. Устранить реальные ошибки `dmake`, `.o/.d`, Rust/FFI, linker maps, ELF/CTF/providers. Missing evidence всегда FAIL.
4. После A1 PASS провести независимый integration audit, затем перейти к следующему производственному slice: активная компоновка, build wiring, call path, затем RUN013+ по отдельному request/workflow.
5. После статических и native safety gates разрешена controlled hardware/runtime qualification на CHUWI MiniBook X N150 с заранее описанным rollback path.

## Что superseded

Старые исторические пункты «RUN013 PROHIBITED», «No Actions/CI», «No QEMU/VM», «No native build», «No hardware qualification» остаются как история предыдущего состояния, но больше не являются действующими ограничениями. Новое распоряжение владельца имеет приоритет.

## Неизменные инженерные инварианты

Не отключать VT-d/DMA isolation; не ослаблять EFI/DMAR/RMRR, PCI resources/lease, GGTT/PPGTT, submission/retirement или quarantine/failure containment. Не ломать touchpad, Wi-Fi, USB, boot/firmware и unrelated system state. Физические действия обратимы, с известным good boot и журналом rollback. Не называть драйвер рабочим, пока реальное устройство не привязано и ожидаемая функция не проверена без kernel fault/regression.

## Обязательный GitHub журнал на каждом шаге

Обновлять root `GPU-STATE.md`, этот `GPU-RUN012-CURRENT-STATE.md`, русскоязычный run report и `evidence/<run-family>/<run-id>/`; загружать checksummed Actions artifact. Фиксировать commit SHA, workflow/run URL, attempt, runner/guest, source pins, compiler/tool versions, все exit codes, полные stdout/stderr, `.o/.d` inventory, linker argv/maps, Rust source→archive→link trace, ELF/CTF/provider checks, итог PASS/FAIL и следующий шаг. Не ограничиваться зелёным статусом job.

**Handoff:** текущая ветка `agent/oi-intel-n150-gpu`, HEAD перед текущим journal commit `340b4c653e77ce581b5edd6aa44e655755ae8cf8`. Старый `gpu-n150/ci/request.json` (blob `e7178cc6425da1f333ecab381a3562a550268ef4`) и старый REPLAY workflow (blob `cb792bc08c68d24091f601f85575f8ecb953243d`) сохраняются без изменения; новые запуски используют отдельные request paths.

---

## LIVE CHECKPOINT — Run #9 guest active; RETRY-10 trigger gap found — 2026-12-23T20:34:16Z

- Branch before this checkpoint: `8793c51495a6caadec48351e5b6064cab5e25f4d` (confirmed identical to remote branch ref by compare API; ahead/behind 0).
- Run #9: `51420503137`; immutable request SHA `867f418083b807c0a9a2126585f8266f990debb1`; job `158887571367`.
- Latest job poll at 2026-12-23T20:34:16Z: job `in_progress`; guest step 9 `in_progress`; steps 1–8 success; steps 10–14 pending; Actions artifacts list empty.
- Retrieved guest log is 33,619,609 characters. Last available timestamp: `2026-12-23T20:29:56.5644991Z`. The tail contains active native A0 GCC compilation diagnostics from `i915_driver.c`; build completion, A0 link, A1 start and independent inspection are not yet evidenced.
- Host controls, owner request/ancestry validation, QEMU install, runner KVM preflight and pinned input preparation are PASS in this run.
- Run #9 immutable checkout is `867f418...`; it predates the new `A0 → independent guest gate → A1` sequence. Do not attribute the RETRY-10 gate to this run.
- No artifacts have been published; no artifact checksum verification is possible yet.
- Static check of current workflow `.github/workflows/oi-intel-n150-gpu-a0-a1.yml`: explicit push path allowlist currently ends at `run012-a01-retry-9.json`. Current `a01_contracts.py` still binds REQUEST_PATH/ID to RETRY-9 and REQUEST_ATTEMPT=10. A RETRY-10 request will not trigger until a new explicit workflow path, contract constants and retry-10 template are added. This is a preparation finding, not a workflow run.
- Current A0 inspector source SHA: `1fe3e10c898b9e52b5638151da3d560f965b971c`; guest sequence source SHA: `9235bbe2c8a72fb7ba2a92aa39d043c0242f6deb`; object/depfile checker SHA: `457e192ba7c0832c8973e0ca42619b69b4eecaeb`. The guest script text orders `build_one A0`, `A0-independent-gate`, then `build_one A1`; this implementation is not yet Actions-qualified.
- Next: continue polling this same run (no duplicate guest); on completion capture final job/steps/logs/artifacts, verify outer GitHub SHA-256 and every inner checksum, and only then publish exact RETRY-9 outcome. After reconciling any build failure, extend RETRY-10 path/contract/template/tests on this branch, then create a separate immutable request-only commit with `approved_head` equal to its exact parent. Do not launch until Run #9 is complete.
- Qualification status remains: native A0/A1 NOT PASS; load/attach NOT RUN; display/KMS/2D/3D/video decode NOT TESTED; physical CHUWI NOT TESTED.


---

## LIVE CHECKPOINT — A0 build complete; A1 native compilation active — 2026-12-23T20:36:49Z

- Branch remains exactly `46d4c4f05a1582b1efafc3a3613f60f4672d4cad` before this checkpoint (compare base/head: identical).
- Run #9 `51420503137`, request `867f418083b807c0a9a2126585f8266f990debb1`, job `158887571367` remains `in_progress`; current Actions step 9 is still the disposable OpenIndiana guest. Steps 1–8 PASS; post-VM KVM verification, final inspection, seal and artifact uploads are pending; current artifact list remains empty.
- Newest retrieved job log: 35,721,872 characters / 52,996 lines; last timestamp `2026-12-23T20:33:43.7162693Z`.
- Guest milestones in immutable Run #9 checkout:
  - A0 native build start: `20:26:10Z`.
  - A0 source manifest: PASS at `20:29:57Z`.
  - A0 Rust source → Cargo archive → drm_core link trace: PASS at `20:29:57Z`.
  - `A0-build-complete`: `20:29:57Z`.
  - `A1-build-start`: `20:29:57Z`.
  - A1 drm_core, linuxkpi, drm_helpers, drm_kms and i915n headless build phases reached their `*-all` commands; i915n display native GCC commands were still executing at the last log timestamp. No A1 build-complete marker yet.
- Rust installer emitted a `$HOME differs from euid-obtained home directory` diagnostic during toolchain setup at `19:45:42Z`; the same run later emitted successful A0 Rust archive/link trace and A0 build-complete. Retain the diagnostic in raw evidence; it is not being reclassified as a fatal failure without exit-code evidence.
- The guest source sequence in Run #9 still lacks the strict RETRY-10 A0-independent gate; this run built A1 after A0-build-complete. Do not treat A0 compilation/Rust trace as independent A0 acceptance.
- RETRY-10 is not yet created or launched. Trigger allowlist and attempt contract gap remain to be fixed only after Run #9 completes.
- Next: poll the existing guest, collect final step statuses and artifacts, verify artifact digests/checksums; then publish the exact Run #9 result and prepare RETRY-10 changes.
- Native A0/A1 acceptance remains NOT PASS; runtime, module load/attach, display/2D, Mesa/3D, VA-API and physical CHUWI remain NOT RUN / NOT TESTED.


---

## LIVE CHECKPOINT — Run #9 final failure classified; native depfile cause isolated — 2026-12-23T20:44:22Z

- Branch before this checkpoint: `bfd61fc7e31f3b98c0d2f2d4c1b69c07c113d04d`; remote branch compare reported identical.
- Run #9 `51420503137`, request `867f418083b807c0a9a2126585f8266f990debb1`, job `158887571367`: completed, conclusion FAILURE. Steps 1–8 PASS; VM guest step 9 failure after guest completion; KVM post-VM and host inspector skipped.
- Guest's own receipt: `guest-a01.exit = guest-a01-complete 0 2026-12-23T20:33:55Z`. The top-level VM/collection step is failure because `collect_a01.py` returned 1; `collect-a01.log` raises RuntimeError for failed object/dependency pair inventories in A0 and A1. This is not a compiler nonzero exit.
- A0 native build complete at `20:29:57Z`; A1 native build complete at `20:33:45Z`. Both source manifests and Rust archive/link traces passed; six module link maps per set passed. These are build-phase observations only; no independent guest/host ELF acceptance or VM KVM verification passed.
- Evidence artifact ID `17704726394`, 7,602,793 bytes, outer SHA-256 `6a9df10d6a292261a61b51f4be3b4a7b72183912bc37bb714669bd202eba6ea8`; local digest matches GitHub metadata; internal SHA256SUMS 288/288 checks PASS (289 ZIP entries including manifest).
- Outputs artifact ID `17704935905`, 208,457,468 bytes, outer SHA-256 `d7307ca5a3c84b3fc686119fb516e15d6f6aba7eae5a798da8b1027a51cdcec1`; local digest matches GitHub metadata. Inner manifest lists 2,293 files: 2,267 present and matching, 26 missing, zero mismatches. All 26 missing entries are Cargo .fingerprint JSON beneath hidden `.fingerprint/` directories, because workflow output upload left `include-hidden-files` false. This is an artifact-retention defect, not altered binaries.
- Strict `.o/.d` inventories: A0 536 objects / 491 depfiles / 491 pairs; A1 550 / 505 / 505; 45 missing dependency sidecars in each, zero orphan depfiles. Same 45 objects: 41 linuxkpi, 3 drm_helpers, 1 drm_core CTF.
- Read-only source review of pinned `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`: `usr/src/uts/Makefile.uts` defines `COMPILE.tu = $(COMPILE.c) $(BASENAME_CPPFLAG)...$(DEPFLAGS) $(@:%.o=%.d)`; shared `Makefile.rules` recipes use `$(COMPILE)`; top-level `all` executes nested make invocations for `flags` and `build-all`. The RETRY-9 shell command-line `COMPILE=$(COMPILE.tu)` and `DEPFLAGS=-MD -MF` were not retained by that nested child, so shared rules used default `COMPILE.c` with no `-MD -MF`. `drm_kms` and `i915n` define `COMPILE = $(COMPILE.tu)` in their makefiles, matching their complete depfile sets.
- Corrective implementation: after each module's existing `dmake setup`, invoke the actual final `build-all` target directly with `BUILD_STATE=.build`, `COMPILE=$(COMPILE.tu)`, and `DEPFLAGS=-MD -MF`. This preserves the generated configuration and `CHECK_FLAGS` guards while ensuring compiler dependency emission is part of the actual recipe, rather than relying on a parent variable lost by recursive make. Strict scanner remains unchanged.
- Second corrective implementation: set `include-hidden-files: true` only for the outputs artifact upload; add a host regression assertion scoped to that step.
- RETRY-10 has not been created or launched. No second VM is running. Next: implement these changes and regressions as WIP `[skip ci]` commits, add RETRY-10 contract/path/template, run host controls in the fresh one-shot request, then create one immutable request-only commit with exact-parent `approved_head`.
- Qualification: A0/A1 compile/link phases reached completion but are **NOT ACCEPTED**; runtime ABI UNVERIFIED; driver load/attach NOT RUN; display/KMS/2D/3D/VA-API NOT TESTED; physical CHUWI NOT TESTED.


---

## LIVE CHECKPOINT — RETRY-10 code fixes prepared; no request launched — 2026-12-23T20:45:59Z

- Branch before this checkpoint: `8db22633b191fbec3d89c6539f4d169067a66b55`; remote compare reports identical.
- Run #9 final outcome recorded: guest A0/A1 script exit 0, host collection exit 1. Strict scan found 45 missing compiler depfiles in each set; exact run, artifact IDs, outer digests and inner checksum disposition are in `GPU-RUN012-RETRY9-COLLECTOR-ROOT-CAUSE-2026-12-24-RU.md`.
- Source mechanism independently verified at pinned `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`: `Makefile.uts` defines `COMPILE.tu` with `DEPFLAGS` + output `.d`; `Makefile.rules` recipes invoke `$(COMPILE)`; the top-level `all` target re-invokes dmake for `build-all`, losing the parent command-line overrides. The `drm_kms` and `i915n` makefiles define `COMPILE = $(COMPILE.tu)`, consistent with the output evidence.
- Changed `gpu-n150/ci/guest_a01.sh` (blob `966493a65981418ace7033612cde5327828b5ba3`): each module setup is retained; compilation now invokes direct `dmake build-all BUILD_STATE=.build 'COMPILE=$(COMPILE.tu)' 'DEPFLAGS=-MD -MF'`. The A0 sequence remains: `build_one A0` → `inspect_a0_guest.py` → `build_one A1`. No source tree hashes or strict object/dependency rules were relaxed.
- Changed `gpu-n150/ci/test_a01_contracts.py` (blob `5eff3f5ac6ee8a3352db44265de88d2f11b74568`): regression requires both shared-module and i915n invocations to hit direct `build-all` with `BUILD_STATE=.build`, `COMPILE.tu`, `DEPFLAGS=-MD -MF`; it also requires hidden-file retention on the outputs artifact step.
- Changed workflow `.github/workflows/oi-intel-n150-gpu-a0-a1.yml` (blob `0dcecce607ba1fc210b7f43c573862a124ddbe92`): added explicit RETRY-10 push path and `include-hidden-files: true` only for `outputs/`.
- Changed `gpu-n150/ci/a01_contracts.py` (blob `6a6e24917b9709f6d31f3c9db19a5baaebab4c7a`): request path RETRY-10, request ID RETRY-10, attempt 11.
- Added retry template `gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-10.json` (blob `cfd1d9367e503ed5705cc2025632afa3d63c0f6f`); template retains explicit pending placeholders and is not a request.
- Static checks by GitHub read-back: branch equals `8db22633b191fbec3d89c6539f4d169067a66b55` before journal append; both direct build commands present; A0 inspector remains between A0 and A1; workflow trigger contains RETRY-9 and RETRY-10; output upload enables hidden files; contract IDs/path/attempt and template values are mutually consistent.
- Host unit tests have **not** yet executed in this environment; the first eligible execution is the RETRY-10 workflow host-control step. If a host test fails, workflow conditions prevent the guest step from starting.
- Next: write final pre-request checkpoint and prepare exactly one request commit, with `approved_head` equal to its exact parent. Then poll the unique Actions run, verify the host tests first, and confirm the A0 independent guest receipt is PASS before any A1 build command.
- RETRY-10 guest has not launched. No parallel OpenIndiana guest is running. Hardware/runtime stages remain untested.


---

## LIVE CHECKPOINT — RETRY-10 guest active after successful staging — 2026-12-23T20:51:02Z

- Immutable RETRY-10 request commit: `86a621e4bebf9f2cf1ef30c0c1e4249c7691e669`; exact approved parent: `6f1947169c5fc6bdd7f476680435b11427dec67e`.
- Run `51434382449`; job `158935265936`; run attempt 1; branch `agent/oi-intel-n150-gpu`.
- Latest Actions poll: steps 1–8 SUCCESS, including host controls/tests, request/owner authorization, QEMU runtime install, runner KVM preflight, and complete pinned source/VM input preparation. Step 9 (single disposable OpenIndiana amd64 guest) IN_PROGRESS. Post-VM KVM verification, independent host inspector, seal and artifact uploads remain PENDING. No artifacts yet.
- Active job logs are not yet exposed by GitHub API (job-log endpoint returns BlobNotFound while step 9 is active); no guest compilation or A0 gate PASS is claimed in this checkpoint.
- The guest runs from immutable request checkout `86a621e4bebf9f2cf1ef30c0c1e4249c7691e669`; this journal-only `[skip ci]` update does not alter that checkout or create another workflow run. Preparation's exact-parent and remote-ref validation completed successfully before guest launch.
- The RETRY-10 guest build commands target direct `dmake build-all BUILD_STATE=.build` with `COMPILE=$(COMPILE.tu)` and `DEPFLAGS=-MD -MF`; strict object/dependency pairing remains enabled.
- Required sequence remains A0 native build → independent in-guest A0 acceptance JSON PASS → only then A1 native build. No A1 pass is credited without this event order and report.
- Next: continue polling this run; on completion inspect the full guest log and the independently produced A0/A1 reports, verify actual KVM use, inspect all artifacts and checksums, and publish the exact outcome. If the run fails, do not relax any contract.
- Runtime module attach, display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain NOT TESTED.


---

## LIVE CHECKPOINT — Run #10 active; Gen12 early-failure PCI write hazard identified — 2026-12-23T20:57:15Z

- Run #10 / logical RETRY-10: `51434382449`; request SHA `86a621e4bebf9f2cf1ef30c0c1e4249c7691e669`; immutable `approved_head`/parent `6f1947169c5fc6bdd7f476680435b11427dec67e`; job `158935265936`.
- Last live Actions poll: steps 1–8 SUCCESS; single OpenIndiana guest step 9 IN_PROGRESS from `2026-12-23T20:49:25Z`; KVM post-verification, independent inspector, seal and artifact upload pending; no Run #10 artifacts yet. Active job log endpoint returns Azure `BlobNotFound` until logs are published; no guest build/gate result is claimed.
- Source-only P0 discovery against pinned `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`:
  - `usr/src/contrib/linux/include/drm/intel/pciids.h` maps PCI `0x46D4` through `INTEL_RPLS_IDS`.
  - `usr/src/contrib/linux/drivers/gpu/drm/i915/i915_pci.c` blob `82415af47d54088bb01e8eafc3079acf1c911dcb` assigns `INTEL_RPLS_IDS` to `adl_s_info`; `adl_s_info` uses `GEN12_FEATURES` and `INTEL_ALDERLAKE_S`.
  - `i915_driver.c` blob `95ff771ffc7d9b57022b2d70e24fba11ca31123b` checks illumos `GRAPHICS_VER < 6 || GRAPHICS_VER > 9` before early probe and rejects Gen12.
  - `usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c` blob `4db7e88cb24f92705c2c4cf1809e7347c1b350c4`: `pci_disable_device()` calls `pci_clear_master()`; `lkpi_pci_command()` writes PCI_COMMAND if its value changes. Thus the current Gen12 rejection path can clear bus-master state when it was already set. This is a source-level control-flow finding, not evidence that the branch has run on CHUWI.
- Safety decision: do not run attach/probe. Do not merely remove the Gen12 ban. Before any attach, Stage B must split pre-ownership rejection from post-ownership cleanup and prove the early failure path performs no PCI config writes, while separately implementing and reviewing safe PCI lease/resource ownership. Keep exact device allowlist, Gen12 support boundary and rollback constraints. No code change to this path has been made in RETRY-10.
- Current Run #10 guest checkout is immutable `86a621e4bebf9f2cf1ef30c0c1e4249c7691e669`; the branch journal changes are separate `[skip ci]` commits after step 8 validated the exact parent/ref. They do not alter this guest's checkout and do not trigger another run.
- Uploaded owner handoff ZIP `OI_Intel_N150_Coding_Agent_Handoff_2026-12-24(1).zip`: all 12 entries listed in `SHA256SUMS.txt` verified PASS.
- Next: finish Run #10 and inspect the A0 receipt before any A1 event; then verify host inspection, KVM, artifacts and checksums. Stage B starts from the PCI/Gen12 early-path fix plus closure of Rust object/callsite, runtime ABI/private CTF and DDI/devmap gaps. No physical hardware test has run.
- Qualification: A0/A1 NOT YET ACCEPTED; kernel runtime ABI UNVERIFIED; driver load/attach NOT RUN; display/KMS/2D/3D/VA-API NOT TESTED; physical CHUWI NOT TESTED.


---

## LIVE CORRECTION — PCI ID family mapping made exact — 2026-12-23T20:59:44Z

- Corrected the previous live report wording: `8086:46D4` is in `INTEL_ADLN_IDS`, not `INTEL_RPLS_IDS`.
- Exact pinned mapping: `INTEL_ADLN_IDS(INTEL_VGA_DEVICE, &adl_p_info)`; `adl_p_info = GEN12_FEATURES + INTEL_ALDERLAKE_P`, `ppgtt_size=48`, `dma_mask_size=39`.
- The Gen12 guard / early cleanup finding remains unchanged: `GRAPHICS_VER > 9` rejects it, and current `pci_disable_device()` can clear PCI_COMMAND_MASTER via config write. This remains source-level only.
- Run #10 remains one active guest `51434382449` / job `158935265936`; steps 1–8 PASS, step 9 IN PROGRESS, steps 10–14 PENDING, no artifacts. Do not start another guest.


---

## LIVE CHECKPOINT — display-console pre-probe boundary audited — 2026-12-23T21:03:03Z

- A1 compiles both i915n `headless` and `display` variants; only compile evidence, not attach or console takeover.
- Display variant calls `i915n_con_attach_early()` before `lkpi_pci_attach()`; failure invokes `i915n_con_attach_undo()`. The console selection predicate uses Intel vendor, BAR2 containing loader framebuffer, and a 32-bit RGB format, but no explicit ADL-N generation check in that predicate. Its BAR2 comment is scoped to Gen6–Gen9.5.
- The pinned Gate gfx_private attach sets `primary-controller` at attach; actual framebuffer mapping and shadow allocation happen only on VIS_DEVINIT; devmap routine is documented as not working. The intended undo precedes consconfig open, but this order requires explicit proof for N150 and must be part of next display gate.
- No target BAR2 or boot-fb values have been read; do not infer that the predicate matches N150. No real console/FB action is claimed.
- Run #10 remains one guest IN PROGRESS; no artifacts or A0/A1 results yet in latest poll. Keep the Gen12 no-attach safety boundary in place.


---

## LIVE CHECKPOINT — PCI Bus Master ownership/teardown P0 confirmed — 2026-12-23T21:10:40Z

- Pinned LKPI `struct pci_dev` has no `is_busmaster`/claim field. `pci_disable_device()` unconditionally reaches `pci_clear_master()`; command helper can write PCI_COMMAND_MASTER.
- The only i915 `pci_set_master()` is in `i915_driver_hw_probe()` after DMA/GGTT/memory-region setup. i915 early guard/create errors call `pci_disable_device()` before this set-master point, so they can alter a firmware-set bit if it is already set.
- Normal `i915_driver_remove()` calls `i915_driver_hw_remove()`, but neither it nor the helper calls `pci_disable_device()`/clear-master. `lkpi_pci_detach()` removes and frees LinuxKPI resources without clearing busmaster. Pinned Gate PCI nexus `pci_detach()` also does not write the child command register; suspend's `pci_post_suspend()` is separate.
- Finding is source-level and conditional for early path on target state; not tested on hardware. Successful remove lacks visible symmetric clear in the pinned source.
- P0 fix requirements and test matrix recorded in `gpu-n150/docs/GPU-RUN012-PCI-BUSMASTER-OWNERSHIP-AND-TEARDOWN-P0-2026-12-24-RU.md`. Design must track driver claim, preserve pre-existing firmware state before claim, clear only after all DMA-capable work is stopped, and block resource release/detach if clear is not confirmed. No simple guard widening or unchecked config write.
- Run #10 remains a single active guest `51434382449` / job `158935265936`, steps 1–8 PASS, step 9 IN PROGRESS; no artifacts yet. Its immutable checkout is unaffected by this `[skip ci]` journal update.


---

## LIVE CHECKPOINT — RETRY-11 OpenIndiana guest started — 2026-12-23T22:24:14Z

- Immutable request commit: `1af7fce33abed75dec3c77097d703f55cc31e894`; parent/approved_head: `d00aa65bdb032510c7a954e5385b6b81a4fe97d6`; logical attempt 12.
- Run `51451803844`; job `158994864997`; request checkout SHA remains immutable.
- Step 8 exact pinned source/VM preparation: SUCCESS. Step 9 (single disposable OpenIndiana amd64 guest) is now IN PROGRESS. Steps 10–14 (post-VM KVM, independent ELF/CTF inspector, seal and artifacts) remain PENDING.
- The guest must build A0 and emit a passing in-guest independent acceptance receipt before the first A1 build command. No A1 pass is assumed until this event sequence is verified from logs and receipt.
- There is exactly one active native guest for RETRY-11. The separate host-only workflow for the same commit, Run `51451803898`, completed SUCCESS and did not start a VM.
- Latest branch journal HEAD at checkpoint time: `625a80dd0a5f978d8d2d0f52290324443cc99336`. This is a separate `[skip ci]` journal update and does not change request checkout `1af7fce33abed75dec3c77097d703f55cc31e894`.
- No guest results or artifact hashes yet. Runtime/attach, display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain NOT TESTED.


---

## LIVE CHECKPOINT — common CTF overlay moved ahead of A0; RETRY-12 host gate prepared — 2026-12-24T10:23:13Z

- Branch before journal update: `fc57855d2244de8b033fe01f3e1d2957377a1e79`; remote branch compare identical. No local Git checkout exists in this execution container; there was no local worktree or dirty state to discard.
- Run #11 `51451803844` is final FAILURE at `A0-drm_core-all`; A1 did not start and independent A0 acceptance did not run. Host run `51451803898` remains SUCCESS with 51/51 tests. Detailed immutable evidence and hashes are preserved in `GPU-RUN012-RETRY11-CTF-PATCH-ORDER-ROOT-CAUSE-2026-12-24-RU.md`.
- CTF root cause: patch 0008 was applied after A0 export. A0 generated flags lacked `BASENAME_CPPFLAG` and `DEPFLAGS`; its GCC argv carried naked `"drm_facade_ctf"`. The CTF generator itself sources the CTF flags fragment from `gen-flags.sh`; this was a staging order defect, not an independently proven generator drop.
- `gpu-n150/ci/stage_pair.py` current blob `fb94d716f98103ab0db9d25dd6debd5155e61194`; SHA-256 `8a2a1569c71c8ae36585ef1169fbbb434f64e4fa8ef0aa026841dbbe4ed1c053`.
  - Common patch 0008 now applies to the index before A0 export. A0 tree `572a49a1f6603b0f3b3d0505800638da48401ef6`.
  - A0 stays 1579 files; exact manifest SHA-256 `46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1`. Independent comparison of old/new A0 manifests shows same 1579 paths and exactly one changed path: `usr/src/uts/common/io/drm/drm_core/ctf/flags.sh`.
  - A1-specific patches 0001–0007 and A1 inventory delta are then applied once. The existing final A1 tree `292fe8aa08455f31e5641fce7ca18dc7aed7b0b7` and 1594-file manifest `9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b` are still pinned; clean staging must re-prove them.
  - Each legacy transition tree is checked by temporarily reversing the common overlay, comparing the original pinned root, and reapplying the overlay. Reverse proof returns through A0 common tree and then pristine base.
  - Before applying A1, stage_pair runs the pinned `usr/src/tools/build/gen-flags.sh` against patched A0 and pristine baseline, extracts exact `COMPILE.c` / `COMPILE.tu` lines from pinned `Makefile.uts`, runs GNU make argv capture, requires one `-DKBUILD_BASENAME="drm_facade_ctf"`, exact `-MD -MF <target>.d`, no naked basename, and performs a real host GCC smoke. The unpatched baseline is the negative control and must reproduce the original missing `"drm_facade_ctf"` input diagnostic. Host compile is explicitly labelled `PASS_NON_NATIVE`; it is not OpenIndiana/CTF acceptance.
- `gpu-n150/ci/a01_contracts.py` now pins the stage_pair SHA, A0 tree and new A0 manifest; request contract is RETRY-12 / attempt 13. `prepare_a01.py` rejects a source receipt without the exact A0 tree and a PASS CTF flags/argv host receipt.
- `test_a01_contracts.py` now requires common CTF overlay before A0 export, generator/Makefile argv validation before A1, A0 new tree/manifest and exact script SHA. Existing object/dep, ELF/CTF and independent A0-before-A1 gates are retained.
- New template `gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-12.json` is present with exact current pins and pending approval placeholders. It is not an immutable request and has not triggered a native guest. Native workflow path explicitly includes only this new request path in addition to earlier immutable request paths.
- Host-only discovery workflow now asserts the new A0 tree/manifest, unchanged A1 tree/manifest, negative-control receipt and CTF host preflight receipt; it archives `ctf-flags-validation.json`. Its last commit still has `[skip ci]`; no host qualification run for these changes is claimed yet.
- Next: trigger exactly one host-only no-VM discovery run with the complete regression suite and clean pinned source staging. Fix any host/test/staging failure before preparing the immutable RETRY-12 request. Only after host PASS and exact remote parent verification create one request-only commit. Do not start a parallel guest.
- PCI Bus Master ownership/teardown remains unresolved P0. No load/attach/probe, GPU submission, display/KMS, 2D, 3D, VA-API or physical CHUWI test has run.


---

## LIVE CHECKPOINT — host-only Run #8 YAML syntax failure diagnosed and corrected — 2026-12-24T10:26:16Z

- Branch HEAD before this checkpoint: `4279c22d10dc3a075f2972717d952216d60dccb2`; no native request commit exists for RETRY-12.
- Host-only workflow run `51565000549`, push SHA `03f0b4508d37d2a9c936af3d80b2f5295a7971f5`, run number 8: conclusion FAILURE with `total_count=0` jobs and zero artifacts. This was a workflow-definition parse failure before any runner/host tests; no host test failure is attributed to it and no VM/guest was launched.
- Exact defect in `.github/workflows/oi-n150-stage-pair-discovery.yml`: first line of artifact `path: |` block was accidentally at column 0:
  `path: |\n${{ runner.temp }}/stage-pair-discovery/INPUTS.json`.
  It has been corrected to indent the first entry exactly like all subsequent paths.
- Workflow now contains a first job step `Validate workflow YAML before host qualification`, executing Ruby Psych `YAML.load_file(".github/workflows/oi-n150-stage-pair-discovery.yml")`. This parser step itself is reached only after GitHub accepts the workflow definition.
- Corrected workflow blob: `9c30023c83619f838983385f0f80a3c2832ba442`; remote read-back shows every artifact path (including `ctf-flags-validation.json`) indented beneath `path: |`.
- This checkpoint changes only host qualification workflow and journaling; it does not change A0/A1 source trees, stage_pair pins or immutable request contents. One subsequent non-skip workflow-only commit will trigger a fresh host-only no-VM run. No native request/guest is created.
- RETRY-12 contract remains ID `RUN012-A01-OWNER-GO-RETRY-12`, attempt 13, with `approved_head` pending exact future request parent. Host-only run must pass 51+ tests, generated flags/GCC argv positive+negative checks, source exports/manifests, A1 final tree and reverse proof before immutable native request.
- PCI Bus Master ownership/teardown remains unresolved P0; no physical attach/probe. Native A0/A1, runtime, KMS/display, 2D, Mesa/3D, VA-API and physical CHUWI remain unqualified.


---

## LIVE CHECKPOINT — host-only Run #9 reached tests; stale ONE-SHOT template digest fixed — 2026-12-24T10:28:24Z

- Branch HEAD before this checkpoint: `fa5ed610152a2fc7868a6bc56fb1f01d6fb515d3`.
- Host-only Run #9: [51565419171](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51565419171), push SHA `b74d8fb8010b76d99d34288065636ac94f77c549`, job `159370710209`; conclusion FAILURE. YAML parser step PASS; pinned DRM checkout PASS; KVM preflight 6/6 PASS; A01 contract suite Ran 24, 23 PASS / 1 FAIL. Failure is only stale `RUN012-A0-A1-ONE-SHOT.json` `stage_pair_sha256` still at old `b01c5704...`, while contract has new stage_pair SHA `8a2a1569...`. Stage-pair source staging did not run because `set -e` stopped after contract tests.
- Run #9 evidence artifact ID `17759393217`, 1791 bytes, SHA-256 `d2b4ad5cd7bb6728c4c51b2d869221f9049f71d2cd11bc5ee6886df3ba01ea99`; local file digest matches GitHub metadata. ZIP contains host-control tests (6/6 PASS) and A01 contracts (23/24); no stage_pair/CTF receipt, no source export and no native build occurred.
- Corrective file update: `gpu-n150/ci/request-templates/RUN012-A0-A1-ONE-SHOT.json` now carries `8a2a1569c71c8ae36585ef1169fbbb434f64e4fa8ef0aa026841dbbe4ed1c053`, exactly matching `a01_contracts.py`. This is a template, not an immutable request; it does not alter any historical request JSON.
- Workflow YAML failure from host Run #8 is fixed. Run #9 YAML preflight PASS confirms the parser step actually executed; no jobs=0 parse error remains.
- Next: trigger a new single host-only no-VM run and require the complete suite plus real pinned source-pair replay and exact generated CTF flags/argv checks. Do not prepare/launch RETRY-12 until that run reaches full PASS.
- RETRY-12 remains template only; request not committed. No OpenIndiana guest is active. PCI Bus Master P0 remains unresolved; physical attach/probe not run.


---

## LIVE CHECKPOINT — host Run #10: 51/51 PASS; CTF negative-control invocation corrected — 2026-12-24T10:32:34Z

- Branch HEAD before this checkpoint: `68bd2c29d045ca4d0bf582c1bb2346ccf46f27e6`.
- Host-only Run #10: [51565746840](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51565746840), push SHA `e34ce48ce5100df43b745e5cc05ff647209c0bd5`, job `159371837257`; FAILURE during CTF host preflight, before A1-specific replay; no VM/guest.
- All existing host suites passed: KVM controls 6/6, A01 contracts 24/24, partial collector 1/1, linker capture 3/3, Rust trace 2/2, object/dep pairs 9/9, independent object/dep inspector 4/4, seal 2/2 = **51/51 PASS**. YAML parser PASS, py_compile/bash -n/readelf/objdump checks PASS.
- Clean pinned source staging did apply the common CTF overlay and export A0: tree `572a49a1f6603b0f3b3d0505800638da48401ef6`; 1579 files; exact manifest SHA-256 `46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1`. Failure occurred after A0 export in negative-control GCC diagnostic check, before A1-specific patch replay; no A1 export/reverse proof in this run.
- Run #10 artifact ID `17759593570`, 74,069 bytes, SHA-256 `aa8ee90b067f89d9e7fe1f99963577afb5e401bd5d8e8b1b418b07a81271315f`; downloaded ZIP SHA matched. It contains A0.sha256 and all host suite logs; stage log records the A0 tree/manifest and precise negative-control fail.
- Primary diagnosis of negative-control false failure: host test did not preserve the real native `dmake build-all ... DEPFLAGS=-MD -MF` command-line override while generating baseline argv. A0 positive flags got the source-fragment values; baseline intentionally lacks `BASENAME_CPPFLAG`, but the native command supplies `DEPFLAGS` externally. The host negative control had omitted that override, so it was not an exact reproduction of the Run #11 command.
- Fix: `stage_pair.py` now passes `DEPFLAGS=-MD -MF` as a GNU make command-line variable in both positive and negative runs; it explicitly requires the negative argv to carry the `-MD/-MF <target>.d` sequence while lacking the basename define. It logs the exact negative argv, GCC return code and stderr before the final fail-closed assertion. This isolates only the naked basename.
- Updated stage_pair SHA-256 is `0f9ab0cc02ddd2fa7a1c305920812526bca6282b50bf560ef052c5bf1cae466b`; this digest is synchronized in `a01_contracts.py`, host regression, base ONE-SHOT template and RETRY-12 template. Read-back confirmed all four values identical.
- The checked-in test now asserts the native `DEPFLAGS=-MD -MF` override is passed to the exact make argv harness. A new host-only run is required; no native request/guest has been created.
- Next: trigger one host-only no-VM run and inspect the new negative-control stderr/argv. Require host 51/51, A0 common tree/manifest, positive GCC smoke, negative GCC diagnostic, unchanged A1 final tree/manifest and complete reverse proof before immutable RETRY-12.
- Physical attach/probe remains prohibited while PCI Bus Master ownership/teardown P0 is unresolved. Runtime/display/2D/3D/VA-API/CHUWI remain untested.


---

## LIVE CHECKPOINT — host Run #11 identifies host PIE barrier; negative-control fix published — 2026-12-24T10:35:31Z

- Branch HEAD before this checkpoint: `73f3278b9b30efd2afa3d2b402af01973871a42c`.
- Host-only Run #11: [51566475548](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51566475548), push SHA `c7ed0036230b3fadd853ec92e6cfabd10dea5e79`, job `159374246477`; FAILURE in CTF negative-control check, no VM/guest.
- All existing host suites PASS 51/51; YAML preflight PASS. Clean source staging applied patch 0008 before A0 and exported A0 tree `572a49a1f6603b0f3b3d0505800638da48401ef6`, 1579 files, manifest SHA-256 `46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1`.
- Exact negative GCC argv now matches native DEPFLAGS override: it contains naked token `"drm_facade_ctf"`, `-MD -MF <negative/drm_facade_ctf.d>`, `-c <probe.c> -o <object>`, and no `-DKBUILD_BASENAME`. However host GCC stderr was `cc1: error: code model kernel does not support PIC mode` because baseline negative invocation omitted the host-only `-fno-pie` compatibility flag used by positive host smoke. The GCC process therefore failed before evaluating the missing basename input; no false PASS was accepted.
- Host Run #11 artifact ID `17759601919`, 74,546 bytes, SHA-256 `6fac1f60ea1611919a0da900cd1eb987f6484a1e4041b40077296ed076ae1c3d`; downloaded ZIP SHA matched GitHub digest. Includes A0 source manifest and all host suite logs; A1-specific replay and reverse proof did not run.
- Corrective implementation now executes host negative GCC as `[gcc, *negative_native_argv, "-fno-pie"]`; the extra option is explicitly labelled as a host-only shim, absent from the saved native-equivalent argv. The receipt/log now stores native argv, host argv, shim label, return code and stderr. The exact negative basename and DEPFLAGS checks remain strict; failure must mention the missing `drm_facade_ctf` input.
- Updated stage_pair SHA-256: `b79c412397a27ad6335b4cf6295b54cdae981d7a63fe49dda462662be48ac262`. It is synchronized in `a01_contracts.py`, stage-pair contract test, ONE-SHOT template and RETRY-12 template.
- Next: one fresh host-only no-VM run. It must pass all 51 host tests, positive host GCC object/depfile, negative original missing-input diagnostic after host shim, A1 final tree/manifest and complete reverse proof. Do not launch RETRY-12 native guest before that PASS.
- No native guest is active. PCI Bus Master ownership/teardown remains unresolved P0; no physical attach/probe. Runtime, display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain untested.
