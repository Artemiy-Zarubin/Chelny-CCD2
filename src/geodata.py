"""Portable district input. One record per line keeps map edits reviewable in Git."""

import json
from pathlib import Path

CITY = Path("data/city.json")
ATTRIBUTION = "© OpenStreetMap contributors, ODbL 1.0"
KEEP = frozenset(
    """
    access addr:housenumber addr:street addr2:housenumber addr2:street amenity area
    barrier bridge building building:levels bus construction crossing entrance
    footway garden:type highway junction kerb landuse lanes lane_markings layer leisure
    living_street maxheight maxspeed name natural oneway parking public_transport
    railway rel service sport surface tram tunnel turn:lanes width
""".split()
)


def filter_tags(tags):
    return {k: v for k, v in tags.items() if k in KEEP}


def write_city(db, destination=CITY):
    def line(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)

    nodes = db["nodes"]
    ways = db["ways"]
    if not all(node in nodes for _, refs, _ in ways for node in refs):
        raise ValueError("Way references a missing node")
    meta = {"source": ATTRIBUTION, "bounds": db["bounds"], "tiles": db["tiles"]}
    with destination.open("w", encoding="utf-8", newline="\n") as out:
        out.write(line(meta)[:-1] + ',\n"nodes":{\n')
        for i, (ident, (x, y, tags)) in enumerate(nodes.items()):
            if i:
                out.write(",\n")
            out.write(line(ident) + ":" + line([x, y, filter_tags(tags)]))
        out.write('\n},\n"ways":[\n')
        for i, (ident, refs, tags) in enumerate(ways):
            if i:
                out.write(",\n")
            out.write(line([ident, refs, filter_tags(tags)]))
        out.write("\n]}\n")
