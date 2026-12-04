import tkinter as tk
from tkinter import ttk, messagebox
import csv
import os
import time

from database.student_db import add_student as db_add_student

from PIL import Image, ImageTk
from Capture import record


# =========================================================
# BASE DIRECTORY
# =========================================================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)


# =========================================================
# FILE PATHS
# =========================================================

ATTENDANCE_FILE = os.path.join(
    BASE_DIR,
    "Attendance.csv"
)


STUDENT_NAMES_FILE = os.path.join(
    BASE_DIR,
    "student_names.json"
)


IMAGE_FOLDER = os.path.join(
    BASE_DIR,
    "Training_ Finding encodings",
    "faces"
)


FINDING_ENCODINGS_FILE = os.path.join(
    BASE_DIR,
    "Training_ Finding encodings",
    "Finding_encodings.py"
)


# Create image folder if it does not exist

os.makedirs(
    IMAGE_FOLDER,
    exist_ok=True
)


# =========================================================
# STUDENT DATABASE
# =========================================================

def load_student_names():

    if not os.path.exists(
        STUDENT_NAMES_FILE
    ):

        return {}

    try:

        with open(
            STUDENT_NAMES_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

            if isinstance(data, dict):

                return data

            return {}

    except Exception as e:

        print(
            "Student JSON error:",
            e
        )

        return {}


name_dict = load_student_names()


# =========================================================
# SAVE STUDENT DATABASE
# =========================================================

def save_student_names():

    try:

        with open(
            STUDENT_NAMES_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                name_dict,
                file,
                indent=4,
                ensure_ascii=False
            )

        return True

    except Exception as e:

        messagebox.showerror(
            "Error",
            f"Could not save student information.\n\n{e}"
        )

        return False


# =========================================================
# RELOAD STUDENT DATABASE
# =========================================================

def reload_student_names():

    global name_dict

    name_dict = load_student_names()


# =========================================================
# FIND STUDENT IMAGE
# =========================================================

def find_student_image(roll_no):

    extensions = [
        ".jpg",
        ".jpeg",
        ".png"
    ]

    for extension in extensions:

        image_path = os.path.join(
            IMAGE_FOLDER,
            roll_no + extension
        )

        if os.path.exists(
            image_path
        ):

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
    attendance_date=""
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
        text="NO ATTENDANCE\nWAITING FOR FACE..."
    )

    image_label.image = None

    name_label.config(
        text="Waiting for attendance..."
    )


# =========================================================
# DISPLAY RECOGNIZED STUDENT
# =========================================================

def display_student(
    roll_no,
    subject,
    period,
    attendance_time,
    attendance_date
):

    student_name = name_dict.get(
        roll_no,
        "Unknown Student"
    )


    name_label.config(
        text=format_student_details(
            student_name,
            roll_no,
            subject,
            period,
            attendance_time,
            attendance_date
        )
    )


    image_path = find_student_image(
        roll_no
    )


    if image_path:

        try:

            image = Image.open(
                image_path
            )

            image = ImageOps.exif_transpose(
                image
            )

            image.thumbnail(
                (
                    PHOTO_BOX_WIDTH - 20,
                    PHOTO_BOX_HEIGHT - 20
                )
            )

            photo = ImageTk.PhotoImage(
                image
            )

            image_label.config(
                image=photo,
                text="",
                relief="solid",
                borderwidth=3
            )

            image_label.image = photo

        except Exception as e:

            print(
                "Image error:",
                e
            )

            image_label.config(
                image="",
                text="Photo Error"
            )

            image_label.image = None

    else:

        image_label.config(
            image="",
            text="Photo not found",
            font=(
                "Arial",
                16
            ),
            fg="red"
        )

        image_label.image = None


# =========================================================
# LOAD ATTENDANCE RECORDS
# =========================================================

