import os
import django
from decimal import Decimal
from datetime import timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'aircon.settings')
django.setup()

from django.contrib.auth.models import User
from django.utils import timezone
from monitor.models import Building, Classroom, AirconLog

def seed():
    print("Seeding database with verified buildings, unique floors, and accounts...")

    # 1. Create Administrator account: jessiemompero / jessiemompero123
    admin_user, _ = User.objects.get_or_create(
        username='jessiemompero',
        defaults={
            'email': 'jessiemompero@school.edu.ph',
            'first_name': 'Jessie',
            'last_name': 'Mompero',
            'is_staff': True,
            'is_superuser': True
        }
    )
    admin_user.set_password('jessiemompero123')
    admin_user.is_staff = True
    admin_user.is_superuser = True
    admin_user.save()
    print(f"Administrator user '{admin_user.username}' ready (password: jessiemompero123).")

    # 2. Create Utility Staff user (Sir Mike Monzon)
    user, created = User.objects.get_or_create(
        username='mike.monzon',
        defaults={
            'email': 'mike.monzon@school.edu.ph',
            'first_name': 'Mike',
            'last_name': 'Monzon',
            'is_staff': True,
            'is_superuser': False
        }
    )
    user.set_password('utility123')
    user.save()
    print(f"Utility Staff user '{user.username}' ready (password: utility123).")

    # Clean up old/extra rooms from DFA and LIBRARY
    Classroom.objects.filter(building__code='dfa', floor__icontains='3rd').delete()
    Classroom.objects.filter(building__code='library').exclude(room_number='Main Reading Hall').delete()

    # 2. Buildings data matching user specifications:
    # DFA: 2 floors, NB: 4 floors, ANNEX: 3 floors, LIBRARY: 1 floor & 1 classroom
    buildings_data = [
        {
            'name': 'NB',
            'code': 'nb',
            'description': 'North / New Building - Academic Classrooms & Laboratories (4 Floors)',
            'color': '#221258',  # Navy purple
            'total_floors': 4,
            'order': 1,
            'rooms': [
                ('NB 101', '1st Floor', 2, 'Carrier Split 2.5HP'),
                ('NB 102', '1st Floor', 2, 'Carrier Split 2.5HP'),
                ('NB 201', '2nd Floor', 2, 'Daikin Inverter 2.0HP'),
                ('NB 202', '2nd Floor', 2, 'Daikin Inverter 2.0HP'),
                ('NB 301', '3rd Floor', 1, 'Panasonic Inverter 2.0HP'),
                ('NB 302', '3rd Floor', 1, 'Panasonic Inverter 2.0HP'),
                ('NB 401', '4th Floor', 2, 'Carrier Inverter 2.5HP'),
                ('NB 402', '4th Floor', 2, 'Daikin Inverter 2.0HP'),
            ]
        },
        {
            'name': 'LIBRARY',
            'code': 'library',
            'description': 'University Learning Resource Center & Reading Hall (1 Floor)',
            'color': '#3d1618',  # Dark brown maroon
            'total_floors': 1,
            'order': 2,
            'rooms': [
                ('Main Reading Hall', '1st Floor', 3, 'Koppel Floor Mounted 3.0HP'),
            ]
        },
        {
            'name': 'DFA',
            'code': 'dfa',
            'description': 'Department of Fine Arts & Design Facilities (2 Floors)',
            'color': '#5f142f',  # Dark maroon magenta
            'total_floors': 2,
            'order': 3,
            'rooms': [
                ('DFA 101 (Drafting Studio)', '1st Floor', 2, 'Carrier Split 2.0HP'),
                ('DFA 102 (Theory Room)', '1st Floor', 1, 'Panasonic Inverter 1.5HP'),
                ('DFA 103 (Gallery & Exhibit)', '1st Floor', 2, 'Carrier Split 2.0HP'),
                ('DFA 201 (Digital Art Lab)', '2nd Floor', 3, 'Daikin Inverter 2.5HP'),
                ('DFA 202 (Lecture Hall)', '2nd Floor', 2, 'Carrier Split 2.0HP'),
                ('DFA 203 (Sculpture Studio & Faculty)', '2nd Floor', 2, 'Koppel Split 2.0HP'),
            ]
        },
        {
            'name': 'ANNEX (Main Wing)',
            'code': 'annex-main',
            'description': 'Annex Main Academic Wing - Multipurpose & General Classrooms (3 Floors)',
            'color': '#26239e',  # Royal blue
            'total_floors': 3,
            'order': 4,
            'rooms': [
                ('Annex 101', '1st Floor', 2, 'Daikin Inverter 2.0HP'),
                ('Annex 102', '1st Floor', 2, 'Daikin Inverter 2.0HP'),
                ('Annex 201', '2nd Floor', 2, 'Carrier Split 2.0HP'),
                ('Annex 202', '2nd Floor', 2, 'Carrier Split 2.0HP'),
                ('Annex 301 (Chemistry Lab)', '3rd Floor', 2, 'Koppel Split 2.5HP'),
                ('Annex 302 (Biology Lab)', '3rd Floor', 2, 'Koppel Split 2.5HP'),
            ]
        },
        {
            'name': 'ANNEX (East Wing)',
            'code': 'annex-east',
            'description': 'Annex East Wing - Specialized Lecture Rooms & Labs (3 Floors)',
            'color': '#1d5656',  # Dark teal
            'total_floors': 3,
            'order': 5,
            'rooms': [
                ('Annex East 101', '1st Floor', 2, 'Panasonic Inverter 2.0HP'),
                ('Annex East 102', '1st Floor', 2, 'Panasonic Inverter 2.0HP'),
                ('Annex East 201', '2nd Floor', 2, 'Carrier Split 2.0HP'),
                ('Annex East 202', '2nd Floor', 2, 'Carrier Split 2.0HP'),
                ('Annex East 301', '3rd Floor', 2, 'Koppel Split 2.0HP'),
                ('Annex East 302', '3rd Floor', 2, 'Koppel Split 2.0HP'),
            ]
        },
    ]

    now = timezone.now()

    # Pre-generate some realistic logs across the last 3 days
    log_samples = [
        # (room_name, hours_ago, status, temp, action, remarks, is_waste)
        ('NB 101', 1, 'ON', Decimal('23.5'), 'TEMP_CHECK', 'Regular class ongoing. Thermostat optimal.', False),
        ('NB 102', 2, 'OFF', Decimal('27.0'), 'TURN_OFF', 'Class dismissed, aircon shut off by staff.', False),
        ('NB 201', 0.5, 'ON', Decimal('24.0'), 'TEMP_CHECK', 'Classroom in session.', False),
        ('NB 202', 3, 'OFF', Decimal('26.8'), 'TURN_OFF', 'Turned off for lunch break.', False),
        ('NB 401', 0.7, 'ON', Decimal('23.8'), 'TEMP_CHECK', 'Senior high physics class.', False),
        ('Main Reading Hall', 1, 'ON', Decimal('22.8'), 'TEMP_CHECK', 'Students studying, AC cooling properly.', False),
        ('DFA 201 (Digital Art Lab)', 1.5, 'ON', Decimal('21.5'), 'TEMP_CHECK', 'High computer load requires cooler room.', False),
        ('DFA 101 (Drafting Studio)', 5, 'OFF', Decimal('27.2'), 'TURN_OFF', 'Studio session ended.', False),
        ('Annex 101', 0.8, 'ON', Decimal('24.2'), 'TEMP_CHECK', 'Normal classroom usage.', False),
        ('Annex 201', 2.5, 'OFF', Decimal('26.0'), 'TURN_OFF', 'Room locked, units turned off.', False),
        ('Annex 301 (Chemistry Lab)', 6, 'OFF', Decimal('25.0'), 'EMERGENCY_SHUTOFF', 'Aircon left ON over lunch break without occupants. Shut down.', True),
        ('Annex East 101', 2, 'ON', Decimal('23.0'), 'TURN_ON', 'Afternoon session started.', False),
        ('Annex East 201', 7, 'OFF', Decimal('26.5'), 'TURN_OFF', 'Evening shut-off routine complete.', False),
        ('Annex East 301', 1.2, 'ON', Decimal('24.0'), 'TEMP_CHECK', 'Lecture room occupied.', False),
    ]

    for b_data in buildings_data:
        building, _ = Building.objects.update_or_create(
            code=b_data['code'],
            defaults={
                'name': b_data['name'],
                'description': b_data['description'],
                'color': b_data['color'],
                'total_floors': b_data['total_floors'],
                'order': b_data['order']
            }
        )
        print(f"Building: {building.name} ({building.total_floors} Floor{'s' if building.total_floors > 1 else ''})")

        for r_num, floor, ac_count, ac_brand in b_data['rooms']:
            classroom, _ = Classroom.objects.update_or_create(
                building=building,
                room_number=r_num,
                defaults={
                    'floor': floor,
                    'ac_count': ac_count,
                    'ac_brand': ac_brand,
                    'current_status': 'OFF',
                    'current_temp': Decimal('26.0'),
                    'last_updated': now - timedelta(hours=4),
                    'last_logged_by': 'Sir Mike Monzon'
                }
            )

    # Insert sample logs
    for room_name, hrs_ago, status, temp, action, remarks, is_waste in log_samples:
        try:
            room = Classroom.objects.get(room_number=room_name)
            t = now - timedelta(hours=hrs_ago)
            AirconLog.objects.create(
                classroom=room,
                logged_by=user,
                staff_name='Sir Mike Monzon',
                timestamp=t,
                status=status,
                temperature=temp,
                action=action,
                remarks=remarks,
                is_energy_waste=is_waste
            )
            # Update room current state to latest log
            if room.last_updated is None or t > room.last_updated:
                room.current_status = status
                room.current_temp = temp
                room.last_updated = t
                room.last_logged_by = 'Sir Mike Monzon'
                room.save()
        except Classroom.DoesNotExist:
            pass

    print("Database updated: unique floors verified, Library has 1st floor & 1 classroom only!")

if __name__ == '__main__':
    seed()
