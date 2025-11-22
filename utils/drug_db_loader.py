# utils/drug_db_loader.py

import json

with open("utils/drug_db.json", "r") as f:
    _DRUG_DB = json.load(f)

_NORMALIZED = {name.lower().strip(): data for name, data in _DRUG_DB.items()}

def get_drug_info_normalized(name: str):
    return _NORMALIZED.get(name.lower().strip())
