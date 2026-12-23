"""Inspect Git blobs from the index or a source ZIP. Never traverse the local game cache."""

import argparse
from io import BytesIO
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ROOT_FILES = {
    '.gitattributes',
    '.gitignore',
    '.editorconfig',
    'LICENSE',
    'chelny.py',
    'pyproject.toml',
    'requirements.txt',
    'requirements-dev.txt',
}
SUFFIXES = {
    'src': {'.py', '.js', '.mjs', '.json'},
    'data': {'.json'},
    'assets': {'.jpg', '.png', '.md', '.txt'},
    'docs': {'.md', '.jpg', '.png', '.svg'},
    'tools': {'.cs', '.csproj', '.py', '.json'},
    'tests': {'.py'},
    '.github': {'.md', '.yml', '.yaml'},
    'LICENSES': {'.txt'},
}
BLOCKED = {
    '.git',
    '.env',
    'node_modules',
    '__pycache__',
    'bin',
    'obj',
    'work',
    'private',
    'outputs',
    '.venv',
}
REQUIRED = {
    'README.md',
    'AGENTS.md',
    'CONTRIBUTING.md',
    'LICENSE',
    'NOTICE.md',
    'chelny.py',
    'data/starts.json',
    'data/city.json',
    'data/elevation.json',
    'src/package-lock.json',
    'src/traffic.py',
    'src/city_v2.py',
    'tools/local_game.py',
}
PRIVATE = re.compile(
    r'(?i)[a-z]:[\\/]+users[\\/]+[^/\s\\]+|/(?:home|Users)/[A-Za-z0-9._-]+/'
    r'|-----BEGIN [A-Z ]*PRIVATE KEY-----|github_pat_[A-Za-z0-9_]{24,}|gh[pousr]_[A-Za-z0-9]{28,}'
    r'|https?://[^\s/:@]+:[^\s/@]+@|sk-(?:proj-)?[a-zA-Z0-9_-]{32,}'
)
LINK = re.compile(r'!?\[[^\]]*]\(([^ )]+)(?: [^)]*)?\)')


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def index():
    rows = git('ls-files', '--stage', '-z').split(b'\0')
    records = []
    for row in rows:
        if not row:
            continue
        info, path = row.split(b'\t', 1)
        mode, sha, stage = info.split()
        if mode not in (b'100644', b'100755') or stage != b'0':
            raise ValueError(f'Unsupported entry {path!r}')
        records.append((sha, path.decode('utf-8')))
    data = subprocess.run(
        ['git', 'cat-file', '--batch'],
        cwd=ROOT,
        input=b''.join(sha + b'\n' for sha, _ in records),
        stdout=subprocess.PIPE,
        check=True,
    )
    stream = BytesIO(data.stdout)
    for sha, path in records:
        oid, kind, size = stream.readline().split()
        if oid != sha or kind != b'blob':
            raise ValueError(path)
        yield path, stream.read(int(size))
        if stream.read(1) != b'\n':
            raise ValueError(path)


def archive(path):
    with zipfile.ZipFile(path) as z:
        for item in z.infolist():
            if item.is_dir():
                continue
            if (item.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError(item.filename)
            if item.file_size > 32 * 1024**2:
                raise ValueError(item.filename)
            yield item.filename, z.read(item)


def audit(items):
    paths = set()
    seen = set()
    links = []
    count = 0
    for name, data in items:
        path = PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts or '\\' in name or name.casefold() in seen:
            raise ValueError(name)
        if BLOCKED.intersection(part.lower() for part in path.parts):
            raise ValueError(name)
        if len(path.parts) == 1:
            if name not in ROOT_FILES and path.suffix != '.md':
                raise ValueError(name)
        elif path.suffix not in SUFFIXES.get(path.parts[0], set()):
            raise ValueError(name)
        if len(data) > 32 * 1024**2:
            raise ValueError(f'Large blob {name}')
        count += len(data)
        paths.add(name)
        seen.add(name.casefold())
        if path.suffix in {'.png', '.jpg'}:
            with Image.open(BytesIO(data)) as img:
                if img.format not in ('JPEG', 'PNG') or img.getexif().get(34853):
                    raise ValueError(f'Unexpected image or GPS tag {name}')
            with Image.open(BytesIO(data)) as original:
                original.verify()
            continue
        text = data.decode('utf-8')
        if '\x00' in text or PRIVATE.search(text):
            raise ValueError(f'Binary, personal path or credential-like text in {name}')
        if path.suffix == '.md':
            for match in LINK.finditer(text):
                value = match[1].split('#', 1)[0]
                if value and not value.startswith(('https://', 'http://', 'mailto:')):
                    links.append((name, posixpath.normpath(posixpath.join(str(path.parent), value))))
    if REQUIRED - paths:
        raise ValueError(f'Missing {sorted(REQUIRED - paths)}')
    for origin, target in links:
        if target not in paths and not any(p.startswith(target + '/') for p in paths):
            raise ValueError(f'{origin} points to a missing file: {target}')
    print(f'OK • {len(paths)} files • {count:,} bytes • {len(links)} internal links')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--zip', type=Path)
    args = parser.parse_args()
    audit(archive(args.zip) if args.zip else index())
