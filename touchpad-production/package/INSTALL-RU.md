# Установка CHUWI MiniBook X N150 Touchpad Driver

Этот архив — **offline driver package для OpenIndiana Hipster 2026.10 x86_64**. Это не автономный IPS repository.

## Важные ограничения

- Пакет предназначен только для точного ядра `illumos-c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`.
- Установщик принимает runtime `uname -v` в виде `illumos-c893fd03ad` (как его выдаёт OpenIndiana) или полную строку целевого ядра. Архитектура amd64 и полная идентичность commit/tree и SHA-256 самого пакета по-прежнему проверяются отдельно.
- Установка копирует три kernel modules, LPSS config, aliases и DACF rules. Она не выполняет `modload`, не загружает драйверы, не обращается к I²C/MMIO/GPIO и не запускает аппаратные probes.
- Физическая работа встроенного тачпада этим пакетом не гарантируется. После установки потребуется отдельная проверка владельцем.

## Перед установкой

1. Убедитесь, что система — OpenIndiana Hipster 2026.10 x86_64.
2. Сохраните текущие важные данные и обеспечьте доступ к загрузочной консоли/резервному способу управления системой.
3. Распакуйте ZIP в отдельный каталог, например `/var/tmp/chuwi-touchpad`.
4. Проверьте содержимое:

   ```sh
   cd /var/tmp/chuwi-touchpad/CHUWI-TOUCHPAD-PRODUCTION-OPENINDIANA-2026.10
   ./verify-package.sh
   ```

5. Убедитесь, что команда завершилась `PACKAGE_VERIFY=PASS`.

## Установка

Из распакованного каталога выполните от root:

```sh
./install.sh
```

Скрипт ещё раз проверит точную kernel identity и SHA-256, создаст резервную копию в `/var/backups/chuwi-touchpad/<UTC timestamp>`, установит файлы и зарегистрирует aliases без загрузки модулей.

Путь резервной копии будет показан в выводе и сохранён в:

`/var/backups/chuwi-touchpad/LAST-INSTALL-BACKUP`

Для применения конфигурации может потребоваться плановая перезагрузка. Сам install script перезагрузку не выполняет.

## Откат

Прочитайте путь из `LAST-INSTALL-BACKUP`, затем выполните от root:

```sh
./uninstall.sh /var/backups/chuwi-touchpad/<UTC timestamp>
```

Либо напрямую:

```sh
./rollback.sh /var/backups/chuwi-touchpad/<UTC timestamp>
```

Откат восстанавливает прежние версии файлов и удаляет только те aliases, которые были добавлены этим установщиком. Скрипт не выгружает модули и не выполняет аппаратных операций.

## После установки

Сначала проверьте состояние драйверов и системный журнал штатными средствами OpenIndiana. Не выполняйте ручные I²C/MMIO/GPIO probes. Проверьте курсор, отсутствие начального скачка, lift/recontact, физические левый и правый клики. Сохраните диагностический журнал, если HID Descriptor не читается.

Физическая приёмка остаётся отдельной задачей и должна быть подтверждена владельцем на самом ноутбуке.

## Идентичность сборки

Точный kernel commit/tree, repository commit, production run ID, workflow ID, PATCH 0025/0026 SHA-256 и canonical manifest SHA-256 указаны в `BUILD-IDENTITY.txt`.
