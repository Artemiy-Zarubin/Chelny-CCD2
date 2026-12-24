"""Road junction survey. Coordinates are in the local tangent plane, heading is the green axis."""

from math import radians

WEST = (-812.7, 2.1)
SOUTH = (-139.4, -839.9)
EAST = (822.0, -274.0)
NORTH = (382.0, 955.0)
BRIDGE = (1251.0, 460.0)
PORT = (-2.2, 1183.0)
SB = (-813.4, -612.3)
OB = (344.1, -1107.4)
SV = (-231, 1317.0)
OF = (1649.5, 231.5)
AA = (856.0, 1779.4)
AO = (1726.4, 1284.5)
MY = (1531.3, 2965.5)
OY = (2383.0, 2425.0)
AY = (246.0, 2135.0)
TF = (1220.0, -505.0)
BF = (739.0, -1340.0)
AF = (2124.0, 1051.0)
YF = (2782.0, 2186.0)
YS = (721.0, 2959.0)
PD = (-626.0, 620.0)
MD = (-606.0, -1637.0)
OD = (-124.0, -1912.0)
CB = (-1686.0, -610.0)
TK = (-1689.1, 2.1)
AC = (-443.9, 2532.2)
UT = (310.6, 3195.9)
SURVEY = {
    'ST': (WEST, 32, 28, 90, 'syu', 'tufana', 24.0),
    'BM': (SOUTH, 30, 27, -30, 'bel', 'mira', 27.0),
    'SB': (SB, 34, 28, 90, 'syu', 'bel', 24.0),
    'OB': (OB, 34, 28, 60, 'mos', 'bel', 25.0),
    'SV': (SV, 33, 26, 60, 'syu', 'vah', 24.0),
    'TF': (TF, 33, 26, -30, 'tufana', 'pob', 30.0),
    'BF': (BF, 31, 26, 60, 'pob', 'bel', 20.0),
    'OF': (OF, 34, 26, -30, 'vah', 'pob', 23.0),
    'AV': (AA, 35, 29, 60, 'mira', 'avto', 39.0),
    'AO': (AO, 34, 29, 60, 'mos', 'avto', 38.0),
    'AY': (AY, 32, 25, 60, 'syu', 'avto', 28.0),
    'AF': (AF, 31, 25, -30, 'avto', 'pob', 22.0),
    'YF': (YF, 32, 26, -30, 'yash', 'pob', 26.0),
    'YS': (YS, 34, 25, 60, 'syu', 'tat', 26.0),
    'MY': (MY, 36, 31, 60, 'mira', 'yash', 44.0),
    'OY': (OY, 36, 29, 60, 'mos', 'yash', 38.0),
    'MD': (MD, 33, 28, 60, 'mira', 'druz', 28.0),
    'OD': (OD, 32, 28, 60, 'mos', 'druz', 28.0),
    'CB': (CB, 32, 25, 90, 'chul', 'bel', 27.0),
    'TK': (TK, 32, 26, 90, 'chul', 'tufana', 30.0),
    'AC': (AC, 32, 25, 60, 'chul', 'avto', 28.0),
    'UT': (UT, 28, 25, 60, 'usman', 'tat', 22.0),
}
STOP = {k: r[:3] for k, r in SURVEY.items()}
HEAD = {k: radians(r[3]) for k, r in SURVEY.items()}
RAD = {k: r[6] for k, r in SURVEY.items()}
NAMES = {k: r[4:6] for k, r in SURVEY.items()}


def green_axis(code, arm):
    from math import cos

    return int(abs(cos(arm['angle'] - HEAD[code])) < 0.71)
