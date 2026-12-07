"""Template tags and filters for the portal."""
from django import template
from django.utils.html import format_html

from building.utils import format_level, format_number

register = template.Library()


@register.simple_tag
def icon(name, css=''):
    """Render an icon from the inline SVG sprite: ``{% icon 'home' %}``.

    The sprite is included once in ``base.html`` (partials/_icons.html).
    """
    classes = f'icon {css}'.strip()
    return format_html(
        '<svg class="{}" aria-hidden="true" focusable="false"><use href="#i-{}"></use></svg>',
        classes, name,
    )


@register.filter
def level(value):
    """Level in mm -> '+7,800', '±0' or '−3,600'."""
    try:
        return format_level(value)
    except (TypeError, ValueError):
        return ''


@register.filter
def num(value, decimals=0):
    """Number with thousands separators: ``{{ 1044|num:1 }}`` -> 1,044.0"""
    return format_number(value, decimals)
