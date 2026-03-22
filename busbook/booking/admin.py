from django.contrib import admin
from .models import City, Bus, Route, Schedule, Seat, Booking


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ['name', 'state', 'is_active']
    list_filter = ['state', 'is_active']
    search_fields = ['name']


@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ['name', 'bus_number', 'bus_type', 'total_seats', 'operator_name', 'is_active']
    list_filter = ['bus_type', 'is_active']
    search_fields = ['name', 'bus_number']


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ['source', 'destination', 'distance_km', 'is_active']
    list_filter = ['is_active']


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ['bus', 'route', 'departure_time', 'arrival_time', 'fare', 'available_seats', 'status']
    list_filter = ['status']
    search_fields = ['bus__name', 'route__source__name', 'route__destination__name']


@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ['seat_number', 'schedule', 'seat_type', 'status']
    list_filter = ['status', 'seat_type']


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['booking_ref', 'user', 'passenger_name', 'schedule', 'total_fare', 'status', 'booked_at']
    list_filter = ['status']
    search_fields = ['passenger_name', 'passenger_email', 'user__username']
    readonly_fields = ['booking_id', 'booked_at']
