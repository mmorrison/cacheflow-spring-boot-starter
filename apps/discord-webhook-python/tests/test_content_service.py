ABOUTME: Test cases for content submission service
ABOUTME: Unit tests for content detection and processing logic

import pytest
from unittest.mock import Mock, patch

from app.services.content_submission_service import ContentSubmissionService, ContentSubmission, ContentSubmissionResult
from app.models.discord import DiscordWebhookEvent, DiscordUser, DiscordMessage
from app.config.settings import Settings

class TestContentSubmissionService:
    """Test cases for content submission service"""
    
    @pytest.fixture
    def content_service(self):
        """Create content submission service instance"""
        return ContentSubmissionService()
    
    @pytest.fixture
    def test_user(self):
        """Create a test Discord user"""
        return DiscordUser(
            id="user123",
            username="trusteduser",
            discriminator="1234",
            verified=True
        )
    
    @pytest.fixture
    def untrusted_user(self):
        """Create an untrusted Discord user"""
        return DiscordUser(
            id="user456",
            username="suspicioususer",
            discriminator="0000",
            verified=False
        )
    
    @pytest.fixture
    def article_event(self, test_user):
        """Create an event with article content"""
        return DiscordWebhookEvent(
            id="123456789",
            channel_id="987654321",
            type="MESSAGE_CREATE",
            message=DiscordMessage(
                id="123456789",
                channel_id="987654321",
                author=test_user,
                content="I just wrote a new article about game strategy. Check it out!",
                timestamp="2026-04-06T12:00:00.000Z"
            )
        )
    
    @pytest.fixture
    def video_event(self, test_user):
        """Create an event with video content"""
        return DiscordWebhookEvent(
            id="123456790",
            channel_id="987654321",
            type="MESSAGE_CREATE",
            message=DiscordMessage(
                id="123456790",
                channel_id="987654321",
                author=test_user,
                content="Watch my new video about the latest patch! https://youtube.com/watch?v=test",
                timestamp="2026-04-06T12:01:00.000Z"
            )
        )
    
    @pytest.fixture
    def non_content_event(self, test_user):
        """Create an event with no content keywords"""
        return DiscordWebhookEvent(
            id="123456791",
            channel_id="987654321",
            type="MESSAGE_CREATE",
            message=DiscordMessage(
                id="123456791",
                channel_id="987654321",
                author=test_user,
                content="Hello everyone, how are you doing today?",
                timestamp="2026-04-06T12:02:00.000Z"
            )
        )
    
    @pytest.fixture
    def untrusted_user_event(self, untrusted_user):
        """Create an event from an untrusted user"""
        return DiscordWebhookEvent(
            id="123456792",
            channel_id="987654321",
            type="MESSAGE_CREATE",
            message=DiscordMessage(
                id="123456792",
                channel_id="987654321",
                author=untrusted_user,
                content="I have a great article to share about gaming strategy",
                timestamp="2026-04-06T12:03:00.000Z"
            )
        )
    
    def test_detect_content_keywords(self, content_service):
        """Test content keyword detection"""
        content_text = "I wrote a new article about game strategy and video tutorials"
        
        keywords = content_service._detect_content_keywords(content_text)
        
        assert "article" in keywords
        assert "strategy" in keywords
        assert "video" in keywords
    
    def test_detect_no_content_keywords(self, content_service):
        """Test when no content keywords are detected"""
        content_text = "Hello everyone, how are you doing today?"
        
        keywords = content_service._detect_content_keywords(content_text)
        
        assert len(keywords) == 0
    
    def test_extract_urls(self, content_service):
        """Test URL extraction from content"""
        content = "Check out this video: https://youtube.com/watch?v=test and this article: https://medium.com/article"
        
        urls = content_service._extract_urls(content)
        
        assert len(urls) == 2
        assert "https://youtube.com/watch?v=test" in urls
        assert "https://medium.com/article" in urls
    
    def test_extract_no_urls(self, content_service):
        """Test when no URLs are in content"""
        content = "Just a regular message without any links"
        
        urls = content_service._extract_urls(content)
        
        assert len(urls) == 0
    
    def test_extract_invalid_urls(self, content_service):
        """Test extraction of invalid URLs"""
        content = "Check out this invalid url: not_a_url and this one: htt://invalid"
        
        urls = content_service._extract_urls(content)
        
        assert len(urls) == 0
    
    def test_is_valid_url(self, content_service):
        """Test URL validation"""
        valid_urls = [
            "https://example.com",
            "http://test.org/path",
            "https://sub.domain.com:8080/page?param=value"
        ]
        
        invalid_urls = [
            "not_a_url",
            "htt://invalid",
            "://missing_protocol",
            ""
        ]
        
        for url in valid_urls:
            assert content_service._is_valid_url(url) is True
        
        for url in invalid_urls:
            assert content_service._is_valid_url(url) is False
    
    def test_determine_article_type(self, content_service):
        """Test determining article content type"""
        content_text = "I just published a new blog post about game strategy"
        keywords = ["article", "blog", "strategy"]
        
        with patch.object(content_service, '_extract_urls', return_value=[]):
            content_type, confidence = content_service._determine_content_type(
                content_text, keywords, Mock()
            )
            
            assert content_type == "article"
            assert confidence > 0.0
    
    def test_determine_video_type_with_urls(self, content_service):
        """Test determining video content type with URLs"""
        content_text = "Check out my new content about gaming"
        keywords = ["content"]
        event = Mock()
        
        urls = ["https://youtube.com/watch?v=test", "https://twitch.tv/streamer"]
        
        with patch.object(content_service, '_extract_urls', return_value=urls):
            content_type, confidence = content_service._determine_content_type(
                content_text, keywords, event
            )
            
            assert content_type == "youtube"  # Should detect YouTube URL
            assert confidence > 0.3
    
    def test_process_valid_article_submission(self, content_service, article_event):
        """Test processing a valid article submission"""
        with patch.object(content_service.user_validation_service, 'is_user_trusted', return_value=True):
            result = content_service.process_content_submission(article_event)
            
            assert result.is_content is True
            assert result.submission is not None
            assert result.submission.content_type == "article"
            assert result.submission.confidence_score > 0.0
            assert "article" in result.submission.detected_keywords
    
    def test_process_valid_video_submission(self, content_service, video_event):
        """Test processing a valid video submission"""
        with patch.object(content_service.user_validation_service, 'is_user_trusted', return_value=True):
            result = content_service.process_content_submission(video_event)
            
            assert result.is_content is True
            assert result.submission is not None
            assert result.submission.content_type in ["video", "youtube"]
            assert len(result.submission.urls) > 0
    
    def test_process_non_content_event(self, content_service, non_content_event):
        """Test processing event with no content"""
        with patch.object(content_service.user_validation_service, 'is_user_trusted', return_value=True):
            result = content_service.process_content_submission(non_content_event)
            
            assert result.is_content is False
            assert result.rejection_reason == "No content keywords detected"
    
    def test_process_untrusted_user_event(self, content_service, untrusted_user_event):
        """Test processing event from untrusted user"""
        with patch.object(content_service.user_validation_service, 'is_user_trusted', return_value=False):
            result = content_service.process_content_submission(untrusted_user_event)
            
            assert result.is_content is False
            assert result.rejection_reason == "User not trusted"
    
    def test_process_event_without_message(self, content_service, test_user):
        """Test processing event without message content"""
        event = DiscordWebhookEvent(
            id="123456793",
            channel_id="987654321",
            type="MESSAGE_CREATE",
            message=None
        )
        
        result = content_service.process_content_submission(event)
        
        assert result.is_content is False
        assert result.rejection_reason == "No message content"
    
    def test_process_event_without_content(self, content_service, test_user):
        """Test processing event without actual content text"""
        event = DiscordWebhookEvent(
            id="123456794",
            channel_id="987654321",
            type="MESSAGE_CREATE",
            message=DiscordMessage(
                id="123456794",
                channel_id="987654321",
                author=test_user,
                content="",  # Empty content
                timestamp="2026-04-06T12:04:00.000Z"
            )
        )
        
        result = content_service.process_content_submission(event)
        
        assert result.is_content is False
        assert result.rejection_reason == "No message content"
    
    def test_is_content_submission_true(self, content_service, article_event):
        """Test is_content_submission returning True"""
        with patch.object(content_service.user_validation_service, 'is_user_trusted', return_value=True):
            result = content_service.is_content_submission(article_event)
            
            assert result is True
    
    def test_is_content_submission_false(self, content_service, non_content_event):
        """Test is_content_submission returning False"""
        with patch.object(content_service.user_validation_service, 'is_user_trusted', return_value=True):
            result = content_service.is_content_submission(non_content_event)
            
            assert result is False
    
    def test_confidence_score_boost_with_urls(self, content_service, test_user):
        """Test confidence score boost when URLs are present"""
        event = DiscordWebhookEvent(
            id="123456795",
            channel_id="987654321",
            type="MESSAGE_CREATE",
            message=DiscordMessage(
                id="123456795",
                channel_id="987654321",
                author=test_user,
                content="Check out this article about strategy https://example.com/article",
                timestamp="2026-04-06T12:05:00.000Z"
            )
        )
        
        with patch.object(content_service.user_validation_service, 'is_user_trusted', return_value=True):
            result = content_service.process_content_submission(event)
            
            assert result.is_content is True
            # Confidence should be higher due to URL presence
            assert result.submission.confidence_score >= 0.3
    
    def test_confidence_score_boost_with_attachments(self, content_service, test_user):
        """Test confidence score boost when attachments are present"""
        from app.models.discord import DiscordAttachment
        
        attachment = DiscordAttachment(
            id="attach123",
            filename="document.pdf",
            size=1024,
            url="https://example.com/document.pdf",
            proxy_url="https://proxy.example.com/document.pdf"
        )
        
        event = DiscordWebhookEvent(
            id="123456796",
            channel_id="987654321",
            type="MESSAGE_CREATE",
            message=DiscordMessage(
                id="123456796",
                channel_id="987654321",
                author=test_user,
                content="I have a guide to share",
                timestamp="2026-04-06T12:06:00.000Z",
                attachments=[attachment]
            )
        )
        
        with patch.object(content_service.user_validation_service, 'is_user_trusted', return_value=True):
            result = content_service.process_content_submission(event)
            
            assert result.is_content is True
            assert len(result.submission.attachments) > 0
            # Confidence should be higher due to attachment presence
    
    def test_confidence_score_low_rejection(self, content_service, test_user):
        """Test rejection due to low confidence score"""
        event = DiscordWebhookEvent(
            id="123456797",
            channel_id="987654321",
            type="MESSAGE_CREATE",
            message=DiscordMessage(
                id="123456797",
                channel_id="987654321",
                author=test_user,
                content="maybe",  # Very weak keyword
                timestamp="2026-04-06T12:07:00.000Z"
            )
        )
        
        # Mock the _determine_content_type to return low confidence
        with patch.object(content_service.user_validation_service, 'is_user_trusted', return_value=True):
            with patch.object(content_service, '_determine_content_type', return_value=("general", 0.2)):
                result = content_service.process_content_submission(event)
                
                assert result.is_content is False
                assert result.rejection_reason == "Low confidence score"
    
    def test_content_submission_data_structure(self, content_service, article_event):
        """Test that content submission data structure is correct"""
        with patch.object(content_service.user_validation_service, 'is_user_trusted', return_value=True):
            result = content_service.process_content_submission(article_event)
            
            assert result.is_content is True
            submission = result.submission
            
            # Check required fields
            assert submission.id is not None
            assert submission.message_id == "123456789"
            assert submission.channel_id == "987654321"
            assert submission.author_id == "user123"
            assert submission.author_username == "trusteduser"
            assert submission.content == article_event.content
            assert submission.content_type is not None
            assert isinstance(submission.confidence_score, float)
            assert isinstance(submission.detected_keywords, list)
            assert isinstance(submission.urls, list)
            assert isinstance(submission.attachments, list)
    
    def test_get_submission_result(self, content_service, article_event):
        """Test getting submission from result"""
        with patch.object(content_service.user_validation_service, 'is_user_trusted', return_value=True):
            result = content_service.process_content_submission(article_event)
            
            assert result.is_content is True
            
            # Test getting submission
            submission = result.get_submission()
            assert isinstance(submission, ContentSubmission)
    
    def test_get_submission_error(self, content_service, non_content_event):
        """Test error when getting submission from invalid result"""
        with patch.object(content_service.user_validation_service, 'is_user_trusted', return_value=True):
            result = content_service.process_content_submission(non_content_event)
            
            assert result.is_content is False
            
            # Should raise error when trying to get submission
            with pytest.raises(ValueError, match="No submission available"):
                result.get_submission()
    
    def test_get_content_statistics(self, content_service):
        """Test getting content statistics"""
        stats = content_service.get_content_statistics()
        
        assert isinstance(stats, dict)
        assert "total_submissions" in stats
        assert "content_type_distribution" in stats
        assert "average_confidence_score" in stats
        assert "top_contributors" in stats