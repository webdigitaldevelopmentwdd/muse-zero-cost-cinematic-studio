# Workflows

All three workflows are **ComfyUI API-format** graphs (`{node_id: {class_type, inputs}}`) for `POST /prompt`. They were derived from the official ComfyUI Wan 2.2 example workflows, fetched 3 Dec 2026:

- T2V 5B: https://comfyanonymous.github.io/ComfyUI_examples/wan22/text_to_video_wan22_5B.json
- I2V 5B: https://comfyanonymous.github.io/ComfyUI_examples/wan22/image_to_video_wan22_5B.json

> **Status: UNTESTED.** No workflow here has been submitted to a real ComfyUI yet. The Phase 8 gate (`kaggle/generate_video.ipynb`) is the first real test. If `/prompt` returns `node_errors`, read the actual error, fix the graph, and retest — do not fabricate a success.

## What was changed from the official examples

| Change | Why |
|---|---|
| GUI graph format → API format (`class_type`/`inputs`, link values as `[node_id, slot]`) | `/prompt` takes the API format; the GUI format is what the browser editor saves |
| `Wan22ImageToVideoLatent.length`: 41 → **121** | The official demo uses 41 frames to keep the wait short. The note in the official workflow itself says optimal is 1280×704, **length 121** (5 s @ 24 fps) — this project uses 121 |
| Positive/negative prompt and seed replaced with `{{PLACEHOLDERS}}` | Substituted per clip by the bridge client (`mcp-bridge/comfy_client.py`) or the generate notebook, so one file serves all 12 clips |
| Nothing else changed | Loaders, `ModelSamplingSD3` shift 8.0, `KSampler` (30 steps, CFG 5.0, `uni_pc`/`simple`), `VAEDecode`, and both output nodes are exactly as in the official graphs |

## Placeholders (substituted before submit — a leftover placeholder is a hard error)

| Placeholder | Meaning | Default if not supplied |
|---|---|---|
| `{{POSITIVE_PROMPT}}` | Scene prompt (T2V/I2V) | — required, no default |
| `{{CHARACTER_LOCK}}` + `{{SCENE_PROMPT}}` | Locked Doom description + scene action (character_consistency.json only) | — required, no default |
| `{{NEGATIVE_PROMPT}}` | Negative prompt | Bridge default: English translation of the official Chinese negative (see below) |
| `{{SEED}}` | KSampler seed (integer) | — required; use the fixed seed from `films/doctor_doom/scenes/manifest.json` |
| `{{REFERENCE_IMAGE}}` | Input image filename on the ComfyUI box (I2V) | — required for I2V workflows |

**Default negative prompt** (English translation of the official workflow's Chinese negative prompt): `vibrant tones, overexposure, static, blurry details, subtitles, style, artwork, painting, picture, still, overall gray, worst quality, low quality, JPEG compression residue, ugly, incomplete, extra fingers, poorly drawn hands, poorly drawn face, deformed, disfigured, deformed limbs, fused fingers, motionless picture, messy background, three legs, many background people, walking backwards`

## Output nodes — why WEBM, not MP4

The official graphs save with `SaveWEBM` (vp9, 24 fps) and `SaveAnimatedWEBP`. Those nodes are kept exactly as published, because their schemas are verified. The bridge downloads the `.webm` output and the assembly step converts it to MP4 with FFmpeg (`ffmpeg -i clip.webm -c:v libx264 -pix_fmt yuv420p clip.mp4`).

**TODO (Phase 5):** verify whether the installed ComfyUI version ships a core `SaveVideo` node (MP4 output) and, if its input schema is confirmed from the running server's `/object_info`, switch the output node to it. Do not guess the schema — check it live first.

## Files

| File | Use |
|---|---|
| `wan22_text_to_video.json` | Scenes 1–3, first halves (young Victor, no reference image) + the Phase 8 gate test |
| `wan22_image_to_video.json` | Any I2V clip with a per-scene reference image |
| `character_consistency.json` | Scenes 3b–6 (Doctor Doom): same `doom_reference.webp` first frame + locked `{{CHARACTER_LOCK}}` block + fixed seed per clip. See `characters/doctor_doom/README.md` for the limits of this approach — TI2V-5B has **no identity embedding**, so expect drift between scenes |

## Model files (exact — must match the setup notebook)

- `models/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors` (10.0 GB)
- `models/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors` (6.7 GB)
- `models/vae/wan2.2_vae.safetensors` (1.4 GB)

No 14B model file appears anywhere in this project by design.
