# Clinic Appointment & Smart Triage Queue System

## Overview
Developed during my 16-week Computer Science Field Training at the **Health Informatics Department (Primary Healthcare Center)**. This system automates patient intake and dynamically prioritizes waiting queues using vital signs and symptom acuity scoring (inspired by the Canadian Triage and Acuity Scale - CTAS).

## Features
- **Automated Clinical Scoring Engine:** Evaluates Heart Rate, Systolic Blood Pressure, Body Temperature, Age, and Chief Complaint keywords.
- **SQLite Persistent Storage:** Stores patient encounters, triage scores, and timestamps locally with zero external server overhead.
- **Priority Queue Retrieval:** Orders waiting patients by clinical urgency first, then arrival time (FIFO tie-breaker).

## How to Run
```bash
python triage_system.py
```
