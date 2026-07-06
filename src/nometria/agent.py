"""Agent toolkit — expose the Nometria SDK as framework-agnostic tools.

This module turns the :class:`~nometria.client.NometriaClient` methods into a
single declarative list of tool specs (name, description, parameters) plus a
helper that binds them to a live client. LangChain, CrewAI, AutoGen and any
other framework can build their own wrappers from one source of truth, so the
tool surface never drifts from the SDK.

Zero dependencies — works without any agent framework installed::

    from nometria import NometriaClient
    from nometria.agent import build_tools

    client = NometriaClient()
    tools = build_tools(client)          # {name: callable}
    tools["deploy"](app_id="my-app")
"""
from __future__ import annotations

from typing import Any, Callable

from .client import NometriaClient


class ToolSpec:
    """A declarative description of one agent-callable SDK action."""

    __slots__ = ("name", "method", "description", "parameters", "write")

    def __init__(
        self,
        name: str,
        method: str,
        description: str,
        parameters: dict[str, str],
        write: bool = False,
    ):
        self.name = name
        self.method = method
        self.description = description
        self.parameters = parameters
        #: True for actions that mutate or destroy infrastructure.
        self.write = write

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": dict(self.parameters),
            "write": self.write,
        }


# One canonical registry. Keep ordered roughly by lifecycle.
TOOLSPECS: list[ToolSpec] = [
    ToolSpec("list_apps", "list_apps", "List all your deployed Nometria apps.", {}),
    ToolSpec("app_status", "status", "Get the live deployment status of an app.", {"app_id": "str"}),
    ToolSpec("deploy", "deploy", "Resync (redeploy) a running app.", {"app_id": "str"}, write=True),
    ToolSpec(
        "deploy_and_wait",
        "deploy_and_wait",
        "Resync an app and block until it is running. Best for CI gates.",
        {"app_id": "str"},
        write=True,
    ),
    ToolSpec("deploy_new", "deploy_new", "Deploy a new production instance from a migration.", {"migration_id": "str"}, write=True),
    ToolSpec("preview", "preview", "Create a free ~2h staging preview of a migration.", {"migration_id": "str"}, write=True),
    ToolSpec("list_deployments", "list_deployments", "List deployment history for an app.", {"app_id": "str"}),
    ToolSpec("rollback", "rollback", "Roll an app back to a prior deployment.", {"deployment_id": "str", "app_id": "str"}, write=True),
    ToolSpec("start", "start", "Start a stopped instance.", {"app_id": "str"}, write=True),
    ToolSpec("stop", "stop", "Stop a running instance.", {"app_id": "str"}, write=True),
    ToolSpec("terminate", "terminate", "Permanently terminate an instance.", {"app_id": "str"}, write=True),
    ToolSpec("upgrade", "upgrade", "Upgrade instance size (2gb/4gb/8gb/16gb).", {"app_id": "str", "instance_type": "str"}, write=True),
    ToolSpec("env_set", "env_set", "Set environment variables on a scope.", {"app_id": "str", "vars": "dict"}, write=True),
    ToolSpec("env_list", "env_list", "List environment variable keys.", {"app_id": "str"}),
    ToolSpec("env_delete", "env_delete", "Delete environment variables by key.", {"app_id": "str", "keys": "list"}, write=True),
    ToolSpec("add_domain", "add_domain", "Attach a custom domain to an app.", {"app_id": "str", "domain": "str"}, write=True),
    ToolSpec("logs", "logs", "Fetch recent deployment logs.", {"app_id": "str"}),
    ToolSpec("scan", "scan", "Run the AI security scan and return the score.", {"app_id": "str"}),
    ToolSpec("github_push", "github_push", "Push changes to the connected GitHub repo.", {"app_id": "str", "migration_id": "str"}, write=True),
]


def build_tools(
    client: NometriaClient,
    *,
    include_write: bool = True,
    only: list[str] | None = None,
) -> dict[str, Callable[..., Any]]:
    """Bind the tool specs to a live client.

    Returns a ``{tool_name: callable}`` mapping. Set ``include_write=False`` to
    expose read-only tools to an untrusted agent, or pass ``only`` to whitelist
    specific tool names.
    """
    out: dict[str, Callable[..., Any]] = {}
    for spec in TOOLSPECS:
        if only is not None and spec.name not in only:
            continue
        if not include_write and spec.write:
            continue
        out[spec.name] = getattr(client, spec.method)
    return out


def tool_manifest(*, include_write: bool = True) -> list[dict[str, Any]]:
    """Return the tool specs as plain dicts (for JSON / function-calling schemas)."""
    return [s.to_dict() for s in TOOLSPECS if include_write or not s.write]


__all__ = ["ToolSpec", "TOOLSPECS", "build_tools", "tool_manifest"]
