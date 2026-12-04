import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import json
import os
import subprocess
import sys
import time

from PIL import Image, ImageTk, ImageOps
from Capture import record

from database.student_db import (
    add_student as db_add_student,
    delete_student as db_delete_student,
    get_all_students as db_get_all_students,
)
from attendance_runner import run_attendance
from database.attendance_db import (
    get_pending_attendance,
    update_attendance_status,
    get_time_slot,
    set_time_slot,
)

# =========================================================
# COLORS
# =========================================================

BG_COLOR = "light steel blue"
HEADER_COLOR = "navy"
CARD_COLOR = "white"
TEXT_COLOR = "black"


# =========================================================
# BASE DIRECTORY
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# =========================================================
# FILE PATHS
# =========================================================

ATTENDANCE_FILE = os.path.join(
    BASE_DIR,
    "Attendance.csv",
)

STUDENT_NAMES_FILE = os.path.join(
    BASE_DIR,
    "student_names.json",
)

IMAGE_FOLDER = os.path.join(
    BASE_DIR,
    "Training_ Finding encodings",
    "faces",
)

FINDING_ENCODINGS_FILE = os.path.join(
    BASE_DIR,
    "Training_ Finding encodings",
    "Finding_encodings.py",
)

os.makedirs(IMAGE_FOLDER, exist_ok=True)


# =========================================================
# STUDENT DATABASE / JSON
# =========================================================

