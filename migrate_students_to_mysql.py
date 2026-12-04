import json
import os
import glob

from database.db_connection import get_connection


# =========================================================
# FILE LOCATIONS
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

STUDENT_JSON = os.path.join(
    BASE_DIR,
    "student_names.json"
)

FACES_DIR = os.path.join(
    BASE_DIR,
    "Training_ Finding encodings",
    "faces"
)


# =========================================================
# MAIN MIGRATION
# =========================================================

def migrate_students():

    print("=" * 60)
    print("STUDENT JSON -> MYSQL MIGRATION")
    print("=" * 60)

    # -----------------------------------------------------
    # Check JSON file
    # -----------------------------------------------------

    if not os.path.exists(STUDENT_JSON):
        print("\nERROR: student_names.json was not found.")
        print("Expected location:")
        print(STUDENT_JSON)
        return

    # -----------------------------------------------------
    # Read JSON
    # -----------------------------------------------------

    try:
        with open(STUDENT_JSON, "r", encoding="utf-8") as file:
            students = json.load(file)

    except Exception as e:
        print("\nERROR reading student_names.json:")
        print(e)
        return

    # -----------------------------------------------------
    # Validate JSON format
    # -----------------------------------------------------

    if not isinstance(students, dict):
        print("\nERROR:")
        print("student_names.json must contain:")
        print("{")
        print('    "ROLL_NUMBER": "STUDENT NAME"')
        print("}")
        return

    print(f"\nStudents found in JSON: {len(students)}")

    # -----------------------------------------------------
    # Connect to MySQL
    # -----------------------------------------------------

    connection = get_connection()

    if connection is None:
        print("\nERROR: Could not connect to MySQL.")
        return

    cursor = None

    added = 0
    skipped = 0
    failed = 0

    try:

        cursor = connection.cursor()

        # -------------------------------------------------
        # Process every student
        # -------------------------------------------------

        for roll_no, name in students.items():

            roll_no = str(roll_no).strip()
            name = str(name).strip()

            if not roll_no or not name:
                print("SKIPPED: Empty roll number or name")
                skipped += 1
                continue

            # -------------------------------------------------
            # Find existing face image WITHOUT changing it
            # -------------------------------------------------

            photo_path = ""

            possible_extensions = [
                ".jpg",
                ".jpeg",
                ".png",
                ".JPG",
                ".JPEG",
                ".PNG"
            ]

            for extension in possible_extensions:

                image_path = os.path.join(
                    FACES_DIR,
                    roll_no + extension
                )

                if os.path.exists(image_path):
                    photo_path = os.path.relpath(
                        image_path,
                        BASE_DIR
                    )
                    break

            # -------------------------------------------------
            # Insert ONLY if roll number doesn't already exist
            #
            # INSERT IGNORE means:
            # Existing MySQL student -> SKIP
            # New student -> INSERT
            #
            # It does NOT delete or modify existing data.
            # -------------------------------------------------

            query = """
                INSERT IGNORE INTO students
                (
                    roll_no,
                    name,
                    department,
                    year,
                    section,
                    email,
                    phone,
                    photo
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
            """

            values = (
                roll_no,
                name,
                "",
                "",
                "",
                "",
                "",
                photo_path
            )

            try:

                cursor.execute(query, values)

                if cursor.rowcount == 1:
                    print(f"ADDED   : {roll_no} -> {name}")
                    added += 1

                else:
                    print(f"EXISTS  : {roll_no} -> {name}")
                    skipped += 1

            except Exception as student_error:

                print(
                    f"FAILED  : {roll_no} -> {name}"
                )
                print(
                    f"         {student_error}"
                )

                failed += 1

        # -------------------------------------------------
        # Save changes
        # -------------------------------------------------

        connection.commit()

        print("\n" + "=" * 60)
        print("MIGRATION COMPLETED")
        print("=" * 60)

        print(f"JSON students : {len(students)}")
        print(f"Added to DB   : {added}")
        print(f"Already exist : {skipped}")
        print(f"Failed        : {failed}")

        print("\nIMPORTANT:")
        print("Your existing face-recognition files were NOT changed.")
        print("No images were deleted.")
        print("No encodings were deleted.")
        print("No Attendance.csv data was deleted.")

    except Exception as e:

        print("\nERROR during migration:")
        print(e)

        # -------------------------------------------------
        # Safety rollback
        # -------------------------------------------------

        connection.rollback()

        print("\nDatabase changes from this transaction were rolled back.")

    finally:

        if cursor:
            cursor.close()

        connection.close()


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    migrate_students()