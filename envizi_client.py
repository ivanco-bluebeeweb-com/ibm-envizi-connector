"""Thin HTTP client for IBM Envizi (Environmental Intelligence Suite).

Two-step auth: a long-lived PAT + Client ID are exchanged for a
short-lived JWT bearer token, cached alongside its expiry and refreshed
transparently. Same "fail()-dict + ClientFail exception" shape as every
other connector this session's *_client.py.
"""
from __future__ import annotations

import time
from typing import Any

import httpx

API_BASE = "https://api.ibm.com/apiconnect/envizi"
AUTH_URL = f"{API_BASE}/auth/token"

ENVIZI_NOT_CONNECTED = "ENVIZI_NOT_CONNECTED"
ENVIZI_UNAUTHORIZED = "ENVIZI_UNAUTHORIZED"
ENVIZI_FORBIDDEN = "ENVIZI_FORBIDDEN"
ENVIZI_NOT_FOUND = "ENVIZI_NOT_FOUND"
ENVIZI_RATE_LIMITED = "ENVIZI_RATE_LIMITED"
ENVIZI_BACKEND_ERROR = "ENVIZI_BACKEND_ERROR"
ENVIZI_VALIDATION_FAILED = "ENVIZI_VALIDATION_FAILED"

_MESSAGES = {
    ENVIZI_NOT_CONNECTED: "No IBM Envizi connection found. Connect IBM Envizi first.",
    ENVIZI_UNAUTHORIZED: "IBM Envizi rejected the PAT/Client ID as invalid.",
    ENVIZI_FORBIDDEN: "IBM Envizi rejected this request -- the connected tenant lacks permission for this resource.",
    ENVIZI_NOT_FOUND: "That IBM Envizi record was not found.",
    ENVIZI_RATE_LIMITED: "IBM Envizi rate-limited this request. Try again shortly.",
    ENVIZI_BACKEND_ERROR: "IBM Envizi's API returned an error.",
    ENVIZI_VALIDATION_FAILED: "IBM Envizi rejected the request as invalid.",
}


class ClientFail(Exception):
    def __init__(self, payload: dict):
        self.payload = payload
        super().__init__(payload.get("message", "IBM Envizi request failed"))


def fail(code: str, detail: str = "") -> dict:
    msg = _MESSAGES.get(code, "IBM Envizi request failed.")
    if detail:
        msg = f"{msg} ({detail})"
    return {"ok": False, "code": code, "message": msg}


async def _exchange_jwt(pat_token: str, client_id: str, org_id: str = "") -> dict:
    """Exchange PAT + Client ID for a short-lived JWT bearer token."""
    payload = {"patToken": pat_token, "clientId": client_id}
    if org_id:
        payload["orgId"] = org_id
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            resp = await client.post(AUTH_URL, json=payload)
        except httpx.RequestError as e:
            return fail(ENVIZI_BACKEND_ERROR, str(e))
    if resp.status_code == 401:
        return fail(ENVIZI_UNAUTHORIZED)
    if resp.status_code >= 500:
        return fail(ENVIZI_BACKEND_ERROR, f"status {resp.status_code}")
    if resp.status_code >= 400:
        return fail(ENVIZI_VALIDATION_FAILED, f"status {resp.status_code}")
    try:
        data = resp.json()
    except ValueError:
        return fail(ENVIZI_BACKEND_ERROR, "non-JSON response")
    jwt = data.get("access_token") or data.get("token") or data.get("jwt")
    if not jwt:
        return fail(ENVIZI_BACKEND_ERROR, "no token in response")
    expires_in = data.get("expires_in", 3600)
    return {"ok": True, "jwt": jwt, "expires_at": time.time() + float(expires_in) - 60}


async def verify_key(pat_token: str, client_id: str, org_id: str = "") -> dict:
    """Verify a PAT/Client ID pair works by exchanging it for a JWT."""
    if not pat_token or not client_id:
        return fail(ENVIZI_VALIDATION_FAILED, "pat_token and client_id are required")
    return await _exchange_jwt(pat_token, client_id, org_id)


async def _get_jwt(ctx, conn: dict) -> dict:
    """Return a valid JWT for this connection, refreshing if expired."""
    jwt = conn.get("jwt")
    expires_at = conn.get("jwt_expires_at", 0)
    if jwt and time.time() < expires_at:
        return {"ok": True, "jwt": jwt}
    result = await _exchange_jwt(conn.get("pat_token", ""), conn.get("client_id", ""), conn.get("org_id", ""))
    if not result.get("ok"):
        return result
    conn["jwt"] = result["jwt"]
    conn["jwt_expires_at"] = result["expires_at"]
    # persist the refreshed token back into storage via the caller-supplied save hook, if present
    save_hook = conn.get("__save_hook__")
    if callable(save_hook):
        await save_hook()
    return {"ok": True, "jwt": result["jwt"]}


def _check_status(resp: httpx.Response, action: str) -> Any:
    if resp.status_code == 401:
        raise ClientFail(fail(ENVIZI_UNAUTHORIZED))
    if resp.status_code == 403:
        raise ClientFail(fail(ENVIZI_FORBIDDEN))
    if resp.status_code == 404:
        raise ClientFail(fail(ENVIZI_NOT_FOUND))
    if resp.status_code == 429:
        raise ClientFail(fail(ENVIZI_RATE_LIMITED))
    if resp.status_code >= 500:
        raise ClientFail(fail(ENVIZI_BACKEND_ERROR, f"{action}: status {resp.status_code}"))
    if resp.status_code >= 400:
        raise ClientFail(fail(ENVIZI_VALIDATION_FAILED, f"{action}: status {resp.status_code} -- {resp.text[:200]}"))
    if not resp.content:
        return {}
    try:
        return resp.json()
    except ValueError:
        return {}


async def request(ctx, conn: dict, method: str, path: str, *, params: dict | None = None,
                   json_body: dict | None = None, action: str = "request") -> Any:
    jwt_result = await _get_jwt(ctx, conn)
    if not jwt_result.get("ok"):
        raise ClientFail(jwt_result)
    headers = {"Authorization": f"Bearer {jwt_result['jwt']}", "Accept": "application/json"}
    url = f"{API_BASE}{path}"
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            resp = await client.request(method, url, headers=headers, params=params, json=json_body)
        except httpx.RequestError as e:
            raise ClientFail(fail(ENVIZI_BACKEND_ERROR, f"{action}: {e}"))
    return _check_status(resp, action)
