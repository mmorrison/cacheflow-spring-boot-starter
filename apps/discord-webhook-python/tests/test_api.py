ABOUTME: Integration tests for Discord webhook API endpoints
ABOUTME: Tests the FastAPI webhook endpoints with HTTP requests

import pytest
import json
import hmac
import hashlib
import time
from httpx import AsyncClient
from unittest.mock import Mock, patch, AsyncMock

from main import app
from app.models.discord import DiscordWebhookEvent, DiscordUser, DiscordMessage
from app.config.settings import Settings

class TestWebhookAPI:
    """Test cases for Discord webhook API endpoints"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        return AsyncClient(app=app, base_url="http://test")
    
    @pytest.fixture
    def test_settings(self):
        """Create test settings"""
        settings = Mock(spec=Settings)
        settings.discord_webhook_secret = "test_webhook_secret_123"
        settings.server_port = 8000
        settings.content_keywords = ["submit", "content", "article", "video", "guide"]
        settings.signature_tolerance = 300
        return settings
    
    @pytest.fixture
    def valid_discord_event(self):
        """Create a valid Discord webhook event"""
        return DiscordWebhookEvent(
            id="123456789",
            channel_id="987654321",
            type="MESSAGE_CREATE",
            message=DiscordMessage(
                id="123456789",
                channel_id="987654321",
                author=DiscordUser(
                    id="user123",
                    username="testuser",
                    discriminator="1234"
                ),
                content="Check out this new article I wrote about game strategy",
                timestamp="2026-04-06T12:00:00.000Z"
            )
        )
    
    @pytest.fixture
    def sample_signature_headers(self, test_settings, valid_discord_event):
        """Create sample signature headers for testing"""
        timestamp = str(int(time.time()))
        body_json = json.dumps(valid_discord_event.dict(), separators=(',', ':'))
        message = timestamp + body_json
        
        # Calculate signature
        secret_bytes = test_settings.discord_webhook_secret.encode('utf-8')
        message_bytes = message.encode('utf-8')
        hmac_obj = hmac.new(secret_bytes, message_bytes, hashlib.sha256)
        signature_bytes = hmac_obj.digest()
        signature = f"discord_{signature_bytes.hex()}"
        
        return {
            "X-Signature-Ed25519": signature,
            "X-Signature-Timestamp": timestamp
        }
    
    @pytest.mark.asyncio
    async def test_health_endpoint(self, client):
        """Test health check endpoint"""
        response = await client.get("/api/webhooks/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "discord-webhook-integration"
        assert "version" in data
    
    @pytest.mark.asyncio
    async def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = await client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
    
    @pytest.mark.asyncio
    async def test_webhook_endpoint_valid_request(
        self, 
        client, 
        valid_discord_event, 
        sample_signature_headers,
        test_settings
    ):
        """Test webhook endpoint with valid request"""
        with patch('app.config.settings.get_settings', return_value=test_settings):
            response = await client.post(
                "/api/webhooks/discord",
                json=valid_discord_event.dict(),
                headers=sample_signature_headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["message"] == "Webhook received and processed successfully"
    
    @pytest.mark.asyncio
    async def test_webhook_endpoint_invalid_signature(
        self, 
        client, 
        valid_discord_event,
        test_settings
    ):
        """Test webhook endpoint with invalid signature"""
        invalid_headers = {
            "X-Signature-Ed25519": "discord_invalid_signature",
            "X-Signature-Timestamp": str(int(time.time()))
        }
        
        with patch('app.config.settings.get_settings', return_value=test_settings):
            response = await client.post(
                "/api/webhooks/discord",
                json=valid_discord_event.dict(),
                headers=invalid_headers
            )
            
            assert response.status_code == 400
            data = response.json()
            assert "detail" in data
    
    @pytest.mark.asyncio
    async def test_webhook_endpoint_missing_signature_headers(
        self, 
        client, 
        valid_discord_event,
        test_settings
    ):
        """Test webhook endpoint with missing signature headers"""
        with patch('app.config.settings.get_settings', return_value=test_settings):
            response = await client.post(
                "/api/webhooks/discord",
                json=valid_discord_event.dict()
            )
            
            assert response.status_code == 422  # Validation error
    
    @pytest.mark.asyncio
    async def test_webhook_endpoint_invalid_json(
        self, 
        client, 
        sample_signature_headers,
        test_settings
    ):
        """Test webhook endpoint with invalid JSON"""
        with patch('app.config.settings.get_settings', return_value=test_settings):
            response = await client.post(
                "/api/webhooks/discord",
                content="invalid json content",
                headers=sample_signature_headers
            )
            
            assert response.status_code == 400
            data = response.json()
            assert "detail" in data
    
    @pytest.mark.asyncio
    async def test_webhook_endpoint_invalid_event_format(
        self, 
        client, 
        sample_signature_headers,
        test_settings
    ):
        """Test webhook endpoint with invalid event format"""
        invalid_event = {
            "id": "123456789",
            "channel_id": "987654321",
            "type": "INVALID_EVENT_TYPE"  # Invalid event type
        }
        
        with patch('app.config.settings.get_settings', return_value=test_settings):
            response = await client.post(
                "/api/webhooks/discord",
                json=invalid_event,
                headers=sample_signature_headers
            )
            
            assert response.status_code == 400
            data = response.json()
            assert "detail" in data
    
    @pytest.mark.asyncio
    async def test_webhook_endpoint_old_timestamp(
        self, 
        client, 
        valid_discord_event,
        test_settings
    ):
        """Test webhook endpoint with old timestamp"""
        old_timestamp = str(int(time.time()) - 400)  # 400 seconds ago
        
        # Recalculate signature for old timestamp
        body_json = json.dumps(valid_discord_event.dict(), separators=(',', ':'))
        message = old_timestamp + body_json
        
        secret_bytes = test_settings.discord_webhook_secret.encode('utf-8')
        message_bytes = message.encode('utf-8')
        hmac_obj = hmac.new(secret_bytes, message_bytes, hashlib.sha256)
        signature_bytes = hmac_obj.digest()
        signature = f"discord_{signature_bytes.hex()}"
        
        headers = {
            "X-Signature-Ed25519": signature,
            "X-Signature-Timestamp": old_timestamp
        }
        
        with patch('app.config.settings.get_settings', return_value=test_settings):
            response = await client.post(
                "/api/webhooks/discord",
                json=valid_discord_event.dict(),
                headers=headers
            )
            
            assert response.status_code == 400
            data = response.json()
            assert "detail" in data
    
    @pytest.mark.asyncio
    async def test_webhook_endpoint_message_create_event(
        self, 
        client, 
        valid_discord_event, 
        sample_signature_headers,
        test_settings
    ):
        """Test webhook endpoint with MESSAGE_CREATE event"""
        with patch('app.config.settings.get_settings', return_value=test_settings):
            # Mock the service layer to avoid actual processing
            with patch('app.api.webhook.get_webhook_service') as mock_service:
                mock_service.return_value.process_webhook_event = AsyncMock()
                
                response = await client.post(
                    "/api/webhooks/discord",
                    json=valid_discord_event.dict(),
                    headers=sample_signature_headers
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["message"] == "Webhook received and processed successfully"
                
                # Verify that the service was called
                mock_service.return_value.process_webhook_event.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_webhook_endpoint_message_update_event(
        self, 
        client, 
        test_settings
    ):
        """Test webhook endpoint with MESSAGE_UPDATE event"""
        update_event = DiscordWebhookEvent(
            id="123456789",
            channel_id="987654321",
            type="MESSAGE_UPDATE",
            message=DiscordMessage(
                id="123456789",
                channel_id="987654321",
                author=DiscordUser(
                    id="user123",
                    username="testuser",
                    discriminator="1234"
                ),
                content="Updated message content",
                timestamp="2026-04-06T12:00:00.000Z"
            )
        )
        
        timestamp = str(int(time.time()))
        body_json = json.dumps(update_event.dict(), separators=(',', ':'))
        message = timestamp + body_json
        
        secret_bytes = test_settings.discord_webhook_secret.encode('utf-8')
        message_bytes = message.encode('utf-8')
        hmac_obj = hmac.new(secret_bytes, message_bytes, hashlib.sha256)
        signature_bytes = hmac_obj.digest()
        signature = f"discord_{signature_bytes.hex()}"
        
        headers = {
            "X-Signature-Ed25519": signature,
            "X-Signature-Timestamp": timestamp
        }
        
        with patch('app.config.settings.get_settings', return_value=test_settings):
            with patch('app.api.webhook.get_webhook_service') as mock_service:
                mock_service.return_value.process_webhook_event = AsyncMock()
                
                response = await client.post(
                    "/api/webhooks/discord",
                    json=update_event.dict(),
                    headers=headers
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["message"] == "Webhook received and processed successfully"
    
    @pytest.mark.asyncio
    async def test_webhook_endpoint_message_delete_event(
        self, 
        client, 
        test_settings
    ):
        """Test webhook endpoint with MESSAGE_DELETE event"""
        delete_event = DiscordWebhookEvent(
            id="123456789",
            channel_id="987654321",
            type="MESSAGE_DELETE"
            # No message content for delete events
        )
        
        timestamp = str(int(time.time()))
        body_json = json.dumps(delete_event.dict(), separators=(',', ':'))
        message = timestamp + body_json
        
        secret_bytes = test_settings.discord_webhook_secret.encode('utf-8')
        message_bytes = message.encode('utf-8')
        hmac_obj = hmac.new(secret_bytes, message_bytes, hashlib.sha256)
        signature_bytes = hmac_obj.digest()
        signature = f"discord_{signature_bytes.hex()}"
        
        headers = {
            "X-Signature-Ed25519": signature,
            "X-Signature-Timestamp": timestamp
        }
        
        with patch('app.config.settings.get_settings', return_value=test_settings):
            with patch('app.api.webhook.get_webhook_service') as mock_service:
                mock_service.return_value.process_webhook_event = AsyncMock()
                
                response = await client.post(
                    "/api/webhooks/discord",
                    json=delete_event.dict(),
                    headers=headers
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["message"] == "Webhook received and processed successfully"
    
    @pytest.mark.asyncio
    async def test_test_endpoint(self, client, test_settings):
        """Test test endpoint"""
        with patch('app.config.settings.get_settings', return_value=test_settings):
            response = await client.get("/api/webhooks/test")
            
            assert response.status_code == 200
            data = response.json()
            assert "message" in data
            assert "server_port" in data
            assert "content_keywords" in data
            assert "signature_tolerance" in data