from django.urls import path
from . import views

urlpatterns = [
    # Public
    path('', views.home, name='home'),
    path('search/', views.search_buses, name='search_buses'),
    path('register/', views.register, name='register'),

    # Seat + Booking
    path('schedule/<int:schedule_id>/seats/', views.select_seats, name='select_seats'),
    path('schedule/<int:schedule_id>/confirm/', views.confirm_booking, name='confirm_booking'),
    path('booking/<uuid:booking_id>/', views.booking_detail, name='booking_detail'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('booking/<uuid:booking_id>/cancel/', views.cancel_booking, name='cancel_booking'),

    # Admin
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/bookings/', views.admin_bookings, name='admin_bookings'),
    path('dashboard/schedules/', views.admin_schedules, name='admin_schedules'),

    # Real-time seat status API (polled every 5s)
    path('api/seats/<int:schedule_id>/status/', views.api_seat_status, name='api_seat_status'),
]
