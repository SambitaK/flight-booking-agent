import json
from datetime import datetime

FLIGHTS_FILE = "data/flights.json"
BOOKINGS_FILE = "bookings.json"

def _load_flights():
    with open(FLIGHTS_FILE, "r") as f:
        return json.load(f)


def _load_bookings():
    try:
        with open(BOOKINGS_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def _save_bookings(bookings):
    with open(BOOKINGS_FILE, "w") as f:
        json.dump(bookings, f, indent=2)


def search_flights(
    origin_city: str,
    destination_city: str,
    date: str = None,
    sort_by: str = None,
    max_stops: int = None
) -> str:
    """
    Searches for flights between two cities.

    sort_by: "price" (cheapest first), "departure" (earliest first),
             "duration" (shortest first), or None (default order)
    max_stops: 0 for direct only, 1 to include one-stop connecting flights,
               None to include everything
    """
    flights = _load_flights()

    origin_clean = origin_city.strip().lower()
    dest_clean = destination_city.strip().lower()

    results = [
        f for f in flights
        if origin_clean in f["origin_city"].lower()
        and dest_clean in f["destination_city"].lower()
    ]

    if date:
        results = [f for f in results if f["departure_time"].startswith(date)]

    if max_stops is not None:
        results = [f for f in results if f["stops"] <= max_stops]

    if not results:
        return json.dumps({
            "message": f"No flights found from {origin_city} to {destination_city}."
        })

    if sort_by == "price":
        results.sort(key=lambda f: f["price_inr"])
    elif sort_by == "departure":
        results.sort(key=lambda f: f["departure_time"])
    elif sort_by == "duration":
        results.sort(key=lambda f: f["duration_minutes"])

    return json.dumps(results[:8]) 


def sort_flights(flights_json: str, criteria: str) -> str:
    """
    Sorts a list of flights (passed in as a JSON string, usually the output
    of search_flights) according to a criteria.

    flights_json: a JSON string like {"flights": [...]}  — typically the
                  agent passes the exact result it got from search_flights
    criteria:     one of "cheapest", "earliest", "fastest", "most_seats"
    """
    try:
        data = json.loads(flights_json)
        flights = data.get("flights", data if isinstance(data, list) else [])
    except (json.JSONDecodeError, AttributeError):
        return json.dumps({"error": "Could not parse flight data to sort."})

    if not flights:
        return json.dumps({"error": "No flights to sort."})

    criteria = criteria.strip().lower()

    if criteria in ("cheapest", "price", "lowest_price"):
        sorted_flights = sorted(flights, key=lambda f: f["price_inr"])
    elif criteria in ("earliest", "departure"):
        sorted_flights = sorted(flights, key=lambda f: f["departure_time"])
    elif criteria in ("fastest", "duration"):
        def duration(f):
            dep = datetime.strptime(f["departure_time"], "%Y-%m-%d %H:%M")
            arr = datetime.strptime(f["arrival_time"], "%Y-%m-%d %H:%M")
            return (arr - dep).total_seconds()
        sorted_flights = sorted(flights, key=duration)
    elif criteria in ("most_seats", "seats", "availability"):
        sorted_flights = sorted(flights, key=lambda f: -f["seats_available"])
    else:
        return json.dumps({"error": f"Unknown sort criteria '{criteria}'."})

    return json.dumps({"count": len(sorted_flights), "flights": sorted_flights})


def find_connecting_flights(origin_city: str, destination_city: str, date: str = None) -> str:
    """
    Finds 1-stop connecting flights between two cities when no direct flight exists.
    Looks for any pair of flights: origin -> X, then X -> destination,
    where the second flight departs after the first one arrives.
    """
    flights = _load_flights()

    origin_clean = origin_city.strip().lower()
    dest_clean = destination_city.strip().lower()

    leg1_candidates = [f for f in flights if origin_clean in f["origin_city"].lower()]
    leg2_candidates = [f for f in flights if dest_clean in f["destination_city"].lower()]

    connections = []
    for leg1 in leg1_candidates:
        for leg2 in leg2_candidates:
            if leg1["destination_city"] == leg2["origin_city"]:
                arr1 = datetime.strptime(leg1["arrival_time"], "%Y-%m-%d %H:%M")
                dep2 = datetime.strptime(leg2["departure_time"], "%Y-%m-%d %H:%M")
                if dep2 > arr1 and (dep2 - arr1).total_seconds() >= 45 * 60:
                    connections.append({
                        "leg_1": leg1,
                        "leg_2": leg2,
                        "layover_city": leg1["destination_city"],
                        "total_price_inr": leg1["price_inr"] + leg2["price_inr"]
                    })

    if not connections:
        return json.dumps({"message": "No connecting flights found for this route either."})

    connections = sorted(connections, key=lambda c: c["total_price_inr"])[:5]
    return json.dumps({"count": len(connections), "connections": connections})


def book_flight(flight_id: str, passenger_name: str) -> str:
    flights = _load_flights()

    flight = next((f for f in flights if f["flight_id"] == flight_id), None)
    if not flight:
        return json.dumps({"error": f"Flight {flight_id} not found."})

    if flight["seats_available"] <= 0:
        return json.dumps({"error": f"Flight {flight_id} is fully booked."})

    bookings = _load_bookings()

    booking = {
        "booking_id": f"BK{len(bookings) + 1001}",
        "flight_id": flight_id,
        "passenger_name": passenger_name,
        "airline": flight["airline"],
        "origin_city": flight["origin_city"],
        "destination_city": flight["destination_city"],
        "departure_time": flight["departure_time"],
        "arrival_time": flight["arrival_time"],
        "price_inr": flight["price_inr"],
        "booked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    bookings.append(booking)
    _save_bookings(bookings)

    return json.dumps({"success": True, "booking": booking})


def get_booking_status(booking_id: str) -> str:
    bookings = _load_bookings()
    booking = next((b for b in bookings if b["booking_id"] == booking_id), None)

    if not booking:
        return json.dumps({"error": f"Booking {booking_id} not found."})

    return json.dumps(booking)