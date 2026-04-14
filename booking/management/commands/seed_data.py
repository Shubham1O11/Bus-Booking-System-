from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from booking.models import City, Bus, Route, Schedule, Seat
from django.utils import timezone
from datetime import timedelta, datetime, time
from django.utils.timezone import make_aware
import random


class Command(BaseCommand):
    help = 'Seed the database with sample data (always from today)'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.WARNING('Seeding database...'))

        # ── Users ──────────────────────────────────────────────
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@busbook.com', 'admin123')
            self.stdout.write(self.style.SUCCESS('  Created: admin / admin123'))
        else:
            self.stdout.write('  admin already exists')

        if not User.objects.filter(username='testuser').exists():
            User.objects.create_user('testuser', 'test@busbook.com', 'test1234',
                                     first_name='Rahul', last_name='Sharma')
            self.stdout.write(self.style.SUCCESS('  Created: testuser / test1234'))

        # ── Cities ─────────────────────────────────────────────
        city_data = [
            ('Mumbai', 'Maharashtra'), ('Pune', 'Maharashtra'),
            ('Nashik', 'Maharashtra'), ('Nagpur', 'Maharashtra'),
            ('Aurangabad', 'Maharashtra'), ('Delhi', 'Delhi'),
            ('Jaipur', 'Rajasthan'), ('Agra', 'Uttar Pradesh'),
            ('Bangalore', 'Karnataka'), ('Chennai', 'Tamil Nadu'),
            ('Hyderabad', 'Telangana'), ('Ahmedabad', 'Gujarat'),
            ('Surat', 'Gujarat'), ('Kolkata', 'West Bengal'),
            ('Lucknow', 'Uttar Pradesh'), ('Chandigarh', 'Punjab'),
        ]
        cities = {}
        for name, state in city_data:
            obj, _ = City.objects.get_or_create(name=name, defaults={'state': state})
            cities[name] = obj
        self.stdout.write(f'  Cities: {len(cities)}')

        # ── Buses ──────────────────────────────────────────────
        bus_data = [
            ('Shivneri Express',   'MH12AB1234', 'volvo',     44, 'AC, WiFi, USB Charging, Recliner Seats'),
            ('Asiad Special',      'MH01CD5678', 'ac',         40, 'AC, Blanket, Water Bottle'),
            ('City Shuttle 1',     'MH12EF9012', 'city',       52, 'GPS Tracking'),
            ('City Shuttle 2',     'MH12EF9013', 'city',       52, 'GPS Tracking'),
            ('Rajdhani Traveller', 'DL01GH3456', 'interstate', 45, 'AC, Snacks, WiFi'),
            ('Night Rider AC',     'KA05IJ7890', 'ac',         36, 'AC, Sleeper Berths, Blanket'),
            ('Volvo Gold',         'MH14KL1122', 'volvo',      44, 'AC, Premium Seats, USB, WiFi'),
            ('Orange Travels',     'MH04MN3344', 'nonac',      50, 'Fan, Water Bottle'),
            ('Highway King',       'GJ01OP5566', 'semi',       40, 'Semi-Sleeper, AC, USB'),
            ('Express Connect',    'MH20QR7788', 'interstate', 45, 'AC, WiFi, Snacks'),
        ]
        buses = []
        for name, num, btype, seats, amenities in bus_data:
            obj, _ = Bus.objects.get_or_create(bus_number=num, defaults={
                'name': name, 'bus_type': btype, 'total_seats': seats, 'amenities': amenities
            })
            buses.append(obj)
        self.stdout.write(f'  Buses: {len(buses)}')

        # ── Routes ─────────────────────────────────────────────
        route_data = [
            ('Mumbai', 'Pune', 148),        ('Pune', 'Mumbai', 148),
            ('Mumbai', 'Nashik', 167),      ('Nashik', 'Mumbai', 167),
            ('Pune', 'Nagpur', 707),        ('Nagpur', 'Pune', 707),
            ('Delhi', 'Jaipur', 280),       ('Jaipur', 'Delhi', 280),
            ('Delhi', 'Agra', 233),         ('Agra', 'Delhi', 233),
            ('Bangalore', 'Chennai', 346),  ('Chennai', 'Bangalore', 346),
            ('Hyderabad', 'Bangalore', 570),('Bangalore', 'Hyderabad', 570),
            ('Mumbai', 'Ahmedabad', 524),   ('Ahmedabad', 'Mumbai', 524),
        ]
        routes = []
        for src, dst, dist in route_data:
            if src in cities and dst in cities:
                obj, _ = Route.objects.get_or_create(
                    source=cities[src], destination=cities[dst],
                    defaults={'distance_km': dist}
                )
                routes.append(obj)
        self.stdout.write(f'  Routes: {len(routes)}')

        # ── Delete stale old schedules, create fresh ones from TODAY ───────
        today = timezone.now().date()
        fare_base = {'city': 30, 'interstate': 350, 'ac': 500, 'nonac': 250, 'semi': 400, 'volvo': 650}
        sched_count = 0
        dep_hours = [6, 8, 10, 12, 14, 16, 18, 20, 22]

        for day_offset in range(0, 10):   # next 10 days including today
            target_date = today + timedelta(days=day_offset)
            for route in routes:
                for dep_hour in random.sample(dep_hours, 4):  # 4 buses per route per day
                    bus = random.choice(buses)
                    departure = make_aware(
                        datetime.combine(target_date, time(hour=dep_hour, minute=0))
                    )
                    dist = float(route.distance_km)
                    arrival = departure + timedelta(hours=dist / 65)
                    fare = round(fare_base.get(bus.bus_type, 300) + dist * 0.4, 2)

                    # Skip if already exists
                    if Schedule.objects.filter(bus=bus, route=route, departure_time=departure).exists():
                        continue

                    sched = Schedule.objects.create(
                        bus=bus, route=route,
                        departure_time=departure, arrival_time=arrival,
                        fare=fare, available_seats=bus.total_seats,
                        status='scheduled',
                    )

                    # Create seats — 4 columns: A(window) B(aisle) C(aisle) D(window)
                    col_map = {0: ('A', 'window'), 1: ('B', 'aisle'),
                               2: ('C', 'aisle'),  3: ('D', 'window')}
                    for i in range(bus.total_seats):
                        row = i // 4 + 1
                        col_letter, stype = col_map[i % 4]
                        Seat.objects.create(
                            schedule=sched,
                            seat_number=f"{row}{col_letter}",
                            seat_type=stype,
                        )
                    sched_count += 1

        self.stdout.write(f'  New schedules created: {sched_count}')
        self.stdout.write(self.style.SUCCESS('\nDatabase seeded successfully!'))
        self.stdout.write(f'  Schedules span: {today} to {today + timedelta(days=9)}')
        self.stdout.write('  Login → admin / admin123')
        self.stdout.write('  Login → testuser / test1234')