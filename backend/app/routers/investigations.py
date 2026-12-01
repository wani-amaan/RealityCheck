"""Investigation, dashboard, and history endpoints."""

import math
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import get_current_user
from app.core.rate_limit import rate_limit
from app.db.database import get_db
from app.models.evidence import Evidence
from app.models.investigation import Investigation
from app.models.user import User
from app.schemas.investigation import (
    DashboardResponse,
    EvidenceResponse,
    InvestigationCreateRequest,
    InvestigationDetailResponse,
    InvestigationListResponse,
    InvestigationSummaryResponse,
)
from app.services.ai_service import (
    AICitationValidationError,
    AIConfigurationError,
    AIProviderError,
    AIResponseValidationError,
)
from app.services.investigation_service import NoSearchResultsError, run_investigation
from app.services.search_service import SearchConfigurationError, SearchProviderError
from app.services.source_registry import classify_source_context

router = APIRouter(prefix="/api", tags=["Investigations"])


def _to_summary(inv: Investigation, evidence_count: int) -> InvestigationSummaryResponse:
    return InvestigationSummaryResponse(
        id=inv.id,
        user_id=inv.user_id,
        original_claim=inv.original_claim,
        category=inv.category,
        summary=inv.summary,
        assessment=inv.assessment,
        status=inv.status,
        evidence_count=evidence_count,
        created_at=inv.created_at,
    )


def _to_detail(inv: Investigation) -> InvestigationDetailResponse:
    evidence_out: list[EvidenceResponse] = []
    for item in inv.evidence_items:
        base = EvidenceResponse.model_validate(item)
        classified = classify_source_context(
            item.publisher or "",
            url=item.url,
            title=item.title,
            snippet=item.extracted_text,
        )
        evidence_out.append(
            base.model_copy(
                update={
                    "source_tier": classified.tier_label,
                    "document_type": classified.document_type,
                    "jurisdiction": classified.jurisdiction,
                }
            )
        )

    return InvestigationDetailResponse(
        id=inv.id,
        user_id=inv.user_id,
        original_claim=inv.original_claim,
        category=inv.category,
        summary=inv.summary,
        assessment=inv.assessment,
        limitations=inv.limitations or [],
        status=inv.status,
        created_at=inv.created_at,
        evidence_items=evidence_out,
    )


def _get_owned_investigation(
    db: Session,
    investigation_id: int,
    current_user: User,
    *,
    with_evidence: bool = False,
) -> Investigation:
    stmt = select(Investigation).where(Investigation.id == investigation_id)
    if with_evidence:
        stmt = stmt.options(selectinload(Investigation.evidence_items))
    investigation = db.scalar(stmt)

    if investigation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation not found",
        )
    if investigation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this investigation",
        )
    return investigation


@router.get(
    "/dashboard",
    response_model=DashboardResponse,
    status_code=status.HTTP_200_OK,
)
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardResponse:
    """Return user's total investigations, recent reports, and latest assessment labels."""
    total = (
        db.scalar(
            select(func.count(Investigation.id)).where(
                Investigation.user_id == current_user.id
            )
        )
        or 0
    )

    completed_total = (
        db.scalar(
            select(func.count(Investigation.id)).where(
                Investigation.user_id == current_user.id,
                Investigation.status == "completed",
            )
        )
        or 0
    )

    recent_rows = db.scalars(
        select(Investigation)
        .where(Investigation.user_id == current_user.id)
        .order_by(Investigation.created_at.desc(), Investigation.id.desc())
        .limit(5)
    ).all()

    recent_ids = [inv.id for inv in recent_rows]
    counts_by_id: dict[int, int] = {}
    if recent_ids:
        count_rows = db.execute(
            select(Evidence.investigation_id, func.count(Evidence.id))
            .where(Evidence.investigation_id.in_(recent_ids))
            .group_by(Evidence.investigation_id)
        ).all()
        counts_by_id = {inv_id: count for inv_id, count in count_rows}

    recent_summaries = [
        _to_summary(inv, counts_by_id.get(inv.id, 0)) for inv in recent_rows
    ]
    latest_assessments = list(
        dict.fromkeys(inv.assessment for inv in recent_rows if inv.assessment)
    )

    return DashboardResponse(
        user_name=current_user.name,
        total_investigations=total,
        completed_investigations=completed_total,
        latest_assessments=latest_assessments,
        recent_investigations=recent_summaries,
    )


@router.post(
    "/investigations",
    response_model=InvestigationDetailResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit(scope="investigations-create", max_requests=15, window_seconds=60))],
)
def create_investigation(
    payload: InvestigationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InvestigationDetailResponse:
    """Run live search retrieval, AI evidence analysis, citation validation, and save report."""
    try:
        investigation = run_investigation(
            db,
            current_user=current_user,
            claim=payload.claim,
            category=payload.category,
            jurisdiction_focus=payload.jurisdiction_focus,
            source_mode=payload.source_mode,
            search_depth=payload.search_depth,
            days=payload.days,
        )
    except (SearchConfigurationError, AIConfigurationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except NoSearchResultsError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except (
        SearchProviderError,
        AIProviderError,
        AIResponseValidationError,
        AICitationValidationError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_424_FAILED_DEPENDENCY,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    loaded = _get_owned_investigation(
        db, investigation.id, current_user, with_evidence=True
    )
    return _to_detail(loaded)


@router.get(
    "/investigations",
    response_model=InvestigationListResponse,
    status_code=status.HTTP_200_OK,
)
def list_investigations(
    q: str | None = Query(default=None, max_length=200),
    assessment: str | None = Query(default=None, max_length=80),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InvestigationListResponse:
    """List paginated investigations belonging to the authenticated user."""
    filters = [Investigation.user_id == current_user.id]

    if q and q.strip():
        search_term = f"%{q.strip()}%"
        filters.append(Investigation.original_claim.ilike(search_term))

    if assessment and assessment.strip() and assessment.strip().lower() != "all":
        filters.append(Investigation.assessment == assessment.strip())

    total = (
        db.scalar(select(func.count(Investigation.id)).where(*filters)) or 0
    )
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size

    rows = db.scalars(
        select(Investigation)
        .where(*filters)
        .order_by(Investigation.created_at.desc(), Investigation.id.desc())
        .offset(offset)
        .limit(page_size)
    ).all()

    row_ids = [inv.id for inv in rows]
    counts_by_id: dict[int, int] = {}
    if row_ids:
        count_rows = db.execute(
            select(Evidence.investigation_id, func.count(Evidence.id))
            .where(Evidence.investigation_id.in_(row_ids))
            .group_by(Evidence.investigation_id)
        ).all()
        counts_by_id = {inv_id: count for inv_id, count in count_rows}

    items = [_to_summary(inv, counts_by_id.get(inv.id, 0)) for inv in rows]

    return InvestigationListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/investigations/{investigation_id}",
    response_model=InvestigationDetailResponse,
    status_code=status.HTTP_200_OK,
)
def get_investigation(
    investigation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InvestigationDetailResponse:
    """Return a single investigation owned by the authenticated user."""
    investigation = _get_owned_investigation(
        db, investigation_id, current_user, with_evidence=True
    )
    return _to_detail(investigation)


@router.delete(
    "/investigations/{investigation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_investigation(
    investigation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete an investigation owned by the authenticated user."""
    investigation = _get_owned_investigation(db, investigation_id, current_user)
    db.delete(investigation)
    db.commit()
