from fastapi import APIRouter

from app.routes.health import router as health_router
from app.routes.stats import router as stats_router
from app.routes.tasks import router as tasks_router
from app.routes.users import router as users_router


router = APIRouter()
router.include_router(health_router)
router.include_router(users_router)
router.include_router(tasks_router)
router.include_router(stats_router)
