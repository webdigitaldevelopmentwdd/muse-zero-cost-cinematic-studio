#!/usr/bin/env python3
"""Bridge CLI entry point.

This file is named server.py because the project brief specified that name
for the bridge module. It is NOT a server and NOT an MCP server: it is a
thin command-line client that drives a remote ComfyUI through the tunnel
using mcp-bridge/comfy_client.py. It takes no inbound connections, serves
nothing, and exposes no tools to any other process.

Usage (from the repo root; env vars from auth.py):

    export STUDIO_TUNNEL_URL="https://xxxx.trycloudflare.com"
    # + either STUDIO_AUTH_TOKEN=... or STUDIO_ALLOW_UNAUTHENTICATED=1
    #   (see mcp-bridge/README.md — the auth decision comes first)

    python mcp-bridge/server.py status
    python mcp-bridge/server.py list-models
    python mcp-bridge/server.py submit --workflow workflows/wan22_text_to_video.json \\
        --prompt "a cinematic shot of a castle on a cliff at dusk" --seed 2026120301
    python mcp-bridge/server.py wait --prompt-id <id> --out output/clips
    python mcp-bridge/server.py run-clip --workflow workflows/wan22_image_to_video.json \\
        --prompt "..." --seed 2026120307 --reference-image doom_reference.webp \\
        --out output/clips
    python mcp-bridge/server.py assemble --manifest films/doctor_doom/scenes/manifest.json \\
        --clips output/clips --out output/VICTOR_VON_DOOM_THE_RISE_OF_DOOM.mp4

`assemble` only concatenates already-generated clips with FFmpeg (subprocess
list form, no shell). It does not generate anything and does not touch the
network. Narration and sound are mixed in a separate step (see
films/doctor_doom/sound_design.md) — assemble produces the silent video
timeline, verified at exactly 60 s.

Status: UNTESTED against a live ComfyUI. The Phase 8 gate is the first
real test.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

# Allow running as `python mcp-bridge/server.py` from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from auth import AuthConfig, BridgeAuthError  # noqa: E402
from comfy_client import (  # noqa: E402
    BridgeError,
    ComfyUIClient,
    ValidationError,
    mask_url,
)


def _client() -> ComfyUIClient:
    config = AuthConfig()
    config.require_ready()
    return ComfyUIClient(config.tunnel_url, auth_token=config.auth_token or None)


def cmd_status(_args: argparse.Namespace) -> int:
    client = _client()
    stats = client.system_stats()
    print(f"ComfyUI reachable at {mask_url(client.base_url)}")
    print(json.dumps(stats, indent=2)[:2000])
    missing = client.check_models_present()
    if missing:
        print("MISSING MODELS (TI2V-5B set incomplete):")
        for item in missing:
            print(f"  - {item}")
        return 1
    print("TI2V-5B model set present (diffusion + text encoder + VAE).")
    return 0


def cmd_list_models(args: argparse.Namespace) -> int:
    client = _client()
    print(json.dumps(client.list_models(args.folder), indent=2)[:4000])
    return 0


def cmd_submit(args: argparse.Namespace) -> int:
    client = _client()
    result = client.submit_clip(
        workflow_path=Path(args.workflow),
        positive_prompt=args.prompt,
        seed=args.seed,
        negative_prompt=args.negative,
        reference_image=args.reference_image,
    )
    print(json.dumps(result, indent=2))
    print("Save the prompt_id: use `wait --prompt-id <id> --out <dir>` to collect it.")
    return 0


def cmd_wait(args: argparse.Namespace) -> int:
    client = _client()
    entry = client.wait_for_completion(args.prompt_id, timeout_seconds=args.timeout)
    files = []
    for node_out in entry.get("outputs", {}).values():
        for item in node_out.get("images", []) + node_out.get("videos", []):
            filename = item.get("filename")
            if filename:
                local = client.download_output(
                    filename,
                    Path(args.out) / filename,
                    subfolder=item.get("subfolder", ""),
                    file_type=item.get("type", "output"),
                )
                files.append(str(local))
    print(json.dumps({"prompt_id": args.prompt_id, "files": files}, indent=2))
    return 0 if files else 1


def cmd_run_clip(args: argparse.Namespace) -> int:
    client = _client()
    result = client.run_clip(
        workflow_path=Path(args.workflow),
        positive_prompt=args.prompt,
        seed=args.seed,
        dest_dir=Path(args.out),
        negative_prompt=args.negative,
        reference_image=args.reference_image,
        timeout_seconds=args.timeout,
    )
    print(json.dumps(result, indent=2))
    return 0


def _probe_duration(path: Path) -> float:
    """Return a video's duration in seconds via ffprobe. Raises on failure."""
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        raise BridgeError(f"ffprobe failed on {path}: {proc.stderr.strip()[:300]}")
    try:
        return float(proc.stdout.strip())
    except ValueError as exc:
        raise BridgeError(f"ffprobe gave no duration for {path}") from exc


