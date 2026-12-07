"""
Tests for the building app.
27 test cases covering models, forms, views, and management commands.
"""
from decimal import Decimal
from io import StringIO
from django.test import TestCase, Client
from django.urls import reverse
from django.core.management import call_command
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.contrib.auth import get_user_model

from building.models import Floor, Space, ParkingSlot, EVCharger


User = get_user_model()


class ModelTests(TestCase):
    """Test model behavior, constraints, and validations."""

    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo_data', verbosity=0)

    def test_tc01_seed_floors_by_use(self):
        """TC-01: Seed creates 11 floors: 8 RESIDENTIAL, 2 COMMERCIAL, 1 PARKING."""
        self.assertEqual(Floor.objects.filter(use_type=Floor.Use.RESIDENTIAL).count(), 8)
        self.assertEqual(Floor.objects.filter(use_type=Floor.Use.COMMERCIAL).count(), 2)
        self.assertEqual(Floor.objects.filter(use_type=Floor.Use.PARKING).count(), 1)
        self.assertEqual(Floor.objects.count(), 11)

    def test_tc02_seed_bays_chargers(self):
        """TC-02: Seed creates 25 bays, 4 EV bays, 4 chargers."""
        self.assertEqual(ParkingSlot.objects.count(), 25)
        self.assertEqual(ParkingSlot.objects.filter(slot_type=ParkingSlot.SlotType.EV).count(), 4)
        self.assertEqual(EVCharger.objects.count(), 4)

    def test_tc03_area_check_above_ground_floors(self):
        """TC-03: Each above-ground floor (G, 1-9) sums to 1044 m²."""
        # Spaces imported from a Revit CSV carry a revit_element_id; the seeded
        # design spaces do not, so only those are summed here.
        for floor in Floor.objects.exclude(use_type=Floor.Use.PARKING):
            spaces = floor.spaces.filter(revit_element_id='')
            total_area = sum(s.area_sqm for s in spaces)
            self.assertAlmostEqual(float(total_area), 1044.0, places=1,
                                   msg=f'Floor {floor.code} area is {total_area}, expected 1044.0')

    def test_tc04_seed_idempotent(self):
        """TC-04: Running seed twice doesn't change space count."""
        initial_spaces = Space.objects.count()
        call_command('seed_demo_data', verbosity=0)
        self.assertEqual(Space.objects.count(), initial_spaces)

    def test_tc05_space_area_sqm_property(self):
        """TC-05: Space.area_sqm returns correct value for 4000x3000 = 12 m²."""
        floor = Floor.objects.first()
        space = Space(floor=floor, name='Test', kind='office', width_mm=4000, depth_mm=3000)
        self.assertEqual(space.area_sqm, Decimal('12.000000'))

    def test_tc06_parking_slot_on_ground_floor_raises(self):
        """TC-06: ParkingSlot on non-parking floor raises ValidationError."""
        ground_floor = Floor.objects.get(code='G')
        slot = ParkingSlot(floor=ground_floor, number=99, slot_type='STD')
        with self.assertRaises(ValidationError):
            slot.full_clean()

    def test_tc07_bay_too_narrow_raises(self):
        """TC-07: Bay with width 2000mm raises ValidationError."""
        b1 = Floor.objects.get(code='B1')
        slot = ParkingSlot(floor=b1, number=99, slot_type='STD', width_mm=2000, length_mm=5500)
        with self.assertRaises(ValidationError):
            slot.full_clean()

    def test_tc08_charger_on_std_bay_raises(self):
        """TC-08: Charger on STD bay raises ValidationError."""
        b1 = Floor.objects.get(code='B1')
        slot = ParkingSlot.objects.create(floor=b1, number=99, slot_type='STD')
        charger = EVCharger(slot=slot, charger_type='AC2', power_kw=Decimal('7.4'))
        with self.assertRaises(ValidationError):
            charger.full_clean()

    def test_tc09_duplicate_bay_number_raises_integrity_error(self):
        """TC-09: Duplicate bay number on same floor raises IntegrityError."""
        b1 = Floor.objects.get(code='B1')
        ParkingSlot.objects.create(floor=b1, number=99, slot_type='STD')
        with self.assertRaises(IntegrityError):
            ParkingSlot.objects.create(floor=b1, number=99, slot_type='STD')


