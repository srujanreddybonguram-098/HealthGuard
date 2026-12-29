# HealthGuard System Architecture

## 1. Architectural Overview
HealthGuard uses a modular **Flask Application Factory** pattern (`app.create_app`) organized into separated layers:

- **Configuration (`app/config.py`)**: Loads environment variables from `.env` via `python-dotenv`, resolves either SQLite (`database/healthguard.db`) or MySQL (`mysql+pymysql://...`), and centralizes verified Indian emergency helpline metadata and UIP immunization authority citations.
- **Data Access Layer (`app/models/`)**: Relational SQLAlchemy models with foreign keys and cascading relationships:
  - `user.py`: `User` (roles: `mother_guardian`, `health_worker`, `admin`; Werkzeug password hashing; Flask-Login loader) and `AuditLog`.
  - `maternal.py`: `MotherProfile`, `Pregnancy`, `AntenatalCheckup`.
  - `child.py`: `ChildProfile` (with dynamic age calculation).
  - `vaccine.py`: `VaccineReference` (UIP reference catalog) and `ChildVaccinationRecord`.
  - `appointment.py`: `Appointment` and `Reminder`.
  - `facility.py`: `HealthcareFacility` and `EmergencyContact`.
- **Business Logic Layer (`app/services/`)**:
  - `edd_calculator.py`: Naegele's rule (`LMP + 280 days`) EDD estimation, gestational progress, 4-visit ANC milestone generation, and trimester health tips aligned with the National Health Mission (NHM).
  - `vaccination_engine.py`: Seeds the 27-entry Universal Immunization Programme (UIP, MoHFW 2024–2025 review) catalog, generates DOB-based individualized child schedules, recalculates statuses (`completed`, `due`, `overdue`, `upcoming`), and aggregates immunization statistics.
  - `geo_service.py`: Great-circle Haversine distance calculation and verified facility filtering by type, search query, and radius.
- **Presentation & Routing Layer (`app/routes/`, `app/templates/`, `app/static/`)**:
  - Nine Flask Blueprints (`main`, `auth`, `maternal`, `child`, `vaccination`, `facilities`, `emergency`, `dashboard`, `admin`) mapped to Jinja2 templates inheriting from `app/templates/base.html`.
  - Client-side interactivity via Bootstrap 5, Leaflet + OpenStreetMap (`app/static/js/map.js`), Chart.js (`app/static/js/dashboard.js`), and timeline filters (`app/static/js/vaccination.js`), styled by `app/static/css/custom.css` and `app/static/css/print.css`.

## 2. Database & Migration Storage
- Default SQLite database resides in `database/healthguard.db`.
- `Flask-Migrate` (`Alembic`) is initialized in `app/__init__.py` with its migration directory configured at `database/migrations/`.
- Initial seeding is handled idempotently by `scripts/seed_data.py` (`seed_database()`).

## 3. Security & Authorization Boundaries
- Authentication is enforced with `Flask-Login` (`login_manager.login_view = "auth.login"`).
- Passwords are stored exclusively as salted hashes (`werkzeug.security.generate_password_hash`).
- Sensitive maternal, child, and vaccination records check resource ownership (`guardian_user_id` / `mother.user_id`) or authorized clinical roles (`health_worker`, `admin`), returning HTTP `403` on unauthorized access.
- Critical user, clinical, and facility actions are recorded in `audit_logs`.
