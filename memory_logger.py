# memory_logger.py

import json
import os
from datetime import date

DATA_FILE = "memory_data.json"


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"daily_results": {}}

    with open(DATA_FILE, "r") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)


def log_response(person_name, is_correct):
    today = date.today().isoformat()
    data = load_data()

    if today not in data["daily_results"]:
        data["daily_results"][today] = {
            "total": 0,
            "correct": 0,
            "details": []
        }

    day = data["daily_results"][today]

    day["total"] += 1
    if is_correct:
        day["correct"] += 1

    day["details"].append({
        "object": person_name,
        "correct": is_correct
    })

    save_data(data)

