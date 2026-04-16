from fastapi import APIRouter, Depends, Query
from typing import Optional

from src.api.dependencies import get_greeting_service, get_export_service
from src.services.greeting_service import GreetingService

router = APIRouter(prefix="/api/greetings", tags=["greetings"])


@router.post("")
def create_greeting(
    greeting_data: dict,
    service: GreetingService = Depends(get_greeting_service),
):
    result = service.create_greeting(greeting_data)
    return {"code": 0, "message": "success", "data": result}


@router.get("")
def list_greetings(
    job_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: GreetingService = Depends(get_greeting_service),
):
    result = service.get_greetings(job_id=job_id, page=page, page_size=page_size)
    return {"code": 0, "message": "success", "data": result}


@router.get("/stats")
def get_greeting_stats(service: GreetingService = Depends(get_greeting_service)):
    return {"code": 0, "message": "success", "data": service.get_greeting_stats()}


@router.get("/export")
def export_greetings(
    service: GreetingService = Depends(get_greeting_service),
    export_svc: dict = Depends(get_export_service),
):
    result = service.get_greetings(page=1, page_size=10000)
    return export_svc["export_greetings"](result["items"])
