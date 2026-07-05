from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
from agent import run_agent

app = FastAPI(
    title="Flight Booking Agent",
    description="A stateless agentic API for searching and booking flights",
    version="1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class Message(BaseModel):
    role: str      
    content: str

class ChatRequest(BaseModel):
    history: List[Message]

class ChatResponse(BaseModel):
    reply: str


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """
    Receives the FULL conversation history on every call (the client is
    responsible for remembering it — the server itself remains stateless).
    """
    
    history_as_dicts = [{"role": m.role, "content": m.content} for m in request.history]
    reply = run_agent(history_as_dicts)
    return ChatResponse(reply=reply)


@app.get("/")
def chat_ui():
    return FileResponse("chat.html")


@app.get("/health")
def health_check():
    return {"status": "Flight Booking Agent is running."}