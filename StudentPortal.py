"""
StudentPortal.py

Launched by Login.py after a successful student login, with the
student's roll number passed as a command-line argument. Shows only
that student's own attendance rows from Attendance.csv -- never
anyone else's -- and is read-only (no camera, no editing).
"""

import tkinter as tk
from tkinter import ttk
import csv
import os
import json
import sys
import subprocess
from collections import Counter

from database.attendance_db import get_approved_attendance


BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

ATTENDANCE_FILE = os.path.join(
    BASE_DIR,
    "Attendance.csv"
)

STUDENT_NAMES_FILE = os.path.join(
    BASE_DIR,
    "student_names.json"
)


# =========================================================
# WHICH STUDENT IS THIS?
# =========================================================

if len(sys.argv) < 2:

    print(
        "StudentPortal.py should be launched via Login.py "
        "(no roll number was provided)."
    )

    sys.exit(1)

ROLL_NO = sys.argv[1].strip()


def load_student_names():

    if not os.path.exists(STUDENT_NAMES_FILE):

        return {}

    try:

        with open(
            STUDENT_NAMES_FILE,
            "r"
        ) as file:

            return json.load(file)

    except Exception:

        return {}


name_dict = load_student_names()

STUDENT_NAME = name_dict.get(
    ROLL_NO,
    "Unknown Student"
)


# =========================================================
# WINDOW
# =========================================================

window = tk.Tk()

window.title(
    "Student Attendance Portal"
)

window.geometry(
    "900x650"
)

window.minsize(
    700,
    500
)

window.configure(
    bg="light steel blue"
)


# =========================================================
# LOGOUT
# =========================================================

def logout():

    subprocess.Popen(
        [sys.executable, "Login.py"],
        cwd=BASE_DIR
    )

    window.destroy()


# =========================================================
# HEADER
# =========================================================

header_frame = tk.Frame(window, bg="light steel blue")
header_frame.pack(fill="x", padx=20, pady=(20, 5))

tk.Label(
    header_frame,
    text="STUDENT ATTENDANCE PORTAL",
    font=("Arial", 22, "bold"),
    bg="light steel blue"
).pack(side="left")

tk.Button(
    header_frame,
    text="LOGOUT",
    font=("Arial", 11, "bold"),
    bg="salmon",
    command=logout
).pack(side="right")


info_frame = tk.Frame(
    window,
    bg="#34dbeb",
    relief="solid",
    borderwidth=3
)
info_frame.pack(fill="x", padx=20, pady=10)

tk.Label(
    info_frame,
    text=f"Name    : {STUDENT_NAME}\nRoll No : {ROLL_NO}",
    font=("Arial", 14, "bold"),
    bg="#34dbeb",
    justify="left",
    anchor="w"
).pack(fill="x", padx=15, pady=10)


# =========================================================
# SUMMARY (subject-wise attended count)
# =========================================================

summary_label = tk.Label(
    window,
    text="",
    font=("Arial", 12),
    bg="light steel blue",
    justify="left",
    anchor="w"
)
summary_label.pack(fill="x", padx=20, pady=(0, 10))


# =========================================================
# TABLE (this student's rows only)
# =========================================================

table_frame = tk.Frame(window, bg="light steel blue")
table_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

columns = ("No.", "Subject", "Period", "Time", "Date")

tree = ttk.Treeview(
    table_frame,
    columns=columns,
    show="headings"
)

for col in columns:

    tree.heading(col, text=col)
    tree.column(col, anchor="center", width=140)

tree_scrollbar = ttk.Scrollbar(
    table_frame,
    orient="vertical",
    command=tree.yview
)

tree.configure(yscrollcommand=tree_scrollbar.set)

tree.pack(side="left", fill="both", expand=True)
tree_scrollbar.pack(side="right", fill="y")


# =========================================================
# LOAD RECORDS FOR THIS STUDENT ONLY
# =========================================================

def load_my_records():

    for row_id in tree.get_children():
        tree.delete(row_id)

    # Students can see only FACULTY-APPROVED attendance from MySQL.
    my_rows = get_approved_attendance(ROLL_NO)

    if not my_rows:
        summary_label.config(
            text="No approved attendance records found for you yet."
        )
        return

    for number, row in enumerate(my_rows, 1):
        tree.insert(
            "",
            "end",
            values=(
                number,
                row.get("subject", ""),
                row.get("period", ""),
                str(row.get("attendance_time", "")),
                str(row.get("attendance_date", "")),
            )
        )

    subject_counts = Counter(
        row.get("subject", "") for row in my_rows
    )

    summary_text = "Approved classes -- "
    summary_text += "   |   ".join(
        f"{subject}: {count}"
        for subject, count in subject_counts.items()
    )
    summary_text += f"   |   TOTAL: {len(my_rows)}"

    summary_label.config(text=summary_text)


tk.Button(
    window,
    text="REFRESH",
    font=("Arial", 11, "bold"),
    bg="orange",
    command=load_my_records
).pack(pady=(0, 15))


load_my_records()

window.mainloop()
