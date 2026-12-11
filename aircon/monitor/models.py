from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Building(models.Model):
    name = models.CharField(max_length=100)
    code = models.SlugField(max_length=50, unique=True)
    description = models.CharField(max_length=255, blank=True)
    color = models.CharField(max_length=20, default="#1e1358")
    total_floors = models.PositiveIntegerField(default=3, verbose_name="Number of Floors")
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    @property
    def floor_list(self):
        suffixes = {1: '1st', 2: '2nd', 3: '3rd'}
        return [f"{suffixes.get(i, f'{i}th')} Floor" for i in range(1, self.total_floors + 1)]

    @property
    def total_classrooms(self):
        return self.classrooms.count()

    @property
    def active_ac_count(self):
        return self.classrooms.filter(current_status='ON').count()

    @property
    def off_ac_count(self):
        return self.classrooms.filter(current_status='OFF').count()

    @property
    def average_temperature(self):
        temps = self.classrooms.exclude(current_temp__isnull=True).values_list('current_temp', flat=True)
        if temps:
            return round(sum(temps) / len(temps), 1)
        return None


class Classroom(models.Model):
    STATUS_CHOICES = [
        ('ON', 'Aircon ON'),
        ('OFF', 'Aircon OFF'),
    ]

    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name='classrooms')
    room_number = models.CharField(max_length=50)
    floor = models.CharField(max_length=50, default="1st Floor")
    ac_count = models.PositiveIntegerField(default=1, verbose_name="Number of AC Units")
    ac_brand = models.CharField(max_length=100, blank=True, default="Split-Type Inverter")
    current_status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='OFF')
    current_temp = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, verbose_name="Current Temp (°C)")
    last_updated = models.DateTimeField(null=True, blank=True)
    last_logged_by = models.CharField(max_length=100, blank=True, default="Sir Mike Monzon")

    class Meta:
        ordering = ['building', 'room_number']
        unique_together = ('building', 'room_number')

    def __str__(self):
        return f"{self.building.name} - {self.room_number}"

    @property
    def temp_badge_class(self):
        if self.current_temp is None:
            return "badge-gray"
        if self.current_temp <= 22.0:
            return "badge-blue"
        elif self.current_temp <= 25.5:
            return "badge-green"
        else:
            return "badge-amber"


class AirconLog(models.Model):
    STATUS_CHOICES = [
        ('ON', 'Aircon ON'),
        ('OFF', 'Aircon OFF'),
    ]

    ACTION_CHOICES = [
        ('TURN_ON', 'Turned ON Aircon'),
        ('TURN_OFF', 'Turned OFF / Shut-down'),
        ('TEMP_CHECK', 'Temperature Check / Routine'),
        ('EMERGENCY_SHUTOFF', 'Unattended Aircon Shut-off'),
    ]

    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='logs')
    logged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    staff_name = models.CharField(max_length=100, default="Sir Mike Monzon")
    timestamp = models.DateTimeField(default=timezone.now, verbose_name="Date & Time Logged")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    temperature = models.DecimalField(max_digits=4, decimal_places=1, verbose_name="Room Temperature (°C)")
    action = models.CharField(max_length=30, choices=ACTION_CHOICES, default='TEMP_CHECK')
    remarks = models.CharField(max_length=255, blank=True)
    is_energy_waste = models.BooleanField(default=False, verbose_name="Energy Waste Flag (Unnecessary Running)")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp', '-created_at']

    def __str__(self):
        return f"{self.classroom.room_number} [{self.status} - {self.temperature}°C] at {self.timestamp.strftime('%Y-%m-%d %H:%M')}"
