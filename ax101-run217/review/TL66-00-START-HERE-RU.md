# Intel AX101 · RUN217-RC5-TL66 · Tray 1.4.17

**READY FOR INDEPENDENT REVIEW / HARDWARE ACCEPTANCE PENDING / INSTALLATION HOLD**

Для повторного независимого ревью Technical Team Lead. Установка на ноутбук остаётся закрытой. Повторите квалификацию на отдельной Linux по REPLAY-RU.md. Для ревью запускать INSTALL.txt и ROLLBACK.txt не требуется.

В модели клиент, уже ожидающий при загрузке, может получить рабочую аренду после отказа в старом адресе, задержки carrier или BUSY. Исчезновение мобильной точки запускает возврат на разрешённую домашнюю сеть. При отказе только внешнего доступа и выключенной опции смены сети остаётся текущая связь. Для автоматического входа в открытую сеть требуется явное согласие на её профиль.

| Что проверить | Материал |
|---|---|
| TL65, TL66, ограничения и сопутствующие дефекты | REPORT-RU.md, CONTRACT-RU.md |
| Первичные материалы и неизменённые проверки Team Lead | AX101-TL64-HOLD-TL65-TL66.zip |
| Полный повтор в чистом каталоге | REPLAY-RU.md, verify-rc5.py, repeat-all.sh |
| Сборка по Git и дополнительная проверка задержек | Rebuild/README.md, Rebuild/verify-final.sh, Rebuild/crosscheck.py |
| 633 предыдущих метода, 14 дополнительных и отдельная серия из 88 случаев | TEST-MATRIX-RU.md, METHODS.tsv, Matrix/TL66-independent.tsv |
| События до и после исправлений, контрольные точки и 130 снимков GTK | Logs.zip, Screenshots.zip |
| Исходники и изменения | BUILD.txt, Sources.zip, SOURCE-BLOBS.tsv, COMMITS.txt, TL66.diff от 1.4.16 и TL66-versus-parent.diff от 1.4.9 |
| Свидетельства для саморевью | TL66-timing.diff, TL66-policy.diff, illumos-tl66.zip |
| Прежний модуль и отдельное предложение по таймеру TX | ACTIONS.json, IWX-RU.md, driver.patch, Logs.zip в native и ci |
| Только после отдельного решения | HARDWARE-RU.md, UPDATE-RU.md, INSTALL.txt, ROLLBACK.txt, Recovery |

Исходный снимок приложения c3e462bb8e320926351c88649270715342a810f4. Внутренний файл AX101-RUN217-RC5-TL66-Installer.zip имеет SHA-256 b502be3acdab08b1d7e5158161906195045cd291dd8c8a2526fd35a7542345ba. INSTALL.txt проверяет его имя и байты до исполнения кода.

Для установленной TL62 требуется штатный предварительный возврат с 1.4.15 на 1.4.9. Команда для исходной версии находится в Recovery/TL62/ROLLBACK.txt. INSTALL.txt в корне относится только к этапу после возврата. ROLLBACK.txt в корне возвращает 1.4.17 на 1.4.9. Не применять исторические установщики для самостоятельной установки.

RUN217-STATE.md в корне относится к фиксации исходников. Состояние после квалификации записано в Logs.zip/state-after-qualification.md. Результат повтора из окончательного ZIP и его внешний SHA-256 публикуются отдельно в ветке agent/ax101-run217-full-wifi, файл ax101-run217/evidence/tl66-verified.json. После этого запуска ZIP не изменяется.
