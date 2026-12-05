
import asyncio

from mcp import Client
from mcp_server.server import mcp


async def main():
    print("Connecting to MCP server...")

    async with Client(mcp) as client:

        # Display registered tools
        tools = await client.list_tools()

        print("\n========== REGISTERED MCP TOOLS ==========")

        for tool in tools.tools:
            print("-", tool.name)

        # TEST 1: Faculty timetable
        print("\n========== TEST 1: FACULTY TIMETABLE ==========")

        result = await client.call_tool(
            "get_faculty_timetable",
            {
                "faculty_name": "Dr. Anil Kumar",
                "day": "Monday"
            }
        )

        for item in result.content:
            if hasattr(item, "text"):
                print(item.text)

        # TEST 2: Next lecture
        print("\n========== TEST 2: NEXT LECTURE ==========")

        result = await client.call_tool(
            "get_next_lecture",
            {
                "faculty_name": "Dr. Anil Kumar",
                "day": "Monday",
                "current_time": "10:30"
            }
        )

        for item in result.content:
            if hasattr(item, "text"):
                print(item.text)

        # TEST 3: Room schedule
        print("\n========== TEST 3: ROOM SCHEDULE ==========")

        result = await client.call_tool(
            "get_room_schedule",
            {
                "room_number": "101",
                "day": "Monday"
            }
        )

        for item in result.content:
            if hasattr(item, "text"):
                print(item.text)

        # TEST 4: Free classrooms
        print("\n========== TEST 4: FREE CLASSROOMS ==========")

        result = await client.call_tool(
            "find_free_rooms",
            {
                "day": "Monday",
                "start_time": "10:00",
                "end_time": "11:00"
            }
        )

        for item in result.content:
            if hasattr(item, "text"):
                print(item.text)

    print("\nAll MCP tool tests completed!")


if __name__ == "__main__":
    asyncio.run(main())
