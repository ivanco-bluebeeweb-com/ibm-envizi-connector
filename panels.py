"""Panel UI -- connections list/connect form + the one required "App
settings" entry point, same shape as every other connector this
session's panels.py.

SIDEBAR CONTENT -- NO CARDS ANYWHERE, per ~/UI_INTERFACE_STANDARD.md's
"left sidebar, no decorated cards" rule. Disconnect lives only in the
"App settings" screen (panels_settings.py). The one secondary "App
settings" button is always the LAST element at the bottom of the sidebar.

PER ~/UI_INTERFACE_STANDARD.md (2026-08-21 addendum): every Input carries
its own visible label (a ui.Text wrapping the ui.Input in a Stack -- ui.Input
itself does not accept label=), the placeholder text is always contextually
specific. The "How do I set this up?" instructions live ONLY in the help
overlay below -- never duplicated as static sidebar text.

KNOWN UI COMPONENT PITFALLS (learned building Ramp/Brex/Vantage/CloudZero/
CloudHealth/Watershed Connectors, 2026-08-29): ui.Stack does NOT accept
(only ui.Button does). ui.Input does NOT accept secret=True
-- use ui.Password(param_name=..., placeholder=...) instead. ui.Form does
NOT accept on_submit= -- use action="tool_name" (a plain string) instead.
"""
from __future__ import annotations

from imperal_sdk import ui

from app import ext
import handlers_connection as h


def _settings_button() -> ui.UINode:
    return ui.Button(
        "App settings", variant="secondary", size="sm", icon="settings", on_click=ui.Call("__panel__envizi_settings"),
    )


def _connection_row(c: dict) -> ui.UINode:
    label = c.get("label") or "IBM Envizi connection"
    return ui.Stack(direction="v", gap=1, children=[
        ui.Text(label, variant="body"),
        ui.Text("Connected", variant="caption"),
    ])


def _connections_section(connections: list[dict]) -> ui.UINode:
    if not connections:
        return ui.Text("No IBM Envizi tenants connected yet.", variant="caption")
    children: list[ui.UINode] = []
    for i, c in enumerate(connections):
        if i > 0:
            children.append(ui.Divider())
        children.append(_connection_row(c))
    return ui.Stack(direction="v", gap=2, children=children)


def _connect_section() -> ui.UINode:
    return ui.Stack(direction="v", gap=2, children=[
        ui.Text("Connect IBM Envizi", variant="heading"),
        ui.Button("Sign in with IBM Envizi (SSO)", variant="primary", size="sm", icon="login"),
        ui.Divider(),
        ui.Text("Or connect via API Client Credentials / PAT", variant="caption"),
        ui.Form(
            action="connect_envizi",
            submit_label="Connect IBM Envizi",
            children=[
                ui.Stack(direction="v", gap=1, children=[
                    ui.Text("Label (optional)", variant="label"),
                    ui.Input(param_name="label", placeholder="e.g. Acme Inc Envizi"),
                ]),
                ui.Stack(direction="v", gap=1, children=[
                    ui.Text("Personal Access Token", variant="label"),
                    ui.Password(param_name="pat_token", placeholder="PAT from tenant administration"),
                ]),
                ui.Stack(direction="v", gap=1, children=[
                    ui.Text("Client ID", variant="label"),
                    ui.Input(param_name="client_id", placeholder="Client ID from tenant administration"),
                ]),
                ui.Stack(direction="v", gap=1, children=[
                    ui.Text("Organization ID (optional)", variant="label"),
                    ui.Input(param_name="org_id", placeholder="Only needed if your tenant requires one"),
                ]),
            ],
        ),
        ui.Button(
            "How do I set this up?", variant="ghost", size="sm", on_click=ui.Call("__panel__envizi_connect_help"),
        ),
    ])


@ext.panel("envizi_connect", slot="left", title="IBM Envizi")
async def envizi_connect(ctx, **kwargs) -> object:
    connections = await h._load_connections(ctx)
    return ui.Stack(direction="v", gap=3, children=[
        _connections_section(connections),
        ui.Divider(),
        _connect_section(),
        _settings_button(),
    ])


@ext.panel("envizi_connect_help", slot="overlay", title="How do I set this up?")
async def envizi_connect_help(ctx, **kwargs) -> object:
    return ui.Stack(direction="v", gap=2, children=[
        ui.Text(
            "In your IBM Envizi tenant, go to Administration > API Access and generate a Personal Access "
            "Token plus note your Client ID. Paste both here -- we exchange them for a short-lived access "
            "token and refresh it automatically, so you never need to touch this again.",
            variant="body",
        ),
    ])