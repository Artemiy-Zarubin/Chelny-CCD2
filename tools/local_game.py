"""The only module allowed to write to the selected game folder."""

import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from uuid import uuid4

from tools.pipeline import ROOT, OUT

BUILD = json.loads((ROOT / 'data/build-262.json').read_text('utf-8'))
BASE = 'pakchunk0-Windows.pak'
NAV = ('CityDriveUnion_Part_1.bmap', 'CityDriveUnion_Part_1.add.bmap')
MOD = 'Chelny_Mira_1_P.pak'
FILES = (*NAV, MOD)
ORIGINALS = {name: BUILD['original'][name] for name in NAV}
PRISTINE = dict(ORIGINALS, **{MOD: None})
REFERENCE = OUT / 'reference/Navigation'
STAGE = OUT / 'stage'
RECORD = OUT / 'verified-files.json'
PERSISTENCE = None


class MapError(RuntimeError):
    pass


def digest(path):
    if not path.exists():
        return None
    if not path.is_file():
        raise MapError(f'Ожидался файл • {path}')
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest().upper()


def read_json(path):
    if not path.is_file():
        raise MapError(f'Не найден {path}. Сначала выполните build.')
    return json.loads(path.read_text('utf-8'))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_name(path.name + '.' + uuid4().hex + '.tmp')
    try:
        pending.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', 'utf-8')
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def validate_selection(folder):
    if not folder:
        raise MapError('Укажите --game с путём к каталогу, содержащему CityCarDriving2/Content.')
    root = Path(folder).expanduser().resolve(strict=True)
    content = root / 'CityCarDriving2' / 'Content'
    nav = content / 'CCD2/Levels/Level_CityDriveUnion/Navigation'
    paks = content / 'Paks'
    if not nav.is_dir() or not paks.is_dir():
        raise MapError(f'В {root} не найдены папки Navigation и Paks. Проверьте --game.')
    paths = {name: nav / name for name in NAV} | {MOD: paks / MOD, BASE: paks / BASE}
    for path in paths.values():
        if path.is_symlink() or path.resolve() != path:
            raise MapError(f'Переадресованный путь игры • {path}')
    return paths


def require_base(paths):
    if digest(paths[BASE]) != BUILD['original'][BASE]:
        raise MapError('Не совпал исходный пакет Windows 2.1.1 build 262. Операция отменена.')


def require_idle():
    if os.name != 'nt':
        raise MapError('Установка и восстановление поддерживаются только в Windows.')
    listing = subprocess.run(
        [str(Path(os.environ['SystemRoot']) / 'System32/tasklist.exe'), '/FO', 'CSV', '/NH'],
        check=True,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        stdout=subprocess.PIPE,
    ).stdout.decode('ascii', errors='replace')
    names = [row[0].lower() for row in csv.reader(listing.splitlines()) if len(row) >= 2]
    if not names or any(name.startswith('citycardriving2') for name in names):
        raise MapError('Закройте CCD2. Установщик не завершает процессы игры.')


def inventory(paths):
    return {name: digest(paths[name]) for name in FILES}


def checked_copy(source, destination, expected):
    with source.open('rb') as src, destination.open('xb') as dst:
        shutil.copyfileobj(src, dst, 1024 * 1024)
        dst.flush()
        os.fsync(dst.fileno())
    if digest(destination) != expected:
        raise MapError(f'Копия не совпала с исходником • {source.name}')


def prepare_reference(paths, source=None):
    """Import pristine navigation only. Never feed an already extended graph to the generator."""
    REFERENCE.mkdir(parents=True, exist_ok=True)
    for name in NAV:
        src = source / name if source else paths[name]
        dest = REFERENCE / name
        expected = ORIGINALS[name]
        if dest.exists():
            if dest.is_symlink() or digest(dest) != expected:
                raise MapError(f'В рабочем каталоге изменён оригинал {name}. Проверьте work/reference.')
            continue
        if digest(src) != expected:
            raise MapError(f'Для {name} нужен чистый файл сборки 262. Укажите --original-nav ПАПКА.')
        tmp = dest.with_name(name + '.' + uuid4().hex + '.pending')
        try:
            checked_copy(src, tmp, expected)
            tmp.replace(dest)
        finally:
            tmp.unlink(missing_ok=True)


def source_stamp():
    """Fingerprint exactly the versioned inputs consumed by the map compiler."""
    files = [ROOT / 'requirements.txt', ROOT / 'chelny.py']
    for directory in ('src', 'data', 'assets', 'tools'):
        for file in (ROOT / directory).rglob('*'):
            rel = file.relative_to(ROOT)
            if set(rel.parts).intersection({'node_modules', '__pycache__', 'bin', 'obj'}):
                continue
            if file.is_file() and file.suffix in {'.py', '.mjs', '.js', '.json', '.png', '.jpg'}:
                files.append(file)
    h = hashlib.sha256()
    for path in sorted(files):
        h.update(path.relative_to(ROOT).as_posix().encode() + b'\0')
        h.update(bytes.fromhex(digest(path)))
    return h.hexdigest()


