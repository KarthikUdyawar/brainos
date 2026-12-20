"""Search endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import AuthDep
from app.database.session import get_db
from app.modules.search.service import SearchService
from app.schemas.document import SearchRequest, SearchResponse

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResponse)
async def search(
    req: SearchRequest,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> SearchResponse:
    service = SearchService(db)
    return await service.search(req)


@router.get("/suggestions")
async def suggestions(
    q: str = "",
    _: str = AuthDep,
) -> dict:
    # Simple stub — can be enhanced with recent queries / popular terms
    return {"suggestions": [q] if q else []}
