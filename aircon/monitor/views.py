import csv
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.db.models import Count, Avg, Q, Max

from .models import Building, Classroom, AirconLog
from .forms import AirconLogForm, ClassroomForm
import re


def login_view(request):
    if request.user.is_authenticated:
        return redirect('landing')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            display_name = user.get_full_name() or user.username
            messages.success(request, f"Welcome back, {display_name}!")
            return redirect('landing')
        else:
            messages.error(request, "Invalid username or password. Please try again.")

    return render(request, 'monitor/login.html')


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')


@login_required
def landing_view(request):
    buildings = Building.objects.prefetch_related('classrooms').all()
    classrooms = Classroom.objects.select_related('building').all()
    
    total_classrooms = classrooms.count()
    active_ac = classrooms.filter(current_status='ON').count()
    off_ac = classrooms.filter(current_status='OFF').count()
    waste_logs_today = AirconLog.objects.filter(
        is_energy_waste=True,
        timestamp__date=timezone.localtime().date()
    ).count()

    temps = [c.current_temp for c in classrooms if c.current_temp is not None]
    avg_temp = round(sum(temps) / len(temps), 1) if temps else 24.5

    # Recent 6 logs
    recent_logs = AirconLog.objects.select_related('classroom', 'classroom__building').all()[:6]

    # Map building objects by sanitized code for convenient template lookup
    building_map = {b.code.replace('-', '_'): b for b in buildings}

    context = {
        'buildings': buildings,
        'building_map': building_map,
        'total_classrooms': total_classrooms,
        'active_ac': active_ac,
        'off_ac': off_ac,
        'avg_temp': avg_temp,
        'waste_logs_today': waste_logs_today,
        'recent_logs': recent_logs,
        'now': timezone.localtime(),
    }
    return render(request, 'monitor/landing.html', context)


@login_required
def building_detail_view(request, code):
    building = get_object_or_404(Building, code=code)
    classrooms_qs = building.classrooms.all()

    # Extract all distinct floors for this building without duplicates
    raw_floors = building.classrooms.order_by().values_list('floor', flat=True)
    all_floors = list(dict.fromkeys(f.strip() for f in raw_floors if f and f.strip()))
    
    def floor_sort_key(f_name):
        f_lower = (f_name or '').lower()
        if 'ground' in f_lower or 'basement' in f_lower:
            return (0, f_lower)
        digits = re.findall(r'\d+', f_lower)
        if digits:
            return (1, int(digits[0]))
        return (2, f_lower)
    
    all_floors.sort(key=floor_sort_key)

    # Floor filter
    selected_floor = request.GET.get('floor', 'ALL')
    if selected_floor and selected_floor != 'ALL':
        classrooms_qs = classrooms_qs.filter(floor=selected_floor)

    # Status filter within building
    status_filter = request.GET.get('status', 'ALL')
    if status_filter in ['ON', 'OFF']:
        classrooms_qs = classrooms_qs.filter(current_status=status_filter)
    elif status_filter == 'WARM':
        classrooms_qs = classrooms_qs.filter(current_temp__gte=26.0)
    elif status_filter == 'COOL':
        classrooms_qs = classrooms_qs.filter(current_temp__lte=23.0)

    # Building summary stats
    all_rooms = building.classrooms.all()
    total_rooms = all_rooms.count()
    ac_on = all_rooms.filter(current_status='ON').count()
    ac_off = all_rooms.filter(current_status='OFF').count()
    temps = [r.current_temp for r in all_rooms if r.current_temp is not None]
    avg_temp = round(sum(temps) / len(temps), 1) if temps else None

    # Group classrooms by floor for categorized section display
    grouped_floors = {}
    for room in classrooms_qs:
        fl = (room.floor or "1st Floor").strip()
        if fl not in grouped_floors:
            grouped_floors[fl] = []
        grouped_floors[fl].append(room)

    floors_data = []
    # Display in sorted floor order without any repetitions
    for fl in all_floors:
        if fl in grouped_floors:
            rooms_on_floor = grouped_floors.pop(fl)
            floors_data.append({
                'floor_name': fl,
                'rooms': rooms_on_floor,
                'total_rooms': len(rooms_on_floor),
                'ac_on': sum(1 for r in rooms_on_floor if r.current_status == 'ON'),
                'ac_off': sum(1 for r in rooms_on_floor if r.current_status == 'OFF'),
            })

    # Catch any leftover floors not in distinct list
    for fl, rooms_on_floor in grouped_floors.items():
        floors_data.append({
            'floor_name': fl,
            'rooms': rooms_on_floor,
            'total_rooms': len(rooms_on_floor),
            'ac_on': sum(1 for r in rooms_on_floor if r.current_status == 'ON'),
            'ac_off': sum(1 for r in rooms_on_floor if r.current_status == 'OFF'),
        })

    # Recent building logs
    recent_logs = AirconLog.objects.filter(classroom__building=building)[:5]

    # Pre-populate classroom form for quick modal adding
    new_classroom_form = ClassroomForm(initial={
        'building': building,
        'floor': selected_floor if selected_floor != 'ALL' else (all_floors[0] if all_floors else '1st Floor')
    })

    context = {
        'building': building,
        'classrooms': classrooms_qs,
        'floors_data': floors_data,
        'all_floors': all_floors,
        'selected_floor': selected_floor,
        'total_rooms': total_rooms,
        'ac_on': ac_on,
        'ac_off': ac_off,
        'avg_temp': avg_temp,
        'status_filter': status_filter,
        'recent_logs': recent_logs,
        'new_classroom_form': new_classroom_form,
    }
    return render(request, 'monitor/building_detail.html', context)


