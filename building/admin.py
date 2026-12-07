"""Admin configuration for the building app (report section 6.13)."""
from django.contrib import admin

from .models import Building, EVCharger, Floor, ParkingSlot, Space

admin.site.site_header = 'Urban Mixed-Use Portal - Administration'
admin.site.site_title = 'Urban Mixed-Use Portal'
admin.site.index_title = 'Building data'


@admin.register(Building)
class BuildingAdmin(admin.ModelAdmin):
    list_display = ['name', 'plot_width_mm', 'plot_depth_mm', 'configuration']
    search_fields = ['name']


@admin.register(Floor)
class FloorAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'building', 'use_type', 'level_mm', 'height_mm']
    list_filter = ['use_type', 'building']
    list_select_related = ['building']
    search_fields = ['code', 'name']
    ordering = ['building', 'level_mm']


@admin.register(Space)
class SpaceAdmin(admin.ModelAdmin):
    list_display = ['floor', 'unit_code', 'name', 'kind', 'width_mm', 'depth_mm', 'area']
    list_filter = ['floor__building', 'floor', 'kind']
    list_select_related = ['floor']
    search_fields = ['name', 'unit_code', 'floor__code']
    ordering = ['floor__level_mm', 'unit_code', 'name']

    @admin.display(description='Area (m²)')
    def area(self, obj):
        return f'{obj.area_sqm:.2f}'


@admin.register(ParkingSlot)
class ParkingSlotAdmin(admin.ModelAdmin):
    list_display = ['floor', 'number', 'slot_type', 'width_mm', 'length_mm', 'is_occupied']
    list_filter = ['slot_type', 'is_occupied', 'floor__building']
    list_select_related = ['floor']
    search_fields = ['floor__code', 'number']
    ordering = ['floor__level_mm', 'number']


@admin.register(EVCharger)
class EVChargerAdmin(admin.ModelAdmin):
    list_display = ['slot', 'charger_type', 'power_kw', 'status']
    list_filter = ['charger_type', 'status']
    list_select_related = ['slot__floor']
    search_fields = ['slot__floor__code', 'slot__number']
    ordering = ['slot__floor__level_mm', 'slot__number']
