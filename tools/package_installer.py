"""Create a Windows installer from an explicit list of open inputs."""

from pathlib import Path
import importlib.metadata
import subprocess
import shutil
import sys
import urllib.request
import hashlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/packaging'
NODE = '22.16.0'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    node = Path(shutil.which('node')).resolve()
    if subprocess.check_output([node, '--version'], text=True).strip() != 'v' + NODE:
        raise RuntimeError('Use Node.js ' + NODE + ' x64 for installer builds')
    license_path = OUT / 'Node-LICENSE.txt'
    if not license_path.exists():
        urllib.request.urlretrieve(
            f'https://raw.githubusercontent.com/nodejs/node/v{NODE}/LICENSE', license_path
        )
    if not license_path.read_text('utf8').startswith('Node.js is licensed'):
        raise ValueError('Node license')
    args = [
        sys.executable,
        '-m',
        'PyInstaller',
        '--noconfirm',
        '--clean',
        '--onefile',
        '--windowed',
        '--noupx',
        '--name',
        'ChelnyInstaller',
        '--distpath',
        str(ROOT / 'dist'),
        '--specpath',
        str(OUT),
        '--workpath',
        str(OUT / 'build'),
        '--paths',
        str(ROOT),
        '--paths',
        str(ROOT / 'src'),
    ]
    for module in (
        'city_v2',
        'building_test',
        'network',
        'survey_test',
        'native',
        'route_test',
        'verify_map',
        'check_surface',
        'qa',
        'bends',
        'relief_test',
        'PIL.DdsImagePlugin',
        'PIL.ImageFont',
    ):
        args += ['--hidden-import', module]

    def include(file, target):
        file = Path(file).resolve(strict=True)
        if file.is_dir() or file.suffix.lower() in {'.pak', '.bmap', '.umap', '.uexp', '.uasset', '.ubulk'}:
            raise ValueError(file)
        args.extend(['--add-data', str(file) + ':' + target])

    for group in (
        'data/*.json',
        'assets/textures/*.png',
        'assets/cc0/*.jpg',
        'assets/cc0/*.png',
        'LICENSES/*.txt',
    ):
        for file in sorted(ROOT.glob(group)):
            include(file, file.parent.relative_to(ROOT).as_posix())
    for name in ('LICENSE', 'NOTICE.md', 'chelny.py', 'requirements.txt', 'src/decompress.mjs'):
        include(ROOT / name, '.')
    include(ROOT / 'src/carto.mjs', 'src')
    include(ROOT / 'docs/images/Chelny-14-Shop.jpg', 'docs/images')
    include(node, '.')
    include(license_path, 'LICENSES')
    include(Path(sys.base_prefix) / 'LICENSE.txt', 'LICENSES/python')
    for source in ('tcl8.6', 'tk8.6'):
        file = Path(sys.base_prefix) / 'tcl' / source / 'license.terms'
        if file.is_file():
            include(file, 'LICENSES/' + source)
    for project in ('numpy', 'shapely', 'pillow', 'pyinstaller'):
        dist = importlib.metadata.distribution(project)
        for path in dist.files:
            if 'license' in path.name.lower() and 'dist-info' in str(path):
                include(dist.locate_file(path), 'LICENSES/' + project + '/' + path.parent.as_posix())
    package = ROOT / 'src/node_modules/ooz-wasm'
    for name in ('index.js', 'package.json', 'build/ooz.js'):
        include(package / name, (Path('node_modules/ooz-wasm') / name).parent.as_posix())
    include(package / 'LICENSE', 'LICENSES/ooz-wasm')
    include(ROOT / 'NOTICE.md', 'LICENSES')
    subprocess.run([*args, str(ROOT / 'tools/installer.py')], cwd=ROOT, check=True)
    result = ROOT / 'dist/ChelnyInstaller.exe'
    with result.open('rb') as exe:
        digest = hashlib.file_digest(exe, 'sha256').hexdigest()
    result.with_suffix('.exe.sha256').write_text(digest + '  ' + result.name + '\n', 'utf8')
    print(result, result.stat().st_size, digest)


if __name__ == '__main__':
    main()