def load_all_records():

    tree.delete(
        *tree.get_children()
    )


    if not os.path.exists(
        ATTENDANCE_FILE
    ):

        record_count_label.config(
            text="TOTAL ATTENDANCE RECORDS : 0"
        )

        return


    try:

        with open(
            ATTENDANCE_FILE,
            "r",
            newline="",
            encoding="utf-8"
        ) as file:

            reader = csv.reader(
                file
            )

            data = list(
                reader
            )

    except Exception as e:

        print(
            "CSV error:",
            e
        )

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
                row[4]
            )
        )


    record_count_label.config(
        text=f"TOTAL ATTENDANCE RECORDS : {number}"
    )


# =========================================================
# GET LATEST ATTENDANCE RECORD
# =========================================================

def get_latest_record_details(
    roll_no,
    subject,
    period
):

    if not os.path.exists(
        ATTENDANCE_FILE
    ):

        return "", ""


    try:

        with open(
            ATTENDANCE_FILE,
            "r",
            newline="",
            encoding="utf-8"
        ) as file:

            reader = csv.reader(
                file
            )

            data = list(
                reader
            )


        for row in reversed(
            data[1:]
        ):

            if len(row) >= 5:

                if (
                    row[0].strip() == roll_no
                    and row[1].strip() == subject
                    and row[2].strip() == period
                ):

                    return (
                        row[3],
                        row[4]
                    )


    except Exception as e:

        print(
            "Attendance read error:",
            e
        )


    return "", ""


# =========================================================
# TAKE ATTENDANCE
# =========================================================

def take_attendance():

    subject = subject_var.get()

    period = period_var.get()


    if subject == "":

        messagebox.showwarning(
            "Warning",
            "Please select a subject."
        )

        return


    if period == "":

        messagebox.showwarning(
            "Warning",
            "Please select a period."
        )

        return


    clear_student_display()


    button.config(
        state="disabled",
        text="CAMERA RUNNING..."
    )


    add_student_button.config(
        state="disabled"
    )


    refresh_button.config(
        state="disabled"
    )


    window.update()


    try:

        result = record(
            subject,
            period,
            name_dict
        )

    except Exception as e:

        print(
            "Attendance camera error:",
            e
        )

        messagebox.showerror(
            "Camera Error",
            f"Could not start face recognition.\n\n{e}"
        )

        result = None


    button.config(
        state="normal",
        text="TAKE ATTENDANCE"
    )


    add_student_button.config(
        state="normal"
    )


    refresh_button.config(
        state="normal"
    )


    if result is None:

        return


    roll_no = result[
        "roll_no"
    ]

    marked = result[
        "marked"
    ]


    now = time.localtime()


    attendance_time = time.strftime(
        "%H:%M:%S",
        now
    )


    attendance_date = time.strftime(
        "%d-%m-%Y",
        now
    )


    if not marked:

        attendance_time, attendance_date = (
            get_latest_record_details(
                roll_no,
                subject,
                period
            )
        )


        display_student(
            roll_no,
            subject,
            period,
            attendance_time,
            attendance_date
        )


        load_all_records()

        return


    display_student(
        roll_no,
        subject,
        period,
        attendance_time,
        attendance_date
    )


    load_all_records()


    children = tree.get_children()


    if children:

        last_item = children[-1]

        tree.selection_set(
            last_item
        )

        tree.see(
            last_item
        )


    student_name = name_dict.get(
        roll_no,
        "Unknown Student"
    )


    messagebox.showinfo(
        "Attendance Marked",
        "Attendance marked successfully!\n\n"
        f"Name    : {student_name}\n"
        f"Roll No : {roll_no}\n"
        f"Subject : {subject}\n"
        f"Period  : {period}\n"
        f"Time    : {attendance_time}\n"
        f"Date    : {attendance_date}"
    )


# =========================================================
# REBUILD FACE ENCODINGS
# =========================================================

