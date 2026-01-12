import streamlit as st
import os
import json
import random
import time
from PIL import Image, ImageDraw
from datetime import date
from streamlit_image_coordinates import streamlit_image_coordinates
from memory_logger import log_response

BASE_DIR = "test_output"
# Adjusted width to fit in the split-screen column
DISPLAY_WIDTH = 650 

EVAL_FILE = "evaluation.json"
METADATA_FILE = "metadata.json"
MEMORY_FILE = "memory_data.json"


# -------------------------------------------------
# BASIC UTILS
# -------------------------------------------------
def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=4)


# -------------------------------------------------
# COLD START SAFETY
# -------------------------------------------------
def load_metadata():
    return load_json(METADATA_FILE)


def ensure_evaluation_file():
    """
    If evaluation.json does not exist, create it using metadata.json
    Everyone starts with accuracy = 0.5
    """
    if os.path.exists(EVAL_FILE):
        return load_json(EVAL_FILE)["person_accuracy"]

    metadata = load_metadata()

    person_accuracy = {person: 0.5 for person in metadata.keys()}

    eval_data = {
        "window_days": 7,
        "last_updated": None,
        "person_accuracy": person_accuracy
    }

    save_json(EVAL_FILE, eval_data)
    return person_accuracy


def ensure_memory_file():
    """
    If memory_data.json does not exist, create empty structure
    """
    if os.path.exists(MEMORY_FILE):
        return

    save_json(MEMORY_FILE, {"daily_results": {}})


def load_evaluation():
    return ensure_evaluation_file()


# -------------------------------------------------
# ERROR HANDLING (NEW)
# -------------------------------------------------
def remove_invalid_image_from_metadata(person, image_name):
    """
    Removes a reference to a missing image from metadata.json
    to prevent selecting it again.
    """
    if os.path.exists(METADATA_FILE):
        try:
            data = load_json(METADATA_FILE)
            if person in data and "images" in data[person]:
                if image_name in data[person]["images"]:
                    data[person]["images"].remove(image_name)
                    save_json(METADATA_FILE, data)
                    print(f"⚠️ Cleaned metadata: Removed missing file entry '{image_name}' for {person}")
        except Exception as e:
            print(f"Error updating metadata: {e}")


# -------------------------------------------------
# ADAPTIVE SELECTION
# -------------------------------------------------
def select_person_adaptive():
    eval_data = load_evaluation()

    persons, weights = [], []
    for person, acc in eval_data.items():
        persons.append(person)
        weights.append(max(1.0 - acc, 0.05))  # exploration floor

    return random.choices(persons, weights=weights, k=1)[0]


def select_image_for_person(person):
    metadata = load_metadata()
    images = metadata.get(person, {}).get("images", [])
    return random.choice(images) if images else None


# -------------------------------------------------
# IMAGE / FACE UTILS
# -------------------------------------------------
def resolve_image_path(image_name):
    base = os.path.splitext(image_name)[0]
    for ext in [".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"]:
        p = os.path.join(BASE_DIR, f"square_{base}{ext}")
        if os.path.exists(p):
            return p
    return None


def scale_faces(faces, scale):
    return [
        {
            "name": f["name"],
            "coordinates": {
                "x1": int(f["coordinates"]["x1"] * scale),
                "y1": int(f["coordinates"]["y1"] * scale),
                "x2": int(f["coordinates"]["x2"] * scale),
                "y2": int(f["coordinates"]["y2"] * scale),
            },
        }
        for f in faces
    ]


def point_inside_box(x, y, box):
    return box["x1"] <= x <= box["x2"] and box["y1"] <= y <= box["y2"]


