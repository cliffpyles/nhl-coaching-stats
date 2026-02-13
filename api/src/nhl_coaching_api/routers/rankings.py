"""Rankings router: leaderboards by category."""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

router = APIRouter()

RANKING_CATEGORIES = ("overall", "offense", "defense", "special_teams", "discipline", "clutch")


class RankingsResponse(BaseModel):
    category: str
    rankings: list[dict]
    total: int


@router.get("/rankings/{category}", response_model=RankingsResponse)
def get_rankings(
    request: Request,
    category: str,
    min_games: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> RankingsResponse:
    """Rankings by category: overall, offense, defense, special_teams, discipline, clutch."""
    if category not in RANKING_CATEGORIES:
        raise HTTPException(status_code=404, detail=f"Category must be one of {RANKING_CATEGORIES}")
    from nhl_coaching_api.services.analytics_service import get_rankings as svc_rankings
    rankings_list, total = svc_rankings(
        request.app.state.bq,
        request.app.state.settings,
        category=category,
        min_games=min_games,
        limit=limit,
        offset=offset,
    )
    return RankingsResponse(category=category, rankings=rankings_list, total=total)
