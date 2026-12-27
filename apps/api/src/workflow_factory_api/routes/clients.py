"""Clients routes: the catalog of `clients`."""

from fastapi import APIRouter, HTTPException

import clients as clients_pkg
from workflow_factory_api import catalog
from workflow_factory_api.contracts.catalog import CatalogDetail, CatalogSummary

router = APIRouter(prefix="/clients", tags=["clients"])


@router.get("", response_model=list[CatalogSummary])
def list_clients() -> list[CatalogSummary]:
    return catalog.list_entries(clients_pkg)


@router.get("/{name}", response_model=CatalogDetail)
def get_client(name: str) -> CatalogDetail:
    detail = catalog.get_entry(clients_pkg, name)
    if detail is None:
        raise HTTPException(404, f"Unknown client: {name}")
    return detail
