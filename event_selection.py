# event_selection.py

import os
import random
import json
from event_logger import ensure_event_evaluation_file

EVENTS_DIR = "events"

def load_adaptive_event():
    """
    Selects an event folder. 
    Prioritizes events with lower 'mastery' scores to ensure revision.
    Returns: Dictionary containing event paths, story, and images.
    """
    # 1. Validation
    if not os.path.exists(EVENTS_DIR):
        os.makedirs(EVENTS_DIR)
        return None

    all_folders = [
        d for d in os.listdir(EVENTS_DIR) 
        if os.path.isdir(os.path.join(EVENTS_DIR, d))
    ]

    if not all_folders:
        return None

    # 2. Get Scores from Logger
    # ensure_event_evaluation_file returns the data structure with "event_scores"
    eval_data = ensure_event_evaluation_file()
    event_scores = eval_data.get("event_scores", {})

    # 3. Calculate Weights
    # Logic: Lower Score (0.0) -> Higher Weight (1.0). Higher chance to be picked.
    weights = []
    for folder in all_folders:
        score = event_scores.get(folder, 0.5) # Default to 0.5 (Neutral)
        
        # Calculate weight: If score is high (1.0), weight is low (0.1)
        # If score is low (0.0), weight is high (1.1)
        weight = max(1.1 - score, 0.1)
        weights.append(weight)

    # 4. Select Event
    selected_folder_name = random.choices(all_folders, weights=weights, k=1)[0]
    event_path = os.path.join(EVENTS_DIR, selected_folder_name)

    # 5. Load Content
    # Load Story
    story_path = os.path.join(event_path, "event.txt")
    if os.path.exists(story_path):
        with open(story_path, "r", encoding="utf-8") as f:
            story = f.read().strip()
    else:
        story = "A memory with friends."

    # Load Images
    images = sorted([
        f for f in os.listdir(event_path)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    ])

    return {
        "event_name": selected_folder_name,
        "event_path": event_path,
        "story": story,
        "images": images,
    }
