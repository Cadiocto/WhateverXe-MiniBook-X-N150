# Пересборка C для проверки на Linux

Из нового checkout в GitHub Actions запускается linux/prepare.py. Используются исходные коммиты проекта, чистый Gate c893, зафиксированные DRM, Cargo.lock и DDI. Генератор сначала создаёт общий неизменённый экспорт исходников TL11 с профилем stock. Профиль paired добавляет заголовки Gate и определения LinuxKPI при компиляции каждого файла через compile.sh. Профиль stock использует заголовки c893.

В одном запуске собираются с нуля четыре варианта, 546 + 560 файлов каждого профиля. Проверяются источники, depfiles, ELF64 и отдельная частичная линковка каждой группы с таблицей символов, картой и хешами. Адреса и время работы GPU этот тест не измеряет. Нативный SDK и модули отдельно проверяет oi-intel-n150-tl11.yml.

Пример из корня проекта после подготовки входов в inputs

```bash
v=gpu-n150/run012/tl11
python3 -IB "$v/linux/matrix.py" inputs/pair/A1 inputs/gate paired out-A1
```

## Одинаковые проверки символов DRM

Полный запуск `matrix.py` теперь применяет правила `ci/linkage.py` к C-группам. Тот же код проверяет шесть модулей каждого варианта при разборе нативных артефактов. В `iommu/linked.sh` отдельно проверяется весь архив Rust до частичной линковки с LinuxKPI. Тест использует GNU binutils для x86-64. Повтор на готовых результатах `linux/matrix.py` и `tl09/rust.sh` для одного варианта выполняется так

```bash
python3 -IB "$v/linux/drm_abi.py" paired --objects "$paired/A1" \
    --rust "$rust/A1-private/x86_64-unknown-linux-gnu/debug/libdrm_module.a"
```

Для stock укажите `stock --objects "$stock/A1"` и архив без суффикса `-private`. Для A0 замените обе метки A1. Каждая группа проверяется самостоятельно. У Rust обоих профилей есть функция `drm_illumos_npe_register`. Только paired разрешает импорт из LinuxKPI. Только headless paired импортирует `lkpi_npe_bind` и `lkpi_npe_unbind`. Обе сборки i915n paired определяют `i915n_check3_reserve` и `i915n_check3_cancel`. Тест учитывает видимость и тип ELF, меняет профиль, удаляет обязательные символы, подставляет лишнего поставщика и проверяет слабые и скрытые определения на временных копиях. Проверка не исполняет модули.

В `iommu/linked.sh` для узкой проверки нужны `lkpi_pci.o`, `lkpi_drm.o`, а для каждого из headless и display также `i915_illumos.o` и `i915_driver.o`. У headless paired первый объект i915n должен импортировать bind и unbind, второй — cutoff, quiesce, probe_epoch, unbinding и remove_result. В stock и display эти импорты запрещены.

В нативных результатах `ci/linkage.py` сопоставляет обе копии `linuxkpi.mapfile` и `private.mapfile`. У первой проверяется перечень экспортов NPE для потребителей LinuxKPI. У второй проверяются объявления импортов Gate и загрузчика модулей. Для трёх вызовов Solaris ld сверяются переданные карты, метка A0 или A1 и `-z defs`. Повтор на распакованных нативных результатах с каталогами A0 и A1 выполняется без загрузки модулей

```bash
python3 -IB - "$v/ci" "$profile" "$outputs" <<'PY'
from pathlib import Path
import sys, tempfile
sys.path.insert(0,sys.argv[1])
from host_console import profile
with tempfile.TemporaryDirectory() as tmp:
    l = profile(Path(tmp), sys.argv[2])
    for label in ('A0', 'A1'):
        l.lkpi_maps(Path(sys.argv[3])/label)
        print(label, l.PROFILE, 'mapfiles PASS')
PY
```
