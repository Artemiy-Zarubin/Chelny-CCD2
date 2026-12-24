"""Windows entry point for ChelnyInstaller."""

import os
from pathlib import Path
import runpy
import sys
import traceback
import threading
import queue
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageOps

FROZEN = getattr(sys, 'frozen', False)
BASE = Path(sys._MEIPASS) if FROZEN else Path(__file__).resolve().parents[1]
if not FROZEN:
    sys.path[:0] = [str(BASE), str(BASE / 'src')]
from tools import installer_core as engine
from tools import local_game as game

HOME = Path(os.environ['LOCALAPPDATA']) / 'ChelnyCCD2' if os.name == 'nt' else BASE / 'work/installer'
LOG = HOME / 'installer.log'
INK = '#142742'
MUTED = '#536780'
BLUE = '#1458c8'
WHITE = '#ffffff'


def application():
    root = tk.Tk()
    root.title('Челны  ·  Установка карты для CCD2')
    root.configure(bg=WHITE)
    root.resizable(False, False)
    root.tk.call('tk', 'scaling', 1.33)
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure(
        'TProgressbar',
        background=BLUE,
        troughcolor='#e4ecf7',
        borderwidth=0,
        lightcolor=BLUE,
        darkcolor=BLUE,
    )
    style.configure('TCombobox', padding=8, arrowsize=14, fieldbackground='#f5f8fc', bordercolor='#d8e1ee')
    cover = ImageTk.PhotoImage(
        ImageOps.fit(Image.open(BASE / 'docs/images/Chelny-14-Shop.jpg'), (700, 166), centering=(0.5, 0.4))
    )
    tk.Label(root, image=cover, bd=0).pack()
    body = tk.Frame(root, bg=WHITE, padx=32, pady=21)
    body.pack(fill='both')

    def label(parent, text, size=10, color=MUTED, bold=False):
        return tk.Label(
            parent,
            text=text,
            font=('Segoe UI', size, 'bold' if bold else 'normal'),
            fg=color,
            bg=WHITE,
            anchor='w',
            justify='left',
            wraplength=630,
        )

    def button(parent, text, fn, primary=False):
        return tk.Button(
            parent,
            text=text,
            command=fn,
            bg=BLUE if primary else '#eef3fa',
            fg=WHITE if primary else INK,
            bd=0,
            activebackground='#dbe8ff',
            activeforeground=INK,
            padx=16,
            pady=10,
            font=('Segoe UI', 10, 'bold'),
            cursor='hand2',
        )

    label(body, 'CITY CAR DRIVING 2.0     /     КАРТА V11', 9, BLUE, True).pack(anchor='w')
    label(body, 'Набережные Челны', 22, INK, True).pack(anchor='w', pady=(1, 3))
    label(body, 'Windows x64   •   CCD2 2.1.1, сборка 262   •   19 точек старта').pack(anchor='w')
    label(body, 'Папка игры', 10, INK, True).pack(anchor='w', pady=(19, 6))
    row = tk.Frame(body, bg=WHITE)
    row.pack(fill='x')
    folder = tk.StringVar()
    entry = ttk.Combobox(row, textvariable=folder, font=('Segoe UI', 10))
    entry.pack(side='left', expand=True, fill='x', padx=(0, 8))

    def choose():
        dest = filedialog.askdirectory(parent=root, title='Папка, содержащая CityCarDriving2')
        if dest:
            folder.set(dest)
            check()

    browse = button(row, 'Обзор…', choose)
    browse.pack(side='right')
    status = label(body, '', 11, INK, True)
    status.pack(anchor='w', pady=(20, 6))
    bar = ttk.Progressbar(body, maximum=100)
    bar.pack(fill='x')
    detail = label(body, '')
    detail.configure(height=3)
    detail.pack(anchor='w', pady=(5, 9))
    actions = tk.Frame(body, bg=WHITE)
    actions.pack(fill='x')
    events = queue.Queue()
    selection = None
    busy = False

    def progress(pct, msg):
        events.put(('progress', pct, msg))

    def lock(value):
        nonlocal busy
        busy = value
        for widget in (browse, entry, main, again, remove):
            widget.configure(state='disabled' if value else 'normal')

    def worker(fn):
        try:
            events.put(('ok', fn()))
        except Exception as e:
            traceback.print_exc()
            events.put(('error', str(e)))

    def start(fn, text):
        if busy:
            return
        lock(True)
        status.configure(text=text, fg=INK)
        detail.configure(text='Дождитесь окончания операции. Игра не будет запущена.')
        bar['value'] = 0
        threading.Thread(target=worker, args=(fn,), daemon=True).start()

    def reset(*_):
        nonlocal selection
        selection = None
        main.configure(text='Проверить папку', state='normal')
        remove.configure(state='disabled')
        again.configure(state='disabled')
        bar['value'] = 0
        status.configure(text='Выберите расположение CCD2', fg=INK)
        detail.configure(text='Укажите папку с каталогом CityCarDriving2. Для установки закройте игру.')

    def check():
        path = folder.get().strip().strip('"')
        if not path:
            return choose()
        start(lambda: engine.inspect(path, progress), 'Проверка совместимости')

    def change(restore=False):
        previous = selection
        if not previous:
            return check()
        verb = (
            'Вернуть оригинальную навигацию и удалить пакет Челнов?'
            if restore
            else 'Собрать карту и установить её в выбранную папку?'
        )
        if not messagebox.askokcancel(
            'Подтверждение',
            verb + '\n\n' + str(previous[0]) + '\n\nПеред заменой будет сохранена копия файлов.',
            parent=root,
        ):
            return

        def do():
            engine.perform(previous, restore, progress)
            updated = game.inventory(game.validate_selection(previous[0]))
            return (
                *[
                    previous[0],
                    updated,
                    game.identify(game.validate_selection(previous[0]), updated),
                    previous[3],
                ],
                True,
            )

        start(do, 'Возвращаем оригинал' if restore else 'Устанавливаем карту')

    main = button(actions, 'Проверить папку', change, True)
    main.pack(side='left')
    again = button(actions, 'Проверить', check)
    again.pack(side='left', padx=8)
    remove = button(actions, 'Удалить карту', lambda: change(True))
    remove.pack(side='right')
    foot = tk.Frame(body, bg=WHITE)
    foot.pack(fill='x', pady=(20, 0))
    label(foot, '© OpenStreetMap contributors  ·  ODbL 1.0', 9).pack(side='left')

    def link(title, fn):
        w = label(foot, title, 9, BLUE)
        w.configure(cursor='hand2')
        w.bind('<Button-1>', lambda e: fn())
        w.pack(side='right', padx=(14, 0))

    link('Журнал', lambda: os.startfile(str(LOG)))
    link('Лицензии', lambda: os.startfile(str(BASE / 'LICENSES')))

    def drain():
        nonlocal selection
        while not events.empty():
            kind, *values = events.get()
            if kind == 'progress':
                bar['value'] = values[0]
                status.configure(text=values[1], fg=INK)
                continue
            lock(False)
            if kind == 'error':
                reset()
                status.configure(text='Операция остановлена', fg='#b32929')
                detail.configure(text=values[0][:190] + '  Подробности в журнале.')
                continue
            result = values[0]
            selection = result[:4]
            installed = selection[2] != 'original'
            main.configure(text='Обновить карту' if installed else 'Установить Челны')
            remove.configure(state='normal' if installed else 'disabled')
            bar['value'] = 100
            status.configure(
                text='Карта установлена'
                if installed
                else ('Оригинал восстановлен' if len(result) > 4 else 'Версия совместима'),
                fg='#10734a',
            )
            detail.configure(
                text='Свободная езда → Набережные Челны. Обновление пересоберёт карту из этой версии установщика.'
                if installed
                else 'Установка займёт несколько минут. Будут добавлены пакет карты и два обновлённых файла навигации.'
            )
        root.after(100, drain)

    def close():
        if busy:
            messagebox.showinfo(
                'Операция выполняется', 'Дождитесь завершения проверки или установки.', parent=root
            )
        else:
            root.destroy()

    root.protocol('WM_DELETE_WINDOW', close)
    folder.trace_add('write', reset)
    entry.bind('<<ComboboxSelected>>', lambda e: check())
    entry.bind('<Return>', lambda e: check() if not busy else None)
    reset()
    options = engine.discover()
    entry.configure(values=options)
    if options:
        folder.set(options[0])
        root.after(150, check)
    drain()
    root.mainloop()


def execute():
    HOME.mkdir(parents=True, exist_ok=True)
    child = sys.argv[1:2] == ['--step']
    os.chdir(BASE)
    if child:
        key = sys.argv[2]
        if key not in engine.STEPS or key == 'carto':
            raise ValueError(key)
        sys.argv = [key]
        runpy.run_module(key, run_name='__main__')
        return
    game.PERSISTENCE = HOME
    if sys.argv[1:2] == ['--self-test']:
        engine.self_test(
            sys.argv[2],
            lambda pct, label: (
                print(pct, label, flush=True) if pct in (12, 51, 59, 66, 77, 92, 100) else None
            ),
        )
    else:
        application()


if __name__ == '__main__':
    HOME.mkdir(parents=True, exist_ok=True)
    with LOG.open('a', encoding='utf8', buffering=1) as log:
        sys.stdout = sys.stderr = log
        try:
            execute()
        except BaseException:
            traceback.print_exc()
            if len(sys.argv) == 1:
                messagebox.showerror('Челны', 'Ошибка запуска. Журнал • ' + str(LOG))
            sys.exit(1)
