# Stateless Flight Booking Agent

A stateless agentic API for searching and booking flights using natural language. Built with Python, FastAPI, and Groq's native tool-calling — with a real chat UI and client-side conversation history.

---

## What it does

You send a plain-English message. The agent decides which action to take, executes it against a real mock flight dataset, and replies in natural language.

```
User: "Find me the cheapest flight from Pune to Goa"
Agent: Calls search_flights(origin_city="Pune", destination_city="Goa", sort_by="price")
       Returns real data from flights.json — not invented
       Replies: "Found 3 flights from Pune to Goa. Cheapest is SpiceJet FL1014..."
```

---

## Why it's agentic

The LLM does not answer from memory or invent flight data. It is given tool definitions and decides:

- **Whether** a tool is needed at all ("what's the weather?" triggers no tool call)
- **Which** tool fits the request
- **What arguments** to pass — including sort order, stop filters, and dates

Python executes the real function against actual JSON data. The result is fed back to the LLM for a natural language reply.

---

## Why it's stateless

Each request to `/chat` is completely independent. The server holds no memory between calls. Anything persistent (confirmed bookings) is written to `bookings.json` on disk — not kept in server memory. The client sends the full conversation history with every request, exactly how ChatGPT's API works.

---

## Tools / Agent capabilities

| Tool | What it does |
|---|---|
| `search_flights` | Search by city, date, sort by price/departure/duration, filter direct vs connecting |
| `book_flight` | Book a specific flight by ID for a passenger — writes to bookings.json |
| `get_booking_status` | Look up an existing booking by booking ID |

---

## Tech stack

| Component | Technology |
|---|---|
| Agent framework | Groq native tool-calling (llama-3.3-70b-versatile) |
| API backend | FastAPI + Uvicorn |
| Chat UI | Custom HTML/CSS/JS (no framework) |
| Flight data | 5,000 mock flights across 16 Indian cities |
| Booking storage | JSON file (bookings.json) |

---

## Project structure

```
flight-booking-agent/
├── main.py          FastAPI app — /chat endpoint, serves chat UI
├── agent.py         run_agent() — Groq tool-calling loop, conversation history
├── tools.py         search_flights, book_flight, get_booking_status
├── chat.html        Chat bubble UI — sends full history with every request
├── data/
│   └── flights.json 5,000 mock flights (direct + connecting, 16 Indian cities)
├── .env             API key (not committed)
└── .gitignore
```


## Example requests

```
Find me flights from Pune to Goa
Show me the cheapest flight from Delhi to Mumbai
Earliest flight from Bengaluru to Chennai
Book flight FL1014 for Sambita Khuntia
What is the status of booking BK1001?
What is the weather today?
```

That last one is important — the agent correctly calls no tool at all, proving it reasons about intent rather than blindly firing functions.

---

## Dataset

5,000 generated flights across 16 Indian cities:
Delhi · Mumbai · Bengaluru · Hyderabad · Chennai · Kolkata · Pune · Goa · Ahmedabad · Jaipur · Lucknow · Kochi · Chandigarh · Bhubaneswar · Guwahati · Indore

- 4,500 direct flights
- 500 connecting (1-stop) flights with via city
- Fields: flight ID, airline, origin, destination, departure, arrival, duration, price, seats, stops

Sorting supported: cheapest first, earliest first, shortest duration first.
Filtering supported: direct only (`max_stops=0`), include connecting (`max_stops=1`).

---

## How conversation history works

The chat UI maintains a `conversationHistory` array client-side. Every message sends the full history to `/chat`. The server itself stays stateless — it processes the history fresh each time and forgets it immediately after responding. This is identical to how ChatGPT's web app handles memory.

---

## Agentic patterns used

| Pattern | Where |
|---|---|
| **Tool Use** | Groq native tool-calling — LLM decides which function to call and with what arguments |
| **Planning** | Agent decides per request: which tool fits, what arguments, whether a tool is needed at all |
