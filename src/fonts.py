"""Prefer the exact Windows fonts used for v11, with local sans-serif fallbacks."""

import os
from pathlib import Path


def face(file, *alternatives):
    roots = [
        Path(os.getenv("CHELNY_FONTS", "work/fonts")),
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("/usr/share/fonts/truetype/liberation2"),
    ]
    for name in (file, *alternatives, "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"):
        for directory in roots:
            path = directory / name
            if path.is_file():
                return str(path)
    return file


BOLD = face("arialbd.ttf")
NARROW = face("ARIALNB.TTF", "arialnb.ttf", "arialbd.ttf")
BLACK = face("ariblk.ttf", "arialbd.ttf")
