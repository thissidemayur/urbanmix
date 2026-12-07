"""
Small pure-Python helpers used by views, template tags and commands.

This module deliberately has no Django imports, so it can be tested and reused
anywhere (including the ``generate_layout.py`` script).
"""


def format_level(mm):
    """Format a level in millimetres relative to the ground floor.

    >>> format_level(7800)
    '+7,800'
    >>> format_level(0)
    '±0'
    >>> format_level(-3600)
    '−3,600'
    """
    mm = int(mm)
    if mm == 0:
        return '±0'
    return f"{'+' if mm > 0 else '−'}{abs(mm):,}"


def format_number(value, decimals=0):
    """Format a number with thousands separators (``1044.0`` -> ``'1,044.0'``).

    Returns an empty string for values that are not numbers, so a template never
    crashes because of a missing value.
    """
    try:
        return f'{float(value):,.{int(decimals)}f}'
    except (TypeError, ValueError):
        return ''


def mm2_to_sqm(width_mm, depth_mm):
    """Area in square metres of a width x depth rectangle given in millimetres."""
    return (width_mm * depth_mm) / 1_000_000
