"""Extension declaration, secrets, lifecycle hooks.

WHY BYOK, same reasoning as every other connector here -- the user's own
GHG emissions/carbon accounting data is already tracked inside THEIR OWN
IBM Envizi (Environmental Intelligence Suite) tenant.

WHY PAT + CLIENT ID -> JWT EXCHANGE (confirmed against developer.ibm.com/
apis/catalog/envintelsuite--ibm-environmental-intelligence-suite and
github.com/IBM/ibm-envizi-emissions-api-nodejs-sdk, 2026-08-29): Envizi
issues a long-lived Personal Access Token (PAT) plus a Client ID from
tenant administration; this connector exchanges them for a short-lived
JWT bearer token, refreshed transparently on expiry.

WHY WRITES ARE INCLUDED IN V1 (same reasoning as Watershed Connector):
submitting new GHG emission activity records (stationary combustion,
transportation, freight) is Envizi's own primary documented API use
case, not an admin edge-case -- so it belongs in v1 per PREPARATION.md.
"""
from __future__ import annotations

from imperal_sdk import ChatExtension, Extension

ext = Extension(
    "ibm-envizi-connector",
    version="0.1.0",
    display_name="IBM Envizi",
    icon="icon.svg",
    capabilities=["envizi:read", "envizi:write"],
    description=(
        "Connect your own IBM Envizi (Environmental Intelligence Suite) tenant (bring your own Personal "
        "Access Token and Client ID from tenant administration) to read GHG emission records by scope and "
        "category, datasets, and tenant/organization info, plus submit new emission activity records "
        "(stationary combustion, transportation & distribution, freight), and a value-add emissions overview "
        "report."
    ),
)

chat = ChatExtension(ext)


@ext.health_check
async def health_check(ctx) -> dict:
    """Report whether an IBM Envizi PAT/Client-ID connection is configured."""
    raw = await ctx.secrets.get("envizi_connections")
    return {
        "healthy": bool(raw),
        "detail": (
            "IBM Envizi connection configured."
            if raw
            else "Not connected yet — run connect_envizi."
        ),
    }

# Declared secrets (SDK 6.21.0 manifest parity)
ext.secret(
    name='envizi_connections',
    description="JSON array of connected Envizi accounts/credentials. Managed by the app's connect/disconnect tools.",
    required=False,
    write_mode='both',
    max_bytes=16384,
    scope='user',
)
