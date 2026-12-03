# Installation

> **Status: NOT RUN.** Nothing in this document has been executed yet.
> The steps below are the plan for Phases 2–4. If any step asks for a
> card or a payment, **stop and report** — that would violate the ₹0 rule.

## Prerequisites (all free, all need the user)

1. **Kaggle account + phone verification.** GPU access is blocked without
   phone verification. Create the account (or use an existing Google
   login) at https://www.kaggle.com, then complete phone verification in
   account settings. Check your exact GPU quota there (the ~30 h/week
   figure in the research report is from secondary sources — your account
   page is the authority).
2. **GitHub repo.** Create the public repo `muse-zero-cost-cinematic-studio`
   under `webdigitaldevelopmentwdd` and push this directory to it
   (code only — the `.gitignore` excludes weights, outputs, secrets and
   tunnel URLs; verify with `git status` before the first push).
3. **Tunnel auth decision (required before first use).** A bare
   Cloudflare quick-tunnel URL is public and unauthenticated. Choose one:
   - **(a) Secret URL, short-lived sessions.** Treat the URL as a
     credential: never post it publicly, never commit it, keep sessions
     short, and accept that anyone who learns the URL can use your
     ComfyUI and burn your GPU quota. Then run the bridge with
     `STUDIO_ALLOW_UNAUTHENTICATED=1`.
   - **(b) Auth layer.** Put a token/proxy in front of the tunnel before
     first use (ComfyUI bearer token or a tiny auth proxy on the Muse VM),
     and run the bridge with `STUDIO_AUTH_TOKEN=<token>`.
   Do not run a public tunnel without making this decision.

No Hugging Face account is needed (the Wan 2.2 weights are public).
No payment, subscription, top-up or card is needed anywhere.

## What runs where

| Piece | Where | Cost |
|---|---|---|
| Muse VM (this machine) | Bridge client, FFmpeg assembly, TTS (CPU) | ₹0 (already available) |
| Kaggle notebook | ComfyUI + Wan 2.2 TI2V-5B on free T4 x2 | ₹0 (free GPU quota) |
| Cloudflare quick tunnel | Exposes Kaggle's ComfyUI to the bridge | ₹0 (no account needed) |
| GitHub repo | Code only | ₹0 |

## Step-by-step (Phases 2–4)

### 1. Clone the repo (on the Muse VM and in Kaggle)

```bash
git clone https://github.com/webdigitaldevelopmentwdd/muse-zero-cost-cinematic-studio.git
cd muse-zero-cost-cinematic-studio
pip install -r requirements.txt        # requests only, for the bridge
```

### 2. Kaggle — setup (`kaggle/setup_comfyui.ipynb`)

Create a new Kaggle notebook (or import the `.ipynb` file), with:
- **Internet: ON** (required for pip installs and model downloads)
- **Accelerator: GPU T4 x2**
- Upload/import `setup_comfyui.ipynb` and run it top to bottom.

It checks the environment first (GPU, VRAM, RAM, disk — and **stops loudly
if no GPU is present**), then clones ComfyUI, installs dependencies and
FFmpeg, downloads the 18.1 GB TI2V-5B model set with exact-size
verification, and saves a checkpoint after each stage to
`/kaggle/working/studio-checkpoint.json`.

Expected time: ~30–60 min for setup (mostly the model download, ~5 min
on Kaggle's fast link, plus installs).

### 3. Kaggle — start the server (`kaggle/start_server.ipynb`)

Run it after setup. It verifies the models are present, starts ComfyUI on
`127.0.0.1:8188`, installs `cloudflared`, starts the quick tunnel, prints
the tunnel URL, and tests connectivity through the tunnel.

**The tunnel URL is a credential.** It is printed in the notebook output
so it can be handed to Muse, and written to `/kaggle/working/tunnel_url.txt`
(which is gitignored and lives only in the Kaggle session). It must never
be committed, pasted into a repo file, or posted publicly. Clear notebook
outputs before committing any notebook.

### 4. Bridge (Muse VM)

```bash
export STUDIO_TUNNEL_URL="https://xxxx.trycloudflare.com"   # from the notebook
export STUDIO_AUTH_TOKEN="..."        # option (b), or:
export STUDIO_ALLOW_UNAUTHENTICATED=1 # option (a), short-lived sessions only
python mcp-bridge/server.py status    # reachability + TI2V-5B model check
```

### 5. Phase 8 gate (before any scene work)

In `kaggle/generate_video.ipynb`, run the **PHASE 8 GATE** cell first: one
5 s 720p clip, frames extracted and inspected. Only continue to the 12-clip
batch if the gate passes. See `docs/recovery.md` if it fails.

## Disk / quota notes

- Kaggle persists at most **20 GB** in `/kaggle/working`. The 5B model set
  alone is 18.1 GB — so models are re-downloaded each session (~5 min) by
  default. Attaching the weights as a Kaggle Dataset/Model input is the
  cleaner persistence route for repeated runs (Phase 3 decision; not
  implemented yet).
- Weekly GPU quota is ~30 h (secondary sources), resetting Saturday
  00:00 UTC. A full film attempt is estimated at 4–7 h (setup + 12 clips
  at an unverified 15–30 min each on a T4). Retries eat quota fast — fix
  the cause before re-running.
- Kaggle sessions cap at **12 h** and idle-kill interactive sessions after
  ~20 min. Use **Save & Run All** (background run) for long generations.
