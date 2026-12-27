
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database.connection import engine, Base
from database import models

from api.routes import auth, chat, threads, upload


# Create FastAPI application
app = FastAPI(
    title="AI Chatbot",
    description="General Purpose AI Assistant",
    version="1.0.0"
)


# React frontend connection
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Create PostgreSQL tables
Base.metadata.create_all(bind=engine)


# Register API routes

app.include_router(
    auth.router,
    prefix="/api/auth",
    tags=["Authentication"]
)

app.include_router(
    chat.router,
    prefix="/api",
    tags=["Chat"]
)

app.include_router(
    threads.router,
    prefix="/api/threads",
    tags=["Threads"]
)

app.include_router(
    upload.router,
    prefix="/api",
    tags=["Upload"]
)


# Home route
@app.get("/")
def home():
    return {
        "status": "running",
        "message": "AI Chatbot backend is running"
    }


# Health check
@app.get("/health")
def health():
    return {
        "status": "healthy"
    }
