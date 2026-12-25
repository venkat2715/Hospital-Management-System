# Hospital Management API
Django REST Framework. Uses SQLite locally, PostgreSQL when `DB_NAME` is set.

## Run
    python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver
In /admin/, set your superuser's role to admin and add doctor and receptionist users.
Get a token: POST username and password to /api/login/, then send `Authorization: Token <key>`.

## Design decisions
- A partial unique index stops double booking, even with concurrent requests.
- Role checks and per-doctor filtering happen on the server.
- Times are UTC.

## Learning demo only
Do not store real patient data.
