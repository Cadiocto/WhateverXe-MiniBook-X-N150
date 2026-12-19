# AX101 RUN217-RC5-TL70 · Tray 1.4.18

**READY FOR INDEPENDENT REVIEW / HARDWARE ACCEPTANCE PENDING / INSTALLATION HOLD**

Technical Team Lead получает один кандидат на повторное ревью. Версия 1.4.17 не прошла аппаратную приёмку. На ноутбуке никаких действий не выполнялось. Новая версия испытана на Linux. Нативная OpenIndiana и физическая AX101 — NOT RUN.

| Вопрос | Где проверять |
|---|---|
| Что изменилось и почему | REPORT-RU.md, CONTRACT-RU.md, TL01-TL70.tsv |
| Какие функции и файлы затронуты | Audit/functions.tsv, entrypoints.tsv, files.tsv, install.tsv и карты полей |
| Что воспроизводится | REPLAY-RU.md, TEST-MATRIX-RU.md, METHODS.tsv, Matrix, Logs.zip и Screenshots.zip |
| Где исходное решение TL | AX101-TL66-FULL-REVIEW-TL67-TL70.zip с материалами 00–05 и исходными проверками |
| Где код и доказательства | Sources.zip, SOURCE-BLOBS.tsv, COMMITS.txt, TL70.diff, Audit/diffs, SHA256SUMS |
| Установщик и возврат | AX101-RUN217-RC5-TL70-Installer.zip, INSTALL.txt и ROLLBACK.txt образуют одну пару команд для этого ZIP. UPDATE-RU.md и Recovery описывают родителя. Команды не выполнять при HOLD |
| Непроверенные условия | HARDWARE-RU.md, IWX-RU.md, Audit/branch-sites.tsv |

Исходный коммит приложения cc13df1007f31d425aea7368da446535dcb74d73. SHA-256 установщика a62bc25130535db7114efb7a0ac0d2053dad2d14a3e0a89e614da3a7ef468fec. Сохранены iwx из запуска 50342435105, Firmware API 77, ABI, SMF и RBAC. Переход с TL66 требует возврата на TL42 по транзакции TL66. Старые ZIP — контрольные материалы.

Сначала сверить внешний SHA-256 с сообщением передачи и выполнить REPLAY-RU.md. Затем сравнить прежние и новые результаты для своей остановки DHCP, отказа OFF, разновременного чтения после WPA и ложного конфликта. Обязательно проверить отрицательные контроли. Статус не даёт разрешения на установку или аппаратные испытания.
