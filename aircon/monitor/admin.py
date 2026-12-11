from django.contrib import admin
from .models import Building, Classroom, AirconLog


@admin.register(Building)
class BuildingAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'color', 'order', 'total_classrooms', 'active_ac_count')
    prepopulated_fields = {'code': ('name',)}


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ('room_number', 'building', 'floor', 'current_status', 'current_temp', 'last_updated', 'last_logged_by')
    list_filter = ('building', 'current_status', 'floor')
    search_fields = ('room_number', 'building__name')


@admin.register(AirconLog)
class AirconLogAdmin(admin.ModelAdmin):
    list_display = ('classroom', 'timestamp', 'status', 'temperature', 'action', 'staff_name', 'is_energy_waste')
    list_filter = ('status', 'action', 'is_energy_waste', 'classroom__building')
    search_fields = ('classroom__room_number', 'staff_name', 'remarks')
    date_hierarchy = 'timestamp'
