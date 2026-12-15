
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(
    title="Tazvera AI Companion",
    description="Privacy-first multilingual AI companion",
    version="0.1.0"
)


class ChatRequest(BaseModel):
    message: str
    language: str = "auto"


class ChatResponse(BaseModel):
    reply: str
    language: str
    status: str


@app.get("/")
def home():
    return {
        "project": "Tazvera AI Companion",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "brain": "initializing"
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    message = request.message.strip()

    if not message:
        return ChatResponse(
            reply="कृपया तुमचा संदेश लिहा.",
            language=request.language,
            status="empty_message"
        )

    return ChatResponse(
        reply="नमस्कार! मी Tazvera AI Companion आहे. माझे AI Brain अजून विकसित होत आहे.",
        language=request.language,
        status="brain_not_connected"
    )
