# HealthGuard: Mobile Health App for Maternal and Child Care in Rural Areas

> **Care, closer to home.**  
> A mobile-first healthcare management platform engineered with Flask, SQLAlchemy, Leaflet (OpenStreetMap), and Chart.js, designed specifically to reduce informational barriers in rural maternal care and childhood immunization.

---

## 🌟 Project Overview

HealthGuard bridges the digital divide in rural healthcare delivery. Built using clean, understandable Python full-stack architecture, it provides:
1. **Maternal Care:** Pregnancy registration, Estimated Delivery Date (EDD) calculated as an estimate using Naegele's clinical rule (LMP + 280 days), standard 4 Antenatal Care (ANC) checkup tracking, and trimester-specific guidance.
2. **Child Healthcare & Universal Immunization Programme (UIP):** Verified Indian national immunization reference schedule (MoHFW) tracking from birth through 16 years, individualized due dates, and printable personal Mother-Child Protection (MCP) immunization cards.
3. **Nearest Healthcare Facility Locator:** Interactive **Leaflet & OpenStreetMap** GIS locator with HTML5 Geolocation API, distance calculation via the Haversine formula, and category filters (PHC, CHC, Hospital, Pharmacy, Emergency).
4. **Verified Indian Emergency Services:** One-touch direct dialing to national emergency dispatch networks (**112**, **108** Medical Ambulance, **102** Janani Shishu Suraksha Karyakram maternal ambulance, **181**, **1098**, **104**, **14416**) and personal family/ASHA contacts.
5. **Healthcare Dashboards & Reports:** Interactive Chart.js analytics tracking vaccination compliance and ANC visit completion, with authorized CSV exports.

---

## 🏗️ Architecture & Technology Stack

| Layer | Technologies Used |
|---|---|
| **Backend** | Python 3, Flask (Application Factory & Blueprints), Jinja2 |
| **Database & ORM** | SQLAlchemy, Flask-SQLAlchemy (Zero-config SQLite default with toggle to MySQL 8.0 via `.env`), PyMySQL |
| **Authentication** | Flask-Login with secure `werkzeug.security` password hashing and role-based permissions (`mother_guardian`, `health_worker`, `admin`) |
| **Migrations & DB Ops** | Flask-Migrate, Alembic |
| **GIS & Maps** | Leaflet.js, OpenStreetMap tiles, HTML5 Geolocation API, Haversine distance formula |
| **Analytics & Data** | Chart.js, Pandas |
| **Frontend Styling** | Bootstrap 5, Vanilla CSS3 following `BRAND_GUIDELINES.md` |
| **Testing** | Pytest |

---

## 🚀 Quickstart & Execution

### 1. Prerequisites
- Python 3.10+ (Tested on Python 3.14)
- (Optional) MySQL Server 8.0 (if connecting to MySQL instead of SQLite)

### 2. Environment Setup
Navigate to the project directory:
```bash
cd "c:\Users\Srujan Reddy\SRI PROJECT(G7&H2)"
```

Create and activate a virtual environment (recommended):
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
```

Install dependencies:
```bash
pip install -r requirements.txt
```

### 3. Environment & Database Configuration
Copy `.env.example` to `.env` if setting up a fresh environment:
```bash
copy .env.example .env
```

HealthGuard uses **SQLite (`database/healthguard.db`) by default** for instant, zero-configuration local execution.

To switch to **MySQL 8.0**, update `.env`:
```ini
DATABASE_TYPE=mysql
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=localhost
DB_PORT=3306
DB_NAME=healthguard_db
```

### 4. Initialize and Seed Healthcare Data
Initialize tables (optional, also runs automatically on app startup):
```bash
flask --app run init-db
```

Run the automated database seeding script:
```bash
python scripts/seed_data.py
```
This idempotently populates:
- 27 authoritative UIP vaccine reference entries (BCG, OPV, Pentavalent, Rotavirus, PCV, fIPV, MR, JE, DPT, Td, Vitamin A).
- Verified Primary Health Centres (PHC), Community Health Centres (CHC), and hospitals in Telangana.
- National Indian Emergency Numbers (`112`, `108`, `102`, `181`, `1098`, `104`, `14416`).
- Realistic demo accounts for evaluation.

### 5. Launch the Application
```bash
python run.py
```
Access the application in your browser:
**`http://localhost:5000`**

---

## 🔑 Demo Accounts for Evaluation

| Role | Username | Password | Notes |
|---|---|---|---|
| **Mother / Guardian** | `mother` | `password123` | Expectant mother (20 wks gestation) with child Aarav (9 mo) |
| **Health Worker (ANM)** | `worker` | `password123` | Auxiliary Nurse Midwife at Shamshabad PHC |
| **Administrator** | `admin` | `password123` | District Medical Officer with role management & audit logs |

---

## 🩺 Healthcare Safety Disclosures & Citations

