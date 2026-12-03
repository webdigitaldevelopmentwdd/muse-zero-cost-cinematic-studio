# Troubleshooting

> Every entry below is a **diagnosis + fix** for a failure mode the design
> anticipates. None of these failures has been observed yet — this project
> has not run. When a new failure appears, record the exact error here
> before fixing it.

## Kaggle / GPU

### "NO GPU DETECTED" in the setup notebook
The notebook's environment check failed. In Kaggle: open the notebook
Settings pane, set **Accelerator: GPU T4 x2**, and re-run. If GPU is still
unavailable, Kaggle may be out of free capacity — wait and retry later;
do not switch to a paid GPU (₹0 rule).

### `nvidia-smi` shows a different GPU (not T4)
Free-tier hardware is not guaranteed. Record the actual GPU name and VRAM
from the check cell. If VRAM is below 16 GB, the 5B plan is at risk — run
the Phase 8 gate and see; do not assume it will work.

### Out of memory (OOM) during a clip
Wan's own docs require 24 GB VRAM for TI2V-5B; the T4 has 16 GB. If a
clip OOMs: (1) record the exact error and the VRAM figure from
`/system_stats`; (2) retry with `length` 41 (shorter clip) as a diagnostic
— if 41 frames works and 121 does not, the film drops to shorter clips
stitched together, or to 480p; (3) do not retry the same failing clip
repeatedly — each attempt burns quota.

### Model download fails or size mismatch
The setup notebook verifies exact byte sizes (9,999,658,848 /
6,735,906,897 / 1,409,400,960) and retries once. If it still fails: check
that **Internet is ON** in the notebook settings; check disk space
(`shutil.disk_usage` in the check cell); delete the partial file and
re-run that cell only. The weights are public — no Hugging Face token is
needed. If Hugging Face is unreachable from Kaggle, wait and retry.

### Quota exhausted / "GPU quota" errors
Check your exact quota in Kaggle account settings (or `kaggle quota`).
Weekly quota resets Saturday 00:00 UTC. Do not buy quota. Resume next
week or use the recovery notebook to continue from the checkpoint.

## ComfyUI

### ComfyUI won't start / port 8188 not responding
Read `/kaggle/working/comfyui.log` (the start notebook writes it there).
Common causes: a previous ComfyUI process still holding the port (kill it:
`pkill -f "main.py"` in a notebook cell, then re-run the start cell);
missing dependency (re-run the setup notebook's install cell);
Python version mismatch (Kaggle's image is used as-is; do not install a
different Python).

### `POST /prompt` returns `node_errors`
Read the actual error — it names the failing node and the reason (usually
a missing model file, a wrong filename, or a node type the installed
ComfyUI version does not have). Fix the workflow file, re-validate with
the bridge (`submit` runs `validate_workflow()` first), and retest. Never
claim a workflow works until `/prompt` accepts it and a clip renders.

### Generation finishes but produces no files
Check `/history/{prompt_id}`: if `outputs` is empty, the output node may
have failed silently — read the ComfyUI log. Also check that the output
node is `SaveWEBM`/`SaveAnimatedWEBP` (the verified nodes) and that
`output/` on the Kaggle box has disk space.

### A clip is much slower than expected
Wan quotes <9 min per 5 s clip on a 4090-class GPU. No T4 timing is
published. If a clip takes 30+ min, record the time: 12 clips at 30 min
is 6 h of generation alone, which still fits a 12 h session but leaves
little room for retries. Do not queue all 12 at once — generate one,
measure, then decide the batch size.

## Tunnel / bridge

### Tunnel URL stops responding mid-generation
Quick tunnels are ephemeral. The notebook keeps running, but the bridge
loses contact. Do NOT resubmit the clip blindly (it may still be
rendering — check first). Re-run `kaggle/recovery.ipynb`: it restarts the
tunnel, prints the new URL, and resumes from the checkpoint (skipping
clips whose outputs already exist).

### `cloudflared` shows a browser challenge page on the tunnel URL
Cloudflare occasionally challenges trycloudflare links. `requests` cannot
pass a browser challenge. Fix: restart the tunnel for a fresh URL. If it
recurs, that session's tunnel route is unusable — use the recovery
notebook.

### Bridge: `BridgeAuthError` about `STUDIO_ALLOW_UNAUTHENTICATED`
Deliberate. Make the tunnel auth decision first (see
`docs/installation.md`), then either set `STUDIO_AUTH_TOKEN` or export
`STUDIO_ALLOW_UNAUTHENTICATED=1` for a short-lived session.

### Bridge: `ValidationError: workflow still contains placeholders`
A `{{PLACEHOLDER}}` was not given a value. Pass the missing value to
`submit_clip()` (or `--prompt`/`--seed` on the CLI). Never hand-edit the
workflow JSON to hardcode a prompt — the placeholders are the mechanism
that keeps one file serving all 12 clips.

## Assembly

### Final duration is not 60 s
Each clip must be 5 s (121 frames @ 24 fps). If a clip came back short
(ComfyUI saved fewer frames), the concat will be short. Check each clip
with `ffprobe` and regenerate the short one. `server.py assemble` fails
the duration check (exit 1) when the total is off by more than 0.5 s.

### Audio/video drift after assembly
Narration segments are placed at fixed scene starts (0/10/20/30/40/50 s).
If a clip's true duration differs from 5.00 s, the downstream narration
will drift. Fix the clip durations first; do not shift the narration to
fit a broken timeline.
