from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
import re
from datetime import datetime

app = Flask(__name__)

DATABASE = "database.db"


# ============================================================
# DATABASE
# ============================================================

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            email TEXT NOT NULL,
            complaint TEXT NOT NULL,
            category TEXT NOT NULL,
            priority TEXT NOT NULL,
            department TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# ============================================================
# AI RULE-BASED CLASSIFICATION
# ============================================================

CATEGORY_KEYWORDS = {

    "Technical": [
        "computer",
        "laptop",
        "system",
        "software",
        "wifi",
        "internet",
        "network",
        "projector",
        "printer",
        "keyboard",
        "mouse",
        "lab",
        "server",
        "website",
        "login",
        "password"
    ],

    "Infrastructure": [
        "classroom",
        "building",
        "fan",
        "light",
        "electricity",
        "ac",
        "air conditioner",
        "chair",
        "desk",
        "bench",
        "water",
        "toilet",
        "restroom",
        "door",
        "roof"
    ],

    "Academic": [
        "teacher",
        "faculty",
        "professor",
        "exam",
        "mark",
        "marks",
        "attendance",
        "subject",
        "class",
        "timetable",
        "assignment",
        "internal",
        "semester",
        "course"
    ],

    "Hostel": [
        "hostel",
        "room",
        "warden",
        "mess",
        "food",
        "bed",
        "roommate",
        "water supply",
        "hostel fee"
    ],

    "Transport": [
        "bus",
        "transport",
        "driver",
        "route",
        "stop",
        "college bus",
        "bus timing",
        "bus driver"
    ],

    "Library": [
        "library",
        "book",
        "books",
        "librarian",
        "return",
        "borrow",
        "fine",
        "reading room"
    ]
}


DEPARTMENTS = {
    "Technical": "IT / Lab",
    "Infrastructure": "Maintenance",
    "Academic": "Academic Department",
    "Hostel": "Hostel Administration",
    "Transport": "Transport Department",
    "Library": "Library Department"
}


# ============================================================
# PRIORITY DETECTION
# ============================================================

HIGH_PRIORITY_WORDS = [
    "emergency",
    "urgent",
    "danger",
    "dangerous",
    "fire",
    "accident",
    "security",
    "unsafe",
    "immediately",
    "critical",
    "serious",
    "broken",
    "not working"
]

MEDIUM_PRIORITY_WORDS = [
    "problem",
    "issue",
    "unable",
    "error",
    "delay",
    "failed",
    "failure",
    "complaint"
]


def clean_text(text):
    text = text.lower()
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def classify_complaint(text):

    text = clean_text(text)

    category_scores = {}

    for category, keywords in CATEGORY_KEYWORDS.items():

        score = 0

        for keyword in keywords:

            keyword = keyword.lower()

            if keyword in text:
                score += 1

        category_scores[category] = score

    best_category = max(
        category_scores,
        key=category_scores.get
    )

    # If no keyword matches
    if category_scores[best_category] == 0:
        best_category = "Infrastructure"

    department = DEPARTMENTS[best_category]

    # Priority detection
    priority = "Low"

    for word in HIGH_PRIORITY_WORDS:
        if word in text:
            priority = "High"
            break

    if priority != "High":

        for word in MEDIUM_PRIORITY_WORDS:
            if word in text:
                priority = "Medium"
                break

    return best_category, priority, department


# ============================================================
# HOME PAGE
# ============================================================

@app.route("/")
def index():
    return render_template("index.html")


# ============================================================
# SUBMIT COMPLAINT
# ============================================================

@app.route("/submit", methods=["POST"])
def submit_complaint():

    student_name = request.form.get("student_name")
    email = request.form.get("email")
    complaint = request.form.get("complaint")

    if not student_name or not email or not complaint:
        return jsonify({
            "success": False,
            "message": "Please fill all fields."
        })

    category, priority, department = classify_complaint(
        complaint
    )

    created_at = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    conn = get_db()

    cursor = conn.execute("""
        INSERT INTO complaints
        (
            student_name,
            email,
            complaint,
            category,
            priority,
            department,
            status,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        student_name,
        email,
        complaint,
        category,
        priority,
        department,
        "Pending",
        created_at
    ))

    complaint_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Complaint submitted successfully!",
        "complaint_id": complaint_id,
        "category": category,
        "priority": priority,
        "department": department
    })


# ============================================================
# ADMIN DASHBOARD
# ============================================================

@app.route("/dashboard")
def dashboard():

    conn = get_db()

    total = conn.execute(
        "SELECT COUNT(*) FROM complaints"
    ).fetchone()[0]

    pending = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE status='Pending'"
    ).fetchone()[0]

    progress = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE status='In Progress'"
    ).fetchone()[0]

    resolved = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE status='Resolved'"
    ).fetchone()[0]

    high = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE priority='High'"
    ).fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        total=total,
        pending=pending,
        progress=progress,
        resolved=resolved,
        high=high
    )


# ============================================================
# VIEW ALL COMPLAINTS
# ============================================================

@app.route("/complaints")
def complaints():

    conn = get_db()

    complaints_data = conn.execute("""
        SELECT * FROM complaints
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "complaints.html",
        complaints=complaints_data
    )


# ============================================================
# UPDATE STATUS
# ============================================================

@app.route("/update-status/<int:complaint_id>", methods=["POST"])
def update_status(complaint_id):

    status = request.form.get("status")

    allowed_status = [
        "Pending",
        "In Progress",
        "Resolved",
        "Rejected"
    ]

    if status not in allowed_status:
        return jsonify({
            "success": False,
            "message": "Invalid status"
        })

    conn = get_db()

    conn.execute("""
        UPDATE complaints
        SET status = ?
        WHERE id = ?
    """, (
        status,
        complaint_id
    ))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Status updated successfully."
    })


# ============================================================
# DELETE COMPLAINT
# ============================================================

@app.route("/delete/<int:complaint_id>", methods=["POST"])
def delete_complaint(complaint_id):

    conn = get_db()

    conn.execute("""
        DELETE FROM complaints
        WHERE id = ?
    """, (complaint_id,))

    conn.commit()
    conn.close()

    return redirect(url_for("complaints"))


# ============================================================
# AI ANALYSIS API
# ============================================================

@app.route("/analyze", methods=["POST"])
def analyze():

    data = request.get_json()

    complaint = data.get("complaint", "")

    if not complaint:
        return jsonify({
            "success": False,
            "message": "Complaint text required."
        })

    category, priority, department = classify_complaint(
        complaint
    )

    return jsonify({
        "success": True,
        "category": category,
        "priority": priority,
        "department": department
    })


# ============================================================
# RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    init_db()

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )