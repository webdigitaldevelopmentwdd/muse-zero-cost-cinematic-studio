# Recovery

> Kaggle sessions cap at 12 h, idle-kill after ~20 min (interactive), and
> the tunnel URL dies with the session. Recovery is a designed path, not
> an afterthought: **save checkpoints, save generated assets, resume from
> the checkpoint.**

## What is checkpointed

Every notebook saves state to `/kaggle/working/studio-checkpoint.json`
(the only Kaggle path that persists between sessions, up to 20 GB):

```json
{
  "stage": "clip_s05a_done",
  "history": [
    {"stage": "env_checked", "data": {"gpu": "Tesla T4", "vram_gb": 16}},
    {"stage": "models_verified", "data": {"files": 3}},
    {"stage": "server_started", "data": {}},
    {"stage": "gate_passed", "data": {"clip": "gate_test", "seconds": 5.04}},
    {"stage": "clip_s01a_done", "data": {"prompt_id": "…", "output": "s01a.webm"}}
  ]
}
```

Rules: the checkpoint **never stores the tunnel URL value** (only that a
tunnel was started). Clip outputs live in `/kaggle/working/output/` and
are downloaded to the Muse VM as soon as each clip finishes — do not leave
finished clips only on the Kaggle box.

## After a session expires (12 h cap / idle kill / browser closed)

1. Start a new Kaggle session (GPU T4 x2, Internet ON).
2. Run `kaggle/recovery.ipynb` top to bottom. It:
   - re-checks GPU/VRAM/RAM/disk,
   - audits state (ComfyUI present? models present with exact sizes?
     checkpoint file present? which outputs exist?),
   - re-downloads anything missing (models are re-fetched each session
     by design, ~5 min),
   - restarts ComfyUI and the tunnel, prints the **new** tunnel URL,
   - resumes generation from the manifest, **skipping clips whose outputs
     already exist**.
3. Export the new tunnel URL on the Muse VM and continue with the bridge
   (`server.py status` first).

## After the tunnel drops but the session is alive

The notebook keeps running; only the bridge loses contact. Do NOT
resubmit the in-flight clip blindly — it may still be rendering on the
server. Run the tunnel-restart cells in `kaggle/recovery.ipynb`, get the
new URL, then check the queue (`server.py status` → `GET /queue`) and the
clip's history before deciding whether to resume or resubmit.

## After a failed clip

1. Read the exact error (ComfyUI log, `/history/{prompt_id}`, bridge
   error message). Record it in `docs/troubleshooting.md`.
2. Change **one variable at a time** (prompt wording, then seed) and
   record the change in the manifest's notes.
3. A regeneration reuses the clip's fixed seed so results are comparable;
   a deliberate re-roll uses a new seed and the change is recorded.
4. Never burn quota on repeated identical retries.

## If Kaggle has no free GPU that day

Wait and retry later, or (fallback only) try Google Colab free — single
T4, no background execution on free, unpublished quota, and the notebooks
would need the Colab-specific cells (not written yet). Do not switch to a
paid GPU, a paid Colab tier, or any paid service. If a free GPU is
unavailable, the honest status is "blocked on free GPU availability" —
save the project state and report it.

## Manual recovery (if the recovery notebook itself fails)

1. `nvidia-smi` — confirm a GPU is attached.
2. `ls -la /kaggle/working/ComfyUI/models/diffusion_models/`
   `.../text_encoders/` `.../vae/` — confirm the three files and sizes.
3. `cat /kaggle/working/studio-checkpoint.json` — see the last stage.
4. `ls /kaggle/working/output/` — see which clips already exist.
5. Restart ComfyUI by hand:
   `cd /kaggle/working/ComfyUI && nohup python main.py --listen 127.0.0.1 --port 8188 --disable-auto-launch > /kaggle/working/comfyui.log 2>&1 &`
6. Restart the tunnel by hand:
   `/kaggle/working/tools/cloudflared tunnel --url http://localhost:8188`
   and copy the `https://….trycloudflare.com` URL from its log.
7. `curl http://127.0.0.1:8188/system_stats` — confirm ComfyUI answers.
