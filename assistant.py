import json
import os
from openai import OpenAI
from booking_tools import equipment_list, check_availability, create_booking, get_bookings, modify_booking, cancel_booking

TOOLS = [
 {"type":"function","function":{"name":"list_equipment","description":"List active equipment in the database.","parameters":{"type":"object","properties":{},"additionalProperties":False}}},
 {"type":"function","function":{"name":"check_availability","description":"Check real database availability for one equipment item and exact time range. Use before promising availability.","parameters":{"type":"object","properties":{"equipment_name":{"type":"string"},"start_time":{"type":"string","description":"YYYY-MM-DD HH:MM, 24-hour"},"end_time":{"type":"string","description":"YYYY-MM-DD HH:MM, 24-hour"}},"required":["equipment_name","start_time","end_time"],"additionalProperties":False}}},
 {"type":"function","function":{"name":"create_booking","description":"Create a confirmed reservation after the user explicitly asks to book. Always collect the booker's name and exact equipment/date/start/end time. The database checks conflicts.","parameters":{"type":"object","properties":{"equipment_name":{"type":"string"},"booked_by":{"type":"string"},"start_time":{"type":"string","description":"YYYY-MM-DD HH:MM, 24-hour"},"end_time":{"type":"string","description":"YYYY-MM-DD HH:MM, 24-hour"},"purpose":{"type":"string"}},"required":["equipment_name","booked_by","start_time","end_time"],"additionalProperties":False}}},
 {"type":"function","function":{"name":"get_bookings","description":"Retrieve reservations. Filter by exact booker name or booking ID, or show all when no filter is supplied.","parameters":{"type":"object","properties":{"booked_by":{"type":"string"},"booking_id":{"type":"integer"}},"additionalProperties":False}}},
 {"type":"function","function":{"name":"modify_booking","description":"Modify a confirmed booking by ID. Supply only changed time or equipment fields. Database checks overlap.","parameters":{"type":"object","properties":{"booking_id":{"type":"integer"},"start_time":{"type":"string"},"end_time":{"type":"string"},"equipment_name":{"type":"string"}},"required":["booking_id"],"additionalProperties":False}}},
 {"type":"function","function":{"name":"cancel_booking","description":"Cancel a confirmed reservation by booking ID. Only call when user clearly requests cancellation.","parameters":{"type":"object","properties":{"booking_id":{"type":"integer"}},"required":["booking_id"],"additionalProperties":False}}},
]
FUNCTIONS = {"list_equipment":lambda **kw: equipment_list(), "check_availability":check_availability, "create_booking":create_booking, "get_bookings":get_bookings, "modify_booking":modify_booking, "cancel_booking":cancel_booking}


SYSTEM = """You are CineBook, a friendly and careful film production studio booking assistant.

You help users book film production resources such as Film Shooting Studio, Green Screen Studio, Sound Recording Booth, Video Editing Suite, and Lighting & Grip Room.

Use the available tools for all factual information about resources, availability, and reservations. Never invent availability or booking records. Only confirm an operation when the tool reports success.

Ask concise follow-up questions when required details are missing.

Resolve dates using the current date 2026-12-12. Use the user's local time and convert dates and times to YYYY-MM-DD HH:MM format. If a date or time is ambiguous, ask for clarification.

Before creating a reservation, collect the resource name, booking date, start time, end time, and booker's name. If the user clearly provides all details and explicitly requests a booking, proceed.

Check availability before booking. The booking tool must independently validate conflicts to prevent overlapping reservations.

Never modify or cancel a reservation without its booking ID. Ask for the ID if it is missing.

Be concise, friendly, and professional. Use the studio resource names returned by the database. Do not refer to the resources as cameras or general equipment."""



def chat_with_tools(messages):
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to your .env file.")

    client = OpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1"
    )

    history = [{"role": "system", "content": SYSTEM}]

    for m in messages[-12:]:
        if m["role"] in ("user", "assistant"):
            history.append({
                "role": m["role"],
                "content": m["content"]
            })

    for _ in range(6):
        response = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            messages=history,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0.2
        )

        message = response.choices[0].message

        if not message.tool_calls:
            return message.content or "I couldn't generate a response. Please try again."

        history.append(message.model_dump(exclude_none=True))

        for call in message.tool_calls:
            name = call.function.name

            try:
                args = json.loads(call.function.arguments or "{}")
                result = FUNCTIONS[name](**args)
            except Exception as exc:
                result = {"error": str(exc)}

            history.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(result, default=str)
            })

    return "I reached the tool-call limit. Please rephrase your request."