def load_student_names():
    """Load and normalize student names from student_names.json."""

    if not os.path.exists(STUDENT_NAMES_FILE):
        return {}

    try:
        with open(
            STUDENT_NAMES_FILE,
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

        if not isinstance(data, dict):
            return {}

        normalized_data = {}

        for key, value in data.items():
            normalized_key = str(key).strip().upper()
            normalized_data[normalized_key] = str(value).strip()

        return normalized_data

    except Exception as e:
        print("Student JSON error:", e)
        return {}


name_dict = load_student_names()


def save_student_names():
    """Save the current student dictionary to JSON."""

    try:
        with open(
            STUDENT_NAMES_FILE,
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                name_dict,
                file,
                indent=4,
                ensure_ascii=False,
            )

        return True

    except Exception as e:
        messagebox.showerror(
            "Error",
            f"Could not save student information.\n\n{e}",
        )
        return False


def reload_student_names():
    """Reload the latest student list from JSON."""

    global name_dict
    name_dict = load_student_names()


# =========================================================
# FIND STUDENT IMAGE
# =========================================================

def find_student_image(roll_no):
    roll_no = str(roll_no).strip().upper()

    extensions = (
        ".jpg",
        ".jpeg",
        ".png",
    )

    for extension in extensions:
        image_path = os.path.join(
            IMAGE_FOLDER,
            roll_no + extension,
        )

        if os.path.exists(image_path):
            return image_path

    return None


# =========================================================
# FORMAT STUDENT DETAILS
# =========================================================

def format_student_details(
    name,
    roll_no,
    subject="",
    period="",
    attendance_time="",
    attendance_date="",
):
    text = f"Name    : {name}\n"
    text += f"Roll No : {roll_no}\n"
    text += "Branch  : CSE\n"
    text += "Section : C\n"

    if subject:
        text += f"Subject : {subject}\n"

    if period:
        text += f"Period  : {period}\n"

    if attendance_time:
        text += f"Time    : {attendance_time}\n"

    if attendance_date:
        text += f"Date    : {attendance_date}"

    return text


# =========================================================
# CLEAR STUDENT DISPLAY
# =========================================================

def clear_student_display():
    image_label.config(
        image="",
        text="NO ATTENDANCE\nWAITING FOR FACE...",
    )

    image_label.image = None

    name_label.config(
        text="Waiting for attendance...",
    )


# =========================================================
# DISPLAY RECOGNIZED STUDENT
# =========================================================

def display_student(
    roll_no,
    subject,
    period,
    attendance_time,
    attendance_date,
):
    roll_no = str(roll_no).strip().upper()

    reload_student_names()

    student_name = name_dict.get(
        roll_no,
        "Unknown Student",
    )

    name_label.config(
        text=format_student_details(
            student_name,
            roll_no,
            subject,
            period,
            attendance_time,
            attendance_date,
        ),
        fg="black",
    )

    image_path = find_student_image(roll_no)

    if not image_path:
        image_label.config(
            image="",
            text="Photo not found",
            font=("Arial", 16),
            fg="red",
        )
        image_label.image = None
        return

    try:
        image = Image.open(image_path)
        image = ImageOps.exif_transpose(image)

        image.thumbnail(
            (
                PHOTO_BOX_WIDTH - 20,
                PHOTO_BOX_HEIGHT - 20,
            )
        )

        photo = ImageTk.PhotoImage(image)

        image_label.config(
            image=photo,
            text="",
            relief="solid",
            borderwidth=3,
        )

        image_label.image = photo

    except Exception as e:
        print("Image error:", e)

        image_label.config(
            image="",
            text="Photo Error",
            fg="red",
        )

        image_label.image = None


# =========================================================
# LOAD ATTENDANCE RECORDS
# =========================================================

def load_all_records():
    tree.delete(*tree.get_children())

    if not os.path.exists(ATTENDANCE_FILE):
        record_count_label.config(
            text="TOTAL ATTENDANCE RECORDS : 0",
        )
        return

    try:
        with open(
            ATTENDANCE_FILE,
            "r",
            newline="",
            encoding="utf-8",
        ) as file:
            reader = csv.reader(file)
            data = list(reader)

    except Exception as e:
        print("CSV error:", e)
        return

    number = 0

    for row in data[1:]:
        while len(row) < 5:
            row.append("")

        if row[0].strip() == "":
            continue

        number += 1

        tree.insert(
            "",
            "end",
            values=(
                number,
                row[0],
                row[1],
                row[2],
                row[3],
                row[4],
            ),
        )

    record_count_label.config(
        text=f"TOTAL ATTENDANCE RECORDS : {number}",
    )


# =========================================================
# GET LATEST ATTENDANCE RECORD
# =========================================================

def get_latest_record_details(
    roll_no,
    subject,
    period,
):
    if not os.path.exists(ATTENDANCE_FILE):
        return "", ""

    roll_no = str(roll_no).strip().upper()
    subject = str(subject).strip()
    period = str(period).strip()

    try:
        with open(
            ATTENDANCE_FILE,
            "r",
            newline="",
            encoding="utf-8",
        ) as file:
            reader = csv.reader(file)
            data = list(reader)

        for row in reversed(data[1:]):
            if len(row) >= 5:
                if (
                    row[0].strip().upper() == roll_no
                    and row[1].strip() == subject
                    and row[2].strip() == period
                ):
                    return row[3], row[4]

    except Exception as e:
        print("Attendance read error:", e)

    return "", ""


# =========================================================
# TAKE ATTENDANCE
# =========================================================

def take_attendance():
    """Faculty dashboard attendance flow.

    Time is checked before the camera opens. A recognized student is
    saved as PENDING in MySQL and waits for faculty approval.
    """

    subject = subject_var.get().strip()
    period = period_var.get().strip()

    if not subject:
        messagebox.showwarning("Warning", "Please select a subject.")
        return

    if not period:
        messagebox.showwarning("Warning", "Please select a period.")
        return

    clear_student_display()

    button.config(state="disabled", text="CAMERA RUNNING...")
    add_student_button.config(state="disabled")
    remove_student_button.config(state="disabled")
    refresh_button.config(state="disabled")
    window.update_idletasks()

    try:
        result = run_attendance(
            parent=window,
            subject=subject,
            period=period,
        )
    except Exception as e:
        print("Attendance process error:", e)
        messagebox.showerror(
            "Attendance Error",
            f"Attendance process failed.\n\n{e}",
            parent=window,
        )
        result = None
    finally:
        button.config(state="normal", text="TAKE ATTENDANCE")
        add_student_button.config(state="normal")
        remove_student_button.config(state="normal")
        refresh_button.config(state="normal")

    if not result or result.get("status") != "PENDING":
        return

    roll_no = result["roll_no"]
    attendance_time = result.get("time", time.strftime("%H:%M:%S"))
    attendance_date = result.get("date", time.strftime("%d-%m-%Y"))

    display_student(
        roll_no,
        subject,
        period,
        attendance_time,
        attendance_date,
    )




# =========================================================
# REBUILD FACE ENCODINGS
# =========================================================

def rebuild_face_encodings():
    if not os.path.exists(FINDING_ENCODINGS_FILE):
        messagebox.showerror(
            "Training Error",
            "Finding_encodings.py was not found.\n\n"
            f"Expected:\n{FINDING_ENCODINGS_FILE}",
        )
        return False

    try:
        print()
        print("========================================")
        print("       REBUILDING FACE ENCODINGS")
        print("========================================")

        result = subprocess.run(
            [
                sys.executable,
                FINDING_ENCODINGS_FILE,
            ],
            cwd=os.path.dirname(FINDING_ENCODINGS_FILE),
            capture_output=True,
            text=True,
        )

        print(result.stdout)

        if result.stderr:
            print("TRAINING OUTPUT:")
            print(result.stderr)

        if result.returncode != 0:
            print("Finding_encodings.py failed.")
            return False

        print("Face encoding completed successfully.")
        return True

    except Exception as e:
        print("Training error:", e)
        return False


# =========================================================
# ADD NEW STUDENT WINDOW
# =========================================================

def open_add_student_window():
    popup = tk.Toplevel(window)

    popup.title("Add New Student")
    popup.geometry("700x720")
    popup.resizable(False, False)
    popup.configure(bg=BG_COLOR)
    popup.transient(window)
    popup.grab_set()

    # -----------------------------------------------------
    # TITLE
    # -----------------------------------------------------

    title = tk.Label(
        popup,
        text="ADD NEW STUDENT",
        font=("Arial", 24, "bold"),
        bg=BG_COLOR,
        fg="black",
    )
    title.pack(pady=20)

    # -----------------------------------------------------
    # MAIN FORM
    # -----------------------------------------------------

    form = tk.Frame(
        popup,
        bg=BG_COLOR,
    )
    form.pack(
        fill="both",
        expand=True,
        padx=30,
    )

    # -----------------------------------------------------
    # IMAGE PREVIEW
    # -----------------------------------------------------

    preview_frame = tk.Frame(
        form,
        width=220,
        height=220,
        bg="#34495e",
        relief="solid",
        borderwidth=3,
    )
    preview_frame.grid(
        row=0,
        column=0,
        rowspan=4,
        padx=20,
        pady=10,
    )
    preview_frame.grid_propagate(False)

    preview_label = tk.Label(
        preview_frame,
        text="NO IMAGE\nSELECTED",
        font=("Arial", 14, "bold"),
        bg="#34495e",
        fg="white",
        justify="center",
    )
    preview_label.place(
        relx=0.5,
        rely=0.5,
        anchor="center",
    )

    selected_image_path = {"path": None}

    # -----------------------------------------------------
    # FORM VARIABLES
    # -----------------------------------------------------

    roll_var = tk.StringVar()
    student_name_var = tk.StringVar()
    department_var = tk.StringVar(value="CSE")
    section_var = tk.StringVar(value="C")

    # -----------------------------------------------------
    # SELECT IMAGE
    # -----------------------------------------------------

    def select_image():
        file_path = filedialog.askopenfilename(
            parent=popup,
            title="Select Student Image",
            filetypes=[
                (
                    "Image Files",
                    "*.jpg *.jpeg *.png",
                ),
                ("JPG Files", "*.jpg"),
                ("JPEG Files", "*.jpeg"),
                ("PNG Files", "*.png"),
                ("All Files", "*.*"),
            ],
        )

        if not file_path:
            return

        try:
            image = Image.open(file_path)
            image = ImageOps.exif_transpose(image)

            preview_image = image.copy()
            preview_image.thumbnail((200, 200))

            preview_photo = ImageTk.PhotoImage(
                preview_image
            )

            preview_label.config(
                image=preview_photo,
                text="",
            )
            preview_label.image = preview_photo

            selected_image_path["path"] = file_path

            selected_file_label.config(
                text=os.path.basename(file_path)
            )

        except Exception as e:
            messagebox.showerror(
                "Image Error",
                f"Could not open this image.\n\n{e}",
                parent=popup,
            )

    select_image_button = tk.Button(
        form,
        text="SELECT IMAGE",
        command=select_image,
        bg="deepskyblue",
        fg="black",
        font=("Arial", 14, "bold"),
        relief="solid",
        borderwidth=3,
        padx=20,
        pady=8,
    )
    select_image_button.grid(
        row=4,
        column=0,
        padx=20,
        pady=10,
    )

    selected_file_label = tk.Label(
        form,
        text="No image selected",
        font=("Arial", 10),
        bg=BG_COLOR,
        fg="black",
        wraplength=220,
    )
    selected_file_label.grid(
        row=5,
        column=0,
        padx=20,
        pady=5,
    )

    # -----------------------------------------------------
    # ROLL NUMBER
    # -----------------------------------------------------

    roll_label = tk.Label(
        form,
        text="Roll Number:",
        font=("Arial", 14, "bold"),
        bg=BG_COLOR,
    )
    roll_label.grid(
        row=0,
        column=1,
        padx=10,
        pady=12,
        sticky="e",
    )

    roll_entry = tk.Entry(
        form,
        textvariable=roll_var,
        font=("Arial", 14),
        width=25,
    )
    roll_entry.grid(
        row=0,
        column=2,
        padx=10,
        pady=12,
    )

    # -----------------------------------------------------
    # STUDENT NAME
    # -----------------------------------------------------

    student_name_label = tk.Label(
        form,
        text="Student Name:",
        font=("Arial", 14, "bold"),
        bg=BG_COLOR,
    )
    student_name_label.grid(
        row=1,
        column=1,
        padx=10,
        pady=12,
        sticky="e",
    )

    student_name_entry = tk.Entry(
        form,
        textvariable=student_name_var,
        font=("Arial", 14),
        width=25,
    )
    student_name_entry.grid(
        row=1,
        column=2,
        padx=10,
        pady=12,
    )

    # -----------------------------------------------------
    # DEPARTMENT
    # -----------------------------------------------------

    department_label = tk.Label(
        form,
        text="Department:",
        font=("Arial", 14, "bold"),
        bg=BG_COLOR,
    )
    department_label.grid(
        row=2,
        column=1,
        padx=10,
        pady=12,
        sticky="e",
    )

    department_combo = ttk.Combobox(
        form,
        textvariable=department_var,
        values=[
            "CSE",
            "ECE",
            "EEE",
            "MECH",
            "CIVIL",
            "IT",
            "AI & DS",
            "AI & ML",
        ],
        state="readonly",
        font=("Arial", 14),
        width=23,
    )
    department_combo.grid(
        row=2,
        column=2,
        padx=10,
        pady=12,
    )

    # -----------------------------------------------------
    # SECTION
    # -----------------------------------------------------

    section_label = tk.Label(
        form,
        text="Section:",
        font=("Arial", 14, "bold"),
        bg=BG_COLOR,
    )
    section_label.grid(
        row=3,
        column=1,
        padx=10,
        pady=12,
        sticky="e",
    )

    section_combo = ttk.Combobox(
        form,
        textvariable=section_var,
        values=[
            "A",
            "B",
            "C",
            "D",
            "E",
        ],
        state="readonly",
        font=("Arial", 14),
        width=23,
    )
    section_combo.grid(
        row=3,
        column=2,
        padx=10,
        pady=12,
    )

    # -----------------------------------------------------
    # INFORMATION
    # -----------------------------------------------------

    info_label = tk.Label(
        popup,
        text=(
            "Select a clear student face image from your computer.\n"
            "No webcam is required for adding a student."
        ),
        font=("Arial", 11),
        bg=BG_COLOR,
        fg="black",
        justify="center",
    )
    info_label.pack(pady=10)

    # -----------------------------------------------------
    # ADD STUDENT
    # -----------------------------------------------------

    def add_student():
        roll_no = roll_var.get().strip().upper()
        student_name = student_name_var.get().strip()
        department = department_var.get().strip()
        section = section_var.get().strip()
        image_path = selected_image_path.get("path")

        # Validate image
        if not image_path:
            messagebox.showwarning(
                "Image Required",
                "Please select the student's image.",
                parent=popup,
            )
            return

        # Validate roll number
        if not roll_no:
            messagebox.showwarning(
                "Roll Number Required",
                "Please enter the student's Roll Number.",
                parent=popup,
            )
            roll_entry.focus()
            return

        if len(roll_no) != 10:
            messagebox.showwarning(
                "Invalid Roll Number",
                "Roll Number must contain exactly 10 characters.",
                parent=popup,
            )
            roll_entry.focus()
            return

        if not any(char.isalpha() for char in roll_no):
            messagebox.showwarning(
                "Invalid Roll Number",
                "Roll Number must contain at least one letter.",
                parent=popup,
            )
            roll_entry.focus()
            return

        if not any(char.isdigit() for char in roll_no):
            messagebox.showwarning(
                "Invalid Roll Number",
                "Roll Number must contain at least one number.",
                parent=popup,
            )
            roll_entry.focus()
            return

        # Validate name
        if not student_name:
            messagebox.showwarning(
                "Name Required",
                "Please enter the student's Name.",
                parent=popup,
            )
            student_name_entry.focus()
            return

        # Validate department
        if not department:
            messagebox.showwarning(
                "Department Required",
                "Please select the Department.",
                parent=popup,
            )
            return

        # Validate section
        if not section:
            messagebox.showwarning(
                "Section Required",
                "Please select the Section.",
                parent=popup,
            )
            return

        # Check image
        if not os.path.exists(image_path):
            messagebox.showerror(
                "Image Error",
                "The selected image could not be found.",
                parent=popup,
            )
            return

        valid_extensions = (
            ".jpg",
            ".jpeg",
            ".png",
        )

        if not image_path.lower().endswith(valid_extensions):
            messagebox.showerror(
                "Invalid Image",
                "Please select a JPG, JPEG or PNG image.",
                parent=popup,
            )
            return

        # Check existing student
        if roll_no in name_dict:
            answer = messagebox.askyesno(
                "Student Already Exists",
                f"Roll Number {roll_no} already exists.\n\n"
                f"Current Name: {name_dict[roll_no]}\n\n"
                "Do you want to replace the existing student?",
                parent=popup,
            )

            if not answer:
                return

        # Destination image
        destination_image = os.path.join(
            IMAGE_FOLDER,
            roll_no + ".jpeg",
        )

        # Validate source image
        try:
            source_image = Image.open(image_path)
            source_image.verify()
            source_image.close()

        except Exception as e:
            messagebox.showerror(
                "Invalid Image",
                f"The selected file is not a valid image.\n\n{e}",
                parent=popup,
            )
            return

        # Save normalized JPEG
        try:
            image = Image.open(image_path)
            image = ImageOps.exif_transpose(image)

            if image.mode != "RGB":
                image = image.convert("RGB")

            image.save(
                destination_image,
                "JPEG",
                quality=95,
            )
            image.close()

        except Exception as e:
            messagebox.showerror(
                "Image Save Error",
                f"Could not save the student image.\n\n{e}",
                parent=popup,
            )
            return

        # Save JSON
        old_name = name_dict.get(roll_no)
        name_dict[roll_no] = student_name

        if not save_student_names():
            if old_name is not None:
                name_dict[roll_no] = old_name
            else:
                name_dict.pop(roll_no, None)

            try:
                os.remove(destination_image)
            except Exception:
                pass

            return

        # Rebuild encodings
        add_student_button.config(
            state="disabled",
            text="ADDING STUDENT...",
        )
        select_image_button.config(state="disabled")
        popup.config(cursor="watch")
        popup.update()

        encoding_success = rebuild_face_encodings()

        popup.config(cursor="")

        if not encoding_success:
            messagebox.showwarning(
                "Encoding Warning",
                "Student information and image were saved,\n"
                "but face encoding could not be rebuilt.\n\n"
                "Check the terminal for the error.",
                parent=popup,
            )

            add_student_button.config(
                state="normal",
                text="ADD STUDENT",
            )
            select_image_button.config(state="normal")
            reload_student_names()
            return

        # Save to MySQL
        db_success, db_message = db_add_student(
            roll_no=roll_no,
            name=student_name,
            department=department,
            year="",
            section=section,
            email="",
            phone="",
            photo=destination_image,
        )

        if not db_success:
            messagebox.showwarning(
                "Database Warning",
                "Face recognition was created successfully,\n"
                "but student information could not be saved to MySQL.\n\n"
                f"Database message:\n{db_message}",
                parent=popup,
            )

        reload_student_names()

        messagebox.showinfo(
            "Student Added Successfully",
            "Student added successfully!\n\n"
            f"Name       : {student_name}\n"
            f"Roll No    : {roll_no}\n"
            f"Department : {department}\n"
            f"Section    : {section}\n\n"
            "Student image saved.\n"
            "Face encoding created.\n"
            "Student is ready for attendance.",
            parent=popup,
        )

        popup.destroy()

    # -----------------------------------------------------
    # BUTTON FRAME
    # -----------------------------------------------------

    button_frame = tk.Frame(
        popup,
        bg=BG_COLOR,
    )
    button_frame.pack(pady=15)

    add_student_button = tk.Button(
        button_frame,
        text="ADD STUDENT",
        command=add_student,
        bg="green2",
        fg="black",
        font=("Arial", 16, "bold"),
        relief="solid",
        borderwidth=4,
        padx=30,
        pady=10,
    )
    add_student_button.grid(
        row=0,
        column=0,
        padx=10,
    )

    cancel_button = tk.Button(
        button_frame,
        text="CANCEL",
        command=popup.destroy,
        bg="tomato",
        fg="black",
        font=("Arial", 14, "bold"),
        relief="solid",
        borderwidth=3,
        padx=30,
        pady=8,
    )
    cancel_button.grid(
        row=0,
        column=1,
        padx=10,
    )

    roll_entry.focus()

# =========================================================
# VIEW STUDENTS FROM MYSQL
# =========================================================

# =========================================================
# VIEW STUDENTS FROM MYSQL
# =========================================================



    try:
        # Get students from MySQL
        students = db_get_all_students()

        print("Students from MySQL:")
        print(students)

        # Create window
        student_window = tk.Toplevel(window)
        student_window.title("Student List")
        student_window.geometry("1100x600")
        student_window.configure(bg="white")

        # Title
        title_label = tk.Label(
            student_window,
            text="STUDENT LIST",
            font=("Arial", 22, "bold"),
            bg="white",
            fg="black"
        )

        title_label.pack(pady=15)

        # Table frame
        table_frame = tk.Frame(
            student_window,
            bg="white"
        )

        table_frame.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=10,
        )

        # Columns
        columns = (
            "ID",
            "Roll No",
            "Name",
            "Department",
            "Year",
            "Section",
            "Email",
            "Phone"
        )

        # Treeview
        student_table = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings"
        )

        # Headings
        for column in columns:

            student_table.heading(
                column,
                text=column
            )

        # Widths
        student_table.column(
            "ID",
            width=60
        )

        student_table.column(
            "Roll No",
            width=130
        )

        student_table.column(
            "Name",
            width=180
        )

        student_table.column(
            "Department",
            width=130
        )

        student_table.column(
            "Year",
            width=80
        )

        student_table.column(
            "Section",
            width=80
        )

        student_table.column(
            "Email",
            width=200
        )

        student_table.column(
            "Phone",
            width=120
        )

        # Insert MySQL records
        for student in students:

            student_table.insert(
                "",
                "end",
                values=(
                    student.get("id", ""),
                    student.get("roll_no", ""),
                    student.get("name", ""),
                    student.get("department", ""),
                    student.get("year", ""),
                    student.get("section", ""),
                    student.get("email", ""),
                    student.get("phone", "")
                )
            )

        # Scrollbar
        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=student_table.yview
        )

        student_table.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        student_table.pack(
            side="left",
            fill="both",
            expand=True
        )

        # No students
        if not students:

            messagebox.showinfo(
                "Student List",
                "No students found in MySQL."
            )

    except Exception as e:

        print("STUDENT LIST ERROR:")
        print(e)

        messagebox.showerror(
            "Student List Error",
            str(e)
        )

