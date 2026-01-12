import os
import json
from collections import defaultdict

BASE_DIR = "test_output"
OUTPUT_FILE = "metadata.json"


def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


def build_metadata():
    metadata = defaultdict(lambda: {
        "total_images": 0,
        "images": set()
    })

    json_files = [f for f in os.listdir(BASE_DIR) if f.endswith(".json")]

    for jf in json_files:
        jp = os.path.join(BASE_DIR, jf)

        try:
            data = load_json(jp)
        except Exception as e:
            print(f"⚠️ Failed to read {jf}: {e}")
            continue

        image_name = data.get("image_name", jf.replace(".json", ""))

        # collect unique persons per image
        persons_in_image = set()

        for face in data.get("faces", []):
            name = face.get("name")
            if name:
                persons_in_image.add(name)

        # update metadata
        for person in persons_in_image:
            metadata[person]["images"].add(image_name)

    # finalize counts + convert sets to lists
    final_metadata = {}
    for person, info in metadata.items():
        final_metadata[person] = {
            "total_images": len(info["images"]),
            "images": sorted(list(info["images"]))
        }

    return final_metadata


def save_metadata(data):
    with open(OUTPUT_FILE, "w") as f:
        json.dump(data, f, indent=4)


if __name__ == "__main__":
    metadata = build_metadata()
    save_metadata(metadata)
    print(f"✅ Metadata written to {OUTPUT_FILE}")

