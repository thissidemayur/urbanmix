"""
Access to ``data/layout.json`` - the machine-readable form of the Chapter 5 design.

The file is located with :mod:`pathlib`, so it works on Windows, Linux and macOS
(the previous string-replace on ``__file__`` failed on Windows because of the
backslashes in the path).
"""
import json
from pathlib import Path

from .utils import mm2_to_sqm

LAYOUT_PATH = Path(__file__).resolve().parent / 'data' / 'layout.json'


def load_layout():
    """Return the parsed layout dictionary (plot, floors, parking)."""
    with open(LAYOUT_PATH, 'r', encoding='utf-8') as handle:
        return json.load(handle)


def floor_summaries(layout=None):
    """One dict per floor (bottom to top) with its area and space count.

    Used by the public home page, which must not depend on the database.
    """
    layout = layout or load_layout()
    result = []
    for floor in layout['floors']:
        area = sum(mm2_to_sqm(s['w'], s['d']) for s in floor['spaces'])
        result.append({
            'code': floor['code'],
            'name': floor['name'],
            'use': floor['use'],
            'level_mm': floor['level'],
            'height_mm': floor['height'],
            'space_count': len(floor['spaces']),
            'area_sqm': round(area, 1),
        })
    return result


def design_facts(layout=None):
    """The headline numbers of the design (report Table 19), computed from layout.json."""
    layout = layout or load_layout()
    floors = layout['floors']
    apartments = {(f['code'], s['unit']) for f in floors for s in f['spaces'] if s.get('unit')}
    above_ground = [f for f in floors if f['code'] != 'B1']
    first = above_ground[0] if above_ground else None
    area_per_floor = (
        sum(mm2_to_sqm(s['w'], s['d']) for s in first['spaces']) if first else 0
    )
    parking = layout.get('parking', [])
    return {
        'levels': len(floors),
        'apartments': len(apartments),
        'spaces': sum(len(f['spaces']) for f in floors),
        'bays': len(parking),
        'ev_bays': sum(1 for p in parking if p['type'] == 'EV'),
        'accessible_bays': sum(1 for p in parking if p['type'] == 'ACC'),
        'area_per_floor': round(area_per_floor, 1),
    }
