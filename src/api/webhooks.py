"""Webhook endpoints for external integrations."""

from fastapi import APIRouter, Request, Response

from src.config import Settings

settings = Settings()
router = APIRouter()


@router.get("/whatsapp")
async def whatsapp_webhook_verify(request: Request):
    """WhatsApp webhook verification (GET)."""
    verify_token = request.query_params.get("hub.verify_token")
    if verify_token == settings.whatsapp_webhook_verify_token:
        challenge = request.query_params.get("hub.challenge")
        return Response(content=challenge or "")
    return Response(status_code=403)


@router.post("/whatsapp")
async def whatsapp_webhook_receive(request: Request):
    """WhatsApp webhook - receive messages and commands."""
    # TODO: Integrate with WhatsApp_Agent
    body = await request.json()
    return {"status": "received"}
