ABOUTME: Discord webhook security validation
ABOUTME: Handles HMAC-SHA256 signature validation for Discord webhooks

import hmac
import hashlib
import time
import logging
from typing import Union, Optional
import json

from app.config.settings import get_settings
from app.models.discord import DiscordWebhookEvent

logger = logging.getLogger(__name__)

class DiscordWebhookSecurity:
    """Security validation for Discord webhooks"""
    
    def __init__(self):
        self.settings = get_settings()
        self.webhook_secret = self.settings.discord_webhook_secret
        self.signature_tolerance = self.settings.webhook_signature_tolerance
    
    def validate_signature(
        self, 
        signature: str, 
        timestamp: str, 
        body: Union[str, dict, DiscordWebhookEvent]
    ) -> bool:
        """
        Validate Discord webhook signature
        
        Args:
            signature: The X-Signature-Ed25519 header value
            timestamp: The X-Signature-Timestamp header value
            body: The request body (string, dict, or DiscordWebhookEvent)
            
        Returns:
            bool: True if signature is valid, False otherwise
        """
        if not all([signature, timestamp, body]):
            logger.warning("Missing required headers for signature validation")
            return False
        
        try:
            # Discord signatures start with "discord_"
            if not signature.startswith("discord_"):
                logger.warning("Invalid signature format: %s", signature)
                return False
            
            # Extract the actual signature hex from "discord_<hex>"
            signature_hex = signature[8:]
            
            # Convert body to string if it's not already
            if isinstance(body, DiscordWebhookEvent):
                body_str = json.dumps(body.dict(), separators=(',', ':'))
            elif isinstance(body, dict):
                body_str = json.dumps(body, separators=(',', ':'))
            else:
                body_str = body
            
            # Create the message to verify: timestamp + body
            message = timestamp + body_str
            
            # Calculate HMAC-SHA256
            calculated_signature = self._calculate_hmac(message)
            
            # Compare signatures in a timing-safe manner
            return self._timing_safe_equals(signature_hex, calculated_signature)
            
        except Exception as e:
            logger.error("Error validating webhook signature: %s", str(e))
            return False
    
    def validate_timestamp(self, timestamp: str) -> bool:
        """
        Validate timestamp to prevent replay attacks
        
        Args:
            timestamp: The timestamp string to validate
            
        Returns:
            bool: True if timestamp is valid, False otherwise
        """
        if not timestamp:
            return False
        
        try:
            timestamp_seconds = int(timestamp)
            current_time_seconds = int(time.time())
            
            # Allow timestamps within tolerance period
            time_difference = abs(current_time_seconds - timestamp_seconds)
            is_valid = time_difference <= self.signature_tolerance
            
            if not is_valid:
                logger.warning(
                    "Timestamp validation failed. Current: %d, Provided: %d, Difference: %ds",
                    current_time_seconds, timestamp_seconds, time_difference
                )
            
            return is_valid
            
        except ValueError as e:
            logger.warning("Invalid timestamp format: %s, error: %s", timestamp, str(e))
            return False
    
    def validate_webhook_request(
        self, 
        signature: str, 
        timestamp: str, 
        body: Union[str, dict, DiscordWebhookEvent]
    ) -> bool:
        """
        Complete validation: signature and timestamp
        
        Args:
            signature: The X-Signature-Ed25519 header value
            timestamp: The X-Signature-Timestamp header value
            body: The request body (string, dict, or DiscordWebhookEvent)
            
        Returns:
            bool: True if both signature and timestamp are valid, False otherwise
        """
        return (
            self.validate_timestamp(timestamp) and 
            self.validate_signature(signature, timestamp, body)
        )
    
    def _calculate_hmac(self, message: str) -> str:
        """
        Calculate HMAC-SHA256 signature
        
        Args:
            message: The message to sign
            
        Returns:
            str: Hex-encoded HMAC-SHA256 signature
        """
        try:
            # Convert secret and message to bytes
            secret_bytes = self.webhook_secret.encode('utf-8')
            message_bytes = message.encode('utf-8')
            
            # Calculate HMAC-SHA256
            hmac_obj = hmac.new(secret_bytes, message_bytes, hashlib.sha256)
            signature_bytes = hmac_obj.digest()
            
            # Convert to hex string
            return signature_bytes.hex()
            
        except Exception as e:
            logger.error("Error calculating HMAC: %s", str(e))
            raise RuntimeError("HMAC calculation failed") from e
    
    def _timing_safe_equals(self, a: str, b: str) -> bool:
        """
        Timing-safe string comparison to prevent timing attacks
        
        Args:
            a: First string to compare
            b: Second string to compare
            
        Returns:
            bool: True if strings are equal, False otherwise
        """
        if not isinstance(a, str) or not isinstance(b, str):
            return False
        
        if len(a) != len(b):
            return False
        
        result = 0
        for char_a, char_b in zip(a, b):
            result |= ord(char_a) ^ ord(char_b)
        
        return result == 0

# Global security instance
_security_instance: Optional[DiscordWebhookSecurity] = None

def get_webhook_security() -> DiscordWebhookSecurity:
    """Get the global webhook security instance"""
    global _security_instance
    if _security_instance is None:
        _security_instance = DiscordWebhookSecurity()
    return _security_instance