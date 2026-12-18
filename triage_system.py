"""
Clinic Appointment & Smart Triage Queue Management System
Health Informatics Department - Primary Healthcare Center
Author: Computer Science Co-op Trainee (Taif University)
Description:
    A lightweight Electronic Health Record (EHR) front-desk module that registers patients,
    calculates clinical triage priority scores based on vital signs & symptoms, stores records
    in SQLite, and generates a local web dashboard / CLI queue manager.
"""

import sqlite3
import datetime
import json
from dataclasses import dataclass, asdict
from typing import List, Dict

DB_NAME = "clinic_triage.db"

@dataclass
class PatientVisit:
    national_id: str
    full_name: str
    age: int
    gender: str
    heart_rate: int
    systolic_bp: int
    temperature: float
    chief_complaint: str
    triage_level: str = ""
    priority_score: int = 0
    arrival_time: str = ""

def init_db(db_path: str = DB_NAME) -> None:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patient_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            national_id TEXT NOT NULL,
            full_name TEXT NOT NULL,
            age INTEGER NOT NULL,
            gender TEXT NOT NULL,
            heart_rate INTEGER,
            systolic_bp INTEGER,
            temperature REAL,
            chief_complaint TEXT,
            triage_level TEXT,
            priority_score INTEGER,
            status TEXT DEFAULT 'Waiting',
            arrival_time TEXT
        )
    """)
    conn.commit()
    conn.close()

def calculate_triage(hr: int, sbp: int, temp: float, complaint: str, age: int) -> tuple[str, int]:
    """
    Computes clinical urgency score (0-100) and CTAS-inspired triage category:
    - Level 1 (Critical / Resuscitation): Score >= 80
    - Level 2 (Emergent): Score 60-79
    - Level 3 (Urgent): Score 40-59
    - Level 4 (Less Urgent): Score 20-39
    - Level 5 (Non-Urgent / Routine): Score < 20
    """
    score = 10
    high_risk_keywords = ["chest pain", "shortness of breath", "stroke", "bleeding", "unconscious", "ألم صدر", "ضيق تنفس"]
    moderate_keywords = ["fever", "fracture", "abdominal pain", "dizziness", "حمى", "ألم بطن"]

    c_lower = complaint.lower()
    if any(k in c_lower for k in high_risk_keywords):
        score += 55
    elif any(k in c_lower for k in moderate_keywords):
        score += 25

    if hr > 120 or hr < 50:
        score += 20
    elif hr > 100:
        score += 10

    if sbp > 180 or sbp < 90:
        score += 25
    elif sbp > 140:
        score += 10

    if temp >= 39.0 or temp < 35.5:
        score += 15
    elif temp >= 38.0:
        score += 8

    if age >= 65 or age <= 2:
        score += 10

    score = min(score, 100)
    if score >= 80:
        return "Level 1 - Critical", score
    elif score >= 60:
        return "Level 2 - Emergent", score
    elif score >= 40:
        return "Level 3 - Urgent", score
    elif score >= 20:
        return "Level 4 - Less Urgent", score
    return "Level 5 - Routine", score

def register_patient(visit: PatientVisit, db_path: str = DB_NAME) -> PatientVisit:
    level, score = calculate_triage(
        visit.heart_rate, visit.systolic_bp, visit.temperature, visit.chief_complaint, visit.age
    )
    visit.triage_level = level
    visit.priority_score = score
    visit.arrival_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO patient_queue
        (national_id, full_name, age, gender, heart_rate, systolic_bp, temperature,
         chief_complaint, triage_level, priority_score, arrival_time)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        visit.national_id, visit.full_name, visit.age, visit.gender,
        visit.heart_rate, visit.systolic_bp, visit.temperature,
        visit.chief_complaint, visit.triage_level, visit.priority_score, visit.arrival_time
    ))
    conn.commit()
    conn.close()
    return visit

def get_prioritized_queue(db_path: str = DB_NAME) -> List[Dict]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM patient_queue
        WHERE status = 'Waiting'
        ORDER BY priority_score DESC, arrival_time ASC
    """)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

if __name__ == "__main__":
    init_db()
    sample_patients = [
        PatientVisit("1098234511", "Ahmed Al-Otaibi", 34, "M", 78, 122, 36.8, "Routine checkup & lab refill"),
        PatientVisit("1045129833", "Fatimah Al-Zahrani", 68, "F", 128, 185, 37.1, "Severe chest pain and shortness of breath"),
        PatientVisit("1102938475", "Khalid Al-Harbi", 12, "M", 105, 110, 39.2, "High fever and throat pain"),
        PatientVisit("1087654321", "Noura Al-Ghamdi", 45, "F", 88, 135, 37.5, "Moderate abdominal pain"),
    ]
    for p in sample_patients:
        register_patient(p)

    print("=== SMART TRIAGE PRIORITIZED QUEUE ===")
    for idx, row in enumerate(get_prioritized_queue(), 1):
        print(f"{idx}. [{row['triage_level']}] (Score: {row['priority_score']}) - {row['full_name']} | Complaint: {row['chief_complaint']}")
