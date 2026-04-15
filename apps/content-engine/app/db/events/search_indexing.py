from sqlalchemy import event
from sqlalchemy.orm import Session
from app.models.content import ContentItem
from app.workers.tasks import index_content_item, delete_content_item_from_index
import logging

logger = logging.getLogger(__name__)


@event.listens_for(ContentItem, 'after_insert')
def on_content_item_insert(mapper, connection, target):
    """
    Event listener for ContentItem creation.
    Triggers asynchronous indexing of the new content item.
    """
    try:
        # Queue the indexing task
        index_content_item.delay(str(target.id))
        logger.info(f"Queued indexing task for new content item: {target.id}")
    except Exception as e:
        logger.error(f"Failed to queue indexing task for content item {target.id}: {e}")


@event.listens_for(ContentItem, 'after_update')
def on_content_item_update(mapper, connection, target):
    """
    Event listener for ContentItem updates.
    Triggers re-indexing of the updated content item.
    """
    try:
        # Queue the indexing task
        index_content_item.delay(str(target.id))
        logger.info(f"Queued re-indexing task for updated content item: {target.id}")
    except Exception as e:
        logger.error(f"Failed to queue re-indexing task for content item {target.id}: {e}")


@event.listens_for(ContentItem, 'after_delete')
def on_content_item_delete(mapper, connection, target):
    """
    Event listener for ContentItem deletion.
    Triggers deletion of the content item from the search index.
    """
    try:
        # Queue the deletion task
        delete_content_item_from_index.delay(str(target.id))
        logger.info(f"Queued deletion task for content item: {target.id}")
    except Exception as e:
        logger.error(f"Failed to queue deletion task for content item {target.id}: {e}")
