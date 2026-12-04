from database.db_connection import get_connection


def add_student(
    roll_no,
    name,
    department="",
    year="",
    section="",
    email="",
    phone="",
    photo=""
):
    connection = get_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = None

    try:
        cursor = connection.cursor()

        query = """
        INSERT INTO students
        (roll_no, name, department, year, section, email, phone, photo)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            roll_no,
            name,
            department,
            year,
            section,
            email,
            phone,
            photo
        )

        cursor.execute(query, values)
        connection.commit()

        return True, "Student added successfully."

    except Exception as e:
        connection.rollback()
        return False, str(e)

    finally:
        if cursor:
            cursor.close()

        connection.close()


def get_all_students():
    connection = get_connection()

    if connection is None:
        return []

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM students
            ORDER BY id DESC
        """)

        return cursor.fetchall()

    except Exception as e:
        print("Error:", e)
        return []

    finally:
        if cursor:
            cursor.close()

        connection.close()


# =====================================================
# DELETE STUDENT
# =====================================================

def delete_student(roll_no):

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = None

    try:
        cursor = connection.cursor()

        # -------------------------------------------------
        # DELETE ATTENDANCE RECORDS FIRST
        # -------------------------------------------------

        cursor.execute(
            """
            DELETE FROM attendance
            WHERE roll_no = %s
            """,
            (roll_no,)
        )

        # -------------------------------------------------
        # DELETE STUDENT
        # -------------------------------------------------

        cursor.execute(
            """
            DELETE FROM students
            WHERE roll_no = %s
            """,
            (roll_no,)
        )

        # Check whether student existed
        if cursor.rowcount == 0:

            connection.rollback()

            return False, "Student not found in MySQL."

        # -------------------------------------------------
        # SAVE CHANGES
        # -------------------------------------------------

        connection.commit()

        return True, "Student deleted successfully."

    except Exception as e:

        connection.rollback()

        return False, str(e)

    finally:

        if cursor:
            cursor.close()

        connection.close()