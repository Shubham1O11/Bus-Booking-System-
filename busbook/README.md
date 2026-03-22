# 🚌 BusBook — Full-Stack Bus Booking System

A professional, full-stack bus booking web application built with:

- **Backend:** Django 4.2 (Python)
- **Database:** SQLite (built-in, zero config)
- **Frontend:** HTML5 + CSS3 + Vanilla JS
- **Real-time seats:** Polling API (refreshes every 5 seconds)

---

## ✨ Features

| Feature | Details |
|---|---|
| 🔍 **Bus Search** | Search city & interstate routes by origin, destination & date |
| 💺 **Seat Selection** | Interactive seat map with live status updates every 5s |
| ⚡ **Real-Time Updates** | When any user books a seat, all others see it turn red within 5 seconds |
| 🎫 **Booking** | Full booking flow with passenger details & confirmation ticket |
| 📋 **My Bookings** | View booking history with booking reference |
| ❌ **Cancellation** | Cancel bookings — seats freed instantly & visible to others |
| 👤 **Auth** | User registration, login, logout |
| 🛡️ **Admin Dashboard** | Stats, recent bookings, schedules, revenue overview |
| 🗃️ **Django Admin** | Full CRUD on all models via /admin/ |

---

## 🚀 Setup & Run (5 minutes)

### 1. Prerequisites
- Python 3.9+
- pip

### 2. Install Django
```bash
pip install django
```

### 3. Run Migrations
```bash
cd busbook
python manage.py migrate
```

### 4. Seed Sample Data
```bash
python manage.py seed_data
```
This creates:
- 16 Indian cities
- 10 buses (Volvo, AC, Non-AC, City, Interstate, Semi-Sleeper)
- 16 routes
- ~400 schedules over next 7 days
- Full seat layouts per schedule
- Two demo users

**Demo Credentials:**
| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| User | `testuser` | `test1234` |

### 5. Start Server
```bash
python manage.py runserver
```

### 6. Open Browser
```
http://127.0.0.1:8000/
```

---

## 📁 Project Structure

```
busbook/
├── manage.py
├── requirements.txt
├── db.sqlite3              ← auto-created after migrate
│
├── busbook/                ← Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── booking/                ← Main app
│   ├── models.py           ← City, Bus, Route, Schedule, Seat, Booking
│   ├── views.py            ← All views + /api/seats/<id>/status/ polling API
│   ├── urls.py
│   ├── forms.py
│   ├── admin.py
│   ├── migrations/
│   └── management/commands/seed_data.py
│
├── templates/
│   ├── base.html
│   └── booking/
│       ├── home.html
│       ├── search.html
│       ├── seats.html          ← Live seat map with 5s polling
│       ├── confirm.html
│       ├── booking_detail.html
│       ├── my_bookings.html
│       ├── login.html
│       ├── register.html
│       ├── admin_dashboard.html
│       ├── admin_bookings.html
│       └── admin_schedules.html
│
└── static/
    ├── css/main.css        ← Full dark-theme professional UI
    └── js/main.js          ← Seat map logic + polling
```

---

## 🗄️ Database Schema (SQLite)

```
City          → id, name, state, is_active
Bus           → id, name, bus_number, bus_type, total_seats, amenities, operator_name
Route         → id, source_id (City), destination_id (City), distance_km
Schedule      → id, bus_id, route_id, departure_time, arrival_time, fare, available_seats, status
Seat          → id, schedule_id, seat_number, seat_type, status (available/booked/blocked)
Booking       → id, booking_id (UUID), user_id, schedule_id, seats (M2M), passenger_*, total_fare, status
```

---

## ⚡ Real-Time Seat Update Flow

```
User A opens seat map
      ↓
JS polls /api/seats/<schedule_id>/status/ every 5s
      ↓
User B books seat 3A
      ↓
Within 5 seconds, User A sees seat 3A flash red
      ↓
Toast notification: "Seat 3A was just booked by another user!"
```

The API endpoint returns JSON:
```json
{
  "schedule_id": 42,
  "available": 38,
  "seats": [
    {"id": 1, "seat_number": "1A", "seat_type": "window", "status": "available"},
    {"id": 2, "seat_number": "1B", "seat_type": "aisle",  "status": "booked"},
    ...
  ],
  "timestamp": "2025-03-19T10:30:00+05:30"
}
```

---

## 🛡️ Admin Panel

Go to `http://127.0.0.1:8000/dashboard/` (must be staff user)

Or Django's built-in admin at `http://127.0.0.1:8000/admin/`

---

## 🎨 UI Theme

- Dark theme with orange accent (`#FF5722`)
- Fonts: Syne (headings) + DM Sans (body)
- Fully responsive (mobile, tablet, desktop)
- CSS variables for easy theming

---

## 📝 Notes

- No payment gateway (by design — just book and go)
- To upgrade to PostgreSQL, change `DATABASES` in `settings.py`
- To use Redis WebSockets instead of polling, integrate `django-channels`