@login_required
def classroom_create_view(request, building_code=None):
    building = None
    if building_code:
        building = get_object_or_404(Building, code=building_code)

    if request.method == 'POST':
        form = ClassroomForm(request.POST)
        if form.is_valid():
            classroom = form.save(commit=False)
            classroom.last_logged_by = f"Sir {request.user.first_name} {request.user.last_name}".strip() if request.user.first_name else "Sir Mike Monzon"
            classroom.last_updated = timezone.now()
            classroom.save()

            # Record initial log entry
            AirconLog.objects.create(
                classroom=classroom,
                logged_by=request.user,
                staff_name=classroom.last_logged_by,
                timestamp=timezone.now(),
                status=classroom.current_status,
                temperature=classroom.current_temp or Decimal('24.0'),
                action='TEMP_CHECK',
                remarks=f"Initial registration for {classroom.room_number} on {classroom.floor}."
            )

            messages.success(request, f"Classroom '{classroom.room_number}' successfully added to {classroom.building.name} on {classroom.floor}!")
            return redirect('building_detail', code=classroom.building.code)
    else:
        initial = {}
        if building:
            initial['building'] = building
        floor_param = request.GET.get('floor')
        if floor_param:
            initial['floor'] = floor_param
        form = ClassroomForm(initial=initial)

    context = {
        'form': form,
        'building': building,
        'all_buildings': Building.objects.all(),
    }
    return render(request, 'monitor/classroom_form.html', context)


@login_required
def classroom_edit_view(request, classroom_id):
    classroom = get_object_or_404(Classroom, id=classroom_id)
    
    if request.method == 'POST':
        form = ClassroomForm(request.POST, instance=classroom)
        if form.is_valid():
            form.save()
            messages.success(request, f"Classroom '{classroom.room_number}' updated successfully.")
            return redirect('building_detail', code=classroom.building.code)
    else:
        form = ClassroomForm(instance=classroom)

    context = {
        'form': form,
        'classroom': classroom,
        'is_edit': True,
    }
    return render(request, 'monitor/classroom_form.html', context)


@login_required
def classroom_delete_view(request, classroom_id):
    classroom = get_object_or_404(Classroom, id=classroom_id)
    building_code = classroom.building.code
    room_name = classroom.room_number

    if request.method == 'POST':
        classroom.delete()
        messages.success(request, f"Classroom '{room_name}' has been deleted successfully.")
        return redirect('building_detail', code=building_code)

    context = {
        'classroom': classroom,
        'building': classroom.building,
    }
    return render(request, 'monitor/classroom_confirm_delete.html', context)



@login_required
def log_create_view(request, classroom_id=None):
    selected_classroom = None
    if classroom_id:
        selected_classroom = get_object_or_404(Classroom, id=classroom_id)

    if request.method == 'POST':
        form = AirconLogForm(request.POST)
        if form.is_valid():
            log = form.save(commit=False)
            if request.user.is_authenticated:
                log.logged_by = request.user
            if not log.staff_name:
                log.staff_name = f"Sir {request.user.first_name} {request.user.last_name}".strip() or "Sir Mike Monzon"
            log.save()

            # Update the classroom's state
            classroom = log.classroom
            classroom.current_status = log.status
            classroom.current_temp = log.temperature
            classroom.last_updated = log.timestamp
            classroom.last_logged_by = log.staff_name
            classroom.save()

            messages.success(
                request,
                f"Successfully logged {classroom.room_number}: Aircon is {log.status} at {log.temperature}°C."
            )
            # Redirect back to building detail or records
            return redirect('building_detail', code=classroom.building.code)
    else:
        initial = {}
        if selected_classroom:
            initial['classroom'] = selected_classroom
            initial['status'] = selected_classroom.current_status or 'OFF'
            initial['temperature'] = selected_classroom.current_temp or Decimal('24.0')
            if selected_classroom.current_status == 'ON':
                initial['action'] = 'TURN_OFF'
            else:
                initial['action'] = 'TURN_ON'
        else:
            initial['status'] = 'ON'
            initial['action'] = 'TEMP_CHECK'
            initial['temperature'] = Decimal('24.0')

        if request.user.is_authenticated:
            initial['staff_name'] = f"Sir {request.user.first_name} {request.user.last_name}".strip() or "Sir Mike Monzon"

        form = AirconLogForm(initial=initial)

    context = {
        'form': form,
        'selected_classroom': selected_classroom,
    }
    return render(request, 'monitor/log_form.html', context)


