"""Run independent read-only checks of one scene in separate processes."""

from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
import os
import pickle
import sys
import tempfile

LOADED = {}


def call(source, module, function, names, extra):
    if source not in LOADED:
        LOADED.clear()
        with open(source, 'rb') as stream:
            LOADED[source] = pickle.load(stream)
    state = LOADED[source]
    return getattr(import_module(module), function)(*(state[name] for name in names), *extra)


def run(state, jobs):
    """jobs: result name -> (module, function, names of shared arguments, extra arguments)."""
    if getattr(sys, 'frozen', False):
        # The one-file installer cannot start copies of itself.
        return {
            key: getattr(import_module(module), function)(*(state[n] for n in names), *extra)
            for key, (module, function, names, extra) in jobs.items()
        }
    workers = max(1, min(len(jobs), (os.cpu_count() or 2) // 2, 6))
    handle, path = tempfile.mkstemp(suffix='.pickle')
    try:
        with os.fdopen(handle, 'wb') as stream:
            pickle.dump(state, stream, protocol=pickle.HIGHEST_PROTOCOL)
        with ProcessPoolExecutor(workers) as pool:
            tasks = {key: pool.submit(call, path, *job) for key, job in jobs.items()}
            return {key: task.result() for key, task in tasks.items()}
    finally:
        os.unlink(path)
