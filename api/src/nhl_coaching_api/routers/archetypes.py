"""Archetypes router: list archetypes, coaches by archetype."""

from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter()


class ArchetypesListResponse(BaseModel):
    archetypes: list[dict]


class ArchetypeCoachesResponse(BaseModel):
    archetype_id: str
    coaches: list[dict]
    total: int


@router.get("/archetypes", response_model=ArchetypesListResponse)
def list_archetypes(request: Request) -> ArchetypesListResponse:
    """List coaching archetype profiles."""
    from nhl_coaching_api.services.analytics_service import list_archetypes as svc_list
    archetypes = svc_list(request.app.state.bq, request.app.state.settings)
    return ArchetypesListResponse(archetypes=archetypes)


@router.get("/archetypes/{archetype_id}/coaches", response_model=ArchetypeCoachesResponse)
def get_archetype_coaches(
    request: Request,
    archetype_id: str,
    limit: int = 50,
    offset: int = 0,
) -> ArchetypeCoachesResponse:
    """Coaches belonging to an archetype."""
    from nhl_coaching_api.services.analytics_service import get_archetype_coaches as svc_coaches
    coaches_list, total = svc_coaches(
        request.app.state.bq,
        request.app.state.settings,
        archetype_id=archetype_id,
        limit=limit,
        offset=offset,
    )
    return ArchetypeCoachesResponse(archetype_id=archetype_id, coaches=coaches_list, total=total)
