from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import installer_core as engine
from tools import local_game as game


class Detection(unittest.TestCase):
    def test_library_path_with_spaces(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            library = root / 'Вторая библиотека'
            (root / 'steamapps').mkdir()
            (root / 'steamapps/libraryfolders.vdf').write_text(
                '"libraryfolders"\n{\n"path" "' + str(library).replace('\\', '\\\\') + '"\n}',
                encoding='utf8',
            )
            self.assertEqual(list(engine.steam_libraries(root)), [root, library])

    def test_dispatch_requires_known_adapter(self):
        profile = game.BUILD
        stamp = profile['original'][game.BASE]
        self.assertEqual(engine.profile_for(stamp, [profile]), profile)
        for candidates in ([], [profile, profile], [dict(profile, adapter='unknown')]):
            with self.assertRaises(game.MapError):
                engine.profile_for(stamp, candidates)
        with self.assertRaises(game.MapError):
            engine.profile_for('0' * 64, [profile])

    def test_modified_between_check_and_write(self):
        with (
            patch.object(game, 'require_base'),
            patch.object(game, 'inventory', return_value={'changed': True}),
        ):
            with self.assertRaisesRegex(game.MapError, 'изменились'):
                game.deploy({}, apply=True, expected=game.PRISTINE)

    def test_wrong_version_never_installs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            content = root / 'CityCarDriving2/Content'
            (content / 'Paks').mkdir(parents=True)
            (content / 'CCD2/Levels/Level_CityDriveUnion/Navigation').mkdir(parents=True)
            (content / 'Paks' / game.BASE).write_bytes(b'unknown')
            for location in (root, content, content.parent):
                with self.assertRaisesRegex(game.MapError, 'не поддерживается'):
                    engine.inspect(location, lambda *args: None)
            self.assertEqual(len([p for p in root.rglob('*') if p.is_file()]), 1)
