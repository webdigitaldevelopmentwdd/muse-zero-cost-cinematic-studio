# Sound design — VICTOR VON DOOM: THE RISE OF DOOM

Original cinematic sound design from free tools and properly licensed
assets. No copyrighted movie scores. All elements are synthesized or
generated locally; any third-party sample must have its licence verified
before use (record the source in this file when one is added).

> **Status: PLAN ONLY in Phase 2.** The bed below is the same technique
> already proven in the 5-minute film (synthesized drone + bass impact);
> per-action effects are built in Phase 12.

## Required elements (per scene)

| Scene | Sounds |
|---|---|
| 1 — Lab walk | Laboratory ambience (low hum, distant machinery), footsteps on hard floor, subtle electrical hum, flickering-light buzz |
| 2 — Experiment | Electrical crackling, mechanical whirrs, rising energy hum, alarm tones as control is lost |
| 3 — Transformation | Explosion (deep impact + debris), fire crackle, smoke drift, metallic groan, silence beat before the mask reveal |
| 4 — Castle rise | Heavy footsteps on stone, cloak movement, metal armor sounds, torch crackle, distant thunder |
| 5 — Power | Magical energy charging (rising shimmer), energy blast release, projectile travel, pillar explosion, falling debris, shockwave thump |
| 6 — Final reveal | Wind, deep thunder, metallic impact, massive cinematic bass, sudden silence into the title card |

## Bed (proven technique, from the 5-minute film)

Synthesized dark ambient drone: layered 55 Hz + 82.5 Hz sines + low-passed
brown noise, ~30 dB below narration. Single bass impact (60→30 Hz sine
drop) under the final title card. Build with FFmpeg (`sine` + `anoisesrc`
+ `lowpass`) or a short Python script — no paid libraries.

## Mixing rules (FFmpeg, Phase 13)

- Dialogue (narration) stays clear: music/effects never overpower it.
- Bass controlled: no muddiness, no clipping. Final mix normalized with
  `loudnorm` (single pass, I=−16, TP=−1.5) + `alimiter`, as in the 5-min film.
- Avoid excessive reverb. Realistic sound placement (effects sit under
  the action they belong to, not across the whole film).
- No audio discontinuities at clip joins; 0.3 s dip-to-black fades at
  segment joins, matching the video.
- Final audio: AAC stereo 48 kHz, 192 kbps.

## Music

Original dark cinematic orchestral-style bed, synthesized (no copied
Marvel score). Shape: mysterious dark ambience (0–12 s) → rising magical
tension (12–25 s) → high-intensity action (25–40 s) → powerful orchestral
tension (40–51 s) → dark villain theme with dramatic ending (51–60 s).
If a generated score is not feasible with free tools, the synthesized
drone + percussion bed is the honest fallback — say so in the delivery
notes rather than claiming a composed score.
