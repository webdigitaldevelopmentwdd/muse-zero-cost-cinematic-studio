# mcp-bridge — why this is a thin HTTP client, not an MCP server

## The short answer

The project brief asked for a "custom MCP bridge". Phase 1 research found
that the obvious tool for that job — **comfy-mcp** — does not fit this
project's transport, so the bridge was re-scoped to the simplest thing that
actually works: a small Python client that talks to ComfyUI's own HTTP API
through the tunnel. It is called a **bridge client** everywhere on purpose.
Do not present it as an MCP server; it is not one.

## What comfy-mcp is, and why it does not fit

comfy-mcp (https://github.com/Comfy-Org/comfy-mcp, 387 stars, beta) is an
MCP server built on `comfy-cli`. It lets an MCP-speaking AI agent drive
ComfyUI: run a workflow JSON, monitor jobs, fetch outputs, search
nodes/models/templates, build/validate workflows, launch/stop/restart
ComfyUI, stage input assets.

Its architecture is **local-first**: it is a **stdio** server. The AI client
launches it as a subprocess on its own machine, and it drives the ComfyUI
on that machine (`127.0.0.1:8188` by default).

Remote ComfyUI is supported, but with hard constraints (from the
comfy-mcp README, "Driving a remote ComfyUI"):

1. **`COMFYUI_URL` must be plain `http://` with NO base path and NO
   query/fragment. An `https://` scheme is REJECTED.** A token in the query
   string is also rejected ("comfy-cli has nowhere to put it"). The README's
   own advice: "Front a TLS/base-path/auth proxy locally if you need one,
   and point `COMFYUI_URL` at that."
2. **The remote ComfyUI must be reachable and UNAUTHENTICATED on that
   network** — "the private network is the boundary"; the server does not
   authenticate to it.
3. **Lifecycle tools stay local-only:** `launch_comfyui`, `stop_comfyui`,
   `restart_comfyui`, `update_comfyui`, `install_node`, `get_logs` cannot
   act on a remote box. Models must be installed on the remote host itself;
   `download_model` **refuses** while a remote is configured.

A Cloudflare quick tunnel gives us `https://xxxx.trycloudflare.com` — an
`https` URL on the public internet, not a private network. comfy-mcp
**cannot point directly at it**. That is not a configuration detail; it is
a documented rejection in the tool itself.

## What this bridge does instead

`comfy_client.py` uses ComfyUI's documented HTTP API directly
(docs.comfy.org, "ComfyUI Server Routes"):

| Step | Call |
|---|---|
| Status | `GET /system_stats`, `GET /queue`, `GET /models/{folder}` |
| Submit | `POST /prompt` → `prompt_id` (validates, returns `node_errors`) |
| Poll | `GET /history/{prompt_id}` until `status.completed` |
| Fetch | `GET /view?filename=…&type=output` |
| Upload | `POST /upload/image` (reference images) |

`server.py` is a command-line entry point for that client (the filename is
kept from the brief's structure; it serves nothing and takes no inbound
connections). `auth.py` holds the env-only configuration and refuses to run
against a bare unauthenticated tunnel until the auth decision is made.

## What would be needed to use comfy-mcp later (optional, not required)

1. A tiny reverse proxy on the Muse VM that terminates TLS to the tunnel
   and presents plain `http://127.0.0.1:<port>` to comfy-mcp, plus an auth
   layer in front of the tunnel (the same auth layer this project already
   needs — see `docs/installation.md`).
2. Confirmation of how a custom MCP server is registered in this Muse
   environment. Phase 1 inspected the VM (`~/.config`, `/opt/muse`,
   `~/.claude.json`, any `*mcp*.json`) and found **no MCP config files** —
   the registration path is unverified and must be confirmed before
   assuming any custom MCP server can be plugged in.

Until both are done, comfy-mcp stays an optional later layer. Nothing in
the film pipeline depends on it.

## Security notes

- The tunnel URL is a credential: it is never logged in full (see
  `mask_url()` in `comfy_client.py`), never written to a file by this
  code, and never committed (see `.gitignore`).
- The bridge refuses unauthenticated runs by default (`auth.py`).
  `STUDIO_ALLOW_UNAUTHENTICATED=1` is an explicit, per-shell opt-in for a
  short-lived session after the auth decision — not a default.
- No arbitrary shell execution in the bridge. The only subprocess call in
  the whole module is `assemble`, which runs `ffmpeg`/`ffprobe` with an
  argument list (no shell) on paths that were validated first.
- No paid service calls anywhere in this module.