def rebuild_face_encodings():

    if not os.path.exists(
        FINDING_ENCODINGS_FILE
    ):

        messagebox.showerror(
            "Training Error",
            "Finding_encodings.py was not found.\n\n"
            f"Expected:\n{FINDING_ENCODINGS_FILE}"
        )

        return False


    try:

        print()
        print(
            "========================================"
        )
        print(
            "       REBUILDING FACE ENCODINGS"
        )
        print(
            "========================================"
        )


        result = subprocess.run(
            [
                sys.executable,
                FINDING_ENCODINGS_FILE
            ],
            cwd=os.path.dirname(
                FINDING_ENCODINGS_FILE
            ),
            capture_output=True,
            text=True
        )


        print(
            result.stdout
        )


        if result.stderr:

            print(
                "TRAINING OUTPUT:"
            )

            print(
                result.stderr
            )


        if result.returncode != 0:

            print(
                "Finding_encodings.py failed."
            )

            return False


        print(
            "Face encoding completed successfully."
        )


        return True


    except Exception as e:

        print(
            "Training error:",
            e
        )

        return False


# =========================================================
# ADD NEW STUDENT WINDOW
# =========================================================

def open_add_student_window():

    popup = tk.Toplevel(
        window
    )


    popup.title(
        "Add New Student"
    )


    popup.geometry(
        "700x720"
    )


    popup.resizable(
        False,
        False
    )


    popup.configure(
        bg="light steel blue"
    )


    popup.transient(
        window
    )


    popup.grab_set()


    # =====================================================
    # TITLE
    # =====================================================

    title = tk.Label(
        popup,
        text="ADD NEW STUDENT",
        font=(
            "Arial",
            24,
            "bold"
        ),
        bg="light steel blue",
        fg="black"
    )


    title.pack(
        pady=20
    )


    # =====================================================
    # MAIN FORM
    # =====================================================

    form = tk.Frame(
        popup,
        bg="light steel blue"
    )


    form.pack(
        fill="both",
        expand=True,
        padx=30
    )


    # =====================================================
    # IMAGE PREVIEW
    # =====================================================

    preview_frame = tk.Frame(
        form,
        width=220,
        height=220,
        bg="#34495e",
        relief="solid",
        borderwidth=3
    )


    preview_frame.grid(
        row=0,
        column=0,
        rowspan=4,
        padx=20,
        pady=10
    )


    preview_frame.grid_propagate(
        False
    )


    preview_label = tk.Label(
        preview_frame,
        text="NO IMAGE\nSELECTED",
        font=(
            "Arial",
            14,
            "bold"
        ),
        bg="#34495e",
        fg="white",
        justify="center"
    )


    preview_label.place(
        relx=0.5,
        rely=0.5,
        anchor="center"
    )


    selected_image_path = {
        "path": None
    }


    # =====================================================
    # SELECT IMAGE FUNCTION
    # =====================================================

    def select_image():

        file_path = filedialog.askopenfilename(
            parent=popup,
            title="Select Student Image",
            filetypes=[
                (
                    "Image Files",
                    "*.jpg *.jpeg *.png"
                ),
                (
                    "JPG Files",
                    "*.jpg"
                ),
                (
                    "JPEG Files",
                    "*.jpeg"
                ),
                (
                    "PNG Files",
                    "*.png"
                ),
                (
                    "All Files",
                    "*.*"
                )
            ]
        )


        if not file_path:

            return


        try:

            image = Image.open(
                file_path
            )


            image = ImageOps.exif_transpose(
                image
            )


            image.thumbnail(
                (
                    200,
                    200
                )
            )


            preview_photo = ImageTk.PhotoImage(
                image
            )


            preview_label.config(
                image=preview_photo,
                text=""
            )


            preview_label.image = preview_photo


            selected_image_path[
                "path"
            ] = file_path


            selected_file_label.config(
                text=os.path.basename(
                    file_path
                )
            )


        except Exception as e:

            messagebox.showerror(
                "Image Error",
                f"Could not open this image.\n\n{e}",
                parent=popup
            )


    # =====================================================
    # SELECT IMAGE BUTTON
    # =====================================================

    select_image_button = tk.Button(
        form,
        text="SELECT IMAGE",
        command=select_image,
        bg="deepskyblue",
        fg="black",
        font=(
            "Arial",
            14,
            "bold"
        ),
        relief="solid",
        borderwidth=3,
        padx=20,
        pady=8
    )


    select_image_button.grid(
        row=4,
        column=0,
        padx=20,
        pady=10
    )


    # =====================================================
    # SELECTED FILE NAME
    # =====================================================

    selected_file_label = tk.Label(
        form,
        text="No image selected",
        font=(
            "Arial",
            10
        ),
        bg="light steel blue",
        fg="black",
        wraplength=220
    )


    selected_file_label.grid(
        row=5,
        column=0,
        padx=20,
        pady=5
    )


    # =====================================================
    # ROLL NUMBER
    # =====================================================

    roll_label = tk.Label(
        form,
        text="Roll Number:",
        font=(
            "Arial",
            14,
            "bold"
        ),
        bg="light steel blue"
    )


    roll_label.grid(
        row=0,
        column=1,
        padx=10,
        pady=12,
        sticky="e"
    )


    roll_var = tk.StringVar()


    roll_entry = tk.Entry(
        form,
        textvariable=roll_var,
        font=(
            "Arial",
            14
        ),
        width=25
    )


    roll_entry.grid(
        row=0,
        column=2,
        padx=10,
        pady=12
    )


    # =====================================================
    # STUDENT NAME
    # =====================================================

    student_name_label = tk.Label(
        form,
        text="Student Name:",
        font=(
            "Arial",
            14,
            "bold"
        ),
        bg="light steel blue"
    )


    student_name_label.grid(
        row=1,
        column=1,
        padx=10,
        pady=12,
        sticky="e"
    )


    student_name_var = tk.StringVar()


    student_name_entry = tk.Entry(
        form,
        textvariable=student_name_var,
        font=(
            "Arial",
            14
        ),
        width=25
    )


    student_name_entry.grid(
        row=1,
        column=2,
        padx=10,
        pady=12
    )


    # =====================================================
    # DEPARTMENT
    # =====================================================

    department_label = tk.Label(
        form,
        text="Department:",
        font=(
            "Arial",
            14,
            "bold"
        ),
        bg="light steel blue"
    )


    department_label.grid(
        row=2,
        column=1,
        padx=10,
        pady=12,
        sticky="e"
    )


    department_var = tk.StringVar(
        value="CSE"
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
            "AI & ML"
        ],
        state="readonly",
        font=(
            "Arial",
            14
        ),
        width=23
    )


    department_combo.grid(
        row=2,
        column=2,
        padx=10,
        pady=12
    )


    # =====================================================
    # SECTION
    # =====================================================

    section_label = tk.Label(
        form,
        text="Section:",
        font=(
            "Arial",
            14,
            "bold"
        ),
        bg="light steel blue"
    )


    section_label.grid(
        row=3,
        column=1,
        padx=10,
        pady=12,
        sticky="e"
    )


    section_var = tk.StringVar(
        value="C"
    )


    section_combo = ttk.Combobox(
        form,
        textvariable=section_var,
        values=[
            "A",
            "B",
            "C",
            "D",
            "E"
        ],
        state="readonly",
        font=(
            "Arial",
            14
        ),
        width=23
    )


    section_combo.grid(
        row=3,
        column=2,
        padx=10,
        pady=12
    )


    # =====================================================
    # INFORMATION LABEL
    # =====================================================

    info_label = tk.Label(
        popup,
        text=(
            "Select a clear student face image from your computer.\n"
            "No webcam is required for adding a student."
        ),
        font=(
            "Arial",
            11
        ),
        bg="light steel blue",
        fg="black",
        justify="center"
    )


    info_label.pack(
        pady=10
    )


    # =====================================================
    # ADD STUDENT FUNCTION
    # =====================================================

    def add_student():

        roll_no = roll_var.get().strip().upper()

        student_name = student_name_var.get().strip()

        department = department_var.get().strip()

        section = section_var.get().strip()

        image_path = selected_image_path.get(
            "path"
        )


        # -------------------------------------------------
        # VALIDATE IMAGE
        # -------------------------------------------------

        if not image_path:

            messagebox.showwarning(
                "Image Required",
                "Please select the student's image.",
                parent=popup
            )

            return


        # -------------------------------------------------
        # VALIDATE ROLL NUMBER
        # -------------------------------------------------

        if not roll_no:

            messagebox.showwarning(
                "Roll Number Required",
                "Please enter the student's Roll Number.",
                parent=popup
            )

            roll_entry.focus()

            return


        # -------------------------------------------------
        # VALIDATE NAME
        # -------------------------------------------------

        if not student_name:

            messagebox.showwarning(
                "Name Required",
                "Please enter the student's Name.",
                parent=popup
            )

            student_name_entry.focus()

            return


        # -------------------------------------------------
        # VALIDATE DEPARTMENT
        # -------------------------------------------------

        if not department:

            messagebox.showwarning(
                "Department Required",
                "Please select the Department.",
                parent=popup
            )

            return


        # -------------------------------------------------
        # VALIDATE SECTION
        # -------------------------------------------------

        if not section:

            messagebox.showwarning(
                "Section Required",
                "Please select the Section.",
                parent=popup
            )

            return


        # -------------------------------------------------
        # CHECK IMAGE EXISTS
        # -------------------------------------------------

        if not os.path.exists(
            image_path
        ):

            messagebox.showerror(
                "Image Error",
                "The selected image could not be found.",
                parent=popup
            )

            return


        # -------------------------------------------------
        # CHECK IMAGE FORMAT
        # -------------------------------------------------

        valid_extensions = (
            ".jpg",
            ".jpeg",
            ".png"
        )


        if not image_path.lower().endswith(
            valid_extensions
        ):

            messagebox.showerror(
                "Invalid Image",
                "Please select a JPG, JPEG or PNG image.",
                parent=popup
            )

            return


        # -------------------------------------------------
        # CHECK EXISTING STUDENT
        # -------------------------------------------------

        if roll_no in name_dict:

            answer = messagebox.askyesno(
                "Student Already Exists",
                f"Roll Number {roll_no} already exists.\n\n"
                f"Current Name: {name_dict[roll_no]}\n\n"
                "Do you want to replace the existing student?",
                parent=popup
            )


            if not answer:

                return


        # -------------------------------------------------
        # DESTINATION IMAGE
        # -------------------------------------------------

        destination_image = os.path.join(
            IMAGE_FOLDER,
            roll_no + ".jpeg"
        )


        # -------------------------------------------------
        # COPY IMAGE
        # -------------------------------------------------

        try:

            source_image = Image.open(
                image_path
            )

            source_image.verify()


        except Exception as e:

            messagebox.showerror(
                "Invalid Image",
                f"The selected file is not a valid image.\n\n{e}",
                parent=popup
            )

            return


        try:

            # Convert the selected image to RGB and save it as JPEG.
            # This also gives every student image the same format.

            image = Image.open(
                image_path
            )


            image = ImageOps.exif_transpose(
                image
            )


            if image.mode != "RGB":

                image = image.convert(
                    "RGB"
                )


            image.save(
                destination_image,
                "JPEG",
                quality=95
            )


        except Exception as e:

            messagebox.showerror(
                "Image Save Error",
                f"Could not save the student image.\n\n{e}",
                parent=popup
            )

            return


        # -------------------------------------------------
        # ADD STUDENT TO JSON
        # -------------------------------------------------

        old_name = name_dict.get(
            roll_no
        )


        name_dict[roll_no] = student_name


        if not save_student_names():

            # Restore old student name if saving failed

            if old_name is not None:

                name_dict[roll_no] = old_name

            else:

                name_dict.pop(
                    roll_no,
                    None
                )


            try:

                os.remove(
                    destination_image
                )

            except Exception:

                pass


            return


        # -------------------------------------------------
        # REBUILD ENCODINGS
        # -------------------------------------------------

        add_student_button.config(
            state="disabled",
            text="ADDING STUDENT..."
        )


        select_image_button.config(
            state="disabled"
        )


        popup.config(
            cursor="watch"
        )


        popup.update()


        encoding_success = (
            rebuild_face_encodings()
        )


        popup.config(
            cursor=""
        )


        # -------------------------------------------------
        # TRAINING FAILED
        # -------------------------------------------------

        if not encoding_success:

            messagebox.showwarning(
                "Encoding Warning",
                "Student information and image were saved,\n"
                "but face encoding could not be rebuilt.\n\n"
                "Check the PowerShell/VS Code terminal for the error.",
                parent=popup
            )


            add_student_button.config(
                state="normal",
                text="ADD STUDENT"
            )


            select_image_button.config(
                state="normal"
            )


            reload_student_names()

            return
        # -------------------------------------------------
