# Muse Zero-Cost Cinematic Studio

A reusable, **₹0 cash-cost** AI video-generation studio: **Muse AI Agent + Kaggle free GPU + ComfyUI + Wan 2.2**, controlled from an Android phone. Its first production is a 60-second cinematic Doctor Doom film, *"VICTOR VON DOOM — THE RISE OF DOOM"*.

> **Status: BUILT, NOT RUN. Phase 2 (project build) is complete. No notebook has been executed, no GPU session has been started, no clip has been generated, and no end-to-end test has passed yet. Everything below describes what is built and what still needs proving.**

## The ₹0 rules (non-negotiable)

1. Zero cash spending. No paid subscriptions, no purchased GPU credits, no paid APIs, no auto top-up, no hidden billing, no paid generation fallback.
2. Never bypass free GPU restrictions or account limits.
3. Never expose passwords, tokens, cookies or API credentials. Never commit them.
4. Do not falsely claim an installation or generation succeeded.
5. Never use static images with zoom/pan and call that genuine video animation.
6. Ask for approval before any action that may incur charges. If any step ever asks for a card, **stop and report** — that would violate the ₹0 rule.

## Phase 1 verdict (from `../phase1-research.md` — read it first)

**Feasible on paper, NOT proven end-to-end.** Every component exists for ₹0, but the chain has never been demonstrated together: nobody in this project has yet rendered a Wan clip on a Kaggle T4 through a tunnel.

| Component | Verdict |
|---|---|
| ComfyUI engine | **GO** — native Wan 2.2 templates + full HTTP API on `:8188` |
| Wan 2.2 TI2V-5B | **GO (risky)** — only variant plausibly fitting a 16 GB T4; 720p/24fps; 18.1 GB download |
| Wan 2.2 14B (T2V/I2V/S2V/Animate) | **NO-GO** — official path needs 80 GB VRAM; GGUF route unverified |
| comfy-mcp as specified | **RISKY** — stdio/local-first; rejects `https` tunnel URLs; lifecycle tools stay local |
| Thin Python bridge client | **GO** — talks to ComfyUI's HTTP API through the tunnel (see `mcp-bridge/README.md`) |
| Kaggle free GPU (T4 x2) | **GO (caveated)** — ~30 h/week, 12 h sessions, background runs; availability not guaranteed |
| Google Colab free | **RISKY** — fallback only (single T4, no background execution, unpublished quota) |
| Cloudflare Tunnel | **GO (risky)** — proven in notebooks; public + unauthenticated by default — **auth layer required** |
| Kokoro Hindi TTS | **GO** — fallback only; Magnus (already proven) stays primary for narration |
| FFmpeg | **GO** — v8.1.2 verified on the Muse VM |

## The single biggest risk

**Wan 2.2 TI2V-5B at 720p on a 16 GB T4.** Wan's own docs require 24 GB VRAM; ComfyUI claims ~8 GB with offloading. No published source shows a 5 s 720p clip rendering on a T4, or how long it takes. If the 5B OOMs or a 5 s clip takes 30+ minutes, the 60-second film (12 clips) does not fit a 12-hour Kaggle session and the plan must drop to 480p, shorter clips, or the unverified GGUF-14B route.

## The Phase 8 gate (do this before any scene work)

**One 5-second 720p test clip on a real Kaggle T4, frames inspected, before any scene generation.** The gate lives in `kaggle/generate_video.ipynb` (the "PHASE 8 GATE" cell). If the gate fails, stop, record the exact error/VRAM numbers, and re-plan — do not burn quota retrying blindly.

## Architecture

```
Android phone ──► Muse AI Agent (this VM)
                      │  mcp-bridge/  (thin Python HTTP client, NOT an MCP server)
                      │  requests → https://<random>.trycloudflare.com
                      ▼
Kaggle notebook (free T4 x2) ──► cloudflared quick tunnel
                      │
                      ▼
              ComfyUI :8188  +  Wan 2.2 TI2V-5B (18.1 GB, re-downloaded or dataset-attached)
                      │
                      ▼
              5 s clips @ 720p/24fps (121 frames) ──► back to this VM
                      │
                      ▼
              FFmpeg assembly + Hindi narration + sound design ──► 60 s MP4
```

**Model (TI2V-5B only — no 14B anywhere):**

| File | Size | Location on Kaggle |
|---|---|---|
| `wan2.2_ti2v_5B_fp16.safetensors` | 10.0 GB | `ComfyUI/models/diffusion_models/` |
| `umt5_xxl_fp8_e4m3fn_scaled.safetensors` | 6.7 GB | `ComfyUI/models/text_encoders/` |
| `wan2.2_vae.safetensors` | 1.4 GB | `ComfyUI/models/vae/` |
| **Total** | **≈ 18.1 GB** | |

**Clips:** 5 s @ 720p/24fps (121 frames), 2 per scene, 12 total for the 60 s film. No 10 s single clips.

**Tunnel security:** a `trycloudflare` quick-tunnel URL is **public and unauthenticated by default**. Treat the URL as a credential: never commit it, never post it publicly, keep sessions short-lived. **An auth layer is required before first use** — see `docs/installation.md` and `mcp-bridge/README.md`. The bridge refuses to run against a bare tunnel unless `STUDIO_ALLOW_UNAUTHENTICATED=1` is set explicitly after that decision is made.

**Narration:** the existing proven TTS path (Magnus voice, deep male Hindi narration — already used for the 5-minute film) stays **primary**. Kokoro-82M is documented as the ₹0 fallback; its Hindi quality is unverified until a sample is heard — **listen before accepting**. No narration is generated in Phase 2.

