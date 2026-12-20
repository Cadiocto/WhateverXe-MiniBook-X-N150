# GPU-RUN012 · Потребители GCC и поставщики IPS

Сопоставление на уровне прототипов завершено. Допуск ядра **BLOCKED**. В [сводке](../evidence/run012/abi12.json) зафиксированы шесть профилей. Для повторения сопоставления нужны распакованные evidence P02 из RUN011, K02 из RUN010 и K02 из RUN012 в этом порядке. Старый K02 содержит сведения о слинкованных модулях. Новый K02 не создаёт KMOD.

```sh
python3 -B gpu-n150/run012/compare12.py "$P02" "$K10" "$K12" table.json
python3 -B gpu-n150/run012/source12.py "$PORT" "$K12"
```

Первая команда проверяет сохранённые записи через .symtab, номера функций, ctfdump и родителя genunix. Повторно разбираются файлы .decl всех 101 единиц. Вторая команда дополнительно использует чистый checkout [illumos-drm f65a9df3](https://github.com/isoriano1968/illumos-drm/tree/f65a9df3079f57a8479cd1d966bcd400e5def710). Сравниваются байты источников, копий DRM, списки зависимостей GCC и команды, включая дополнительные параметры съёма данных. Изолированная пара legacy.inc и preflight.h получена во временном каталоге штатным генератором. Владелец не устанавливал заголовков.

| Сравнение | unix | genunix | specfs | gfx_private | Итого |
|---|---:|---:|---:|---:|---:|
| Совпали после нормализации записи типов | 34 | 148 | 0 | 9 | 191 |
| Совпали после раскрытия typedef | 3 | 8 | 1 | 0 | 12 |
| Различия сравнимых прототипов | 0 | 0 | 0 | 0 | 0 |
| У потребителя аргументы не заданы | 0 | 2 | 0 | 0 | 2 |
| Нет CTF функции | 14 | 0 | 0 | 0 | 14 |

## Границы сравнения

- В 20 108 парах «имя, единица компиляции» различаются 219 имён. Проверены возвращаемые типы, порядок, указатели, const и volatile, вариативность, явные вложенные прототипы. Именованные типы сравниваются номинально. Шесть меток unknown pointer разрешены по ссылкам CTF через genunix, включая const у mutex_owned. В записи vsnprintf имя встроенной структуры GCC нормализовано. ABI передачи va_list остаётся отдельной задачей. Частный i915n_callb_id_t задан как void * в i915_illumos_con.c, строка 92, хеш единицы 025b966807f2376df13d8c4ca0000c35d273d8196d4122e61ed0c5e32500a5ce.
- У nodev и nulldev запись GCC «/* ??? */». Оба имени встречаются как внешние ссылки, у них нет подтверждённого списка аргументов. 14 объявлений unix без CTF согласуются с заголовками, детализация в [gaps](../evidence/run011/gaps.json). Из 207 функций с CTF у specfind нет объявления в выборке, для __stack_chk_fail есть 490 позиций компилятора. Отдельно 12 thunk, из них 10 в локализованной выборке. Пропуски не входят в 203 совпадения.
- Профили GCC 14.3.0 amd64 LP64, little endian, kernel model, без red zone. Набор 1 отличается от пяти профилей с -msave-args и внешними thunk. В пяти профилях задан -funsigned-char. Совпадение имени char * не определяет семантику высоких байтов. Два объекта i915_illumos совпали с ранее записанными хешами. 1 046 путей SDK соответствуют 182 файлам IPS, ещё 6 относятся к sys/sdt.h из dtrace. [Частное дерево](../evidence/run012/private.json) проверено по 646 файлам и двум сгенерированным входам.
- В 101 единице 175 объявленных внешних имён, 171 имеет позиции внутри функций. С исходным K02 совпали 3 459 из 3 459 локализованных записей по символу, типу, секции, слагаемому, вызывающей функции, её размеру и смещению. Из них 913 связаны со сравнимыми прототипами, 1 058 с заголовками без CTF, 490 со стековой проверкой и 998 с thunk. Оставшиеся импорты ранее слинкованных модулей этим опытом не покрыты. В drm_core ноль повторённых позиций. Это пробел охвата.
- IPS 23344 соответствует четырём проверенным объектам на диске по ответу TL. VM 23356 и загруженное ядро различаются по уровню доказательства. Выполнение, частные layout вне выборки, передача аргументов на уровне машинного кода, происхождение dirty, DEBUG, временная непрерывность и krtld не подтверждены. Следующая проверка требует информации о типах всех исходных потребителей, в том числе drm_core, и отдельного решения по идентичности загруженных объектов. Новый запрос IPS не требуется.


## 21.12.2026 · точные границы сохранённого source ABI evidence

Источник: `gpu-n150/evidence/run012/abi12.json` (Git blob `5f7166ea729e20b60e8acb8ab0d1763e2f01cce0`), `private.json` (blob `aaf8f591ca6395f94379fa11af838371c44de7a4`), код `compare12.py` / `source12.py`.

- GCC: `gcc (OpenIndiana 14.3.0-oi-4) 14.3.0`; 101 translation units; 20,108 declaration-unit records; 207 source signatures, 219 distinct consumer declarations.
- Prototype classification: 191 EXACT, 12 ALIAS after typedef expansion, 14 NO_CTF, 2 UNSPECIFIED. Сравнимые прототипы не показывают DIFFERENT; это не доказывает runtime machine-code ABI. 14 CTF/header fallback comparisons marked, 1,971 call sites carry prototypes. 175 undefined functions have source declarations. Two expected consumers absent: `__stack_chk_fail` and `specfind`.
- Replay coverage by caller profile: linuxkpi 1,361/1,361; display 1,166/1,166; headless 508/508; drm_kms 420/420; drm_helpers 4/4. Итого 3,459 локализованных записей повторно сопоставлены. `drm_core`: 94 distinct names and 2,613 CTF/declaration sites, but 0 mapped/replayed caller sites in this dataset — explicit coverage gap, not PASS.
- SDK inventory: 1,046 IPS paths, 646 DRM/private tree paths, six DTrace headers, two isolated generated headers; 182 unique public SDK headers, 183 including sys/sdt. Private type layout = UNVERIFIED; runtime ABI = UNVERIFIED; hardware = NOT TESTED.
- `compare12.py` itself declares the comparison to be prototype comparison, not reconstruction of running kernel bytes. `source12.py` verifies pinned clean source tree and compile inputs; neither observes the owner's loaded kernel/module bytes or krtld provider resolution.

**Audit disposition:** model/source/compile evidence only. Full runtime kernel ABI remains BLOCKED until exact loaded kernel build identity, module/consumer/provider identities, complete live CTF/layouts (including drm_core and private generated types), and runtime call/argument ABI are independently available without loading or attaching an experimental driver.
