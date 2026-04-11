# ABOUTME: Discord webhook endpoints

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any
import hmac
import hashlib
import json
from nacl.signing import VerifyKey
from nacl.exceptions import BadSignatureError

from app.core.database import get_db
from app.core.config import settings
from app.services.discord_service import discord_webhook_service
from app.services.auth_service import AuthService
from app.services.content_service import ContentService

router = APIRouter()
security = HTTPBearer()
auth_service = AuthService()
content_service = ContentService()


def verify_discord_signature(body: bytes, signature: str, timestamp: str) -> bool:
    """
    Verify Discord interaction signature using Ed25519
    """
    if not settings.DISCORD_PUBLIC_KEY:
        # Skip verification in development if public key not configured
        return True

    try:
        # Decode the public key from hex
        public_key = VerifyKey(bytes.fromhex(settings.DISCORD_PUBLIC_KEY))

        # Create the message to verify
        message = timestamp.encode() + body

        # Decode the signature from hex
        signature_bytes = bytes.fromhex(signature)

        # Verify the signature
        public_key.verify(message, signature_bytes)
        return True

    except (BadSignatureError, ValueError, KeyError, Exception):
        return False


@router.post("/webhooks/discord")
async def discord_webhook(
    request: Request,
    x_signature_ed25519: Optional[str] = None,
    x_signature_timestamp: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    Receive and process Discord webhook interactions
    This endpoint handles Discord commands, interactions, and verification
    """
    try:
        # Get the raw request body
        body = await request.body()

        # Verify Discord signature if provided
        if x_signature_ed25519 and x_signature_timestamp:
            is_valid = verify_discord_signature(
                body, x_signature_ed25519, x_signature_timestamp
            )
            if not is_valid:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid Discord signature",
                )

        # Parse the JSON body
        data = json.loads(body)

        # Handle different types of Discord interactions
        interaction_type = data.get("type")

        if interaction_type == 1:  # PING interaction (Discord verification)
            return {"type": 1}  # PONG response

        elif interaction_type == 2:  # APPLICATION_COMMAND
            # Handle slash commands
            command_name = data.get("data", {}).get("name")

            if command_name == "content_status":
                return await _handle_content_status_command(data, db)

            elif command_name == "latest_submissions":
                return await _handle_latest_submissions_command(data, db)

            else:
                return {"type": 4, "data": {"content": "Unknown command"}}

        elif interaction_type == 3:  # MESSAGE_COMPONENT
            # Handle button clicks, select menus, etc.
            return {"type": 4, "data": {"content": "Component interaction received"}}

        else:
            return {"type": 4, "data": {"content": "Unknown interaction type"}}

    except Exception as e:
        # Log the error and return a generic error response
        await discord_webhook_service.notify_system_alert(
            "Discord Webhook Error",
            f"Error processing Discord webhook: {str(e)}",
            "error",
        )
        raise HTTPException(status_code=400, detail="Invalid request")


async def _handle_content_status_command(
    data: Dict[str, Any], db: Session
) -> Dict[str, Any]:
    """
    Handle /content_status slash command
    Returns current submission statistics
    """
    try:
        # Get real statistics from database
        stats = await content_service.get_content_statistics(db)

        embed = {
            "title": "📊 Content Submission Status",
            "description": "Current statistics for content submissions",
            "color": 3447003,  # Blue
            "fields": [
                {
                    "name": "Pending Submissions",
                    "value": str(stats["pending"]),
                    "inline": True,
                },
                {
                    "name": "Approved Today",
                    "value": str(stats["today_approved"]),
                    "inline": True,
                },
                {
                    "name": "Rejected Today",
                    "value": str(stats["today_rejected"]),
                    "inline": True,
                },
            ],
            "footer": {"text": "RiftBound Content Platform"},
        }

        return {
            "type": 4,  # CHANNEL_MESSAGE_WITH_SOURCE
            "data": {"embeds": [embed]},
        }
    except Exception as e:
        # Fallback to error message if database query fails
        embed = {
            "title": "❌ Error",
            "description": f"Could not retrieve content statistics: {str(e)}",
            "color": 15158332,  # Red
            "footer": {"text": "RiftBound Content Platform"},
        }

        return {
            "type": 4,  # CHANNEL_MESSAGE_WITH_SOURCE
            "data": {"embeds": [embed]},
        }


async def _handle_latest_submissions_command(
    data: Dict[str, Any], db: Session
) -> Dict[str, Any]:
    """
    Handle /latest_submissions slash command
    Returns list of recent submissions
    """
    try:
        # Get real latest submissions from database
        submissions = await content_service.get_latest_submissions(db, limit=5)

        if not submissions:
            embed = {
                "title": "📝 Latest Content Submissions",
                "description": "No pending submissions at this time.",
                "color": 3066993,  # Green
                "footer": {"text": "RiftBound Content Platform"},
            }

            return {
                "type": 4,  # CHANNEL_MESSAGE_WITH_SOURCE
                "data": {"embeds": [embed]},
            }

        # Create fields for each submission
        fields = []
        for i, sub in enumerate(submissions, 1):
            field_value = (
                f"Type: {sub['content_type'].title()} | "
                f"Status: {sub['status'].title()}\n"
                f"Submitted: {sub['created_at'][:10]}"
            )

            fields.append(
                {
                    "name": f"{i}. {sub['title']}",
                    "value": field_value,
                    "inline": False,
                }
            )

        embed = {
            "title": "📝 Latest Content Submissions",
            "description": "Most recent content submissions awaiting review",
            "color": 15105570,  # Orange
            "fields": fields,
            "footer": {"text": "RiftBound Content Platform"},
        }

        return {
            "type": 4,  # CHANNEL_MESSAGE_WITH_SOURCE
            "data": {"embeds": [embed]},
        }

    except Exception as e:
        # Fallback to error message if database query fails
        embed = {
            "title": "❌ Error",
            "description": f"Could not retrieve latest submissions: {str(e)}",
            "color": 15158332,  # Red
            "footer": {"text": "RiftBound Content Platform"},
        }

        return {
            "type": 4,  # CHANNEL_MESSAGE_WITH_SOURCE
            "data": {"embeds": [embed]},
        }


@router.post("/webhooks/discord/notify")
async def send_discord_notification(
    message: Dict[str, Any],
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    """
    Manually send a Discord notification
    This endpoint allows authenticated users to send custom Discord notifications
    """
    try:
        # Verify the user has admin privileges
        user_id = await auth_service.verify_token(credentials.credentials)

        # In a real implementation, you would check if the user has admin privileges
        # For now, we'll allow any authenticated user

        # Extract notification details
        title = message.get("title", "Notification")
        content = message.get("content", "")
        level = message.get("level", "info")

        # Send the notification
        success = await discord_webhook_service.notify_system_alert(
            title, content, level
        )

        if success:
            return {"status": "success", "message": "Notification sent successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to send notification")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")
