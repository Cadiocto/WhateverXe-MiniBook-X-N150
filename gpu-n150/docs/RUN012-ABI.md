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


## 21.12.2026 · forensic explanation of the drm_core zero-caller result

**Disposition: SOURCE-COVERAGE GAP PROVEN; runtime ABI remains UNVERIFIED.** The stored drm_core count of 94 distinct names / 2,613 CTF or relocation records is from the prior K02 module baseline. It is not a replay of current Rust callers.

### Exact evidence chain

1. Current pinned source is illumos-drm commit f65a9df3079f57a8479cd1d966bcd400e5def710, tree 5b76c9ffaa7515e765dc6e778c56b5c35d144f21. The full tree contains multiple Rust sources under drm_core/src, while usr/src/uts/intel/drm_core/Makefile builds Cargo first and links the Rust archive with a separate CTF object.
2. Current gpu-n150/run012/units12.json (blob 2b89be785ec802f2ef7d266d6ec89493d7e6c359) has 101 C source records total and exactly one drm_core unit: drm_core, unit drm_facade_ctf, source drm_facade_ctf.c, object drm_facade_ctf.o.
3. In the original K02 ZIP, consumers.json is 7,418,537 bytes, SHA-256 d2b204ad006bc60ab06473cff2df946141490da4070756839f19854223dedf75. It has 101 compiled records. Its sole drm_core record, drm_core/drm_facade_ctf, has 187 distinct symbols, 202 declaration occurrences, sites=0, undefined=0, and source SHA-256 2663be26ea85f7c66a32f1326ed493c843918ca987974527b64d88b8f1c3b745.
4. Pinned source file usr/src/uts/common/io/drm/drm_core/ctf/drm_facade_ctf.c (blob 047a1b1ad8b6cc09c75098848c155bd9e4ac4bcf) states that misc/drm_core is otherwise Rust and that ctfconvert cannot read Rust DWARF. It says the file is a CTF shadow and defines no code or data the module uses. Its definitions are pointer variables generated from facade structure declarations.
5. gpu-n150/run012/consumer12.py (blob fbdac0ff935cd64bcdee33530492827607a61b47) constructs its plan from GCC .c compile records in the OpenIndiana guest log and extracts caller sites from ELF .rela.text records assigned to C FUNC symbol spans. compare12.py consumes those selected C records. No Rust object or Rust relocation parser exists in this route.
6. The prior baseline consumer-before.json records 94 distinct drm_core imports and 2,613 located relocation sites. Those records prove caller/import activity in the older module baseline, but the current source replay does not map them to current Rust source.

### Finding

The zero current replay sites are caused by the selected CTF-only translation unit and the absence of a Rust object/callsite mapping path. They do not show that drm_core has no caller sites. The correct category is inventory/method coverage gap, not no callers found and not runtime ABI PASS.

### Required closure

A separately sourced, source-hash-bound Rust ELF/object and relocation/callsite inventory is needed to map the current Rust implementation to the exported C facade and provider interfaces. It must include the final object identity and source-unit relationship; a source text grep alone is insufficient to qualify calling convention or machine-level ABI. Until such evidence exists:
- abi_review=REQUIRED
- runtime_abi=UNVERIFIED
- private type layout = UNVERIFIED
- active loaded kernel identity, live provider binding/krtld, and machine-level runtime call ABI = NOT PROVED.

No object build, kernel build, module load, or hardware test was performed during this audit.


## 21.12.2026 · pinned Rust source and facade symbol inventory

This follow-up extends the prior classification of the zero C-only drm_core sites. It is a read-only source audit of the pinned upstream tree, not an object analysis or build.

### Pinned source and build contract

