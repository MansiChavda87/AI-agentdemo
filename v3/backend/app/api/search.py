from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.task import SearchResponse, SearchResultItem
from app.services.search_service import search_all


router = APIRouter(prefix="/api", tags=["search"])


@router.get("/search", response_model=SearchResponse)
def search(query: str = Query(min_length=1), db: Session = Depends(get_db)) -> SearchResponse:
    results = [SearchResultItem(**result) for result in search_all(db, query)]
    return SearchResponse(query=query, results=results)
