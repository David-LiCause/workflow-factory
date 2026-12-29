"""Components routes: the catalog of `components`."""

from fastapi import APIRouter, HTTPException

import components as components_pkg
from workflow_factory_api import catalog
from workflow_factory_api.contracts.catalog import CatalogDetail, CatalogSummary

router = APIRouter(prefix="/components", tags=["components"])


@router.get("", response_model=list[CatalogSummary])
def list_components() -> list[CatalogSummary]:
    return catalog.list_entries(components_pkg)


@router.get("/{name}", response_model=CatalogDetail)
def get_component(name: str) -> CatalogDetail:
    detail = catalog.get_entry(components_pkg, name)
    if detail is None:
        raise HTTPException(404, f"Unknown component: {name}")
    return detail
