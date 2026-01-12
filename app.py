import streamlit as st
import json
import os
from image_game import run_game
from evaluation import run_evaluation
from event_game import run_event_game

# =================================================
# PAGE CONFIG
# =================================================
st.set_page_config(
    page_title="Memory Aid",
    layout="wide",
)

# =================================================
# HELPER: GET QUICK STATS FOR HOME PAGE
# =================================================
def get_quick_stats():
    """
    Reads the JSON logs to find the overall average accuracy 
    for both games to display on the Home Page.
    """
    # 1. FACE RECOGNITION STATS
    face_acc = "0%"
    if os.path.exists("memory_data.json"):
        try:
            with open("memory_data.json", "r") as f:
                data = json.load(f).get("daily_results", {})
                total_correct = 0
                total_attempts = 0
                for day in data.values():
                    total_correct += day.get("correct", 0)
                    total_attempts += day.get("total", 0)
                
                if total_attempts > 0:
                    face_acc = f"{int((total_correct / total_attempts) * 100)}%"
        except:
            pass

    # 2. EVENT MEMORY STATS
    event_acc = "0%"
    if os.path.exists("event_memory_data.json"):
        try:
            with open("event_memory_data.json", "r") as f:
                data = json.load(f).get("daily_results", {})
                total_score = 0
                total_count = 0
                for day in data.values():
                    total_score += day.get("total_score", 0)
                    total_count += day.get("count", 0)
                
                if total_count > 0:
                    event_acc = f"{int((total_score / total_count) * 100)}%"
        except:
            pass
            
    return face_acc, event_acc

# =================================================
# GLOBAL CSS
# =================================================
st.markdown(
    """
    <style>
    header, footer { display: none !important; }

    html, body, .stApp {
        background-color: #0E1117;
        color: white;
    }

    .main-title {
        text-align: center;
        font-size: 50px;
        font-weight: 700;
        margin-top: 60px;
        background: -webkit-linear-gradient(45deg, #FF4B4B, #FF914D);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .subtitle {
        text-align: center;
        font-size: 24px;
        margin-bottom: 50px;
        color: #A0A0A0;
    }

    /* Card container styling */
    .feature-card {
        background-color: #1E1E1E;
        padding: 20px;
        border-radius: 15px;
        border: 1px solid #303030;
        text-align: center;
        height: 100%;
    }
    
    /* Button styling update */
    div.stButton > button {
        width: 100%;
        border-radius: 8px;
        font-weight: 600;
        margin-top: 10px;
    }
    
    /* Metric label styling */
    div[data-testid="stMetricLabel"] {
        color: #A0A0A0;
    }
    div[data-testid="stMetricValue"] {
        color: white;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# =================================================
# SESSION STATE
# =================================================
if "page" not in st.session_state:
    st.session_state.page = "home"

# =================================================
# HOME PAGE
# =================================================
if st.session_state.page == "home":
    st.markdown("<h1 class='main-title'>🧠 Memory Aid</h1>", unsafe_allow_html=True)
    st.markdown("<div class='subtitle'>Gentle daily exercises to support memory recall</div>", unsafe_allow_html=True)

    # Get scores
    face_score, event_score = get_quick_stats()

    # 3-Column Layout
    c1, c2, c3 = st.columns([1, 1, 1], gap="medium")

    # --- CARD 1: FACES ---
    with c1:
        with st.container(border=True):
            st.markdown("### 🙂 Faces")
            st.write("Practice recognizing family and friends.")
            st.markdown(f"**Current Accuracy:** `{face_score}`")
            if st.button("Start Face Game", type="primary"):
                st.session_state.page = "game"
                st.rerun()

    # --- CARD 2: EVENTS ---
    with c2:
        with st.container(border=True):
            st.markdown("### 📸 Events")
            st.write("Relive happy memories from past trips.")
            st.markdown(f"**Current Accuracy:** `{event_score}`")
            if st.button("Start Event Game", type="primary"):
                st.session_state.page = "event_game"
                st.rerun()
            
    # --- CARD 3: PROGRESS (UPDATED) ---
    with c3:
        with st.container(border=True):
            st.markdown("### 📊 Overview")
            st.write("Your progress at a glance.")
            
            # Mini Dashboard
            m1, m2 = st.columns(2)
            m1.metric("Faces", face_score)
            m2.metric("Events", event_score)
            
            if st.button("View Analytics"):
                st.session_state.page = "evaluation"
                st.rerun()

# =================================================
# ROUTING
# =================================================
elif st.session_state.page == "game":
    run_game()

elif st.session_state.page == "event_game":
    run_event_game()

elif st.session_state.page == "evaluation":
    run_evaluation()
