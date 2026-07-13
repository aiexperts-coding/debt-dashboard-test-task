from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.dashboard.api import router as dashboard_router


app = FastAPI(title="Дебиторская задолженность")
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)
app.include_router(dashboard_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