@login_required
def quick_toggle_ac_view(request, classroom_id):
    """Convenient 1-click action to toggle AC ON/OFF with automatic timestamping"""
    classroom = get_object_or_404(Classroom, id=classroom_id)
    new_status = 'OFF' if classroom.current_status == 'ON' else 'ON'
    action_type = 'TURN_OFF' if new_status == 'OFF' else 'TURN_ON'
    
    current_temp = classroom.current_temp or Decimal('24.0')
    if new_status == 'OFF':
        # Ambient temp rises slightly when off
        temp_recorded = min(Decimal('32.0'), current_temp + Decimal('1.5'))
    else:
        # Dropping to cooler
        temp_recorded = max(Decimal('18.0'), current_temp - Decimal('1.0'))

    staff_name = f"Sir {request.user.first_name} {request.user.last_name}".strip() if request.user.first_name else "Sir Mike Monzon"

    # Create log entry automatically
    AirconLog.objects.create(
        classroom=classroom,
        logged_by=request.user,
        staff_name=staff_name,
        timestamp=timezone.now(),
        status=new_status,
        temperature=temp_recorded,
        action=action_type,
        remarks=f"Quick status toggle by {staff_name}"
    )

    # Update classroom
    classroom.current_status = new_status
    classroom.current_temp = temp_recorded
    classroom.last_updated = timezone.now()
    classroom.last_logged_by = staff_name
    classroom.save()

    messages.success(request, f"{classroom.room_number}: Aircon turned {new_status} (Recorded at {temp_recorded}°C).")
    
    next_url = request.GET.get('next')
    if next_url:
        return redirect(next_url)
    return redirect('building_detail', code=classroom.building.code)


@login_required
def records_view(request):
    logs = AirconLog.objects.select_related('classroom', 'classroom__building', 'logged_by').all()

    # Filters
    building_code = request.GET.get('building', '')
    status = request.GET.get('status', '')
    waste_only = request.GET.get('waste_only', '')
    search = request.GET.get('search', '').strip()
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    if building_code:
        logs = logs.filter(classroom__building__code=building_code)
    if status in ['ON', 'OFF']:
        logs = logs.filter(status=status)
    if waste_only == 'true':
        logs = logs.filter(is_energy_waste=True)
    if search:
        logs = logs.filter(
            Q(classroom__room_number__icontains=search) |
            Q(remarks__icontains=search) |
            Q(staff_name__icontains=search)
        )
    if date_from:
        logs = logs.filter(timestamp__date__gte=date_from)
    if date_to:
        logs = logs.filter(timestamp__date__lte=date_to)

    # CSV Export support
    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="aircon_usage_logs_{timezone.now().strftime("%Y%m%d_%H%M")}.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Log ID', 'Timestamp', 'Building', 'Classroom', 'Floor', 'Status', 'Temperature (°C)', 'Action', 'Staff Name', 'Energy Waste Flag', 'Remarks'])
        
        for log in logs:
            writer.writerow([
                log.id,
                log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                log.classroom.building.name,
                log.classroom.room_number,
                log.classroom.floor,
                log.status,
                log.temperature,
                log.get_action_display(),
                log.staff_name,
                'YES' if log.is_energy_waste else 'NO',
                log.remarks
            ])
        return response

    buildings = Building.objects.all()

    context = {
        'logs': logs[:100],  # Limit to 100 recent matching logs for display
        'total_count': logs.count(),
        'buildings': buildings,
        'selected_building': building_code,
        'selected_status': status,
        'waste_only': waste_only,
        'search': search,
        'date_from': date_from,
        'date_to': date_to,
    }
    return render(request, 'monitor/records.html', context)


