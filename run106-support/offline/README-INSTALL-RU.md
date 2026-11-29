# Intel AX101 — OpenIndiana Hipster 2026.10 — Chuwi MiniBook X N150

**Этот пакет собран из уже завершённого RUN207. Повторной native-компиляции не было.**

Идентичность оборудования: Intel AX101 8086:54F0, subsystem 8086:0244, функция 00:14.3.
Целевое ядро: illumos-c893fd03ad, AMD64. Firmware: iwx-so-a0-hr-b0-77, API 77.
Рабочий PCI preflight использует FIX-011 Revision 2 parser verify-ax101-prtconf.py.
Происхождение и результаты тестов записаны в manifest.json, build-provenance.txt и evidence/.

## 1. Проверить SHA-256 ZIP до распаковки

Сверьте SHA-256 скачанного ZIP с отдельным файлом ZIP.sha256, полученным вместе с пакетом.
На Linux/Unix:

~~~sh
sha256sum -c AX101-OpenIndiana-Hipster-2026.10-CHUWI-N150-OFFLINE-INSTALL.zip.sha256
~~~

На OpenIndiana, если sha256sum отсутствует:

~~~sh
digest -a sha256 AX101-OpenIndiana-Hipster-2026.10-CHUWI-N150-OFFLINE-INSTALL.zip
~~~

Хэш должен совпасть с выданным отдельно. При несовпадении ZIP не использовать.

## 2. Распаковать пакет

Распакуйте ZIP в отдельный каталог:

~~~sh
mkdir -p /var/tmp/ax101-run207
cd /var/tmp/ax101-run207
unzip /путь/к/AX101-OpenIndiana-Hipster-2026.10-CHUWI-N150-OFFLINE-INSTALL.zip
cd AX101-OpenIndiana-Hipster-2026.10-CHUWI-N150-OFFLINE-INSTALL
~~~

Не перемещайте отдельные скрипты или parser в другие каталоги: относительные пути являются частью проверки.

## 3. Независимая проверка содержимого

Запустите проверку manifest, SHA256SUMS, модуля, firmware и активной цепочки parser:

~~~sh
pfexec ./verify-bundle.sh
~~~

Ожидаемые ключевые строки:

~~~text
FIX011_R2_ACTIVE_INSTALLER_CHAIN=PASS
OFFLINE_DEPENDENCIES=PASS
RUN207_OFFLINE_BUNDLE_VERIFY=PASS
BUNDLE_VERIFY=PASS
~~~

Проверка использует Python 3 standard library и локальные файлы пакета. Сетевые загрузки и pkg update не выполняются.

## 4. Проверить существующий Boot Environment

До установки проверьте список BE:

~~~sh
beadm list
~~~

Убедитесь, что сохранённый BE ax101-before-run203-20261129-120045 существует и доступен для возврата. Не удаляйте его, не переименовывайте и не делайте активным без необходимости. Этот пакет не создаёт и не удаляет Boot Environment автоматически.

Если BE отсутствует или вы не уверены, какой BE активен, остановитесь до установки.

## 5. Обязательный PCI/kernel preflight

Сначала выполните preflight отдельно, от root:

~~~sh
pfexec ./preflight.sh
~~~

Успех возможен только при одновременном подтверждении:
- ядро illumos-c893fd03ad;
- AMD64;
- root;
- один и тот же prtconf -pv Node с vendor/device 8086:54F0;
- subsystem 8086:0244;
- unit-address 14,3;
- полный compatible alias с правильной subsystem identity.

Ожидается PREFLIGHT=PASS и AX101_IDENTITY=PASS.
При PREFLIGHT=NOT_PROVEN, несовпадении ядра или неполных PCI свойствах **не запускайте install.sh**. Не обходите проверку вручную.

## 6. Запуск installer

Только после успешного отдельного preflight:

~~~sh
pfexec ./install.sh /var/tmp/ax101-run207-install-evidence
~~~

Installer повторно выполняет bundle verification и preflight, затем запускает сохранённые R4 процедуры:
- установку модуля и API-77 firmware с резервным копированием прежних файлов;
- регистрацию драйвера;
- контролируемую загрузку и проверку attach;
- физическую проверку AX101/scan с сохранением диагностики.

Не удаляйте старый firmware вручную. Установочный скрипт сохраняет предыдущий firmware в backup-каталоге до замены; rollback возвращает сохранённую копию. Сохраните backup до окончания проверки.

## 7. Проверить регистрацию и attach

После завершения installer проверьте:

~~~sh
grep -E '^iwx[[:space:]]' /etc/name_to_major /etc/driver_aliases
modinfo -c | grep -i iwx
dmesg | tail -n 200
dladm show-phys
~~~

Успешная native VM build, modload/modunload в CI или наличие файла /kernel/drv/amd64/iwx **не доказывают** физический PCI attach. Нужны реальные сообщения ядра и физические результаты с ноутбука.

## 8. Проверка firmware ALIVE и Wi-Fi scan

Диагностика и physical validation сохраняют dmesg, dladm, ifconfig, kstat, firmware ALIVE/API, scan notifications и найденные ESSID/BSSID.
Если attach или firmware ALIVE не подтверждены — сохраните evidence и не считайте сканирование успешным.
WPA2, DHCP, DNS и Интернет являются отдельными последующими acceptance tests.

## 9. Диагностика при отказе

Сначала выполните:

~~~sh
pfexec ./diagnose-ax101.sh > /var/tmp/ax101-run207-diagnostics.txt 2>&1
dmesg > /var/tmp/ax101-run207-dmesg.txt
prtconf -pv > /var/tmp/ax101-run207-prtconf.txt
~~~

Сохраните также каталог install evidence (или путь, переданный installer), evidence/ из bundle и точный текст ошибки. Не удаляйте backup, state file или предыдущий BE до разбора отказа.

## 10. Rollback

Если установка/загрузка не прошла, используйте штатный rollback из того же распакованного bundle:

~~~sh
pfexec ./rollback.sh
~~~

Он пытается контролируемо выгрузить iwx, снять регистрацию только если она была сделана этим установщиком и восстановить сохранённые module/firmware. При ошибке modunload rollback останавливается, не удаляя установленные файлы: не применяйте rm/rem_drv вручную, сохраните диагностику.

Для полной системной отмены изменений перезагрузитесь в ранее сохранённый BE ax101-before-run203-20261129-120045 через штатный механизм OpenIndiana. Не удаляйте его.

---

**Честный статус до физического теста:** Physical PCI attach, Firmware ALIVE, Wi-Fi scan, WPA2, DHCP, DNS и Интернет не подтверждены на Chuwi MiniBook X N150. Это проверенный offline candidate, а не утверждение, что Wi-Fi уже работает.
