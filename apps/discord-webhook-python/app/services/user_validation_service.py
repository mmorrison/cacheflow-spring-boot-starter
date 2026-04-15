ABOUTME: User validation service for Discord users
ABOUTME: Validates and converts Discord user data for content processing

import logging
import re
from typing import Optional
from dataclasses import dataclass

from app.models.discord import DiscordUser
from app.services.discord_webhook_service import ValidationResult

logger = logging.getLogger(__name__)

@dataclass
class UserData:
    """Processed user data"""
    user_id: str
    username: str
    display_name: str
    is_bot: bool
    account_created_days: int
    has_discriminator: bool
    email_verified: Optional[bool] = None
    
    def get_risk_score(self) -> float:
        """Calculate user risk score based on various factors"""
        risk_score = 0.0
        
        # New accounts are higher risk
        if self.account_created_days < 7:
            risk_score += 0.3
        elif self.account_created_days < 30:
            risk_score += 0.1
        
        # Bots are moderate risk
        if self.is_bot:
            risk_score += 0.2
        
        # Users without discriminators might be higher risk
        if not self.has_discriminator:
            risk_score += 0.1
        
        # Verified emails reduce risk
        if self.email_verified:
            risk_score -= 0.1
        
        return max(0.0, min(1.0, risk_score))

