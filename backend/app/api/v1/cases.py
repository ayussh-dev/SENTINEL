"""
Cases API Routes
Case management, evidence, notes, timeline, and reports.
"""
from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permission
from app.models.case import Case, CaseStatus
from app.models.evidence import Evidence
from app.models.audit import AnalystNote, CaseTimeline, Report
from app.schemas.case import (
    CaseCreate,
    CaseUpdate,
    CaseResponse,
    CaseDetailResponse,
    CaseListResponse,
)
from app.schemas.evidence import EvidenceCreate, EvidenceResponse
from app.schemas.auth import User

router = APIRouter(prefix="/cases", tags=["Cases"])


@router.post("", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
async def create_case(
    case_data: CaseCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new investigation case.
    """
    # Generate case number
    year = datetime.now().year
    result = await db.execute(
        select(func.count(Case.id)).where(Case.case_number.like(f"SNT-{year}-%"))
    )
    seq_num = result.scalar() + 1
    case_number = f"SNT-{year}-{seq_num:06d}"

    # Create case
    case = Case(
        case_number=case_number,
        title=case_data.title,
        description=case_data.description,
        creator_id=current_user.id,
        assignee_id=case_data.assignee_id,
        tags=case_data.tags,
        priority=case_data.priority,
        due_date=case_data.due_date,
    )
    db.add(case)
    await db.flush()

    # Link evidence if provided
    if case_data.evidence_ids:
        for ev_id in case_data.evidence_ids:
            evidence = await db.get(Evidence, ev_id)
            if evidence:
                evidence.case_id = case.id

    await db.commit()
    await db.refresh(case)

    return CaseResponse.model_validate(case)


@router.get("", response_model=CaseListResponse)
async def list_cases(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort: str = Query("-created_at"),
    status: str | None = Query(None),
    risk_level: str | None = Query(None),
    assignee_id: UUID | None = Query(None),
    creator_id: UUID | None = Query(None),
    tags: str | None = Query(None),
):
    """
    List cases with pagination and filtering.
    """
    query = select(Case)

    # Apply filters
    if status:
        query = query.where(Case.status == status)
    if risk_level:
        query = query.where(Case.risk_level == risk_level)
    if assignee_id:
        query = query.where(Case.assignee_id == assignee_id)
    if creator_id:
        query = query.where(Case.creator_id == creator_id)
    if tags:
        tag_list = [t.strip() for t in tags.split(",")]
        query = query.where(Case.tags.op("&&")(tag_list))

    # Non-admin users only see their own cases
    if current_user.role.value != "admin":
        query = query.where(
            (Case.creator_id == current_user.id) | (Case.assignee_id == current_user.id)
        )

    # Sort
    sort_field = sort.lstrip("-")
    sort_desc = sort.startswith("-")
    if hasattr(Case, sort_field):
        order_col = getattr(Case, sort_field)
        query = query.order_by(order_col.desc() if sort_desc else order_col.asc())

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    # Paginate
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    cases = result.scalars().all()

    # Build response
    case_responses = []
    for case in cases:
        # Get counts
        ev_count = await db.scalar(
            select(func.count(Evidence.id)).where(Evidence.case_id == case.id)
        )
        # Analysis count would require joining through evidence
        # For now, use evidence count

        case_responses.append(CaseResponse(
            id=case.id,
            case_number=case.case_number,
            title=case.title,
            status=case.status.value,
            risk_level=case.risk_level.value if case.risk_level else None,
            risk_score=case.risk_score,
            creator_name=case.creator.full_name if case.creator else None,
            assignee_name=case.assignee.full_name if case.assignee else None,
            evidence_count=ev_count,
            analysis_count=0,  # TODO
            created_at=case.created_at.isoformat(),
            updated_at=case.updated_at.isoformat(),
        ))

    return CaseListResponse(
        data=case_responses,
        pagination={
            "page": page,
            "page_size": page_size,
            "total_items": total,
            "total_pages": (total + page_size - 1) // page_size,
            "has_next": page * page_size < total,
            "has_prev": page > 1,
        },
        meta={"request_id": "todo"},
    )


@router.get("/{case_id}", response_model=CaseDetailResponse)
async def get_case(
    case_id: UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
):
    """
    Get case details with evidence.
    """
    result = await db.execute(
        select(Case)
        .options(
            selectinload(Case.evidence),
            selectinload(Case.creator),
            selectinload(Case.assignee),
        )
        .where(Case.id == case_id)
    )
    case = result.scalar_one_or_none()

    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    # Check permissions
    if current_user.role.value != "admin":
        if case.creator_id != current_user.id and case.assignee_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized")

    # Build evidence list with analysis results
    evidence_list = []
    for ev in case.evidence:
        evidence_list.append({
            "id": str(ev.id),
            "evidence_type": ev.evidence_type.value,
            "source": ev.source,
            "submitted_at": ev.submitted_at.isoformat(),
            "analysis_results": [],  # TODO
        })

    return CaseDetailResponse(
        id=case.id,
        case_number=case.case_number,
        title=case.title,
        description=case.description,
        creator_id=case.creator_id,
        assignee_id=case.assignee_id,
        status=case.status.value,
        risk_level=case.risk_level.value if case.risk_level else None,
        risk_score=case.risk_score,
        risk_assessment=case.risk_assessment,
        tags=case.tags,
        priority=case.priority,
        due_date=case.due_date.isoformat() if case.due_date else None,
        closed_at=case.closed_at.isoformat() if case.closed_at else None,
        closed_by=case.closed_by,
        closure_reason=case.closure_reason,
        creator_name=case.creator.full_name if case.creator else None,
        assignee_name=case.assignee.full_name if case.assignee else None,
        evidence_count=len(case.evidence),
        analysis_count=0,
        created_at=case.created_at.isoformat(),
        updated_at=case.updated_at.isoformat(),
        evidence=evidence_list,
    )


@router.patch("/{case_id}", response_model=CaseResponse)
async def update_case(
    case_id: UUID,
    case_data: CaseUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
):
    """
    Update a case.
    """
    case = await db.get(Case, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    # Check permissions
    if current_user.role.value != "admin":
        if case.creator_id != current_user.id and case.assignee_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized")

    # Update fields
    update_data = case_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field == "status" and value:
            value = CaseStatus(value)
        if field == "risk_level" and value:
            from app.models.case import RiskLevel
            value = RiskLevel(value)
        setattr(case, field, value)

    case.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(case)

    return CaseResponse.model_validate(case)


@router.delete("/{case_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_case(
    case_id: UUID,
    current_user: Annotated[User, Depends(require_permission("case:delete"))],
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a case (admin only).
    """
    case = await db.get(Case, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    await db.delete(case)
    await db.commit()