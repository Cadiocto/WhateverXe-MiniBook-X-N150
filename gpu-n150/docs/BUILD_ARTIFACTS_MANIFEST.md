# Ведомость артефактов GPU-RUN003

Сверять с [историей](../GPU-BUILD-HISTORY.md) по run и сборочному SHA. Сроки UTC взяты из Actions. Доступ требует прав на скачивание из репозитория. Архив мог быть удалён до истечения срока. SHA-256 относится к переданному GitHub ZIP целиком. В последнем столбце число проверенных файлов, без самого SHA256SUMS.txt.

| Этап и тип | Run / ID | Байт | SHA-256 ZIP | Доступность до | Файлов |
|---|---|---:|---|---|---:|
| A0-R01 · evidence | [50140159640 / 17156514080](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640/artifacts/17156514080) | 119189 | `f6e687764ea00ea44b8b636154df9b4822f85602ba923de99d67681b98942db0` | 2027-03-17T19:36:52Z | 25 |
| A0-R02 · evidence | [50142077816 / 17156974368](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816/artifacts/17156974368) | 120805 | `720d0562bac620920822817e0e1e03c5f09644301d6fa351e17cb6b250583793` | 2027-03-17T19:46:28Z | 32 |
| A0-R03 · evidence | [50143111866 / 17157653718](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866/artifacts/17157653718) | 5247757 | `bf7331bdc3d083cbdc75b8b7187c26bef80d2b0672db37edb30819a257b2a904` | 2027-03-17T19:51:47Z | 198 |
| A0-R04 · evidence | [50145664414 / 17157774911](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50145664414/artifacts/17157774911) | 5260239 | `37e6d9167b94172f935ea2793659f20bb2019929e44db007a0117b5fc9449f8a` | 2027-03-17T20:04:47Z | 207 |
| A0-R05 · evidence | [50148979518 / 17161267204](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518/artifacts/17161267204) | 5261634 | `a4bbf27c6d7008abc24cddcc90ad04ed002f4629e8a312354502a51517fa9769` | 2027-03-17T20:21:28Z | 211 |
| A0-R06 · evidence | [50152252293 / 17162424737](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/artifacts/17162424737) | 5371320 | `ffa333d54678ff1d21baabf6d25e79446a0750ee140dd7b8241a958adc719697` | 2027-03-17T20:38:19Z | 213 |
| A0-R06 · outputs | [50152252293 / 17162379956](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/artifacts/17162379956) | 3248 | `791458461ef29d343bd4fa53397c87a8432ea297638485ed21ed2153f4583e41` | 2027-03-17T20:38:19Z | 7 |
| A1-R01 · evidence | [50155249865 / 17167500395](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865/artifacts/17167500395) | 5770329 | `3c6b9f9152df5affdb850e079bd0557f61eebb9127f725705763aafe1069c9dd` | 2027-03-17T20:53:58Z | 224 |
| A1-R01 · outputs | [50155249865 / 17166831220](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865/artifacts/17166831220) | 3245 | `2ed3a5c8c074afbac2933283de71f8f9c739442969169abb3680bf7426bcf401` | 2027-03-17T20:53:58Z | 7 |
| A1-R02 · evidence | [50164333482 / 17171581051](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/artifacts/17171581051) | 6573905 | `5d3c5c2958afaba09298bbadec48e435938c354e32cef81ed1d51f7856faa12c` | 2027-03-17T21:41:14Z | 259 |
| A1-R02 · outputs | [50164333482 / 17170217371](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/artifacts/17170217371) | 3246 | `5af93407c5563c3724d2f7c8888da4027fa7cef8f5dd54918aac5acae1214105` | 2027-03-17T21:41:14Z | 7 |

## Повторная проверка

Скачать нужный архив без распаковки, подставив числовой ID и хеш из таблицы. Использовать новый пустой каталог для каждого архива. В Linux с авторизованным gh выполнить

```sh
set -eu
repo=Cadiocto/WhateverXe-MiniBook-X-N150
: "${id:?set artifact ID}" "${expected:?set expected ZIP SHA-256}"
gh api "repos/$repo/actions/artifacts/$id/zip" > "$id.zip"
printf '%s  %s\n' "$expected" "$id.zip" | sha256sum -c -
unzip -t "$id.zip"
mkdir "$id"
unzip -q "$id.zip" -d "$id"
(cd "$id" && sha256sum --strict -c SHA256SUMS.txt)
```

Сопоставить `manifest.json` с SHA, Run ID, attempt и `status.json`. В evidence есть полные доступные гостевые журналы с момента входа в сценарий, сведения о платформе, пакетах, входных данных и шагах. В случае раннего отказа результаты последующих этапов отсутствуют. По каждому успешному комплекту каталог outputs содержит отдельные описи. Фактический набор подтверждает только список файлов внутри проверенного архива.

## Ограничение распространения

Публичная поставка бинарных объектов закрыта до индивидуальной сверки лицензий, компонентов, линковки, уведомлений, исходников и состава каждого ELF. См. [реестр](LICENSE_AUDIT.md). В артефакты не включены прототип ядра, бинарные драйверы, закрытые компоненты, firmware, резервные копии или диагностика владельца. Срок хранения в workflow 90 дней, при расхождении использовать точное время из таблицы.

## Поставка для Team Lead

В итоговой передаче все одиннадцать проверенных архивов представлены распакованными файлами под `evidence/ЭТАП-ID`. В каждом каталоге сохранён собственный SHA256SUMS.txt. В `gpu-n150/evidence` находятся компактные отчёты, входящие в Git. Корневой GIT-MANIFEST.json разделяет SHA разработки, дерево передачи, точные ссылки и хеши. Корневой SHA256SUMS.txt включает все файлы передачи за исключением самого себя.

Для A1-R02 в дополнение к нативным отчётам присутствуют таблицы символов модулей и реальных поставщиков из target proto, хеши секций и gate-generated.sha256. Логи gate-bootstrap.log, gate-setup.log и gate-uts.log относятся к сборке целевой базы. Полные журналы штатных команд гостя — guest.log, независимые тесты логики на Linux с R05 — hosted.log. В самой ранней попытке до извлечения tar сбор native-tools не выполнялся.
