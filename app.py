from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_socketio import SocketIO
import csv
import os
import pandas as pd
from datetime import datetime

CSV_PATH = "final_v61.csv"  # existing CSV

app = Flask(__name__)
socketio = SocketIO(app, async_mode="eventlet")


FIELDS = [
    {"name": "student + number", "label": "Student name ", "type": "text"},
    {"name": "Q1", "label": "Appearance", "type": "radio", "options": ["Neat", "Neglected", "Disorganized"]},
    {"name": "Q2", "label": "Weight", "type": "radio", "options": ["Average", "Underweight", "Overweight"]},
    {"name": "Q3", "label": "Eye contact", "type": "radio", "options": ["Normal", "Avoidant", "Intense"]},
    {"name": "Q4", "label": "Movements", "type": "radio", "options": ["Normal", "Hyperactive", "Slowed"]},
    {"name": "Q5", "label": "Speech", "type": "radio", "options": ["Clear", "Confused", "Fast", "Disorganized"]},

    # Thought-content multiple (checkbox columns)
    {"name": "Q6_1", "label": "Thoughts: Anxiety", "type": "checkbox", "value": "Anxiety"},
    {"name": "Q6_2", "label": "Thoughts: Personal matters", "type": "checkbox", "value": "Personal matters"},
    {"name": "Q6_3", "label": "Thoughts: Logical thoughts", "type": "checkbox", "value": "Logical thoughts"},
    {"name": "Q6_4", "label": "Thoughts: Warm feelings", "type": "checkbox", "value": "Warm feelings"},

    {"name": "Q7", "label": "Unusual beliefs", "type": "radio", "options": ["Feelings of persecution", "Grandiosity", "Guilt", "Referential thoughts"]},
    {"name": "Q8", "label": "Repetitive intrusive thoughts", "type": "radio", "options": ["Obsessive thoughts", "Desire for control", "Other"]},
    {"name": "Q8_other", "label": "If Other (describe)", "type": "text"},

    {"name": "Q9", "label": "Thoughts of death / self-harm", "type": "radio", "options": ["Present", "Absent"]},
    {"name": "Q10", "label": "Aggressive thoughts towards others", "type": "radio", "options": ["Present", "Absent"]},

    {"name": "Q11", "label": "Thought organization (normal)", "type": "radio", "options": ["Excessively detailed (Circumstantial)", "Disorganized", "Confused", "Accelerated"]},
    {"name": "Q12", "label": "Thought organization (abnormal)", "type": "radio", "options": ["Overly concrete thinking", "Incoherent thinking", "Flight of ideas"]},

    {"name": "Q13", "label": "Mood", "type": "radio", "options": ["Euphoric", "Depressed", "Anxious", "Irritable", "Empty", "Unstable"]},
    {"name": "Q14", "label": "Affect", "type": "radio", "options": ["Appropriate", "Restricted", "Blunted", "Inappropriate", "Labile"]},
    {"name": "Q15", "label": "Social behavior", "type": "radio", "options": ["Cooperative", "Resistant", "Hyperactive", "Indifferent", "Self-harming behavior"]},

    # Anger checkboxes (multiple)
    {"name": "Q16_1", "label": "Anger: Aggressive", "type": "checkbox", "value": "Aggressive"},
    {"name": "Q16_2", "label": "Anger: Irritable", "type": "checkbox", "value": "Irritable"},
    {"name": "Q16_3", "label": "Anger: Violent", "type": "checkbox", "value": "Violent"},
    {"name": "Q16_4", "label": "Anger: Legal threats", "type": "checkbox", "value": "Legal threats"},

    {"name": "Q17", "label": "Unusual behaviors", "type": "radio", "options": ["Strange behavior", "Repetitive or stereotypical movements", "Social withdrawal"]},
    {"name": "Q18", "label": "Orientation", "type": "radio", "options": ["Oriented", "Disoriented"]},
    {"name": "Q19", "label": "Memory", "type": "radio", "options": ["Normal", "Impaired"]},
    {"name": "Q20", "label": "Attention / Concentration", "type": "radio", "options": ["Normal", "Difficulty"]},
    {"name": "Q21", "label": "Capacity for understanding", "type": "radio", "options": ["Good", "Limited"]},
    {"name": "Q22", "label": "Judgment & Insight", "type": "radio", "options": ["Good awareness", "Poor awareness"]},
    {"name": "Q23", "label": "Do you believe you need professional help?", "type": "radio", "options": ["Yes", "No"]},
]

def ensure_csv_exists():
    if not os.path.exists(CSV_PATH):
        header = [f["name"] for f in FIELDS]
        with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(header)

def read_header():
    # Use FIELDS to determine header order to ensure match
    return [f["name"] for f in FIELDS]

def read_all_rows():
    # If pandas can't parse because file missing, return empty
    if not os.path.exists(CSV_PATH):
        return []
    df = pd.read_csv(CSV_PATH, dtype=str).fillna("")
    return df.to_dict(orient="records")

@app.route("/")
def form():
    ensure_csv_exists()
    return render_template("form.html", fields=FIELDS)

@app.route("/submit", methods=["POST"])
def submit():
    header = read_header()
    new_row = {}

    # For checkboxes we expect form to send value when checked; otherwise absent.
    for field in FIELDS:
        name = field["name"]
        if field["type"] == "checkbox":
            # If checked, request.form.get will be the checkbox value
            new_row[name] = request.form.get(name, "")
        elif name.endswith("_other"):
            # custom text field for "Other"
            new_row[name] = request.form.get(name, "")
        else:
            new_row[name] = request.form.get(name, "").strip()

    # Auto-fill student name if missing
    if not new_row.get("student + number"):
        new_row["student + number"] = f"Student {datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

    # Append to CSV (preserving header order)
    write_header = header
    # If file doesn't exist, write header first
    file_exists = os.path.exists(CSV_PATH)
    with open(CSV_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=write_header)
        if not file_exists:
            writer.writeheader()
        writer.writerow(new_row)

    # Emit real-time event with the new row
    socketio.emit("new_submission", new_row)

    return redirect(url_for("form"))

@app.route("/dashboard")
def dashboard():
    ensure_csv_exists()
    rows = read_all_rows()
    header = read_header()
    return render_template("dashboard.html", columns=header, rows=rows)

@app.route("/api/submissions")
def api_submissions():
    return jsonify(read_all_rows())

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000, debug=True)
