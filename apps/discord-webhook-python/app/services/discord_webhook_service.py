ABOUTME: Core Discord webhook service business logic
ABOUTME: Processes Discord webhook events and manages content submissions

import logging
import time
from typing import Optional, Dict, Any
from dataclasses import dataclass

from app.models.discord import DiscordWebhookEvent
from app.services.cache_service import CacheService
from app.services.user_validation_service import UserValidationService
from app.services.content_submission_service import ContentSubmissionService
from app.security.discord_webhook_security import get_webhook_security
from app.config.settings import get_settings

logger = logging.getLogger(__name__)

@dataclass
class ValidationResult:
    """Result of user validation"""
    is_valid: bool
    user_id: str
    username: str
    error: Optional[str] = None
    
    def get_error_string(self) -> str:
        """Get error string for logging"""
        return self.error or "Unknown validation error"

@dataclass
class ContentSubmissionResult:
    """Result of content submission processing"""
    is_content: bool
    submission_id: str
    content_type: Optional[str] = None
    confidence_score: float = 0.0
    
    def get_submission(self) -> Dict[str, Any]:
        """Get submission data as dictionary"""
        return {
            "id": self.submission_id,
            "content_type": self.content_type,
            "confidence_score": self.confidence_score
        }

class DiscordWebhookService:
    """Service for processing Discord webhook events"""
    
    def __init__(self):
        self.settings = get_settings()
        self.security = get_webhook_security()
        self.cache_service = CacheService()
        self.user_validation_service = UserValidationService()
        self.content_submission_service = ContentSubmissionService()
    
    def validate_webhook_signature(
        self, 
        signature: str, 
        timestamp: str, 
        event: DiscordWebhookEvent
    ) -> bool:
        """
        Validate Discord webhook signature
        
        Args:
            signature: The X-Signature-Ed25519 header value
            timestamp: The X-Signature-Timestamp header value
            event: The Discord webhook event
            
        Returns:
            bool: True if signature is valid, False otherwise
        """
        return self.security.validate_webhook_request(signature, timestamp, event)
    
    def validate_webhook_signature(
        self, 
        signature: str, 
        timestamp: str, 
        body: str
    ) -> bool:
        """
        Validate Discord webhook signature (string body version)
        
        Args:
            signature: The X-Signature-Ed25519 header value
            timestamp: The X-Signature-Timestamp header value
            body: The request body as string
            
        Returns:
            bool: True if signature is valid, False otherwise
        """
        return self.security.validate_webhook_request(signature, timestamp, body)
    
    def process_webhook_event(self, event: DiscordWebhookEvent) -> None:
        """
        Process the Discord webhook event
        
        Args:
            event: The Discord webhook event to process
        """
        event_id = str(event.id)
        
        # Check if event has already been processed (duplicate detection)
        if self.cache_service.is_event_processed(event_id):
            logger.info("Duplicate event detected: %s, skipping processing", event_id)
            return
        
        logger.info("Processing webhook event: %s from channel: %s", 
                   event_id, event.channel_id)
        
        # Update cache statistics
        self.cache_service.increment_event_count(event.channel_id)
        self.cache_service.update_last_processed_time(event.channel_id)
        
        # Check if we should bypass cache for high-frequency channels
        if self.cache_service.should_bypass_cache(event.channel_id):
            logger.warning(
                "High-frequency channel detected: %s, consider implementing rate limiting", 
                event.channel_id
            )
        
        # Handle different types of events
        if event.type == "MESSAGE_CREATE":
            self.handle_message_create(event)
        elif event.type == "MESSAGE_UPDATE":
            self.handle_message_update(event)
        elif event.type == "MESSAGE_DELETE":
            self.handle_message_delete(event)
        else:
            logger.info("Unhandled event type: %s", event.type)
        
        # Mark event as processed
        self.cache_service.mark_event_processed(event_id)
        
        # Store or forward the event to the content curation system
        logger.debug("Event content: %s", event.content)
    
    def handle_message_create(self, event: DiscordWebhookEvent) -> None:
        """
        Handle MESSAGE_CREATE event
        
        Args:
            event: The Discord webhook event
        """
        if not event.author:
            logger.warning("Message create event missing author")
            return
            
        logger.info("Processing message create event from user: %s", 
                   event.author.username)
        
        # Validate and process the user
        validation_result = self.user_validation_service.validate_and_convert_from_discord(
            event.author
        )
        if not validation_result.is_valid:
            logger.warning("User validation failed: %s", 
                          validation_result.get_error_string())
            # Optionally, we could still process the message but mark it as from an invalid user
        else:
            logger.debug("User validation successful for: %s", event.author.username)
        
        # Check if this is a content submission and process it
        submission_result = self.content_submission_service.process_content_submission(event)
        if submission_result.is_content:
            logger.info(
                "Content submission processed: %s from channel: %s", 
                submission_result.submission_id, event.channel_id
            )
            # TODO: Integrate with the content curation system
    
    def handle_message_update(self, event: DiscordWebhookEvent) -> None:
        """
        Handle MESSAGE_UPDATE event
        
        Args:
            event: The Discord webhook event
        """
        logger.info("Processing message update event for message: %s", event.id)
        # TODO: Handle message updates
    
    def handle_message_delete(self, event: DiscordWebhookEvent) -> None:
        """
        Handle MESSAGE_DELETE event
        
        Args:
            event: The Discord webhook event
        """
        logger.info("Processing message delete event for message: %s", event.id)
        # TODO: Handle message deletions
    
    def is_content_submission(self, event: DiscordWebhookEvent) -> bool:
        """
        Determine if the event represents a content submission
        
        Args:
            event: The Discord webhook event
            
        Returns:
            bool: True if the event is a content submission, False otherwise
        """
        return self.content_submission_service.is_content_submission(event)
    
    def get_channel_statistics(self, channel_id: str) -> Dict[str, Any]:
        """
        Get statistics for a specific channel
        
        Args:
            channel_id: The Discord channel ID
            
        Returns:
            Dict containing channel statistics
        """
        return self.cache_service.get_channel_statistics(channel_id)
    
    def get_service_statistics(self) -> Dict[str, Any]:
        """
        Get overall service statistics
        
        Returns:
            Dict containing service statistics
        """
        return {
            "total_events_processed": self.cache_service.get_total_events_processed(),
            "active_channels": self.cache_service.get_active_channels_count(),
            "cache_size": self.cache_service.get_cache_size(),
            "uptime_seconds": time.time() - self.cache_service.get_start_time()
        }