# =========================================================
# REMOVE STUDENT
# =========================================================

def view_students():

    students = db_get_all_students()

    student_window = tk.Toplevel(window)
    student_window.title("Student List")
    student_window.geometry("1200x600")
    student_window.configure(bg="white")

    # Title
    title = tk.Label(
        student_window,
        text="STUDENT LIST",
        font=("Arial", 24, "bold"),
        bg="white",
        fg="#1E3A8A"
    )
    title.pack(pady=15)

    # Table frame
    table_frame = tk.Frame(
        student_window,
        bg="white"
    )
    table_frame.pack(
        fill="both",
        expand=True,
        padx=20,
        pady=10
    )

    # Columns
    columns = (
        "ID",
        "Roll No",
        "Name",
        "Department",
        "Year",
        "Section",
        "Email",
        "Phone"
    )

    # Treeview
    student_table = ttk.Treeview(
        table_frame,
        columns=columns,
        show="headings"
    )

    # Headings
    for column in columns:
        student_table.heading(
            column,
            text=column
        )

    # Column sizes
    student_table.column("ID", width=60)
    student_table.column("Roll No", width=130)
    student_table.column("Name", width=180)
    student_table.column("Department", width=130)
    student_table.column("Year", width=80)
    student_table.column("Section", width=80)
    student_table.column("Email", width=220)
    student_table.column("Phone", width=130)

    # Insert MySQL data
    for student in students:

        student_table.insert(
            "",
            "end",
            values=(
                student.get("id", ""),
                student.get("roll_no", ""),
                student.get("name", ""),
                student.get("department", ""),
                student.get("year", ""),
                student.get("section", ""),
                student.get("email", ""),
                student.get("phone", "")
            )
        )

    # Vertical scrollbar
    scrollbar = ttk.Scrollbar(
        table_frame,
        orient="vertical",
        command=student_table.yview
    )

    student_table.configure(
        yscrollcommand=scrollbar.set
    )

    # Place table
    student_table.pack(
        side="left",
        fill="both",
        expand=True
    )

    scrollbar.pack(
        side="right",
        fill="y"
    )

    # No students
    if not students:

        messagebox.showinfo(
            "Student List",
            "No students found in MySQL."
        )
    ...
