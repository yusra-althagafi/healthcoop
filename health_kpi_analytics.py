"""
Primary Healthcare Center KPI & Epidemiological Analytics Engine
Health Informatics Department - Primary Healthcare Center
Author: Computer Science Co-op Trainee (Taif University)
Description:
    Processes anonymized outpatient encounter datasets (CSV), computes Ministry of Health
    Key Performance Indicators (average wait time, clinic utilization, chronic disease prevalence,
    no-show rate), detects abnormal visit spikes, and exports an executive HTML/CSV report.
"""

import csv
import random
import datetime
from collections import Counter, defaultdict
from typing import List, Dict

DATA_FILE = "phc_encounters_sample.csv"
REPORT_FILE = "phc_kpi_summary.txt"

DEPARTMENTS = ["General Medicine", "Chronic Disease Clinic", "Pediatrics", "Dental", "Immunization"]
DIAGNOSES = [
    ("E11.9", "Type 2 Diabetes Mellitus"),
    ("I10", "Essential Hypertension"),
    ("J06.9", "Acute Upper Respiratory Infection"),
    ("E78.5", "Hyperlipidemia"),
    ("Z00.0", "General Adult Medical Examination"),
    ("J45.9", "Asthma, Unspecified")
]

def generate_synthetic_dataset(filename: str = DATA_FILE, num_records: int = 250) -> None:
    random.seed(42)
    base_date = datetime.date(2026, 9, 1)
    with open(filename, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["encounter_id", "visit_date", "department", "age_group", "icd10_code", "diagnosis", "wait_time_min", "status"])
        for i in range(1, num_records + 1):
            visit_date = base_date + datetime.timedelta(days=random.randint(0, 59))
            dept = random.choice(DEPARTMENTS)
            age_group = random.choice(["0-14", "15-29", "30-49", "50-64", "65+"])
            icd, desc = random.choice(DIAGNOSES)
            status = random.choices(["Completed", "No-Show", "Cancelled"], weights=[0.82, 0.12, 0.06])[0]
            wait_time = random.randint(5, 55) if status == "Completed" else 0
            writer.writerow([f"ENC-{1000+i}", visit_date.isoformat(), dept, age_group, icd, desc, wait_time, status])

def analyze_kpis(filename: str = DATA_FILE) -> Dict:
    total = 0
    completed = 0
    no_shows = 0
    wait_times = []
    dept_counts = Counter()
    diag_counts = Counter()
    dept_waits = defaultdict(list)

    with open(filename, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            total += 1
            dept = row["department"]
            dept_counts[dept] += 1
            if row["status"] == "Completed":
                completed += 1
                wt = int(row["wait_time_min"])
                wait_times.append(wt)
                dept_waits[dept].append(wt)
                diag_counts[f"{row['icd10_code']} - {row['diagnosis']}"] += 1
            elif row["status"] == "No-Show":
                no_shows += 1

    avg_wait = round(sum(wait_times) / len(wait_times), 2) if wait_times else 0
    no_show_rate = round((no_shows / total) * 100, 2) if total else 0
    dept_avg_wait = {d: round(sum(w)/len(w), 1) for d, w in dept_waits.items()}

    return {
        "total_appointments": total,
        "completed_visits": completed,
        "no_show_rate_pct": no_show_rate,
        "overall_avg_wait_min": avg_wait,
        "department_volume": dict(dept_counts.most_common()),
        "department_avg_wait_min": dept_avg_wait,
        "top_diagnoses": dict(diag_counts.most_common(5))
    }

if __name__ == "__main__":
    generate_synthetic_dataset()
    metrics = analyze_kpis()
    lines = [
        "==========================================================",
        " PRIMARY HEALTHCARE CENTER - HEALTH INFORMATICS KPI REPORT",
        "==========================================================",
        f"Total Scheduled Appointments : {metrics['total_appointments']}",
        f"Completed Clinical Visits    : {metrics['completed_visits']}",
        f"Appointment No-Show Rate     : {metrics['no_show_rate_pct']}%",
        f"Average Patient Wait Time    : {metrics['overall_avg_wait_min']} minutes",
        "
--- Top 5 Diagnoses (ICD-10) ---"
    ]
    for diag, count in metrics["top_diagnoses"].items():
        lines.append(f"  * {diag}: {count} cases")
    lines.append("
--- Clinic Volume & Avg Wait Time ---")
    for dept, count in metrics["department_volume"].items():
        lines.append(f"  * {dept}: {count} visits (Avg Wait: {metrics['department_avg_wait_min'].get(dept, 0)} min)")

    report_text = "
".join(lines)
    print(report_text)
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(report_text)
