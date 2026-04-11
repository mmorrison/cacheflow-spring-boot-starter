ABOUTME: Test cases for Discord webhook security validation
ABOUTME: Unit tests for HMAC-SHA256 signature validation

import pytest
import hmac
import hashlib
import time
import json
from unittest.mock import Mock, patch

from app.security.discord_webhook_security import DiscordWebhookSecurity, get_webhook_security
from app.models.discord import DiscordWebhookEvent
from app.config.settings import Settings

class TestDiscordWebhookSecurity:
    """Test cases for Discord webhook security validation"""
    
    def setup_method(self):
        """Set up test environment"""
        # Create test settings
        self.test_secret = "test_webhook_secret_123"
        self.settings = Mock(spec=Settings)
        self.settings.discord_webhook_secret = self.test_secret
        self.settings.webhook_signature_tolerance = 300
        
        # Create security instance
        with patch('app.security.discord_webhook_security.get_settings', return_value=self.settings):
            self.security = DiscordWebhookSecurity()
    
    def test_valid_signature_with_string_body(self):
        """Test signature validation with string body"""
        # Prepare test data
        timestamp = str(int(time.time()))
        body = '{"test": "data"}'
        
        # Calculate expected signature
        message = timestamp + body
        expected_signature = self._calculate_test_signature(message)
        signature = f"discord_{expected_signature}"
        
        # Test validation
        result = self.security.validate_signature(signature, timestamp, body)
        assert result is True
    
    def test_valid_signature_with_dict_body(self):
        """Test signature validation with dict body"""
        # Prepare test data
        timestamp = str(int(time.time()))
        body = {"test": "data"}
        
        # Calculate expected signature
        message = timestamp + json.dumps(body, separators=(',', ':'))
        expected_signature = self._calculate_test_signature(message)
        signature = f"discord_{expected_signature}"
        
        # Test validation
        result = self.security.validate_signature(signature, timestamp, body)
        assert result is True
    
    def test_valid_signature_with_discord_event(self):
        """Test signature validation with DiscordWebhookEvent"""
        # Prepare test data
        timestamp = str(int(time.time()))
        discord_event = DiscordWebhookEvent(
            id="12345",
            channel_id="67890",
            type="MESSAGE_CREATE",
            message={
                "id": "12345",
                "channel_id": "67890",
                "author": {
                    "id": "user123",
                    "username": "testuser"
                },
                "content": "test message",
                "timestamp": "2026-04-06T12:00:00.000Z"
            }
        )
        
        # Calculate expected signature
        body_json = json.dumps(discord_event.dict(), separators=(',', ':'))
        message = timestamp + body_json
        expected_signature = self._calculate_test_signature(message)
        signature = f"discord_{expected_signature}"
        
        # Test validation
        result = self.security.validate_signature(signature, timestamp, discord_event)
        assert result is True
    
    def test_invalid_signature_format(self):
        """Test signature validation with invalid format"""
        timestamp = str(int(time.time()))
        body = '{"test": "data"}'
        signature = "invalid_signature_format"
        
        result = self.security.validate_signature(signature, timestamp, body)
        assert result is False
    
    def test_missing_signature_prefix(self):
        """Test signature validation without 'discord_' prefix"""
        timestamp = str(int(time.time()))
        body = '{"test": "data"}'
        signature = "1234567890abcdef"  # Missing 'discord_' prefix
        
        result = self.security.validate_signature(signature, timestamp, body)
        assert result is False
    
    def test_invalid_signature_content(self):
        """Test signature validation with incorrect signature"""
        timestamp = str(int(time.time()))
        body = '{"test": "data"}'
        signature = "discord_invalid_signature_content"
        
        result = self.security.validate_signature(signature, timestamp, body)
        assert result is False
    
    def test_missing_parameters(self):
        """Test signature validation with missing parameters"""
        # Test missing signature
        result = self.security.validate_signature(None, "timestamp", "body")
        assert result is False
        
        # Test missing timestamp
        result = self.security.validate_signature("signature", None, "body")
        assert result is False
        
        # Test missing body
        result = self.security.validate_signature("signature", "timestamp", None)
        assert result is False
    
    def test_valid_timestamp(self):
        """Test timestamp validation with valid timestamp"""
        current_time = int(time.time())
        timestamp = str(current_time)
        
        result = self.security.validate_timestamp(timestamp)
        assert result is True
    
    def test_timestamp_too_old(self):
        """Test timestamp validation with timestamp that's too old"""
        old_timestamp = str(int(time.time()) - 400)  # 400 seconds ago (more than 300 tolerance)
        
        result = self.security.validate_timestamp(old_timestamp)
        assert result is False
    
    def test_timestamp_too_new(self):
        """Test timestamp validation with timestamp that's too new"""
        future_timestamp = str(int(time.time()) + 400)  # 400 seconds in future
        
        result = self.security.validate_timestamp(future_timestamp)
        assert result is False
    
    def test_invalid_timestamp_format(self):
        """Test timestamp validation with invalid format"""
        invalid_timestamp = "invalid_timestamp_format"
        
        result = self.security.validate_timestamp(invalid_timestamp)
        assert result is False
    
    def test_complete_validation_success(self):
        """Test complete webhook request validation (signature + timestamp)"""
        timestamp = str(int(time.time()))
        body = '{"test": "data"}'
        
        # Calculate expected signature
        message = timestamp + body
        expected_signature = self._calculate_test_signature(message)
        signature = f"discord_{expected_signature}"
        
        # Test complete validation
        result = self.security.validate_webhook_request(signature, timestamp, body)
        assert result is True
    
    def test_complete_validation_invalid_signature(self):
        """Test complete webhook request validation with invalid signature"""
        timestamp = str(int(time.time()))
        body = '{"test": "data"}'
        signature = "discord_invalid_signature"
        
        result = self.security.validate_webhook_request(signature, timestamp, body)
        assert result is False
    
    def test_complete_validation_invalid_timestamp(self):
        """Test complete webhook request validation with invalid timestamp"""
        old_timestamp = str(int(time.time()) - 400)
        body = '{"test": "data"}'
        
        # Calculate valid signature for old timestamp
        message = old_timestamp + body
        expected_signature = self._calculate_test_signature(message)
        signature = f"discord_{expected_signature}"
        
        result = self.security.validate_webhook_request(signature, old_timestamp, body)
        assert result is False
    
    def test_timing_safe_equals_equal_strings(self):
        """Test timing-safe string comparison with equal strings"""
        str1 = "test_string_123"
        str2 = "test_string_123"
        
        result = self.security._timing_safe_equals(str1, str2)
        assert result is True
    
    def test_timing_safe_equals_different_strings(self):
        """Test timing-safe string comparison with different strings"""
        str1 = "test_string_123"
        str2 = "different_string_456"
        
        result = self.security._timing_safe_equals(str1, str2)
        assert result is False
    
    def test_timing_safe_equals_different_lengths(self):
        """Test timing-safe string comparison with different lengths"""
        str1 = "short"
        str2 = "longer_string"
        
        result = self.security._timing_safe_equals(str1, str2)
        assert result is False
    
    def test_timing_safe_equals_non_string_input(self):
        """Test timing-safe string comparison with non-string input"""
        str1 = "test_string"
        str2 = 12345  # Not a string
        
        result = self.security._timing_safe_equals(str1, str2)
        assert result is False
    
    def test_global_security_instance(self):
        """Test that global security instance works correctly"""
        security_instance = get_webhook_security()
        assert isinstance(security_instance, DiscordWebhookSecurity)
        
        # Multiple calls should return the same instance
        security_instance2 = get_webhook_security()
        assert security_instance is security_instance2
    
    def _calculate_test_signature(self, message: str) -> str:
        """Helper method to calculate test signature"""
        secret_bytes = self.test_secret.encode('utf-8')
        message_bytes = message.encode('utf-8')
        
        hmac_obj = hmac.new(secret_bytes, message_bytes, hashlib.sha256)
        signature_bytes = hmac_obj.digest()
        
        return signature_bytes.hex()