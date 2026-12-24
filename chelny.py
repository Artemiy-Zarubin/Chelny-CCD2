"""Chelny for CCD2. Local builds, open geometry checks and explicit installation."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from tools.pipeline import ROOT, OUT, run, compile_map
from tools import local_game as game


def command_line():
    parser = argparse.ArgumentParser(description='Набережные Челны • City Car Driving 2.0')
    commands = parser.add_subparsers(dest='command', required=True)
    search = commands.add_parser('find', help='Поиск по адресу, OSM ID, коду дороги или старта')
    search.add_argument('query', nargs='+')
    check = commands.add_parser('check', help='Проверить карту без CCD2 и Node.js')
    check.add_argument('--city', action='store_true', help='Включить здания, арки, дворы и переходы')
    preview = commands.add_parser('preview', help='Снять ракурс сцены без игры')
    preview.add_argument('views', nargs='*', metavar='VIEW')
    preview.add_argument('--list', action='store_true', help='Вывести названия камер')
    preview.add_argument('--browser', help='Путь к Chrome, Edge или Chromium')
    group = preview.add_mutually_exclusive_group()
    group.add_argument('--cached', action='store_true', help='Снять уже собранную сцену без пересборки')
    group.add_argument(
        '--only', nargs='+', metavar='OSM', help='Пересобрать только выбранные дома после check --city'
    )
    for key, desc in [
        ('build', 'Собрать и перепроверить три файла в work/stage'),
        ('status', 'Проверить совместимость и состояние установки'),
        ('install', 'Показать план установки или применить его'),
        ('restore', 'Показать план возврата исходной навигации или применить его'),
    ]:
        sub = commands.add_parser(key, help=desc)
        sub.add_argument(
            '--game', default=os.getenv('CCD2_ROOT'), help='Папка с CityCarDriving2/Content или CCD2_ROOT'
        )
        if key == 'build':
            sub.add_argument('--original-nav', type=Path, help='Папка с двумя исходными BMAP версии 262')
            sub.add_argument(
                '--match-release',
                action='store_true',
                help='Потребовать побайтное совпадение с последним выпуском карты',
            )
        if key in ('install', 'restore'):
            sub.add_argument(
                '--apply', action='store_true', help='Внести изменения, по умолчанию только просмотр'
            )
    return parser.parse_args()


def require_node():
    if not shutil.which('node') or not (ROOT / 'src/node_modules/ooz-wasm').is_dir():
        raise game.MapError('Нужны Node.js и зависимости. Выполните npm ci --prefix src --ignore-scripts.')


def browser_path(override):
    if override:
        candidates = [override]
    else:
        candidates = [os.getenv('CCD_TEST_CHROME'), shutil.which('google-chrome'), shutil.which('chromium')]
        for base in ('ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'):
            if os.environ.get(base):
                candidates += [
                    Path(os.environ[base]) / f
                    for f in (
                        'Google/Chrome/Application/chrome.exe',
                        'Microsoft/Edge/Application/msedge.exe',
                    )
                ]
    for file in candidates:
        if file and Path(file).is_file():
            return str(Path(file).resolve())
    raise game.MapError('Для снимков укажите --browser с путём к Chrome, Edge или Chromium.')


def preview(args):
    views = game.read_json(ROOT / 'data/views.json')
    if args.list:
        print(' '.join(views))
        return
    selected = args.views or ['Gate27']
    if any(v not in views for v in selected):
        raise game.MapError('Неизвестный ракурс. Список доступен через preview --list.')
    require_node()
    chrome = browser_path(args.browser)
    if args.cached:
        if not (OUT / 'preview.json').is_file():
            raise game.MapError('Сначала сделайте снимок без --cached.')
    elif args.only:
        if not (OUT / 'built.json').is_file():
            raise game.MapError('Сначала выполните check --city.')
        run(sys.executable, '-u', 'src/study.py', *args.only)
    else:
        run(sys.executable, '-u', 'src/city_v2.py', '--preview')
    for name in selected:
        run('node', 'survey.mjs', name, cwd=ROOT / 'src', extra={'CCD_TEST_CHROME': chrome})
        print(OUT / f'survey-{name}.jpg')


def main():
    if sys.version_info < (3, 11) or not __debug__:
        raise game.MapError('Нужен Python 3.11+ без ключа -O.')
    args = command_line()
    if args.command == 'build' and args.original_nav:
        args.original_nav = args.original_nav.resolve(strict=True)
    if getattr(args, 'game', None):
        args.game = Path(args.game).expanduser().resolve(strict=True)
    if getattr(args, 'browser', None):
        args.browser = Path(args.browser).expanduser().resolve(strict=True)
    os.chdir(ROOT)
    if args.command == 'find':
        from tools.places import scan

        return scan(' '.join(args.query))
    (OUT / 'textures').mkdir(exist_ok=True, parents=True)
    if args.command == 'check':
        run(sys.executable, '-u', 'src/offline.py', 'city' if args.city else 'roads')
    elif args.command == 'preview':
        preview(args)
    else:
        paths = game.validate_selection(args.game)
        if args.command == 'build':
            require_node()
            game.require_base(paths)
            game.prepare_reference(paths, args.original_nav)
            game.RECORD.unlink(missing_ok=True)
            stamp = game.source_stamp()
            compile_map(paths[game.BASE])
            files = game.verified()
            name, release = list(game.releases().items())[-1]
            if args.match_release and files != release:
                raise game.MapError(
                    f'Сборка отличается от {name}. Сравните исходные данные, шрифты и версии зависимостей.'
                )
            game.remember_build(stamp)
            print(json.dumps(files, indent=2))
            print(f'Совпадает с {name}.' if files == release else 'Собрана модифицированная карта.')
            print('Проверено локально. Файлы игры не менялись.')
        elif args.command == 'status':
            game.require_base(paths)
            actual = game.inventory(paths)
            print(game.BUILD['target'], game.identify(paths, actual))
            print(json.dumps(actual, indent=2))
        else:
            game.deploy(paths, restore=args.command == 'restore', apply=args.apply)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, game.MapError, subprocess.CalledProcessError) as error:
        print('Ошибка •', error, file=sys.stderr)
        sys.exit(1)