class UserValidationService:
    """Service for validating Discord users and converting user data"""
    
    def __init__(self):
        self.min_account_age_days = 1  # Minimum account age in days
        self.allowed_username_pattern = re.compile(r'^[a-zA-Z0-9_\.]{2,32}$')
        self.blocked_usernames = {
            'discord', 'admin', 'moderator', 'system', 'bot', 'official'
        }
        
        logger.info("User validation service initialized")
    
    def validate_and_convert_from_discord(self, discord_user: DiscordUser) -> ValidationResult:
        """
        Validate Discord user and convert to internal format
        
        Args:
            discord_user: The Discord user to validate
            
        Returns:
            ValidationResult: The validation result
        """
        if not discord_user:
            return ValidationResult(
                is_valid=False,
                user_id="",
                username="",
                error="No user provided"
            )
        
        # Basic validation
        validation_error = self._validate_user_basic(discord_user)
        if validation_error:
            return ValidationResult(
                is_valid=False,
                user_id=discord_user.id,
                username=discord_user.username,
                error=validation_error
            )
        
        # Security validation
        security_error = self._validate_user_security(discord_user)
        if security_error:
            return ValidationResult(
                is_valid=False,
                user_id=discord_user.id,
                username=discord_user.username,
                error=security_error
            )
        
        # Convert to internal format
        try:
            user_data = self._convert_to_user_data(discord_user)
            
            logger.debug("User validation successful for: %s (ID: %s)", 
                        discord_user.username, discord_user.id)
            
            return ValidationResult(
                is_valid=True,
                user_id=user_data.user_id,
                username=user_data.username
            )
            
        except Exception as e:
            logger.error("Error converting user data: %s", str(e))
            return ValidationResult(
                is_valid=False,
                user_id=discord_user.id,
                username=discord_user.username,
                error="User data conversion failed"
            )
    
    def _validate_user_basic(self, user: DiscordUser) -> Optional[str]:
        """
        Perform basic user validation
        
        Args:
            user: The Discord user to validate
            
        Returns:
            str: Error message if validation fails, None if valid
        """
        # Check required fields
        if not user.id:
            return "User ID is required"
        
        if not user.username:
            return "Username is required"
        
        # Validate username format
        if not self.allowed_username_pattern.match(user.username):
            return "Invalid username format"
        
        # Check for blocked usernames (case insensitive)
        if user.username.lower() in {name.lower() for name in self.blocked_usernames}:
            return "Username is blocked"
        
        # Check username length
        if len(user.username) < 2 or len(user.username) > 32:
            return "Username length must be between 2 and 32 characters"
        
        return None
    
    def _validate_user_security(self, user: DiscordUser) -> Optional[str]:
        """
        Perform security validation for the user
        
        Args:
            user: The Discord user to validate
            
        Returns:
            str: Error message if validation fails, None if valid
        """
        # Check account age (if we can determine it)
        # Note: Discord API doesn't provide account creation date directly
        # This would need to be implemented with additional logic or external API calls
        
        # Check for suspicious usernames
        suspicious_patterns = [
            r'admin',
            r'mod',
            r'official',
            r'staff',
            r'team'
        ]
        
        username_lower = user.username.lower()
        for pattern in suspicious_patterns:
            if re.search(pattern, username_lower):
                logger.warning("Suspicious username detected: %s", user.username)
                # We don't block these, just log a warning
        
        # Check discriminator for non-bot users
        if not user.bot and not user.discriminator:
            logger.warning("Non-bot user without discriminator: %s", user.username)
        
        return None
    
    def _convert_to_user_data(self, discord_user: DiscordUser) -> UserData:
        """
        Convert Discord user to internal UserData format
        
        Args:
            discord_user: The Discord user to convert
            
        Returns:
            UserData: The converted user data
        """
        # Calculate account age (placeholder - would need actual creation date)
        account_created_days = 365  # Default to 1 year if unknown
        
        display_name = discord_user.username
        if discord_user.discriminator and discord_user.discriminator != "0":
            display_name = f"{discord_user.username}#{discord_user.discriminator}"
        
        return UserData(
            user_id=discord_user.id,
            username=discord_user.username,
            display_name=display_name,
            is_bot=discord_user.bot,
            account_created_days=account_created_days,
            has_discriminator=bool(discord_user.discriminator and discord_user.discriminator != "0"),
            email_verified=discord_user.verified
        )
    
    def get_user_risk_score(self, user: DiscordUser) -> float:
        """
        Get risk score for a user
        
        Args:
            user: The Discord user to evaluate
            
        Returns:
            float: Risk score between 0.0 (low risk) and 1.0 (high risk)
        """
        try:
            user_data = self._convert_to_user_data(user)
            return user_data.get_risk_score()
        except Exception as e:
            logger.error("Error calculating user risk score: %s", str(e))
            return 0.5  # Default to medium risk if calculation fails
    
    def is_user_trusted(self, user: DiscordUser, risk_threshold: float = 0.4) -> bool:
        """
        Check if a user is trusted based on risk score
        
        Args:
            user: The Discord user to check
            risk_threshold: Maximum allowed risk score
            
        Returns:
            bool: True if user is trusted, False otherwise
        """
        risk_score = self.get_user_risk_score(user)
        return risk_score <= risk_threshold
    
    def get_user_summary(self, user: DiscordUser) -> dict:
        """
        Get a summary of user information
        
        Args:
            user: The Discord user to summarize
            
        Returns:
            dict: User summary information
        """
        try:
            user_data = self._convert_to_user_data(user)
            risk_score = self.get_user_risk_score(user)
            
            return {
                "user_id": user_data.user_id,
                "username": user_data.username,
                "display_name": user_data.display_name,
                "is_bot": user_data.is_bot,
                "risk_score": risk_score,
                "risk_level": self._get_risk_level(risk_score),
                "account_created_days": user_data.account_created_days,
                "email_verified": user_data.email_verified,
                "has_discriminator": user_data.has_discriminator
            }
        except Exception as e:
            logger.error("Error getting user summary: %s", str(e))
            return {
                "user_id": user.id,
                "username": user.username,
                "error": "Could not generate user summary"
            }
    
    def _get_risk_level(self, risk_score: float) -> str:
        """
        Get risk level description based on score
        
        Args:
            risk_score: The risk score (0.0 to 1.0)
            
        Returns:
            str: Risk level description
        """
        if risk_score < 0.2:
            return "low"
        elif risk_score < 0.4:
            return "medium"
        elif risk_score < 0.7:
            return "high"
        else:
            return "critical"