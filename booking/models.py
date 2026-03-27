from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid


class City(models.Model):
    name = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Cities"
        ordering = ['name']

    def __str__(self):
        return f"{self.name}, {self.state}"


class Bus(models.Model):
    BUS_TYPE_CHOICES = [
        ('city', 'City Bus'),
        ('interstate', 'Interstate'),
        ('ac', 'AC Sleeper'),
        ('nonac', 'Non-AC Sleeper'),
        ('semi', 'Semi-Sleeper'),
        ('volvo', 'Volvo AC'),
    ]
    name = models.CharField(max_length=100)
    bus_number = models.CharField(max_length=20, unique=True)
    bus_type = models.CharField(max_length=20, choices=BUS_TYPE_CHOICES)
    total_seats = models.IntegerField(default=40)
    amenities = models.TextField(blank=True)
    operator_name = models.CharField(max_length=100, default='BusBook Travels')
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.bus_number})"

    def get_amenities_list(self):
        if self.amenities:
            return [a.strip() for a in self.amenities.split(',') if a.strip()]
        return []

    def get_type_display_icon(self):
        icons = {'city': '🚌', 'interstate': '🚍', 'ac': '❄️', 'nonac': '🌬️', 'semi': '🛋️', 'volvo': '⭐'}
        return icons.get(self.bus_type, '🚌')


class Route(models.Model):
    source = models.ForeignKey(City, on_delete=models.CASCADE, related_name='departures')
    destination = models.ForeignKey(City, on_delete=models.CASCADE, related_name='arrivals')
    distance_km = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.source.name} → {self.destination.name}"


class Schedule(models.Model):
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name='schedules')
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='schedules')
    departure_time = models.DateTimeField()
    arrival_time = models.DateTimeField()
    fare = models.DecimalField(max_digits=10, decimal_places=2)
    available_seats = models.IntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['departure_time']

    def __str__(self):
        return f"{self.bus.name} | {self.route} | {self.departure_time.strftime('%d %b %Y %H:%M')}"

    def duration_display(self):
        delta = self.arrival_time - self.departure_time
        total_minutes = int(delta.total_seconds() / 60)
        h = total_minutes // 60
        m = total_minutes % 60
        return f"{h}h {m}m"

    def booked_seats_count(self):
        return self.seats.filter(status='booked').count()


class Seat(models.Model):
    SEAT_TYPE_CHOICES = [
        ('window', 'Window'),
        ('aisle', 'Aisle'),
        ('middle', 'Middle'),
    ]
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('booked', 'Booked'),
        ('blocked', 'Blocked'),
    ]
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, related_name='seats')
    seat_number = models.CharField(max_length=10)
    seat_type = models.CharField(max_length=20, choices=SEAT_TYPE_CHOICES, default='window')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')

    class Meta:
        unique_together = ('schedule', 'seat_number')
        ordering = ['seat_number']

    def __str__(self):
        return f"Seat {self.seat_number} [{self.status}] – {self.schedule}"


class Booking(models.Model):
    STATUS_CHOICES = [
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
    ]
    booking_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, related_name='bookings')
    seats = models.ManyToManyField(Seat, related_name='bookings')
    passenger_name = models.CharField(max_length=200)
    passenger_email = models.EmailField()
    passenger_phone = models.CharField(max_length=15)
    total_fare = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='confirmed')
    booked_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)

    class Meta:
        ordering = ['-booked_at']

    def __str__(self):
        return f"{self.booking_ref()} | {self.user.username}"

    def booking_ref(self):
        return f"BB{str(self.booking_id)[:8].upper()}"

    def seat_numbers_display(self):
        return ", ".join([s.seat_number for s in self.seats.all()])