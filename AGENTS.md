# Памятка ИИ-агентам, работающим с картой

Задача репозитория — редактируемая карта Набережных Челнов для City Car Driving 2.0. Основной язык проекта и отчётов — русский. Начни с [README](README.md), посмотри `git status --short` и [границы лицензий](NOTICE.md). Сохрани незакоммиченные правки автора.

## Куда идти в первую очередь

- Сборка начинается в [chelny.py](chelny.py). Последовательность шагов задаёт [tools/pipeline.py](tools/pipeline.py). Главный генератор — [src/city_v2.py](src/city_v2.py) → `build()`.
- Контуры и узлы находятся в `data/city.json`. Ищи точный адрес или ID через `python chelny.py find "27/14"`, `find "Эссен"`, `find "Y2+"`, `find 52106038`. Команда показывает ориентир в метрах и места в коде. Совпадение строки ещё не подтверждает, что эта ветка строит объект.
- Не начинай со старой функции `scene.build()`. Модуль [scene.py](src/scene.py) нужен активной сборке для координат, общих примитивов и списков `roads`, `boxes`. Рабочая раскладка проходит через `streetscape.layout()` → `avenues.construct()` → `extension.eastside()`.
- `work/` пересоздаётся. Не редактируй вручную `scene.json`, `nav.json`, `built.json`, `stage` и кэш ресурсов. Сравнивай с ними результат. Установочная папка CCD2 не является рабочим деревом.
- [data/build-262.json](data/build-262.json) фиксирует оригинал игры и эталон v11. Не подгоняй хеши или тесты под неисправный результат. Для обычной авторской правки достаточно `build` без `--match-v11`.

## Карта зависимостей

| Что нужно изменить | Где искать | Что проверить после изменения |
|---|---|---|
| Название, точка старта, отступ от оси | [starts.json](data/starts.json), `starts.validate`, `streetscape.starting_points`. `district.POINTS` создаётся из тех же записей | `qa.sweep` проверяет пятно машины. В сборке `verify_map` связывает меню, координаты и акторы |
| Ось, число полос, съезд, профиль | [avenues.py](src/avenues.py), [extension.py](src/extension.py), `junctions.SURVEY`, `scene.offset`, `terrain.deck` | `check`, `route_test`, `bends.inspect`, `check_surface`. Проверить оба направления и соседние узлы |
| Внешний вид дороги, зебра и бордюр | `streetscape.road_surface/paint/equipment`, `carpet.carriageways`, `boulevard`, `striping`, `islands`, `subgrade` | Пересечения покрытия, высота, все повороты, остановочные линии. Для MY и OY сверить `avenues.SURVEY_CROSSINGS` |
| Кольцо, приоритет, класс ТС, затор | [flow.py](src/flow.py) → `profile/preferred/transfer_cost`, `traffic.assign/assemble`. Для видимых знаков — `priority.junction_equipment` | `priority_test.verify_rules`, `vehicle_test.directions`, `route_test.trips`. Проверить въезд, обе дуги, съезд и обратный маршрут |
| Фазы и светофоры | `junctions.SURVEY`, `junctions.green_axis`, `traffic.controls`, `light.py`, `native.py` | `certify.validate_network`, `survey_test`. Сверить указатели полос, разрешённые движения и положение оборудования |
| Двор, парковка, пешеходы | `extension.courtyards/infill`, `lots`, `forecourt`, `parked`, `realwalks`, `transit`, [zebras.py](src/zebras.py) | `pedestrian_test`, `qa_walks`, `survey_test`. Проверить связность обеих сторон перехода и отсутствие препятствий |
| Дом | `architecture.build_footprints/envelope` → `housing.typology`, `facades.classify/house`, `complexes.MODELS` | Контур, высота, подъезды, коллизии и двор. `building_test.geometry` и тот же кадр до/после |
| Дома 27/14–16, 52/34 и арки | `polyakova.MOSCOW` → [moskovsky.py](src/moskovsky.py) → `passages/portal_shell/build` | `arcades_test.check`. Сохранить свободный проезд и различать проезд для игрока и активную дорогу ИИ |
| Яшьлек 10А–10Г, 63-й комплекс, «Эссен» | `polyakova.PETERS`, `petersburg.build`, `polyakova.py`, `essen.py`, `mall_detail.py` | `PiterSky`, `View63`, `Shop`, `Gate27`. Уточнить факт по источнику и дате |
| Материалы, номера домов, вывески | `assets/`, `finishes.SURFACE`, `cladding`, `extra_atlas`, `frontsigns`, `street_atlas`, `artmesh.Surfaces` | Сохранить координаты UV, режим RGB, размеры. Не добавлять файлы шрифтов и фото с неясными правами |
| Схема миникарты, регион, упаковка | `carto.mjs`, `district.py`, `artmesh.py`, `native.py`, `overlay.py`, `bmap.py`, `network.py` | Полная сборка и [NativeCheck](tools/NativeCheck). Пары BMAP должны проходить обратную сериализацию |
| Просмотрщик | [views.json](data/views.json), `study.py`, `survey.mjs` и `survey.js` | `preview --list`, `preview Gate27 Shop`. Результат — рендер модели, в нём нет игрового ИИ |
| Установка и возврат | [tools/local_game.py](tools/local_game.py), [tests/test_installer.py](tests/test_installer.py) | Искусственные файлы во временной папке, отказ при изменённых файлах и откат при сбое |

