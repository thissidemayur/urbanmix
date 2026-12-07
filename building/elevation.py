"""
Geometry of the building section drawing (pure Python, no Django imports).

The drawing is to scale vertically: every floor is as tall as its real
floor-to-floor height. All coordinates are computed here, so the template only
has to print numbers - no arithmetic inside the HTML.
"""
from .utils import format_level, format_number

SCALE = 0.0125            # SVG units per millimetre (3 200 mm -> 40 units)
VIEW_W = 600
TOP_PAD = 30
BOTTOM_PAD = 44
X0 = 150                  # left edge of the building
BUILDING_W = 300          # not to scale horizontally
MACHINE_ROOM_MM = 3000    # lift machine room above the terrace slab (report 5.6)
MACHINE_ROOM_W = 96
CHAIN_X = 470             # x of the floor-height dimension chain
TOTAL_X = 548             # x of the overall-height dimension line


def _marker(x0, y):
    """Small down-pointing level marker sitting on the datum line at ``y``."""
    return f'{x0 - 22},{y - 7} {x0 - 10},{y - 7} {x0 - 16},{y}'


def build_section(floors):
    """Return the drawing geometry for ``floors``.

    ``floors`` is an iterable of dicts with at least ``code``, ``name``, ``use``
    (PARKING / COMMERCIAL / RESIDENTIAL), ``level_mm`` and ``height_mm``. Any
    other keys (area, links, counts ...) are passed through untouched.
    """
    floors = sorted((dict(f) for f in floors), key=lambda f: f['level_mm'], reverse=True)
    if not floors:
        return None

    terrace_mm = max(f['level_mm'] + f['height_mm'] for f in floors)
    lowest_mm = min(f['level_mm'] for f in floors)
    top_mm = terrace_mm + MACHINE_ROOM_MM

    def y(level_mm):
        return round(TOP_PAD + (top_mm - level_mm) * SCALE, 1)

    for index, f in enumerate(floors):
        top = y(f['level_mm'] + f['height_mm'])
        height = round(f['height_mm'] * SCALE, 1)
        f.update({
            'index': index,
            'use_class': str(f['use']).lower(),
            'y': top,
            'h': height,
            'text_y': round(top + height / 2, 1),
            'ffl_y': y(f['level_mm']),
            'level_label': format_level(f['level_mm']),
            'height_label': format_number(f['height_mm']),
        })
        if 'area_sqm' in f:
            f['area_label'] = format_number(f['area_sqm'], 1)

    ground_y = y(0)
    bottom_y = y(lowest_mm)
    view_h = round(bottom_y + BOTTOM_PAD, 1)
    terrace_y = y(terrace_mm)

    x0, x1 = X0, X0 + BUILDING_W
    return {
        'view_w': VIEW_W,
        'view_h': view_h,
        'x0': x0,
        'x1': x1,
        'bw': BUILDING_W,
        # text positions inside a floor band
        'tx_code': x0 + 16,
        'tx_name': x0 + 42,
        'tx_area': x1 - 12,
        # level datums on the left
        'datum_x1': x0 - 30,
        'datum_text_x': x0 - 36,
        'datum_x2': x0,
        'marker_ground': _marker(x0, ground_y),
        'marker_terrace': _marker(x0, terrace_y),
        # floor-height dimension chain on the right
        'chain_x': CHAIN_X,
        'ext_x1': x1 + 3,
        'ext_x2': CHAIN_X + 6,
        'tick_x1': CHAIN_X - 5,
        'tick_x2': CHAIN_X + 5,
        'chain_label_x': CHAIN_X + 12,
        'slab': {'x': x0 - 6, 'y': round(terrace_y - 5, 1), 'w': BUILDING_W + 12, 'h': 5},
        'floors': floors,
        'ground_y': ground_y,
        'bottom_y': bottom_y,
        'terrace': {
            'y': terrace_y,
            'level_mm': terrace_mm,
            'label': format_level(terrace_mm),
        },
        'machine': {
            'x': round(X0 + (BUILDING_W - MACHINE_ROOM_W) / 2, 1),
            'y': y(top_mm),
            'w': MACHINE_ROOM_W,
            'h': round(MACHINE_ROOM_MM * SCALE, 1),
            'cx': round(x0 + BUILDING_W / 2, 1),
            'cy': round(y(top_mm) + MACHINE_ROOM_MM * SCALE / 2, 1),
        },
        # soil hatch: surrounds the basement, from the ground line to the bottom
        'soil': {
            'x': 24,
            'y': ground_y,
            'w': VIEW_W - 48,
            'x2': VIEW_W - 24,
            'h': round(bottom_y - ground_y + 16, 1),
        },
        'total': {
            'x': TOTAL_X,
            'tick_x1': TOTAL_X - 5,
            'tick_x2': TOTAL_X + 5,
            'label_x': TOTAL_X + 16,
            'y1': terrace_y,
            'y2': ground_y,
            'mid_y': round((terrace_y + ground_y) / 2, 1),
            'label': format_number(terrace_mm),
        },
    }
