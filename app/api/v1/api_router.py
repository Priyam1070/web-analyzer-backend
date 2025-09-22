from fastapi import APIRouter
from app.api.v1.modules.auth.routes import router as auth_router
from app.api.v1.modules.dashboard.routes import router as dashboard_router
from app.api.v1.modules.websiteAnalyzer.routes import router as website_analyzer_router

api_router = APIRouter()

# Include all module routers
api_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
api_router.include_router(dashboard_router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(website_analyzer_router, prefix="/website-analyzer", tags=["Website Analyzer"]) 