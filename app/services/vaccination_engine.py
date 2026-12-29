from datetime import date, timedelta
from typing import List, Dict, Any
from app.models import db
from app.models.vaccine import VaccineReference, ChildVaccinationRecord

# Authoritative National Immunization Schedule (NIS) for Infants, Children and Pregnant Women
# Source: Universal Immunization Programme (UIP), Ministry of Health & Family Welfare (MoHFW), Government of India
UIP_SOURCE_CITATION = "Universal Immunization Programme (UIP), Ministry of Health & Family Welfare (MoHFW), Govt. of India (Review 2024-2025)"

UIP_VACCINE_CATALOG: List[Dict[str, Any]] = [
    # At Birth
    {
        "code": "BCG",
        "name": "BCG (Bacillus Calmette-Guérin)",
        "disease_prevented": "Tuberculosis (severe childhood forms including TB meningitis)",
        "target_period": "Birth",
        "recommended_age_days": 0,
        "dose_label": "0.1 ml (0.05ml until 1 month)",
        "route": "Intradermal (Left upper arm)",
        "description": "Protects against severe forms of childhood tuberculosis. Given at birth or as early as possible till one year of age.",
        "clinical_notes": "A small papule develops after 2-3 weeks, turns into an ulcer, and heals leaving a permanent scar."
    },
    {
        "code": "OPV_0",
        "name": "OPV-0 (Oral Polio Vaccine Birth Dose)",
        "disease_prevented": "Poliomyelitis (Infantile Paralysis)",
        "target_period": "Birth",
        "recommended_age_days": 0,
        "dose_label": "2 drops",
        "route": "Oral",
        "description": "Birth dose given within the first 15 days of birth to provide early mucosal gut immunity against polioviruses.",
        "clinical_notes": "Administer 2 drops orally. If the infant spits it out, re-administer."
    },
    {
        "code": "HEPB_0",
        "name": "Hepatitis B (Birth Dose)",
        "disease_prevented": "Hepatitis B infection (Liver disease)",
        "target_period": "Birth",
        "recommended_age_days": 0,
        "dose_label": "0.5 ml",
        "route": "Intramuscular (Anterolateral mid-thigh)",
        "description": "Crucial birth dose to prevent perinatal mother-to-child transmission. Must be administered within 24 hours of birth.",
        "clinical_notes": "Effectiveness decreases sharply if delayed beyond 24 hours."
    },
    # 6 Weeks
    {
        "code": "OPV_1",
        "name": "OPV-1 (Oral Polio Vaccine Dose 1)",
        "disease_prevented": "Poliomyelitis",
        "target_period": "6 Weeks",
        "recommended_age_days": 42,
        "dose_label": "2 drops",
        "route": "Oral",
        "description": "First regular dose of bivalent OPV.",
        "clinical_notes": "Part of the primary immunization series."
    },
    {
        "code": "PENTA_1",
        "name": "Pentavalent-1",
        "disease_prevented": "Diphtheria, Pertussis (Whooping Cough), Tetanus, Hepatitis B, and Hib pneumonia/meningitis",
        "target_period": "6 Weeks",
        "recommended_age_days": 42,
        "dose_label": "0.5 ml",
        "route": "Intramuscular (Anterolateral mid-thigh, left)",
        "description": "Five-in-one combination vaccine protecting against 5 life-threatening illnesses in childhood.",
        "clinical_notes": "Mild fever or local tenderness may occur for 24-48 hours. Give paracetamol drops if recommended by ANM."
    },
    {
        "code": "ROTA_1",
        "name": "Rotavirus-1",
        "disease_prevented": "Severe Rotavirus Diarrhea and Dehydration",
        "target_period": "6 Weeks",
        "recommended_age_days": 42,
        "dose_label": "5 drops (or 2.5 ml as per formulation)",
        "route": "Oral",
        "description": "Protects infants from severe dehydrating diarrheal disease caused by rotavirus.",
        "clinical_notes": "Administered orally before any injections."
    },
    {
        "code": "FIPV_1",
        "name": "fIPV-1 (Fractional Inactivated Polio Vaccine Dose 1)",
        "disease_prevented": "Poliomyelitis",
        "target_period": "6 Weeks",
        "recommended_age_days": 42,
        "dose_label": "0.1 ml",
        "route": "Intradermal (Right upper arm)",
        "description": "Provides systemic humoral immunity against polioviruses.",
        "clinical_notes": "Administered as fractional dose (0.1 ml) intradermally."
    },
    {
        "code": "PCV_1",
        "name": "PCV-1 (Pneumococcal Conjugate Vaccine Dose 1)",
        "disease_prevented": "Pneumonia, Meningitis & Sepsis caused by Streptococcus pneumoniae",
        "target_period": "6 Weeks",
        "recommended_age_days": 42,
        "dose_label": "0.5 ml",
        "route": "Intramuscular (Anterolateral mid-thigh, right)",
        "description": "Significantly reduces severe pneumonia and invasive pneumococcal disease in rural children.",
        "clinical_notes": "Implemented universally under UIP across India."
    },
    # 10 Weeks
    {
        "code": "OPV_2",
        "name": "OPV-2 (Oral Polio Vaccine Dose 2)",
        "disease_prevented": "Poliomyelitis",
        "target_period": "10 Weeks",
        "recommended_age_days": 70,
        "dose_label": "2 drops",
        "route": "Oral",
        "description": "Second dose of bivalent OPV.",
        "clinical_notes": "Can be given till 5 years of age."
    },
    {
        "code": "PENTA_2",
        "name": "Pentavalent-2",
        "disease_prevented": "Diphtheria, Pertussis, Tetanus, Hepatitis B, Hib",
        "target_period": "10 Weeks",
        "recommended_age_days": 70,
        "dose_label": "0.5 ml",
        "route": "Intramuscular (Anterolateral mid-thigh, left)",
        "description": "Second dose of 5-in-1 vaccine.",
        "clinical_notes": "Administer at minimum 4 weeks interval from dose 1."
    },
    {
        "code": "ROTA_2",
        "name": "Rotavirus-2",
        "disease_prevented": "Rotavirus Diarrhea",
        "target_period": "10 Weeks",
        "recommended_age_days": 70,
        "dose_label": "5 drops",
        "route": "Oral",
        "description": "Second oral dose against rotaviral diarrhea.",
        "clinical_notes": "Administer orally."
    },
    # 14 Weeks
    {
        "code": "OPV_3",
        "name": "OPV-3 (Oral Polio Vaccine Dose 3)",
        "disease_prevented": "Poliomyelitis",
        "target_period": "14 Weeks",
        "recommended_age_days": 98,
        "dose_label": "2 drops",
        "route": "Oral",
        "description": "Third primary dose of bivalent OPV.",
        "clinical_notes": "Completes the primary infantile OPV series."
    },
    {
        "code": "PENTA_3",
        "name": "Pentavalent-3",
        "disease_prevented": "Diphtheria, Pertussis, Tetanus, Hepatitis B, Hib",
        "target_period": "14 Weeks",
        "recommended_age_days": 98,
        "dose_label": "0.5 ml",
        "route": "Intramuscular (Anterolateral mid-thigh, left)",
        "description": "Third dose of 5-in-1 vaccine completing infantile primary protection.",
        "clinical_notes": "Essential to complete the 3-dose series for long-term immunity."
    },
    {
        "code": "ROTA_3",
        "name": "Rotavirus-3",
        "disease_prevented": "Rotavirus Diarrhea",
        "target_period": "14 Weeks",
        "recommended_age_days": 98,
        "dose_label": "5 drops",
        "route": "Oral",
        "description": "Third oral dose of rotavirus vaccine.",
        "clinical_notes": "Completes primary rotavirus schedule."
    },
    {
        "code": "FIPV_2",
        "name": "fIPV-2 (Fractional Inactivated Polio Vaccine Dose 2)",
        "disease_prevented": "Poliomyelitis",
        "target_period": "14 Weeks",
        "recommended_age_days": 98,
        "dose_label": "0.1 ml",
        "route": "Intradermal (Right upper arm)",
        "description": "Second fractional dose of IPV.",
        "clinical_notes": "Enhances long-term mucosal and systemic protection."
    },
    {
        "code": "PCV_2",
        "name": "PCV-2 (Pneumococcal Conjugate Vaccine Dose 2)",
        "disease_prevented": "Pneumonia, Meningitis & Sepsis",
        "target_period": "14 Weeks",
        "recommended_age_days": 98,
        "dose_label": "0.5 ml",
        "route": "Intramuscular (Anterolateral mid-thigh, right)",
        "description": "Second dose of Pneumococcal vaccine.",
        "clinical_notes": "Followed by booster at 9-12 months."
    },
    # 9-12 Months
    {
        "code": "MR_1",
        "name": "MR-1 (Measles-Rubella Vaccine Dose 1)",
        "disease_prevented": "Measles and Congenital Rubella Syndrome",
        "target_period": "9-12 Months",
        "recommended_age_days": 270,
        "dose_label": "0.5 ml",
        "route": "Subcutaneous (Right upper arm)",
        "description": "Prevents complications of measles and rubella in children.",
        "clinical_notes": "Reconstituted vaccine must be used within 4 hours; keep on ice."
    },
    {
        "code": "PCV_BOOSTER",
        "name": "PCV Booster",
        "disease_prevented": "Pneumococcal Pneumonia and Meningitis",
        "target_period": "9-12 Months",
        "recommended_age_days": 270,
        "dose_label": "0.5 ml",
        "route": "Intramuscular (Anterolateral mid-thigh, right)",
        "description": "Booster dose to solidify pneumococcal protection.",
        "clinical_notes": "Given along with MR-1."
    },
    {
        "code": "JE_1",
        "name": "JE-1 (Japanese Encephalitis Dose 1)",
        "disease_prevented": "Japanese Encephalitis (Brain fever)",
        "target_period": "9-12 Months",
        "recommended_age_days": 270,
        "dose_label": "0.5 ml",
        "route": "Subcutaneous (Left upper arm)",
        "description": "Administered in designated endemic districts in India.",
        "clinical_notes": "Important in affected rural rice-farming and riverine regions."
    },
    {
        "code": "VITA_1",
        "name": "Vitamin A (1st Dose)",
        "disease_prevented": "Night Blindness, Xerophthalmia & Severe Infections",
        "target_period": "9-12 Months",
        "recommended_age_days": 270,
        "dose_label": "1 ml (1 Lakh International Units)",
        "route": "Oral",
        "description": "Administered along with MR-1 to prevent vitamin A deficiency and blindness.",
        "clinical_notes": "Given orally using measured 1ml spoon or syringe."
    },
    # 16-24 Months
    {
        "code": "MR_2",
        "name": "MR-2 (Measles-Rubella Vaccine Dose 2)",
        "disease_prevented": "Measles and Rubella",
        "target_period": "16-24 Months",
        "recommended_age_days": 485,
        "dose_label": "0.5 ml",
        "route": "Subcutaneous (Right upper arm)",
        "description": "Second dose to provide 95%+ protection against measles and rubella.",
        "clinical_notes": "Crucial for measles elimination."
    },
    {
        "code": "DPT_B1",
        "name": "DPT Booster-1",
        "disease_prevented": "Diphtheria, Pertussis, Tetanus",
        "target_period": "16-24 Months",
        "recommended_age_days": 485,
        "dose_label": "0.5 ml",
        "route": "Intramuscular (Anterolateral mid-thigh, left)",
        "description": "First booster dose of triple antigen.",
        "clinical_notes": "Boosts waning maternal and infantile immunity."
    },
    {
        "code": "OPV_BOOSTER",
        "name": "OPV Booster",
        "disease_prevented": "Poliomyelitis",
        "target_period": "16-24 Months",
        "recommended_age_days": 485,
        "dose_label": "2 drops",
        "route": "Oral",
        "description": "Booster oral polio dose.",
        "clinical_notes": "Given along with DPT Booster-1."
    },
    {
        "code": "JE_2",
        "name": "JE-2 (Japanese Encephalitis Dose 2)",
        "disease_prevented": "Japanese Encephalitis",
        "target_period": "16-24 Months",
        "recommended_age_days": 485,
        "dose_label": "0.5 ml",
        "route": "Subcutaneous (Left upper arm)",
        "description": "Second dose in designated endemic districts.",
        "clinical_notes": "Ensures lasting immunity against Japanese Encephalitis."
    },
    # 5-6 Years
    {
        "code": "DPT_B2",
        "name": "DPT Booster-2",
        "disease_prevented": "Diphtheria, Pertussis, Tetanus",
        "target_period": "5-6 Years",
        "recommended_age_days": 1825,
        "dose_label": "0.5 ml",
        "route": "Intramuscular (Upper arm / Deltoid)",
        "description": "Second booster dose before child enters primary school.",
        "clinical_notes": "Administer before age 7 years."
    },
    # 10 Years & 16 Years
    {
        "code": "TD_10",
        "name": "Td (Tetanus & adult Diphtheria - 10 Years)",
        "disease_prevented": "Tetanus and Diphtheria",
        "target_period": "10 Years",
        "recommended_age_days": 3650,
        "dose_label": "0.5 ml",
        "route": "Intramuscular (Deltoid)",
        "description": "School-age booster replacing plain Tetanus Toxoid (TT).",
        "clinical_notes": "Protects against re-emerging diphtheria outbreaks."
    },
    {
        "code": "TD_16",
        "name": "Td (Tetanus & adult Diphtheria - 16 Years)",
        "disease_prevented": "Tetanus and Diphtheria",
        "target_period": "16 Years",
        "recommended_age_days": 5840,
        "dose_label": "0.5 ml",
        "route": "Intramuscular (Deltoid)",
        "description": "Adolescent booster ensuring protection into young adulthood.",
        "clinical_notes": "Administered in schools or during adolescent health days."
    }
]

