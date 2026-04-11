"""
Tests for the newsletter service.
"""

import pytest
import pytest_asyncio
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.newsletter import NewsletterService
from app.core.integrations import SendGridIntegration, IntegrationResponse
from app.schemas.content import ContentResponse, CurationSignal


@pytest.fixture
def mock_sendgrid_integration():
    """Create a mock SendGrid integration."""
    integration = MagicMock(spec=SendGridIntegration)
    integration.send_bulk_email = AsyncMock(
        return_value=IntegrationResponse(success=True)
    )
    return integration


@pytest.fixture
def newsletter_service(mock_sendgrid_integration):
    """Create a newsletter service instance."""
    return NewsletterService(mock_sendgrid_integration)


@pytest.mark.asyncio
class TestNewsletterService:
    """Test cases for NewsletterService."""

    async def test_generate_weekly_digest(self, newsletter_service):
        """Test generating the weekly digest."""
        mock_db = MagicMock(spec=AsyncSession)

        # Create some mock content items
        now = datetime.now(timezone.utc)
        items = [
            MagicMock(
                id=uuid.uuid4(),
                title=f"Item {i}",
                description="Description",
                url=f"https://example.com/item/{i}",
                author="Author",
                published_at=now - timedelta(days=i),
                thumbnail_url=f"https://example.com/img_{i}.png",
                curation_signals=CurationSignal(upvotes=10 - i, downvotes=0),
                category="strategy",
                tags=["tag"],
                external_id=f"ext_{i}",
                source=MagicMock(type="rss"),
            )
            for i in range(5)
        ]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = items
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch(
            "app.core.curation.curation_service.get_item_signals"
        ) as mock_signals:
            mock_signals.return_value = {"upvotes": 0, "downvotes": 0}
            with patch(
                "app.core.curation.curation_service.calculate_score"
            ) as mock_score:
                mock_score.side_effect = lambda u, d, p: float(u)

                digest = await newsletter_service.generate_weekly_digest(mock_db)

                assert len(digest) == 5
                assert digest[0].title == "Item 0"
                assert digest[0].curation_signals.upvotes == 10

    def test_format_digest_html(self, newsletter_service):
        """Test formatting the digest HTML."""
        items = [
            ContentResponse(
                id=uuid.uuid4(),
                title="Test Item",
                description="Test Description",
                url="https://example.com/test",
                source="rss",
                external_id="ext123",
                author="Test Author",
                published_at=datetime.now(),
                thumbnail_url="https://example.com/test.png",
                curation_signals=CurationSignal(upvotes=42, downvotes=0),
                score=10.0,
                category="strategy",
                tags=["tag1"],
            )
        ]

        html = newsletter_service.format_digest_html(items)

        assert "RiftBound Weekly Digest" in html
        assert "Test Item" in html
        assert "Test Author" in html
        assert "https://example.com/test" in html
        assert "42 upvotes" in html

    async def test_send_weekly_newsletter(
        self, newsletter_service, mock_sendgrid_integration
    ):
        """Test sending the weekly newsletter."""
        mock_db = MagicMock(spec=AsyncSession)

        # Mock generate_weekly_digest
        items = [MagicMock(spec=ContentResponse, title="Top Item")]
        with patch.object(
            newsletter_service, "generate_weekly_digest", return_value=items
        ):
            with patch.object(
                newsletter_service, "format_digest_html", return_value="<html></html>"
            ):
                recipients = ["user1@example.com", "user2@example.com"]
                success = await newsletter_service.send_weekly_newsletter(
                    mock_db, recipients
                )

                assert success is True
                mock_sendgrid_integration.send_bulk_email.assert_called_once()
                args, kwargs = mock_sendgrid_integration.send_bulk_email.call_args
                assert kwargs["to_emails"] == recipients
                assert "RiftBound Weekly Digest" in kwargs["subject"]

    async def test_send_weekly_newsletter_no_items(
        self, newsletter_service, mock_sendgrid_integration
    ):
        """Test sending the weekly newsletter when no items are found."""
        mock_db = MagicMock(spec=AsyncSession)

        with patch.object(
            newsletter_service, "generate_weekly_digest", return_value=[]
        ):
            success = await newsletter_service.send_weekly_newsletter(
                mock_db, ["test@example.com"]
            )

            assert success is False
            mock_sendgrid_integration.send_bulk_email.assert_not_called()
