import streamlit as st
import os
import json
import uuid
import time
from datetime import datetime
from PIL import Image
from openai import OpenAI

# --- CUSTOM MODULES ---
from event_selection import load_adaptive_event
from event_logger import log_event_response
from event_plotting import plot_post_session_summary

# =================================================
# CONFIG
# =================================================

# Replace with your actual key
OPENAI_API_KEY = ""

client = OpenAI(api_key=OPENAI_API_KEY)

# Models
CHAT_MODEL = "gpt-4o"
TTS_MODEL = "tts-1"
TTS_VOICE = "shimmer"
WHISPER_MODEL = "whisper-1"

LOG_DIR = "event_logs"
os.makedirs(LOG_DIR, exist_ok=True)

IMAGE_WIDTH = 700

# =================================================
# THERAPEUTIC SYSTEM PROMPT
# =================================================

SYSTEM_PROMPT = """
You are an AI Therapist for a patient with Alzheimer's/Dementia.
Your goal is **Cognitive Stimulation**, **Revision**, and **Positive Reinforcement**.

CONTEXT:
1. GLOBAL CONTEXT (The Trip/Event): 
{global_story}

2. LOCAL CONTEXT (Current Photo Details): 
{photo_desc}

PROTOCOL (STRICTLY FOLLOW THIS LOOP):

PHASE 1: ASK
- Ask if they recognize the people/place. Use 'Local Context' to form the question.

PHASE 2: EVALUATE & HINT
- If they are WRONG or say "I DON'T KNOW" (1st time): Give a HINT based on context.
- If they fail TWICE: TEACH them the answer clearly.

PHASE 3: SUCCESS & COMPLETION (CRITICAL)
- **TRIGGER:** If the patient remembers correctly (approx 90% accuracy) OR says "I remember everyone now":
  1. Start your response with the token `[FINISHED]`.
  2. Validate them warmly ("That is absolutely correct!").
  3. Provide the **FULL CORRECT DETAIL** of the photo as a final revision.
  4. Say "Let's move to the next memory."

RULES:
- NEVER hallucinate. Only use names/facts from the CONTEXT provided.
- Do NOT output `[FINISHED]` unless they have answered correctly or you have finished teaching them.
"""

# =================================================
# HELPER FUNCTIONS
# =================================================