# SAVE STUDENT INFORMATION TO MYSQL
# -------------------------------------------------

db_success, db_message = db_add_student(
    roll_no=roll_no,
    name=student_name,
    department=department,
    year="",
    section=section,
    email="",
    phone="",
    photo=destination_image
)

if not db_success:
    messagebox.showwarning(
        "Database Warning",
        "Face recognition was created successfully,\n"
        "but student information could not be saved to MySQL.\n\n"
        f"Database message:\n{db_message}",
        parent=popup
    )


        # -------------------------------------------------
        # SUCCESS
        # -------------------------------------------------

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
            "The student is ready for attendance.",
            parent=popup
        )


        # -------------------------------------------------
        # CLOSE POPUP
        # -------------------------------------------------

        popup.destroy()


    # =====================================================
    # BUTTON FRAME
    # =====================================================

    button_frame = tk.Frame(
        popup,
        bg="light steel blue"
    )


    button_frame.pack(
        pady=15
    )


    # =====================================================
    # ADD STUDENT BUTTON
    # =====================================================

    add_student_button = tk.Button(
        button_frame,
        text="ADD STUDENT",
        command=add_student,
        bg="green2",
        fg="black",
        font=(
            "Arial",
            16,
            "bold"
        ),
        relief="solid",
        borderwidth=4,
        padx=30,
        pady=10
    )


    add_student_button.grid(
        row=0,
        column=0,
        padx=10
    )


    # =====================================================
    # CANCEL BUTTON
    # =====================================================

    cancel_button = tk.Button(
        button_frame,
        text="CANCEL",
        command=popup.destroy,
        bg="tomato",
        fg="black",
        font=(
            "Arial",
            14,
            "bold"
        ),
        relief="solid",
        borderwidth=3,
        padx=30,
        pady=8
    )


    cancel_button.grid(
        row=0,
        column=1,
        padx=10
    )


    # =====================================================
    # FOCUS
    # =====================================================

    roll_entry.focus()


