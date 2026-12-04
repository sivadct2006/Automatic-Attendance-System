import face_recognition
import os
import json


# =========================================================
# PATHS
# =========================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)


FACES_FOLDER = os.path.join(
    BASE_DIR,
    "Training_ Finding encodings",
    "faces"
)


ENCODINGS_FILE = os.path.join(
    BASE_DIR,
    "Training_ Finding encodings",
    "encodings.json"
)


ROLL_FILE = os.path.join(
    BASE_DIR,
    "Roll_Numbers.json"
)


# Create faces folder
os.makedirs(
    FACES_FOLDER,
    exist_ok=True
)


# =========================================================
# START
# =========================================================

print()
print("========================================")
print("       FACE ENCODING TRAINING")
print("========================================")

print()
print("Faces folder:")
print(FACES_FOLDER)


valid_extensions = (
    ".jpg",
    ".jpeg",
    ".png"
)


files = [
    file
    for file in os.listdir(
        FACES_FOLDER
    )
    if file.lower().endswith(
        valid_extensions
    )
]


print()
print(
    "Images found:",
    len(files)
)


encodings = []
roll_numbers = []


# =========================================================
# PROCESS PHOTOS
# =========================================================

for filename in sorted(files):

    image_path = os.path.join(
        FACES_FOLDER,
        filename
    )


    roll_number = os.path.splitext(
        filename
    )[0]


    print()
    print(
        "Processing:",
        filename
    )


    image = face_recognition.load_image_file(
        image_path
    )


    face_locations = (
        face_recognition.face_locations(
            image,
            model="hog"
        )
    )


    print(
        "Faces detected:",
        len(face_locations)
    )


    if len(face_locations) == 0:

        print(
            "WARNING: No face found"
        )

        continue


    if len(face_locations) > 1:

        print(
            "WARNING: Multiple faces found."
        )

        print(
            "Using first face."
        )


    # num_jitters re-samples the face several times (slightly
    # shifted/rotated) and averages the encoding, giving a more
    # robust reference for that student. This only runs once per
    # student during training, so the extra time is worth it.
    face_encoding = (
        face_recognition.face_encodings(
            image,
            face_locations,
            num_jitters=5
        )[0]
    )


    encodings.append(
        face_encoding.tolist()
    )


    roll_numbers.append(
        roll_number
    )


    print(
        "Encoding created for:",
        roll_number
    )


# =========================================================
# SAVE ENCODINGS
# =========================================================

with open(
    ENCODINGS_FILE,
    "w"
) as file:

    json.dump(
        encodings,
        file
    )


# =========================================================
# SAVE ROLL NUMBERS
# =========================================================

with open(
    ROLL_FILE,
    "w"
) as file:

    json.dump(
        roll_numbers,
        file
    )


# =========================================================
# FINISHED
# =========================================================

print()
print("========================================")
print("       TRAINING COMPLETED")
print("========================================")

print()
print(
    "Total valid faces:",
    len(encodings)
)

print()
print(
    "Roll numbers:",
    roll_numbers
)

print()