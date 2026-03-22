"""Project Jarvis - FastAPI Application Entry Point."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from src.api import email, glpi, health, notes, search, status, webhooks
from src.config import Settings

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
app.include_router(status.router, prefix="/api/status", tags=["Status"])
app.include_router(notes.router, prefix="/notes", tags=["Notes"])
app.include_router(email.router, prefix="/email", tags=["Email"])
app.include_router(glpi.router, prefix="/glpi", tags=["GLPI"])
app.include_router(search.router, prefix="/search", tags=["Search & Alerts"])
app.include_router(webhooks.router, prefix="/webhooks", tags=["Webhooks"])


@app.get("/dashboard")
def dashboard():
    """Serve the status dashboard."""
    path = Path(__file__).parent.parent / "static" / "dashboard.html"
    return FileResponse(path)


@app.get("/")
def root():
    """Root endpoint."""
    return {
        "name": "Project Jarvis",
        "status": "operational",
        "docs": "/docs",
        "health": "/health",
        "dashboard": "/dashboard",
    }
