from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    analysis,
    auth,
    brief,
    clarifications,
    collaboration_extras,
    export,
    health,
    history,
    notifications,
    portal,
    projects,
    proposal,
    requirements,
    scope,
    validation,
)
from app.core.config import get_settings
from app.core.errors import BriefReadyError


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="BRIEFREADY API",
        description="AI-powered Requirement Intelligence & Clarification Platform (Team TRINETRA)",
        version="1.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_origin_regex=settings.cors_origin_regex.strip() or None,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )

    @app.exception_handler(BriefReadyError)
    async def briefready_error_handler(_request: Request, exc: BriefReadyError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(projects.router)
    app.include_router(analysis.router)
    app.include_router(requirements.router)
    app.include_router(clarifications.router)
    app.include_router(validation.router)
    app.include_router(brief.router)
    app.include_router(scope.router)
    app.include_router(proposal.router)
    app.include_router(export.router)
    app.include_router(history.router)
    app.include_router(portal.router)
    app.include_router(collaboration_extras.router)
    app.include_router(notifications.router)

    return app


app = create_app()
