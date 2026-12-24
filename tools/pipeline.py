"""Build steps are isolated processes. The layout modules keep global state."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work'


def run(*arguments, pak=None, cwd=ROOT, extra=None):
    env = dict(os.environ, PYTHONUTF8='1', PYTHONHASHSEED='0')
    env.pop('PYTHONOPTIMIZE', None)
    env.pop('CHELNY_PAK', None)
    env['CHELNY_OFFLINE'] = '1' if pak is None else '0'
    if pak is not None:
        env['CHELNY_PAK'] = str(pak)
    env.update(extra or {})
    print('→', *arguments, flush=True)
    t = time.monotonic()
    subprocess.run(arguments, cwd=cwd, env=env, check=True)
    print(f'  {time.monotonic() - t:.1f} с', flush=True)


# Steps of one group read the same finished files and write different ones.
STAGES = (
    ('city_v2.py',),
    ('network.py',),
    ('building_test.py', 'carto.mjs', 'survey_test.py', 'route_test.py'),
    ('native.py',),
    ('verify_map.py',),
)


def compile_map(pak):
    (OUT / 'textures').mkdir(exist_ok=True, parents=True)

    def step(name):
        argv = ['node'] if name.endswith('.mjs') else [sys.executable, '-u']
        run(*argv, 'src/' + name, pak=pak)

    for group in STAGES:
        with ThreadPoolExecutor(len(group)) as pool:
            for task in [pool.submit(step, name) for name in group]:
                task.result()
