#!/usr/bin/env python3
# ABOUTME: Bulk import script to sync existing ContentSubmission data to Elasticsearch

import asyncio
import logging
import sys
from pathlib import Path

# Add the backend directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.services.elasticsearch_service import elasticsearch_service
from app.models.database import ContentSubmission

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def bulk_import_content():
    """Bulk import all existing ContentSubmission data to Elasticsearch"""
    logger.info("Starting bulk import of ContentSubmission data to Elasticsearch")

    db = SessionLocal()
    try:
        # Check Elasticsearch connection
        if not elasticsearch_service.client:
            logger.error(
                "Elasticsearch is not available. Please ensure Elasticsearch is running."
            )
            return False

        # Get all content submissions
        submissions = db.query(ContentSubmission).all()

        if not submissions:
            logger.info("No ContentSubmission records found to import")
            return True

        logger.info(f"Found {len(submissions)} ContentSubmission records to import")

        # Reindex all content (this will recreate the index and bulk import)
        elasticsearch_service.reindex_all_content(db)

        logger.info("Bulk import completed successfully")
        return True

    except Exception as e:
        logger.error(f"Bulk import failed: {e}")
        return False
    finally:
        db.close()


if __name__ == "__main__":
    success = bulk_import_content()
    sys.exit(0 if success else 1)
