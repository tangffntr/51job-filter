from fastapi import APIRouter, Depends

from src.api.dependencies import get_dashboard_service
from src.services.dashboard_service import DashboardService

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats")
def get_dashboard_stats(service: DashboardService = Depends(get_dashboard_service)):
    return {"code": 0, "message": "success", "data": service.get_dashboard_stats()}
