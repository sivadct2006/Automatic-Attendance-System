from database.student_db import add_student, get_all_students


success, message = add_student(
    roll_no="TEST001",
    name="Test Student",
    department="CSE",
    year="3",
    section="A",
    email="test@gmail.com",
    phone="9876543210",
    photo="test.jpg"
)

print("Success:", success)
print("Message:", message)

print("\nStudents in database:")
print(get_all_students())