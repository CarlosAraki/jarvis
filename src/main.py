"""Project Jarvis - FastAPI Application Entry Point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import Settings
from src.api import health, notes, webhooks

settings = Settings()

app = FastAPI(
    title="Project Jarvis",
    description="AI-Powered IT Operations Brain - On-Premise",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health.router, prefix="/health", tags=["Health"])
app.include_router(notes.router, prefix="/notes", tags=["Notes"])
app.include_router(webhooks.router, prefix="/webhooks", tags=["Webhooks"])


@app.get("/")
def root():
    """Root endpoint."""
    return {
        "name": "Project Jarvis",
        "status": "operational",
        "docs": "/docs",
        "health": "/health",
    }
