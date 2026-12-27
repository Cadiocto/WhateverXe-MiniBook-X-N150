# GPU-RUN012 · TL11 · Независимая сверка OpenIndiana №3 и Linux №14

2026-12-27T23:24:43+05:00 · agent/oi-intel-n150-gpu · проверено по состоянию на 06809bf0ce4beefdbe5f09a9b1d52d062d7b4cf8

[OpenIndiana №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514) завершилась успешно на 185465e3. Для stock и paired проверены A0 и A1, все четыре ZIP, повторная сборка и проверка аналитического архива. [Linux №14](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52147626942) на 58debd76 прошёл сверку отчётов по 2212 объектам и 28 парам map/nm. [OpenIndiana №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089) на ef12d9f0 ещё выполняется. Обе нативные ревизии предшествуют i_ddi_npe_view_v1.

## Объём приёмки

- OpenIndiana №3, попытка 1. Успешны [stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514/job/161207419852) и [paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514/job/161207420167). Для каждой комбинации проверены 14 ролей ELF. Архив проверки содержит 57 записей. Это статическая проверка.
- Инструменты package/review.py и test_review.py из 06809bf0ce4beefdbe5f09a9b1d52d062d7b4cf8. Идентификаторы Git blob d8f91e2b21c2f6d051e7bce861a1b8a5b7f2bd20 и dce615e38e684483b7bd3a51041d03548d7c425e сверены. Все 10 локальных тестов пройдены.
- Материалы BOOT взяты из d1238e1511c5e516381eedde1383f32ddeae0f1a. Этот SHA использован только для параметра --review-head. Испытания восстановления на ноутбуке не проводились.
- [Linux №14](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52147626942/job/161250883191), попытка 1. Запрос 29e089d08ea66601e3e63ee032836d88007fb8ab, код 58debd76bf90ba6b1d7fa26c31ac6f4512a44b17. Сверены SHA-256 архива, CRC, обе строки input, количество уникальных имён .o в каждом профиле, семь групп на вариант, их счётчики и наличие непустых файлов map и nm. Объектные файлы в отчёт не включены, заново локально не компилировались.
- В №4 исходная точка ef12d9f0d52aaf68403a12bfa5a60c2cc35324ee, запрос 45b72c637896e3fe6e888f6f724f1182fb4c7fd0. На момент проверки paired в работе, stock в очереди. В native/prepare.py ещё отсутствует новый интерфейс, который присутствует у 58debd76. Даже успешный №4 не подтверждает более поздний код.

## Сохранённые результаты

- [TL11-stock-evidence-52129015514-1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514/artifacts/17992287274) · 17992287274 · 8764928 байт · до 2027-01-26T18:19:28Z
- [TL11-stock-native-52129015514-1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514/artifacts/17991324754) · 17991324754 · 41786251 байт · до 2027-01-26T18:19:31Z
- [TL11-paired-native-52129015514-1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514/artifacts/17989455250) · 17989455250 · 42043810 байт · до 2027-01-26T17:04:40Z
- [TL11-paired-evidence-52129015514-1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514/artifacts/17988158563) · 17988158563 · 8921662 байт · до 2027-01-26T17:04:36Z
- [TL11-Linux-52147626942-1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52147626942/artifacts/17991631092) · 17991631092 · 1244477 байт · до 2027-01-26T17:52:51Z

Размер в байтах, SHA-256 и сверка загруженных документов

```text
17991631092.zip 1244477 4f499e63f34e8917e944e2dc36dcf6029adc81711633870e8f2d62ce4f51e5fb CRC PASS
17988158563.zip 8921662 d6932e314b55f7e81365269e27893113345d4af9cc632eddae6d069c595cfade CRC PASS
17992287274.zip 8764928 b49b0f55bfb6dda8877b3acb8e061f6cb6b66590a9e441c75fe7a5fb15d77b47 CRC PASS
17989455250.zip 42043810 3a1a62248f5415e9e8689fa47cae34bf9243060b6b66f632f4128aec3b4d377d CRC PASS
17991324754.zip 41786251 1374e9a11eda15b976a6126839b4c91283a774ac3957a0e37683f26b982f8674 CRC PASS
stock-A0 546 unique object entries, 7 nonempty map/nm pairs
paired-A0 546 unique object entries, 7 nonempty map/nm pairs
stock-A1 560 unique object entries, 7 nonempty map/nm pairs
paired-A1 560 unique object entries, 7 nonempty map/nm pairs
review zip members 57 CRC PASS
{'commit': '98a370a2cc025f9fd0d9e2ac6d1f3b24a0607df7', 'parent': '185465e367c63f598e2e082e552f24b62d3c905a', 'review_commit': 'd1238e1511c5e516381eedde1383f32ddeae0f1a', 'source_trees': {'A0': 'ad6477420935ff89b20c99c29a90cdef82655094', 'A1': '0d837af39957642f00b1c532c6260d665f61a474', 'ddi': 'a11e5592f13e2ec7975a7a5e804fefe023836494', 'gate': '7e4ca3d5cac929b93661fbbb394a06741b722ea0'}, 'tree': '2a5b64b3f2470c48f6c0dd03b0d48503b86404d2', 'view_v1': False}
```

