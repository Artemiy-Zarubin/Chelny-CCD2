"""Headless Tk smoke check on Windows. The game and filesystem are not used."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch


@unittest.skipUnless(sys.platform == "win32", "Windows installer")
class Window(unittest.TestCase):
    def test_action_states(self):
        from tools import installer as ui

        tk = ui.tk
        factory = tk.Tk
        states = []

        def widgets(parent):
            for widget in parent.winfo_children():
                yield widget
                yield from widgets(widget)

        def hidden():
            root = factory()
            root.withdraw()

            def close():
                for timer in root.tk.splitlist(root.tk.call("after", "info")):
                    root.after_cancel(timer)
                root.destroy()

            def inspect():
                titles = [w.cget("text") for w in widgets(root) if isinstance(w, tk.Label)]
                if 'Версия совместима' in titles or 'Карта установлена' in titles:
                    states.append(
                        {w.cget("text"): w.cget("state") for w in widgets(root) if isinstance(w, tk.Button)}
                    )
                    close()
                else:
                    root.after(50, inspect)

            root.after(350, inspect)
            root.after(8000, close)
            return root

        with (
            patch.object(tk, 'Tk', side_effect=hidden),
            patch.object(ui.engine, 'discover', return_value=['Fixture']),
        ):
            for kind in ('original', 'v11'):
                with patch.object(ui.engine, 'inspect', return_value=(Path('demo'), {}, kind, '262')):
                    ui.application()
        self.assertEqual(len(states), 2)
        self.assertEqual(states[0]['Установить Челны'], 'normal')
        self.assertEqual(states[0]['Удалить карту'], 'disabled')
        self.assertEqual(states[1]['Обновить карту'], 'normal')
        self.assertEqual(states[1]['Удалить карту'], 'normal')
