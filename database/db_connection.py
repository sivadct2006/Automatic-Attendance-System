import mysql.connector
from mysql.connector import Error


def get_connection():
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="root",
            database="attendance_system",
            port=3306
        )

        if connection.is_connected():
            print("MySQL database connected successfully.")
            return connection

    except Error as e:
        print("MySQL connection error:", e)

    return None


if __name__ == "__main__":
    connection = get_connection()

    if connection:
        connection.close()
        print("Connection test completed.")