# =========================================================
# REFRESH RECORDS
# =========================================================

def refresh_records():

    reload_student_names()

    load_all_records()

    messagebox.showinfo(
        "Refresh",
        "Student information and attendance records refreshed."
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
        update_clock
    )


# =========================================================
# CREATE MAIN WINDOW
# =========================================================

window = tk.Tk()


window.title(
    "Automated Attendance System"
)


window.geometry(
    "1500x950"
)


window.minsize(
    1500,
    950
)


try:

    window.state(
        "zoomed"
    )

except tk.TclError:

    try:

        window.attributes(
            "-zoomed",
            True
        )

    except tk.TclError:

        pass


window.configure(
    bg="light steel blue"
)


# =========================================================
# SCROLLABLE CONTENT
# =========================================================

outer_container = tk.Frame(
    window,
    bg="light steel blue"
)


outer_container.pack(
    fill="both",
    expand=True
)


main_canvas = tk.Canvas(
    outer_container,
    bg="light steel blue",
    highlightthickness=0
)


outer_scrollbar = ttk.Scrollbar(
    outer_container,
    orient="vertical",
    command=main_canvas.yview
)


main_canvas.configure(
    yscrollcommand=outer_scrollbar.set
)


main_canvas.pack(
    side="left",
    fill="both",
    expand=True
)