# =========================================================
# REMOVE STUDENT
# =========================================================

def remove_student():
    reload_student_names()

    if not name_dict:
        messagebox.showinfo(
            "No Students",
            "There are no students to remove.",
        )
        return

    popup = tk.Toplevel(window)

    popup.title("Remove Student")
    popup.geometry("500x350")
    popup.resizable(False, False)
    popup.configure(bg="#E8EDF3")
    popup.transient(window)
    popup.grab_set()

    title = tk.Label(
        popup,
        text="REMOVE STUDENT",
        font=("Arial", 22, "bold"),
        bg="#E8EDF3",
        fg="#1F2937",
    )
    title.pack(pady=25)

    label = tk.Label(
        popup,
        text="Select Student:",
        font=("Arial", 14, "bold"),
        bg="#E8EDF3",
        fg="#1F2937",
    )
    label.pack(pady=10)

    student_var = tk.StringVar()

    student_combo = ttk.Combobox(
        popup,
        textvariable=student_var,
        state="readonly",
        font=("Arial", 13),
        width=35,
    )

    student_list = [
        f"{roll_no} - {student_name}"
        for roll_no, student_name in sorted(name_dict.items())
    ]

    student_combo["values"] = student_list
    student_combo.pack(pady=10)

    if student_list:
        student_combo.current(0)

    def confirm_remove():
        selected = student_var.get().strip()

        if not selected:
            messagebox.showwarning(
                "Select Student",
                "Please select a student.",
                parent=popup,
            )
            return

        roll_no = (
            selected
            .split(" - ", 1)[0]
            .strip()
            .upper()
        )

        student_name = name_dict.get(
            roll_no,
            "Unknown Student",
        )

        answer = messagebox.askyesno(
            "Confirm Removal",
            "Are you sure you want to remove this student?\n\n"
            f"Name    : {student_name}\n"
            f"Roll No : {roll_no}\n\n"
            "This will remove the student from:\n"
            "• MySQL\n"
            "• Student JSON\n"
            "• Face encodings\n"
            "• Student image\n"
            "• Attendance records",
            parent=popup,
        )

        if not answer:
            return

        # Delete from MySQL
        db_success, db_message = db_delete_student(roll_no)

        if not db_success:
            messagebox.showerror(
                "Database Error",
                db_message,
                parent=popup,
            )
            return

        # Delete from JSON
        name_dict.pop(roll_no, None)

        if not save_student_names():
            messagebox.showwarning(
                "JSON Warning",
                "Student was removed from MySQL, "
                "but the JSON file could not be updated.",
                parent=popup,
            )

        # Delete image
        for extension in (
            ".jpg",
            ".jpeg",
            ".png",
        ):
            image_path = os.path.join(
                IMAGE_FOLDER,
                roll_no + extension,
            )

            if os.path.exists(image_path):
                try:
                    os.remove(image_path)
                except Exception as e:
                    print("Image delete error:", e)

        # Rebuild encodings
        encoding_success = rebuild_face_encodings()

        reload_student_names()

        if not encoding_success:
            messagebox.showwarning(
                "Encoding Warning",
                "Student was removed, but face encodings "
                "could not be rebuilt.",
                parent=popup,
            )
        else:
            messagebox.showinfo(
                "Student Removed",
                "Student removed successfully!\n\n"
                f"Name    : {student_name}\n"
                f"Roll No : {roll_no}",
                parent=popup,
            )

        popup.destroy()

    remove_button = tk.Button(
        popup,
        text="REMOVE STUDENT",
        command=confirm_remove,
        bg="#DC2626",
        fg="white",
        font=("Arial", 14, "bold"),
        relief="solid",
        borderwidth=2,
        padx=25,
        pady=10,
    )
    remove_button.pack(pady=20)

    cancel_button = tk.Button(
        popup,
        text="CANCEL",
        command=popup.destroy,
        font=("Arial", 12, "bold"),
        padx=25,
        pady=8,
    )
    cancel_button.pack()