## Инварианты

1. Геометрия задана в метрах. Узлы OSM идентифицируются строками. `scene.local` переводит их в локальные XY, `position` — в BMAP, `ue` — в координаты уровня. Не смешивай локальные метры, градусы, радианы и сантиметры движка. Не компенсируй ошибку одной улицы глобальными `SHIFT` и `ROT`.
2. У дороги есть физическая поверхность, отрисовка и независимые полосы навигации. Новая линия сама по себе не даёт маршрута. Узел в `traffic.divide` образуется по общей точке или порту. Сверь Z на пересечениях и съездах.
3. Для каждого класса машины у каждой полосы должен остаться допустимый выезд с **положительным** весом и путь возврата. `QUIET`, `HGV_FREE` и `COURTS` имеют разный смысл. Не лечи очередь глобальным выключением трафика.
4. Видимый знак «Уступите дорогу» и флаг в навигации проверяются отдельно. На кольце в v11 главная дорога идёт по кольцу. При добавлении нового въезда обоснуй изменение ожидаемых чисел и добавь маршрут.
5. Активный переход требует подходов, связей в `zebras.assemble_crossings`, корректного порядка полос и безопасной физической поверхности. Декоративный тротуар может не входить в `activeWalks`.
6. В `check` используется пустой базовый мир с синтетическим шаблоном сигнала. Из него нельзя установить карту. `build` использует оригинальные файлы и повторно читает результаты. Не отключай `assert` через `-O`.
7. Порядок линий OSM влияет на начальные значения генераторов фасадов. Не сортируй весь `city.json` при мелкой правке. Сохраняй `lane_markings`, `entrance`, `building:levels` и привязки общих узлов.
8. Сцена и массивы общие внутри процесса. Запускай шаги через CLI отдельными процессами. Не запускай две сборки в одном рабочем каталоге. В PowerShell сразу выставляй UTF-8. Во фронтенд комментарии не добавляй.

## Команды перед сдачей

Команды ниже предполагают активное окружение с `requirements-dev.txt`. В Windows без активации вместо `python` используй `.\.venv\Scripts\python.exe`, вместо `ruff` — `.\.venv\Scripts\ruff.exe`.

```powershell
[Console]::OutputEncoding = $OutputEncoding = [Text.UTF8Encoding]::new($false)
$env:PYTHONUTF8 = '1'
python -m unittest discover -s tests -v
ruff format --check src tools tests chelny.py
ruff check --select F821,F822,F823,E9 src tools tests chelny.py
python chelny.py check --city
git diff --check
```

Для быстрой итерации используй `check`. Для фасада после `check --city` удобно выполнить `preview Gate27 --only 54224564`. Верни полную сцену командой `preview Gate27`. Флаг `--cached` покажет последнюю собранную сцену, включая изолированный дом. После подготовки изменений к коммиту проверь `python tests/public_tree.py` и `git diff --cached --check`.

## Границы действий

- Без явной просьбы не запускай CCD2, не останавливай пользовательские процессы, не применяй `install --apply` или `restore --apply`, не публикуй исходники и релизы. Для карт и скриншотов используй локальный просмотрщик.
- Никогда не добавляй в Git или загружаемые отчёты файлы игры, сгенерированный PAK, BMAP, дампы, ключи, логи с путями к профилю или приватные копии из `work/`. Передавай только разрешённые исходники и ссылки на внешние наблюдения.
- Не меняй исполняемые файлы, защиту, клиент Steam и сохранения. Если версия не совпадает, зафиксируй неподдерживаемую сборку. Не отключай проверку версии.
- В отчёте отделяй измеренные факты от предположений и явно указывай, какие тесты реально выполнены. Статический прогон не подтверждает поведение очереди в игре.