1. **Informational Platform:** HealthGuard is an informational record-management tool, not an automated medical diagnostic system. All medical decisions must be confirmed with certified practitioners at a Primary Health Centre or hospital.
2. **EDD as an Estimate:** Pregnancy Estimated Delivery Dates are calculated using standard Naegele's rule (LMP + 280 days). Per clinical evidence, fewer than 5% of deliveries occur on the exact EDD; normal term deliveries occur between 37 and 42 weeks.
3. **Authoritative Immunization Guidelines:** Vaccine schedules are derived from the National Immunization Schedule under the **Universal Immunization Programme (UIP)**, Ministry of Health & Family Welfare (MoHFW), Government of India (Review 2024-2025).
4. **Emergency Services:** US-centric emergency numbers have been replaced with verified Indian toll-free services:
   - **112**: Unified National Emergency Number
   - **108**: Emergency Medical Ambulance Dispatch
   - **102**: Janani Shishu Suraksha Karyakram (JSSK) Free Maternal & Infant Transport
   - **181**: Women Helpline (24/7)
   - **1098**: Childline India
   - **104**: National Health Information & Medical Advice Helpline
   - **14416**: Tele-MANAS Mental Health Support

---

## 🧪 Automated Testing Suite

HealthGuard includes a Pytest suite covering all core modules:
```bash
python -m pytest -v
```
**Test Coverage Includes:**
- User authentication, password hashing, and role permissions (`tests/test_auth.py`).
- Naegele's rule EDD calculation and 4 standard ANC visit milestones (`tests/test_maternal.py`).
- Universal Immunization Programme (UIP) catalog verification, dynamic due-date computation, printable card rendering, and CSV export (`tests/test_vaccination.py`).
- Haversine great-circle distance algorithm, facilities JSON API, and Indian emergency hub (`tests/test_facilities.py`).

---

## 📁 Repository Structure

```text
HealthGuard/
├── app/
│   ├── __init__.py          # Flask app factory, extension setup, global context
│   ├── config.py            # SQLite / MySQL configuration, emergency contacts
│   ├── models/              # Relational SQLAlchemy models
│   │   ├── __init__.py
│   │   ├── user.py          # User, AuditLog
│   │   ├── maternal.py      # MotherProfile, Pregnancy, AntenatalCheckup
│   │   ├── child.py         # ChildProfile (with dynamic age calculation)
│   │   ├── vaccine.py       # VaccineReference, ChildVaccinationRecord
│   │   ├── appointment.py   # Appointment, Reminder
│   │   └── facility.py      # HealthcareFacility, EmergencyContact
│   ├── routes/              # Modular Flask Blueprints
│   │   ├── __init__.py
│   │   ├── auth.py          # Login, Register, Profile, Logout
│   │   ├── main.py          # Homepage, Services, How It Works, Disclaimer
│   │   ├── maternal.py      # Pregnancy tracking, EDD, 4 ANC checkups
│   │   ├── child.py         # Child profiles, growth records
│   │   ├── vaccination.py   # UIP timeline, status updates, card print, CSV export
│   │   ├── facilities.py    # Leaflet map, GPS facility locator, API
│   │   ├── emergency.py     # Indian emergency hub (112, 108, 102), contacts
│   │   ├── dashboard.py     # Chart.js healthcare analytics
│   │   └── admin.py         # User management, facility verification, audit logs
│   ├── services/            # Core business logic
│   │   ├── __init__.py
│   │   ├── edd_calculator.py     # Naegele's rule, ANC schedules, NHM tips
│   │   ├── vaccination_engine.py # UIP catalog, child schedules, status calculation
│   │   └── geo_service.py        # Haversine distance & facility filtering
│   ├── static/
│   │   ├── css/
│   │   │   ├── custom.css   # Brand Guidelines design system
│   │   │   └── print.css    # High-contrast print stylesheet for MCP card
│   │   └── js/
│   │       ├── map.js       # Leaflet & OpenStreetMap interactive locator
│   │       ├── vaccination.js # Timeline filter & age calculation
│   │       └── dashboard.js # Chart.js charts
│   └── templates/           # Jinja2 templates extending base.html
│       ├── base.html
│       ├── main/
│       ├── auth/
│       ├── maternal/
│       ├── child/
│       ├── vaccination/
│       ├── facilities/
│       ├── emergency/
│       ├── dashboard/
│       └── admin/
├── database/
│   └── healthguard.db       # Default local SQLite database
├── scripts/
│   ├── __init__.py
│   └── seed_data.py         # Database seeder with UIP schedule & Telangana facilities
├── tests/                   # Pytest test suite
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_maternal.py
│   ├── test_vaccination.py
│   └── test_facilities.py
├── docs/
│   ├── architecture.md          # System architecture overview
│   ├── project_documentation.md # Module reference & safety citations
│   └── prototypes/              # Original standalone HTML prototypes
├── .env                     # Local environment config (gitignored)
├── .env.example             # Environment configuration template
├── .gitignore               # Git ignore rules
├── AGENTS.md                # Development guidelines
├── BRAND_GUIDELINES.md      # UI & brand design standards
├── requirements.txt         # Project dependencies
└── run.py                   # Application entrypoint with CLI commands
```