# -------------------------------------------------
# GAME LOOP
# -------------------------------------------------
def run_game():

    # ---- Cold start safety (ONCE PER RUN) ----
    ensure_memory_file()
    ensure_evaluation_file()

    # ---- Session init ----
    if "question_id" not in st.session_state:
        st.session_state.question_id = 0

    # Initialize State Variables
    if "current_json" not in st.session_state:
        st.session_state.current_json = None
        st.session_state.target_person = None
        st.session_state.locked = False
        st.session_state.attempts = 0 
        st.session_state.feedback_type = "none" 
        st.session_state.feedback_text = ""
        st.session_state.auto_advance = False

    # ---- Select person + image (WITH ERROR HANDLING LOOP) ----
    if st.session_state.current_json is None:
        
        found_valid = False
        attempts_to_find = 0
        
        # Retry loop: Try up to 10 times to find a valid file pair
        while not found_valid and attempts_to_find < 10:
            attempts_to_find += 1
            
            person = select_person_adaptive()
            image_name = select_image_for_person(person)

            if image_name is None:
                continue 

            # CHECK 1: Does Image File Exist?
            img_path = resolve_image_path(image_name)
            
            # CHECK 2: Does JSON File Exist?
            json_filename = os.path.splitext(image_name)[0] + ".json"
            json_path = os.path.join(BASE_DIR, json_filename)
            
            if img_path and os.path.exists(json_path):
                # Valid files found!
                st.session_state.current_json = json_filename
                st.session_state.target_person = person
                
                # Reset question-specific state
                st.session_state.attempts = 0
                st.session_state.feedback_type = "none"
                st.session_state.locked = False
                st.session_state.auto_advance = False
                found_valid = True
            else:
                # Files missing -> Update metadata and try again loop
                remove_invalid_image_from_metadata(person, image_name)
        
        # If after 10 tries we still have nothing
        if not found_valid:
            st.error("⚠️ Could not find any valid images. Please check your 'test_output' folder and 'metadata.json'.")
            return

    # ---- Load data ----
    # At this point, we are guaranteed that the file exists
    data = load_json(os.path.join(BASE_DIR, st.session_state.current_json))
    faces = data["faces"]

    img_path = resolve_image_path(data["image_name"])
    img = Image.open(img_path)

    # -------------------------------------------
    # DRAWING LOGIC (For Failed State)
    # -------------------------------------------
    if st.session_state.attempts >= 2:
        st.session_state.locked = True
        st.session_state.feedback_type = "fail"
        
        target_face = next((f for f in faces if f["name"] == st.session_state.target_person), None)
        if target_face:
            draw = ImageDraw.Draw(img)
            c = target_face["coordinates"]
            draw.rectangle([c["x1"], c["y1"], c["x2"], c["y2"]], outline="#00FF00", width=10)

    # Recalculate scale for hit testing
    scale = DISPLAY_WIDTH / img.size[0]
    scaled_faces = scale_faces(faces, scale)

    target = st.session_state.target_person

    # =================================================
    # UI LAYOUT
    # =================================================
    st.markdown("<h2 style='text-align:center;'>🙂 Face Recognition</h2>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    col_l, col_r = st.columns([1.2, 0.8], gap="large")

    # ---- LEFT COLUMN: IMAGE ----
    with col_l:
        key_name = f"click_{st.session_state.question_id}_{st.session_state.attempts}"
        
        if st.session_state.locked:
            st.image(img, width=DISPLAY_WIDTH)
            coords = None
        else:
            coords = streamlit_image_coordinates(
                img,
                key=key_name,
                width=DISPLAY_WIDTH,
            )

    # ---- CLICK HANDLING LOGIC ----
    if coords and not st.session_state.locked:
        x, y = coords["x"], coords["y"]

        clicked = None
        for f in scaled_faces:
            if point_inside_box(x, y, f["coordinates"]):
                clicked = f
                break

        if clicked:
            if clicked["name"] == target:
                # SUCCESS
                st.session_state.feedback_type = "success"
                st.session_state.feedback_text = "✅ Correct! Moving to next..."
                st.session_state.locked = True
                st.session_state.auto_advance = True
                log_response(target, True)
                st.rerun()
            else:
                # FAILURE
                st.session_state.attempts += 1
                log_response(target, False) 

                if st.session_state.attempts < 2:
                    # RETRY (Attempt 1)
                    st.session_state.feedback_type = "retry"
                    st.session_state.feedback_text = f"That is **{clicked['name']}**, not {target}. Try again!"
                    st.rerun()
                else:
                    # FINAL FAIL (Attempt 2)
                    st.session_state.feedback_type = "fail"
                    st.session_state.feedback_text = f"❌ Incorrect. That is {clicked['name']}."
                    st.session_state.auto_advance = True 
                    st.rerun()

    # ---- RIGHT COLUMN: CONTROLS ----
    with col_r:
        # 1. Question Card
        st.info(f"### 👉 Who is **{target}**?")
        st.write("Click on their face in the photo.")
        
        st.markdown("---")

        # 2. Feedback Display
        if st.session_state.feedback_type == "success":
            st.success(st.session_state.feedback_text)
        elif st.session_state.feedback_type == "retry":
            st.warning(st.session_state.feedback_text)
        elif st.session_state.feedback_type == "fail":
            st.error(st.session_state.feedback_text)
            st.write(f"The correct person is highlighted in **Green**.")
            st.caption("Moving to next photo shortly...")
        else:
            st.write("Waiting for your click...")

        st.markdown("---")

        # 3. Navigation Buttons
        if st.button("Next Question ➡️", use_container_width=True):
            st.session_state.current_json = None 
            st.rerun()

        if st.button("🛑 End Game", type="primary", use_container_width=True):
            st.session_state.page = "evaluation"
            st.rerun()

    # -------------------------------------------
    # AUTO ADVANCE LOGIC
    # -------------------------------------------
    if st.session_state.auto_advance:
        # 3.0s delay for failures (to see green box), 1.5s for success
        delay = 3.0 if st.session_state.attempts >= 2 else 1.5
        time.sleep(delay) 
        st.session_state.current_json = None 
        st.session_state.question_id += 1
        st.rerun()
