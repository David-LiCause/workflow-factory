"""FastAPI app. Run from the workspace root with `make app` (data paths are relative to it)."""

from fastapi import APIRouter, FastAPI

from workflow_factory_api.routes import checks, clients, components, coverage, workflows

app = FastAPI(title="workflow-factory API")

api = APIRouter(prefix="/api")


@api.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


api.include_router(workflows.router)
api.include_router(components.router)
api.include_router(clients.router)
api.include_router(coverage.router)
api.include_router(checks.router)
app.include_router(api)