def get_current_photo_description(event_path, image_name):
    base_name = os.path.splitext(image_name)[0]
    desc_path = os.path.join(event_path, base_name + ".txt")
    if os.path.exists(desc_path):
        with open(desc_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    else:
        return "Description not found."

def generate_audio(text):
    """Generates MP3 audio from text using OpenAI TTS."""
    try:
        clean_text = text.replace("[FINISHED]", "").strip()
        response = client.audio.speech.create(
            model=TTS_MODEL,
            voice=TTS_VOICE,
            input=clean_text
        )
        return response.content
    except Exception as e:
        st.error(f"TTS Error: {e}")
        return None

def transcribe_audio(audio_file):
    """Transcribes user voice to text using Whisper."""
    try:
        transcript = client.audio.transcriptions.create(
            model=WHISPER_MODEL,
            file=audio_file
        )
        return transcript.text
    except Exception as e:
        st.error(f"Whisper Error: {e}")
        return None

def detect_uncertainty(text):
    text = text.lower()
    signals = ["don't know", "dont know", "no idea", "forgot", "who", "confused", "nope", "no"]
    return any(s in text for s in signals)

def call_openai(prompt, global_story, photo_desc, is_hinting=False):
    if is_hinting:
        instruction = "USER IS STUCK. GIVE A HINT. Do NOT use [FINISHED] yet."
    else:
        instruction = "Evaluate the user. If they are correct (or say they remember all), use [FINISHED] and summarize."

    final_prompt = f"[SYSTEM: {instruction}] User: {prompt}"
    formatted_system = SYSTEM_PROMPT.format(global_story=global_story, photo_desc=photo_desc)

    try:
        response = client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[
                {"role": "system", "content": formatted_system},
                {"role": "user", "content": final_prompt},
            ],
            temperature=0.7, 
            max_tokens=150
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return "Let's look at this photo together."

def decide_next_message(story, photo_desc, chat_log, last_reply):
    ss = st.session_state
    is_unsure = detect_uncertainty(last_reply)
    
    if is_unsure:
        if not ss.hint_given:
            ss.hint_given = True
            return call_openai(last_reply, story, photo_desc, is_hinting=True)
        else:
            ss.hint_given = False
            return call_openai(last_reply, story, photo_desc, is_hinting=False)
    else:
        ss.hint_given = False 
        return call_openai(last_reply, story, photo_desc, is_hinting=False)

def save_chat_log(session_id, event_name, chat_log):
    filename = f"chat_{session_id}.txt"
    filepath = os.path.join(LOG_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"Session: {session_id}\nEvent: {event_name}\nDate: {datetime.now()}\n{'-'*20}\n{chat_log}")
    return filepath

# =================================================
# MAIN APP LOOP
# =================================================

def run_event_game(): 
    # -------------------------------------------------
    # 1. INITIALIZATION
    # -------------------------------------------------
    if "image_game_data" not in st.session_state:
        data = load_adaptive_event()
        
        if not data:
            st.error("No events found in 'events/' folder.")
            return

        st.session_state.image_game_data = data
        st.session_state.img_idx = 0
        st.session_state.chat_history = ""
        st.session_state.sess_id = str(uuid.uuid4())[:8]
        st.session_state.hint_given = False 
        st.session_state.is_finished = False
        st.session_state.last_audio = None
        st.session_state.speech_input_key = 0 
        st.session_state.auto_transition = False
        st.session_state.was_taught = False

        greeting_text = (
            "Take a close look at this photo. "
            "Do you recognize any of the people or the place shown here?"
        )
        st.session_state.last_bot_reply = greeting_text
        st.session_state.last_audio = generate_audio(greeting_text)

    data = st.session_state.image_game_data
    images = data["images"]
    current_img_name = images[st.session_state.img_idx]
    current_desc = get_current_photo_description(data["event_path"], current_img_name)

    # -------------------------------------------------
    # 2. UI LAYOUT & FUNCTIONS
    # -------------------------------------------------
    
    st.markdown("<h2 style='text-align:center;'>🧠 Cognitive Revision: Events</h2>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True) # Spacer

    # Define Switch Logic (Used by buttons)
    def switch_photo(offset):
        new_idx = st.session_state.img_idx + offset
        if 0 <= new_idx < len(images):
            st.session_state.img_idx = new_idx
            st.session_state.hint_given = False
            st.session_state.was_taught = False 
            st.session_state.auto_transition = False
            st.session_state.speech_input_key += 1
            
            new_desc = get_current_photo_description(data["event_path"], images[st.session_state.img_idx])
            prompt = "We just switched to a new photo. Ask the user simply: 'What do you see in this one?' Do not describe it yourself."
            response_text = call_openai(prompt, data["story"], new_desc)
            
            st.session_state.last_bot_reply = response_text
            st.session_state.last_audio = generate_audio(response_text)
            st.rerun()

    # Define Process Logic (Used by inputs)
    def process_turn(user_text):
        st.session_state.chat_history += f"Therapist: {st.session_state.last_bot_reply}\nYou: {user_text}\n\n"
        
        is_unsure = detect_uncertainty(user_text)
        if is_unsure and st.session_state.hint_given:
            st.session_state.was_taught = True

        response_text = decide_next_message(
            data["story"], 
            current_desc, 
            st.session_state.chat_history, 
            user_text
        )
        
        if "[FINISHED]" in response_text:
            st.session_state.auto_transition = True
            final_score = 0.0 if st.session_state.was_taught else 1.0
            log_event_response(data["event_name"], current_img_name, final_score)
        
        audio_bytes = generate_audio(response_text)
        
        st.session_state.last_bot_reply = response_text
        st.session_state.last_audio = audio_bytes

    # =================================================
    # SPLIT SCREEN UI
    # =================================================
    col_left, col_right = st.columns([1, 1], gap="large")

    # --- LEFT COLUMN: IMAGE & NAVIGATION ---
    with col_left:
        # 1. Image
        img_path = os.path.join(data["event_path"], current_img_name)
        try:
            image = Image.open(img_path)
            st.image(image, use_container_width=True, caption=f"Photo {st.session_state.img_idx + 1} of {len(images)}")
        except:
            st.error(f"Error loading {current_img_name}")
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # 2. Navigation Buttons (Single Row)
        b1, b2, b3 = st.columns([1, 1, 1])
        
        with b1:
            if st.button("⬅️ Prev", use_container_width=True) and st.session_state.img_idx > 0:
                switch_photo(-1)
        
        with b2:
            if st.session_state.img_idx < len(images) - 1:
                if st.button("Next ➡️", use_container_width=True):
                    switch_photo(1)
            else:
                if st.button("Finish 🏁", use_container_width=True):
                    st.session_state.is_finished = True
                    st.session_state.auto_transition = False
                    st.rerun()

        with b3:
            if st.button("End Session", type="primary", use_container_width=True):
                st.session_state.is_finished = True
                st.session_state.auto_transition = False
                st.rerun()

    # --- RIGHT COLUMN: CHAT & INPUTS ---
    with col_right:
        if not st.session_state.is_finished:
            # 1. Therapist Response Box
            st.markdown("### 🩺 Therapist")
            st.info(st.session_state.last_bot_reply)
            
            # 2. Text Input
            user_text = st.text_input("Type your answer here:", key="text_input_box")
            if user_text:
                process_turn(user_text)
                st.rerun()

            st.markdown("---")
            
            # 3. Audio Controls (Small Layout)
            ac1, ac2 = st.columns([1, 1])
            
            with ac1:
                st.markdown("**🔊 Listen**")
                if st.session_state.last_audio:
                    # Native player (minimal styling possible)
                    st.audio(st.session_state.last_audio, format="audio/mp3", autoplay=True)
                else:
                    st.write("No audio yet.")

            with ac2:
                st.markdown("**🎙️ Record**")
                audio_val = st.audio_input("Speak", key=f"audio_{st.session_state.speech_input_key}")
                if audio_val is not None:
                    transcribed_text = transcribe_audio(audio_val)
                    if transcribed_text:
                        st.success(f"Heard: {transcribed_text}")
                        time.sleep(1) # Brief pause to show text
                        process_turn(transcribed_text)
                        st.session_state.speech_input_key += 1 
                        st.rerun()

    # -------------------------------------------------
    # AUTO-TRANSITION LOGIC
    # -------------------------------------------------
    if st.session_state.auto_transition:
        time.sleep(6) 
        if st.session_state.img_idx < len(images) - 1:
            switch_photo(1)
        else:
            st.success("You have completed this memory journey!")
            st.session_state.is_finished = True
            st.session_state.auto_transition = False
            st.rerun()

    # -------------------------------------------------
    # SUMMARY & PLOTTING (END SCREEN)
    # -------------------------------------------------
    if st.session_state.is_finished:
        # Clear screen for summary
        st.empty() 
        save_chat_log(st.session_state.sess_id, data["event_name"], st.session_state.chat_history)
        
        st.success("Session Saved Successfully.")
        st.markdown("### Session Summary")
        plot_post_session_summary()
        st.markdown("---")

        if st.button("🏠 Return to Home Menu"):
            del st.session_state.image_game_data
            del st.session_state.is_finished
            del st.session_state.last_audio
            st.session_state.page = "home"
            st.rerun()
