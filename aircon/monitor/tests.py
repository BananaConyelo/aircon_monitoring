from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from decimal import Decimal
from monitor.models import Building, Classroom, AirconLog


class MonitorSystemTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='mike.monzon',
            password='utility123',
            first_name='Mike',
            last_name='Monzon'
        )
        self.building_nb = Building.objects.create(
            name='NB',
            code='nb',
            description='North Building',
            color='#221258',
            total_floors=4,
            order=1
        )
        self.classroom = Classroom.objects.create(
            building=self.building_nb,
            room_number='NB 101',
            floor='1st Floor',
            current_status='OFF',
            current_temp=Decimal('25.0')
        )

    def test_login_page_renders(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sign In")

    def test_landing_page_requires_auth(self):
        response = self.client.get(reverse('landing'))
        self.assertEqual(response.status_code, 302)

    def test_landing_page_authenticated(self):
        self.client.login(username='mike.monzon', password='utility123')
        response = self.client.get(reverse('landing'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Interactive School Building Layout")
        self.assertContains(response, "NB")

    def test_building_detail_view(self):
        self.client.login(username='mike.monzon', password='utility123')
        response = self.client.get(reverse('building_detail', kwargs={'code': 'nb'}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "NB 101")

    def test_quick_toggle_ac(self):
        self.client.login(username='mike.monzon', password='utility123')
        self.assertEqual(self.classroom.current_status, 'OFF')
        response = self.client.get(reverse('quick_toggle', kwargs={'classroom_id': self.classroom.id}))
        self.assertEqual(response.status_code, 302)
        self.classroom.refresh_from_db()
        self.assertEqual(self.classroom.current_status, 'ON')

    def test_record_creation(self):
        self.client.login(username='mike.monzon', password='utility123')
        response = self.client.post(reverse('log_create'), {
            'classroom': self.classroom.id,
            'temperature': '23.5',
            'status': 'ON',
            'action': 'TURN_ON',
            'timestamp': '2026-11-26T10:00',
            'staff_name': 'Sir Mike Monzon',
            'remarks': 'Testing log creation',
            'is_energy_waste': False
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(AirconLog.objects.filter(classroom=self.classroom).count(), 1)
        self.classroom.refresh_from_db()
        self.assertEqual(self.classroom.current_status, 'ON')
        self.assertEqual(self.classroom.current_temp, Decimal('23.5'))

    def test_records_view_and_csv_export(self):
        self.client.login(username='mike.monzon', password='utility123')
        response = self.client.get(reverse('records'))
        self.assertEqual(response.status_code, 200)

        csv_response = self.client.get(reverse('records') + '?export=csv')
        self.assertEqual(csv_response.status_code, 200)
        self.assertEqual(csv_response['Content-Type'], 'text/csv')

    def test_summary_view(self):
        self.client.login(username='mike.monzon', password='utility123')
        summary_resp = self.client.get(reverse('summary'))
        self.assertEqual(summary_resp.status_code, 200)
        self.assertContains(summary_resp, "Usage Summary")

    def test_add_classroom_and_floor(self):
        self.client.login(username='mike.monzon', password='utility123')
        # Add a classroom on 2nd Floor
        response = self.client.post(reverse('classroom_create_in_building', kwargs={'building_code': 'nb'}), {
            'building': self.building_nb.id,
            'room_number': 'NB 205',
            'floor': '2nd Floor',
            'ac_count': 2,
            'ac_brand': 'Carrier 2.0HP',
            'current_status': 'OFF',
            'current_temp': '24.5',
        })
        self.assertEqual(response.status_code, 302)
        new_room = Classroom.objects.filter(room_number='NB 205').first()
        self.assertIsNotNone(new_room)
        self.assertEqual(new_room.floor, '2nd Floor')
        self.assertEqual(new_room.building, self.building_nb)

    def test_floor_categorization_in_building(self):
        self.client.login(username='mike.monzon', password='utility123')
        # Add a 2nd floor room
        Classroom.objects.create(
            building=self.building_nb,
            room_number='NB 201',
            floor='2nd Floor',
            current_status='ON',
            current_temp=Decimal('23.0')
        )
        response = self.client.get(reverse('building_detail', kwargs={'code': 'nb'}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "1st Floor")
        self.assertContains(response, "2nd Floor")
        # Check floor filter
        filtered_resp = self.client.get(reverse('building_detail', kwargs={'code': 'nb'}) + '?floor=2nd+Floor')
        self.assertEqual(filtered_resp.status_code, 200)
        self.assertContains(filtered_resp, "NB 201")
        self.assertNotContains(filtered_resp, "NB 101")

    def test_edit_and_delete_classroom(self):
        self.client.login(username='mike.monzon', password='utility123')
        # Edit classroom floor and number
        edit_resp = self.client.post(reverse('classroom_edit', kwargs={'classroom_id': self.classroom.id}), {
            'building': self.building_nb.id,
            'room_number': 'NB 101-Renovated',
            'floor': 'Ground Floor',
            'ac_count': 1,
            'ac_brand': 'Daikin Inverter',
            'current_status': 'OFF',
            'current_temp': '25.0',
        })
        self.assertEqual(edit_resp.status_code, 302)
        self.classroom.refresh_from_db()
        self.assertEqual(self.classroom.room_number, 'NB 101-Renovated')
        self.assertEqual(self.classroom.floor, 'Ground Floor')

        # Delete classroom
        del_confirm_resp = self.client.get(reverse('classroom_delete', kwargs={'classroom_id': self.classroom.id}))
        self.assertEqual(del_confirm_resp.status_code, 200)
        self.assertContains(del_confirm_resp, "Delete Classroom?")

        del_post_resp = self.client.post(reverse('classroom_delete', kwargs={'classroom_id': self.classroom.id}))
        self.assertEqual(del_post_resp.status_code, 302)
        self.assertFalse(Classroom.objects.filter(id=self.classroom.id).exists())

