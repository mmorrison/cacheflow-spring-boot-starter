ABOUTME: FastAPI webhook endpoints for Discord integration
ABOUTME: Handles HTTP webhook requests from Discord

from fastapi import APIRouter, Request, HTTPException, Header, Depends
from fastapi.responses import JSONResponse
import logging
import json
from typing import Optional

from app.models.discord import DiscordWebhookEvent
from app.security.discord_webhook_security import get_webhook_security
from app.services.discord_webhook_service import DiscordWebhookService
from app.config.settings import get_settings

logger = logging.getLogger(__name__)
router = APIRouter()

# Global service instances
_webhook_service: Optional[DiscordWebhookService] = None

def get_webhook_service() -> DiscordWebhookService:
    """Get the global webhook service instance"""
    global _webhook_service
    if _webhook_service is None:
        _webhook_service = DiscordWebhookService()
    return _webhook_service

@router.post("/discord")
async def handle_discord_webhook(
    request: Request,
    x_signature_ed25519: str = Header(..., alias="X-Signature-Ed25519"),
    x_signature_timestamp: str = Header(..., alias="X-Signature-Timestamp")
):
    """
    Handle Discord webhook events
    
    This endpoint receives webhook events from Discord and processes them
    for content submission and newsletter generation.
    
    Args:
        request: The HTTP request object
        x_signature_ed25519: Discord webhook signature header
        x_signature_timestamp: Discord webhook timestamp header
        
    Returns:
        JSON response indicating success or failure
        
    Raises:
        HTTPException: If signature validation fails or processing error occurs
    """
    webhook_service = get_webhook_service()
    security = get_webhook_security()
    settings = get_settings()
    
    try:
        # Get the raw request body for signature validation
        body_bytes = await request.body()
        body_str = body_bytes.decode('utf-8')
        
        logger.info("Received Discord webhook event")
        
        # Validate the webhook signature
        if not security.validate_webhook_request(
            x_signature_ed25519, 
            x_signature_timestamp, 
            body_str
        ):
            logger.warning("Invalid webhook signature received")
            raise HTTPException(
                status_code=400, 
                detail="Invalid signature"
            )
        
        # Parse the JSON body
        try:
            webhook_data = json.loads(body_str)
        except json.JSONDecodeError as e:
            logger.error("Invalid JSON in webhook body: %s", str(e))
            raise HTTPException(
                status_code=400, 
                detail="Invalid JSON format"
            )
        
        # Validate and parse the webhook event
        try:
            webhook_event = DiscordWebhookEvent(**webhook_data)
        except Exception as e:
            logger.error("Invalid webhook event format: %s", str(e))
            raise HTTPException(
                status_code=400, 
                detail="Invalid webhook event format"
            )
        
        # Process the webhook event
        webhook_service.process_webhook_event(webhook_event)
        
        logger.info("Webhook event processed successfully: %s", webhook_event.id)
        
        return JSONResponse(
            content={"message": "Webhook received and processed successfully"},
            status_code=200
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error("Error processing Discord webhook event: %s", str(e), exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail="Error processing webhook"
        )

@router.get("/health")
async def health_check():
    """
    Health check endpoint
    
    Returns:
        JSON response with service status
    """
    return JSONResponse(
        content={
            "status": "healthy",
            "service": "discord-webhook-integration",
            "version": "1.0.0"
        },
        status_code=200
    )

@router.get("/test")
async def test_endpoint():
    """
    Test endpoint for debugging
    
    Returns:
        JSON response with test information
    """
    settings = get_settings()
    return JSONResponse(
        content={
            "message": "Discord webhook integration test endpoint",
            "server_port": settings.server_port,
            "content_keywords": settings.content_keywords,
            "signature_tolerance": settings.signature_tolerance
        },
        status_code=200
    )