"""Main entry screen for the Automated Attendance System.

The first screen intentionally contains three separate actions:
    1. Faculty Login
    2. Student Login
    3. Take Attendance

TAKE ATTENDANCE is independent of login selection. It checks the
attendance time slot first, then opens the existing face-recognition
camera. A recognized attendance is stored as PENDING in MySQL and
must be approved by faculty.
"""

import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

import auth
from attendance_runner import run_attendance

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BG = "light steel blue"


def launch_faculty_dashboard():
    subprocess.Popen(
        [sys.executable, "GUI.py"],
        cwd=BASE_DIR,
    )
    window.destroy()


def launch_student_portal(roll_no):
    subprocess.Popen(
        [sys.executable, "StudentPortal.py", roll_no],
        cwd=BASE_DIR,
    )
    window.destroy()


def faculty_login_dialog():
    dialog = tk.Toplevel(window)
    dialog.title("Faculty Login")
    dialog.geometry("420x330")
    dialog.resizable(False, False)
    dialog.configure(bg=BG)
    dialog.transient(window)
    dialog.grab_set()

    tk.Label(
        dialog,
        text="FACULTY LOGIN",
        font=("Arial", 20, "bold"),
        bg=BG,
    ).pack(pady=(25, 20))

    tk.Label(dialog, text="Username:", font=("Arial", 11, "bold"), bg=BG).pack(anchor="w", padx=40)
    username_entry = tk.Entry(dialog, font=("Arial", 12))
    username_entry.pack(fill="x", padx=40, pady=6)

    tk.Label(dialog, text="Password:", font=("Arial", 11, "bold"), bg=BG).pack(anchor="w", padx=40)
    password_entry = tk.Entry(dialog, font=("Arial", 12), show="*")
    password_entry.pack(fill="x", padx=40, pady=6)

    def login():
        username = username_entry.get().strip()
        password = password_entry.get()

        if not username or not password:
            messagebox.showwarning("Missing Details", "Enter username and password.", parent=dialog)
            return

        if auth.authenticate_faculty(username, password):
            dialog.destroy()
            launch_faculty_dashboard()
        else:
            messagebox.showerror("Login Failed", "Incorrect faculty username or password.", parent=dialog)

    tk.Button(
        dialog,
        text="FACULTY LOGIN",
        font=("Arial", 12, "bold"),
        bg="orange",
        command=login,
    ).pack(fill="x", padx=40, pady=(15, 5))

    tk.Button(
        dialog,
        text="Create Faculty Account",
        font=("Arial", 9, "underline"),
        bg=BG,
        relief="flat",
        fg="#1a4fa0",
        command=lambda: faculty_register_dialog(dialog),
    ).pack(pady=5)

    password_entry.bind("<Return>", lambda event: login())
    username_entry.focus_set()


def student_login_dialog():
    dialog = tk.Toplevel(window)
    dialog.title("Student Login")
    dialog.geometry("420x330")
    dialog.resizable(False, False)
    dialog.configure(bg=BG)
    dialog.transient(window)
    dialog.grab_set()

    tk.Label(
        dialog,
        text="STUDENT LOGIN",
        font=("Arial", 20, "bold"),
        bg=BG,
    ).pack(pady=(25, 20))

    tk.Label(dialog, text="Roll Number:", font=("Arial", 11, "bold"), bg=BG).pack(anchor="w", padx=40)
    roll_entry = tk.Entry(dialog, font=("Arial", 12))
    roll_entry.pack(fill="x", padx=40, pady=6)

    tk.Label(dialog, text="Password:", font=("Arial", 11, "bold"), bg=BG).pack(anchor="w", padx=40)
    password_entry = tk.Entry(dialog, font=("Arial", 12), show="*")
    password_entry.pack(fill="x", padx=40, pady=6)

    def login():
        roll_no = roll_entry.get().strip()
        password = password_entry.get()

        if not roll_no or not password:
            messagebox.showwarning("Missing Details", "Enter roll number and password.", parent=dialog)
            return

        if auth.authenticate_student(roll_no, password):
            dialog.destroy()
            launch_student_portal(roll_no)
        else:
            messagebox.showerror("Login Failed", "Incorrect roll number or password.", parent=dialog)

    tk.Button(
        dialog,
        text="STUDENT LOGIN",
        font=("Arial", 12, "bold"),
        bg="light green",
        command=login,
    ).pack(fill="x", padx=40, pady=(15, 5))

    tk.Button(
        dialog,
        text="Create Student Account",
        font=("Arial", 9, "underline"),
        bg=BG,
        relief="flat",
        fg="#1a4fa0",
        command=lambda: student_register_dialog(dialog),
    ).pack(pady=5)

    password_entry.bind("<Return>", lambda event: login())
    roll_entry.focus_set()


