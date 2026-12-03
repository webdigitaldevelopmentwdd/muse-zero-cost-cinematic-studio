"""Thin ComfyUI HTTP bridge client.

This is a BRIDGE CLIENT, not an MCP server. It talks to a ComfyUI instance's
plain HTTP API (default port 8188) over a tunnel URL, using only `requests`:

    POST /prompt   -> submit a workflow JSON, get a prompt_id
    GET  /history  -> poll until the run finishes, read output filenames
    GET  /view     -> download an output file
    GET  /system_stats, /models, /queue, /object_info -> status checks
    POST /upload/image -> upload a reference image

Why not comfy-mcp (https://github.com/Comfy-Org/comfy-mcp)?
See mcp-bridge/README.md. Short version: comfy-mcp is a stdio, local-first
server whose remote mode REJECTS https URLs (a trycloudflare tunnel URL is
https), and its lifecycle tools (launch/stop/install) cannot act on a remote
box anyway. A thin HTTP client is the simplest thing that actually works
through a tunnel. If a local TLS-terminating proxy is ever added in front of
the tunnel, comfy-mcp can be layered on later — it is not needed to generate.

Rules enforced here:
- Input validation on every public method (prompts, seeds, dimensions,
  frame counts, file paths). Bad input raises ValidationError, never a
  half-built request.
- No arbitrary shell execution anywhere in this module.
- No paid service calls anywhere in this module.
- Config (tunnel URL, auth token) comes from the caller / environment only
  (see auth.py). Nothing is hardcoded here.
- Every submission gets a job_id (UUID) that is logged alongside the
  ComfyUI prompt_id, so a run can be traced end to end.
- Timeouts everywhere; polling reports progress; clear errors on failure.
- The tunnel URL is never written to a file by this module, and log lines
  use mask_url() so only a masked host is shown.

Status: UNTESTED against a live ComfyUI. The Phase 8 gate is the first
real test.
"""

from __future__ import annotations

import json
import re
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Optional

import requests

# ---------------------------------------------------------------------------
# Constants (from the Phase 1 research report)
# ---------------------------------------------------------------------------

EXPECTED_MODELS = {
    "diffusion": "wan2.2_ti2v_5B_fp16.safetensors",
    "text_encoder": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
    "vae": "wan2.2_vae.safetensors",
}

# Default negative prompt: English translation of the official ComfyUI
# Wan 2.2 5B example workflow's Chinese negative prompt.
DEFAULT_NEGATIVE_PROMPT = (
    "vibrant tones, overexposure, static, blurry details, subtitles, style, "
    "artwork, painting, picture, still, overall gray, worst quality, low "
    "quality, JPEG compression residue, ugly, incomplete, extra fingers, "
    "poorly drawn hands, poorly drawn face, deformed, disfigured, deformed "
    "limbs, fused fingers, motionless picture, messy background, three legs, "
    "many background people, walking backwards"
)

# Wan 2.2 5B project defaults: 1280x704, 121 frames (5 s @ 24 fps).
DEFAULT_WIDTH = 1280
DEFAULT_HEIGHT = 704
DEFAULT_LENGTH = 121
DEFAULT_STEPS = 30
DEFAULT_CFG = 5.0

# Wan latent frame counts must be 4n+1 (e.g. 41, 121, 241).
VALID_LENGTHS_NOTE = "length must be 4n+1 (41, 121, 241, ...)"

PLACEHOLDER_RE = re.compile(r"\{\{([A-Z_]+)\}\}")

# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class BridgeError(Exception):
    """Base error for the bridge client."""


class ValidationError(BridgeError):
    """Raised when caller input fails validation (before any HTTP call)."""


class ComfyUIError(BridgeError):
    """Raised when ComfyUI answers with an error or an unexpected shape."""


class TimeoutError(BridgeError):
    """Raised when a generation does not finish within the caller's timeout."""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def mask_url(url: str) -> str:
    """Mask a tunnel URL for logging: keep scheme + first 4 host chars.

    Example: https://abcd1234.trycloudflare.com -> https://abcd…trycloudflare.com
    The full URL is a credential and must never appear in logs or files.
    """
    if not url:
        return "<empty>"
    try:
        scheme, rest = url.split("://", 1)
        host = rest.split("/", 1)[0]
        return f"{scheme}://{host[:4]}…{host[-18:]}" if len(host) > 8 else f"{scheme}://{host[:4]}…"
    except ValueError:
        return "<unparsable-url>"


def validate_clip_params(
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    length: int = DEFAULT_LENGTH,
    steps: int = DEFAULT_STEPS,
    cfg: float = DEFAULT_CFG,
    seed: int = 0,
) -> None:
    """Validate generation parameters. Raises ValidationError on bad input."""
    for name, value in (("width", width), ("height", height)):
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise ValidationError(f"{name} must be a positive integer, got {value!r}")
        if value % 16 != 0:
            raise ValidationError(f"{name} must be a multiple of 16, got {value}")
    if width != DEFAULT_WIDTH or height != DEFAULT_HEIGHT:
        # Not an error — but the 5B model's optimal resolution is 1280x704,
        # and anything else is untested on a T4. The caller was warned.
        pass
    if not isinstance(length, int) or isinstance(length, bool) or length <= 0:
        raise ValidationError(f"length must be a positive integer, got {length!r}")
    if (length - 1) % 4 != 0:
        raise ValidationError(f"length {length} is invalid: {VALID_LENGTHS_NOTE}")
    if not isinstance(steps, int) or isinstance(steps, bool) or not 1 <= steps <= 100:
        raise ValidationError(f"steps must be an integer in 1..100, got {steps!r}")
    if not isinstance(cfg, (int, float)) or isinstance(cfg, bool) or not 0 < cfg <= 30:
        raise ValidationError(f"cfg must be a number in (0, 30], got {cfg!r}")
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
        raise ValidationError(f"seed must be a non-negative integer, got {seed!r}")


def validate_prompt_text(text: str, field: str = "prompt") -> str:
    """Validate a prompt string. Returns the stripped text."""
    if not isinstance(text, str):
        raise ValidationError(f"{field} must be a string, got {type(text).__name__}")
    text = text.strip()
    if not text:
        raise ValidationError(f"{field} must not be empty")
    if len(text) > 4000:
        raise ValidationError(f"{field} is {len(text)} chars; keep it under 4000")
    return text


def substitute_placeholders(obj: Any, values: dict[str, Any]) -> Any:
    """Recursively substitute {{PLACEHOLDER}} tokens in a workflow dict.

    A string value that IS exactly one placeholder is replaced by the value
    as-is (so {{SEED}} becomes an int, not the string "123"). A string that
    CONTAINS a placeholder gets a text substitution. Unknown placeholders
    raise ValidationError — a leftover placeholder must never be submitted.
    """
    if isinstance(obj, dict):
        return {k: substitute_placeholders(v, values) for k, v in obj.items()}
    if isinstance(obj, list):
        return [substitute_placeholders(v, values) for v in obj]
    if isinstance(obj, str):
        names = PLACEHOLDER_RE.findall(obj)
        for name in names:
            if name not in values:
                raise ValidationError(
                    f"workflow placeholder {{{{{name}}}}} has no value; "
                    "pass it to submit_clip() (see manifest for the value)"
                )
        if len(names) == 1 and obj.strip() == "{{" + names[0] + "}}":
            return values[names[0]]
        out = obj
        for name in names:
            out = out.replace("{{" + name + "}}", str(values[name]))
        return out
    return obj


def find_placeholders(obj: Any) -> set[str]:
    """Collect all {{PLACEHOLDER}} names in a workflow dict."""
    found: set[str] = set()
    if isinstance(obj, dict):
        for v in obj.values():
            found |= find_placeholders(v)
    elif isinstance(obj, list):
        for v in obj:
            found |= find_placeholders(v)
    elif isinstance(obj, str):
        found |= set(PLACEHOLDER_RE.findall(obj))
    return found


def validate_workflow(workflow: dict) -> list[str]:
    """Check a workflow dict for the nodes this project needs.

    Returns a list of problems (empty = OK). This is a structural check only:
    it cannot prove the graph will run — only a real /prompt call can.
    """
    problems: list[str] = []
    if not isinstance(workflow, dict) or not workflow:
        return ["workflow must be a non-empty object keyed by node id"]
    by_type: dict[str, list[str]] = {}
    for node_id, node in workflow.items():
        if not isinstance(node, dict) or "class_type" not in node:
            problems.append(f"node {node_id!r} is not a valid node object")
            continue
        by_type.setdefault(node["class_type"], []).append(str(node_id))

    def need(node_type: str, what: str) -> None:
        if node_type not in by_type:
            problems.append(f"missing node type {node_type} ({what})")

    need("UNETLoader", "diffusion model loader")
    need("CLIPLoader", "text encoder loader")
    need("VAELoader", "VAE loader")
    need("Wan22ImageToVideoLatent", "Wan 2.2 latent setup")
    need("KSampler", "sampler")
    need("VAEDecode", "latent decoder")
    if "SaveWEBM" not in by_type and "SaveAnimatedWEBP" not in by_type:
        problems.append("missing output node (SaveWEBM or SaveAnimatedWEBP)")

    # Model filenames must be the TI2V-5B set — never a 14B file.
    for node_id, node in workflow.items():
        if not isinstance(node, dict):
            continue
        inputs = node.get("inputs", {})
        if node.get("class_type") == "UNETLoader":
            model = inputs.get("model", "")
            if model != EXPECTED_MODELS["diffusion"]:
                problems.append(
                    f"UNETLoader node {node_id} loads {model!r}; expected "
                    f"{EXPECTED_MODELS['diffusion']!r} (TI2V-5B only, no 14B)"
                )
        if node.get("class_type") == "CLIPLoader":
            clip = inputs.get("clip_name", "")
            if clip != EXPECTED_MODELS["text_encoder"]:
                problems.append(
                    f"CLIPLoader node {node_id} loads {clip!r}; expected "
                    f"{EXPECTED_MODELS['text_encoder']!r}"
                )
        if node.get("class_type") == "VAELoader":
            vae = inputs.get("vae_name", "")
            if vae != EXPECTED_MODELS["vae"]:
                problems.append(
                    f"VAELoader node {node_id} loads {vae!r}; expected "
                    f"{EXPECTED_MODELS['vae']!r}"
                )
    return problems


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------


class ComfyUIClient:
    """Minimal client for a ComfyUI HTTP API reachable at `base_url`.

    `base_url` is the tunnel URL (https://<random>.trycloudflare.com) or a
    local address (http://127.0.0.1:8188). `auth_token`, when set, is sent as
    a Bearer token on every request.
    """

    def __init__(
        self,
        base_url: str,
        auth_token: Optional[str] = None,
        timeout: int = 30,
    ) -> None:
        if not isinstance(base_url, str) or not base_url.strip():
            raise ValidationError("base_url must be a non-empty string")
        base_url = base_url.strip().rstrip("/")
        if not (base_url.startswith("http://") or base_url.startswith("https://")):
            raise ValidationError(
                f"base_url must start with http:// or https://, got {base_url!r}"
            )
        if not isinstance(timeout, int) or timeout <= 0:
            raise ValidationError(f"timeout must be a positive integer, got {timeout!r}")
        self.base_url = base_url
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "muse-zero-cost-studio-bridge/0.1"})
        if auth_token:
            self.session.headers.update({"Authorization": f"Bearer {auth_token}"})

    # -- low-level ------------------------------------------------------
    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _get(self, path: str, **kwargs: Any) -> Any:
        try:
            resp = self.session.get(self._url(path), timeout=self.timeout, **kwargs)
        except requests.RequestException as exc:
            raise ComfyUIError(
                f"GET {path} failed against {mask_url(self.base_url)}: {exc}"
            ) from exc
        if resp.status_code != 200:
            raise ComfyUIError(f"GET {path} returned HTTP {resp.status_code}: {resp.text[:300]}")
        try:
            return resp.json()
        except ValueError as exc:
            raise ComfyUIError(f"GET {path} returned non-JSON data") from exc

    def _post(self, path: str, payload: dict) -> Any:
        try:
            resp = self.session.post(self._url(path), json=payload, timeout=self.timeout)
        except requests.RequestException as exc:
            raise ComfyUIError(
                f"POST {path} failed against {mask_url(self.base_url)}: {exc}"
            ) from exc
        if resp.status_code != 200:
            raise ComfyUIError(f"POST {path} returned HTTP {resp.status_code}: {resp.text[:500]}")
        try:
            return resp.json()
        except ValueError as exc:
            raise ComfyUIError(f"POST {path} returned non-JSON data") from exc

    # -- status ---------------------------------------------------------
    def system_stats(self) -> dict:
        """Return ComfyUI system stats (devices, VRAM, Python version)."""
        return self._get("/system_stats")

    def queue_state(self) -> dict:
        """Return the current queue state (running + pending prompt ids)."""
        return self._get("/queue")

    def list_models(self, folder: Optional[str] = None) -> Any:
        """List installed models (optionally within one folder, e.g. 'diffusion_models')."""
        path = f"/models/{folder}" if folder else "/models"
        return self._get(path)

    def check_models_present(self) -> list[str]:
        """Verify the three TI2V-5B files are installed. Returns missing ones."""
        missing: list[str] = []
        folders = {
            "diffusion": "diffusion_models",
            "text_encoder": "text_encoders",
            "vae": "vae",
        }
        for key, folder in folders.items():
            try:
                listed = self.list_models(folder)
            except ComfyUIError:
                missing.append(f"{folder}/{EXPECTED_MODELS[key]} (could not list {folder})")
                continue
            names = listed if isinstance(listed, list) else []
            if EXPECTED_MODELS[key] not in names:
                missing.append(f"{folder}/{EXPECTED_MODELS[key]}")
        return missing

    # -- generation -----------------------------------------------------
    def queue_prompt(self, workflow: dict) -> str:
        """Submit a workflow (API format). Returns the ComfyUI prompt_id.

        Raises ComfyUIError if ComfyUI reports node_errors.
        """
        problems = validate_workflow(workflow)
        if problems:
            raise ValidationError("workflow failed validation: " + "; ".join(problems))
        leftover = find_placeholders(workflow)
        if leftover:
            raise ValidationError(
                "workflow still contains placeholders: " + ", ".join(sorted(leftover))
            )
        payload = {"prompt": workflow, "client_id": f"muse-studio-{uuid.uuid4().hex[:8]}"}
        result = self._post("/prompt", payload)
        if isinstance(result, dict) and result.get("node_errors"):
            raise ComfyUIError(f"ComfyUI rejected the workflow: {json.dumps(result['node_errors'])[:1000]}")
        prompt_id = result.get("prompt_id") if isinstance(result, dict) else None
        if not prompt_id:
            raise ComfyUIError(f"unexpected /prompt response: {str(result)[:300]}")
        return prompt_id

    def get_history(self, prompt_id: str) -> dict:
        """Return the history entry for one prompt_id ({} while not done)."""
        if not prompt_id or not isinstance(prompt_id, str):
            raise ValidationError("prompt_id must be a non-empty string")
        result = self._get(f"/history/{prompt_id}")
        if isinstance(result, dict):
            return result.get(prompt_id, {})
        return {}

    def wait_for_completion(
        self,
        prompt_id: str,
        timeout_seconds: int = 2700,
        poll_interval: int = 15,
        on_progress: Optional[Callable[[int, dict], None]] = None,
    ) -> dict:
        """Poll /history until the run finishes. Returns the history entry.

        `timeout_seconds` default 45 min: a 5 s clip is <9 min on a 4090-class
        GPU per Wan's docs, and a T4 is expected to be slower (15–30 min
        estimate, unverified). Raises TimeoutError on expiry — the run may
        still be queued on the server; check the queue before resubmitting.
        """
        if timeout_seconds <= 0:
            raise ValidationError("timeout_seconds must be positive")
        started = time.monotonic()
        while True:
            entry = self.get_history(prompt_id)
            if entry:
                status = entry.get("status", {})
                if status.get("completed") is True:
                    return entry
                if status.get("status_str") == "error":
                    messages = status.get("messages", [])
                    raise ComfyUIError(
                        f"generation {prompt_id} failed on the server: {str(messages)[:500]}"
                    )
            elapsed = int(time.monotonic() - started)
            if elapsed >= timeout_seconds:
                raise TimeoutError(
                    f"generation {prompt_id} did not finish within {timeout_seconds}s; "
                    "it may still be queued/running — check /queue before resubmitting"
                )
            if on_progress is not None:
                on_progress(elapsed, entry)
            time.sleep(poll_interval)

    def download_output(
        self,
        filename: str,
        dest: Path,
        subfolder: str = "",
        file_type: str = "output",
    ) -> Path:
        """Download one output file via /view. Verifies the file is non-empty."""
        if not filename or "/" in filename or "\\" in filename:
            raise ValidationError(f"refusing suspicious output filename: {filename!r}")
        params = {"filename": filename, "type": file_type}
        if subfolder:
            params["subfolder"] = subfolder
        try:
            resp = self.session.get(self._url("/view"), params=params, timeout=self.timeout)
        except requests.RequestException as exc:
            raise ComfyUIError(f"download of {filename} failed: {exc}") from exc
        if resp.status_code != 200:
            raise ComfyUIError(f"download of {filename} returned HTTP {resp.status_code}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(resp.content)
        if dest.stat().st_size == 0:
            raise ComfyUIError(f"downloaded {filename} is empty (0 bytes)")
        return dest

    def upload_image(self, path: Path) -> str:
        """Upload a reference image to ComfyUI. Returns the stored filename."""
        path = Path(path)
        if not path.is_file():
            raise ValidationError(f"reference image not found: {path}")
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise ValidationError(f"unsupported image type: {path.suffix} (use png/jpg/webp)")
        if path.stat().st_size > 20 * 1024 * 1024:
            raise ValidationError(f"reference image is over 20 MB: {path}")
        try:
            with open(path, "rb") as fh:
                resp = self.session.post(
                    self._url("/upload/image"),
                    files={"image": (path.name, fh, "application/octet-stream")},
                    data={"overwrite": "true"},
                    timeout=self.timeout,
                )
        except requests.RequestException as exc:
            raise ComfyUIError(f"upload of {path.name} failed: {exc}") from exc
        if resp.status_code != 200:
            raise ComfyUIError(f"upload of {path.name} returned HTTP {resp.status_code}: {resp.text[:300]}")
        try:
            name = resp.json().get("name")
        except ValueError as exc:
            raise ComfyUIError("upload returned non-JSON data") from exc
        if not name:
            raise ComfyUIError(f"unexpected upload response: {resp.text[:300]}")
        return name

    # -- high-level -----------------------------------------------------
    def submit_clip(
        self,
        workflow_path: Path,
        positive_prompt: str,
        seed: int,
        negative_prompt: Optional[str] = None,
        reference_image: Optional[str] = None,
        extra_substitutions: Optional[dict[str, Any]] = None,
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
        length: int = DEFAULT_LENGTH,
        steps: int = DEFAULT_STEPS,
        cfg: float = DEFAULT_CFG,
    ) -> dict:
        """Load a workflow file, substitute placeholders, validate, queue.

        Returns {"job_id", "prompt_id", "workflow": <name>}. The job_id is
        this bridge's own UUID for the submission; the prompt_id is
        ComfyUI's. Both are needed to trace a run.
        """
        workflow_path = Path(workflow_path)
        if not workflow_path.is_file():
            raise ValidationError(f"workflow file not found: {workflow_path}")
        validate_clip_params(width, height, length, steps, cfg, seed)
        positive_prompt = validate_prompt_text(positive_prompt, "positive_prompt")
        negative_prompt = validate_prompt_text(
            negative_prompt or DEFAULT_NEGATIVE_PROMPT, "negative_prompt"
        )
        try:
            workflow = json.loads(workflow_path.read_text())
        except (OSError, ValueError) as exc:
            raise ValidationError(f"cannot read workflow {workflow_path}: {exc}") from exc

        values: dict[str, Any] = {
            "POSITIVE_PROMPT": positive_prompt,
            "NEGATIVE_PROMPT": negative_prompt,
            "SEED": seed,
        }
        if reference_image is not None:
            values["REFERENCE_IMAGE"] = validate_prompt_text(reference_image, "reference_image")
        if extra_substitutions:
            for key, value in extra_substitutions.items():
                if not re.fullmatch(r"[A-Z_]+", key):
                    raise ValidationError(f"bad substitution key: {key!r}")
                values[key] = value

        workflow = substitute_placeholders(workflow, values)

        # Apply numeric overrides to the latent node (node 55 in our files)
        # and sampler (node 3) when they differ from the file's defaults.
        for node in workflow.values():
            if not isinstance(node, dict):
                continue
            inputs = node.get("inputs", {})
            if node.get("class_type") == "Wan22ImageToVideoLatent":
                inputs["width"] = width
                inputs["height"] = height
                inputs["length"] = length
            if node.get("class_type") == "KSampler":
                inputs["steps"] = steps
                inputs["cfg"] = cfg

        job_id = uuid.uuid4().hex
        prompt_id = self.queue_prompt(workflow)
        return {"job_id": job_id, "prompt_id": prompt_id, "workflow": workflow_path.name}

    def run_clip(
        self,
        workflow_path: Path,
        positive_prompt: str,
        seed: int,
        dest_dir: Path,
        negative_prompt: Optional[str] = None,
        reference_image: Optional[str] = None,
        extra_substitutions: Optional[dict[str, Any]] = None,
        timeout_seconds: int = 2700,
        **clip_kwargs: Any,
    ) -> dict:
        """Submit a clip and wait for it, then download every output file.

        Returns {"job_id", "prompt_id", "files": [local paths]}.
        Raises TimeoutError / ComfyUIError on failure; the caller decides
        whether to retry (check the queue first — a timed-out run may still
        be rendering on the server).
        """
        submitted = self.submit_clip(
            workflow_path,
            positive_prompt,
            seed,
            negative_prompt=negative_prompt,
            reference_image=reference_image,
            extra_substitutions=extra_substitutions,
            **clip_kwargs,
        )
        prompt_id = submitted["prompt_id"]
        print(f"[{submitted['job_id'][:8]}] queued as {prompt_id}; waiting…")
        entry = self.wait_for_completion(
            prompt_id,
            timeout_seconds=timeout_seconds,
            on_progress=lambda elapsed, _e: print(
                f"[{submitted['job_id'][:8]}] {elapsed}s elapsed, still rendering…"
            ) if elapsed % 120 == 0 else None,
        )
        files: list[Path] = []
        for node_id, node_out in entry.get("outputs", {}).items():
            for item in node_out.get("images", []) + node_out.get("videos", []):
                filename = item.get("filename")
                if not filename:
                    continue
                local = self.download_output(
                    filename,
                    Path(dest_dir) / filename,
                    subfolder=item.get("subfolder", ""),
                    file_type=item.get("type", "output"),
                )
                files.append(local)
                print(f"[{submitted['job_id'][:8]}] downloaded {filename} ({local.stat().st_size} bytes)")
        if not files:
            raise ComfyUIError(
                f"generation {prompt_id} completed but produced no downloadable outputs"
            )
        return {"job_id": submitted["job_id"], "prompt_id": prompt_id, "files": [str(f) for f in files]}
