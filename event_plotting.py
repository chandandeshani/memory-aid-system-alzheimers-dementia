# event_plotting.py

import json
import os
import matplotlib.pyplot as plt
import streamlit as st
from datetime import datetime

EVENT_MEMORY_FILE = "event_memory_data.json"

def load_history():
    if not os.path.exists(EVENT_MEMORY_FILE):
        return {}
    with open(EVENT_MEMORY_FILE, "r") as f:
        return json.load(f).get("daily_results", {})

def plot_post_session_summary():
    """
    Plots the patient's performance over time and by event.
    Designed to be called at the end of a game session.
    """
    history = load_history()
    
    if not history:
        st.info("No history available to plot yet.")
        return

    # -----------------------------
    # 1. PREPARE DATA
    # -----------------------------
    dates = sorted(list(history.keys()))
    
    # Calculate Daily Average Scores
    daily_scores = []
    for d in dates:
        day_data = history[d]
        if day_data["count"] > 0:
            avg = (day_data["total_score"] / day_data["count"]) * 100
        else:
            avg = 0
        daily_scores.append(avg)

    # Calculate Per-Event Mastery
    event_performance = {} # {event_name: [score1, score2]}
    for d in dates:
        for entry in history[d]["details"]:
            evt = entry["event"]
            if evt not in event_performance:
                event_performance[evt] = []
            event_performance[evt].append(entry["score"])
            
    event_names = []
    event_avgs = []
    for evt, scores in event_performance.items():
        event_names.append(evt)
        event_avgs.append((sum(scores) / len(scores)) * 100)

    # -----------------------------
    # 2. CREATE PLOTS
    # -----------------------------
    st.markdown("### 📈 Progress Summary")
    
    # Create figure with 2 subplots (side by side)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

    # Plot 1: Progress Over Time
    ax1.plot(dates, daily_scores, marker='o', linestyle='-', color='#4CAF50')
    ax1.set_title("Daily Recall Accuracy")
    ax1.set_xlabel("Date")
    ax1.set_ylabel("Accuracy (%)")
    ax1.set_ylim(0, 110)
    ax1.grid(True, linestyle='--', alpha=0.6)
    # Rotate dates if there are many
    plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45)

    # Plot 2: Weakest vs Strongest Memories
    colors = ['#FF5252' if s < 50 else '#4CAF50' for s in event_avgs] # Red for bad, Green for good
    ax2.bar(event_names, event_avgs, color=colors)
    ax2.set_title("Mastery by Event")
    ax2.set_xlabel("Event Name")
    ax2.set_ylabel("Mastery (%)")
    ax2.set_ylim(0, 110)

    plt.tight_layout()
    st.pyplot(fig)
