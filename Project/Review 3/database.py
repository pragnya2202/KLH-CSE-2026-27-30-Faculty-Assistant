
import sqlite3
from pathlib import Path

# Database file location
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "timetable.db"


def get_connection():
    """Create and return a database connection."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def create_tables():
    """Create all required database tables."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS faculty (
            faculty_id INTEGER PRIMARY KEY AUTOINCREMENT,
            faculty_name TEXT NOT NULL,
            department TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            room_id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_number TEXT NOT NULL UNIQUE,
            building TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS timetable (
            timetable_id INTEGER PRIMARY KEY AUTOINCREMENT,
            faculty_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            day TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            FOREIGN KEY (faculty_id) REFERENCES faculty(faculty_id),
            FOREIGN KEY (room_id) REFERENCES rooms(room_id)
        )
    """)

    connection.commit()
    connection.close()

    print("Database tables created successfully!")


def insert_sample_data():
    """Insert fictional faculty, classrooms and weekly timetable data."""

    connection = get_connection()
    cursor = connection.cursor()

    # 1. Faculty records
    faculty_records = [
        (1, "Dr. Anil Kumar", "CSE"),
        (2, "Dr. Priya Sharma", "CSE"),
        (3, "Prof. Ravi Teja", "ECE"),
        (4, "Dr. Sneha Reddy", "IT")
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO faculty
        (faculty_id, faculty_name, department)
        VALUES (?, ?, ?)
    """, faculty_records)

    # 2. Classroom records
    room_records = [
        (1, "101", "Block A"),
        (2, "102", "Block A"),
        (3, "201", "Block B"),
        (4, "202", "Block B"),
        (5, "301", "Block C"),
        (6, "302", "Block C")
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO rooms
        (room_id, room_number, building)
        VALUES (?, ?, ?)
    """, room_records)

    connection.commit()

    # 3. Working days
    days = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday"
    ]

    # 4. Lecture timings
    time_slots = [
        ("09:00", "10:00"),
        ("10:00", "11:00"),
        ("11:00", "12:00"),
        ("13:00", "14:00"),
        ("14:00", "15:00")
    ]

    # 5. Subjects assigned to each faculty
    faculty_subjects = {
        1: [
            "Python Programming",
            "Database Management",
            "Software Engineering",
            "Operating Systems",
            "Data Science"
        ],
        2: [
            "Data Structures",
            "Computer Networks",
            "Java Programming",
            "Machine Learning",
            "Web Technologies"
        ],
        3: [
            "Digital Electronics",
            "Computer Architecture",
            "Signal Processing",
            "Embedded Systems",
            "VLSI Design"
        ],
        4: [
            "Web Development",
            "Cloud Computing",
            "Cyber Security",
            "Artificial Intelligence",
            "Data Analytics"
        ]
    }

    # 6. Add classes without creating faculty or room conflicts
    cursor.execute("DELETE FROM timetable")
    for day in days:

        for faculty_id in faculty_subjects:

            subjects = faculty_subjects[faculty_id]

            for slot_index, (start_time, end_time) in enumerate(time_slots):

                subject = subjects[(slot_index + days.index(day)) % len(subjects)]

                # Check whether the faculty already has a class
                faculty_conflict = cursor.execute("""
                    SELECT 1
                    FROM timetable
                    WHERE faculty_id = ?
                    AND day = ?
                    AND start_time < ?
                    AND end_time > ?
                    LIMIT 1
                """, (
                    faculty_id,
                    day,
                    end_time,
                    start_time
                )).fetchone()

                if faculty_conflict:
                    continue

                # Find a classroom that is free during this time
                available_room = None

                for room_id in [1, 2, 3, 4, 5, 6]:

                    room_conflict = cursor.execute("""
                        SELECT 1
                        FROM timetable
                        WHERE room_id = ?
                        AND day = ?
                        AND start_time < ?
                        AND end_time > ?
                        LIMIT 1
                    """, (
                        room_id,
                        day,
                        end_time,
                        start_time
                    )).fetchone()

                    if not room_conflict:
                        available_room = room_id
                        break

                if available_room is None:
                    print(
                        f"No free classroom for faculty {faculty_id} "
                        f"on {day} at {start_time}"
                    )
                    continue

                cursor.execute("""
                    INSERT INTO timetable
                    (faculty_id, room_id, subject, day, start_time, end_time)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    faculty_id,
                    available_room,
                    subject,
                    day,
                    start_time,
                    end_time
                ))

    connection.commit()
    connection.close()

    print("Sample faculty and timetable data inserted successfully!")


if __name__ == "__main__":
    create_tables()
    insert_sample_data()