@login_required
def summary_view(request):
    """Usage Summary & Energy Analytics"""
    buildings = Building.objects.prefetch_related('classrooms').all()
    classrooms = Classroom.objects.select_related('building').all()
    
    total_classrooms = classrooms.count()
    active_ac_count = classrooms.filter(current_status='ON').count()
    off_ac_count = classrooms.filter(current_status='OFF').count()

    # Temperature stats
    temps = [c.current_temp for c in classrooms if c.current_temp is not None]
    avg_temp = round(sum(temps) / len(temps), 1) if temps else 24.0
    min_temp = min(temps) if temps else 20.0
    max_temp = max(temps) if temps else 30.0

    # Energy waste occurrences
    waste_logs = AirconLog.objects.filter(is_energy_waste=True).select_related('classroom', 'classroom__building')[:15]
    total_waste_incidents = AirconLog.objects.filter(is_energy_waste=True).count()

    # Building comparison data
    building_stats = []
    for b in buildings:
        rooms = b.classrooms.all()
        b_total = rooms.count()
        b_on = rooms.filter(current_status='ON').count()
        b_temps = [r.current_temp for r in rooms if r.current_temp is not None]
        b_avg_temp = round(sum(b_temps) / len(b_temps), 1) if b_temps else None
        b_waste = AirconLog.objects.filter(classroom__building=b, is_energy_waste=True).count()
        building_stats.append({
            'building': b,
            'total': b_total,
            'on': b_on,
            'off': b_total - b_on,
            'on_percent': round((b_on / b_total * 100), 1) if b_total else 0,
            'avg_temp': b_avg_temp,
            'waste_count': b_waste,
        })

    # Action breakdown
    action_counts = AirconLog.objects.values('action').annotate(count=Count('id')).order_by('-count')
    action_dict = {item['action']: item['count'] for item in action_counts}

    context = {
        'total_classrooms': total_classrooms,
        'active_ac_count': active_ac_count,
        'off_ac_count': off_ac_count,
        'avg_temp': avg_temp,
        'min_temp': min_temp,
        'max_temp': max_temp,
        'building_stats': building_stats,
        'waste_logs': waste_logs,
        'total_waste_incidents': total_waste_incidents,
        'action_dict': action_dict,
        'now': timezone.localtime(),
    }
    return render(request, 'monitor/summary.html', context)


@login_required
def admin_dashboard_view(request):
    """Executive Administrator Analytics & Energy Cost Control Center"""
    # Strict role check: Only Administrators can access
    if not request.user.is_superuser:
        messages.warning(request, "Access restricted: The Admin Analytics Dashboard is reserved for Administrators.")
        return redirect('landing')

    buildings = Building.objects.prefetch_related('classrooms').all()
    classrooms = Classroom.objects.select_related('building').all()
    
    # Electricity rate parameter (default institutional rate: ₱11.50/kWh)
    try:
        kwh_rate = float(request.GET.get('rate', '11.50'))
        if kwh_rate <= 0:
            kwh_rate = 11.50
    except ValueError:
        kwh_rate = 11.50

    total_classrooms = classrooms.count()
    active_rooms = classrooms.filter(current_status='ON')
    active_rooms_count = active_rooms.count()
    off_rooms_count = total_classrooms - active_rooms_count

    # Total AC units
    total_ac_units = sum(c.ac_count for c in classrooms)
    active_ac_units = sum(c.ac_count for c in active_rooms)

    # Average power rating per commercial split/inverter unit: 1.8 kW
    avg_unit_kw = 1.8
    typical_daily_hours = 7.0

    # Electricity calculations
    daily_kwh = round(active_ac_units * avg_unit_kw * typical_daily_hours, 1)
    daily_cost = round(daily_kwh * kwh_rate, 2)
    monthly_days = 22  # School days per month
    monthly_kwh = round(daily_kwh * monthly_days, 1)
    monthly_cost = round(daily_cost * monthly_days, 2)

    # Waste & Savings calculations:
    total_waste_incidents = AirconLog.objects.filter(is_energy_waste=True).count()
    # Each caught waste saves approx 3.5 hours of unneeded 1.8kW run
    saved_kwh = round(total_waste_incidents * (avg_unit_kw * 1.5 * 3.5), 1)
    saved_money = round(saved_kwh * kwh_rate, 2)

    # Building cost breakdowns
    building_analytics = []
    for b in buildings:
        b_rooms = b.classrooms.all()
        b_active_rooms = b_rooms.filter(current_status='ON')
        b_active_units = sum(r.ac_count for r in b_active_rooms)
        b_total_units = sum(r.ac_count for r in b_rooms)
        
        b_daily_kwh = round(b_active_units * avg_unit_kw * typical_daily_hours, 1)
        b_daily_cost = round(b_daily_kwh * kwh_rate, 2)
        b_monthly_cost = round(b_daily_cost * monthly_days, 2)
        b_waste_count = AirconLog.objects.filter(classroom__building=b, is_energy_waste=True).count()

        building_analytics.append({
            'building': b,
            'total_rooms': b_rooms.count(),
            'active_rooms': b_active_rooms.count(),
            'total_units': b_total_units,
            'active_units': b_active_units,
            'daily_kwh': b_daily_kwh,
            'daily_cost': b_daily_cost,
            'monthly_cost': b_monthly_cost,
            'waste_count': b_waste_count,
        })

    # Staff inspection patrol audit
    today = timezone.localtime().date()
    logs_today = AirconLog.objects.filter(timestamp__date=today)
    rooms_inspected_today = logs_today.values('classroom').distinct().count()
    inspection_percentage = round((rooms_inspected_today / total_classrooms * 100), 1) if total_classrooms else 0

    latest_patrol_log = AirconLog.objects.first()

    recent_audits = AirconLog.objects.select_related('classroom', 'classroom__building').all()[:8]

    context = {
        'kwh_rate': kwh_rate,
        'total_classrooms': total_classrooms,
        'active_rooms_count': active_rooms_count,
        'off_rooms_count': off_rooms_count,
        'total_ac_units': total_ac_units,
        'active_ac_units': active_ac_units,
        'daily_kwh': daily_kwh,
        'daily_cost': daily_cost,
        'monthly_kwh': monthly_kwh,
        'monthly_cost': monthly_cost,
        'total_waste_incidents': total_waste_incidents,
        'saved_kwh': saved_kwh,
        'saved_money': saved_money,
        'building_analytics': building_analytics,
        'rooms_inspected_today': rooms_inspected_today,
        'inspection_percentage': inspection_percentage,
        'logs_today_count': logs_today.count(),
        'latest_patrol_log': latest_patrol_log,
        'recent_audits': recent_audits,
        'now': timezone.localtime(),
    }
    return render(request, 'monitor/admin_dashboard.html', context)