class FormTests(TestCase):
    """Test SpaceForm validation."""

    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo_data', verbosity=0)

    def setUp(self):
        self.residential_floor = Floor.objects.filter(use_type=Floor.Use.RESIDENTIAL).first()
        self.commercial_floor = Floor.objects.filter(use_type=Floor.Use.COMMERCIAL).first()

    def test_tc10_space_form_valid_data(self):
        """TC-10: SpaceForm accepts valid data."""
        from building.forms import SpaceForm
        form = SpaceForm(data={
            'floor': self.residential_floor.pk,
            'name': 'Test Room',
            'kind': 'living',
            'unit_code': 'A',
            'width_mm': 4000,
            'depth_mm': 3000,
            'revit_element_id': '',
        })
        self.assertTrue(form.is_valid(), form.errors)

    def test_tc11_bedroom_residential_no_unit_invalid(self):
        """TC-11: Bedroom on residential floor without unit_code is invalid."""
        from building.forms import SpaceForm
        form = SpaceForm(data={
            'floor': self.residential_floor.pk,
            'name': 'Master Bedroom',
            'kind': 'bed',
            'unit_code': '',
            'width_mm': 4000,
            'depth_mm': 3000,
            'revit_element_id': '',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('unit_code', form.errors)

    def test_tc12_unit_code_on_ground_floor_invalid(self):
        """TC-12: Unit code on ground (commercial) floor is invalid."""
        from building.forms import SpaceForm
        form = SpaceForm(data={
            'floor': self.commercial_floor.pk,
            'name': 'Shop',
            'kind': 'shop',
            'unit_code': 'A',
            'width_mm': 4000,
            'depth_mm': 3000,
            'revit_element_id': '',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('unit_code', form.errors)

    def test_tc13_width_too_small_invalid(self):
        """TC-13: Width 100mm is invalid (min 500)."""
        from building.forms import SpaceForm
        form = SpaceForm(data={
            'floor': self.residential_floor.pk,
            'name': 'Test',
            'kind': 'office',
            'unit_code': '',
            'width_mm': 100,
            'depth_mm': 3000,
            'revit_element_id': '',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('width_mm', form.errors)


class ViewTests(TestCase):
    """Test views, authentication, and permissions."""

    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo_data', verbosity=0)
        cls.viewer = User.objects.create_user('viewer', 'viewer@test.com', 'viewer123')
        cls.manager = User.objects.create_user('manager', 'manager@test.com', 'manager123', is_staff=True)

    def setUp(self):
        self.client = Client()

    def test_tc14_anonymous_redirects_to_login(self):
        """TC-14: Anonymous user redirected to login for dashboard."""
        resp = self.client.get(reverse('dashboard'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/accounts/login/', resp.url)

    def test_tc15_dashboard_as_viewer(self):
        """TC-15: Dashboard accessible to viewer with correct context."""
        self.client.force_login(self.viewer)
        resp = self.client.get(reverse('dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['summary']['apartments'], 48)
        self.assertEqual(resp.context['summary']['slots'], 25)

    def test_tc16_api_summary_json(self):
        """TC-16: /api/summary/ returns ev_slots == 4."""
        self.client.force_login(self.viewer)
        resp = self.client.get(reverse('summary_json'))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['ev_slots'], 4)

    def test_tc17_floor_detail_kind_filter(self):
        """TC-17: Floor detail with kind=shop filter returns only shop spaces."""
        self.client.force_login(self.viewer)
        resp = self.client.get(reverse('floor_detail', kwargs={'code': 'G'}), {'kind': 'shop'})
        self.assertEqual(resp.status_code, 200)
        for space in resp.context['spaces']:
            self.assertEqual(space.kind, 'shop')

    def test_tc18_floor_detail_404(self):
        """TC-18: Non-existent floor returns 404."""
        self.client.force_login(self.viewer)
        resp = self.client.get(reverse('floor_detail', kwargs={'code': 'ZZ'}))
        self.assertEqual(resp.status_code, 404)

    def test_tc19_viewer_cannot_access_space_add(self):
        """TC-19: Viewer GET /spaces/add/ returns 403."""
        self.client.force_login(self.viewer)
        resp = self.client.get(reverse('space_add'))
        self.assertEqual(resp.status_code, 403)

    def test_tc20_staff_can_post_valid_space(self):
        """TC-20: Staff POST valid new space returns 302 and creates space."""
        self.client.force_login(self.manager)
        floor = Floor.objects.filter(use_type=Floor.Use.COMMERCIAL).first()
        resp = self.client.post(reverse('space_add'), {
            'floor': floor.pk,
            'name': 'New Test Shop',
            'kind': 'shop',
            'unit_code': '',
            'width_mm': 5000,
            'depth_mm': 6000,
            'revit_element_id': '',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Space.objects.filter(name='New Test Shop').exists())

    def test_tc21_charger_status_post_permissions(self):
        """TC-21: Viewer POST charger_status returns 403; staff sets IN_USE."""
        charger = EVCharger.objects.first()
        url = reverse('charger_status', kwargs={'pk': charger.pk})

        # Viewer
        self.client.force_login(self.viewer)
        resp = self.client.post(url, {'status': 'IN_USE'})
        self.assertEqual(resp.status_code, 403)

        # Staff
        self.client.force_login(self.manager)
        resp = self.client.post(url, {'status': 'IN_USE'})
        self.assertEqual(resp.status_code, 302)
        charger.refresh_from_db()
        self.assertEqual(charger.status, EVCharger.Status.IN_USE)

    def test_tc22_charger_status_invalid_value(self):
        """TC-22: POST invalid status 'BROKEN' leaves status unchanged."""
        charger = EVCharger.objects.first()
        original_status = charger.status
        url = reverse('charger_status', kwargs={'pk': charger.pk})

        self.client.force_login(self.manager)
        resp = self.client.post(url, {'status': 'BROKEN'})
        self.assertEqual(resp.status_code, 302)  # redirects but with error message
        charger.refresh_from_db()
        self.assertEqual(charger.status, original_status)

    def test_tc23_charger_status_get_returns_405(self):
        """TC-23: GET on charger_status URL returns 405."""
        charger = EVCharger.objects.first()
        url = reverse('charger_status', kwargs={'pk': charger.pk})

        self.client.force_login(self.manager)
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 405)

    def test_tc24_parking_page_as_staff(self):
        """TC-24: /parking/ as staff returns 200 and contains 'EV charging'."""
        self.client.force_login(self.manager)
        resp = self.client.get(reverse('parking'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'EV charging')


class ImportCommandTests(TestCase):
    """Test the import_revit_schedule management command."""

    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo_data', verbosity=0)

    def setUp(self):
        import tempfile
        self.temp_dir = tempfile.mkdtemp()

    def _write_csv(self, filename, content):
        import os
        path = os.path.join(self.temp_dir, filename)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return path

    def test_tc25_import_valid_row_twice(self):
        """TC-25: Import valid row twice - first creates, second updates, 1 record total."""
        csv_content = '''floor_code,name,kind,unit_code,width_mm,depth_mm,revit_element_id
G,Imported Shop,shop,,5000,6000,R-9999
'''
        path = self._write_csv('test_import.csv', csv_content)

        # First run
        out = StringIO()
        call_command('import_revit_schedule', path, stdout=out, stderr=StringIO(), verbosity=0)
        self.assertIn('created: 1', out.getvalue())
        self.assertIn('updated: 0', out.getvalue())

        # Second run
        out = StringIO()
        call_command('import_revit_schedule', path, stdout=out, stderr=StringIO(), verbosity=0)
        self.assertIn('created: 0', out.getvalue())
        self.assertIn('updated: 1', out.getvalue())

        # Only one record
        self.assertEqual(Space.objects.filter(name='Imported Shop', revit_element_id='R-9999').count(), 1)

    def test_tc26_import_bad_rows_reported(self):
        """TC-26: Import with bad floor, bad kind, width 100 reports 3 errors, none saved."""
        csv_content = '''floor_code,name,kind,unit_code,width_mm,depth_mm,revit_element_id
ZZ,Bad Floor,shop,,5000,6000,R-1000
G,Bad Kind,invalid_kind,,5000,6000,R-1001
G,Too Narrow,shop,,100,6000,R-1002
'''
        path = self._write_csv('test_bad.csv', csv_content)

        err = StringIO()
        out = StringIO()
        call_command('import_revit_schedule', path, stdout=out, stderr=err, verbosity=0)
        output = out.getvalue()
        self.assertIn('errors: 3', output)

        # None should be saved
        self.assertEqual(Space.objects.filter(revit_element_id__in=['R-1000', 'R-1001', 'R-1002']).count(), 0)

    def test_tc27_import_missing_column_raises_command_error(self):
        """TC-27: Import file with missing column raises CommandError, nothing imported."""
        csv_content = '''floor_code,name,kind,width_mm,depth_mm,revit_element_id
G,Missing Unit,shop,5000,6000,R-2000
'''
        path = self._write_csv('test_missing_col.csv', csv_content)

        from django.core.management.base import CommandError
        with self.assertRaises(CommandError) as cm:
            call_command('import_revit_schedule', path, stdout=StringIO(), stderr=StringIO(), verbosity=0)
        self.assertIn('Missing column(s)', str(cm.exception))

        # Nothing imported
        self.assertEqual(Space.objects.filter(revit_element_id='R-2000').count(), 0)