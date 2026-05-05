import json
import os
import re
from difflib import get_close_matches
from utils.child_dosage import calculate_child_dosage
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

# PATHS
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "drug_db.json")
INTER_PATH = os.path.join(BASE_DIR, "interactions.json")

# LOAD DATA
with open(DB_PATH, "r") as f:
    drug_db = json.load(f)

with open(INTER_PATH, "r") as f:
    interactions_db = json.load(f)


# BRAND MAP
brand_map = {
    "calpol": "paracetamol",
    "dolo": "paracetamol",
    "crocin": "paracetamol",
    "meftal": "mefenamic acid",
    "asthalin": "salbutamol",
    "ors": "ors",

    #  NEW PSYCHIATRIC DRUGS
    "qutipin": "quetiapine",
    "ativan": "lorazepam",
    "rivotil": "clonazepam",
    "sizo": "risperidone",
    "serta": "sertraline",
    "sert": "sertraline"
}

#  ML MODEL
vectorizer = TfidfVectorizer()
model = LogisticRegression(max_iter=200)

def train_model():
    texts = []
    labels = []

    for med, data in drug_db.items():
        usage = data.get("usage", "")
        if usage:
            texts.append(usage.lower())
            labels.append(med)

    if texts:
        X = vectorizer.fit_transform(texts)
        model.fit(X, labels)

train_model()

def predict_medicine_ml(symptom):
    try:
        X = vectorizer.transform([symptom.lower()])
        return model.predict(X)
    except:
        return []

#  SMART MEDICINE EXTRACTION
def extract_medicines(text):
    text = text.lower()
    words = re.findall(r"[a-zA-Z0-9]+", text)

    found = set()
    all_meds = list(drug_db.keys()) + list(brand_map.keys())

    for word in words:

        # exact match
        if word in drug_db:
            found.add(word)
            continue

        if word in brand_map:
            found.add(brand_map[word])
            continue

        # fuzzy match
        matches = get_close_matches(word, all_meds, n=1, cutoff=0.7)

        if matches:
            match = matches[0]
            if match in brand_map:
                found.add(brand_map[match])
            else:
                found.add(match)

    return list(found)

# DRUG DETAILS (FIXED FOR HTML)
def get_drug_details(meds_list, weight=None, age=None):
    med_info_list = []
    dosages = {}

    if age and weight:
        dosages = calculate_child_dosage(meds_list, age, weight)

    for med in meds_list:
        info = drug_db.get(med, {})

        med_info_list.append({
            "name": med,
            "info": {
                "description": info.get("description", "No data available"),
                "usage": info.get("usage", "No data available"),
                "side_effects": info.get("side_effects", "No data available"),
                "warnings": info.get("warnings", "No data available")
            },
            "dose": dosages.get(med, {}).get("dose", "N/A")
        })

    return med_info_list

# INTERACTIONS 

def check_interactions(meds):
    found = []
    meds_set = set(meds)

    for pair, info in interactions_db.items():
        a, b = pair.lower().split("-")

        if a in meds_set and b in meds_set:
            found.append({
                "meds": pair,
                "severity": info.get("severity", "unknown"),
                "message": info.get("message", "")
            })

    return found

# SEARCH (CHATBOT)

def search_medicines_by_symptom(symptom):
    results = []

    preds = predict_medicine_ml(symptom)

    for med in preds:
        data = drug_db.get(med, {})
        results.append({
            "name": data.get("generic_name", med),
            "usage": data.get("usage", ""),
            "warnings": data.get("warnings", ""),
            "source": "AI"
        })

    for med, data in drug_db.items():
        if symptom.lower() in data.get("usage", "").lower():
            results.append({
                "name": data.get("generic_name", med),
                "usage": data.get("usage", ""),
                "warnings": data.get("warnings", ""),
                "source": "DB"
            })

    return results[:3]