# Hospital Management System

A full-stack web app for managing patients, doctors, appointments and hospital services.

## Features
- Login with admin, doctor and receptionist roles
- Patient records with search, and doctor management
- Appointment booking and cancellation, with no double booking
- Consultations, billing, pharmacy, laboratory, emergency and bed management
- Staff list, notifications, dashboard and summary reports

## Tech stack
React, Vite, Django, Django REST Framework, SQLite (can be configured for PostgreSQL)

## Run locally
Backend:

    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Set your user's role to admin:

    python manage.py shell -c "from core.models import User; User.objects.filter(username='YOUR_USERNAME').update(role='admin')"

Frontend (in a second terminal):

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173/hospital-management-system/

## Note
A learning project. Do not use it with real patient data.