def seed_vaccine_reference_schedule():
    """Seed or update reference UIP vaccines in the database."""
    created_count = 0
    for vac_data in UIP_VACCINE_CATALOG:
        existing = VaccineReference.query.filter_by(code=vac_data["code"]).first()
        if not existing:
            ref = VaccineReference(
                code=vac_data["code"],
                name=vac_data["name"],
                disease_prevented=vac_data["disease_prevented"],
                target_period=vac_data["target_period"],
                recommended_age_days=vac_data["recommended_age_days"],
                dose_label=vac_data["dose_label"],
                route=vac_data["route"],
                description=vac_data["description"],
                clinical_notes=vac_data["clinical_notes"],
                source_authority=UIP_SOURCE_CITATION,
                is_active=True
            )
            db.session.add(ref)
            created_count += 1
        else:
            # Update fields if authority changed
            existing.name = vac_data["name"]
            existing.disease_prevented = vac_data["disease_prevented"]
            existing.target_period = vac_data["target_period"]
            existing.recommended_age_days = vac_data["recommended_age_days"]
            existing.dose_label = vac_data["dose_label"]
            existing.route = vac_data["route"]
            existing.description = vac_data["description"]
            existing.clinical_notes = vac_data["clinical_notes"]
            existing.source_authority = UIP_SOURCE_CITATION
    
    db.session.commit()
    return created_count

