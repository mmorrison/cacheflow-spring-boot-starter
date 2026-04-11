# ABOUTME: Content submission API endpoints

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.core.database import get_db
from app.models.schemas import ContentSubmissionCreate, ContentSubmissionResponse
from app.services.content_service import ContentService
from app.services.auth_service import AuthService

router = APIRouter()
security = HTTPBearer()
content_service = ContentService()
auth_service = AuthService()


@router.post(
    "/submit",
    response_model=ContentSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_content(
    submission: ContentSubmissionCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    """
    Submit a new content link for moderation.
    Requires authentication via Kratos.
    """
    try:
        # Verify the user token with Kratos
        user_id = await auth_service.verify_token(credentials.credentials)

        # Validate the URL
        validated_url = await content_service.validate_url(submission.url)

        # Create the submission
        content_submission = await content_service.create_submission(
            db=db,
            user_id=user_id,
            url=validated_url,
            title=submission.title,
            description=submission.description,
            content_type=submission.content_type,
            tags=submission.tags,
        )

        return content_submission

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/submissions", response_model=List[ContentSubmissionResponse])
async def get_user_submissions(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
):
    """
    Get all submissions for the authenticated user.
    """
    try:
        user_id = await auth_service.verify_token(credentials.credentials)
        submissions = await content_service.get_user_submissions(
            db=db, user_id=user_id, skip=skip, limit=limit
        )
        return submissions
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/submissions/{submission_id}", response_model=ContentSubmissionResponse)
async def get_submission(
    submission_id: int,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    """
    Get a specific submission by ID.
    User can only access their own submissions.
    """
    try:
        user_id = await auth_service.verify_token(credentials.credentials)
        submission = await content_service.get_submission(
            db=db, submission_id=submission_id, user_id=user_id
        )

        if not submission:
            raise HTTPException(status_code=404, detail="Submission not found")

        return submission
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")