# =========================================================
# PENDING ATTENDANCE / FACULTY APPROVAL
# =========================================================

def open_pending_attendance():
    pending_window = tk.Toplevel(window)
    pending_window.title("Pending Attendance")
    pending_window.geometry("1100x600")
    pending_window.configure(bg="white")

    tk.Label(
        pending_window,
        text="PENDING ATTENDANCE",
        font=("Arial", 22, "bold"),
        bg="white",
        fg="#1E3A8A",
    ).pack(pady=15)

    table_frame = tk.Frame(pending_window, bg="white")
    table_frame.pack(fill="both", expand=True, padx=20, pady=10)

    columns = ("ID", "Roll No", "Name", "Subject", "Period", "Date", "Time", "Status")
    pending_tree = ttk.Treeview(table_frame, columns=columns, show="headings")

    for column in columns:
        pending_tree.heading(column, text=column)
        pending_tree.column(column, anchor="center", width=120)

    pending_tree.column("Name", width=180)
    pending_tree.column("Subject", width=150)

    scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=pending_tree.yview)
    pending_tree.configure(yscrollcommand=scrollbar.set)
    pending_tree.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    def load_pending():
        pending_tree.delete(*pending_tree.get_children())
        for row in get_pending_attendance():
            pending_tree.insert(
                "", "end",
                values=(
                    row.get("id", ""),
                    row.get("roll_no", ""),
                    row.get("name", "Unknown"),
                    row.get("subject", ""),
                    row.get("period", ""),
                    row.get("attendance_date", ""),
                    row.get("attendance_time", ""),
                    row.get("status", ""),
                ),
            )

    def selected_id():
        selection = pending_tree.selection()
        if not selection:
            messagebox.showwarning(
                "Select Record",
                "Select a pending attendance record first.",
                parent=pending_window,
            )
            return None
        return int(pending_tree.item(selection[0], "values")[0])

    def change_status(status):
        attendance_id = selected_id()
        if attendance_id is None:
            return

        success, message = update_attendance_status(attendance_id, status)
        if success:
            messagebox.showinfo(status.title(), message, parent=pending_window)
            load_pending()
            load_all_records()
        else:
            messagebox.showerror("Attendance Error", message, parent=pending_window)

    buttons = tk.Frame(pending_window, bg="white")
    buttons.pack(pady=15)

    tk.Button(
        buttons, text="APPROVE", width=15,
        font=("Arial", 12, "bold"), bg="light green",
        command=lambda: change_status("APPROVED")
    ).grid(row=0, column=0, padx=8)

    tk.Button(
        buttons, text="REJECT", width=15,
        font=("Arial", 12, "bold"), bg="#DC2626", fg="white",
        command=lambda: change_status("REJECTED")
    ).grid(row=0, column=1, padx=8)

    tk.Button(
        buttons, text="REFRESH", width=15,
        font=("Arial", 12, "bold"), bg="#0EA5E9", fg="white",
        command=load_pending
    ).grid(row=0, column=2, padx=8)

    load_pending()