def generate_child_vaccination_schedule(child, commit: bool = True):
    """
    Generate individualized vaccination records for a registered child
    based on their birth date and the national UIP schedule.
    """
    vaccines = VaccineReference.query.filter_by(is_active=True).order_by(VaccineReference.recommended_age_days).all()
    today = date.today()

    new_records = []
    for vac in vaccines:
        # Check if record already exists
        existing = ChildVaccinationRecord.query.filter_by(
            child_id=child.id,
            vaccine_id=vac.id
        ).first()

        if not existing:
            due_date = child.date_of_birth + timedelta(days=vac.recommended_age_days)
            # Determine initial status
            days_diff = (today - due_date).days
            if days_diff < -14:
                status = "upcoming"
            elif -14 <= days_diff <= 30:
                status = "due"
            else:
                status = "overdue"

            record = ChildVaccinationRecord(
                child_id=child.id,
                vaccine_id=vac.id,
                due_date=due_date,
                status=status
            )
            db.session.add(record)
            new_records.append(record)

    if commit and new_records:
        db.session.commit()

    return new_records

def recalculate_child_vaccination_statuses(child_id: int):
    """Update all record statuses dynamically based on current date and administration."""
    records = ChildVaccinationRecord.query.filter_by(child_id=child_id).all()
    today = date.today()

    for record in records:
        if record.administered_date is not None:
            record.status = "completed"
        else:
            days_diff = (today - record.due_date).days
            if days_diff < -14:
                record.status = "upcoming"
            elif -14 <= days_diff <= 30:
                record.status = "due"
            else:
                record.status = "overdue"

    db.session.commit()

def get_child_immunization_stats(child_id: int) -> Dict[str, Any]:
    """Calculate immunization compliance summary for dashboard and cards."""
    records = ChildVaccinationRecord.query.filter_by(child_id=child_id).all()
    
    total = len(records)
    completed = sum(1 for r in records if r.status == "completed")
    due = sum(1 for r in records if r.status == "due")
    overdue = sum(1 for r in records if r.status == "overdue")
    upcoming = sum(1 for r in records if r.status == "upcoming")

    percentage = int((completed / total * 100)) if total > 0 else 0

    # Find next due vaccine
    next_due = None
    due_or_upcoming = [r for r in records if r.status in ("due", "overdue", "upcoming")]
    if due_or_upcoming:
        due_or_upcoming.sort(key=lambda r: r.due_date)
        next_due = due_or_upcoming[0]

    return {
        "total": total,
        "completed": completed,
        "due": due,
        "overdue": overdue,
        "upcoming": upcoming,
        "percentage": percentage,
        "next_vaccine": next_due
    }