def student_register_dialog(parent):
    dialog = tk.Toplevel(parent)
    dialog.title("Student Registration")
    dialog.geometry("420x430")
    dialog.configure(bg=BG)
    dialog.transient(parent)
    dialog.grab_set()

    entries = {}
    fields = [
        ("Roll Number:", "roll"),
        ("Full Name:", "name"),
        ("Password:", "password"),
        ("Confirm Password:", "confirm"),
    ]

    tk.Label(dialog, text="CREATE STUDENT ACCOUNT", font=("Arial", 16, "bold"), bg=BG).pack(pady=20)

    for label_text, key in fields:
        tk.Label(dialog, text=label_text, font=("Arial", 10, "bold"), bg=BG).pack(anchor="w", padx=35)
        entry = tk.Entry(dialog, font=("Arial", 12), show="*" if key in ("password", "confirm") else "")
        entry.pack(fill="x", padx=35, pady=5)
        entries[key] = entry

    def submit():
        roll = entries["roll"].get().strip()
        name = entries["name"].get().strip()
        password = entries["password"].get()
        confirm = entries["confirm"].get()

        if password != confirm:
            messagebox.showerror("Error", "Passwords do not match.", parent=dialog)
            return

        success, message = auth.register_student(roll, password, name)
        if success:
            messagebox.showinfo("Success", message, parent=dialog)
            dialog.destroy()
        else:
            messagebox.showerror("Error", message, parent=dialog)

    tk.Button(dialog, text="CREATE ACCOUNT", font=("Arial", 12, "bold"), bg="light green", command=submit).pack(pady=15)


def faculty_register_dialog(parent):
    dialog = tk.Toplevel(parent)
    dialog.title("Faculty Registration")
    dialog.geometry("420x430")
    dialog.configure(bg=BG)
    dialog.transient(parent)
    dialog.grab_set()

    entries = {}
    fields = [
        ("Username:", "username"),
        ("Full Name:", "name"),
        ("Password:", "password"),
        ("Confirm Password:", "confirm"),
    ]

    tk.Label(dialog, text="CREATE FACULTY ACCOUNT", font=("Arial", 16, "bold"), bg=BG).pack(pady=20)

    for label_text, key in fields:
        tk.Label(dialog, text=label_text, font=("Arial", 10, "bold"), bg=BG).pack(anchor="w", padx=35)
        entry = tk.Entry(dialog, font=("Arial", 12), show="*" if key in ("password", "confirm") else "")
        entry.pack(fill="x", padx=35, pady=5)
        entries[key] = entry

    def submit():
        username = entries["username"].get().strip()
        name = entries["name"].get().strip()
        password = entries["password"].get()
        confirm = entries["confirm"].get()

        if password != confirm:
            messagebox.showerror("Error", "Passwords do not match.", parent=dialog)
            return

        success, message = auth.register_faculty(username, password, name)
        if success:
            messagebox.showinfo("Success", message, parent=dialog)
            dialog.destroy()
        else:
            messagebox.showerror("Error", message, parent=dialog)

    tk.Button(dialog, text="CREATE ACCOUNT", font=("Arial", 12, "bold"), bg="orange", command=submit).pack(pady=15)


def direct_take_attendance():
    run_attendance(parent=window)


# =========================================================
# LOGIN SELECTION WINDOW
# =========================================================

window = tk.Tk()
window.title("Automated Attendance System")
window.geometry("560x600")
window.resizable(False, False)
window.configure(bg=BG)

frame = tk.Frame(window, bg=BG)
frame.pack(fill="both", expand=True, padx=45, pady=35)

tk.Label(
    frame,
    text="AUTOMATED ATTENDANCE SYSTEM",
    font=("Arial", 22, "bold"),
    bg=BG,
).pack(pady=(15, 8))

tk.Label(
    frame,
    text="LOGIN SELECTION",
    font=("Arial", 16, "bold"),
    bg=BG,
).pack(pady=(5, 35))


def main_button(text, command, bg, fg="black"):
    return tk.Button(
        frame,
        text=text,
        font=("Arial", 14, "bold"),
        width=28,
        height=2,
        bg=bg,
        fg=fg,
        relief="solid",
        borderwidth=2,
        command=command,
    )

main_button("FACULTY LOGIN", faculty_login_dialog, "orange").pack(pady=10)
main_button("STUDENT LOGIN", student_login_dialog, "light green").pack(pady=10)
main_button("TAKE ATTENDANCE", direct_take_attendance, "#0EA5E9", "white").pack(pady=10)

tk.Label(
    frame,
    text="TAKE ATTENDANCE checks 09:00 AM - 04:10 PM\nbefore opening the camera.",
    font=("Arial", 10),
    bg=BG,
    fg="#333333",
    justify="center",
).pack(pady=25)

window.mainloop()