# =========================================================
# TIME SETTINGS
# =========================================================

def open_time_settings():
    start_value, end_value = get_time_slot()

    dialog = tk.Toplevel(window)
    dialog.title("Attendance Time Settings")
    dialog.geometry("450x330")
    dialog.resizable(False, False)
    dialog.configure(bg=BG_COLOR)
    dialog.transient(window)
    dialog.grab_set()

    tk.Label(
        dialog, text="ATTENDANCE TIME SETTINGS",
        font=("Arial", 18, "bold"), bg=BG_COLOR
    ).pack(pady=25)

    tk.Label(
        dialog, text="Start Time (24-hour HH:MM)",
        font=("Arial", 11, "bold"), bg=BG_COLOR
    ).pack()
    start_entry = tk.Entry(dialog, font=("Arial", 13), justify="center")
    start_entry.insert(0, start_value.strftime("%H:%M"))
    start_entry.pack(pady=8)

    tk.Label(
        dialog, text="End Time (24-hour HH:MM)",
        font=("Arial", 11, "bold"), bg=BG_COLOR
    ).pack()
    end_entry = tk.Entry(dialog, font=("Arial", 13), justify="center")
    end_entry.insert(0, end_value.strftime("%H:%M"))
    end_entry.pack(pady=8)

    def save_settings():
        success, message = set_time_slot(
            start_entry.get().strip(),
            end_entry.get().strip(),
        )
        if success:
            messagebox.showinfo("Time Settings", message, parent=dialog)
            dialog.destroy()
        else:
            messagebox.showerror("Time Settings", message, parent=dialog)

    tk.Button(
        dialog, text="SAVE TIME SLOT",
        font=("Arial", 12, "bold"), bg="light green",
        command=save_settings
    ).pack(pady=20)


# =========================================================
# REFRESH RECORDS
# =========================================================

def refresh_records():
    reload_student_names()
    load_all_records()

    messagebox.showinfo(
        "Refresh",
        "Student information and attendance records refreshed.",
    )


# =========================================================
# CLOCK
# =========================================================

def update_clock():
    clock.config(
        text=time.strftime(
            "Date: %d-%m-%Y      Time: %I:%M:%S %p"
        )
    )

    window.after(
        1000,
        update_clock,
    )


# =========================================================
# CREATE MAIN WINDOW
# =========================================================

