# Одноразовый owner request для GPU-RUN012 A0/A1

Файл `RUN012-A0-A1-ONE-SHOT.json` — только шаблон. Он хранит placeholder для `approved_head` и pending-состояние трёх отдельных разрешений. Он не является активным GitHub Actions trigger.

## Отдельные решения владельца

1. `owner_authorization=GO-A0-A1-CI-ONE-SHOT` — однократное разрешение на A0/A1 Actions run.
2. `private_gate_proto_authorization=GO-PRIVATE-GATE-UTS-PROTO-INSTALL` — узкое разрешение собрать Gate UTS и выполнить `dmake install` только в одноразовый `gate/proto/root_i386`. Это не установка GPU-модуля в гостевую систему.
3. `artifact_access_authorization=GO-PUBLIC-ACTIONS-ARTIFACTS` — явное согласие, что ELF, object files, Rust archive и отчёты будут доступны пользователям с read-доступом к публичному репозиторию через Actions artifacts. Если публичная доступность нежелательна, этот механизм публикации нужно заменить защищённым хранилищем/шифрованием до запуска.

## Порядок после независимого ревью

1. Эксперт возвращает `ACCEPT` либо закрывает необходимые дефекты. До этого изменения не публиковать.
2. После экспертного ACCEPT Project Owner отдельно разрешает публикацию одобренных файлов. Код и новый workflow публикуются обычным fast-forward commit с `[skip ci]`. Старый workflow и `gpu-n150/ci/request.json` не меняются.
3. После проверки exact remote HEAD, содержимого коммита, отсутствия конкурирующей GPU job и артефактов владелец выдаёт отдельный GO на A0/A1 CI и подтверждает два дополнительных условия выше.
4. Только тогда копируется template в `gpu-n150/ci/requests/run012-a01.json`; `approved_head` заполняется точным SHA последнего reviewed code commit. Все три authorization значения должны быть заменены точными GO-маркерами.
5. Создаётся отдельный commit, содержащий ровно одно добавление: `gpu-n150/ci/requests/run012-a01.json`. Его единственный parent обязан быть тем самым `approved_head`. Автором push должен быть Project Owner `Cadiocto`. Commit не должен содержать `[skip ci]`, иначе workflow не стартует.
6. Workflow проверяет одну попытку (`run_attempt == 1`). Rerun запрещён. Новая попытка — только после отдельного решения владельца и нового request ID/approved parent.

**Не создавай request path сейчас. Не меняй старый `request.json`. Не запускай Actions при работе над этим review bundle.**


## Отдельная попытка после использованного request

Request-коммит является одноразовым и неизменяемым. Если запуск завершился до native guest либо обнаружен дефект CI-инструмента, не редактировать и не повторять старый request и не использовать GitHub Actions Re-run. После исправляющего commit создать новый request-only commit. Для первого контролируемого повтора используется `RUN012-A0-A1-RETRY-1.json`, путь `gpu-n150/ci/requests/run012-a01-retry-1.json`, `request_id=RUN012-A01-OWNER-GO-RETRY-1`, `attempt=2`; `approved_head` должен быть точным родителем request-коммита. Сам новый Actions run по-прежнему должен иметь `github.run_attempt == 1`.


## Повтор после сбоя в request №2

Если retry-1 был использован, не редактировать его и не нажимать Re-run. Текущий следующий request: `RUN012-A0-A1-RETRY-2.json`, путь `gpu-n150/ci/requests/run012-a01-retry-2.json`, request ID `RUN012-A01-OWNER-GO-RETRY-2`, логический `attempt=3`. Он должен быть единственным файлом нового request-коммита; `approved_head` равен его родителю. Новый Actions run обязан иметь `run_attempt=1`.


## Повтор после инфраструктурного сбоя QEMU package install

Retry-2 consumed request `RUN012-A01-OWNER-GO-RETRY-2` завершился при установке QEMU: Ubuntu apt indices указывали на уже удалённые пакеты noble-updates (HTTP 404). Новый retry-3 использует путь `gpu-n150/ci/requests/run012-a01-retry-3.json`, ID `RUN012-A01-OWNER-GO-RETRY-3`, logical `attempt=4`. Как и раньше, request должен быть единственным новым файлом commit, `approved_head` равен его точному parent, а GitHub Actions `run_attempt` равен 1. Workflow теперь выполняет свежий `apt-get update` с retries до установки QEMU packages.