Команды запускаются из каталога package по инструкции README-RU.md. Входные архивы сохранены под именами <ID>.zip, рядом исходный индекс Actions. OUT указывает на новый временный ZIP. SHA-256 аналитического архива относится к этому локальному прогону.

```bash
set -euo pipefail
python3 -IB test_review.py
args=(--repo "$REPO" --head 98a370a2cc025f9fd0d9e2ac6d1f3b24a0607df7
      --review-head d1238e1511c5e516381eedde1383f32ddeae0f1a
      --run 52129015514 --attempt 1 --index "$INPUT/artifacts.json" --archives "$INPUT")
python3 -IB review.py build "${args[@]}" --out "$OUT" | tee build.log
python3 -IB review.py verify "$OUT" "$(awk 'NR==1{print $1}' build.log)"
for profile in stock paired
do
  python3 -IB review.py check-profile "${args[@]}" --profile "$profile"
done
```

```text
bd4f9b68f430dd2ed1d4ebbdf96a6af15c9563944ad1a72f42cad16ee843d0a0 oi3-static-review.zip
HOLD. Static review only. No driver execution, installation or activation.
Verified offline review, HOLD 98a370a2cc025f9fd0d9e2ac6d1f3b24a0607df7 52129015514
HOLD. Single-profile static check only. No package or driver execution.
stock 98a370a2cc025f9fd0d9e2ac6d1f3b24a0607df7 185465e367c63f598e2e082e552f24b62d3c905a run 52129015514 attempt 1
stock/evidence 17992287274 sha256:b49b0f55bfb6dda8877b3acb8e061f6cb6b66590a9e441c75fe7a5fb15d77b47
stock/native 17991324754 sha256:1374e9a11eda15b976a6126839b4c91283a774ac3957a0e37683f26b982f8674
A0 verified 14 ELF roles, 1808 module imports, 32 console imports, 0 private SDK definitions. drm_module.a d8dc03bd6ba389d5a24a7dd6177d29e64e3434a69c2396f93e3094cd14a25958
SDK imports outside direct packaged owners A0 {'genunix': 303, 'npe': 27, 'rootnex': 2, 'specfs': 2, 'unix': 74}
A1 verified 14 ELF roles, 1808 module imports, 32 console imports, 0 private SDK definitions. drm_module.a 0f7764118e6671669f083a72c7ed74fecd6cef1fd367d31d71d30b9ac9e10fc9
SDK imports outside direct packaged owners A1 {'genunix': 303, 'npe': 27, 'rootnex': 2, 'specfs': 2, 'unix': 74}
External OS components dtracestubs, fs/fifofs, misc/acpica, misc/pci_autoconfig, misc/pcie
HOLD. Single-profile static check only. No package or driver execution.
paired 98a370a2cc025f9fd0d9e2ac6d1f3b24a0607df7 185465e367c63f598e2e082e552f24b62d3c905a run 52129015514 attempt 1
paired/evidence 17988158563 sha256:d6932e314b55f7e81365269e27893113345d4af9cc632eddae6d069c595cfade
paired/native 17989455250 sha256:3a1a62248f5415e9e8689fa47cae34bf9243060b6b66f632f4128aec3b4d377d
A0 verified 14 ELF roles, 1835 module imports, 70 console imports, 20 private SDK definitions. drm_module.a 21e1934adcd85b65d5d5f15208ec4f1a9532d854d66a5598a6d74d7a4c97af7e
SDK imports outside direct packaged owners A0 {'genunix': 303, 'npe': 27, 'rootnex': 2, 'specfs': 2, 'unix': 74}
A1 verified 14 ELF roles, 1835 module imports, 70 console imports, 20 private SDK definitions. drm_module.a 54e5f5dab05327e552af1291da8a0195b69ac105289ade21c7dc957bea58ede5
SDK imports outside direct packaged owners A1 {'genunix': 303, 'npe': 27, 'rootnex': 2, 'specfs': 2, 'unix': 74}
External OS components dtracestubs, fs/fifofs, misc/acpica, misc/pci_autoconfig, misc/pcie
```

## Результат

Принята статическая сборка №3 в объёме её исходников. Аппаратный этап остаётся HOLD. Не подтверждены выполнение на Intel, сохранность изображения и независимый возврат к штатной ОС. Последняя запись разработки от 22:59 остаётся открытой. Нужен результат регрессии GEM в обоих вариантах, затем нативное подтверждение исправленной версии. Не смешивать профили разных попыток и версий.
