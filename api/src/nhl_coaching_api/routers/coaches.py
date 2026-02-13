"""Coaches router: list, detail, similar, compare."""

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel

router = APIRouter()


class CoachListResponse(BaseModel):
    coaches: list[dict]
    total: int


class CoachDetailResponse(BaseModel):
    coach: dict


@router.get("/coaches", response_model=CoachListResponse)
def list_coaches(
    request: Request,
    team_id: int | None = None,
    min_games: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> CoachListResponse:
    """List coaches with optional filters."""
    bq = request.app.state.bq
    from nhl_coaching_api.services.coach_service import list_coaches as svc_list
    coaches_list, total = svc_list(bq, request.app.state.settings, team_id=team_id, min_games=min_games, limit=limit, offset=offset)
    return CoachListResponse(coaches=coaches_list, total=total)


@router.get("/coaches/compare", response_model=dict)
def compare_coaches(request: Request, ids: str) -> dict:
    """Side-by-side comparison of coaches (ids comma-separated)."""
    from nhl_coaching_api.services.analytics_service import compare_coaches as svc_compare
    id_list = [x.strip() for x in ids.split(",") if x.strip()]
    if not id_list:
        raise HTTPException(status_code=400, detail="ids required")
    return svc_compare(request.app.state.bq, request.app.state.settings, id_list)


@router.get("/coaches/{coach_id}", response_model=CoachDetailResponse)
def get_coach(request: Request, coach_id: str) -> CoachDetailResponse:
    """Full coach profile by ID (e.g. leader_name|leader_team_id|tenure_start|tenure_end)."""
    from nhl_coaching_api.services.coach_service import get_coach as svc_get
    coach = svc_get(request.app.state.bq, request.app.state.settings, coach_id)
    if not coach:
        raise HTTPException(status_code=404, detail="Coach not found")
    return CoachDetailResponse(coach=coach)


@router.get("/coaches/{coach_id}/similar", response_model=dict)
def get_similar_coaches(request: Request, coach_id: str, limit: int = 10) -> dict:
    """Find similar coaches by style (PC distance)."""
    from nhl_coaching_api.services.analytics_service import get_similar_coaches as svc_similar
    return svc_similar(request.app.state.bq, request.app.state.settings, coach_id, limit=limit)