window = tk.Tk()

window.title("Automated Attendance System")
window.geometry("1500x950")
window.minsize(1500, 950)

try:
    window.state("zoomed")
except tk.TclError:
    try:
        window.attributes("-zoomed", True)
    except tk.TclError:
        pass

window.configure(bg=BG_COLOR)


# =========================================================
# SCROLLABLE CONTENT
# =========================================================

outer_container = tk.Frame(
    window,
    bg=BG_COLOR,
)
outer_container.pack(
    fill="both",
    expand=True,
)

main_canvas = tk.Canvas(
    outer_container,
    bg=BG_COLOR,
    highlightthickness=0,
)

outer_scrollbar = ttk.Scrollbar(
    outer_container,
    orient="vertical",
    command=main_canvas.yview,
)

main_canvas.configure(
    yscrollcommand=outer_scrollbar.set,
)

main_canvas.pack(
    side="left",
    fill="both",
    expand=True,
)

outer_scrollbar.pack(
    side="right",
    fill="y",
)

content = tk.Frame(
    main_canvas,
    bg=BG_COLOR,
)

content_window_id = main_canvas.create_window(
    (0, 0),
    window=content,
    anchor="nw",
)


def _update_scrollregion(event=None):
    main_canvas.configure(
        scrollregion=main_canvas.bbox("all")
    )


def _resize_content_to_canvas(event):
    main_canvas.itemconfig(
        content_window_id,
        width=event.width,
    )


content.bind(
    "<Configure>",
    _update_scrollregion,
)

main_canvas.bind(
    "<Configure>",
    _resize_content_to_canvas,
)


def _on_mousewheel(event):
    if event.num == 4:
        main_canvas.yview_scroll(-1, "units")

    elif event.num == 5:
        main_canvas.yview_scroll(1, "units")

    else:
        main_canvas.yview_scroll(
            int(-1 * (event.delta / 120)),
            "units",
        )


main_canvas.bind_all(
    "<MouseWheel>",
    _on_mousewheel,
)

main_canvas.bind_all(
    "<Button-4>",
    _on_mousewheel,
)

main_canvas.bind_all(
    "<Button-5>",
    _on_mousewheel,
)


# =========================================================
# TITLE
# =========================================================

title_label = tk.Label(
    content,
    text="AUTOMATED ATTENDANCE SYSTEM",
    font=("Arial", 28, "bold"),
    bg=BG_COLOR,
    fg=HEADER_COLOR,
)

title_label.grid(
    row=0,
    column=0,
    columnspan=3,
    pady=20,
)


# =========================================================
# PHOTO BOX
# =========================================================

PHOTO_BOX_WIDTH = 360
PHOTO_BOX_HEIGHT = 420

photo_frame = tk.Frame(
    content,
    width=PHOTO_BOX_WIDTH,
    height=PHOTO_BOX_HEIGHT,
    bg="#34495e",
    relief="solid",
    borderwidth=3,
)

photo_frame.grid(
    row=1,
    column=0,
    padx=20,
    pady=10,
)

photo_frame.grid_propagate(False)

image_label = tk.Label(
    photo_frame,
    text="NO ATTENDANCE\nWAITING FOR FACE...",
    font=("Arial", 15, "bold"),
    bg="#34495e",
    fg="white",
    justify="center",
)

image_label.place(
    relx=0.5,
    rely=0.5,
    anchor="center",
)


# =========================================================
# STUDENT DETAILS TITLE
# =========================================================

student_details_title = tk.Label(
    content,
    text="STUDENT DETAILS",
    font=("Arial", 16, "bold"),
    bg=CARD_COLOR,
    fg=TEXT_COLOR,
    relief="solid",
    borderwidth=2,
    padx=15,
    pady=10,
)

student_details_title.grid(
    row=2,
    column=0,
    padx=20,
    pady=5,
)


# =========================================================
# STUDENT DETAILS
# =========================================================

name_label = tk.Label(
    content,
    text="Waiting for attendance...",
    font=("Arial", 17, "bold"),
    bg="deepskyblue",
    fg="black",
    justify="left",
    relief="solid",
    borderwidth=3,
    padx=15,
    pady=15,
)

name_label.grid(
    row=2,
    column=1,
    padx=20,
    pady=5,
)


# =========================================================
# SUBJECT
# =========================================================

subject_label = tk.Label(
    content,
    text="Select Subject:",
    font=("Arial", 15, "bold"),
    bg=BG_COLOR,
)

subject_label.grid(
    row=3,
    column=0,
    padx=10,
    pady=8,
)

subject_var = tk.StringVar()

subject_combo = ttk.Combobox(
    content,
    textvariable=subject_var,
    values=[
        "Java",
        "DBMS",
        "Machine Learning",
        "Cloud Computing",
        "Computer Networks",
        "Data Structures",
    ],
    state="readonly",
    font=("Arial", 14),
    width=20,
)

subject_combo.grid(
    row=3,
    column=1,
    padx=10,
    pady=8,
)

subject_combo.current(0)


# =========================================================
# PERIOD
# =========================================================

period_label = tk.Label(
    content,
    text="Select Period:",
    font=("Arial", 15, "bold"),
    bg=BG_COLOR,
)

period_label.grid(
    row=4,
    column=0,
    padx=10,
    pady=8,
)

period_var = tk.StringVar()

period_combo = ttk.Combobox(
    content,
    textvariable=period_var,
    values=[
        "1",
        "2",
        "3",
        "4",
        "5",
        "6",
        "7",
        "8",
    ],
    state="readonly",
    font=("Arial", 14),
    width=20,
)

period_combo.grid(
    row=4,
    column=1,
    padx=10,
    pady=8,
)

period_combo.current(0)


# =========================================================
# TAKE ATTENDANCE BUTTON
# =========================================================

button = tk.Button(
    content,
    text="TAKE ATTENDANCE",
    command=take_attendance,
    bg="green2",
    fg="black",
    font=("Arial", 20, "bold"),
    relief="solid",
    borderwidth=4,
    padx=20,
    pady=10,
)

