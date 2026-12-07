"""
Import a room schedule exported from Autodesk Revit as CSV (report 6.14, Appendix D).

Usage:  python manage.py import_revit_schedule path/to/schedule.csv

Required columns: floor_code, name, kind, unit_code, width_mm, depth_mm, revit_element_id
Every row is validated; bad rows are reported (with line numbers) and skipped.
"""
import csv
from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from building.models import Floor, Space


def detect_delimiter(header_line):
    """Pick the delimiter from the header row.

    csv.Sniffer guesses from a few characters and can pick the wrong one (a space
    or a letter); Revit exports use a comma, semicolon or tab, so just count them.
    """
    counts = {d: header_line.count(d) for d in (',', ';', '\t')}
    best = max(counts, key=counts.get)
    return best if counts[best] else ','


def parse_mm(text, column):
    """Parse a millimetre value; accepts '5000' and '5000.0' (some exports add decimals)."""
    try:
        return int(Decimal(text.strip()).to_integral_value())
    except (InvalidOperation, AttributeError):
        raise ValueError(f'{column} "{text}" is not a number')


class Command(BaseCommand):
    help = 'Import a Revit room schedule CSV file into the building database'

    REQUIRED_COLUMNS = [
        'floor_code', 'name', 'kind', 'unit_code',
        'width_mm', 'depth_mm', 'revit_element_id',
    ]

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Path to the CSV file to import')

    def handle(self, *args, **options):
        try:
            # utf-8-sig removes the byte-order mark that Excel adds to "CSV UTF-8" files
            with open(options['csv_file'], 'r', encoding='utf-8-sig', newline='') as handle:
                header_line = handle.readline()
                if not header_line.strip():
                    raise CommandError('CSV file is empty or has no header row')
                handle.seek(0)
                reader = csv.DictReader(handle, delimiter=detect_delimiter(header_line))
                reader.fieldnames = [(name or '').strip() for name in reader.fieldnames]

                missing = set(self.REQUIRED_COLUMNS) - set(reader.fieldnames)
                if missing:
                    raise CommandError(f'Missing column(s): {", ".join(sorted(missing))}')

                created = updated = errors = 0
                for line_no, row in enumerate(reader, start=2):      # header is line 1
                    try:
                        with transaction.atomic():
                            was_created = self._import_row(row)
                        if was_created:
                            created += 1
                        else:
                            updated += 1
                    except Exception as exc:  # noqa: BLE001 - report every bad row, keep going
                        errors += 1
                        self.stderr.write(f'Line {line_no}: {exc}')
        except OSError as exc:
            raise CommandError(f'Cannot open file: {exc}')
        except csv.Error as exc:
            raise CommandError(f'CSV parsing error: {exc}')

        self.stdout.write(self.style.SUCCESS(
            f'Import finished - created: {created}, updated: {updated}, errors: {errors}'))

    def _import_row(self, row):
        """Validate one row and upsert it. Returns True if a new space was created."""
        if None in row:
            raise ValueError('row has more values than the header has columns')

        def cell(column):
            value = row.get(column)
            if value is None:
                raise ValueError(f'missing value for "{column}"')
            return value.strip()

        floor_code = cell('floor_code')
        floor = Floor.objects.filter(code=floor_code).first()
        if floor is None:
            raise ValueError(f'Floor "{floor_code}" does not exist')

        name, kind, unit_code = cell('name'), cell('kind'), cell('unit_code')
        element_id = cell('revit_element_id')
        width_mm = parse_mm(cell('width_mm'), 'width_mm')
        depth_mm = parse_mm(cell('depth_mm'), 'depth_mm')

        if kind not in Space.Kind.values:
            raise ValueError(f'Invalid kind "{kind}". Must be one of: {", ".join(Space.Kind.values)}')
        if width_mm < 500 or depth_mm < 500:
            raise ValueError('Width and depth must be at least 500 mm')

        # Model-level validation (field lengths, validators); uniqueness is handled by the upsert.
        Space(floor=floor, name=name, kind=kind, unit_code=unit_code, width_mm=width_mm,
              depth_mm=depth_mm, revit_element_id=element_id
              ).full_clean(validate_unique=False, validate_constraints=False)

        _, was_created = Space.objects.update_or_create(
            floor=floor, unit_code=unit_code, name=name,
            defaults={'kind': kind, 'width_mm': width_mm, 'depth_mm': depth_mm,
                      'revit_element_id': element_id},
        )
        return was_created
