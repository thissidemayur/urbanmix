from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Building(models.Model):
    name = models.CharField(max_length=120, unique=True)
    plot_width_mm = models.PositiveIntegerField()
    plot_depth_mm = models.PositiveIntegerField()
    configuration = models.CharField(max_length=20, default='B+G+9')

    def __str__(self):
        return f'{self.name} ({self.configuration})'


class Floor(models.Model):
    class Use(models.TextChoices):
        PARKING = 'PARKING', 'Parking / services'
        COMMERCIAL = 'COMMERCIAL', 'Commercial'
        RESIDENTIAL = 'RESIDENTIAL', 'Residential'

    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name='floors')
    code = models.CharField(max_length=8)            # B1, G, 1 ... 9
    name = models.CharField(max_length=60)
    use_type = models.CharField(max_length=12, choices=Use.choices)
    level_mm = models.IntegerField(help_text='Finished floor level relative to ground floor (mm)')
    height_mm = models.PositiveIntegerField(help_text='Floor-to-floor height (mm)')

    class Meta:
        ordering = ['level_mm']
        constraints = [
            models.UniqueConstraint(fields=['building', 'code'], name='uniq_floor_code_per_building')
        ]

    def __str__(self):
        return f'{self.code} - {self.name}'


class Space(models.Model):
    class Kind(models.TextChoices):
        SHOP = 'shop', 'Retail shop / cafe'
        OFFICE = 'office', 'Office'
        LOBBY = 'lobby', 'Lobby'
        LIVING = 'living', 'Living / dining / foyer'
        BED = 'bed', 'Bedroom'
        KITCHEN = 'kitchen', 'Kitchen'
        BATH = 'bath', 'Bathroom / toilet / closet'
        SHAFT = 'shaft', 'Ventilation shaft'
        CORE = 'core', 'Stair / lift'
        CIRC = 'circ', 'Corridor / passage'
        SERVICE = 'service', 'Services / plant'

    floor = models.ForeignKey(Floor, on_delete=models.CASCADE, related_name='spaces')
    name = models.CharField(max_length=80)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    unit_code = models.CharField(max_length=4, blank=True, help_text='Apartment letter A-F (residential floors)')
    width_mm = models.PositiveIntegerField(validators=[MinValueValidator(500)])
    depth_mm = models.PositiveIntegerField(validators=[MinValueValidator(500)])
    revit_element_id = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ['floor__level_mm', 'unit_code', 'name']
        constraints = [
            models.UniqueConstraint(fields=['floor', 'unit_code', 'name'], name='uniq_space_per_floor_unit')
        ]

    @property
    def area_sqm(self):
        return Decimal(self.width_mm * self.depth_mm) / Decimal(1_000_000)

    def __str__(self):
        prefix = f'{self.unit_code} ' if self.unit_code else ''
        return f'{self.floor.code}: {prefix}{self.name}'


class ParkingSlot(models.Model):
    class SlotType(models.TextChoices):
        STANDARD = 'STD', 'Standard'
        EV = 'EV', 'EV charging'
        ACCESSIBLE = 'ACC', 'Accessible'

    floor = models.ForeignKey(Floor, on_delete=models.CASCADE, related_name='slots',
                              limit_choices_to={'use_type': Floor.Use.PARKING})
    number = models.PositiveSmallIntegerField()
    slot_type = models.CharField(max_length=3, choices=SlotType.choices, default=SlotType.STANDARD)
    width_mm = models.PositiveIntegerField(default=2500)
    length_mm = models.PositiveIntegerField(default=5500)
    is_occupied = models.BooleanField(default=False)

    class Meta:
        ordering = ['number']
        constraints = [
            models.UniqueConstraint(fields=['floor', 'number'], name='uniq_slot_number_per_floor')
        ]

    def clean(self):
        if self.floor_id and self.floor.use_type != Floor.Use.PARKING:
            raise ValidationError('Parking slots can only belong to a parking floor.')
        if self.width_mm < 2300 or self.length_mm < 5000:
            raise ValidationError('A bay must be at least 2300 mm wide and 5000 mm long.')
        if self.slot_type == self.SlotType.ACCESSIBLE and self.width_mm < 3300:
            raise ValidationError('An accessible bay must be at least 3300 mm wide.')

    def __str__(self):
        return f'Slot {self.number} ({self.get_slot_type_display()})'


class EVCharger(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = 'AVAILABLE', 'Available'
        IN_USE = 'IN_USE', 'In use'
        OFFLINE = 'OFFLINE', 'Out of service'

    class ChargerType(models.TextChoices):
        AC2 = 'AC2', 'AC Level-2'
        DC = 'DC', 'DC fast'

    slot = models.OneToOneField(ParkingSlot, on_delete=models.CASCADE, related_name='charger')
    charger_type = models.CharField(max_length=3, choices=ChargerType.choices, default=ChargerType.AC2)
    power_kw = models.DecimalField(max_digits=5, decimal_places=1, validators=[MinValueValidator(Decimal('0.1'))])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.AVAILABLE)

    def clean(self):
        if self.slot_id and self.slot.slot_type != ParkingSlot.SlotType.EV:
            raise ValidationError('A charger can only be attached to an EV bay.')

    def __str__(self):
        return f'Charger @ slot {self.slot.number} - {self.get_status_display()}'