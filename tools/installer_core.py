"""Detection and local compilation for the Windows installer."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from tools import local_game as game
from tools.pipeline import ROOT, OUT

STEPS = {
    'city_v2': (12, 'Строим дороги, дома и дворы'),
    'building_test': (51, 'Проверяем фасады и проезды'),
    'carto': (54, 'Рисуем миникарту'),
    'network': (59, 'Соединяем полосы движения'),
    'survey_test': (63, 'Сверяем переходы и знаки'),
    'native': (66, 'Собираем пакет карты'),
    'route_test': (74, 'Проверяем маршруты'),
    'verify_map': (77, 'Повторно читаем пакет и проверяем покрытие'),
}
FROZEN = getattr(sys, 'frozen', False)


def steam_libraries(root):
    yield root
    config = root / 'steamapps/libraryfolders.vdf'
    if config.is_file():
        for path in re.findall(r'(?im)^\s*"path"\s+"([^"]+)"', config.read_text('utf8', errors='replace')):
            yield Path(path.replace('\\\\', '\\'))


def discover():
    homes = [Path.home() / 'Desktop']
    steam = [Path(os.getenv('ProgramFiles(x86)', 'C:/Program Files (x86)')) / 'Steam']
    if os.name == 'nt':
        import winreg

        for key, name, entries in [
            (r'Software\Valve\Steam', 'SteamPath', steam),
            (r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders', 'Desktop', homes),
        ]:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as entry:
                    entries.append(Path(os.path.expandvars(winreg.QueryValueEx(entry, name)[0])))
            except OSError:
                pass
    candidates = [p / 'CCD2' for p in homes]
    if os.environ.get('CCD2_ROOT'):
        candidates.insert(0, Path(os.environ['CCD2_ROOT']))
    for root in set(steam):
        try:
            for library in steam_libraries(root):
                common = library / 'steamapps/common'
                if common.is_dir():
                    candidates.extend(
                        p
                        for p in common.iterdir()
                        if (p / 'CityCarDriving2/Content/Paks' / game.BASE).is_file()
                    )
        except OSError:
            continue
    return list(
        dict.fromkeys(
            str(p) for p in candidates if (p / 'CityCarDriving2/Content/Paks' / game.BASE).is_file()
        )
    )


def profile_for(digest, profiles):
    candidates = [p for p in profiles if p['original'][game.BASE] == digest]
    if len(candidates) != 1 or candidates[0].get('adapter') != 'ccd2-262':
        raise game.MapError('Эта версия CCD2 пока не поддерживается. Нужна 2.1.1, сборка 262.')
    return candidates[0]


def inspect(folder, progress):
    root = Path(folder).resolve(strict=True)
    if root.name.lower() == 'content':
        root = root.parent
    if root.name.lower() == 'citycardriving2' and (root / 'Content/Paks').is_dir():
        root = root.parent
    paths = game.validate_selection(root)
    if not paths[game.BASE].is_file():
        raise game.MapError('Не найден основной пакет CCD2. Выберите папку игры.')
    profiles = [game.read_json(p) for p in (ROOT / 'data').glob('build-*.json')]
    sha = hashlib.sha256()
    size = paths[game.BASE].stat().st_size
    with paths[game.BASE].open('rb') as stream:
        last = -1
        while buf := stream.read(8 * 1024**2):
            sha.update(buf)
            pct = int(stream.tell() * 96 / size)
            if pct != last:
                progress(pct, 'Проверяем версию CCD2')
                last = pct
    profile = profile_for(sha.hexdigest().upper(), profiles)
    game.BUILD = profile
    game.ORIGINALS = {k: profile['original'][k] for k in game.NAV}
    game.PRISTINE = {**game.ORIGINALS, game.MOD: None}
    current = game.inventory(paths)
    kind = game.identify(paths, current)
    if kind == 'unknown':
        raise game.MapError('Навигация изменена другим модом или установка неполная. Запись отключена.')
    return root, current, kind, profile['target']


def originals(paths, current):
    import bmap

    game.REFERENCE.mkdir(exist_ok=True, parents=True)
    for i, name in enumerate(game.NAV):
        dst = game.REFERENCE / name
        expected = game.ORIGINALS[name]
        if game.digest(dst) == expected:
            continue
        if current == game.PRISTINE:
            blob = paths[name].read_bytes()
        else:
            data = bmap.loads(paths[name].read_bytes())
            for key, count in game.BUILD['navigation'].items():
                if i or key in ('sections', 'junctions'):
                    data[key] = data[key][:count]
            blob = bmap.dumps(data)
        if hashlib.sha256(blob).hexdigest().upper() != expected:
            raise game.MapError('Исходная навигация не подтверждена. Изменения отменены.')
        dst.write_bytes(blob)
    game.prepare_reference(paths)


def compile_map(pak, progress):
    (OUT / 'textures').mkdir(exist_ok=True, parents=True)
    game.RECORD.unlink(missing_ok=True)
    stamp = game.source_stamp()
    env = dict(os.environ, CHELNY_OFFLINE='0', CHELNY_PAK=str(pak), PYTHONUTF8='1', PYTHONHASHSEED='0')
    for key in ('NODE_OPTIONS', 'NODE_PATH', 'PYTHONOPTIMIZE', 'CHELNY_FONTS'):
        env.pop(key, None)
    for name, (pct, label) in STEPS.items():
        progress(pct, label)
        if name == 'carto':
            args = [str(ROOT / 'node.exe') if FROZEN else 'node', str(ROOT / 'src/carto.mjs')]
        elif FROZEN:
            args = [sys.executable, '--step', name]
        else:
            args = [sys.executable, str(ROOT / 'src' / (name + '.py'))]
        subprocess.run(
            args,
            cwd=ROOT,
            env=env,
            stdout=sys.stdout,
            stderr=subprocess.STDOUT,
            check=True,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
    return game.remember_build(stamp)


def perform(selection, restore, progress):
    root, old, kind, _ = selection
    paths = game.validate_selection(root)
    game.require_idle()
    if game.inventory(paths) != old:
        raise game.MapError('Файлы изменились. Повторите проверку.')
    progress(3, 'Проверяем исходную навигацию')
    originals(paths, old)
    if not restore:
        if shutil.disk_usage(ROOT).free < 3 * 1024**3 or shutil.disk_usage(root).free < 1024**3:
            raise game.MapError('Нужно 3 ГБ для сборки и 1 ГБ в папке игры.')
        compile_map(paths[game.BASE], progress)
    progress(92, 'Сверяем контрольные суммы и сохраняем копию')
    game.deploy(game.validate_selection(root), restore=restore, apply=True, expected=old)
    progress(100, 'Оригинал восстановлен' if restore else 'Челны установлены')


def self_test(folder, progress):
    with tempfile.TemporaryDirectory(prefix='Chelny-Test-') as name:
        tmp = Path(name).resolve()
        game.PERSISTENCE = tmp / 'state'
        selection = inspect(folder, progress)
        paths = game.validate_selection(selection[0])
        originals(paths, selection[1])
        content = tmp / 'CityCarDriving2/Content'
        (content / 'Paks').mkdir(parents=True)
        (content / 'CCD2/Levels/Level_CityDriveUnion/Navigation').mkdir(parents=True)
        test = game.validate_selection(tmp)
        os.link(paths[game.BASE], test[game.BASE])
        for key in game.NAV:
            shutil.copyfile(game.REFERENCE / key, test[key])
        assert all(test[k].is_relative_to(tmp) for k in game.FILES)
        initial = inspect(tmp, progress)
        assert initial[2] == 'original'
        perform(initial, False, progress)
        final = inspect(tmp, progress)
        name, release = list(game.releases().items())[-1]
        assert final[1] == release, final
        perform(final, True, progress)
        assert game.inventory(test) == game.PRISTINE
        assert game.inventory(paths) == selection[1]
        print(f'SELF TEST OK • {name} • restore OK', flush=True)
