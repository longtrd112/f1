"""
FastAPI application factory.

Read-only API: it never writes to the database. CORS is configured to allow the
Vite dev server (separate process, different port) to call it from the browser.
Routers are included per resource (seasons, races, results).
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from f1data.api.routers import qualifying, races, results, seasons, sessions, standings, stints

# Vite's default dev server origin.
# TODO: Add deployed frontend origin later.
ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def create_app() -> FastAPI:
    app = FastAPI(title="F1 Data API", version="0.1.0")

    # CORS must be added before the app starts handling requests.
    # Explicit origins (not "*") so the browser permits the cross-port calls in dev.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_methods=["GET"],  # read-only API
        allow_headers=["*"],
    )

    for router in (
            seasons.router, races.router, results.router, qualifying.router,
            sessions.router, stints.router, standings.router
    ):
        app.include_router(router)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
