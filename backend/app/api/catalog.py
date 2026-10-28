from fastapi import APIRouter

from ..dependencies import OrganizerDependency
from ..schemas import TaskFamilyCatalogResponse
from ..task_support.catalog import describe
from ..tasks import FAMILIES

router = APIRouter()


@router.get('/task-families', response_model=TaskFamilyCatalogResponse)
def list_task_families(_organizer: OrganizerDependency) -> TaskFamilyCatalogResponse:
    """Task families implemented in the platform and available to the organizer."""

    return TaskFamilyCatalogResponse(items=[describe(family) for family in FAMILIES.values()])
