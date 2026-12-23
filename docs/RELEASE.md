# Подготовка репозитория и релиза

[К проекту](../README.md) · [Проверки](TESTING.md) · [Условия использования](../NOTICE.md)

## Первое размещение на GitHub

Рекомендуемое имя — `Chelny-CCD2`. Описание — «Карта Набережных Челнов для City Car Driving 2.0. Редактируемые дороги, фасады и трафик». Подходящие темы — `city-car-driving`, `naberezhnye-chelny`, `openstreetmap`, `modding`, `python`.

Перед публикацией проверьте, что владелец проекта согласен на [MIT для кода](../LICENSE) и условия [сторонних материалов](../NOTICE.md). В локальном Git уже есть ветка `main` и исходная версия `v11`. Для публикации подойдёт пустой репозиторий без дополнительных README, лицензии и gitignore. Перед первой отправкой проверьте адрес назначения и состав истории. Не загружайте папку рабочего стола через файловый менеджер.

```powershell
[Console]::OutputEncoding = $OutputEncoding = [Text.UTF8Encoding]::new($false)
git status --short --branch
git remote -v
git log --oneline --decorate
git ls-files -- work .venv src/node_modules
python tests/public_tree.py
```

Последняя команда Git со списком локальных папок должна вернуть пустой результат. Проверяющий скрипт рассматривает текущий индекс, поэтому дополнительно проверяйте более ранние коммиты ветки.

**Только после решения владельца о публикации** замените `OWNER` настоящим именем организации или владельца. Если `origin` уже существует, сначала сверьте его URL и пропустите добавление.

```powershell
[Console]::OutputEncoding = $OutputEncoding = [Text.UTF8Encoding]::new($false)
git remote add origin https://github.com/OWNER/Chelny-CCD2.git
git remote -v
git push -u origin main
git push origin refs/tags/v11
```

Проверьте отображение README, доступность Issues и успешное выполнение [проверки карты](../.github/workflows/check.yml). В репозитории есть три формы сообщений и шаблон pull request. Включите проверку ветки `main` через pull request в настройках общего проекта, если это нужно команде. [Документация GitHub по настройке Actions](https://docs.github.com/en/actions/tutorials/build-and-test-code/python) и [формам Issues](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms).

## Выпуск исходников

На чистом дереве проверьте тесты, обновите [историю](../CHANGELOG.md) и используйте отдельный тег для каждого релиза. Не перемещайте уже опубликованный `v11`. Для проверки первого тега в терминале с активным окружением достаточно команд ниже.

```powershell
[Console]::OutputEncoding = $OutputEncoding = [Text.UTF8Encoding]::new($false)
New-Item -ItemType Directory -Force -Path dist | Out-Null
git archive --format=zip --output=dist/Chelny-CCD2-v11-source.zip v11
python tests/public_tree.py --zip dist/Chelny-CCD2-v11-source.zip
Get-FileHash -Algorithm SHA256 -LiteralPath 'dist/Chelny-CCD2-v11-source.zip'
```

Для страницы Releases подойдут архив исходников и его контрольная сумма. В описании укажите поддерживаемую сборку игры, команду проверки без игры, способ локальной сборки и выполненные тесты. Добавьте ссылку на `NOTICE.md`. Не прикладывайте содержимое `work`, игровые пакеты, BMAP или кэш.

## Перед изменением версии игры

Работайте в отдельной ветке. Сохраните совместимость существующих профилей сборок. Получите исходные файлы нужной версии локально, сверьте структуру пакета, форматы и восстановление оригиналов. Добавьте тесты перед включением нового профиля. Простая подмена ожидаемого хеша игры не подтверждает совместимость.
