# event_logger.py

import json
import os
from datetime import datetime

# Files to store data
EVENT_MEMORY_FILE = "event_memory_data.json"
EVENT_EVAL_FILE = "event_evaluation.json"
EVENTS_DIR = "events"

# =================================================
# UTILS
# =================================================

def load_json(path):
    with open(path, "r") as f:
        return json.load(f)

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=4)

# =================================================
# INITIALIZATION (Creates files if missing)
# =================================================

def ensure_event_memory_file():
    """
    Creates event_memory_data.json if it doesn't exist.
    Stores raw daily logs of every interaction.
    """
    if not os.path.exists(EVENT_MEMORY_FILE):
        data = {
            "daily_results": {} 
            # Structure: "YYYY-MM-DD": {"total_score": 0, "count": 0, "details": []}
        }
        save_json(EVENT_MEMORY_FILE, data)

def ensure_event_evaluation_file():
    """
    Creates event_evaluation.json if it doesn't exist.
    Stores the aggregated 'Recall Score' for each event folder.
    Used for adaptive selection (showing harder events more often).
    """
    if os.path.exists(EVENT_EVAL_FILE):
        return load_json(EVENT_EVAL_FILE)

    # 1. Scan the 'events' folder to find all available events
    if not os.path.exists(EVENTS_DIR):
        os.makedirs(EVENTS_DIR)
        
    available_events = [d for d in os.listdir(EVENTS_DIR) if os.path.isdir(os.path.join(EVENTS_DIR, d))]
    
    # 2. Initialize everyone with 0.5 (Neutral score)
    # 0.0 = Needs much practice, 1.0 = Mastered
    event_scores = {evt: 0.5 for evt in available_events}

    data = {
        "last_updated": datetime.now().strftime("%Y-%m-%d"),
        "event_scores": event_scores
    }
    
    save_json(EVENT_EVAL_FILE, data)
    return data

# =================================================
# LOGGING FUNCTION
# =================================================

def log_event_response(event_name, photo_name, success_score):
    """
    Logs the result of a session.
    success_score: 1.0 (Recalled) or 0.0 (Needed Teaching)
    """
    ensure_event_memory_file()
    ensure_event_evaluation_file()

    # 1. Update Memory Data (Raw Logs)
    data = load_json(EVENT_MEMORY_FILE)
    today = datetime.now().strftime("%Y-%m-%d")

    if today not in data["daily_results"]:
        data["daily_results"][today] = {
            "total_score": 0,
            "count": 0,
            "details": []
        }

    # Append new entry
    new_entry = {
        "event": event_name,
        "photo": photo_name,
        "score": success_score,
        "time": datetime.now().strftime("%H:%M:%S")
    }
    
    data["daily_results"][today]["details"].append(new_entry)
    data["daily_results"][today]["total_score"] += success_score
    data["daily_results"][today]["count"] += 1
    
    save_json(EVENT_MEMORY_FILE, data)

    # 2. Update Evaluation Data (Aggregated Scores)
    # We recalculate the moving average for this specific event
    eval_data = load_json(EVENT_EVAL_FILE)
    
    current_score = eval_data["event_scores"].get(event_name, 0.5)
    
    # Simple Moving Average formula: New Score = (Old * 0.7) + (New * 0.3)
    # This makes recent performance matter more.
    updated_score = (current_score * 0.7) + (success_score * 0.3)
    
    eval_data["event_scores"][event_name] = round(updated_score, 4)
    eval_data["last_updated"] = today
    
    save_json(EVENT_EVAL_FILE, eval_data)
