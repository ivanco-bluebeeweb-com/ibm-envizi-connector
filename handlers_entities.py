"""Read layer + emission-record writes for IBM Envizi Connector.

Emission record create is included in v1 (same reasoning as Watershed
Connector) because submitting new GHG activity data is Envizi's own
primary documented API use case, not an edge-case admin operation.
"""
from __future__ import annotations

import json

from imperal_sdk import ActionResult

import envizi_client as ev
from app import chat
from handlers_connection import resolve_or_error
from schemas import (
    ListEmissionRecordsParams, EmissionRecordList,
    GetEmissionRecordParams, EmissionRecordDetail,
    ListDatasetsParams, DatasetList,
    GetOrganizationParams, OrganizationDetail,
    CreateEmissionRecordParams, WriteResult,
)


@chat.function(
    "list_emission_records",
    "List GHG emission records on the connected IBM Envizi tenant, optionally filtered by scope and/or category.",
    action_type="read", chain_callable=True, data_model=EmissionRecordList,
)
async def list_emission_records(ctx, params: ListEmissionRecordsParams) -> ActionResult:
    """List emission records."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if not conn:
        return err
    query = {"limit": params.limit}
    if params.scope:
        query["scope"] = params.scope
    if params.category:
        query["category"] = params.category
    data = await ev.request(ctx, conn, "GET", "/v1/emissions/records", params=query, action="list emission records")
    rows = data.get("records", data) if isinstance(data, dict) else data
    rows = rows if isinstance(rows, list) else []
    return ActionResult.success(EmissionRecordList(count=len(rows), records=rows), summary="Emission records listed.")


@chat.function(
    "get_emission_record",
    "Read one GHG emission record in full by its IBM Envizi record id.",
    action_type="read", chain_callable=True, data_model=EmissionRecordDetail,
)
async def get_emission_record(ctx, params: GetEmissionRecordParams) -> ActionResult:
    """Read one emission record."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if not conn:
        return err
    data = await ev.request(ctx, conn, "GET", f"/v1/emissions/records/{params.record_id}", action="get emission record")
    return ActionResult.success(EmissionRecordDetail(record=data if isinstance(data, dict) else {}), summary="Emission record retrieved.")


@chat.function(
    "list_datasets",
    "List datasets (activity data collections) configured on the connected IBM Envizi tenant.",
    action_type="read", chain_callable=True, data_model=DatasetList,
)
async def list_datasets(ctx, params: ListDatasetsParams) -> ActionResult:
    """List datasets."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if not conn:
        return err
    data = await ev.request(ctx, conn, "GET", "/v1/datasets", params={"limit": params.limit}, action="list datasets")
    rows = data.get("datasets", data) if isinstance(data, dict) else data
    rows = rows if isinstance(rows, list) else []
    return ActionResult.success(DatasetList(count=len(rows), datasets=rows), summary="Datasets listed.")


@chat.function(
    "get_organization",
    "Read the connected IBM Envizi tenant's own organization profile.",
    action_type="read", chain_callable=True, data_model=OrganizationDetail,
)
async def get_organization(ctx, params: GetOrganizationParams) -> ActionResult:
    """Read the tenant's organization profile."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if not conn:
        return err
    data = await ev.request(ctx, conn, "GET", "/v1/organization", action="get organization")
    return ActionResult.success(OrganizationDetail(organization=data if isinstance(data, dict) else {}), summary="Organization retrieved.")


@chat.function(
    "create_emission_record",
    "Submit a new GHG emission activity record (e.g. stationary combustion, transportation & distribution, "
    "freight) to IBM Envizi -- Envizi's core way to ingest new emissions activity data for calculation.",
    action_type="write", chain_callable=True, data_model=WriteResult,
    event="ibm-envizi-connector.create_emission_record", effects=["create:resource"],
)
async def create_emission_record(ctx, params: CreateEmissionRecordParams) -> ActionResult:
    """Create an emission activity record."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if not conn:
        return err
    try:
        fields = json.loads(params.fields_json) if params.fields_json else {}
    except (TypeError, ValueError):
        return ActionResult.error("fields_json must be valid JSON.", code="ENVIZI_VALIDATION_FAILED")
    body = {"category": params.category, **fields}
    data = await ev.request(ctx, conn, "POST", "/v1/emissions/records", json_body=body, action="create emission record")
    rid = data.get("id", "") if isinstance(data, dict) else ""
    return ActionResult.success(WriteResult(id=rid, status="created"), summary="Emission record created.")
