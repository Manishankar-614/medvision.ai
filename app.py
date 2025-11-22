import os
import sqlite3
import json
from flask import Flask, render_template, request, redirect, send_file, send_from_directory, jsonify
from werkzeug.utils import secure_filename
from datetime import datetime
from utils.ocr import extract_text
from utils.process import extract_medicines, get_drug_details, check_interactions, search_medicines_by_symptom
from xhtml2pdf import pisa

app = Flask(__name__)

# ---------------------------
# CONFIG (FIXED: ABSOLUTE PATHS)
# ---------------------------
# Get the exact directory where app.py is located
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Create the absolute path for the uploads folder
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DB_FILE = os.path.join(BASE_DIR, "history.db")

# ---------------------------
# DATABASE
# ---------------------------
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            image_path TEXT,
            extracted_text TEXT,
            medicines TEXT,
            interactions TEXT,
            age REAL,
            weight REAL,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

def save_to_history(image_path, text, meds, inters, age, weight):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # We want to store the path relative to the app root for the <img> tag
    # But image_path is now absolute (C:/Users/...), so we extract just the filename
    filename = os.path.basename(image_path)
    relative_path = f"uploads/{filename}"
    
    c.execute("""
        INSERT INTO history (image_path, extracted_text, medicines, interactions, age, weight, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (relative_path, text, json.dumps(meds), json.dumps(inters), age, weight, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()

def get_history():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM history ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def delete_history_item(item_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM history WHERE id=?", (item_id,))
    conn.commit()
    conn.close()

def clear_history():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM history")
    conn.commit()
    conn.close()

# ---------------------------
# ROUTES
# ---------------------------

@app.route("/")
def index():
    return render_template("index.html", active='home', title="Home - MedVision AI")

@app.route("/about")
def about():
    return render_template("about.html", active='about', title="About Us - MedVision AI")

@app.route("/history")
def history():
    items = get_history()
    return render_template("history.html", history=items, active='history', title="History - MedVision AI")

# --- UPDATED CONSULT DOCTOR ROUTE ---
@app.route("/consult")
def consult():
    # --- 1. Default Fallback Data (Shows if JSON fails) ---
    doctors = [
        {
            "id": 1,
            "name": "Dr. Demo (File Missing)",
            "specialty": "System Check",
            "qualification": "Please check doctors.json",
            "registration_no": "ERR-404",
            "experience": "0 Years",
            "languages": "English",
            "rating": "0.0",
            "fee": "₹0",
            "timings": "Always Open",
            "clinic_name": "Debug Mode",
            "clinic_address": "File not found in directory",
            "contact": "0000000000",
            "img": "https://img.freepik.com/free-vector/oops-404-error-with-broken-robot-concept-illustration_114360-5529.jpg"
        }
    ]

    # --- 2. Try to load from JSON ---
    # Get the directory where app.py is located
    base_path = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(base_path, "doctors.json")
    
    print(f"--------------------------------------------------")
    print(f"DEBUG: Looking for doctors.json at: {json_path}")

    if os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                file_data = json.load(f)
                if file_data:  # Only overwrite if file has data
                    doctors = file_data
                    print("DEBUG: Success! Loaded doctors from JSON.")
                else:
                    print("DEBUG: File found but it is empty.")
        except Exception as e:
            print(f"DEBUG: Error reading JSON file: {e}")
    else:
        print("DEBUG: doctors.json file NOT found.")
    print(f"--------------------------------------------------")

    return render_template("consult.html", doctors=doctors, active='consult', title="Consult Doctors - MedVision AI")

# --- CHAT ROUTE ---
@app.route("/chat")
def chat():
    return render_template("chat.html", active='chat', title="Chat Support - MedVision AI")

# --- CHAT API ENDPOINT ---
@app.route("/get_response", methods=["POST"])
def get_bot_response():
    user_input = request.json.get("message", "")
    
    if not user_input:
        return jsonify({"response": "Please enter a symptom."})

    # Search database
    matches = search_medicines_by_symptom(user_input)

    if not matches:
        return jsonify({"response": f"I couldn't find any specific medicines for '**{user_input}**' in my database. Please consult a doctor."})

    # Format the response
    response_text = f"Here are the top medicines typically used for **{user_input}**:<br><br>"
    for med in matches:
        response_text += f"💊 **{med['name']}**<br>Uses: _{med['usage']}_<br>⚠️ {med['warnings']}<br><br>"
    
    response_text += "<small><i>Note: This is AI-assisted information. Always verify with a professional.</i></small>"

    return jsonify({"response": response_text})

@app.route("/delete/<int:item_id>") 
def delete_item(item_id):
    delete_history_item(item_id)
    return redirect("/history")

@app.route("/clear_history")
def clear_all():
    clear_history()
    return redirect("/history")

# Route to serve images correctly from uploads folder
@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route("/process", methods=["POST"])
def process():
    # DEBUGGING: Print what the server received
    print("------------------------------------------------")
    print("Incoming Request Files:", request.files)
    print("Incoming Form Data:", request.form)
    print("------------------------------------------------")

    if "file" not in request.files:
        return "Error: No file field found. (Check your terminal logs)"

    file = request.files["file"]
    
    if file.filename == "":
        return "Error: No file selected. Please browse or drop a file."

    filename = secure_filename(file.filename)
    
    # USE ABSOLUTE PATH FOR SAVING
    save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(save_path)

    # Check if save worked
    if not os.path.exists(save_path):
        return f"Error: Failed to save file to {save_path}"

    # Pass Absolute path to OCR
    extracted = extract_text(save_path)
    
    age = request.form.get("age_years", type=float)
    weight = request.form.get("weight_kg", type=float)

    meds = extract_medicines(extracted)
    med_details = get_drug_details(meds, weight, age)
    interactions = check_interactions(meds)

    save_to_history(save_path, extracted, med_details, interactions, age, weight)

    return render_template(
        "result.html",
        image_path=f"uploads/{filename}", # Send relative path to template
        extracted_text=extracted,
        medicines=med_details,
        interactions=interactions,
        age=age,
        weight=weight,
        title="Analysis Result - MedVision AI"
    )

# ---------------------------
# PDF EXPORT
# ---------------------------
@app.route("/download_pdf", methods=["POST"])
def download_pdf():
    try:
        # Parse JSON strings from form
        meds_json = request.form.get("meds", "[]")
        ints_json = request.form.get("ints", "[]")
        text_data = request.form.get("text", "")

        meds_list = json.loads(meds_json)
        ints_list = json.loads(ints_json)
        
        # Limit interactions in PDF to top 10
        ints_list = ints_list[:10]

        rendered = render_template(
            "pdf_template.html",
            extracted_text=text_data,
            medicines=meds_list,
            interactions=ints_list,
        )

        pdf_path = os.path.join(app.config["UPLOAD_FOLDER"], "report.pdf")
        
        with open(pdf_path, "wb") as f:
            pisa.CreatePDF(rendered, dest=f)

        return send_file(pdf_path, as_attachment=True)
    
    except Exception as e:
        return f"PDF Generation Error: {str(e)}"

if __name__ == "__main__":
    app.run(debug=True)