# AX101 RUN217-RC5-TL72 · Tray 1.4.19

**READY FOR INDEPENDENT REVIEW / HARDWARE ACCEPTANCE PENDING / INSTALLATION HOLD**

Technical Team Lead получает один кандидат на повторное ревью. Версия 1.4.17 не прошла аппаратную приёмку. У 1.4.18 два программных блокера. На ноутбуке никаких действий не выполнялось. Новая версия испытана на Linux. Нативная OpenIndiana и физическая AX101 — NOT RUN.

| Вопрос | Где проверять |
|---|---|
| Что изменилось и почему | REPORT-RU.md, DHCP-RU.md, CONTRACT-RU.md, TL01-TL72.tsv |
| Какие функции и файлы затронуты | Audit/changes70.tsv, Audit/functions.tsv, entrypoints.tsv, files.tsv, install.tsv и карты полей |
| Что воспроизводится | REPLAY-RU.md, TEST-MATRIX-RU.md, METHODS.tsv, Matrix, Logs.zip и Screenshots.zip |
| Где исходное решение TL | AX101-TL70-HOLD-TL71-TL72.zip с материалами 00–02 и исходными проверками |
| Где код и доказательства | Sources.zip, SOURCE-BLOBS.tsv, COMMITS.txt, TL72.diff, Audit/diffs, SHA256SUMS |
| Установщик и возврат | AX101-RUN217-RC5-TL72-Installer.zip, INSTALL.txt и ROLLBACK.txt образуют одну пару команд для этого ZIP. UPDATE-RU.md и Recovery описывают родителя. Команды не выполнять при HOLD |
| Непроверенные условия | HARDWARE-RU.md, IWX-RU.md, Audit/branch-sites.tsv |

Исходный коммит приложения 4668c6b1e037b1d12049a62f5bc1ddb9b2ab65a0. SHA-256 установщика d7f2ac273b94b4c2915e96e6513678ac6410985f1ecb0a76826e60a654e4a855. Сохранены iwx из запуска 50342435105, Firmware API 77, ABI, SMF и RBAC. Переход с TL66 требует возврата на TL42 по транзакции TL66. Старые ZIP — контрольные материалы.

Сначала сверить внешний SHA-256 с сообщением передачи и выполнить REPLAY-RU.md. Затем сравнить прежние и новые результаты для TL71 и TL72 в Logs.zip, каталог tl72. В engineering сохранены дополнительные отказы при повторном аудите. Обязательно проверить отрицательные контроли. Статус не даёт разрешения на установку или аппаратные испытания.
