# utils/child_dosage.py

"""
Child dosage calculator for medications.
Each drug has safe ranges based on mg/kg or simple rule.
"""

drug_dosage_rules = {
    "paracetamol": {
        "mg_per_kg": 15,
        "max_mg_per_day": 60,
        "notes": "Do not exceed 4 doses in 24 hours."
    },
    "ibuprofen": {
        "mg_per_kg": 10,
        "max_mg_per_day": 40,
        "notes": "Avoid if child has stomach issues or dehydration."
    },
    "mefenamic acid": {
        "mg_per_kg": 6,
        "max_mg_per_day": 24,
        "notes": "Use only for severe pain; avoid long-term use."
    },
    "salbutamol": {
        "fixed_dose": "2.5mg nebulization or 1 puff inhaler",
        "notes": "Use only when wheezing or breathing difficulty."
    }
}


def calculate_child_dosage(med_list, age, weight):
    """
    Calculate safe child dosage based on weight & age.
    Returns dict with recommended dosage per medicine.
    """
    weight = float(weight)
    age = float(age)

    results = {}

    for med in med_list:
        if med not in drug_dosage_rules:
            results[med] = {
                "dose": "Not available",
                "notes": "No pediatric dosage data."
            }
            continue

        rule = drug_dosage_rules[med]

        if "mg_per_kg" in rule:
            per_dose = rule["mg_per_kg"] * weight
            daily_max = rule["max_mg_per_day"] * weight

            results[med] = {
                "dose": f"{per_dose:.1f} mg per dose (up to {daily_max:.1f} mg/day)",
                "notes": rule["notes"]
            }

        else:  # fixed-dose medicines (like salbutamol inhaler)
            results[med] = {
                "dose": rule["fixed_dose"],
                "notes": rule["notes"]
            }

    return results
