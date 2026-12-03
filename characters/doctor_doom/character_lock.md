# Character lock — prompt blocks

These blocks are copied verbatim into every clip prompt. Do not paraphrase
them per scene — the whole point of a lock is that the words do not change.
The scene action is appended after the block (see
`films/doctor_doom/scenes/manifest.json`).

## {{CHARACTER_LOCK}} — Doctor Doom (scenes 3b–6)

```
Doctor Doom, a tall imposing armored figure: polished silver metallic face
mask with narrow eye slits, deep emerald green hooded cloak of heavy
fabric, dark gunmetal steel armor with intricate engraved chest plate and
gauntlets, realistic metal scratches and subtle battle wear, physically
believable reflections, cinematic lighting, photorealistic CGI, 16:9
```

## {{VICTOR_LOCK}} — young Victor von Doom (scenes 1–3a)

```
Young Victor von Doom, a tall young man in his twenties with dark hair and
intense eyes, wearing a dark laboratory coat over a black shirt, realistic
human anatomy, natural body proportions, photorealistic CGI, cinematic
lighting, 16:9
```

## Negative prompt (shared default)

English translation of the official ComfyUI Wan 2.2 5B example workflow's
Chinese negative prompt (also the bridge default in
`mcp-bridge/comfy_client.py`):

```
vibrant tones, overexposure, static, blurry details, subtitles, style,
artwork, painting, picture, still, overall gray, worst quality, low
quality, JPEG compression residue, ugly, incomplete, extra fingers, poorly
drawn hands, poorly drawn face, deformed, disfigured, deformed limbs,
fused fingers, motionless picture, messy background, three legs, many
background people, walking backwards
```

## Seed discipline

One fixed seed per clip, recorded in `films/doctor_doom/scenes/manifest.json`
(2026120301–2026120312). A regeneration of a clip reuses its seed so the
result is comparable; a new seed is only used when a clip is deliberately
re-rolled, and the change is recorded in the manifest.
