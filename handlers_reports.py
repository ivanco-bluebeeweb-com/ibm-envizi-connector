"""Value-add report for IBM Envizi Connector -- emissions overview by
category, same "aggregate raw records into one glance" shape as every
other connector's handlers_reports.py this session.
"""
from __future__ import annotations

from imperal_sdk import ActionResult

import envizi_client as ev
from app import chat
from handlers_connection import resolve_or_error
from schemas import GetEmissionsOverviewParams, EmissionsOverviewReport


@chat.function(
    "get_emissions_overview_report",
    "Value-add report: one-glance emissions overview across the connected IBM Envizi tenant's GHG emission "
    "records -- total tCO2e and a breakdown by category, optionally filtered by scope.",
    action_type="read", chain_callable=True, data_model=EmissionsOverviewReport,
)
async def get_emissions_overview_report(ctx, params: GetEmissionsOverviewParams) -> ActionResult:
    """Scan emission records and aggregate tCO2e by category."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if not conn:
        return err
    query = {"limit": 100}
    if params.scope:
        query["scope"] = params.scope
    data = await ev.request(ctx, conn, "GET", "/v1/emissions/records", params=query, action="get emission records for emissions overview")
    rows = data.get("records", data) if isinstance(data, dict) else data
    rows = rows if isinstance(rows, list) else []
    total = 0.0
    by_category: dict[str, float] = {}
    for r in rows:
        if not isinstance(r, dict):
            continue
        try:
            tco2e = float(r.get("tco2e", r.get("totalTco2e", 0)) or 0)
        except (TypeError, ValueError):
            tco2e = 0.0
        total += tco2e
        category = r.get("category") or "Unspecified"
        by_category[category] = by_category.get(category, 0.0) + tco2e
    return ActionResult.success(EmissionsOverviewReport(
        record_count=len(rows),
        total_tco2e=round(total, 3),
        by_category={k: round(v, 3) for k, v in by_category.items()},
    ), summary="Emissions overview report retrieved.")
