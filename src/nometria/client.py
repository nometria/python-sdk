"""Nometria API client for Python."""
from __future__ import annotations

import json
import os
import time
from typing import Any
from urllib.request import Request, urlopen
from urllib.error import HTTPError


class NometriaError(Exception):
    """Raised when the Nometria API returns an error."""

    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


class NometriaClient:
    """Lightweight client for the Nometria deployment API.

    Usage::

        from nometria import NometriaClient

        client = NometriaClient("nometria_sk_...")
        apps = client.list_apps()
        client.deploy(app_id="my-app")
        client.rollback(deployment_id="dep_abc123")
    """

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.api_key = api_key or os.environ.get("NOMETRIA_API_KEY") or os.environ.get("NOMETRIA_TOKEN")
        if not self.api_key:
            raise NometriaError(
                "No API key provided. Pass api_key= or set NOMETRIA_API_KEY env var.\n"
                "Get a key: https://nometria.com/settings/api-keys"
            )
        self.base_url = (base_url or os.environ.get("NOMETRIA_API_URL") or "https://app.nometria.com").rstrip("/")

    def _request(self, path: str, body: dict[str, Any] | None = None) -> Any:
        url = f"{self.base_url}{path}"
        payload = json.dumps({**(body or {}), "api_key": self.api_key}).encode()
        req = Request(url, data=payload, headers={
            "Content-Type": "application/json",
            "User-Agent": "nometria-python-sdk/0.1.0",
        })
        try:
            with urlopen(req) as resp:
                raw = json.loads(resp.read())
                return raw.get("data", raw)
        except HTTPError as exc:
            try:
                err_body = json.loads(exc.read())
                data = err_body.get("data", err_body)
                msg = data.get("detail") or data.get("message") or data.get("error") or str(exc)
            except Exception:
                msg = str(exc)
            raise NometriaError(msg, status=exc.code) from exc

    # ── Apps ──────────────────────────────────────────────────────────────────

    def list_apps(self) -> list[dict]:
        """List all your deployed apps."""
        result = self._request("/listUserMigrations")
        return result.get("migrations", result) if isinstance(result, dict) else result

    def status(self, app_id: str) -> dict:
        """Check deployment status of an app."""
        return self._request("/checkAwsStatus", {"app_id": app_id})

    # ── Deploy ────────────────────────────────────────────────────────────────

    def deploy(self, app_id: str) -> dict:
        """Resync (redeploy) a running app."""
        return self._request("/resyncHosting", {"app_id": app_id})

    def deploy_new(self, migration_id: str) -> dict:
        """Deploy a new production instance."""
        return self._request("/deployToAws", {"migration_id": migration_id})

    def deploy_and_wait(
        self,
        app_id: str,
        timeout: float = 300.0,
        interval: float = 5.0,
    ) -> dict:
        """Resync an app, then poll status until it leaves the deploying state.

        Returns the final status dict (state == "running" on success). Raises
        ``NometriaError`` if the deploy ends in a failed state or the timeout is
        reached. Handy for CI gates and agents that must block on a live app.
        """
        self.deploy(app_id=app_id)
        deadline = time.time() + timeout
        last: dict = {}
        while time.time() < deadline:
            last = self.status(app_id=app_id)
            state = str(last.get("state", "")).lower()
            if state in ("running", "live", "ready"):
                return last
            if state in ("failed", "error", "stopped"):
                raise NometriaError(f"Deploy ended in state '{state}'", status=0)
            time.sleep(interval)
        raise NometriaError(
            f"Timed out after {timeout:.0f}s waiting for '{app_id}' (last state: {last.get('state')})"
        )

    def preview(self, migration_id: str) -> dict:
        """Create a staging preview (free, ~2 hours)."""
        return self._request("/deployStagingPreview", {"migration_id": migration_id, "production": False})

    # ── Rollback ──────────────────────────────────────────────────────────────

    def list_deployments(self, app_id: str) -> list[dict]:
        """List deployment history for an app."""
        result = self._request("/v1/deployments", {"app_id": app_id})
        return result.get("deployments", result) if isinstance(result, dict) else result

    def rollback(self, deployment_id: str, app_id: str | None = None) -> dict:
        """Roll back to a specific deployment."""
        body = {"app_id": app_id} if app_id else {}
        return self._request(f"/v1/deployments/{deployment_id}/rollback", body)

    # ── Instance management ───────────────────────────────────────────────────

    def start(self, app_id: str) -> dict:
        """Start a stopped instance."""
        return self._request("/updateInstanceState", {"app_id": app_id, "instance_state": "start"})

    def stop(self, app_id: str) -> dict:
        """Stop a running instance."""
        return self._request("/updateInstanceState", {"app_id": app_id, "instance_state": "stop"})

    def terminate(self, app_id: str) -> dict:
        """Permanently terminate an instance."""
        return self._request("/updateInstanceState", {"app_id": app_id, "instance_state": "terminate"})

    def upgrade(self, app_id: str, instance_type: str) -> dict:
        """Upgrade instance size (2gb/4gb/8gb/16gb)."""
        return self._request("/upgradeInstance", {"app_id": app_id, "instance_type": instance_type})

    # ── Environment variables ─────────────────────────────────────────────────

    def env_set(self, app_id: str, vars: dict[str, str], scope: str = "production") -> dict:
        """Set environment variables."""
        return self._request("/cli/env", {"app_id": app_id, "action": "set", "vars": vars, "scope": scope})

    def env_list(self, app_id: str, scope: str = "production") -> list[str]:
        """List environment variable keys."""
        result = self._request("/cli/env", {"app_id": app_id, "action": "list", "scope": scope})
        return result.get("keys", result.get("vars", []))

    def env_delete(self, app_id: str, keys: list[str], scope: str = "production") -> dict:
        """Delete environment variables."""
        return self._request("/cli/env", {"app_id": app_id, "action": "delete", "vars": keys, "scope": scope})

    # ── Domains ───────────────────────────────────────────────────────────────

    def add_domain(self, app_id: str, domain: str) -> dict:
        """Add a custom domain."""
        return self._request("/addCustomDomain", {"app_id": app_id, "custom_domain": domain})

    # ── Logs ──────────────────────────────────────────────────────────────────

    def logs(self, app_id: str) -> list[str]:
        """Get deployment logs."""
        result = self._request("/cli/logs", {"app_id": app_id})
        return result.get("lines", [])

    # ── Security ──────────────────────────────────────────────────────────────

    def scan(self, app_id: str, migration_id: str | None = None) -> dict:
        """Run AI security scan."""
        body: dict[str, Any] = {"app_id": app_id}
        if migration_id:
            body["migration_id"] = migration_id
        return self._request("/runAiScan", body)

    # ── GitHub ────────────────────────────────────────────────────────────────

    def github_push(self, app_id: str, migration_id: str, message: str = "Update via Python SDK") -> dict:
        """Push changes to connected GitHub repo."""
        return self._request("/pushGithubChanges", {
            "app_id": app_id,
            "migration_id": migration_id,
            "commit_message": message,
        })
