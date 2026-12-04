import face_recognition
import cv2
import os
import numpy as np
import json
import csv
from datetime import datetime
from tkinter import messagebox


# =========================================================
# PATHS
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

ENCODING_FILE = os.path.join(
    BASE_DIR,
    "Training_ Finding encodings",
    "encodings.json"
)

ROLL_FILE = os.path.join(
    BASE_DIR,
    "Roll_Numbers.json"
)

ATTENDANCE_FILE = os.path.join(
    BASE_DIR,
    "Attendance.csv"
)


# =========================================================
# RECORD ATTENDANCE
# =========================================================

def record(subject, period, name_dict=None, mark_csv=True):

    if name_dict is None:
        name_dict = {}

    print("\n========================================")
    print("       AUTOMATED ATTENDANCE SYSTEM")
    print("========================================")

    # =====================================================
    # LOAD ENCODINGS
    # =====================================================

    try:

        with open(
            ENCODING_FILE,
            "r"
        ) as file:

            faces_encodings = json.load(file)

    except Exception as e:

        messagebox.showerror(
            "Error",
            f"Cannot load encodings.json\n\n{e}"
        )

        return None

    faces_encodings = [
        np.array(encoding)
        for encoding in faces_encodings
    ]

    print(
        "Encodings loaded:",
        len(faces_encodings)
    )


    # =====================================================
    # LOAD ROLL NUMBERS
    # =====================================================

    try:

        with open(
            ROLL_FILE,
            "r"
        ) as file:

            face_names = json.load(file)

    except Exception as e:

        messagebox.showerror(
            "Error",
            f"Cannot load Roll_Numbers.json\n\n{e}"
        )

        return None

    print(
        "Roll numbers loaded:",
        face_names
    )


    # =====================================================
    # CHECK ENCODING COUNT
    # =====================================================

    if len(faces_encodings) == 0:

        messagebox.showerror(
            "Error",
            "No face encodings found.\n"
            "Please run Finding_encodings.py first."
        )

        return None


    if len(faces_encodings) != len(face_names):

        messagebox.showerror(
            "Error",
            "Number of face encodings and roll numbers "
            "does not match.\n\n"
            f"encodings.json has {len(faces_encodings)} entries, "
            f"Roll_Numbers.json has {len(face_names)} entries.\n\n"
            "This usually means the two files are out of sync "
            "with the photos in the 'faces' folder.\n\n"
            "Fix: delete both encodings.json and Roll_Numbers.json, "
            "then re-run Finding_encodings.py to rebuild them "
            "from the current photos."
        )

        return None


    # =====================================================
    # CREATE ATTENDANCE CSV IF REQUIRED
    # =====================================================

    if not os.path.exists(
        ATTENDANCE_FILE
    ):

        with open(
            ATTENDANCE_FILE,
            "w",
            newline=""
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Roll NO",
                "Subject",
                "Period",
                "Time",
                "Date"
            ])


    # =====================================================
    # MARK ATTENDANCE
    # =====================================================

    def mark_attendance(roll_no):

        now = datetime.now()

        current_time = now.strftime(
            "%H:%M:%S"
        )

        current_date = now.strftime(
            "%d-%m-%Y"
        )


        # -----------------------------------------------
        # READ EXISTING RECORDS
        # -----------------------------------------------

        records = []

        try:

            with open(
                ATTENDANCE_FILE,
                "r",
                newline=""
            ) as file:

                reader = csv.reader(file)

                records = list(reader)

        except Exception:
            records = []


        # -----------------------------------------------
        # CHECK DUPLICATE
        #
        # Same:
        # Roll Number
        # Subject
        # Period
        # Date
        #
        # is considered duplicate.
        # -----------------------------------------------

        for row in records[1:]:

            if len(row) >= 5:

                old_roll = row[0].strip()
                old_subject = row[1].strip()
                old_period = row[2].strip()
                old_date = row[4].strip()

                if (
                    old_roll == roll_no
                    and old_subject == subject
                    and old_period == period
                    and old_date == current_date
                ):

                    student_name = name_dict.get(
                        roll_no,
                        "Unknown Student"
                    )

                    messagebox.showwarning(
                        "Already Marked",
                        "Attendance already marked!\n\n"
                        f"Name    : {student_name}\n"
                        f"Roll No : {roll_no}\n"
                        f"Subject : {subject}\n"
                        f"Period  : {period}\n"
                        f"Date    : {current_date}"
                    )

                    return False


        # -----------------------------------------------
        # WRITE NEW ATTENDANCE
        # -----------------------------------------------

        with open(
            ATTENDANCE_FILE,
            "a",
            newline=""
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                roll_no,
                subject,
                period,
                current_time,
                current_date
            ])


        print("\n========================================")
        print("ATTENDANCE MARKED")
        print("Roll No :", roll_no)
        print("Subject :", subject)
        print("Period  :", period)
        print("Time    :", current_time)
        print("Date    :", current_date)
        print("========================================")


        return True


    # =====================================================
    # OPEN CAMERA
    # =====================================================

    # How strict face matching is. face_recognition compares faces
    # using a "distance" score: 0.0 = identical, higher = less alike.
    # The library's own default tolerance is 0.6, which is quite
    # loose and lets random strangers get matched to a student by
    # mistake. 0.45 is noticeably stricter and cuts down false
    # positives a lot. If REAL students start getting rejected as
    # "unknown" too often, raise this slightly (e.g. 0.50); if
    # strangers still get matched, lower it further (e.g. 0.40).
    RECOGNITION_THRESHOLD = 0.45

    # How much the camera frame is shrunk before face detection.
    # Smaller = faster but detects faces less reliably, especially
    # if the student isn't very close to the camera. 0.50 (half size)
    # was too aggressive and was causing faces to go undetected.
    RESIZE_SCALE = 0.75

    capture = cv2.VideoCapture(0)

    if not capture.isOpened():

        messagebox.showerror(
            "Camera Error",
            "Camera could not be opened."
        )

        return None


    print("\nCamera opened successfully.")
    print("Show your face clearly.")
    print("Press ESC to exit.\n")


    recognized_roll = None
    attendance_marked = False


    # =====================================================
    # CAMERA LOOP
    # =====================================================

    while True:

        ret, frame = capture.read()

        if not ret:

            print(
                "Could not read camera frame."
            )

            break


        # -----------------------------------------------
        # Resize for faster processing
        # -----------------------------------------------

        small_frame = cv2.resize(
            frame,
            (0, 0),
            fx=RESIZE_SCALE,
            fy=RESIZE_SCALE
        )


        # BGR -> RGB

        rgb_small_frame = cv2.cvtColor(
            small_frame,
            cv2.COLOR_BGR2RGB
        )


        # -----------------------------------------------
        # FIND FACES
        # -----------------------------------------------

        face_locations = face_recognition.face_locations(
            rgb_small_frame,
            model="hog"
        )


        print(
            "Faces detected:",
            len(face_locations)
        )


        # -----------------------------------------------
        # FIND FACE ENCODINGS
        # -----------------------------------------------

        face_encodings = face_recognition.face_encodings(
            rgb_small_frame,
            face_locations
        )


        # -----------------------------------------------
        # RECOGNITION
        # -----------------------------------------------

        for face_encoding, face_location in zip(
            face_encodings,
            face_locations
        ):

            face_distances = face_recognition.face_distance(
                faces_encodings,
                face_encoding
            )


            best_match_index = np.argmin(
                face_distances
            )


            best_distance = face_distances[
                best_match_index
            ]


            print(
                "Best face distance:",
                round(best_distance, 4)
            )


            # Scale the face box back up to full-frame coordinates,
            # since detection ran on the shrunk RESIZE_SCALE frame.
            top, right, bottom, left = face_location

            top = int(top / RESIZE_SCALE)
            right = int(right / RESIZE_SCALE)
            bottom = int(bottom / RESIZE_SCALE)
            left = int(left / RESIZE_SCALE)


            # =================================================
            # FACE RECOGNITION THRESHOLD
            # =================================================

            if best_distance <= RECOGNITION_THRESHOLD:

                recognized_roll = face_names[
                    best_match_index
                ]

                student_name = name_dict.get(
                    recognized_roll,
                    recognized_roll
                )


                print(
                    "FACE RECOGNIZED:",
                    recognized_roll
                )


                # Green box + name for a recognized student.
                cv2.rectangle(
                    frame,
                    (left, top),
                    (right, bottom),
                    (0, 255, 0),
                    2
                )

                cv2.putText(
                    frame,
                    student_name,
                    (left, top - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )


                # -----------------------------------------
                # MARK ATTENDANCE
                # -----------------------------------------

                if mark_csv:
                    attendance_marked = mark_attendance(
                        recognized_roll
                    )
                else:
                    # The caller will save this recognition as PENDING
                    # in MySQL after duplicate checking.
                    attendance_marked = False


                # -----------------------------------------
                # STOP CAMERA IMMEDIATELY
                # -----------------------------------------

                break


            else:

                print(
                    "FACE NOT RECOGNIZED",
                    "(closest distance:",
                    round(best_distance, 4),
                    "- above threshold",
                    RECOGNITION_THRESHOLD,
                    ")"
                )


                # Red box + "Unknown" so it's visually obvious the
                # camera IS detecting a face but doesn't recognize
                # it, instead of silently doing nothing.
                cv2.rectangle(
                    frame,
                    (left, top),
                    (right, bottom),
                    (0, 0, 255),
                    2
                )

                cv2.putText(
                    frame,
                    "Unknown",
                    (left, top - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2
                )


        # -----------------------------------------------
        # DISPLAY CAMERA
        # -----------------------------------------------

        cv2.putText(
            frame,
            "Looking for face...",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )


        cv2.imshow(
            "Face Recognition - Press ESC",
            frame
        )


        # -----------------------------------------------
        # STOP IF RECOGNIZED
        # -----------------------------------------------

        if recognized_roll is not None:

            break


        # -----------------------------------------------
        # ESC
        # -----------------------------------------------

        key = cv2.waitKey(1)

        if key == 27:

            print(
                "ESC pressed"
            )

            break


    # =====================================================
    # CLOSE CAMERA
    # =====================================================

    capture.release()

    cv2.destroyAllWindows()


    print("\nCamera closed.")


    # =====================================================
    # RETURN RESULT TO GUI
    # =====================================================

    if recognized_roll is not None:

        return {
            "roll_no": recognized_roll,
            "marked": attendance_marked,
            "subject": subject,
            "period": period
        }


    return None