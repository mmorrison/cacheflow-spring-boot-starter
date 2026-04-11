ABOUTME: Content submission service for Discord messages
ABOUTME: Detects and processes content submissions from Discord messages

import logging
import re
import uuid
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass
from urllib.parse import urlparse

from app.models.discord import DiscordWebhookEvent, DiscordUser
from app.services.user_validation_service import UserValidationService
from app.config.settings import get_settings

logger = logging.getLogger(__name__)

@dataclass
class ContentSubmission:
    """Content submission data"""
    id: str
    message_id: str
    channel_id: str
    author_id: str
    author_username: str
    content: str
    content_type: str
    confidence_score: float
    detected_keywords: List[str]
    urls: List[str]
    attachments: List[str]
    created_at: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "id": self.id,
            "message_id": self.message_id,
            "channel_id": self.channel_id,
            "author_id": self.author_id,
            "author_username": self.author_username,
            "content": self.content,
            "content_type": self.content_type,
            "confidence_score": self.confidence_score,
            "detected_keywords": self.detected_keywords,
            "urls": self.urls,
            "attachments": self.attachments,
            "created_at": self.created_at
        }

@dataclass
class ContentSubmissionResult:
    """Result of content submission processing"""
    is_content: bool
    submission: Optional[ContentSubmission] = None
    rejection_reason: Optional[str] = None
    
    def get_submission(self) -> ContentSubmission:
        """Get the submission (raises error if no submission)"""
        if not self.submission:
            raise ValueError("No submission available")
        return self.submission

