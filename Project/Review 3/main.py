
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import json
import re
from datetime import datetime

from backend.gemini_service import understand_question
from backend.mcp_server.server import mcp
from mcp import Client


# Create FastAPI application
app = FastAPI(
    title="Faculty Timetable Assistant",
    description="AI-powered faculty timetable and classroom assistant",
    version="1.6"
)


# Allow frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request format for chatbot
class ChatRequest(BaseModel):
    question: str


# Request format for weekly timetable
class WeeklyTimetableRequest(BaseModel):
    faculty_name: str


# Convert different time formats into 24-hour HH:MM format
def normalize_time(time_value):

    if time_value is None:
        return None

    value = str(time_value).strip().upper()

    formats = [
        "%H:%M",
        "%I:%M %p",
        "%I %p",
        "%I:%M%p",
        "%I%p",
        "%H"
    ]

    for time_format in formats:
        try:
            return datetime.strptime(
                value,
                time_format
            ).strftime("%H:%M")
        except ValueError:
            continue

    return value


# Convert 24-hour time into 12-hour AM/PM format
def format_time_12h(time_value: str) -> str:

    return datetime.strptime(
        time_value.strip(),
        "%H:%M"
    ).strftime("%I:%M %p")


# Extract an explicitly mentioned weekday
def extract_requested_day(question: str):

    days = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday"
    ]

    pattern = r"\b(" + "|".join(days) + r")\b"

    match = re.search(
        pattern,
        question,
        re.IGNORECASE
    )

    if match:
        return match.group(1).capitalize()

    return None


# Format actual MCP results for chatbot display
def format_chat_answer(action: str, raw_answer: str):

    if not raw_answer:
        return "No information was returned."

    lines = raw_answer.strip().splitlines()

    # Faculty timetable
    if action == "get_faculty_timetable":

        heading = lines[0].rstrip(":") if lines else "Faculty Timetable"

        formatted = [
            "📅 " + heading,
            "━━━━━━━━━━━━━━━━━━━━━━━━"
        ]

        for line in lines[1:]:

            match = re.match(
                r"(\d{2}:\d{2})\s*-\s*(\d{2}:\d{2}):\s*(.+?),\s*Room\s*(.+?),\s*(.+)",
                line
            )

            if match:
                start, end, subject, room, building = match.groups()

                formatted.extend([
                    "",
                    f"🕒 {format_time_12h(start)} – {format_time_12h(end)}",
                    f"📘 Subject: {subject}",
                    f"🏫 Room: {room}",
                    f"📍 Building: {building}"
                ])

            else:
                formatted.append(line)

        return "\n".join(formatted)

    # Next lecture
    if action == "get_next_lecture":

        if raw_answer.startswith("No upcoming lecture"):
            return "📅 Next Lecture\n\n" + raw_answer

        match = re.search(
            r"Next lecture for (.+?):\s*(.+?) from (\d{2}:\d{2}) to (\d{2}:\d{2}) in Room (.+?)\.",
            raw_answer
        )

        if match:
            faculty, subject, start, end, room = match.groups()

            return (
                "⏰ YOUR NEXT LECTURE\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"👨‍🏫 Faculty: {faculty}\n"
                f"📘 Subject: {subject}\n"
                f"🕒 Time: {format_time_12h(start)} – {format_time_12h(end)}\n"
                f"🏫 Room: {room}"
            )

        return raw_answer

    # Classroom schedule
    if action == "get_room_schedule":

        heading = lines[0].rstrip(":") if lines else "Room Schedule"

        formatted = [
            "🏫 " + heading,
            "━━━━━━━━━━━━━━━━━━━━━━━━"
        ]

        for line in lines[1:]:

            match = re.match(
                r"(\d{2}:\d{2})\s*-\s*(\d{2}:\d{2}):\s*(.+?)\s*\((.+?)\)",
                line
            )

            if match:
                start, end, subject, faculty = match.groups()

                formatted.extend([
                    "",
                    f"🕒 {format_time_12h(start)} – {format_time_12h(end)}",
                    f"📘 Subject: {subject}",
                    f"👨‍🏫 Faculty: {faculty}"
                ])

            else:
                formatted.append(line)

        return "\n".join(formatted)

    # Free classrooms
    if action == "find_free_rooms":

        heading = lines[0].rstrip(":") if lines else "Free Classrooms"

        heading = re.sub(
            r"\b(\d{2}:\d{2})\b",
            lambda match: format_time_12h(match.group(1)),
            heading
        )

        formatted = [
            "🟢 " + heading,
            "━━━━━━━━━━━━━━━━━━━━━━━━"
        ]

        for line in lines[1:]:

            match = re.match(
                r"Room\s+(.+?)\s*-\s*(.+)",
                line
            )

            if match:
                room, building = match.groups()

                formatted.append(
                    f"🏫 Room {room}  |  📍 {building}"
                )

            else:
                formatted.append(line)

        return "\n".join(formatted)

    return raw_answer