- Repository: isoriano1968/illumos-drm
- Commit: f65a9df3079f57a8479cd1d966bcd400e5def710
- Tree: 5b76c9ffaa7515e765dc6e778c56b5c35d144f21
- usr/src/uts/intel/drm_core/Makefile: blob 5fcc050b5c6a2664cc677b30a4f12c3a2bbde4dc. It expects $(CARGO_TARGET_DIR)/x86_64-illumos-kmod/release/drm_module.a and links that archive with drm_facade_ctf.o.
- usr/src/uts/common/io/drm/drm_core/Cargo.toml: blob 4805b1379244ed9128cfae6cd996fafb3e126f0d; package drm-module, crate-type staticlib.
- Root Cargo.toml: blob 231831196a9c24e0e44c0a7973ea7674623c503f; Cargo.lock: d1257e04d703972114664d6b0f415fa69c755423.
- usr/src/Makefile.master: blob 9fbd541c7e3916e580caef6a38acdd5eac91fc59; kmod build selects nightly-2026-04-16, target usr/src/tools/targets/x86_64-illumos-kmod.json, -Zbuild-std=core,alloc, and compiler-builtins-mem.
- Custom target JSON: blob 67c472e107f4ae77779324d81fe8dea60390b94c; x86_64-none-none, 64-bit, static relocation, softfloat, SSE/AVX disabled, panic abort, linker ld.
- usr/src/tools/xtask/src/main.rs: blob 5933ec29c6c24efea5e3a5e9fd169ecb9e5321ef; kmod build sets -C symbol-mangling-version=v0 and -C force-frame-pointers=yes; link requires illumos and uses ld -ztype=kmod with -z allextract.
- usr/src/tools/build/rust-link.sh: blob 3297a441189a0cd577899a0c0c215037c8012061; drm_core branch links drm_module.a plus the CTF shadow object with -B reduce and drm_core.mapfile.
- drm_core.mapfile: blob a23253bb01bdb8269077ddf1f81290e5c25e3fdc; module entry points and facade are global; other symbols local.
- gen_facade.py: blob 5249df2fb53cdbf1f52084b922726266af3eb130; generates mapfiles from bindgen C ABI declarations.

These files identify the intended archive, target/toolchain and link rules. They do not prove any archive was generated or retained for this source commit.

### Source-level FFI declaration/definition comparison

- drm-facade-sys/src/bindings.rs: blob 4512acb63da88b7f0a2f3deb5899946fe9ef9161, 96,296 bytes. Parsed extern blocks contain 142 public C function declarations and one public static declaration: 143 unique facade symbols.
- Rust #[unsafe(no_mangle)] definitions in 13 drm_core/src/ffi/*.rs units contain 134 definitions (133 functions plus static drm_debug); src/table.rs adds nine C ABI entry definitions. The union is 143 unique definitions.
- Automated name-set comparison on exact fetched source blobs: declarations 143, definitions 143, missing names 0, extra names 0, duplicate definitions 0. This verifies source-level exported-name correspondence only.
- The module has separate _init, _fini and _info entry points; these are not part of the 143-symbol facade set.
- C facade contract: usr/src/common/drm/drm_facade.h blob 1cf924fbfa636e35e82841e64b07dba4ff96c951; generated driver import map usr/src/common/drm/drm_facade.mapfile blob 46ee5e654fef1b4aa958433fd57fdad9ca6fc863; core export map drm_core.mapfile above. The facade version check validates major/minor and public structure sizes against the provider, but this audit did not execute it.

### Existing object/archive evidence search

- GitHub Actions artifact inventory: 492 artifact records enumerated via metadata; 92 names matched gpu-*. No artifact was specifically named as a Rust object, archive, rlib/rmeta, kernel module, relocation map or Rust link map. This was an inventory metadata search, not a download of all 492 archives.
- K02 artifact 17350637484 and J02 artifact 17354691728: original archives reverified; no Rust .o, .a, .rlib, .rmeta or final drm_core module in their inspected member inventories.
- R11-N01 evidence artifact 17325165658: 138,175,971 bytes, SHA-256 7c8b6b77927fd2679f6250b2a149371b2cfee9f9145c86cae4898c381bd5c307, ZIP CRC PASS, internal checksum 142/142. Its embedded native evidence and 311-member chuwi11.tar.xz were inspected; object-like files were userland .so libraries, no Rust kmod archive or module.
- R11-N02 evidence artifact 17327089589: 1,237,096 bytes, SHA-256 5419461e1cde8ee5e40f70ca8c5f6a754c36eaf21e05bdd4284a28c26b780904, CRC PASS, 166/166 internal checks.
- R11-N02 outputs artifact 17328195734: 137,032,585 bytes, SHA-256 db1ac42a15f11d1dcb644b66ced6d1ce1a487cad757df78e228c5305b2cacb3c, CRC PASS, 4/4 internal checks; its embedded 312-member userland tar contained .so libraries, not drm_module.a or a kernel module.
- These searches did not locate source-commit-bound Rust object/archive, final module, link map, relocation report, nm/elfdump output or debug/source map. They do not prove such a file never existed in any uninspected archive.