**Film:** *"VICTOR VON DOOM — THE RISE OF DOOM"*, 6 scenes (lab walk → experiment → transformation → castle rise → power → final reveal), Hindi narration, 16:9, 24 fps, H.264/AAC, exactly 60 s. Fan-made, non-commercial — see `films/doctor_doom/`.

## Project layout

```
muse-zero-cost-cinematic-studio/
├── README.md                     # this file
├── requirements.txt              # bridge client deps (requests only)
├── .gitignore                    # weights, outputs, secrets, tunnel URLs
├── kaggle/
│   ├── setup_comfyui.ipynb       # Phase 3/4: env checks → ComfyUI → models (verified sizes)
│   ├── start_server.ipynb        # Phase 4/7: boot ComfyUI → cloudflared tunnel → connectivity test
│   ├── generate_video.ipynb      # Phase 8/10: Phase 8 gate test → 12-clip batch generation
│   └── recovery.ipynb            # resume after session expiry / tunnel drop
├── mcp-bridge/
│   ├── server.py                 # CLI entry point for the bridge (NOT an MCP server)
│   ├── comfy_client.py           # ComfyUI HTTP API client: queue → poll → fetch
│   ├── auth.py                   # env-only config; refuses unauthenticated tunnels by default
│   ├── requirements.txt
│   └── README.md                 # why the bridge is a thin client, not comfy-mcp
├── workflows/
│   ├── wan22_text_to_video.json  # API-format, derived from the official 5B T2V example
│   ├── wan22_image_to_video.json # API-format, derived from the official 5B I2V example
│   ├── character_consistency.json# I2V template: same Doom reference + locked prompt block + seed discipline
│   └── README.md                 # provenance, changes from official, status
├── characters/doctor_doom/
│   ├── doom_reference.webp       # first-frame reference still (reused from the 5-min film keyframes)
│   ├── README.md                 # design notes + consistency limits
│   └── character_lock.md         # the locked prompt blocks (Doom + young Victor)
├── films/doctor_doom/
│   ├── storyboard.md             # 6 scenes, 12 clips, camera + VFX notes
│   ├── narration.md              # 6 Hindi lines + TTS plan
│   ├── sound_design.md           # required sounds + mixing rules
│   └── scenes/
│       ├── manifest.json         # the 12-clip generation manifest (prompts, seeds, modes)
│       └── scene_01.md … scene_06.md
├── audio/{narration,music,sound_effects}/   # generated audio lands here (gitignored)
├── output/                       # generated clips + final film land here (gitignored)
└── docs/
    ├── installation.md
    ├── troubleshooting.md
    └── recovery.md
```

## Quickstart (after the manual steps below are done)

1. **Kaggle:** run `kaggle/setup_comfyui.ipynb` top to bottom (env checks → ComfyUI → 18.1 GB models, sizes verified). Then `kaggle/start_server.ipynb` (ComfyUI + tunnel + connectivity test).
2. **Gate:** in `kaggle/generate_video.ipynb`, run the **PHASE 8 GATE** cell first. Inspect the extracted frames. Only continue if the gate passes.
3. **Scenes:** run the batch cell in `generate_video.ipynb` (12 clips from `films/doctor_doom/scenes/manifest.json`).
4. **Bridge (this VM):** `STUDIO_TUNNEL_URL=<url from the notebook> python mcp-bridge/server.py status` — then `submit` / `wait` / `download` per clip, or let the notebook do it.
5. **Assemble:** `python mcp-bridge/server.py assemble --manifest films/doctor_doom/scenes/manifest.json --clips output/clips --out output/VICTOR_VON_DOOM_THE_RISE_OF_DOOM.mp4`, then add narration + sound (see `films/doctor_doom/`).

## What still needs the user (nothing here costs money)

1. **Kaggle account + phone verification** — GPU access is blocked without it. Then sign in to Kaggle in the browser so the notebooks can be created/imported and launched.
2. **GitHub repo creation** — create the public repo `muse-zero-cost-cinematic-studio` under `webdigitaldevelopmentwdd` (code only; weights and videos must NOT be committed).
3. **Tunnel auth decision** — approve (a) keep the URL secret and treat it as a credential with short-lived sessions, or (b) add an auth layer (token/proxy) before first use. Do not run a public tunnel without this decision.
4. **Hugging Face account — NOT required.** The Wan 2.2 weights are public; `huggingface-cli download` works without a token.

## Known limitations (honest list)

- **Unproven end-to-end.** No clip has been rendered yet; the T4 VRAM/speed question is open until the Phase 8 gate passes.
- **No character lock.** TI2V-5B has no identity embedding; consistency comes only from the same first-frame image + the same prompt block + fixed seeds. Expect drift between scenes.
- **No 14B models.** Animate-14B (the "real" motion-transfer tool) needs 80 GB VRAM — out of reach on a free T4.
- **Ephemeral control path.** The tunnel URL is random per session and dies with the session; Kaggle sessions cap at 12 h and GPU availability is not guaranteed. Recovery is via `kaggle/recovery.ipynb` + checkpoints.
- **Runway is NOT part of this project.** It is connected, but its Free plan has no video models and a paid plan would violate the ₹0 rule. Do not use it here.
- **Narration voice is not local yet.** Magnus (primary) is the existing proven path; Kokoro-82M (₹0 fallback) is unverified for cinematic Hindi until heard.
- **Doctor Doom is a Marvel character.** The film stays a non-commercial fan-made work with the disclaimer in `films/doctor_doom/storyboard.md`.

## Sources

Phase 1 research: `../phase1-research.md` (primary sources listed there, incl. ComfyUI, Wan 2.2, comfy-mcp, Kaggle docs, and the official ComfyUI Wan 2.2 example workflows).
