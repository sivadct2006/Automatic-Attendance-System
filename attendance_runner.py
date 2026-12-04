import json
import os
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog

from Capture import record
from database.attendance_db import (
    get_time_slot,
    is_attendance_open,
    attendance_exists,
    save_pending_attendance,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STUDENT_NAMES_FILE = os.path.join(BASE_DIR, 'student_names.json')


def load_names():
    try:
        with open(STUDENT_NAMES_FILE, 'r', encoding='utf-8') as file:
            data = json.load(file)
        return {str(k).strip().upper(): str(v).strip() for k, v in data.items()}
    except Exception:
        return {}


def format_time_slot():
    start_value, end_value = get_time_slot()
    return (
        start_value.strftime('%I:%M %p'),
        end_value.strftime('%I:%M %p')
    )


def run_attendance(parent=None, subject=None, period=None):
    """Run the complete attendance flow and save a new recognition as PENDING."""

    start_text, end_text = format_time_slot()

    # 1. TIME CHECK -- camera must not open outside the slot.
    if not is_attendance_open():
        messagebox.showwarning(
            'Attendance Closed',
            f'Attendance is currently closed.\n\n'
            f'Allowed time: {start_text} - {end_text}',
            parent=parent,
        )
        return None

    # 2. SUBJECT / PERIOD
    if subject is None:
        subject = simpledialog.askstring(
            'Subject',
            'Enter subject:',
            parent=parent,
        )

    if not subject:
        return None

    if period is None:
        period = simpledialog.askinteger(
            'Period',
            'Enter period (1-8):',
            minvalue=1,
            maxvalue=8,
            parent=parent,
        )

    if period is None:
        return None

    subject = str(subject).strip()
    period = str(period).strip()

    if not subject or not period:
        return None

    # 3. OPEN CAMERA. Capture only recognizes the face here;
    #    it does not write CSV because approval is required.
    names = load_names()

    try:
        result = record(
            subject,
            period,
            names,
            mark_csv=False,
        )
    except Exception as e:
        messagebox.showerror(
            'Camera Error',
            f'Could not start face recognition.\n\n{e}',
            parent=parent,
        )
        return None

    if not result:
        return None

    roll_no = str(result.get('roll_no', '')).strip().upper()

    if not roll_no:
        messagebox.showwarning(
            'Unknown Face',
            'The face was detected but no registered student matched it.\n\n'
            'Attendance was not created.',
            parent=parent,
        )
        return None

    student_name = names.get(roll_no, 'Unknown Student')

    # 4. DUPLICATE CHECK
    if attendance_exists(roll_no, subject, period):
        messagebox.showwarning(
            'Already Marked',
            f'Attendance is already marked for today.\n\n'
            f'Name    : {student_name}\n'
            f'Roll No : {roll_no}\n'
            f'Subject : {subject}\n'
            f'Period  : {period}',
            parent=parent,
        )
        return {
            'roll_no': roll_no,
            'name': student_name,
            'subject': subject,
            'period': period,
            'status': 'DUPLICATE',
        }

    # 5. SAVE AS PENDING
    success, message = save_pending_attendance(
        roll_no,
        subject,
        period,
    )

    if not success:
        messagebox.showerror(
            'Attendance Error',
            message,
            parent=parent,
        )
        return None

    now = datetime.now()

    messagebox.showinfo(
        'Attendance Pending',
        f'Student identified successfully.\n\n'
        f'Name    : {student_name}\n'
        f'Roll No : {roll_no}\n'
        f'Subject : {subject}\n'
        f'Period  : {period}\n'
        f'Time    : {now.strftime("%I:%M:%S %p")}\n\n'
        'Status: PENDING\n\n'
        'Faculty approval is required.',
        parent=parent,
    )

    return {
        'roll_no': roll_no,
        'name': student_name,
        'subject': subject,
        'period': period,
        'status': 'PENDING',
        'time': now.strftime('%H:%M:%S'),
        'date': now.strftime('%d-%m-%Y'),
    }
