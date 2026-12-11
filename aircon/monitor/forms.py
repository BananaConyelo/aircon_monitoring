from django import forms
from django.utils import timezone
from .models import Classroom, AirconLog


class AirconLogForm(forms.ModelForm):
    classroom = forms.ModelChoiceField(
        queryset=Classroom.objects.select_related('building').all(),
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm'
        }),
        empty_label="-- Select Classroom --"
    )
    
    temperature = forms.DecimalField(
        max_digits=4,
        decimal_places=1,
        widget=forms.NumberInput(attrs={
            'class': 'w-full px-4 py-2.5 text-xl font-bold rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm',
            'step': '0.1',
            'min': '16.0',
            'max': '40.0',
            'placeholder': 'e.g. 24.0'
        }),
        help_text="Classroom ambient temperature in Celsius (°C)"
    )

    status = forms.ChoiceField(
        choices=AirconLog.STATUS_CHOICES,
        widget=forms.RadioSelect(attrs={
            'class': 'hidden peer'
        })
    )

    action = forms.ChoiceField(
        choices=AirconLog.ACTION_CHOICES,
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm'
        })
    )

    timestamp = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm',
            'type': 'datetime-local'
        }),
        initial=timezone.localtime
    )

    staff_name = forms.CharField(
        max_length=100,
        initial="Sir Mike Monzon",
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm',
            'placeholder': 'Utility Staff Name'
        })
    )

    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm resize-none',
            'rows': 3,
            'placeholder': 'Optional observations (e.g. Doors/windows closed, room unoccupied, AC turned off during break)'
        })
    )

    is_energy_waste = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'w-5 h-5 text-red-600 rounded border-gray-300 focus:ring-red-500'
        }),
        label="Flag as Energy Waste (AC was running unnecessarily in empty room)"
    )

    class Meta:
        model = AirconLog
        fields = ['classroom', 'temperature', 'status', 'action', 'timestamp', 'staff_name', 'remarks', 'is_energy_waste']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound and not self.initial.get('timestamp'):
            self.initial['timestamp'] = timezone.localtime().strftime('%Y-%m-%dT%H:%M')


class ClassroomForm(forms.ModelForm):
    building = forms.ModelChoiceField(
        queryset=Classroom._meta.get_field('building').related_model.objects.all(),
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm'
        })
    )

    room_number = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm',
            'placeholder': 'e.g. Room 101, Science Lab A, AVR'
        })
    )

    floor = forms.CharField(
        max_length=50,
        initial='1st Floor',
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm',
            'placeholder': 'e.g. 1st Floor, 2nd Floor, 3rd Floor, Ground Floor',
            'list': 'floorPresets'
        }),
        help_text="Select a standard floor or enter a new custom floor."
    )

    ac_count = forms.IntegerField(
        min_value=1,
        initial=1,
        widget=forms.NumberInput(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm',
            'min': '1',
            'max': '10'
        })
    )

    ac_brand = forms.CharField(
        max_length=100,
        initial="Split-Type Inverter",
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm',
            'placeholder': 'e.g. Carrier 2.0HP, Daikin Inverter'
        })
    )

    current_status = forms.ChoiceField(
        choices=Classroom.STATUS_CHOICES,
        initial='OFF',
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm'
        })
    )

    current_temp = forms.DecimalField(
        max_digits=4,
        decimal_places=1,
        initial=24.0,
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm',
            'step': '0.1',
            'min': '16.0',
            'max': '40.0',
            'placeholder': '24.0'
        })
    )

    class Meta:
        model = Classroom
        fields = ['building', 'room_number', 'floor', 'ac_count', 'ac_brand', 'current_status', 'current_temp']