class ContentSubmissionService:
    """Service for detecting and processing content submissions"""
    
    def __init__(self):
        self.settings = get_settings()
        self.user_validation_service = UserValidationService()
        
        # Content type detection patterns
        self.content_patterns = {
            "article": [
                r'\barticle\b',
                r'\bblog\b',
                r'\bpost\b',
                r'\bread\b',
                r'\bwriting\b',
                r'\blog post\b',
                r'\bblog entry\b'
            ],
            "video": [
                r'\bvideo\b',
                r'\byoutube\b',
                r'\btwitch\b',
                r'\bwatch\b',
                r'\bstream\b',
                r'\bvod\b',
                r'\brecording\b'
            ],
            "guide": [
                r'\bguide\b',
                r'\btutorial\b',
                r'\bhow to\b',
                r'\bwalkthrough\b',
                r'\binstructions\b',
                r'\btips?\b',
                r'\btricks?\b'
            ],
            "strategy": [
                r'\bstrategy\b',
                r'\bstrat\b',
                r'\bbuild\b',
                r'\bdeck\b',
                r'\bmeta\b',
                r'\boptimization\b',
                r'\btheorycraft\b'
            ],
            "news": [
                r'\bnews\b',
                r'\bannouncement\b',
                r'\bupdate\b',
                r'\bpatch\b',
                r'\brelease\b',
                r'\bdevelopment\b'
            ]
        }
        
        # Compile patterns for better performance
        self.compiled_patterns = {
            content_type: [re.compile(pattern, re.IGNORECASE) for pattern in patterns]
            for content_type, patterns in self.content_patterns.items()
        }
        
        # URL patterns for different platforms
        self.url_patterns = {
            "youtube": [
                r'youtube\.com/watch',
                r'youtu\.be/',
                r'youtube\.com/embed'
            ],
            "twitch": [
                r'twitch\.tv/',
                r'twitch\.com/'
            ],
            "blog": [
                r'\.wordpress\.com',
                r'\.blogspot\.com',
                r'medium\.com',
                r'dev\.to'
            ]
        }
        
        logger.info("Content submission service initialized")
    
    def process_content_submission(self, event: DiscordWebhookEvent) -> ContentSubmissionResult:
        """
        Process a Discord webhook event for content submission
        
        Args:
            event: The Discord webhook event to process
            
        Returns:
            ContentSubmissionResult: The result of content submission processing
        """
        if not event.message or not event.content:
            return ContentSubmissionResult(
                is_content=False,
                rejection_reason="No message content"
            )
        
        # Check if user is trusted
        if event.author and not self.user_validation_service.is_user_trusted(event.author):
            logger.warning("Content submission from untrusted user: %s", event.author.username)
            return ContentSubmissionResult(
                is_content=False,
                rejection_reason="User not trusted"
            )
        
        # Extract content for analysis
        content_text = event.content.lower()
        
        # Check for content keywords
        detected_keywords = self._detect_content_keywords(content_text)
        if not detected_keywords:
            return ContentSubmissionResult(
                is_content=False,
                rejection_reason="No content keywords detected"
            )
        
        # Determine content type and confidence score
        content_type, confidence_score = self._determine_content_type(
            content_text, detected_keywords, event
        )
        
        # Check minimum confidence threshold
        if confidence_score < 0.3:
            return ContentSubmissionResult(
                is_content=False,
                rejection_reason="Low confidence score"
            )
        
        # Extract URLs and attachments
        urls = self._extract_urls(event.content)
        attachments = self._extract_attachments(event.message)
        
        # Create content submission
        submission = ContentSubmission(
            id=str(uuid.uuid4()),
            message_id=str(event.id),
            channel_id=str(event.channel_id),
            author_id=str(event.author.id) if event.author else "unknown",
            author_username=event.author.username if event.author else "unknown",
            content=event.content,
            content_type=content_type,
            confidence_score=confidence_score,
            detected_keywords=detected_keywords,
            urls=urls,
            attachments=attachments,
            created_at=event.message.timestamp.isoformat() if event.message.timestamp else ""
        )
        
        logger.info(
            "Content submission created: %s (type: %s, confidence: %.2f)",
            submission.id, content_type, confidence_score
        )
        
        return ContentSubmissionResult(
            is_content=True,
            submission=submission
        )
    
    def is_content_submission(self, event: DiscordWebhookEvent) -> bool:
        """
        Check if an event represents a content submission
        
        Args:
            event: The Discord webhook event to check
            
        Returns:
            bool: True if the event is a content submission, False otherwise
        """
        result = self.process_content_submission(event)
        return result.is_content
    
    def _detect_content_keywords(self, content_text: str) -> List[str]:
        """
        Detect content keywords in text
        
        Args:
            content_text: The text to analyze
            
        Returns:
            List[str]: List of detected keywords
        """
        detected = set()
        
        # Check settings keywords first
        for keyword in self.settings.content_keywords:
            if keyword in content_text:
                detected.add(keyword)
        
        # Check for more specific content patterns
        for content_type, patterns in self.compiled_patterns.items():
            for pattern in patterns:
                if pattern.search(content_text):
                    detected.add(content_type)
        
        return list(detected)
    
    def _determine_content_type(
        self, 
        content_text: str, 
        keywords: List[str], 
        event: DiscordWebhookEvent
    ) -> tuple[str, float]:
        """
        Determine content type and confidence score
        
        Args:
            content_text: The content text to analyze
            keywords: List of detected keywords
            event: The Discord webhook event
            
        Returns:
            tuple[str, float]: (content_type, confidence_score)
        """
        content_scores = {}
        
        # Score based on keyword patterns
        for content_type, patterns in self.compiled_patterns.items():
            score = 0.0
            matches = 0
            
            for pattern in patterns:
                if pattern.search(content_text):
                    matches += 1
                    score += 0.2
            
            content_scores[content_type] = (score, matches)
        
        # Score based on URLs
        urls = self._extract_urls(event.content)
        for url in urls:
            for platform, patterns in self.url_patterns.items():
                for pattern in patterns:
                    if re.search(pattern, url, re.IGNORECASE):
                        if platform in content_scores:
                            score, matches = content_scores[platform]
                            content_scores[platform] = (score + 0.3, matches + 1)
                        else:
                            content_scores[platform] = (0.3, 1)
        
        # Find the content type with highest score
        if not content_scores:
            return "general", 0.3
        
        best_type = max(content_scores.items(), key=lambda x: x[1][0])
        content_type = best_type[0]
        base_score = best_type[1][0]
        matches = best_type[1][1]
        
        # Adjust confidence based on various factors
        confidence = min(1.0, base_score + (matches * 0.1))
        
        # Boost confidence if there are URLs or attachments
        if urls:
            confidence = min(1.0, confidence + 0.2)
        
        if event.message and event.message.attachments:
            confidence = min(1.0, confidence + 0.1)
        
        # Boost confidence if user is trusted
        if event.author and self.user_validation_service.is_user_trusted(event.author):
            confidence = min(1.0, confidence + 0.1)
        
        return content_type, confidence
    
    def _extract_urls(self, content: str) -> List[str]:
        """
        Extract URLs from content
        
        Args:
            content: The content to extract URLs from
            
        Returns:
            List[str]: List of URLs found
        """
        url_pattern = re.compile(
            r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        )
        
        urls = url_pattern.findall(content)
        return [url for url in urls if self._is_valid_url(url)]
    
    def _extract_attachments(self, message) -> List[str]:
        """
        Extract attachment URLs from message
        
        Args:
            message: The Discord message object
            
        Returns:
            List[str]: List of attachment URLs
        """
        if not message or not hasattr(message, 'attachments'):
            return []
        
        return [attachment.url for attachment in message.attachments]
    
    def _is_valid_url(self, url: str) -> bool:
        """
        Check if a URL is valid
        
        Args:
            url: The URL to validate
            
        Returns:
            bool: True if URL is valid, False otherwise
        """
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except ValueError:
            return False
    
    def get_content_statistics(self) -> Dict[str, Any]:
        """
        Get content submission statistics
        
        Returns:
            Dict[str, Any]: Content statistics
        """
        # This would typically be implemented with a database or cache
        # For now, returning placeholder data
        return {
            "total_submissions": 0,
            "content_type_distribution": {},
            "average_confidence_score": 0.0,
            "top_contributors": []
        }