def cmd_assemble(args: argparse.Namespace) -> int:
    """Concatenate generated clips in manifest order with FFmpeg.

    Expects one .webm/.mp4 per clip in --clips, named <clip_id>.webm (or
    .mp4). Verifies each clip exists, converts .webm to a common MP4 first,
    concatenates, and checks the final duration is 60 s (±0.5 s). Video only:
    narration and sound are mixed afterwards (see sound_design.md).
    """
    manifest_path = Path(args.manifest)
    clips_dir = Path(args.clips)
    out_path = Path(args.out)
    if not manifest_path.is_file():
        raise ValidationError(f"manifest not found: {manifest_path}")
    if not clips_dir.is_dir():
        raise ValidationError(f"clips directory not found: {clips_dir}")
    manifest = json.loads(manifest_path.read_text())
    clips = manifest.get("clips", [])
    if len(clips) != 12:
        raise ValidationError(f"manifest has {len(clips)} clips; expected 12")

    # Resolve each clip file (prefer .mp4, fall back to .webm).
    resolved: list[Path] = []
    for clip in clips:
        clip_id = clip["clip_id"]
        mp4 = clips_dir / f"{clip_id}.mp4"
        webm = clips_dir / f"{clip_id}.webm"
        if mp4.is_file():
            resolved.append(mp4)
        elif webm.is_file():
            resolved.append(webm)
        else:
            raise ValidationError(f"clip {clip_id} missing: looked for {mp4} and {webm}")

    work_dir = out_path.parent / ".assemble-tmp"
    work_dir.mkdir(parents=True, exist_ok=True)
    normalised: list[Path] = []
    try:
        for i, src in enumerate(resolved):
            target = work_dir / f"{i:02d}_{src.stem}.mp4"
            if src.suffix == ".mp4":
                # Re-encode to a uniform codec so concat is frame-accurate.
                cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src),
                       "-c:v", "libx264", "-pix_fmt", "yuv420p",
                       "-r", "24", "-an", str(target)]
            else:
                cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src),
                       "-c:v", "libx264", "-pix_fmt", "yuv420p",
                       "-r", "24", "-an", str(target)]
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                raise BridgeError(f"ffmpeg failed on {src}: {proc.stderr.strip()[:500]}")
            normalised.append(target)

        concat_list = work_dir / "concat.txt"
        concat_list.write_text("".join(f"file '{p.resolve()}'\n" for p in normalised))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", str(concat_list), "-c", "copy", str(out_path)],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            raise BridgeError(f"ffmpeg concat failed: {proc.stderr.strip()[:500]}")
    finally:
        # Keep the normalised intermediates for inspection; they are small
        # and live outside the repo's output dir only if out is elsewhere.
        pass

    duration = _probe_duration(out_path)
    print(f"assembled: {out_path} ({len(resolved)} clips, {duration:.2f} s)")
    if abs(duration - 60.0) > 0.5:
        print(f"WARNING: expected 60.0 s, got {duration:.2f} s — check clip durations")
        return 1
    print("duration check OK: 60 s (±0.5 s).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="server.py",
        description="Muse Zero-Cost Studio bridge CLI (thin ComfyUI HTTP client).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Check ComfyUI reachability + TI2V-5B model set.")

    p = sub.add_parser("list-models", help="List installed models.")
    p.add_argument("--folder", default=None, help="e.g. diffusion_models")

    p = sub.add_parser("submit", help="Submit one clip; prints job_id + prompt_id.")
    p.add_argument("--workflow", required=True)
    p.add_argument("--prompt", required=True)
    p.add_argument("--seed", required=True, type=int)
    p.add_argument("--negative", default=None)
    p.add_argument("--reference-image", default=None)

    p = sub.add_parser("wait", help="Wait for a prompt_id, then download outputs.")
    p.add_argument("--prompt-id", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--timeout", type=int, default=2700)

    p = sub.add_parser("run-clip", help="Submit + wait + download in one step.")
    p.add_argument("--workflow", required=True)
    p.add_argument("--prompt", required=True)
    p.add_argument("--seed", required=True, type=int)
    p.add_argument("--negative", default=None)
    p.add_argument("--reference-image", default=None)
    p.add_argument("--out", required=True)
    p.add_argument("--timeout", type=int, default=2700)

    p = sub.add_parser("assemble", help="Concatenate 12 clips into the 60 s film (video only).")
    p.add_argument("--manifest", required=True)
    p.add_argument("--clips", required=True)
    p.add_argument("--out", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "status":
            return cmd_status(args)
        if args.command == "list-models":
            return cmd_list_models(args)
        if args.command == "submit":
            return cmd_submit(args)
        if args.command == "wait":
            return cmd_wait(args)
        if args.command == "run-clip":
            return cmd_run_clip(args)
        if args.command == "assemble":
            return cmd_assemble(args)
    except (BridgeAuthError, ValidationError, BridgeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
