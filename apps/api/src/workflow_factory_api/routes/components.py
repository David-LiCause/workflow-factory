"""Components routes: the catalog of `components` and each component's evals."""

from fastapi import APIRouter, HTTPException

import components as components_pkg
from workflow_factory_api import catalog
from workflow_factory_api.contracts.catalog import CatalogDetail, CatalogSummary
from workflow_factory_api.contracts.components import ComponentEvals

router = APIRouter(prefix="/components", tags=["components"])

EVALS_NOT_BUILT = (
    "No evals exist yet. Needs the planned evals/ package in workflow-factory (golden cases and "
    "scored runs per component) and a place to store eval results."
)


@router.get("", response_model=list[CatalogSummary])
def list_components() -> list[CatalogSummary]:
    return catalog.list_entries(components_pkg)


@router.get("/{name}", response_model=CatalogDetail)
def get_component(name: str) -> CatalogDetail:
    detail = catalog.get_entry(components_pkg, name)
    if detail is None:
        raise HTTPException(404, f"Unknown component: {name}")
    return detail


@router.get("/{name}/evals", response_model=ComponentEvals)
def get_component_evals(name: str) -> ComponentEvals:
    if name not in catalog.entry_names(components_pkg):
        raise HTTPException(404, f"Unknown component: {name}")
    return ComponentEvals(component=name, status="not_built", message=EVALS_NOT_BUILT, results=[])
