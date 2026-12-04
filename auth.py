"""
auth.py

Shared authentication helpers used by Login.py, GUI.py and
StudentPortal.py.

Credentials are stored in users.json as:

{
    "students": {
        "<roll_no>": {"password": "<salt>$<hash>", "name": "..."}
    },
    "faculty": {
        "<username>": {"password": "<salt>$<hash>", "name": "..."}
    }
}

Passwords are never stored in plain text -- each one is hashed with
a random per-user salt using SHA-256. This is not bank-grade
security, but it's a legitimate, dependency-free way to avoid
storing readable passwords, which is the right thing to demonstrate
in a college project.
"""

import os
import json
import hashlib
import secrets


BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

USERS_FILE = os.path.join(
    BASE_DIR,
    "users.json"
)

ROLL_FILE = os.path.join(
    BASE_DIR,
    "Roll_Numbers.json"
)


# =========================================================
# LOAD / SAVE
# =========================================================

def _default_users():

    return {
        "students": {},
        "faculty": {}
    }


def load_users():

    if not os.path.exists(USERS_FILE):

        save_users(_default_users())

    try:

        with open(
            USERS_FILE,
            "r"
        ) as file:

            return json.load(file)

    except Exception:

        return _default_users()


def save_users(users):

    with open(
        USERS_FILE,
        "w"
    ) as file:

        json.dump(
            users,
            file,
            indent=4
        )


# =========================================================
# PASSWORD HASHING
# =========================================================

def hash_password(password, salt=None):

    if salt is None:

        salt = secrets.token_hex(8)

    digest = hashlib.sha256(
        (salt + password).encode("utf-8")
    ).hexdigest()

    return f"{salt}${digest}"


def verify_password(password, stored):

    try:

        salt, digest = stored.split("$", 1)

    except ValueError:

        return False

    check = hashlib.sha256(
        (salt + password).encode("utf-8")
    ).hexdigest()

    return check == digest


# =========================================================
# KNOWN ROLL NUMBERS (already-trained students only)
# =========================================================

def known_roll_numbers():
    """
    Returns the list of roll numbers that already have a trained
    face (i.e. appear in Roll_Numbers.json). A student can only
    register a login account for a roll number that exists here --
    this stops anyone from creating an account for a roll number
    that isn't actually a real, trained student in the system.
    """

    try:

        with open(
            ROLL_FILE,
            "r"
        ) as file:

            return json.load(file)

    except Exception:

        return []


# =========================================================
# REGISTRATION
# =========================================================

def register_student(roll_no, password, name=""):

    roll_no = roll_no.strip()

    if roll_no == "" or password == "":

        return False, "Roll number and password are required."

    if roll_no not in known_roll_numbers():

        return False, (
            "This roll number is not recognized by the system yet.\n"
            "Ask your faculty to add your photo and re-train the "
            "face recognition model first."
        )

    users = load_users()

    if roll_no in users["students"]:

        return False, "An account for this roll number already exists."

    users["students"][roll_no] = {
        "password": hash_password(password),
        "name": name
    }

    save_users(users)

    return True, "Account created successfully."


def register_faculty(username, password, name=""):

    username = username.strip()

    if username == "" or password == "":

        return False, "Username and password are required."

    users = load_users()

    if username in users["faculty"]:

        return False, "This faculty username already exists."

    users["faculty"][username] = {
        "password": hash_password(password),
        "name": name
    }

    save_users(users)

    return True, "Account created successfully."


# =========================================================
# LOGIN
# =========================================================

def authenticate_student(roll_no, password):

    users = load_users()

    record = users["students"].get(
        roll_no.strip()
    )

    if not record:

        return False

    return verify_password(
        password,
        record["password"]
    )


def authenticate_faculty(username, password):

    users = load_users()

    record = users["faculty"].get(
        username.strip()
    )

    if not record:

        return False

    return verify_password(
        password,
        record["password"]
    )