outer_scrollbar.pack(
    side="right",
    fill="y"
)


content = tk.Frame(
    main_canvas,
    bg="light steel blue"
)


content_window_id = main_canvas.create_window(
    (0, 0),
    window=content,
    anchor="nw"
)


def _update_scrollregion(event=None):

    main_canvas.configure(
        scrollregion=main_canvas.bbox("all")
    )


def _resize_content_to_canvas(event):

    main_canvas.itemconfig(
        content_window_id,
        width=event.width
    )


content.bind(
    "<Configure>",
    _update_scrollregion
)


main_canvas.bind(
    "<Configure>",
    _resize_content_to_canvas
)


def _on_mousewheel(event):

    if event.num == 4:

        main_canvas.yview_scroll(
            -1,
            "units"
        )

    elif event.num == 5:

        main_canvas.yview_scroll(
            1,
            "units"
        )

    else:

        main_canvas.yview_scroll(
            int(
                -1 * (event.delta / 120)
            ),
            "units"
        )


main_canvas.bind_all(
    "<MouseWheel>",
    _on_mousewheel
)


main_canvas.bind_all(
    "<Button-4>",
    _on_mousewheel
)


main_canvas.bind_all(
    "<Button-5>",
    _on_mousewheel
)


# =========================================================
# TITLE
# =========================================================

