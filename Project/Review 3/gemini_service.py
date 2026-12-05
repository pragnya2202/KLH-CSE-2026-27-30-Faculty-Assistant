
import os
import json

from dotenv import load_dotenv
from google import genai
from google.genai import types


# Locate the project folder
BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

# Load the .env file
ENV_PATH = os.path.join(BASE_DIR, ".env")
load_dotenv(ENV_PATH)


# Read Gemini API key
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError(
        "GEMINI_API_KEY not found. Please check your .env file."
    )


# Create Gemini client
client = genai.Client(api_key=API_KEY)


# Gemini model
MODEL_NAME = "gemini-3.5-flash-lite"


def understand_question(question: str) -> dict:
    """
    Understand a faculty question and identify
    the required MCP operation.
    """

    if not question or not question.strip():
        return {
            "action": "clarification",
            "message": "Please enter your question."
        }

    prompt = f"""
You are an AI assistant for a university faculty timetable system.

Understand the faculty member's question and identify
which operation is required.

Available operations:

1. get_faculty_timetable
   Required: faculty_name, day

2. get_next_lecture
   Required: faculty_name, day, current_time

3. get_room_schedule
   Required: room_number, day

4. find_free_rooms
   Required: day, start_time, end_time

5. general
   For greetings or unrelated questions.

IMPORTANT RULES:

- Do not invent faculty names, room numbers, dates or times.
- Extract only information clearly provided by the user.
- If information is missing, use null.
- Do not assume today's day or current time.
- If the question is ambiguous, request clarification.
- Do not provide fictional timetable results.
- Return only valid JSON. Do not use Markdown.

Return this JSON structure:

{{
    "action": "operation_name",
    "faculty_name": null,
    "day": null,
    "current_time": null,
    "room_number": null,
    "start_time": null,
    "end_time": null,
    "message": null
}}

Faculty member's question:
{question}
"""

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0
            )
        )

        if not response.text:
            raise ValueError(
                "Gemini returned an empty response."
            )

        result = json.loads(response.text)

        allowed_actions = {
            "get_faculty_timetable",
            "get_next_lecture",
            "get_room_schedule",
            "find_free_rooms",
            "general",
            "clarification"
        }

        if result.get("action") not in allowed_actions:
            raise ValueError(
                "Gemini returned an unknown action."
            )

        return result

    except Exception as error:
        raise RuntimeError(
            f"Unable to understand the question: {error}"
        ) from error