# Home route
@app.get("/")
async def home():

    return {
        "message": "Faculty Timetable Assistant API is running!"
    }


# Chat endpoint
@app.post("/chat")
async def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Please enter a question."
        )

    try:

        # Step 1: Understand the question using Gemini
        intent = understand_question(question)

        # Step 2: Preserve the explicitly requested day
        requested_day = extract_requested_day(question)

        if requested_day:
            intent["day"] = requested_day

        action = intent.get("action")

        # Step 3: Handle general questions
        if action == "general":

            return {
                "question": question,
                "answer": intent.get(
                    "message",
                    "Hello! I can help with faculty timetables and classroom schedules."
                )
            }

        # Handle clarification
        if action == "clarification":

            return {
                "question": question,
                "answer": intent.get(
                    "message",
                    "Please provide more details."
                )
            }

        # Step 4: Prepare MCP tool arguments
        tool_arguments = {

            "get_faculty_timetable": {
                "faculty_name": intent.get("faculty_name"),
                "day": intent.get("day")
            },

            "get_next_lecture": {
                "faculty_name": intent.get("faculty_name"),
                "day": intent.get("day"),
                "current_time": intent.get("current_time")
            },

            "get_room_schedule": {
                "room_number": intent.get("room_number"),
                "day": intent.get("day")
            },

            "find_free_rooms": {
                "day": intent.get("day"),
                "start_time": intent.get("start_time"),
                "end_time": intent.get("end_time")
            }
        }

        if action not in tool_arguments:

            return {
                "question": question,
                "answer": "I could not identify the required timetable operation."
            }

        arguments = tool_arguments[action]

        # Step 5: Normalize time values before calling MCP
        time_parameters = [
            "start_time",
            "end_time",
            "current_time"
        ]

        for parameter in time_parameters:

            if parameter in arguments and arguments[parameter] is not None:

                arguments[parameter] = normalize_time(
                    arguments[parameter]
                )

        # Step 6: Check required parameters
        missing_parameters = [
            key for key, value in arguments.items()
            if value is None or value == ""
        ]

        if missing_parameters:

            return {
                "question": question,
                "answer": (
                    "Please provide the following information: "
                    + ", ".join(missing_parameters)
                )
            }

        # Step 7: Call the MCP tool
        async with Client(mcp) as mcp_client:

            result = await mcp_client.call_tool(
                action,
                arguments
            )

        # Step 8: Extract actual database results
        answer_parts = []

        for item in result.content:

            if hasattr(item, "text"):
                answer_parts.append(item.text)

        raw_answer = "\n".join(answer_parts)

        # Step 9: Format the answer
        answer = format_chat_answer(
            action,
            raw_answer
        )

        return {
            "question": question,
            "detected_action": action,
            "answer": answer
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# Weekly timetable endpoint
@app.post("/weekly-timetable")
async def weekly_timetable(request: WeeklyTimetableRequest):

    faculty_name = request.faculty_name.strip()

    if not faculty_name:

        raise HTTPException(
            status_code=400,
            detail="Please select a faculty member."
        )

    try:

        async with Client(mcp) as mcp_client:

            result = await mcp_client.call_tool(
                "get_weekly_faculty_timetable",
                {
                    "faculty_name": faculty_name
                }
            )

        response_text = ""

        for item in result.content:

            if hasattr(item, "text"):
                response_text += item.text

        if not response_text:

            raise HTTPException(
                status_code=404,
                detail="No weekly timetable information was returned."
            )

        timetable_data = json.loads(response_text)

        return timetable_data

    except HTTPException:
        raise

    except json.JSONDecodeError:

        raise HTTPException(
            status_code=500,
            detail="Could not read the weekly timetable data."
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# Run directly if needed
if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )
