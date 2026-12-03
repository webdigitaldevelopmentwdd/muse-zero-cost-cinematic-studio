"""Auth + secret handling for the bridge client.

All configuration comes from environment variables. Nothing is read from
files, nothing is hardcoded, and nothing here ever prints a secret.

    STUDIO_TUNNEL_URL           the ComfyUI tunnel URL
                                (e.g. https://xxxx.trycloudflare.com)
    STUDIO_AUTH_TOKEN           optional Bearer token for ComfyUI, if an
                                auth layer is configured (see below)
    STUDIO_ALLOW_UNAUTHENTICATED  set to exactly "1" ONLY after the tunnel
                                auth decision has been made (see README).
                                Anything else counts as "not allowed".

Security posture (Phase 1 finding): a bare trycloudflare quick-tunnel URL
is PUBLIC and UNAUTHENTICATED by default — anyone who learns the URL can
open ComfyUI, queue jobs, and burn GPU quota. ComfyUI's local API has no
auth unless configured. The bridge therefore REFUSES to run against a
tunnel with no auth token unless the user has explicitly opted in with
STUDIO_ALLOW_UNAUTHENTICATED=1 after the auth-layer decision (docs/
installation.md). This is deliberate: the default must be safe, and the
opt-in must be a conscious act, not an accident.

The tunnel URL itself is treated as a credential: it is never logged in
full (see comfy_client.mask_url), never written to a file by this project,
and never committed to the repo.
"""

from __future__ import annotations

import os


class BridgeAuthError(Exception):
    """Raised when auth configuration is missing or refuses the run."""


class AuthConfig:
    """Configuration for one bridge session, read from the environment."""

    def __init__(self) -> None:
        self.tunnel_url = os.environ.get("STUDIO_TUNNEL_URL", "").strip()
        self.auth_token = os.environ.get("STUDIO_AUTH_TOKEN", "").strip()
        self.allow_unauthenticated = os.environ.get("STUDIO_ALLOW_UNAUTHENTICATED", "") == "1"

    def require_ready(self) -> None:
        """Validate the config. Raises BridgeAuthError with a plain message."""
        if not self.tunnel_url:
            raise BridgeAuthError(
                "STUDIO_TUNNEL_URL is not set. Get the current tunnel URL from "
                "the start_server notebook output and export it in this shell "
                "(never commit it, never paste it into a file in the repo)."
            )
        if not self.tunnel_url.startswith(("http://", "https://")):
            raise BridgeAuthError(
                "STUDIO_TUNNEL_URL must start with http:// or https:// — "
                "it should be the full tunnel URL from the notebook."
            )
        if not self.auth_token and not self.allow_unauthenticated:
            raise BridgeAuthError(
                "No STUDIO_AUTH_TOKEN is set and STUDIO_ALLOW_UNAUTHENTICATED "
                "is not '1'. A bare tunnel URL is public and unauthenticated: "
                "anyone who learns it can use your ComfyUI and burn your GPU "
                "quota. Decide the auth layer first (docs/installation.md), "
                "then either set STUDIO_AUTH_TOKEN or explicitly export "
                "STUDIO_ALLOW_UNAUTHENTICATED=1 for a short-lived session."
            )

    def headers(self) -> dict[str, str]:
        """Request headers for the bridge (Authorization only when set)."""
        if self.auth_token:
            return {"Authorization": f"Bearer {self.auth_token}"}
        return {}
