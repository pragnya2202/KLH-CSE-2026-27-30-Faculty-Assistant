
import sqlite3
import re
import json
from pathlib import Path

from mcp.server.mcpserver import MCPServer


# Locate the SQLite database
BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "timetable.db"

# Create MCP server
mcp = MCPServer("Faculty Timetable Assistant")


def get_connection():
    """Connect to the SQLite database."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def validate_day(day: str):
    """Check whether the supplied day is valid."""
    days = [
        "Monday", "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday"
    ]

    for valid_day in days:
        if day.strip().lower() == valid_day.lower():
            return valid_day

    raise ValueError("Invalid day. Please enter a valid weekday.")


def validate_time(time_value: str):
    """Validate time in HH:MM format."""
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", time_value):
        raise ValueError("Invalid time. Use HH:MM format, such as 09:30.")


# TOOL 1: Get a faculty member's timetable
@mcp.tool()
def get_faculty_timetable(faculty_name: str, day: str) -> str:
    """Get all classes scheduled for a faculty member on a particular day."""

    day = validate_day(day)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            f.faculty_name,
            t.subject,
            t.day,
            t.start_time,
            t.end_time,
            r.room_number,
            r.building
        FROM timetable t
        JOIN faculty f ON t.faculty_id = f.faculty_id
        JOIN rooms r ON t.room_id = r.room_id
        WHERE LOWER(f.faculty_name) = LOWER(?)
        AND LOWER(t.day) = LOWER(?)
        ORDER BY t.start_time
    """, (faculty_name.strip(), day))

    records = cursor.fetchall()
    connection.close()

    if not records:
        return f"No timetable found for {faculty_name} on {day}."

    result = [f"Timetable for {faculty_name} on {day}:"]

    for row in records:
        result.append(
            f"{row['start_time']} - {row['end_time']}: "
            f"{row['subject']}, Room {row['room_number']}, "
            f"{row['building']}"
        )

    return "\n".join(result)


# TOOL 2: Get the next lecture
@mcp.tool()
def get_next_lecture(
    faculty_name: str,
    day: str,
    current_time: str
) -> str:
    """Find the next lecture for a faculty member after a given time."""

    day = validate_day(day)
    validate_time(current_time)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            t.subject,
            t.start_time,
            t.end_time,
            r.room_number
        FROM timetable t
        JOIN faculty f ON t.faculty_id = f.faculty_id
        JOIN rooms r ON t.room_id = r.room_id
        WHERE LOWER(f.faculty_name) = LOWER(?)
        AND LOWER(t.day) = LOWER(?)
        AND t.start_time >= ?
        ORDER BY t.start_time
        LIMIT 1
    """, (faculty_name.strip(), day, current_time))

    record = cursor.fetchone()
    connection.close()

    if not record:
        return f"No upcoming lecture found for {faculty_name} on {day}."

    return (
        f"Next lecture for {faculty_name}: "
        f"{record['subject']} from {record['start_time']} "
        f"to {record['end_time']} in Room {record['room_number']}."
    )


# TOOL 3: Get a classroom's schedule
@mcp.tool()
def get_room_schedule(room_number: str, day: str) -> str:
    """Get all classes scheduled in a particular classroom on a given day."""

    day = validate_day(day)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            t.subject,
            f.faculty_name,
            t.start_time,
            t.end_time,
            r.room_number
        FROM timetable t
        JOIN faculty f ON t.faculty_id = f.faculty_id
        JOIN rooms r ON t.room_id = r.room_id
        WHERE r.room_number = ?
        AND LOWER(t.day) = LOWER(?)
        ORDER BY t.start_time
    """, (room_number.strip(), day))

    records = cursor.fetchall()
    connection.close()

    if not records:
        return f"No classes scheduled in Room {room_number} on {day}."

    result = [f"Schedule for Room {room_number} on {day}:"]

    for row in records:
        result.append(
            f"{row['start_time']} - {row['end_time']}: "
            f"{row['subject']} ({row['faculty_name']})"
        )

    return "\n".join(result)


# TOOL 4: Find free classrooms
@mcp.tool()
def find_free_rooms(
    day: str,
    start_time: str,
    end_time: str
) -> str:
    """Find classrooms that are free for the entire requested time interval."""

    day = validate_day(day)
    validate_time(start_time)
    validate_time(end_time)

    if start_time >= end_time:
        return "Invalid time interval. End time must be later than start time."

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT room_number, building
        FROM rooms
        WHERE room_id NOT IN (
            SELECT room_id
            FROM timetable
            WHERE LOWER(day) = LOWER(?)
            AND start_time < ?
            AND end_time > ?
        )
        ORDER BY room_number
    """, (day, end_time, start_time))

    records = cursor.fetchall()
    connection.close()

    if not records:
        return (
            f"No free classrooms found on {day} "
            f"between {start_time} and {end_time}."
        )

    result = [
        f"Free classrooms on {day} "
        f"between {start_time} and {end_time}:"
    ]

    for row in records:
        result.append(
            f"Room {row['room_number']} - {row['building']}"
        )

    return "\n".join(result)


# TOOL 5: Get a faculty member's complete weekly timetable
@mcp.tool()
def get_weekly_faculty_timetable(faculty_name: str) -> str:
    """Get all scheduled classes for a faculty member from Monday to Saturday."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            f.faculty_name,
            t.subject,
            t.day,
            t.start_time,
            t.end_time,
            r.room_number,
            r.building
        FROM timetable t
        JOIN faculty f ON t.faculty_id = f.faculty_id
        JOIN rooms r ON t.room_id = r.room_id
        WHERE LOWER(f.faculty_name) = LOWER(?)
        AND LOWER(t.day) IN (
            'monday', 'tuesday', 'wednesday',
            'thursday', 'friday', 'saturday'
        )
        ORDER BY
            CASE LOWER(t.day)
                WHEN 'monday' THEN 1
                WHEN 'tuesday' THEN 2
                WHEN 'wednesday' THEN 3
                WHEN 'thursday' THEN 4
                WHEN 'friday' THEN 5
                WHEN 'saturday' THEN 6
            END,
            t.start_time
    """, (faculty_name.strip(),))

    records = cursor.fetchall()
    connection.close()

    if not records:
        return json.dumps({
            "message": "No weekly timetable found for " + faculty_name + ".",
            "timetable": []
        })

    timetable = [dict(row) for row in records]

    return json.dumps({
        "faculty_name": faculty_name,
        "timetable": timetable
    })


# Run MCP server
if __name__ == "__main__":
    mcp.run(transport="stdio")