title_label = tk.Label(
    content,
    text="AUTOMATED ATTENDANCE SYSTEM",
    font=(
        "Arial",
        28,
        "bold"
    ),
    bg="light steel blue",
    fg="black"
)


title_label.grid(
    row=0,
    column=0,
    columnspan=3,
    pady=20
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
    borderwidth=3
)


photo_frame.grid(
    row=1,
    column=0,
    padx=20,
    pady=10
)


photo_frame.grid_propagate(
    False
)


photo_frame.pack_propagate(
    False
)


image_label = tk.Label(
    photo_frame,
    text="NO ATTENDANCE\nWAITING FOR FACE...",
    font=(
        "Arial",
        15,
        "bold"
    ),
    bg="#34495e",
    fg="white",
    justify="center"
)


image_label.place(
    relx=0.5,
    rely=0.5,
    anchor="center"
)


# =========================================================
# STUDENT DETAILS TITLE
# =========================================================

student_details_title = tk.Label(
    content,
    text="STUDENT DETAILS",
    font=(
        "Arial",
        16,
        "bold"
    ),
    bg="misty rose",
    fg="black",
    relief="solid",
    borderwidth=2,
    padx=15,
    pady=10
)


student_details_title.grid(
    row=2,
    column=0,
    padx=20,
    pady=5
)


# =========================================================
# STUDENT DETAILS
# =========================================================

name_label = tk.Label(
    content,
    text="Waiting for attendance...",
    font=(
        "Arial",
        17,
        "bold"
    ),
    bg="deep sky blue",
    fg="black",
    justify="left",
    relief="solid",
    borderwidth=3,
    padx=15,
    pady=15
)


name_label.grid(
    row=2,
    column=1,
    padx=20,
    pady=5
)


# =========================================================
# SUBJECT
# =========================================================

subject_label = tk.Label(
    content,
    text="Select Subject:",
    font=(
        "Arial",
        15,
        "bold"
    ),
    bg="light steel blue"
)


subject_label.grid(
    row=3,
    column=0,
    padx=10,
    pady=8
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
        "Data Structures"
    ],
    state="readonly",
    font=(
        "Arial",
        14
    ),
    width=20
)


subject_combo.grid(
    row=3,
    column=1,
    padx=10,
    pady=8
)


subject_combo.current(
    0
)


# =========================================================
# PERIOD
# =========================================================

period_label = tk.Label(
    content,
    text="Select Period:",
    font=(
        "Arial",
        15,
        "bold"
    ),
    bg="light steel blue"
)


period_label.grid(
    row=4,
    column=0,
    padx=10,
    pady=8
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
        "8"
    ],
    state="readonly",
    font=(
        "Arial",
        14
    ),
    width=20
)


period_combo.grid(
    row=4,
    column=1,
    padx=10,
    pady=8
)


period_combo.current(
    0
)


# =========================================================
# TAKE ATTENDANCE BUTTON
# =========================================================

button = tk.Button(
    content,
    text="TAKE ATTENDANCE",
    command=take_attendance,
    bg="green2",
    fg="black",
    font=(
        "Arial",
        20,
        "bold"
    ),
    relief="solid",
    borderwidth=4,
    padx=20,
    pady=10
)


button.grid(
    row=5,
    column=0,
    columnspan=2,
    pady=15
)


