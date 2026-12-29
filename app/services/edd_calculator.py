from datetime import date, timedelta
from typing import Dict, Any, List

def calculate_edd(lmp_date: date) -> Dict[str, Any]:
    """
    Calculate Estimated Delivery Date (EDD) using standard Naegele's rule:
    LMP + 280 days (40 weeks).
    
    IMPORTANT HEALTHCARE SAFETY NOTE:
    The EDD is strictly an estimate. Only about 4-5% of babies are born on
    their exact EDD, with normal term delivery occurring between 37 and 42 weeks.
    """
    edd = lmp_date + timedelta(days=280)
    today = date.today()
    days_pregnant = (today - lmp_date).days
    
    gestational_weeks = max(0, days_pregnant // 7)
    gestational_days = max(0, days_pregnant % 7)
    
    # Determine trimester
    if gestational_weeks < 13:
        trimester = "First Trimester (Weeks 1-12)"
        trimester_num = 1
    elif gestational_weeks < 27:
        trimester = "Second Trimester (Weeks 13-26)"
        trimester_num = 2
    else:
        trimester = "Third Trimester (Weeks 27-40+)"
        trimester_num = 3

    # Progress percentage towards 40 weeks (280 days)
    progress_pct = min(100, max(0, int((days_pregnant / 280.0) * 100)))

    return {
        "lmp_date": lmp_date,
        "estimated_delivery_date": edd,
        "days_pregnant": days_pregnant,
        "gestational_weeks": gestational_weeks,
        "gestational_days": gestational_days,
        "gestational_display": f"{gestational_weeks} weeks, {gestational_days} days",
        "trimester": trimester,
        "trimester_num": trimester_num,
        "progress_percentage": progress_pct,
        "disclaimer": "This estimated due date is calculated using standard clinical formulas and serves as a planning guide, not a definitive delivery date. Consult your ANM, ASHA, or doctor for clinical confirmation."
    }

def get_standard_anc_schedule(lmp_date: date) -> List[Dict[str, Any]]:
    """
    Generate standard 4 Antenatal Care (ANC) checkup schedule as recommended
    by MoHFW (Government of India) and WHO for rural maternal healthcare.
    """
    return [
        {
            "checkup_number": 1,
            "title": "ANC 1: Early Registration & 1st Checkup",
            "recommended_window": "Within first 12 weeks of pregnancy",
            "due_date": lmp_date + timedelta(days=70),  # ~10 weeks
            "key_activities": "Blood pressure, weight, hemoglobin test, urine test for sugar/albumin, blood grouping, first dose of Tetanus Toxoid (TT-1), starting Folic Acid tablets."
        },
        {
            "checkup_number": 2,
            "title": "ANC 2: Second Trimester Assessment",
            "recommended_window": "Between 14 and 26 weeks",
            "due_date": lmp_date + timedelta(days=140), # ~20 weeks
            "key_activities": "Blood pressure, weight gain check, fundal height, fetal heart sound, second dose of Tetanus Toxoid (TT-2/Booster), starting Iron Folic Acid (IFA) and Calcium tablets."
        },
        {
            "checkup_number": 3,
            "title": "ANC 3: Third Trimester Monitoring",
            "recommended_window": "Between 28 and 34 weeks",
            "due_date": lmp_date + timedelta(days=224), # ~32 weeks
            "key_activities": "Screening for pre-eclampsia (BP + urine protein), hemoglobin re-check for anemia, fetal growth, presentation and position, birth preparedness and institutional delivery planning."
        },
        {
            "checkup_number": 4,
            "title": "ANC 4: Term & Pre-Delivery Preparation",
            "recommended_window": "At 36 weeks until delivery",
            "due_date": lmp_date + timedelta(days=252), # ~36 weeks
            "key_activities": "Review of danger signs, finalization of birth plan at nearest 24/7 PHC/CHC/Hospital, 102/108 ambulance contact verification, identifying blood donor, newborn care kit preparation."
        }
    ]

def get_trimester_health_tips(trimester_num: int) -> List[Dict[str, str]]:
    """Verified maternal health education tips aligned with National Health Mission (NHM)."""
    if trimester_num == 1:
        return [
            {"topic": "Folic Acid Daily", "tip": "Take one tablet of Folic Acid daily as advised by your ASHA/ANM to prevent birth defects."},
            {"topic": "Early Registration", "tip": "Register your pregnancy at the local Anganwadi or PHC to receive your Mother-Child Protection (MCP) card."},
            {"topic": "Nutrition", "tip": "Eat freshly cooked meals with green leafy vegetables, lentils (dal), milk, and seasonal fruits."},
            {"topic": "Danger Signs", "tip": "Severe nausea, severe abdominal cramping, or vaginal bleeding requires immediate visit to a health centre."}
        ]
    elif trimester_num == 2:
        return [
            {"topic": "Iron & Folic Acid (IFA)", "tip": "Take one IFA tablet daily after food with water (not with tea or milk) for at least 180 days."},
            {"topic": "Rest & Posture", "tip": "Sleep on your left side to improve blood flow to the baby. Take at least 2 hours of rest in the afternoon."},
            {"topic": "Fetal Movement", "tip": "You will start feeling your baby's kicks around 18-20 weeks. Notice regular movement daily."},
            {"topic": "Tetanus Immunization", "tip": "Ensure TT-1 and TT-2 (or TT Booster) are administered on schedule at your Village Health and Nutrition Day (VHND)."}
        ]
    else:
        return [
            {"topic": "Institutional Delivery", "tip": "Plan for institutional delivery at an accredited PHC or Hospital to ensure skilled attendance and benefits under Janani Suraksha Yojana (JSY)."},
            {"topic": "Emergency Transport (102 / 108)", "tip": "Save 102 (Janani Shishu Suraksha Karyakram) and 108 in your phone for free emergency ambulance transport."},
            {"topic": "Emergency Bag", "tip": "Pack clean clothes for mother and newborn, MCP card, Aadhaar card, and phone charger in advance."},
            {"topic": "Danger Signs", "tip": "Headaches, blurred vision, sudden swelling of face/hands, bleeding, or leaking fluid means go immediately to the hospital."}
        ]
