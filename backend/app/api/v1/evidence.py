"""
Evidence API Routes
Submit and manage evidence for analysis.
"""
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.evidence import Evidence, EvidenceType
from app.models.analysis import AnalysisResult
from app.models.case import Case
from app.models.user import User
from app.schemas.evidence import EvidenceCreate, EvidenceResponse, EvidenceListResponse
from app.schemas.analysis import AnalysisStatusResponse
from app.workers.analysis_tasks import analyze_evidence_task

router = APIRouter(prefix="", tags=["Evidence"])


@router.post("", response_model=EvidenceResponse, status_code=status.HTTP_201_CREATED)
async def create_evidence(
    evidence_data: EvidenceCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
):
    """
    Submit new evidence for analysis.
    """
    # Verify case exists and user has access
    case = await db.get(Case, evidence_data.case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    # Check permissions
    if current_user.role.value != "admin":
        if case.creator_id != current_user.id and case.assignee_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to add evidence to this case")

    # Create evidence
    evidence = Evidence(
        case_id=evidence_data.case_id,
        evidence_type=evidence_data.evidence_type,
        source=evidence_data.source,
        raw_content=evidence_data.raw_content,
        normalized_content=evidence_data.normalized_content,
        provenance=evidence_data.provenance,
        submitted_by=current_user.id,
    )
    db.add(evidence)
    await db.commit()
    await db.refresh(evidence)

    # Queue analysis task
    analyze_evidence_task.delay(str(evidence.id), str(evidence.case_id))

    return EvidenceResponse.model_validate(evidence)


@router.get("", response_model=EvidenceListResponse)
async def list_evidence(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    case_id: Optional[UUID] = Query(None),
    evidence_type: Optional[EvidenceType] = Query(None),
    processing_status: Optional[str] = Query(None),
):
    """
    List evidence with filtering.
    """
    query = select(Evidence).options(selectinload(Evidence.analysis_results))

    if case_id:
        query = query.where(Evidence.case_id == case_id)
    if evidence_type:
        query = query.where(Evidence.evidence_type == evidence_type)
    if processing_status:
        query = query.where(Evidence.processing_status == processing_status)

    # Non-admin users only see evidence in their cases
    if current_user.role.value != "admin":
        subquery = select(Case.id).where(
            (Case.creator_id == current_user.id) | (Case.assignee_id == current_user.id)
        )
        query = query.where(Evidence.case_id.in_(subquery))

    query = query.order_by(Evidence.submitted_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    evidence_list = result.scalars().all()

    # Build response with analysis summary
    evidence_responses = []
    for ev in evidence_list:
        analysis_summary = []
        for ar in ev.analysis_results:
            analysis_summary.append({
                "module": ar.module_name.value,
                "prediction": ar.prediction.get("label", "unknown"),
                "confidence": ar.confidence,
                "model_version": ar.model_version,
            })

        evidence_responses.append(EvidenceResponse(
            id=ev.id,
            case_id=ev.case_id,
            evidence_type=ev.evidence_type.value,
            source=ev.source,
            raw_content=ev.raw_content,
            normalized_content=ev.normalized_content,
            provenance=ev.provenance,
            file_path=ev.file_path,
            file_hash=ev.file_hash,
            file_size=ev.file_size,
            mime_type=ev.mime_type,
            submitted_by=ev.submitted_by,
            submitted_at=ev.submitted_at.isoformat(),
            processed_at=ev.processed_at.isoformat() if ev.processed_at else None,
            processing_status=ev.processing_status,
            processing_error=ev.processing_error,
            analysis_results=analysis_summary,
        ))

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    return EvidenceListResponse(
        data=evidence_responses,
        pagination={
            "page": page,
            "page_size": page_size,
            "total_items": total,
            "total_pages": (total + page_size - 1) // page_size,
            "has_next": page * page_size < total,
            "has_prev": page > 1,
        },
        meta={},
    )


@router.get("/{evidence_id}", response_model=EvidenceResponse)
async def get_evidence(
    evidence_id: UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
):
    """
    Get evidence by ID with analysis results.
    """
    result = await db.execute(
        select(Evidence)
        .options(selectinload(Evidence.analysis_results))
        .where(Evidence.id == evidence_id)
    )
    evidence = result.scalar_one_or_none()

    if not evidence:
        raise HTTPException(status_code=404, detail="Evidence not found")

    # Check permissions
    case = await db.get(Case, evidence.case_id)
    if current_user.role.value != "admin":
        if case.creator_id != current_user.id and case.assignee_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized")

    analysis_summary = []
    for ar in evidence.analysis_results:
        analysis_summary.append({
            "module": ar.module_name.value,
            "prediction": ar.prediction.get("label", "unknown"),
            "confidence": ar.confidence,
            "model_version": ar.model_version,
        })

    return EvidenceResponse(
        id=evidence.id,
        case_id=evidence.case_id,
        evidence_type=evidence.evidence_type.value,
        source=evidence.source,
        raw_content=evidence.raw_content,
        normalized_content=evidence.normalized_content,
        provenance=evidence.provenance,
        file_path=evidence.file_path,
        file_hash=evidence.file_hash,
        file_size=evidence.file_size,
        mime_type=evidence.mime_type,
        submitted_by=evidence.submitted_by,
        submitted_at=evidence.submitted_at.isoformat(),
        processed_at=evidence.processed_at.isoformat() if evidence.processed_at else None,
        processing_status=evidence.processing_status,
        processing_error=evidence.processing_error,
        analysis_results=analysis_summary,
    )


@router.get("/{evidence_id}/analysis", response_model=AnalysisStatusResponse)
async def get_evidence_analysis_status(
    evidence_id: UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
):
    """
    Get analysis status for evidence.
    """
    evidence = await db.get(Evidence, evidence_id)
    if not evidence:
        raise HTTPException(status_code=404, detail="Evidence not found")

    # Check permissions
    case = await db.get(Case, evidence.case_id)
    if current_user.role.value != "admin":
        if case.creator_id != current_user.id and case.assignee_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized")

    # Get latest analysis
    result = await db.execute(
        select(AnalysisResult)
        .where(AnalysisResult.evidence_id == evidence_id)
        .order_by(AnalysisResult.analyzed_at.desc())
    )
    latest_analysis = result.scalars().first()

    return AnalysisStatusResponse(
        submission_id=evidence.id,
        status=evidence.processing_status,
        progress=100 if evidence.processing_status == "completed" else 50 if evidence.processing_status == "processing" else 0,
        stage=evidence.processing_status,
        message=f"Analysis {evidence.processing_status}",
        started_at=evidence.submitted_at.isoformat(),
        completed_at=evidence.processed_at.isoformat() if evidence.processed_at else None,
        error=evidence.processing_error,
        result=latest_analysis.prediction if latest_analysis else None,
    )