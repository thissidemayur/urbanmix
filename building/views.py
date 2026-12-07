"""Views for the building app."""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import BigIntegerField, Count, ExpressionWrapper, F, Sum
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import layout as layout_data
from .elevation import build_section
from .forms import SignUpForm, SpaceForm
from .models import EVCharger, Floor, ParkingSlot, Space

# Basement parking rows as drawn in report Table 11 (bay numbers per row).
PARKING_ROWS = (
    ('R1', 'South of aisle A1', 1, 9),
    ('R2', 'North of aisle A1, beside the core', 10, 11),
    ('R3', 'South of aisle A2, beside the core', 12, 14),
    ('R4', 'North of aisle A2', 15, 25),
)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def _require_staff(user):
    """Raise PermissionDenied (HTTP 403) unless the user is staff."""
    if not user.is_staff:
        raise PermissionDenied('Only staff members may change building data.')


def _area_expr(prefix=''):
    """SQL expression for width x depth (mm²), e.g. ``_area_expr('spaces__')``."""
    return ExpressionWrapper(F(f'{prefix}width_mm') * F(f'{prefix}depth_mm'),
                             output_field=BigIntegerField())


def build_summary():
    """Counts used by the dashboard, the parking page and the JSON endpoint."""
    apartments = (
        Space.objects.filter(floor__use_type=Floor.Use.RESIDENTIAL)
        .exclude(unit_code='')
        .order_by()                      # ignore Meta.ordering so DISTINCT is exact
        .values('floor_id', 'unit_code')
        .distinct()
        .count()
    )
    slots = ParkingSlot.objects
    chargers = EVCharger.objects
    return {
        'floors': Floor.objects.count(),
        'spaces': Space.objects.count(),
        'apartments': apartments,
        'slots': slots.count(),
        'ev_slots': slots.filter(slot_type=ParkingSlot.SlotType.EV).count(),
        'accessible_slots': slots.filter(slot_type=ParkingSlot.SlotType.ACCESSIBLE).count(),
        'occupied': slots.filter(is_occupied=True).count(),
        'chargers_available': chargers.filter(status=EVCharger.Status.AVAILABLE).count(),
        'chargers_in_use': chargers.filter(status=EVCharger.Status.IN_USE).count(),
        'chargers_offline': chargers.filter(status=EVCharger.Status.OFFLINE).count(),
    }


def _floor_rows(descending=False):
    """Every floor with its space count and modelled area in m² (one query)."""
    floors = Floor.objects.annotate(
        space_count=Count('spaces'),
        area_mm2=Sum(_area_expr('spaces__')),
    ).order_by('-level_mm' if descending else 'level_mm')
    return [
        {
            'floor': floor,
            'space_count': floor.space_count,
            'area_sqm': (floor.area_mm2 or 0) / 1_000_000,
        }
        for floor in floors
    ]


# --------------------------------------------------------------------------
# Public pages
# --------------------------------------------------------------------------
def home(request):
    """Public presentation page. Uses layout.json, so it needs no database."""
    layout = layout_data.load_layout()
    floors = layout_data.floor_summaries(layout)
    for floor in floors:
        floor['use_label'] = Floor.Use(floor['use']).label
    return render(request, 'building/home.html', {
        'design_facts': layout_data.design_facts(layout),
        'section': build_section(floors),
    })


def signup(request):
    """Self-registration: creates a non-staff (viewer) account."""
    if not getattr(settings, 'PORTAL_ALLOW_SIGNUP', True):
        raise Http404('Self-registration is switched off.')
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome, {user.username}. Your viewer account is ready.')
            return redirect('dashboard')
    else:
        form = SignUpForm()
    return render(request, 'registration/signup.html', {'form': form})


# --------------------------------------------------------------------------
# Portal pages (login required)
# --------------------------------------------------------------------------
@login_required
def dashboard(request):
    """Summary cards, building section, charts and the floor-wise table."""
    rows = _floor_rows()

    by_kind = {
        item['kind']: item['total'] or 0
        for item in Space.objects.order_by().values('kind').annotate(total=Sum(_area_expr()))
    }
    kind_labels, kind_areas = [], []
    for code, label in Space.Kind.choices:
        area = round(by_kind.get(code, 0) / 1_000_000, 1)
        if area > 0:
            kind_labels.append(label)
            kind_areas.append(area)

    summary = build_summary()
    section = build_section([
        {
            'code': r['floor'].code,
            'name': r['floor'].name,
            'use': r['floor'].use_type,
            'use_label': r['floor'].get_use_type_display(),
            'level_mm': r['floor'].level_mm,
            'height_mm': r['floor'].height_mm,
            'space_count': r['space_count'],
            'area_sqm': round(r['area_sqm'], 1),
        }
        for r in rows
    ])

    chart_data = {
        'floors': {
            'labels': [r['floor'].code for r in rows],
            'areas': [round(r['area_sqm'], 1) for r in rows],
            'use': [r['floor'].use_type.lower() for r in rows],
        },
        'kinds': {'labels': kind_labels, 'areas': kind_areas},
        'chargers': {
            'labels': ['Available', 'In use', 'Out of service'],
            'values': [summary['chargers_available'], summary['chargers_in_use'],
                       summary['chargers_offline']],
        },
    }

    return render(request, 'building/dashboard.html', {
        'summary': summary,
        'rows': rows,
        'section': section,
        'chart_data': chart_data,
    })


