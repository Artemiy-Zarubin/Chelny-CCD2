# Происхождение данных и материалов

[К проекту](README.md) · [Участие](CONTRIBUTING.md)

## Код, документация и материалы авторов

Собственный код, инструкции и оригинальные элементы оформления проекта доступны по [MIT](LICENSE) в объёме прав, которыми располагают участники. Условия сторонних источников приведены ниже. Названия компаний, магазинов и объектов на улицах служат для идентификации мест. Права на товарные знаки остаются у их владельцев.

Это неофициальная карта для City Car Driving 2.0. Игра, движок, игровые модели, шрифты Windows и файлы навигации CCD2 в исходную поставку не входят. Для создания локальной сборки используется совместимая установка игрока. Сгенерированные PAK и BMAP содержат данные базовой игры. Лицензия на код проекта не предоставляет прав на их распространение. Для игроков предусмотрен установщик, который собирает карту из локальной копии игры.

## Геометрия города

**© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)**. База [data/city.json](data/city.json) и производные картографические данные OSM распространяются под [Open Database License 1.0](LICENSES/ODbL-1.0.txt). [Оригинал условий](https://opendatacommons.org/licenses/odbl/1-0/).

Файл объединяет открытые выгрузки OSM для части Набережных Челнов. [area.py](src/area.py) собирает внешние контуры зданий из отношений, [geodata.py](src/geodata.py) оставляет необходимые генератору теги. Порядок линий сохранён. Личные поля редакторов и контактные теги исключены. Исправления и приближения геометрии, высот и дорожных связей доступны в [исходниках генератора](src). Для воспроизведения текущей версии используйте приложенный снимок данных.

При показе изображения карты сохраняйте видимую подпись «© OpenStreetMap contributors» со ссылкой на [условия OSM](https://www.openstreetmap.org/copyright). При распространении изменённой базы сохраняйте уведомление и доступ к ней на условиях ODbL. [Рекомендации OSMF по атрибуции](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines).

[Окрестности](data/surroundings.json) — контуры домов, леса и воды за границей карты — тоже получены из OpenStreetMap и распространяются под ODbL 1.0.

## Рельеф

[Фрагмент высот](data/elevation.json) извлечён из [Mapzen Terrain Tiles, Skadi N55E052](https://s3.amazonaws.com/elevation-tiles-prod/skadi/N55/N55E052.hgt.gz). SRTM data courtesy of the U.S. Geological Survey. [Сведения Tilezen об источниках](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). [terrain.py](src/terrain.py) берёт локальную выборку и сглаживает профиль проезда. Высота путепровода и уклоны являются параметрами модели.

[Поверхность рельефа](data/relief.json) рассчитана по Copernicus DEM GLO-30, лист N55 E052. Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. [Описание набора](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM). В репозитории хранятся только коэффициенты сглаженной поверхности. Исходная матрица высот не распространяется.

## Текстуры

Материалы в [assets/cc0](assets/cc0) распространяются по [CC0 1.0](LICENSES/CC0-1.0.txt).

| Файл | Страница материала |
|---|---|
| `clean_asphalt.jpg` | [Poly Haven · Clean Asphalt](https://polyhaven.com/a/clean_asphalt) |
| `asphalt_02.jpg` | [Poly Haven · Asphalt 02](https://polyhaven.com/a/asphalt_02) |
| `concrete_pavement.jpg` | [Poly Haven · Concrete Pavement](https://polyhaven.com/a/concrete_pavement) |
| `concrete_floor_01.jpg` | [Poly Haven · Concrete Floor 01](https://polyhaven.com/a/concrete_floor_01) |
| `rough_concrete.jpg` | [Poly Haven · Rough Concrete](https://polyhaven.com/a/rough_concrete) |
| `plastered_wall_04.jpg` | [Poly Haven · Plastered Wall 04](https://polyhaven.com/a/plastered_wall_04) |
| `red_bricks_04.jpg` | [Poly Haven · Red Bricks 04](https://polyhaven.com/a/red_bricks_04) |
| `yellow_brick.jpg` | [Poly Haven · Yellow Brick](https://polyhaven.com/a/yellow_brick) |
| `grass004.jpg` | [ambientCG · Grass 004](https://ambientcg.com/view?id=Grass004) |
| `city_lawn.jpg` | Производная от Grass 004, [make_textures.py](tools/make_textures.py) |
| `avenue_asphalt.jpg` | Создана программно, [make_textures.py](tools/make_textures.py) |
| `grey_panel.jpg` | Производная от Rough Concrete, [make_textures.py](tools/make_textures.py) |
| `kerb_stone.jpg` | Производная от Concrete Floor 01, [make_textures.py](tools/make_textures.py) |
| `facade_paint.jpg` | Производная от [Painted Plaster Wall](https://polyhaven.com/a/painted_plaster_wall), [make_textures.py](tools/make_textures.py) |
| `roofing_felt.jpg` | Производная от [Bitumen](https://polyhaven.com/a/bitumen), [make_textures.py](tools/make_textures.py) |
| `metal_sheet.jpg` | Производная от [Corrugated Iron 02](https://polyhaven.com/a/corrugated_iron_02), [make_textures.py](tools/make_textures.py) |
| `granite_tile.jpg` | Производная от [Granite Tile 04](https://polyhaven.com/a/granite_tile_04), [make_textures.py](tools/make_textures.py) |
| `*_normal.jpg`, `*_mask.jpg` | Рельеф и шероховатость тех же материалов Poly Haven, [make_textures.py](tools/make_textures.py) |
| `summer_clouds.png` | Маска облаков из панорамы [Kloofendal 48d Partly Cloudy](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky), [make_textures.py](tools/make_textures.py) |

Условия поставщиков опубликованы на страницах [Poly Haven](https://polyhaven.com/license) и [ambientCG](https://docs.ambientcg.com/license/). В репозиторий включены непосредственно используемые изображения материалов.

Четыре изображения `ApartmentWindows`, `Glass`, `Loggia` и `Peace` созданы с помощью генератора изображений. [Запросы и происхождение](assets/textures/PROMPTS.md) сохранены рядом с PNG. Роспись на 26/08 интерпретирована художественно. Вывески и адресные таблички рисуются программно из локальных шрифтов. Изображения в `docs/images` получены рендером исходной геометрии и материалов проекта. Они не показывают работу симулятора.

## Учебные маршруты

Порядок улиц в [exam.json](data/exam.json) взят со схем автошколы «Профессионал» ([страница источника](https://prof-116.ru/obuchayushchimsya/ekzamenatsionnye-marshruty)), схем учебного центра «Лидер», согласованных с РЭО ГИБДД г. Набережные Челны ([страница источника](http://www.lider16.ru/skhema-marshrutov)), и из открытых видеозаписей проездов автоинструкторов на Rutube. Ссылки указаны у каждого маршрута. Изображения схем и кадры видео в репозиторий не включены.

## Визуальные ориентиры

Внешние фотографии, уличные панорамы и спутниковые снимки использовались только для просмотра: сверялись цвета, этажность, ритм фасадов, породы деревьев, ограждения и состояние асфальта. Координаты, текстуры и изображения из них не переносились. В репозитории нет копий этих материалов.

- [Питерский квартал, фотографии стройки](https://realty.yandex.ru/naberezhnye_chelny/kupit/novostrojka/piterskij-kvartal-2786600/hod-stroytelstva/) и [описание проекта](https://m2.ru/naberezhnyye-chelny/novostroyki/zhk-piterskii-kvartal-10193/)
- [27-й комплекс](https://nashichelny.ru/avtozavod/27), [52-й комплекс](https://nashichelny.ru/avtozavod/52#52_34) и [63-й комплекс](https://nashichelny.ru/avtozavod/63)

## Инструменты

При работе с исходниками зависимости устанавливаются отдельно. Установщик включает среду CPython с Tcl/Tk, Pillow, NumPy, Shapely, Node.js 22.16.0 и ooz-wasm 2.0.0. Для упаковки используется PyInstaller 6.22.3. Тексты лицензий доступны через окно «Лицензии». Исходники отдельного компонента [ooz-wasm 2.0.0](https://github.com/SnosMe/ooz-wasm/tree/ebed82851988add824e092dc4db320c8fa39aaca) распространяются под GPL-3.0-or-later. При выпуске приложите их архив рядом с EXE. Списки версий находятся в [requirements.txt](requirements.txt), [package-lock.json](src/package-lock.json) и [packages.lock.json](tools/NativeCheck/packages.lock.json). У каждой зависимости своя лицензия. Каталоги с установленными библиотеками и скомпилированные инструменты исключены из Git.

Тексты стандартных лицензий получены из [SPDX License List](https://github.com/spdx/license-list-data/tree/main/text). В MIT указаны участники проекта.
