"""
Analysis API Routes
Submit URLs, messages, and transactions for analysis.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.analysis import (
    MessageAnalysisRequest,
    MessageAnalysisResponse,
    TransactionAnalysisRequest,
    TransactionAnalysisResponse,
    URLAnalysisRequest,
    URLAnalysisResponse,
    AnalysisStatusResponse,
)

router = APIRouter(prefix="/analyze", tags=["Analysis"])


@router.post("/url", response_model=URLAnalysisResponse, status_code=status.HTTP_202_ACCEPTED)
async def analyze_url(
    request: URLAnalysisRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Submit a URL for analysis.
    Returns a submission ID for tracking progress.
    """
    # TODO: Implement actual analysis queueing
    # For now, return a mock response
    from uuid import uuid4
    submission_id = uuid4()

    return URLAnalysisResponse(
        submission_id=submission_id,
        status="pending",
        analysis=None,
        error=None,
    )


@router.post("/message", response_model=MessageAnalysisResponse, status_code=status.HTTP_202_ACCEPTED)
async def analyze_message(
    request: MessageAnalysisRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Submit a message (email/SMS) for analysis.
    Returns a submission ID for tracking progress.
    """
    from uuid import uuid4
    submission_id = uuid4()

    return MessageAnalysisResponse(
        submission_id=submission_id,
        status="pending",
        analysis=None,
        error=None,
    )


@router.post("/transaction", response_model=TransactionAnalysisResponse, status_code=status.HTTP_202_ACCEPTED)
async def analyze_transaction(
    request: TransactionAnalysisRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Submit transactions for anomaly detection.
    Returns a submission ID for tracking progress.
    """
    from uuid import uuid4
    submission_id = uuid4()

    return TransactionAnalysisResponse(
        submission_id=submission_id,
        status="pending",
        analysis=None,
        error=None,
    )


@router.get("/status/{submission_id}", response_model=AnalysisStatusResponse)
async def get_analysis_status(
    submission_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get analysis status and results.
    """
    # TODO: Implement actual status lookup
    return AnalysisStatusResponse(
        submission_id=submission_id,
        status="completed",
        progress=100,
        started_at="2026-12-13T10:00:00Z",
        completed_at="2026-12-13T10:00:05Z",
        error=None,
    )