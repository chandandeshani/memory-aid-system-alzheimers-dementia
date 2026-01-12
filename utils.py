from PIL import Image, ImageDraw
import json

def load_metadata(json_path):
    with open(json_path, "r") as f:
        return json.load(f)

def compute_safe_crop(faces, img_w, img_h, padding=80):
    x1 = min(face["coordinates"]["x1"] for face in faces)
    y1 = min(face["coordinates"]["y1"] for face in faces)
    x2 = max(face["coordinates"]["x2"] for face in faces)
    y2 = max(face["coordinates"]["y2"] for face in faces)

    x1 = max(0, x1 - padding)
    y1 = max(0, y1 - padding)
    x2 = min(img_w, x2 + padding)
    y2 = min(img_h, y2 + padding)

    return x1, y1, x2, y2

def smart_crop_and_resize(image_path, faces, max_width=900):
    img = Image.open(image_path).convert("RGB")
    orig_w, orig_h = img.size

    # 1. Face-aware crop
    crop_box = compute_safe_crop(faces, orig_w, orig_h)
    img = img.crop(crop_box)

    crop_x1, crop_y1, _, _ = crop_box

    # 2. Adjust face coordinates after crop
    cropped_faces = []
    for face in faces:
        c = face["coordinates"]
        cropped_faces.append({
            "name": face["name"],
            "coordinates": {
                "x1": c["x1"] - crop_x1,
                "y1": c["y1"] - crop_y1,
                "x2": c["x2"] - crop_x1,
                "y2": c["y2"] - crop_y1,
            }
        })

    # 3. Resize to fit screen width
    w, h = img.size
    if w > max_width:
        scale = max_width / w
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

        scaled_faces = []
        for face in cropped_faces:
            c = face["coordinates"]
            scaled_faces.append({
                "name": face["name"],
                "coordinates": {
                    "x1": int(c["x1"] * scale),
                    "y1": int(c["y1"] * scale),
                    "x2": int(c["x2"] * scale),
                    "y2": int(c["y2"] * scale),
                }
            })
        return img, scaled_faces

    return img, cropped_faces

def draw_faces(img, faces):
    draw = ImageDraw.Draw(img)
    for face in faces:
        c = face["coordinates"]
        draw.rectangle(
            [(c["x1"], c["y1"]), (c["x2"], c["y2"])],
            outline="red",
            width=3
        )
    return img

def point_inside_box(x, y, box):
    return (
        box["x1"] <= x <= box["x2"] and
        box["y1"] <= y <= box["y2"]
    )

