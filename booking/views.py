from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.utils.timezone import make_aware
from django.db.models import Q, Count, Sum
from django.views.decorators.http import require_POST, require_GET
from django.contrib.auth.models import User
from datetime import datetime, timedelta, time
import json

from .models import City, Bus, Route, Schedule, Seat, Booking
from .forms import RegisterForm


def home(request):
    cities = City.objects.filter(is_active=True)
    popular_routes = Route.objects.filter(
        is_active=True
    ).select_related('source', 'destination').annotate(
        trip_count=Count('schedules')
    ).order_by('-trip_count')[:6]
    return render(request, 'booking/home.html', {
        'cities': cities,
        'popular_routes': popular_routes,
    })


def search_buses(request):
    schedules = []
    source = destination = travel_date = None
    cities = City.objects.filter(is_active=True)
    date_str = request.GET.get('date', '').strip()
    src_id = request.GET.get('source')
    dst_id = request.GET.get('destination')

    if src_id and dst_id:
        try:
            source = City.objects.get(id=src_id)
            destination = City.objects.get(id=dst_id)

            # Default to today if no date given
            if date_str:
                try:
                    travel_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                except ValueError:
                    travel_date = timezone.now().date()
            else:
                travel_date = timezone.now().date()

            day_start = make_aware(datetime.combine(travel_date, time.min))
            day_end   = make_aware(datetime.combine(travel_date + timedelta(days=1), time.min))

            schedules = Schedule.objects.filter(
                route__source=source,
                route__destination=destination,
                departure_time__gte=day_start,
                departure_time__lt=day_end,
                status__in=['scheduled', 'running'],
            ).select_related('bus', 'route__source', 'route__destination').order_by('departure_time')

            # If nothing on exact date, find nearest future date with buses
            if not schedules.exists():
                now_start = make_aware(datetime.combine(timezone.now().date(), time.min))
                future = Schedule.objects.filter(
                    route__source=source,
                    route__destination=destination,
                    status__in=['scheduled', 'running'],
                    departure_time__gte=now_start,
                ).select_related('bus', 'route__source', 'route__destination').order_by('departure_time')

                if future.exists():
                    nearest_date = future.first().departure_time.date()
                    near_start = make_aware(datetime.combine(nearest_date, time.min))
                    near_end   = make_aware(datetime.combine(nearest_date + timedelta(days=1), time.min))
                    schedules = future.filter(departure_time__gte=near_start, departure_time__lt=near_end)
                    messages.info(request,
                        f"No buses on {travel_date.strftime('%d %b %Y')}. "
                        f"Showing next available buses on {nearest_date.strftime('%d %b %Y')}.")
                    travel_date = nearest_date
                else:
                    # Seed data may be stale — show any schedules for this route
                    schedules = Schedule.objects.filter(
                        route__source=source,
                        route__destination=destination,
                        status__in=['scheduled', 'running'],
                    ).select_related('bus', 'route__source', 'route__destination').order_by('departure_time')
                    if schedules.exists():
                        travel_date = schedules.first().departure_time.date()
                        messages.info(request, "Showing all available buses for this route.")
                    else:
                        messages.warning(request,
                            "No buses found for this route. Run: python manage.py seed_data")

        except City.DoesNotExist:
            messages.error(request, "Invalid city selected.")

    return render(request, 'booking/search.html', {
        'schedules': schedules,
        'source': source,
        'destination': destination,
        'travel_date': travel_date,
        'cities': cities,
        'date_str': date_str,
        'search_count': schedules.count() if hasattr(schedules, 'count') else len(schedules),
    })


@login_required
def select_seats(request, schedule_id):
    schedule = get_object_or_404(Schedule, id=schedule_id, status__in=['scheduled', 'running'])
    seats = Seat.objects.filter(schedule=schedule).order_by('seat_number')
    return render(request, 'booking/seats.html', {
        'schedule': schedule,
        'seats': seats,
    })


@require_GET
def api_seat_status(request, schedule_id):
    schedule = get_object_or_404(Schedule, id=schedule_id)
    seats = Seat.objects.filter(schedule=schedule).values('id', 'seat_number', 'seat_type', 'status')
    return JsonResponse({
        'schedule_id': schedule_id,
        'available': schedule.available_seats,
        'seats': list(seats),
        'timestamp': timezone.now().isoformat(),
    })


