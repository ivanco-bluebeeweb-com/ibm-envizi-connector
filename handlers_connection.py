"""Connection management for IBM Envizi Connector: connect/disconnect/list.

PAT + Client ID are verified synchronously by exchanging them for a JWT
at connect time. The JWT itself is cached (with its expiry) alongside
the connection and transparently refreshed by envizi_client._get_jwt.
"""
from __future__ import annotations

import json
import uuid

from imperal_sdk import ActionResult

import envizi_client as ev
from app import chat
from schemas import (
    NoParams,
    ConnectEnviziParams,
    ProviderConnection, ProviderConnectionList,
    DisconnectEnviziParams, DeleteResult,
)

_SECRET_NAME = "envizi_connections"


async def _load_connections(ctx) -> list[dict]:
    raw = await ctx.secrets.get(_SECRET_NAME)
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return []
    return data if isinstance(data, list) else []


async def _save_connections(ctx, connections: list[dict]) -> None:
    await ctx.secrets.set(_SECRET_NAME, json.dumps(connections))


async def resolve_connection(ctx, connection_id: str = "") -> dict | None:
    connections = await _load_connections(ctx)
    if not connections:
        return None
    if connection_id:
        for c in connections:
            if c.get("id") == connection_id:
                return c
        return None
    return connections[0]


async def resolve_or_error(ctx, connection_id: str = ""):
    conn = await resolve_connection(ctx, connection_id)
    if not conn:
        return None, ActionResult.error(
            "No IBM Envizi connection found. Connect IBM Envizi first.",
            code="ENVIZI_NOT_CONNECTED",
        )
    return conn, None


async def _persist_jwt(ctx, connection_id: str, jwt: str, expires_at: float) -> None:
    """Update the cached JWT + expiry on a connection in place."""
    connections = await _load_connections(ctx)
    for c in connections:
        if c.get("id") == connection_id:
            c["jwt"] = jwt
            c["jwt_expires_at"] = expires_at
            break
    await _save_connections(ctx, connections)


@chat.function(
    "connect_envizi",
    "Connect your own IBM Envizi (Environmental Intelligence Suite) tenant by saving your Personal Access "
    "Token and Client ID (from tenant administration), after checking they actually work.",
    action_type="write", chain_callable=True, data_model=ProviderConnection,
    event="ibm-envizi-connector.connect_envizi", effects=["create:connection"],
)
async def connect_envizi(ctx, params: ConnectEnviziParams) -> ActionResult:
    """Verify and save an IBM Envizi PAT + Client ID."""
    check = await ev.verify_key(params.pat_token, params.client_id, params.org_id)
    if not check.get("ok"):
        return ActionResult.error(
            check.get("message", "Could not verify the IBM Envizi credentials."),
            code=check.get("code", "ENVIZI_UNAUTHORIZED"),
        )
    connections = await _load_connections(ctx)
    conn_id = str(uuid.uuid4())
    connections.append({
        "id": conn_id,
        "label": params.label,
        "pat_token": params.pat_token,
        "client_id": params.client_id,
        "org_id": params.org_id,
        "jwt": check.get("jwt", ""),
        "jwt_expires_at": check.get("jwt_expires_at", 0),
    })
    await _save_connections(ctx, connections)
    return ActionResult.success(ProviderConnection(id=conn_id, label=params.label or "IBM Envizi connection"), summary="Envizi connected.")


@chat.function(
    "list_connections",
    "List the connected IBM Envizi tenants.",
    action_type="read", chain_callable=True, data_model=ProviderConnectionList,
)
async def list_connections(ctx, params: NoParams) -> ActionResult:
    """List saved IBM Envizi connections."""
    connections = await _load_connections(ctx)
    rows = [ProviderConnection(id=c.get("id", ""), label=c.get("label") or "IBM Envizi connection") for c in connections]
    return ActionResult.success(ProviderConnectionList(connections=rows), summary="Connections listed.")


@chat.function(
    "disconnect_envizi",
    "Disconnect an IBM Envizi tenant: deletes the saved PAT/Client ID. Nothing in IBM Envizi itself is changed.",
    action_type="write", chain_callable=True, data_model=DeleteResult,
    event="ibm-envizi-connector.disconnect_envizi", effects=["delete:connection"],
)
async def disconnect_envizi(ctx, params: DisconnectEnviziParams) -> ActionResult:
    """Delete a saved IBM Envizi connection."""
    connections = await _load_connections(ctx)
    remaining = [c for c in connections if c.get("id") != params.connection_id]
    if len(remaining) == len(connections):
        return ActionResult.error("That connection id was not found.", code="ENVIZI_NOT_FOUND")
    await _save_connections(ctx, remaining)
    return ActionResult.success(DeleteResult(deleted=True, id=params.connection_id), summary="Envizi disconnected.")
