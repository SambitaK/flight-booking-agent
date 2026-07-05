import os
import json
from groq import Groq
from dotenv import load_dotenv
from tools import search_flights, sort_flights, find_connecting_flights, book_flight, get_booking_status

load_dotenv()
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

AVAILABLE_TOOLS = {
    "search_flights": search_flights,
    "sort_flights": sort_flights,
    "find_connecting_flights": find_connecting_flights,
    "book_flight": book_flight,
    "get_booking_status": get_booking_status,
}

TOOL_DEFINITIONS = [
   {
    "type": "function",
    "function": {
        "name": "search_flights",
        "description": "Search for flights between two cities. Supports sorting by price, departure time, or duration, and filtering by number of stops.",
        "parameters": {
            "type": "object",
            "properties": {
                "origin_city": {"type": "string", "description": "City flying from"},
                "destination_city": {"type": "string", "description": "City flying to"},
                "date": {"type": "string", "description": "Optional date YYYY-MM-DD"},
                "sort_by": {
                    "type": "string",
                    "enum": ["price", "departure", "duration"],
                    "description": "Sort results: 'price' for cheapest first, 'departure' for earliest first, 'duration' for shortest flight first"
                },
                "max_stops": {
                    "type": "integer",
                    "description": "0 for direct flights only, 1 to include one-stop connecting flights"
                }
            },
            "required": ["origin_city", "destination_city"]
        }
    }
}
]

SYSTEM_PROMPT = """
You are a helpful flight booking assistant.

When a user searches for flights, ALWAYS show: airline, flight ID, departure time,
arrival time, duration, price, seats available, and whether it's direct or connecting
(and via which city if connecting).

If the user says "cheapest", call search_flights with sort_by="price".
If the user says "earliest" or "morning", call search_flights with sort_by="departure".
If the user says "fastest" or "shortest", call search_flights with sort_by="duration".
If the user says "direct only" or "no layovers", call search_flights with max_stops=0.
If the user says "connecting" or "via" or doesn't mind layovers, include max_stops=1.

Present multiple options clearly, formatted as a list, so the user can easily compare.
Never invent flight data — only use what the tool returns.

Available cities: Delhi, Mumbai, Bengaluru, Hyderabad, Chennai, Kolkata, Pune, Goa,
Ahmedabad, Jaipur, Lucknow, Kochi, Chandigarh, Bhubaneswar, Guwahati, Indore.
"""


def run_agent(conversation_history: list) -> str:
    """
    conversation_history: a list of {"role": ..., "content": ...} dicts
    representing the ENTIRE conversation so far, sent fresh by the client
    on every request (since the server itself holds no memory).
    """
    
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + conversation_history
    
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        tools=TOOL_DEFINITIONS,
        tool_choice="auto"
    )
    
    response_message = response.choices[0].message
    tool_calls = response_message.tool_calls
    
    if not tool_calls:
        return response_message.content
    
    messages.append(response_message)
    
    for tool_call in tool_calls:
        function_name = tool_call.function.name
        function_args = json.loads(tool_call.function.arguments)
        
        print(f"  [Agent decided to call: {function_name}({function_args})]")
        
        function_to_call = AVAILABLE_TOOLS[function_name]
        function_result = function_to_call(**function_args)
        
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "name": function_name,
            "content": function_result
        })
    
    final_response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages
    )
    
    return final_response.choices[0].message.content