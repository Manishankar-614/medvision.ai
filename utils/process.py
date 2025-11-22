import json
import os
import re
from utils.child_dosage import calculate_child_dosage
from utils.ocr import extract_text 

# -----------------------------------------
# PATH CONFIGURATION
# -----------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_PATH_UTILS = os.path.join(BASE_DIR, "drug_db.json")
DB_PATH_ROOT = os.path.join(BASE_DIR, "..", "drug_db.json")

if os.path.exists(DB_PATH_UTILS):
    DB_PATH = DB_PATH_UTILS
elif os.path.exists(DB_PATH_ROOT):
    DB_PATH = DB_PATH_ROOT
else:
    print(f"CRITICAL ERROR: drug_db.json not found")
    DB_PATH = None

INTER_PATH_UTILS = os.path.join(BASE_DIR, "interactions.json")
INTER_PATH_ROOT = os.path.join(BASE_DIR, "..", "interactions.json")
INTER_PATH = INTER_PATH_UTILS if os.path.exists(INTER_PATH_UTILS) else INTER_PATH_ROOT

# -----------------------------------------
# LOAD DATABASES
# -----------------------------------------
drug_db = {}
interactions_db = {}

if DB_PATH:
    try:
        with open(DB_PATH, "r") as f:
            drug_db = json.load(f)
    except Exception as e:
        print(f"ERROR loading drug_db.json: {e}")

if os.path.exists(INTER_PATH):
    try:
        with open(INTER_PATH, "r") as f:
            interactions_db = json.load(f)
    except Exception as e:
        print(f"ERROR loading interactions.json: {e}")

brand_map = {
    "calpol": "paracetamol",
    "dolo": "paracetamol",
    "crocin": "paracetamol",
    "meftal": "mefenamic acid",
    "meftal-p": "mefenamic acid",
    "delcof": "dextromethorphan",
    "asthalin": "salbutamol",
    "levolin": "salbutamol",
    "levosalbutamol": "levosalbutamol"
}

def normalize_medicine_name(name):
    name = name.lower().strip()
    if name in drug_db: return name
    if name in brand_map: return brand_map[name]
    for generic in drug_db.keys():
        if name in generic or generic in name:
            return generic
    return None

def extract_medicines(text):
    words = re.findall(r"[A-Za-z0-9\-]+", text)
    found = []
    for w in words:
        normalized = normalize_medicine_name(w)
        if normalized and normalized not in found:
            found.append(normalized)
    return found

def get_drug_details(meds_list, weight=None, age=None):
    med_info_list = []
    dosages = {}
    if age and weight:
        dosages = calculate_child_dosage(meds_list, age, weight)

    for med in meds_list:
        info = drug_db.get(med, None)
        child_dose_info = dosages.get(med, None)
        med_data = {
            "name": med,
            "info": info if info else {
                "description": "No data available",
                "usage": "No data available",
                "side_effects": "No data available",
                "warnings": "No data available"
            },
            "child_dosage": child_dose_info
        }
        med_info_list.append(med_data)
    return med_info_list

def check_interactions(meds):
    found = []
    meds_set = set(meds)
    for pair, info in interactions_db.items():
        parts = pair.lower().split("-")
        if len(parts) != 2: continue
        drugA, drugB = parts
        if drugA in meds_set and drugB in meds_set:
            found.append({
                "pair": pair,
                "severity": info.get("severity", "unknown"),
                "description": info.get("message", "")
            })
    return found

# --- UPDATED CHATBOT LOGIC ---
def search_medicines_by_symptom(symptom):
    """
    Searches the database for medicines specifically intended for the symptom.
    - Prioritizes 'usage' field over description.
    - Returns limited results to avoid flooding.
    """
    symptom = symptom.lower().strip()
    matches = []

    # Iterate through database
    for med_name, data in drug_db.items():
        # STRICTER SEARCH: Only look in 'usage', ignore generic 'description'
        usage = data.get("usage", "").lower()
        
        # Check if symptom is explicitly mentioned in usage
        # We check for word boundaries roughly by looking for the string
        if symptom in usage:
            matches.append({
                "name": data.get("generic_name", med_name.capitalize()),
                "usage": data.get("usage", "N/A"),
                "warnings": data.get("warnings", "Consult a doctor."),
                "relevance": usage.find(symptom) # Lower index = higher relevance (mentioned earlier)
            })
    
    # Sort by relevance (mentioned earlier in the usage string is usually primary)
    matches.sort(key=lambda x: x["relevance"])

    # Return top 3 results only to be concise
    return matches[:3]