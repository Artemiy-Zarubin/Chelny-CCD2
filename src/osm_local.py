"""Approximate local coordinates in metres before road-axis alignment."""

import json
from geodata import CITY

city = json.loads(CITY.read_text("utf8"))
nodes, ways = city["nodes"], city["ways"]


def point(i):
    lon, lat, _ = nodes[i]
    return (lon - 52.408) * 62815, (lat - 55.7415) * 111340