@login_required
def confirm_booking(request, schedule_id):
    schedule = get_object_or_404(Schedule, id=schedule_id, status__in=['scheduled', 'running'])

    if request.method == 'POST':
        seat_ids_raw = request.POST.get('seat_ids', '')
        seat_ids = [s for s in seat_ids_raw.split(',') if s.strip()]
        passenger_name  = request.POST.get('passenger_name', '').strip()
        passenger_email = request.POST.get('passenger_email', '').strip()
        passenger_phone = request.POST.get('passenger_phone', '').strip()

        if not seat_ids:
            messages.error(request, "Please select at least one seat.")
            return redirect('select_seats', schedule_id=schedule_id)
        if not all([passenger_name, passenger_email, passenger_phone]):
            messages.error(request, "Please fill all passenger details.")
            return redirect('select_seats', schedule_id=schedule_id)

        seats = Seat.objects.filter(id__in=seat_ids, schedule=schedule, status='available')
        if seats.count() != len(seat_ids):
            messages.error(request, "One or more seats were just booked by someone else. Please re-select.")
            return redirect('select_seats', schedule_id=schedule_id)

        total_fare = schedule.fare * seats.count()
        booking = Booking.objects.create(
            user=request.user,
            schedule=schedule,
            passenger_name=passenger_name,
            passenger_email=passenger_email,
            passenger_phone=passenger_phone,
            total_fare=total_fare,
            status='confirmed',
        )
        booking.seats.set(seats)
        seats.update(status='booked')
        schedule.available_seats = max(0, schedule.available_seats - seats.count())
        schedule.save()

        messages.success(request, f"Booking confirmed! Ref: {booking.booking_ref()}")
        return redirect('booking_detail', booking_id=booking.booking_id)

    seat_ids_raw = request.GET.get('seats', '')
    seat_ids = [s for s in seat_ids_raw.split(',') if s.strip()]
    seats = Seat.objects.filter(id__in=seat_ids, schedule=schedule, status='available')
    total_fare = schedule.fare * seats.count()

    return render(request, 'booking/confirm.html', {
        'schedule': schedule,
        'seats': seats,
        'total_fare': total_fare,
        'seat_ids_str': ','.join(seat_ids),
    })


@login_required
def booking_detail(request, booking_id):
    booking = get_object_or_404(Booking, booking_id=booking_id, user=request.user)
    return render(request, 'booking/booking_detail.html', {'booking': booking})


@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(
        user=request.user
    ).prefetch_related('seats').select_related(
        'schedule__bus', 'schedule__route__source', 'schedule__route__destination'
    )
    return render(request, 'booking/my_bookings.html', {'bookings': bookings})


@login_required
@require_POST
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, booking_id=booking_id, user=request.user)
    if booking.status == 'confirmed':
        reason = request.POST.get('reason', 'Cancelled by user')
        booking.status = 'cancelled'
        booking.cancelled_at = timezone.now()
        booking.cancellation_reason = reason
        booking.save()
        booking.seats.update(status='available')
        booking.schedule.available_seats += booking.seats.count()
        booking.schedule.save()
        messages.success(request, "Booking cancelled. Seats are now available.")
    else:
        messages.error(request, "This booking is already cancelled.")
    return redirect('my_bookings')


def register(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome to BusBook, {user.first_name}!")
            return redirect('home')
    else:
        form = RegisterForm()
    return render(request, 'booking/register.html', {'form': form})


def is_admin(user):
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    today = timezone.now().date()
    stats = {
        'total_bookings': Booking.objects.count(),
        'confirmed': Booking.objects.filter(status='confirmed').count(),
        'cancelled': Booking.objects.filter(status='cancelled').count(),
        'revenue': Booking.objects.filter(status='confirmed').aggregate(Sum('total_fare'))['total_fare__sum'] or 0,
        'today_bookings': Booking.objects.filter(booked_at__date=today).count(),
        'total_users': User.objects.filter(is_staff=False).count(),
        'active_buses': Bus.objects.filter(is_active=True).count(),
        'total_schedules': Schedule.objects.count(),
    }
    recent_bookings = Booking.objects.select_related(
        'user', 'schedule__bus', 'schedule__route__source', 'schedule__route__destination'
    ).order_by('-booked_at')[:10]
    popular_routes = Route.objects.annotate(
        booking_count=Count('schedules__bookings')
    ).order_by('-booking_count')[:5]

    return render(request, 'booking/admin_dashboard.html', {
        'stats': stats,
        'recent_bookings': recent_bookings,
        'popular_routes': popular_routes,
    })


@login_required
@user_passes_test(is_admin)
def admin_bookings(request):
    status_filter = request.GET.get('status', '')
    qs = Booking.objects.select_related(
        'user', 'schedule__bus', 'schedule__route__source', 'schedule__route__destination'
    ).order_by('-booked_at')
    if status_filter:
        qs = qs.filter(status=status_filter)
    return render(request, 'booking/admin_bookings.html', {
        'bookings': qs,
        'status_filter': status_filter,
    })


@login_required
@user_passes_test(is_admin)
def admin_schedules(request):
    schedules = Schedule.objects.select_related(
        'bus', 'route__source', 'route__destination'
    ).order_by('-departure_time')
    return render(request, 'booking/admin_schedules.html', {'schedules': schedules})