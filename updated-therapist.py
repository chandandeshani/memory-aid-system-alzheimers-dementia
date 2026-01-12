# updated-therapist.py

import os
import re
import json
import uuid
import random
from datetime import datetime
import google.generativeai as genai

# -------------------------------------------------
# CONFIG
# -------------------------------------------------
EVENTS_DIR = "events"
genai.configure(api_key="")
model = genai.GenerativeModel("gemini-2.0-flash")


# -------------------------------------------------
# EVENT LOADER (NEW)
# -------------------------------------------------
def load_random_event():
    """
    Randomly selects an event folder from events/,
    loads event.txt and image list.
    """
    event_folders = [
        os.path.join(EVENTS_DIR, d)
        for d in os.listdir(EVENTS_DIR)
        if os.path.isdir(os.path.join(EVENTS_DIR, d))
    ]

    if not event_folders:
        raise RuntimeError("No events found")

    event_path = random.choice(event_folders)

    story_path = os.path.join(event_path, "event.txt")
    if not os.path.exists(story_path):
        raise RuntimeError(f"Missing event.txt in {event_path}")

    with open(story_path, "r") as f:
        story_text = f.read().strip()

    images = [
        f for f in os.listdir(event_path)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    ]

    if not images:
        raise RuntimeError(f"No images found in {event_path}")

    chosen_image = random.choice(images)

    return {
        "event_name": os.path.basename(event_path),
        "event_path": event_path,
        "story": story_text,
        "image": chosen_image
    }


# -------------------------------------------------
# NLP HELPERS (UNCHANGED LOGIC)
# -------------------------------------------------
def detect_uncertainty(reply):
    patterns = [
        r"not sure", r"don.?t remember", r"no idea", r"can.?t recall",
        r"forget", r"don.?t know", r"unsure", r"maybe"
    ]
    return any(re.search(p, reply.lower()) for p in patterns)


def detect_help_request(reply):
    patterns = [
        r"can you tell", r"please tell", r"remind me", r"you know",
        r"what was it", r"do you remember"
    ]
    return any(re.search(p, reply.lower()) for p in patterns)


def detect_memory_recall(reply):
    patterns = [
        r"\bi remember\b", r"\boh yes\b", r"\bnow i recall\b",
        r"\byes\b", r"\byeah\b"
    ]
    return any(re.search(p, reply.lower()) for p in patterns)


def tokenize(text):
    stop = {
        "the","and","a","an","in","on","at","for","with","to","of","was","is","were",
        "it","that","this","he","she","they","we","you","i"
    }
    tokens = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
    return [t for t in tokens if t not in stop]


def extract_keywords(text, limit=40):
    freq = {}
    for t in tokenize(text):
        freq[t] = freq.get(t, 0) + 1
    return set(sorted(freq, key=freq.get, reverse=True)[:limit])


# -------------------------------------------------
# CONVERSATION ENGINE (MINIMALLY ADAPTED)
# -------------------------------------------------
def generate_friend_reply(story, chat_log, level, uncertain=False, help_request=False):

    if level == 1:
        style = "Ask very simple and friendly questions."
    elif level == 2:
        style = "Ask general questions about events and people."
    else:
        style = "Ask deeper questions about emotions and details."

    behavior = "Talk warmly like an old friend reminiscing."

    system_prompt = f"""
You are speaking to an Alzheimer's patient as their lifelong friend.
You are looking at a photo together from this memory:

\"\"\"{story}\"\"\"

Rules:
- Be warm, nostalgic, and calm
- Do NOT mention therapy, tests, or memory
- Do NOT include stage directions
- Just talk naturally

Question style:
{style}

Conversation so far:
{chat_log}
"""

    response = model.generate_content(system_prompt)
    text = response.text.strip()

    # remove any accidental stage directions
    text = re.sub(r'\([^)]*\)', '', text)
    return text.strip()


# -------------------------------------------------
# MEMORY SESSION (UPDATED ENTRY POINT)
# -------------------------------------------------
def memory_session(level=1):
    """
    Runs one memory recall session for a random event.
    """
    session_id = str(uuid.uuid4())[:8]
    event = load_random_event()

    story = event["story"]
    event_name = event["event_name"]
    image = event["image"]

    print("\n👋 Hey… take a look at this photo.")
    print(f"(Image: {image} from {event_name})\n")

    chat_log = ""
    attempts = 0
    recalled = 0

    story_keywords = extract_keywords(story)

    try:
        while True:
            friend = generate_friend_reply(story, chat_log, level)
            print("Friend:", friend)

            reply = input("You: ").strip()
            attempts += 1

            tokens = set(tokenize(reply))
            uncertain = detect_uncertainty(reply)

            if not uncertain and tokens.intersection(story_keywords):
                recalled += 1

            chat_log += f"\nFriend: {friend}\nYou: {reply}\n"

            if recalled >= 3 or attempts >= 6:
                break

    except KeyboardInterrupt:
        print("\nSession interrupted.")

    # -------------------------------------------------
    # SESSION SUMMARY
    # -------------------------------------------------
    score = recalled / max(attempts, 1)

    summary = {
        "session_id": session_id,
        "event": event_name,
        "image": image,
        "date": datetime.now().isoformat(),
        "attempts": attempts,
        "recall_hits": recalled,
        "memory_score": round(score, 3)
    }

    out_file = f"event_memory_{session_id}.json"
    with open(out_file, "w") as f:
        json.dump(summary, f, indent=2)

    print("\n🧾 Session summary saved to:", out_file)
    print(json.dumps(summary, indent=2))


# -------------------------------------------------
# CLI ENTRY (TEMPORARY, FOR TESTING)
# -------------------------------------------------
if __name__ == "__main__":
    memory_session(level=1)

