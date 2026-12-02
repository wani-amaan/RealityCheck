"""Protected search preview endpoint for external source retrieval."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.deps import get_current_user
from app.core.rate_limit import rate_limit
from app.models.user import User
from app.schemas.search import SearchQueryRequest, SearchQueryResponse
from app.services.search_service import (
    SearchConfigurationError,
    SearchProviderError,
    search_claim,
)

router = APIRouter(prefix="/api", tags=["Search"])


@router.post(
    "/search",
    response_model=SearchQueryResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(rate_limit(scope="search-preview", max_requests=20, window_seconds=60))],
)
def preview_search(
    payload: SearchQueryRequest,
    _current_user: User = Depends(get_current_user),
) -> SearchQueryResponse:
    """Query the configured external search provider and return deduplicated sources."""
    try:
        provider, results = search_claim(
            payload.query,
            max_results=payload.max_results,
            category=payload.category,
            jurisdiction_focus=payload.jurisdiction_focus,
            source_mode=payload.source_mode,
            search_depth=payload.search_depth,
            days=payload.days,
        )
    except SearchConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except SearchProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_424_FAILED_DEPENDENCY,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return SearchQueryResponse(
        query=payload.query,
        provider=provider,
        total_results=len(results),
        results=results,
    )
