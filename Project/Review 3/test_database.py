
from database import get_connection


def test_database():
    connection = get_connection()
    cursor = connection.cursor()

    print("\n========== FACULTY RECORDS ==========")
    cursor.execute("SELECT * FROM faculty")
    for row in cursor.fetchall():
        print(dict(row))

    print("\n========== CLASSROOM RECORDS ==========")
    cursor.execute("SELECT * FROM rooms")
    for row in cursor.fetchall():
        print(dict(row))

    print("\n========== TIMETABLE RECORDS ==========")
    cursor.execute("""
        SELECT
            faculty.faculty_name,
            timetable.subject,
            timetable.day,
            timetable.start_time,
            timetable.end_time,
            rooms.room_number
        FROM timetable
        JOIN faculty
            ON timetable.faculty_id = faculty.faculty_id
        JOIN rooms
            ON timetable.room_id = rooms.room_id
        ORDER BY timetable.start_time
    """)

    for row in cursor.fetchall():
        print(dict(row))

    connection.close()


if __name__ == "__main__":
    test_database()