button.grid(
    row=5,
    column=0,
    columnspan=2,
    pady=15,
)


# =========================================================
# STUDENT MANAGEMENT BUTTONS
# =========================================================

student_button_frame = tk.Frame(
    content,
    bg=BG_COLOR,
)

student_button_frame.grid(
    row=6,
    column=0,
    columnspan=2,
    pady=8,
)
add_student_button = tk.Button(
    student_button_frame,
    text="ADD NEW STUDENT",
    command=open_add_student_window,
    bg=CARD_COLOR,
    fg=TEXT_COLOR,
    font=("Arial", 16, "bold"),
    relief="solid",
    borderwidth=4,
    padx=20,
    pady=10,
)

add_student_button.grid(
    row=0,
    column=0,
    padx=8,
)

remove_student_button = tk.Button(
    student_button_frame,
    text="REMOVE STUDENT",
    command=remove_student,
    bg="#DC2626",
    fg="white",
    font=("Arial", 16, "bold"),
    relief="solid",
    borderwidth=4,
    padx=20,
    pady=10,
)

remove_student_button.grid(
    row=0,
    column=1,
    padx=8,
)

student_list_button = tk.Button(
    student_button_frame,
    text="STUDENT LIST",
    command=view_students,
    bg="#0EA5E9",
    fg="white",
    font=("Arial", 16, "bold"),
    relief="solid",
    borderwidth=4,
    padx=20,
    pady=10,
)

student_list_button.grid(
    row=0,
    column=2,
    padx=8,
)

pending_button = tk.Button(
    student_button_frame,
    text="PENDING ATTENDANCE",
    command=open_pending_attendance,
    bg="#7C3AED",
    fg="white",
    font=("Arial", 14, "bold"),
    relief="solid",
    borderwidth=3,
    padx=15,
    pady=8,
)
pending_button.grid(row=1, column=0, padx=8, pady=8)

time_settings_button = tk.Button(
    student_button_frame,
    text="TIME SETTINGS",
    command=open_time_settings,
    bg="#475569",
    fg="white",
    font=("Arial", 14, "bold"),
    relief="solid",
    borderwidth=3,
    padx=15,
    pady=8,
)
time_settings_button.grid(row=1, column=1, padx=8, pady=8)
# =========================================================
# REFRESH BUTTON
# =========================================================

refresh_button = tk.Button(
    content,
    text="REFRESH ALL RECORDS",
    command=refresh_records,
    bg="orange",
    fg="black",
    font=("Arial", 14, "bold"),
    relief="solid",
    borderwidth=3,
)

refresh_button.grid(
    row=7,
    column=0,
    columnspan=2,
    pady=5,
)


# =========================================================
# TOTAL RECORDS
# =========================================================

record_count_label = tk.Label(
    content,
    text="TOTAL ATTENDANCE RECORDS : 0",
    font=("Arial", 15, "bold"),
    bg=BG_COLOR,
)

record_count_label.grid(
    row=8,
    column=0,
    columnspan=2,
    pady=5,
)


# =========================================================
# ATTENDANCE TABLE
# =========================================================

style = ttk.Style()

style.configure(
    "Custom.Treeview",
    font=("Arial", 13),
    rowheight=35,
)

style.configure(
    "Custom.Treeview.Heading",
    font=("Arial", 14, "bold"),
)

tree = ttk.Treeview(
    content,
    columns=(
        "No.",
        "Roll NO",
        "Subject",
        "Period",
        "Time",
        "Date",
    ),
    show="headings",
    style="Custom.Treeview",
)


# =========================================================
# TABLE HEADINGS
# =========================================================

tree.heading("No.", text="No.")
tree.heading("Roll NO", text="Roll NO")
tree.heading("Subject", text="Subject")
tree.heading("Period", text="Period")
tree.heading("Time", text="Time")
tree.heading("Date", text="Date")


# =========================================================
# TABLE COLUMNS
# =========================================================

tree.column(
    "No.",
    width=60,
    anchor="center",
)

tree.column(
    "Roll NO",
    width=180,
    anchor="center",
)

tree.column(
    "Subject",
    width=180,
    anchor="center",
)

tree.column(
    "Period",
    width=80,
    anchor="center",
)

tree.column(
    "Time",
    width=120,
    anchor="center",
)

tree.column(
    "Date",
    width=120,
    anchor="center",
)


# =========================================================
# TABLE
# =========================================================

tree.grid(
    row=1,
    column=2,
    rowspan=8,
    padx=20,
    pady=10,
    sticky="nsew",
)


# =========================================================
# TABLE SCROLLBAR
# =========================================================

scrollbar = ttk.Scrollbar(
    content,
    orient="vertical",
    command=tree.yview,
)

scrollbar.grid(
    row=1,
    column=3,
    rowspan=8,
    sticky="ns",
)

tree.configure(
    yscrollcommand=scrollbar.set,
)


# =========================================================
# CLOCK
# =========================================================

clock = tk.Label(
    content,
    text="",
    font=("Arial", 22, "bold"),
    bg="black",
    fg="lime",
    relief="ridge",
    borderwidth=3,
    padx=20,
    pady=10,
    anchor="center",
)

clock.grid(
    row=9,
    column=0,
    columnspan=3,
    padx=20,
    pady=15,
    sticky="ew",
)


# =========================================================
# GRID CONFIGURATION
# =========================================================

content.grid_columnconfigure(
    2,
    weight=1,
)

content.grid_rowconfigure(
    1,
    weight=1,
)


# =========================================================
# CREATE ATTENDANCE CSV
# =========================================================

if not os.path.exists(ATTENDANCE_FILE):
    with open(
        ATTENDANCE_FILE,
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.writer(file)

        writer.writerow(
            [
                "Roll NO",
                "Subject",
                "Period",
                "Time",
                "Date",
            ]
        )


# =========================================================
# LOAD RECORDS
# =========================================================

load_all_records()


# =========================================================
# START CLOCK
# =========================================================

update_clock()


# =========================================================
# START GUI
# =========================================================

window.mainloop()
