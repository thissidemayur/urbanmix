"""
Seed the database with the Urban Mixed-Use Building demo data (report 6.14).

Idempotent: it uses update_or_create, so it can be run any number of times.
"""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from building.layout import load_layout
from building.models import Building, EVCharger, Floor, ParkingSlot, Space

EV_CHARGER_KW = Decimal('7.4')      # one 7.4 kW AC Level-2 charger per EV bay (report 5.2)


class Command(BaseCommand):
    help = 'Seed the database with the Urban Mixed-Use Building demo data (idempotent)'

    def handle(self, *args, **options):
        verbose = options.get('verbosity', 1) >= 2
        layout = load_layout()          # pathlib based: works on Windows, Linux and macOS

        with transaction.atomic():
            building, _ = Building.objects.update_or_create(
                name='Urban Mixed-Use Building',
                defaults={
                    'plot_width_mm': layout['plot']['w'],
                    'plot_depth_mm': layout['plot']['d'],
                    'configuration': 'B+G+9',
                },
            )

            floors = {}
            for data in layout['floors']:
                floors[data['code']], _ = Floor.objects.update_or_create(
                    building=building,
                    code=data['code'],
                    defaults={
                        'name': data['name'],
                        'use_type': data['use'],
                        'level_mm': data['level'],
                        'height_mm': data['height'],
                    },
                )

            total_spaces = 0
            for data in layout['floors']:
                floor = floors[data['code']]
                for item in data['spaces']:
                    Space.objects.update_or_create(
                        floor=floor,
                        unit_code=item.get('unit', ''),
                        name=item['name'],
                        defaults={
                            'kind': item['kind'],
                            'width_mm': item['w'],
                            'depth_mm': item['d'],
                            'revit_element_id': '',
                        },
                    )
                    total_spaces += 1
                if verbose:
                    self.stdout.write(f'  {floor}: {len(data["spaces"])} spaces')

            # Parking bays live on the basement floor only.
            basement = next((f for f in floors.values() if f.use_type == Floor.Use.PARKING), None)
            total_bays = total_chargers = 0
            if basement is not None:
                for bay in layout['parking']:
                    slot, _ = ParkingSlot.objects.update_or_create(
                        floor=basement,
                        number=bay['no'],
                        defaults={
                            'slot_type': bay['type'],
                            'width_mm': bay['w'],
                            'length_mm': bay['l'],
                        },
                    )
                    total_bays += 1
                    if slot.slot_type == ParkingSlot.SlotType.EV:
                        # status is left alone on re-runs so a manager's changes survive
                        EVCharger.objects.get_or_create(
                            slot=slot,
                            defaults={
                                'charger_type': EVCharger.ChargerType.AC2,
                                'power_kw': EV_CHARGER_KW,
                                'status': EVCharger.Status.AVAILABLE,
                            },
                        )
                        total_chargers += 1

        if options.get('verbosity', 1) >= 1:
            self.stdout.write(self.style.SUCCESS(
                'Seed complete: '
                f'{len(floors)} floors, {total_spaces} spaces, '
                f'{total_bays} parking bays, {total_chargers} EV chargers.'
            ))
