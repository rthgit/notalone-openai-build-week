"""Minimal FastAPI entry point for the NotAlone Build Week submission."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .build_week.router import router as build_week_router


app = FastAPI(
    title="NotAlone Build Week API",
    description="Person-centered dynamic situation swarm with human approval.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=(
        r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"
        r"|^https://[a-z0-9-]+\.vercel\.app$"
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(build_week_router)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "status": "ok",
        "app": "NotAlone",
        "health": "/build-week/health",
    }
