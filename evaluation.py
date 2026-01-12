# evaluation.py

import json
import matplotlib.pyplot as plt
from collections import defaultdict
from datetime import datetime, timedelta
import streamlit as st

MEMORY_FILE = "memory_data.json"
EVAL_FILE = "evaluation.json"
WINDOW_DAYS = 7
MIN_ATTEMPTS = 1


def run_evaluation():
    st.markdown("## 📊 Your Memory Progress")
    st.markdown("This helps you see how well you are doing 😊")

    # -----------------------------
    # LOAD DATA
    # -----------------------------
    with open(MEMORY_FILE, "r") as f:
        memory_data = json.load(f)["daily_results"]

    all_dates = sorted(
        datetime.strptime(d, "%Y-%m-%d") for d in memory_data.keys()
    )

    if not all_dates:
        st.warning("No data available yet.")
        return

    latest_date = all_dates[-1]
    window_start = latest_date - timedelta(days=WINDOW_DAYS - 1)

    selected_days = {
        d.strftime("%Y-%m-%d"): memory_data[d.strftime("%Y-%m-%d")]
        for d in all_dates
        if d >= window_start
    }

    # -----------------------------
    # DAILY ACCURACY
    # -----------------------------
    dates = []
    daily_accuracy = []

    for day, info in selected_days.items():
        dates.append(datetime.strptime(day, "%Y-%m-%d"))
        daily_accuracy.append(info["correct"] / info["total"] * 100)

    dates, daily_accuracy = zip(*sorted(zip(dates, daily_accuracy)))

    # -----------------------------
    # PERSON-WISE ACCURACY
    # -----------------------------
    person_stats = defaultdict(lambda: {"correct": 0, "total": 0})

    for day in selected_days.values():
        for entry in day["details"]:
            person = entry["object"]
            person_stats[person]["total"] += 1
            if entry["correct"]:
                person_stats[person]["correct"] += 1

    evaluation = {}
    persons = []
    accuracy = []

    for person, stats in person_stats.items():
        if stats["total"] >= MIN_ATTEMPTS:
            acc = stats["correct"] / stats["total"]
            evaluation[person] = round(acc, 4)
            persons.append(person)
            accuracy.append(acc * 100)

    # -----------------------------
    # UPDATE evaluation.json
    # -----------------------------
    with open(EVAL_FILE, "w") as f:
        json.dump(
            {
                "window_days": WINDOW_DAYS,
                "last_updated": latest_date.strftime("%Y-%m-%d"),
                "person_accuracy": evaluation,
            },
            f,
            indent=4,
        )

    # -----------------------------
    # PLOTTING
    # -----------------------------
    fig, ax = plt.subplots(1, 2, figsize=(14, 6))

    # Left: daily
    ax[0].plot(dates, daily_accuracy, marker="o")
    ax[0].set_title("Daily Memory Accuracy")
    ax[0].set_xlabel("Date")
    ax[0].set_ylabel("Accuracy (%)")
    ax[0].set_ylim(0, 100)
    ax[0].grid(True)

    # Right: person-wise
    ax[1].bar(persons, accuracy)
    ax[1].set_title("Person-wise Recognition Accuracy")
    ax[1].set_xlabel("Person")
    ax[1].set_ylabel("Accuracy (%)")
    ax[1].set_ylim(0, 100)
    ax[1].tick_params(axis="x", rotation=45)

    st.pyplot(fig)

    # -----------------------------
    # EXIT OPTION
    # -----------------------------
    if st.button("⬅ Back to Home"):
        st.session_state.clear()
        st.session_state.page = "home"
        st.rerun()