@login_required
def summary_json(request):
    """JSON summary endpoint (report FR-12)."""
    return JsonResponse(build_summary())


@login_required
def floor_list(request):
    """All floors, top to bottom, with space counts and area in m²."""
    return render(request, 'building/floor_list.html', {
        'rows': _floor_rows(descending=True),
    })


@login_required
def floor_detail(request, code):
    """One floor with its spaces, a type filter and previous / next navigation."""
    floor = Floor.objects.filter(code=code).select_related('building').first()
    if floor is None:
        raise Http404('No floor with that code.')

    all_spaces = floor.spaces.all()
    counts = {
        item['kind']: item['n']
        for item in all_spaces.order_by().values('kind').annotate(n=Count('id'))
    }
    chips = [
        {'value': value, 'label': label, 'count': counts[value]}
        for value, label in Space.Kind.choices if value in counts
    ]

    selected = request.GET.get('kind', '')
    if selected not in Space.Kind.values:
        selected = ''
    spaces = list(all_spaces.filter(kind=selected) if selected else all_spaces)

    # Size of each block in the "plan blocks" view, proportional to area.
    for space in spaces:
        weight = max(1, round(float(space.area_sqm)))
        space.weight = weight
        space.basis = int(min(max(weight ** 0.5 * 22, 96), 280))

    total_area = sum((float(s.area_sqm) for s in spaces), 0.0)

    siblings = Floor.objects.filter(building=floor.building)
    prev_floor = siblings.filter(level_mm__lt=floor.level_mm).order_by('-level_mm').first()
    next_floor = siblings.filter(level_mm__gt=floor.level_mm).order_by('level_mm').first()

    return render(request, 'building/floor_detail.html', {
        'floor': floor,
        'spaces': spaces,
        'chips': chips,
        'selected': selected,
        'total_spaces': len(spaces),
        'total_area_sqm': round(total_area, 1),
        'space_types_count': len({s.kind for s in spaces}),
        'apartment_count': len({s.unit_code for s in spaces if s.unit_code}),
        'prev_floor': prev_floor,
        'next_floor': next_floor,
    })


@login_required
def space_edit(request, pk=None):
    """Add or edit a space (staff only)."""
    _require_staff(request.user)
    instance = get_object_or_404(Space, pk=pk) if pk else None

    initial = {}
    if instance is None:                      # "Add space" button on a floor page
        floor = Floor.objects.filter(code=request.GET.get('floor', '')).first()
        if floor:
            initial['floor'] = floor.pk

    data = request.POST if request.method == 'POST' else None
    form = SpaceForm(data, instance=instance, initial=initial)
    if request.method == 'POST' and form.is_valid():
        space = form.save()
        messages.success(request, f'Saved: {space}')
        return redirect('floor_detail', code=space.floor.code)

    return render(request, 'building/space_form.html', {
        'form': form,
        'editing': instance is not None,
        'space': instance,
    })


@login_required
def parking(request):
    """Basement bay map and charger status (staff can change the status)."""
    slots = ParkingSlot.objects.select_related('charger').order_by('number')
    bays = [{'slot': slot, 'charger': getattr(slot, 'charger', None)} for slot in slots]

    rows, placed = [], set()
    for code, label, first, last in PARKING_ROWS:
        members = [b for b in bays if first <= b['slot'].number <= last]
        if members:
            rows.append({'code': code, 'label': label, 'bays': members})
            placed.update(b['slot'].pk for b in members)
    others = [b for b in bays if b['slot'].pk not in placed]
    if others:
        rows.append({'code': '+', 'label': 'Other bays', 'bays': others})

    return render(request, 'building/parking.html', {
        'bays': bays,
        'bay_rows': rows,
        'summary': build_summary(),
        'statuses': EVCharger.Status.choices,
    })


@login_required
@require_POST
def charger_status(request, pk):
    """Update an EV charger's status (staff only, POST only)."""
    _require_staff(request.user)
    charger = get_object_or_404(EVCharger.objects.select_related('slot'), pk=pk)
    new_status = request.POST.get('status')
    if new_status not in EVCharger.Status.values:
        messages.error(request, 'That is not a valid charger status.')
    else:
        charger.status = new_status
        charger.save(update_fields=['status'])
        messages.success(
            request, f'Charger at bay {charger.slot.number} is now "{charger.get_status_display()}".')
    return redirect('parking')
