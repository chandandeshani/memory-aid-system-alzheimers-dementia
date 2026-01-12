import json
import random
import os

EVAL_FILE = "evaluation.json"
METADATA_FILE = "metadata.json"
BASE_DIR = "test_output"


def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


def select_person_weighted(person_accuracy):
    persons = []
    weights = []

    for person, score in person_accuracy.items():
        weight = max(1.0 - score, 0.05)  # safety floor
        persons.append(person)
        weights.append(weight)

    chosen_person = random.choices(persons, weights=weights, k=1)[0]
    return chosen_person


def select_image_for_person(person, metadata):
    person_data = metadata.get(person)

    if not person_data or not person_data["images"]:
        return None

    return random.choice(person_data["images"])


def main():
    # ----------------------------
    # LOAD FILES
    # ----------------------------
    evaluation = load_json(EVAL_FILE)
    metadata = load_json(METADATA_FILE)

    person_accuracy = evaluation.get("person_accuracy", {})

    if not person_accuracy:
        raise RuntimeError("No person accuracy data found")

    # ----------------------------
    # SELECT PERSON (WEIGHTED)
    # ----------------------------
    chosen_person = select_person_weighted(person_accuracy)

    # ----------------------------
    # SELECT IMAGE
    # ----------------------------
    chosen_image = select_image_for_person(chosen_person, metadata)

    if chosen_image is None:
        raise RuntimeError(f"No images found for {chosen_person}")

    # ----------------------------
    # OUTPUT
    # ----------------------------
    print("🎯 Selected person :", chosen_person)
    print("🖼️  Selected image :", chosen_image)

    return chosen_person, chosen_image


if __name__ == "__main__":
    main()

