# Doctor Doom — character reference

Film: **VICTOR VON DOOM — THE RISE OF DOOM** (fan-made, non-commercial).

## Master reference still

`doom_reference.webp` — the throne keyframe generated 3 Dec 2026 for the
5-minute film (same silver mask, green hood, gunmetal armor). It is the
**first-frame reference** for every I2V clip of Doctor Doom (scenes 3b–6).
It is a generated still, ~600 KB — the one deliberate media exception in
`.gitignore`. It is NOT a model weight and NOT a credential.

Upload it to the Kaggle box before I2V generation: the generate notebook
uploads it with `POST /upload/image`, and the bridge's `submit_clip()`
takes it as `--reference-image doom_reference.webp`.

## Locked description blocks

The exact prompt blocks live in `character_lock.md`. Every Doom clip's
positive prompt is:

```
{{CHARACTER_LOCK}} + scene action
```

and every young-Victor clip's positive prompt is:

```
{{VICTOR_LOCK}} + scene action
```

Same block, same reference image, same seed discipline, every time — that
is the entire consistency mechanism this model offers (see below).

## Design (locked — do not improvise variations per scene)

- Tall, imposing human male; realistic human anatomy; natural proportions.
- Polished silver metallic face mask, narrow eye slits, fine engraved detail.
- Deep emerald green hood; long heavy green cloak of realistic heavy fabric.
- Dark gunmetal steel armor: intricate engraved chest plate, pauldrons,
  mechanical gauntlets.
- Realistic metal: scratches, subtle battle wear, physically believable
  reflections — never mirror-perfect, never plastic.
- Powerful, intimidating presence; controlled, deliberate movement.

Avoid: cartoon or toy-like mask, generic robot look, exaggerated
proportions, costume changes between scenes, random mask redesigns.

## Consistency — honest limits

**TI2V-5B has no character lock and no identity embedding.** Conditioning
on the first-frame image is the only built-in mechanism. Consequences:

- Expect visible drift between scenes (mask shading, armor detail, cloak
  shape will vary). Mitigation is the same reference image + the same
  `{{CHARACTER_LOCK}}` block + a fixed seed per clip — and accepting some
  variation.
- The reference still is a seated throne pose. I2V clips that start from
  it will inherit that framing; prompts must describe motion *away* from
  the still (standing, walking, turning) rather than assuming a neutral
  pose.
- Wan2.2-Animate-14B (motion transfer from a driving video onto a
  character image) would be the real consistency/animation tool — but it
  is 14B and **NO-GO on a T4** (official path needs 80 GB VRAM).

Quality rule from the brief: inspect actual video frames before accepting
a scene. If a clip's character has drifted beyond recognition, regenerate
it with the same seed and a tightened prompt — do not waste quota on
repeated blind retries.