# =========================================================
# ADD NEW STUDENT BUTTON
# =========================================================

add_student_button = tk.Button(
    content,
    text="ADD NEW STUDENT",
    command=open_add_student_window,
    bg="deepskyblue",
    fg="black",
    font=(
        "Arial",
        18,
        "bold"
    ),
    relief="solid",
    borderwidth=4,
    padx=25,
    pady=10
)


add_student_button.grid(
    row=6,
    column=0,
    columnspan=2,
    pady=8
)


# =========================================================
# REFRESH BUTTON
# =========================================================

refresh_button = tk.Button(
    content,
    text="REFRESH ALL RECORDS",
    command=refresh_records,
    bg="orange",
    fg="black",
    font=(
        "Arial",
        14,
        "bold"
    ),
    relief="solid",
    borderwidth=3
)


refresh_button.grid(
    row=7,
    column=0,
    columnspan=2,
    pady=5
)


# =========================================================
# TOTAL RECORDS
# =========================================================

record_count_label = tk.Label(
    content,
    text="TOTAL ATTENDANCE RECORDS : 0",
    font=(
        "Arial",
        15,
        "bold"
    ),
    bg="light steel blue"
)


record_count_label.grid(
    row=8,
    column=0,
    columnspan=2,
    pady=5
)


# =========================================================
# ATTENDANCE TABLE
# =========================================================

style = ttk.Style()


style.configure(
    "Custom.Treeview",
    font=(
        "Arial",
        13
    ),
    rowheight=35
)


style.configure(
    "Custom.Treeview.Heading",
    font=(
        "Arial",
        14,
        "bold"
    )
)


tree = ttk.Treeview(
    content,
    columns=(
        "No.",
        "Roll NO",
        "Subject",
        "Period",
        "Time",
        "Date"
    ),
    show="headings",
    style="Custom.Treeview"
)


# =========================================================
# TABLE HEADINGS
# =========================================================

tree.heading(
    "No.",
    text="No."
)


tree.heading(
    "Roll NO",
    text="Roll NO"
)


tree.heading(
    "Subject",
    text="Subject"
)


tree.heading(
    "Period",
    text="Period"
)


tree.heading(
    "Time",
    text="Time"
)


tree.heading(
    "Date",
    text="Date"
)


# =========================================================
# TABLE COLUMNS
# =========================================================

tree.column(
    "No.",
    width=60,
    anchor="center"
)


tree.column(
    "Roll NO",
    width=180,
    anchor="center"
)


tree.column(
    "Subject",
    width=180,
    anchor="center"
)


tree.column(
    "Period",
    width=80,
    anchor="center"
)


tree.column(
    "Time",
    width=120,
    anchor="center"
)


tree.column(
    "Date",
    width=120,
    anchor="center"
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
    sticky="nsew"
)


# =========================================================
# TABLE SCROLLBAR
# =========================================================

scrollbar = ttk.Scrollbar(
    content,
    orient="vertical",
    command=tree.yview
)


scrollbar.grid(
    row=1,
    column=3,
    rowspan=8,
    sticky="ns"
)


tree.configure(
    yscrollcommand=scrollbar.set
)


# =========================================================
# CLOCK
# =========================================================

clock = tk.Label(
    content,
    text="",
    font=(
        "Arial",
        22,
        "bold"
    ),
    bg="black",
    fg="lime",
    relief="ridge",
    borderwidth=3,
    padx=20,
    pady=10,
    anchor="center"
)


clock.grid(
    row=9,
    column=0,
    columnspan=3,
    padx=20,
    pady=15,
    sticky="ew"
)


# =========================================================
# GRID CONFIGURATION
# =========================================================

content.grid_columnconfigure(
    2,
    weight=1
)


content.grid_rowconfigure(
    1,
    weight=1
)


# =========================================================
# CREATE ATTENDANCE CSV
# =========================================================

if not os.path.exists(
    ATTENDANCE_FILE
):

    with open(
        ATTENDANCE_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(
            file
        )

        writer.writerow([
            "Roll NO",
            "Subject",
            "Period",
            "Time",
            "Date"
        ])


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