# HealthGuard Project Documentation

## 1. Purpose & Scope
**HealthGuard – Mobile Health App for Maternal and Child Care in Rural Areas** is an informational and healthcare record-management web application built to help rural families and frontline health workers (ANMs/ASHAs) organize maternal antenatal care, childhood immunizations, nearby facility discovery, and emergency helpline access.

> **Clinical Disclaimer:** HealthGuard is an informational record-management system, not a medical diagnostic tool. Pregnancy due dates are planning estimates, and clinical decisions must be confirmed with qualified healthcare professionals.

## 2. Core Functional Modules

| Module | Blueprint (`url_prefix`) | Key Capabilities |
|---|---|---|
| **Landing & Info** | `main` (`/`) | Public overview, services, how-it-works, and safety disclaimer |
| **Authentication** | `auth` (`/`) | Registration, login (username/email), logout, profile management, audit logging |
| **Maternal Care** | `maternal` (`/maternal`) | Pregnancy registration, Naegele's rule EDD estimation, 4 ANC checkup tracking, NHM tips |
| **Child Profiles** | `child` (`/child`) | Child registration/editing, RCH ID tracking, age calculation, immunization summary |
| **Vaccination** | `vaccination` (`/vaccination`) | 27-vaccine UIP schedule (birth to 16 years), dose status updates, printable MCP card, CSV export |
| **Facility Locator** | `facilities` (`/facilities`) | Leaflet + OpenStreetMap map, HTML5 geolocation, Haversine distance sorting, facility registration |
| **Emergency Hub** | `emergency` (`/emergency`) | Click-to-call Indian helplines (`112`, `108`, `102`, `181`, `1098`, `104`, `14416`) and personal contacts |
| **Analytics Dashboard** | `dashboard` (`/dashboard`) | Database-backed metrics and Chart.js API (`/dashboard/api/chart-data`) |
| **Administration** | `admin` (`/admin`) | Role management (`admin` only), facility verification toggles, audit log & vaccine catalog view |

## 3. Authoritative References
- **Immunization Schedule:** Universal Immunization Programme (UIP), Ministry of Health & Family Welfare (MoHFW), Government of India (Review 2024–2025).
- **Antenatal Schedule:** Standard 4 Antenatal Care (ANC) visits aligned with MoHFW / National Health Mission (NHM) and WHO rural maternal guidelines.
- **Emergency Numbers:** Verified Indian national toll-free numbers (`112`, `108`, `102`, `181`, `1098`, `104`, `14416`).

## 4. Reference Prototypes
The original standalone HTML design prototypes are preserved in `docs/prototypes/` for design traceability:
- `docs/prototypes/Mobile Health App for Maternal and Child Care in Rural Areas .html`
- `docs/prototypes/Vacination.html`
