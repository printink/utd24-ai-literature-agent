from fastapi import APIRouter

from app.api.routes.ai import router as ai_router
from app.api.routes.articles import router as articles_router
from app.api.routes.daily_picks import router as daily_picks_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.health import router as health_router
from app.api.routes.init import router as init_router
from app.api.routes.journals import router as journals_router
from app.api.routes.settings import router as settings_router
from app.api.routes.update import router as update_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(dashboard_router, tags=["dashboard"])
api_router.include_router(daily_picks_router, tags=["daily-picks"])
api_router.include_router(journals_router, tags=["journals"])
api_router.include_router(articles_router, tags=["articles"])
api_router.include_router(ai_router, tags=["ai"])
api_router.include_router(settings_router, tags=["settings"])
api_router.include_router(init_router, tags=["init"])
api_router.include_router(update_router, tags=["update"])
