import os
import sqlite3
import json
from flask import Flask, render_template, request, redirect, send_file, send_from_directory, jsonify
from werkzeug.utils import secure_filename
from datetime import datetime

# 🔥 IMPORT UPDATED PROCESS (ML INCLUDED)
from utils.process import (
    extract_medicines,
    get_drug_details,
    check_interactions,
    search_medicines_by_symptom
)

from utils.ocr import extract_text
from xhtml2pdf import pisa

app = Flask(__name__)

# ---------------------------
# CONFIG
# ---------------------------
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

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

    filename = os.path.basename(image_path)
    relative_path = f"uploads/{filename}"

    c.execute("""
        INSERT INTO history (image_path, extracted_text, medicines, interactions, age, weight, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        relative_path,
        text,
        json.dumps(meds),
        json.dumps(inters),
        age,
        weight,
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))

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


# ---------------------------
# CONSULT DOCTOR
# ---------------------------
@app.route("/consult")
def consult():
    doctors = [{
        "id": 1,
        "name": "Dr. Demo",
        "specialty": "System Check",
        "qualification": "Check doctors.json",
        "registration_no": "ERR-404",
        "experience": "0 Years",
        "languages": "English",
        "rating": "0.0",
        "fee": "₹0",
        "timings": "Always Open",
        "clinic_name": "Debug Mode",
        "clinic_address": "File missing",
        "contact": "0000000000",
        "img": "https://img.freepik.com/free-vector/oops-404-error.jpg"
    }]

    json_path = os.path.join(BASE_DIR, "doctors.json")

    if os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if data:
                    doctors = data
        except Exception as e:
            print("Doctor JSON Error:", e)

    return render_template("consult.html", doctors=doctors, active='consult')


# ---------------------------
# CHAT PAGE
# ---------------------------
@app.route("/chat")
def chat():
    return render_template("chat.html", active='chat')


# ---------------------------
# 🔥 CHATBOT API (ML + DB)
# ---------------------------
@app.route("/get_response", methods=["POST"])
def get_bot_response():
    user_input = request.json.get("message", "")

    if not user_input:
        return jsonify({"response": "Please enter a symptom."})

    matches = search_medicines_by_symptom(user_input)

    if not matches:
        return jsonify({
            "response": f"No medicines found for **{user_input}**. Please consult a doctor."
        })

    response_text = f"🧠 AI Suggestions for **{user_input}**:<br><br>"

    for med in matches:
        response_text += f"""
        💊 <b>{med['name']}</b> ({med.get('source','AI')})<br>
        Uses: {med['usage']}<br>
        ⚠️ {med['warnings']}<br><br>
        """

    response_text += "<small>⚠️ AI suggestion only. Always consult a doctor.</small>"

    return jsonify({"response": response_text})


# ---------------------------
# DELETE / CLEAR
# ---------------------------
@app.route("/delete/<int:item_id>")
def delete_item(item_id):
    delete_history_item(item_id)
    return redirect("/history")


@app.route("/clear_history")
def clear_all():
    clear_history()
    return redirect("/history")


# ---------------------------
# FILE SERVING
# ---------------------------
@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


# ---------------------------
# PROCESS PRESCRIPTION
# ---------------------------
@app.route("/process", methods=["POST"])
def process():
    if "file" not in request.files:
        return "No file uploaded"

    file = request.files["file"]

    if file.filename == "":
        return "No file selected"

    filename = secure_filename(file.filename)
    save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(save_path)

    extracted = extract_text(save_path)

    age = request.form.get("age_years", type=float)
    weight = request.form.get("weight_kg", type=float)

    meds = extract_medicines(extracted)
    med_details = get_drug_details(meds, weight, age)
    interactions = check_interactions(meds)

    save_to_history(save_path, extracted, med_details, interactions, age, weight)

    return render_template(
        "result.html",
        image_path=f"uploads/{filename}",
        extracted_text=extracted,
        medicines=med_details,
        interactions=interactions,
        age=age,
        weight=weight
    )


# ---------------------------
# PDF EXPORT
# ---------------------------
@app.route("/download_pdf", methods=["POST"])
def download_pdf():
    try:
        meds = json.loads(request.form.get("meds", "[]"))
        ints = json.loads(request.form.get("ints", "[]"))
        text = request.form.get("text", "")

        rendered = render_template(
            "pdf_template.html",
            extracted_text=text,
            medicines=meds,
            interactions=ints[:10]
        )

        pdf_path = os.path.join(app.config["UPLOAD_FOLDER"], "report.pdf")

        with open(pdf_path, "wb") as f:
            pisa.CreatePDF(rendered, dest=f)

        return send_file(pdf_path, as_attachment=True)

    except Exception as e:
        return f"PDF Error: {str(e)}"


# ---------------------------
# RUN
# ---------------------------
if __name__ == "__main__":
    app.run(debug=True)