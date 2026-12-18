# Восстановление разработки и рабочих версий

Ветка agent/ax101-run217-full-wifi в Cadiocto/WhateverXe-MiniBook-X-N150. Контрольная точка перед началом задания 2bda8b8193ace7d97b6bd1c7962a6a16a83d683b. Исходники кандидата bb4d5345aa027d2e3df2e86754df5f09aec0dbbe. Для служебных записей после отбора исходников применять поле checkpoint из APPLICATION.json. Квитанция готового внешнего архива хранится в GitHub отдельно от самого архива.

## Из Git

    git fetch origin agent/ax101-run217-full-wifi
    git log -1 --format=%H origin/agent/ax101-run217-full-wifi
    git show origin/agent/ax101-run217-full-wifi:ax101-run217/AGENTS.md
    git show origin/agent/ax101-run217-full-wifi:RUN217-STATE.md
    git diff --exit-code e0ea349 bb4d5345aa027d2e3df2e86754df5f09aec0dbbe -- ax101-run217/driver ax101-run217/ci .github/workflows/ax101-run217.yml

До запуска какой-либо сборки проверить активные Actions по изменениям ci/BUILD и workflow. Для данного приложения нужна только повторная упаковка. В чистом дереве исходников приложения получить iwx и SHA256SUMS из артефакта 17249973592 или каталога native в Logs.zip, сверив хеш по ACTIONS.json и SHA-256 самого iwx. Из корня исходников выполнить

    python3 -B ax101-run217/package.py out bb4d5345aa027d2e3df2e86754df5f09aec0dbbe /path/to/native/iwx e0ea34923388e30d878f81ea5b9d85fd8ee96e3c 50342435105
    sha256sum out/AX101-RUN217-Installer.zip

Вместо /path/to/native указать проверенный каталог. Упаковщик выдаёт внутренние имена. Внешнее имя новой пары обязательно содержит RC4-TL42. Правильный SHA-256 установщика bccdca14aa471db9e20437c687fca08c1ba60f99e46c6bbd4e0c743cca8f4da5. Переименование не меняет байты. Не использовать для установки результаты старого задания Installer-for-review.

## Из поставки

Sources.zip соответствует исходной версии приложения. Полный TL42.diff рассчитан от e0ea349, hold.diff от контрольной точки 2bda8b8, RC4.diff от b27ccf2. Базы и протоколы применения 11 патчей перечислены в Logs.zip → local/diffs.log. После распаковки Sources.zip применить git apply --whitespace=nowarn /path/to/state.diff из каталога исходников для получения документов и состояния на момент упаковки. Сравнить RUN217-STATE.md с внешней копией. Не применять оба полных diff друг за другом.

## Восстановление на ноутбуке

Только после допуска и решения владельца. Точный предок текущей транзакции — RUN217-RC3 + TL31 / Tray 1.4.7. За ним идут RUN217-RC2 с TL22/TL23, RUN217 + TL14, RUN216-RC3 + TL13, предыдущая RUN216-RC3 и RUN215. Каталог Recovery содержит отдельные контрольные копии. Для текущей версии использовать исключительно ROLLBACK-RUN217-RC4-TL42.txt. Не смешивать каталоги rollback разных транзакций. Не удалять старые BE. При нарушении исходного состояния остановиться, не обходить проверку. Подробности в UPDATE-RU.md внутри полного выпуска.
