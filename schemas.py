"""Pydantic params/result models for IBM Envizi Connector.

All params models are module-scope (V17 federal invariant, same rule as
every other connector this session's schemas.py).
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class NoParams(BaseModel):
    """Explicit empty params model -- V17 disallows untyped handlers."""
    pass


class ConnectionScoped(BaseModel):
    connection_id: str = Field(
        "",
        description="Which connected IBM Envizi tenant to use (see list_connections). Omit if only one is connected.",
    )


# ──────────────────────────────────────────────────────────────────────────
# Connection -- PAT + Client ID, exchanged for a short-lived JWT
# ──────────────────────────────────────────────────────────────────────────


class ConnectEnviziParams(BaseModel):
    pat_token: str = Field("", description="Your IBM Envizi Personal Access Token (from tenant administration).")
    client_id: str = Field("", description="Your IBM Envizi Client ID (from tenant administration).")
    org_id: str = Field("", description="Optional Organization ID, if your tenant requires one alongside the PAT.")
    label: str = Field("", description="Optional friendly label for this connection, e.g. 'Acme Inc Envizi'.")


class ProviderConnection(BaseModel):
    id: str = ""
    label: str = ""


class ProviderConnectionList(BaseModel):
    connections: list[ProviderConnection] = Field(default_factory=list)


class DisconnectEnviziParams(BaseModel):
    connection_id: str = Field(description="Which connection to disconnect (see list_connections).")


class DeleteResult(BaseModel):
    deleted: bool = False
    id: str = ""


# ──────────────────────────────────────────────────────────────────────────
# Reads
# ──────────────────────────────────────────────────────────────────────────


class ListEmissionRecordsParams(ConnectionScoped):
    scope: str = Field("", description="Optional GHG Protocol scope filter: 'scope1', 'scope2', or 'scope3'.")
    category: str = Field("", description="Optional category filter, e.g. 'stationary_combustion', 'transportation_distribution', 'freight'.")
    limit: int = Field(50, ge=1, le=200, description="Maximum records to return.")


class EmissionRecordList(BaseModel):
    count: int = 0
    records: list[dict] = Field(default_factory=list)


class GetEmissionRecordParams(ConnectionScoped):
    record_id: str = Field(description="The IBM Envizi emission record id.")


class EmissionRecordDetail(BaseModel):
    record: dict = Field(default_factory=dict)


class ListDatasetsParams(ConnectionScoped):
    limit: int = Field(50, ge=1, le=200, description="Maximum datasets to return.")


class DatasetList(BaseModel):
    count: int = 0
    datasets: list[dict] = Field(default_factory=list)


class GetOrganizationParams(ConnectionScoped):
    pass


class OrganizationDetail(BaseModel):
    organization: dict = Field(default_factory=dict)


# ──────────────────────────────────────────────────────────────────────────
# Writes
# ──────────────────────────────────────────────────────────────────────────


class CreateEmissionRecordParams(ConnectionScoped):
    category: str = Field(description="Emission category, e.g. 'stationary_combustion', 'transportation_distribution', 'freight'.")
    fields_json: str = Field(description="JSON object of Envizi emission activity fields for this category (e.g. fuel type, quantity, unit, date).")


class WriteResult(BaseModel):
    id: str = ""
    status: str = ""


# ──────────────────────────────────────────────────────────────────────────
# Value-add report
# ──────────────────────────────────────────────────────────────────────────


class GetEmissionsOverviewParams(ConnectionScoped):
    scope: str = Field("", description="Optional GHG Protocol scope filter: 'scope1', 'scope2', or 'scope3'.")


class EmissionsOverviewReport(BaseModel):
    record_count: int = 0
    total_tco2e: float = 0.0
    by_category: dict[str, float] = Field(default_factory=dict)
