"""One source for the spawn actors, their menu titles and package names."""

import json
from pathlib import Path
import math
import re


def validate(rows):
    if not isinstance(rows, list) or len(rows) < 3:
        raise ValueError('data/starts.json • нужны хотя бы три старта для шаблона меню')
    keys = set()
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != {'id', 'title', 'road', 'xy', 'offset'}:
            raise ValueError(f'Некорректные поля в записи старта {i + 1}')
        ident = row['id']
        if (
            not isinstance(ident, str)
            or not re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,47}', ident)
            or ident.lower() in keys
        ):
            raise ValueError(f'Недопустимый или повторный id старта {ident!r}')
        keys.add(ident.lower())
        xy = row['xy']
        if (
            not isinstance(xy, list)
            or len(xy) != 2
            or not all(type(v) in (float, int) and math.isfinite(v) for v in [*xy, row['offset']])
        ):
            raise ValueError(f'{ident} • нужны xy в метрах и числовой offset')
        for field in ('title', 'road'):
            value = row[field]
            if not isinstance(value, str) or not value.strip() or not value.isprintable():
                raise ValueError(f'{ident} • проверьте {field}')
    return rows


STARTS = validate(json.loads(Path('data/starts.json').read_text('utf8')))