def verified():
    result = read_json(OUT / 'verified.json')
    if (
        not result.get('structural_checks')
        or result['graph']['blocked_choices']
        or result['graph']['no_return']
    ):
        raise MapError('Не пройдена проверка структуры или дорожного графа.')
    if any(v['failures'] for v in result['surface']) or result['other_checks']['turns']['failedTurns']:
        raise MapError('Не пройдена проверка покрытия или поворотов.')
    if read_json(OUT / 'building-report.json')['conflict_candidates']:
        raise MapError('Проверка зданий обнаружила пересечения.')
    files = {name: digest(STAGE / name) for name in FILES}
    if not all(files.values()) or result['pak_sha256'].upper() != files[MOD]:
        raise MapError('Файлы сборки не совпадают с отчётом.')
    return files


def output_hashes():
    record = read_json(RECORD)
    if record.get('inputs') != source_stamp() or record.get('files') != verified():
        raise MapError('Изменились исходники или результат. Повторите build.')
    return record['files']


def remember_build(stamp):
    if source_stamp() != stamp:
        raise MapError('Исходники изменились во время сборки. Повторите build.')
    files = verified()
    write_json(RECORD, {'files': files, 'inputs': stamp})
    return files


def state_file(paths):
    key = hashlib.sha256(str(paths[BASE]).casefold().encode()).hexdigest()[:20]
    return (PERSISTENCE or OUT) / 'installations' / key / 'installed.json'


def releases():
    """Published builds of the map, oldest first: v11, v12."""
    keys = sorted((k for k in BUILD if k.startswith('release_')), key=lambda k: int(k[8:]))
    return {'v' + k[8:]: BUILD[k] for k in keys}


def identify(paths, current):
    if current == PRISTINE:
        return 'original'
    for key, files in releases().items():
        if current == files:
            return key
    state = state_file(paths)
    if state.exists() and read_json(state).get('files') == current and all(current.values()):
        return 'local'
    return 'unknown'


def replace_one(path, source, before, after, nonce):
    if digest(path) != before:
        raise MapError(f'Файл изменился с начала операции • {path.name}')
    if after is None:
        if path.name != MOD or before is None:
            raise MapError('Удаление вне разрешённого списка запрещено.')
        path.unlink()
        return
    pending = path.with_name(path.name + '.' + nonce + '.pending')
    try:
        checked_copy(source, pending, after)
        if digest(path) != before:
            raise MapError(f'Внешнее изменение • {path.name}')
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def deploy(paths, restore=False, apply=False, expected=None):
    require_base(paths)
    old = inventory(paths)
    if expected is not None and old != expected:
        raise MapError('После проверки файлы изменились. Проверьте папку ещё раз.')
    kind = identify(paths, old)
    print('Состояние игры •', kind)
    if kind == 'unknown':
        raise MapError('Обнаружена чужая или неполная модификация. Файлы оставлены без изменений.')
    new = PRISTINE if restore else output_hashes()
    changes = [name for name in FILES if old[name] != new[name]]
    if not changes:
        print('Уже установлено нужное состояние.')
        return
    folder = REFERENCE if restore else STAGE
    for name in changes:
        if new[name] and digest(folder / name) != new[name]:
            raise MapError(f'Отсутствует проверенный источник • {name}')
        print(
            'Вернуть оригинал' if restore and new[name] else 'Удалить мод' if restore else 'Установить',
            paths[name],
        )
    if not apply:
        print('Предпросмотр. Для изменения файлов добавьте --apply.')
        return
    if not restore:
        prepare_reference(paths)
    require_idle()
    state = state_file(paths)
    nonce = uuid4().hex
    backup = state.parent / 'recovery' / nonce
    backup.mkdir(parents=True)
    for name in changes:
        if old[name]:
            checked_copy(paths[name], backup / name, old[name])
    write_json(backup / 'before.json', old)
    print('Копия до операции •', backup)
    written = []
    try:
        require_idle()
        for name in changes:
            replace_one(paths[name], folder / name, old[name], new[name], nonce)
            written.append(name)
        if inventory(paths) != new:
            raise MapError('Контрольная сумма после установки не совпала.')
        write_json(state, {'files': new})
    except BaseException:
        for name in reversed(written):
            replace_one(paths[name], backup / name, new[name], old[name], nonce)
        if inventory(paths) != old:
            raise MapError(f'Незавершённое восстановление. Исходные файлы в {backup}')
        raise
    print(
        'Готово. SHA-256 трёх целевых файлов сверены.'
        if not restore
        else 'Оригинальная навигация восстановлена, пакет мода снят.'
    )
