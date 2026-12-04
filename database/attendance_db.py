from datetime import datetime, time,timedelta
from database.db_connection import get_connection

DEFAULT_START = time(9, 0)
DEFAULT_END = time(16, 10)
def normalize_time(value):
    if isinstance(value, timedelta):
        total_seconds = int(value.total_seconds()) % 86400
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return time(hours, minutes, seconds)

    return value

def _time_to_text(value):
    return value.strftime('%H:%M:%S')


def ensure_schema():
    connection = get_connection()
    if connection is None:
        return False, 'MySQL connection failed.'

    cursor = None
    try:
        cursor = connection.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS attendance_settings (
                id INT PRIMARY KEY,
                start_time TIME NOT NULL,
                end_time TIME NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    ON UPDATE CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            INSERT INTO attendance_settings (id, start_time, end_time)
            VALUES (1, '09:00:00', '16:10:00')
            ON DUPLICATE KEY UPDATE id = id
        ''')

        cursor.execute("SHOW COLUMNS FROM attendance LIKE 'status'")
        if cursor.fetchone() is None:
            cursor.execute("ALTER TABLE attendance ADD COLUMN status VARCHAR(20) DEFAULT 'PENDING'")

        connection.commit()
        return True, 'Attendance database is ready.'

    except Exception as e:
        connection.rollback()
        return False, str(e)
    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_time_slot():
    ok, _ = ensure_schema()
    if not ok:
        return DEFAULT_START, DEFAULT_END

    connection = get_connection()
    if connection is None:
        return DEFAULT_START, DEFAULT_END

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute('SELECT start_time, end_time FROM attendance_settings WHERE id = 1')
        row = cursor.fetchone()
        if not row:
            return DEFAULT_START, DEFAULT_END

        start_value, end_value = row

        start_value = normalize_time(start_value)
        end_value = normalize_time(end_value)

        return start_value, end_value
    except Exception:
        return DEFAULT_START, DEFAULT_END
    finally:
        if cursor:
            cursor.close()
        connection.close()


def set_time_slot(start_text, end_text):
    try:
        start_value = datetime.strptime(start_text, '%H:%M').time()
        end_value = datetime.strptime(end_text, '%H:%M').time()
    except ValueError:
        return False, 'Use time format HH:MM, for example 09:00 and 16:10.'

    if start_value >= end_value:
        return False, 'Start time must be earlier than end time.'

    ok, message = ensure_schema()
    if not ok:
        return False, message

    connection = get_connection()
    if connection is None:
        return False, 'MySQL connection failed.'

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute('''
            UPDATE attendance_settings
            SET start_time = %s, end_time = %s
            WHERE id = 1
        ''', (_time_to_text(start_value), _time_to_text(end_value)))
        connection.commit()
        return True, 'Attendance time slot updated successfully.'
    except Exception as e:
        connection.rollback()
        return False, str(e)
    finally:
        if cursor:
            cursor.close()
        connection.close()


def is_attendance_open(now=None):
    if now is None:
        now = datetime.now().time()

    start_value, end_value = get_time_slot()
    return start_value <= now <= end_value


def attendance_exists(roll_no, subject, period):
    ok, _ = ensure_schema()
    if not ok:
        return False

    connection = get_connection()
    if connection is None:
        return False

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute('''
            SELECT id
            FROM attendance
            WHERE roll_no = %s
              AND subject = %s
              AND period = %s
              AND attendance_date = CURDATE()
            LIMIT 1
        ''', (roll_no, subject, int(period)))
        return cursor.fetchone() is not None
    except Exception as e:
        print('Duplicate check error:', e)
        return False
    finally:
        if cursor:
            cursor.close()
        connection.close()


def save_pending_attendance(roll_no, subject, period):
    ok, message = ensure_schema()
    if not ok:
        return False, message

    if attendance_exists(roll_no, subject, period):
        return False, 'Attendance is already marked for this student, subject, period and date.'

    connection = get_connection()
    if connection is None:
        return False, 'MySQL connection failed.'

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute('''
            INSERT INTO attendance
            (roll_no, subject, period, attendance_date, attendance_time, status)
            VALUES (%s, %s, %s, CURDATE(), CURTIME(), 'PENDING')
        ''', (roll_no, subject, int(period)))
        connection.commit()
        return True, 'Attendance saved as PENDING.'
    except Exception as e:
        connection.rollback()
        return False, str(e)
    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_pending_attendance():
    ok, _ = ensure_schema()
    if not ok:
        return []

    connection = get_connection()
    if connection is None:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute('''
            SELECT a.id, a.roll_no, s.name, a.subject, a.period,
                   a.attendance_date, a.attendance_time, a.status
            FROM attendance a
            LEFT JOIN students s ON s.roll_no = a.roll_no
            WHERE a.status = 'PENDING'
            ORDER BY a.attendance_date DESC, a.attendance_time DESC
        ''')
        return cursor.fetchall()
    except Exception as e:
        print('Pending attendance error:', e)
        return []
    finally:
        if cursor:
            cursor.close()
        connection.close()


def update_attendance_status(attendance_id, status):
    if status not in ('APPROVED', 'REJECTED'):
        return False, 'Invalid attendance status.'

    ok, message = ensure_schema()
    if not ok:
        return False, message

    connection = get_connection()
    if connection is None:
        return False, 'MySQL connection failed.'

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute('''
            UPDATE attendance
            SET status = %s
            WHERE id = %s AND status = 'PENDING'
        ''', (status, attendance_id))

        if cursor.rowcount == 0:
            connection.rollback()
            return False, 'Pending attendance record was not found.'

        connection.commit()
        return True, f'Attendance {status.lower()} successfully.'
    except Exception as e:
        connection.rollback()
        return False, str(e)
    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_approved_attendance(roll_no):
    ok, _ = ensure_schema()
    if not ok:
        return []

    connection = get_connection()
    if connection is None:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute('''
            SELECT roll_no, subject, period, attendance_time,
                   attendance_date, status
            FROM attendance
            WHERE roll_no = %s AND status = 'APPROVED'
            ORDER BY attendance_date DESC, attendance_time DESC
        ''', (roll_no,))
        return cursor.fetchall()
    except Exception as e:
        print('Approved attendance error:', e)
        return []
    finally:
        if cursor:
            cursor.close()
        connection.close()
