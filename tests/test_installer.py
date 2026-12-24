"""Exercise file replacement, failures and rollback on small synthetic files only."""

from contextlib import ExitStack, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import local_game as game


class Installation(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(redirect_stdout(StringIO()))
        base = Path(stack.enter_context(TemporaryDirectory()))
        self.folder = base / 'Игра с пробелами'
        content = self.folder / 'CityCarDriving2/Content'
        (content / 'Paks').mkdir(parents=True)
        (content / 'CCD2/Levels/Level_CityDriveUnion/Navigation').mkdir(parents=True)
        self.paths = game.validate_selection(self.folder)
        self.paths[game.BASE].write_bytes(b'pristine pack')
        self.original = {name: b'vanilla ' + name.encode() for name in game.NAV}
        self.modified = {name: b'extension ' + name.encode() for name in game.FILES}
        for name, data in self.original.items():
            self.paths[name].write_bytes(data)
        out = base / 'workspace'
        ref = out / 'reference/Navigation'
        stage = out / 'stage'
        stage.mkdir(parents=True)
        for name, data in self.modified.items():
            (stage / name).write_bytes(data)
        pristine = game.inventory(self.paths)
        self.new = {name: game.digest(stage / name) for name in game.FILES}
        original = {name: pristine[name] for name in game.NAV}
        metadata = {
            'original': {**original, game.BASE: game.digest(self.paths[game.BASE])},
            **{k: v for k, v in game.BUILD.items() if k.startswith('release_')},
        }
        stack.enter_context(
            patch.multiple(
                game,
                OUT=out,
                STAGE=stage,
                REFERENCE=ref,
                BUILD=metadata,
                PRISTINE=pristine,
                ORIGINALS=original,
                RECORD=out / 'verified-files.json',
            )
        )
        self.idle = stack.enter_context(patch.object(game, 'require_idle'))
        self.output = stack.enter_context(patch.object(game, 'output_hashes', return_value=self.new))

    def assert_clean(self):
        self.assertEqual(game.inventory(self.paths), game.PRISTINE)
        self.assertFalse(any(self.folder.rglob('*.pending')))
        self.assertEqual(self.paths[game.BASE].read_bytes(), b'pristine pack')

    def test_preview_never_installs(self):
        game.deploy(self.paths)
        self.assert_clean()
        self.assertFalse(game.REFERENCE.exists())

    def test_install_update_and_restore(self):
        game.deploy(self.paths, apply=True)
        self.assertEqual(game.inventory(self.paths), self.new)
        game.deploy(self.paths, apply=True)
        self.assertEqual(len(list(game.OUT.rglob("before.json"))), 1)
        (game.STAGE / game.MOD).write_bytes(b'next version')
        self.output.return_value = {**self.new, game.MOD: game.digest(game.STAGE / game.MOD)}
        game.deploy(self.paths, apply=True)
        self.assertEqual(self.paths[game.MOD].read_bytes(), b'next version')
        game.deploy(self.paths, restore=True)
        self.assertEqual(self.paths[game.MOD].read_bytes(), b'next version')
        game.deploy(self.paths, restore=True, apply=True)
        self.assert_clean()
        for name in game.NAV:
            self.assertEqual((game.REFERENCE / name).read_bytes(), self.original[name])

    def test_partial_install_rolls_back(self):
        original_replace = game.replace_one

        def fail_second(path, *args):
            if path.name == game.NAV[1]:
                raise PermissionError('synthetic file lock')
            original_replace(path, *args)

        with patch.object(game, 'replace_one', side_effect=fail_second):
            with self.assertRaises(PermissionError):
                game.deploy(self.paths, apply=True)
        self.assert_clean()

    def test_failed_record_undoes_new_package(self):
        write = game.write_json

        def fail_last(path, data):
            if path.name == 'installed.json':
                raise PermissionError('simulated unavailable disk')
            return write(path, data)

        with patch.object(game, 'write_json', side_effect=fail_last):
            with self.assertRaises(PermissionError):
                game.deploy(self.paths, apply=True)
        self.assert_clean()

    def test_other_mod_is_preserved(self):
        self.paths[game.MOD].write_bytes(b'unknown overlay')
        for action in (False, True):
            with self.assertRaises(game.MapError):
                game.deploy(self.paths, restore=action, apply=True)
        self.assertEqual(self.paths[game.MOD].read_bytes(), b'unknown overlay')

    def test_stale_nav_and_other_build_are_refused(self):
        self.paths[game.NAV[0]].write_bytes(b'modded')
        with self.assertRaises(game.MapError):
            game.prepare_reference(self.paths)
        with self.assertRaises(game.MapError):
            game.deploy(self.paths, apply=True)
        self.paths[game.NAV[0]].write_bytes(self.original[game.NAV[0]])
        self.paths[game.BASE].write_bytes(b'future version')
        with self.assertRaises(game.MapError):
            game.deploy(self.paths, apply=True)
        self.assertEqual(game.inventory(self.paths), game.PRISTINE)

    def test_game_open_or_newly_started(self):
        self.idle.side_effect = [None, game.MapError('game open')]
        with self.assertRaises(game.MapError):
            game.deploy(self.paths, apply=True)
        self.assert_clean()

    def test_changed_during_copy(self):
        self.assertRaises(
            game.MapError,
            game.replace_one,
            self.paths[game.NAV[0]],
            game.STAGE / game.NAV[0],
            'old hash',
            self.new[game.NAV[0]],
            'unique',
        )
        self.assert_clean()

    def test_modified_staging_files_and_backup(self):
        (game.STAGE / game.MOD).write_bytes(b'bad')
        with self.assertRaises(game.MapError):
            game.deploy(self.paths, apply=True)
        self.assert_clean()
        (game.STAGE / game.MOD).write_bytes(self.modified[game.MOD])
        game.deploy(self.paths, apply=True)
        (game.REFERENCE / game.NAV[1]).write_bytes(b'invalid')
        with self.assertRaises(game.MapError):
            game.deploy(self.paths, restore=True, apply=True)
        self.assertEqual(game.inventory(self.paths), self.new)

    def test_invalid_folder(self):
        with self.assertRaises(game.MapError):
            game.validate_selection(self.folder.parent)
        with self.assertRaises(game.MapError):
            game.validate_selection(None)