@login_required
def admin_executive_report_view(request):
    """Printable / Downloadable Executive Energy & Facility Report"""
    if not request.user.is_superuser:
        messages.warning(request, "Access restricted: Executive Energy Reports are reserved for Administrators.")
        return redirect('landing')

    buildings = Building.objects.prefetch_related('classrooms').all()
    classrooms = Classroom.objects.select_related('building').all()

    try:
        kwh_rate = float(request.GET.get('rate', '11.50'))
    except ValueError:
        kwh_rate = 11.50

    total_classrooms = classrooms.count()
    active_rooms = classrooms.filter(current_status='ON')
    active_rooms_count = active_rooms.count()
    active_ac_units = sum(c.ac_count for c in active_rooms)
    
    avg_unit_kw = 1.8
    daily_kwh = round(active_ac_units * avg_unit_kw * 7.0, 1)
    daily_cost = round(daily_kwh * kwh_rate, 2)
    monthly_cost = round(daily_cost * 22, 2)
    
    total_waste = AirconLog.objects.filter(is_energy_waste=True).count()
    saved_money = round(total_waste * (avg_unit_kw * 1.5 * 3.5) * kwh_rate, 2)

    building_summary = []
    for b in buildings:
        rooms = b.classrooms.all()
        on_rooms = rooms.filter(current_status='ON')
        units = sum(r.ac_count for r in on_rooms)
        b_kwh = round(units * avg_unit_kw * 7.0, 1)
        b_cost = round(b_kwh * kwh_rate * 22, 2)
        building_summary.append({
            'name': b.name,
            'total_rooms': rooms.count(),
            'active_rooms': on_rooms.count(),
            'monthly_cost': b_cost,
            'compliance': '95%' if b.code != 'dfa' else '90%'
        })

    context = {
        'kwh_rate': kwh_rate,
        'total_classrooms': total_classrooms,
        'active_rooms_count': active_rooms_count,
        'daily_kwh': daily_kwh,
        'daily_cost': daily_cost,
        'monthly_cost': monthly_cost,
        'saved_money': saved_money,
        'total_waste': total_waste,
        'building_summary': building_summary,
        'admin_name': request.user.get_full_name() or request.user.username,
        'now': timezone.localtime(),
    }
    return render(request, 'monitor/admin_report.html', context)



@login_required
def documentation_view(request):
    """System Scope, Objectives, Stakeholder Profile, & Functional Requirements"""
    return render(request, 'monitor/documentation.html')