### ABI disposition and exact missing evidence

No static object-level analysis could be performed because no original Rust object/archive or final module was recovered. Do not fabricate one and do not infer object contents from Makefile references or Rust text. Still unproved:

1. Object identity, target/toolchain/profile/features actually used for a retained build.
2. Object/archive members, ELF class/machine/endianness, defined/undefined symbols, versions/bindings/visibility.
3. Rust relocation records and mapping from offsets to functions/source units.
4. Actual linker resolution, mapfile application and final drm_core global/local symbol table.
5. ABI layout values from the actual build, private type layouts and loaded kernel/provider identity.
6. Machine-level calling convention/argument ABI and indirect/extern callback call sites.

Required next input: original target/x86_64-illumos-kmod/release/drm_module.a, exact source/build metadata and dependency/dep-info records; preferably final drm_core ELF, link argv/log, mapfile, symbol and relocation reports and DWARF/source mapping. Retrieving existing immutable outputs is preferred. Generating new Rust objects requires a separate Team Lead authorization for a narrowly isolated Rust-only object build; this order does not authorize even that build.

Disposition unchanged: abi_review=REQUIRED, runtime_abi=UNVERIFIED, private_type_layout=UNVERIFIED; no kernel build, module load or hardware test.


## Continuation update — 2026-12-21: C15 source contract matrix

Pinned source identity:
- Repository: `isoriano1968/illumos-drm`
- Commit: `f65a9df3079f57a8479cd1d966bcd400e5def710`
- Tree: `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`

A detailed machine-readable matrix is recorded at `evidence/run012/c15-source-contract-matrix.json`. It includes every C prototype, Rust binding declaration and Rust `no_mangle` definition with source path/line, source blob identity, raw return/parameter spellings and parameter counts.

| Layer | Count | Result |
|---|---:|---|
| C facade function prototypes | 142 | complete name set |
| Rust facade bindings | 142 | complete name set |
| Rust exported definitions | 142 | complete name set |
| Function names missing/extra/duplicate | 0 | PASS |
| Parameter count correspondence | 142/142 | PASS |
| Global facade symbol | 1 | `drm_debug` |
| Total facade symbols including global | 143 | source-level inventory |

The matrix integrity check found 142 unique rows and zero per-row argument-count inconsistencies. This is stronger than the prior names-only count, but it does **not** prove full type equality, widths/signedness, pointer qualifiers, nullable semantics, callback machine ABI, private layout, relocation coverage, final linked identity or runtime ABI.

Unresolved points:
- DDI / DDI-sys source pin `e82e75d406275cb4a0bf5c23e294d87c37a9a96` has not been materialized, so aliases are not all expanded to target LP64 definitions.
- C `drm_print.h` declares `extern volatile uint32_t drm_debug`; Rust binding declares `static mut u32`; Rust definition is `AtomicU32`. The Rust print path uses `AtomicU32::load(Ordering::Relaxed)`. Representation and cross-language access semantics require review; this is not yet a proven defect.
- No source-bound `drm_module.a`, Rust `.o/.rlib/.rmeta`, final `drm_core` ELF, archive-member inventory or relocation/link evidence was found among the inspected R11 N01/N02 artifacts.

Added targeted checker and unittest: `run012/c15_ffi_check.py`, `run012/test_c15_ffi_check.py`. Their Python syntax check passed. The checked-in matrix has not yet been exercised by a local unittest runner in this environment.

Gate states remain unchanged: `abi_review=REQUIRED`, `runtime_abi=UNVERIFIED`, `private_type_layout=UNVERIFIED`, `object_relocation_coverage=BLOCKED`, `final_link_identity=UNVERIFIED`. No Rust archive or module build was run.
