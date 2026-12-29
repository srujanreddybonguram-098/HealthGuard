import sys
from pathlib import Path
from datetime import date, timedelta

# Ensure project root is on sys.path when executed directly (python scripts/seed_data.py)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from app.models import (
    db, User, MotherProfile, Pregnancy, AntenatalCheckup,
    ChildProfile, HealthcareFacility, EmergencyContact
)
from app.services.vaccination_engine import (
    seed_vaccine_reference_schedule,
    generate_child_vaccination_schedule,
    recalculate_child_vaccination_statuses
)
from app.services.edd_calculator import calculate_edd, get_standard_anc_schedule

def seed_database():
    app = create_app()
    with app.app_context():
        print("1. Creating database tables...")
        db.create_all()

        print("2. Seeding UIP reference vaccines...")
        vac_count = seed_vaccine_reference_schedule()
        print(f"   Vaccines catalog verified ({vac_count} records).")

        print("3. Seeding verified Indian healthcare facilities...")
        facilities_data = [
            {
                "name": "Shamshabad Primary Health Centre (PHC)",
                "facility_type": "phc",
                "address": "Main Road, Shamshabad Mandal, Ranga Reddy District",
                "district": "Ranga Reddy",
                "state": "Telangana",
                "pincode": "501218",
                "phone": "+91-40-2403-6108",
                "emergency_available": True,
                "maternal_care_available": True,
                "vaccination_available": True,
                "latitude": 17.2601,
                "longitude": 78.3972,
                "operating_hours": "24/7 Delivery Room; OPD 9:00 AM - 4:00 PM",
                "services_offered": "Maternal Delivery, Cold Chain UIP Vaccinations, Antenatal Clinic, Free Lab Tests",
                "is_verified": True
            },
            {
                "name": "Maheswaram Community Health Centre (CHC)",
                "facility_type": "chc",
                "address": "Near Bus Stand, Maheswaram Mandal",
                "district": "Ranga Reddy",
                "state": "Telangana",
                "pincode": "501359",
                "phone": "+91-40-2780-4100",
                "emergency_available": True,
                "maternal_care_available": True,
                "vaccination_available": True,
                "latitude": 17.1350,
                "longitude": 78.4320,
                "operating_hours": "24/7 Emergency & Inpatient Services",
                "services_offered": "Surgical Obstetric Care, Blood Storage Unit, Newborn Care Corner, 24/7 Ambulance",
                "is_verified": True
            },
            {
                "name": "Hyderabad District Area Hospital (Kondapur)",
                "facility_type": "hospital",
                "address": "Kondapur, Serilingampally Mandal, Hyderabad",
                "district": "Hyderabad",
                "state": "Telangana",
                "pincode": "500084",
                "phone": "+91-40-2311-2233",
                "emergency_available": True,
                "maternal_care_available": True,
                "vaccination_available": True,
                "latitude": 17.4647,
                "longitude": 78.3911,
                "operating_hours": "24/7 Emergency & Casualty",
                "services_offered": "Specialist Gynecologist, Pediatric ICU, Emergency Trauma Centre, Comprehensive Emergency Obstetric Care",
                "is_verified": True
            },
            {
                "name": "Telangana Urban Primary Health Centre (Basheerbagh)",
                "facility_type": "phc",
                "address": "Basheer Bagh, Hyderabad",
                "district": "Hyderabad",
                "state": "Telangana",
                "pincode": "500001",
                "phone": "+91-40-2323-4567",
                "emergency_available": False,
                "maternal_care_available": True,
                "vaccination_available": True,
                "latitude": 17.3995,
                "longitude": 78.4760,
                "operating_hours": "9:00 AM - 5:00 PM",
                "services_offered": "Urban Immunization Sessions, Antenatal Checkups, Free Iron-Folic Acid Distribution",
                "is_verified": True
            },
            {
                "name": "Jan Aushadhi Medical & Vaccine Pharmacy",
                "facility_type": "pharmacy",
                "address": "Shop 12, Market Yard, Shamshabad",
                "district": "Ranga Reddy",
                "state": "Telangana",
                "pincode": "501218",
                "phone": "+91-40-4567-8901",
                "emergency_available": False,
                "maternal_care_available": False,
                "vaccination_available": False,
                "latitude": 17.2550,
                "longitude": 78.4020,
                "operating_hours": "8:00 AM - 10:00 PM",
                "services_offered": "Generic Essential Medicines, Maternal Supplements, ORS Packets, Thermometers",
                "is_verified": True
            },
            {
                "name": "Rajendranagar Government Maternity Hospital",
                "facility_type": "hospital",
                "address": "Opposite Agricultural University, Rajendranagar",
                "district": "Ranga Reddy",
                "state": "Telangana",
                "pincode": "500030",
                "phone": "+91-40-2401-5555",
                "emergency_available": True,
                "maternal_care_available": True,
                "vaccination_available": True,
                "latitude": 17.3200,
                "longitude": 78.4100,
                "operating_hours": "24/7 Maternal Delivery & Emergency",
                "services_offered": "Institutional Delivery, Special Newborn Care Unit (SNCU), Post-Partum Sterilization, Immunization",
                "is_verified": True
            }
        ]

        for fac_dict in facilities_data:
            existing = HealthcareFacility.query.filter_by(name=fac_dict["name"]).first()
            if not existing:
                fac = HealthcareFacility(**fac_dict)
                db.session.add(fac)
        db.session.commit()
        print(f"   Seeded {len(facilities_data)} verified healthcare facilities.")

        print("4. Seeding national Indian emergency contacts...")
        emergency_contacts_data = [
            {"name": "National Emergency Number", "phone_number": "112", "relationship_or_type": "Unified All-in-One Emergency", "description": "Unified emergency response for police, fire, and medical aid anywhere in India.", "is_toll_free": True, "is_national": True},
            {"name": "Emergency Medical Response (Ambulance)", "phone_number": "108", "relationship_or_type": "Medical Dispatch", "description": "Toll-free 24/7 emergency ambulance with trained emergency medical technicians (EMTs).", "is_toll_free": True, "is_national": True},
            {"name": "Janani Shishu Suraksha Karyakram (JSSK)", "phone_number": "102", "relationship_or_type": "Maternal & Newborn Ambulance", "description": "Free transport for pregnant mothers for institutional delivery and sick infants up to 1 year.", "is_toll_free": True, "is_national": True},
            {"name": "Women in Distress Helpline", "phone_number": "181", "relationship_or_type": "Women Safety & Support", "description": "24/7 toll-free helpline providing immediate response to women facing distress or domestic emergencies.", "is_toll_free": True, "is_national": True},
            {"name": "Childline India", "phone_number": "1098", "relationship_or_type": "Child Protection", "description": "24-hour, toll-free emergency phone outreach service for children in need of care and protection.", "is_toll_free": True, "is_national": True},
            {"name": "National Health Helpline / Advice", "phone_number": "104", "relationship_or_type": "Medical & Health Advice", "description": "Health directory, preliminary medical advice, grievance redressal, and blood bank locator.", "is_toll_free": True, "is_national": True},
            {"name": "Tele-MANAS Mental Health", "phone_number": "14416", "relationship_or_type": "Psychological Aid", "description": "Govt. of India 24/7 tele-mental health support service in regional languages.", "is_toll_free": True, "is_national": True}
        ]

        for ec in emergency_contacts_data:
            existing = EmergencyContact.query.filter_by(phone_number=ec["phone_number"], is_national=True).first()
            if not existing:
                contact = EmergencyContact(**ec)
                db.session.add(contact)
        db.session.commit()
        print("   Seeded national emergency directory.")

        print("5. Seeding demo accounts for portfolio and evaluation...")
        # 1. Mother Account
        mother_user = User.query.filter_by(username="mother").first()
        if not mother_user:
            mother_user = User(
                username="mother",
                email="mother@healthguard.org",
                full_name="Lakshmi Devi",
                phone_number="+91-98765-43210",
                role="mother_guardian"
            )
            mother_user.set_password("password123")
            db.session.add(mother_user)
            db.session.flush()

            mother_prof = MotherProfile(
                user_id=mother_user.id,
                rch_id="RCH-TS-2025-00124",
                aadhar_last4="4521",
                date_of_birth=date(1998, 5, 14),
                blood_group="O+",
                village="Shamshabad Rural",
                district="Ranga Reddy",
                state="Telangana",
                emergency_contact_name="Ramesh (Spouse)",
                emergency_contact_phone="+91-98765-11111"
            )
            db.session.add(mother_prof)
            db.session.flush()

            # Create an active pregnancy (LMP 140 days ago ~ 20 weeks)
            lmp = date.today() - timedelta(days=140)
            edd_info = calculate_edd(lmp)
            pregnancy = Pregnancy(
                mother_id=mother_prof.id,
                last_menstrual_period=lmp,
                estimated_delivery_date=edd_info["estimated_delivery_date"],
                gravida=2,
                parity=1,
                status="active",
                delivery_facility="Shamshabad Primary Health Centre (PHC)",
                notes="Registration complete. Mother taking daily IFA tablets."
            )
            db.session.add(pregnancy)
            db.session.flush()

            # Seed 4 ANC checkups with ANC 1 & 2 completed
            standard_anc = get_standard_anc_schedule(lmp)
            for anc in standard_anc:
                completed_date = None
                weight = None
                bp_sys = None
                bp_dia = None
                hb = None
                tt = None
                ifa = 0
                if anc["checkup_number"] == 1:
                    completed_date = lmp + timedelta(days=65)
                    weight = 52.0
                    bp_sys = 118
                    bp_dia = 76
                    hb = 11.4
                    tt = "TT-1"
                    ifa = 100
                elif anc["checkup_number"] == 2:
                    completed_date = lmp + timedelta(days=135)
                    weight = 54.5
                    bp_sys = 120
                    bp_dia = 80
                    hb = 11.2
                    tt = "TT-2"
                    ifa = 100

                checkup = AntenatalCheckup(
                    pregnancy_id=pregnancy.id,
                    checkup_number=anc["checkup_number"],
                    scheduled_date=anc["due_date"],
                    completed_date=completed_date,
                    weight_kg=weight,
                    bp_systolic=bp_sys,
                    bp_diastolic=bp_dia,
                    hemoglobin_g_dl=hb,
                    tetanus_toxoid_dose=tt,
                    iron_folic_acid_tablets=ifa,
                    conducted_by="Sister Sunitha (ANM)" if completed_date else None,
                    facility_name="Shamshabad PHC" if completed_date else None,
                    notes=anc["title"] + " - " + anc["key_activities"]
                )
                db.session.add(checkup)

            # Create a 9-month-old child (DOB 275 days ago)
            dob_child = date.today() - timedelta(days=275)
            child = ChildProfile(
                guardian_user_id=mother_user.id,
                mother_id=mother_prof.id,
                full_name="Aarav Reddy",
                date_of_birth=dob_child,
                gender="male",
                birth_weight_kg=3.10,
                birth_place="Shamshabad PHC",
                blood_group="O+",
                rch_child_id="RCH-CHILD-88392",
                pediatrician_or_anm="Sister Sunitha (ANM)"
            )
            db.session.add(child)
            db.session.flush()

            # Generate and populate childhood vaccination records
            records = generate_child_vaccination_schedule(child, commit=False)
            
            # Mark Birth, 6wk, 10wk, 14wk doses as completed
            for r in records:
                if r.due_date <= date.today() - timedelta(days=60):
                    r.status = "completed"
                    r.administered_date = r.due_date
                    r.administered_by = "Sister Sunitha (ANM)"
                    r.facility_name = "Shamshabad PHC"
                    r.batch_number = f"UIP-BATCH-{r.vaccine.code[:4]}"

            db.session.commit()
            recalculate_child_vaccination_statuses(child.id)
            print("   Created demo mother account (mother / password123) with pregnancy and child records.")

        # 2. Health Worker Account
        worker_user = User.query.filter_by(username="worker").first()
        if not worker_user:
            worker_user = User(
                username="worker",
                email="worker@healthguard.org",
                full_name="Sister Sunitha",
                phone_number="+91-98765-55555",
                role="health_worker"
            )
            worker_user.set_password("password123")
            db.session.add(worker_user)
            db.session.commit()
            print("   Created demo health worker account (worker / password123).")

        # 3. Administrator Account
        admin_user = User.query.filter_by(username="admin").first()
        if not admin_user:
            admin_user = User(
                username="admin",
                email="admin@healthguard.org",
                full_name="Dr. K. Rao (District Medical Officer)",
                phone_number="+91-98765-99999",
                role="admin"
            )
            admin_user.set_password("password123")
            db.session.add(admin_user)
            db.session.commit()
            print("   Created demo admin account (admin / password123).")

        print("Database initialization and seeding completed successfully!")

if __name__ == "__main__":
    seed_database()
