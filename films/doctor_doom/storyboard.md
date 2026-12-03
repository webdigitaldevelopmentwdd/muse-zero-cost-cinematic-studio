# Storyboard — VICTOR VON DOOM: THE RISE OF DOOM

Fan-made cinematic interpretation, not an official Marvel production.
60 seconds exactly. 16:9, 24 fps, H.264/AAC. Six scenes, ~10 s each,
split into **two 5 s clips per scene (121 frames @ 24 fps), 12 clips total**.
Clip prompts, seeds and modes live in `scenes/manifest.json`.

Color palette: emerald green, metallic silver, steel grey, warm fire
highlights. Do not make the film excessively dark — faces, costume and
environment must stay visible. Avoid overdone teal-orange grading,
plastic-looking characters, and excessive artificial sharpness.

## Scene 1 — THE MAN BEFORE DOOM (00:00–00:10)

A realistic cinematic laboratory. Young Victor von Doom walks through a
high-tech research facility.

- **1a:** Actual walking animation, natural body movement, camera tracking
  beside him, moving laboratory equipment, subtle flickering lights,
  realistic reflections, cinematic depth of field.
- **1b:** He continues to a workbench covered in blueprints and devices,
  looks down at his notes, camera slowly pushing in.

Narration: "कभी वह सिर्फ एक इंसान था... एक ऐसा इंसान, जिसकी महत्वाकांक्षा उसकी प्रतिभा से भी बड़ी थी।"

## Scene 2 — THE EXPERIMENT (00:10–00:20)

Victor conducts a dangerous experiment.

- **2a:** Moving hands and fingers over glowing machinery, electrical
  sparks, working mechanical equipment, camera orbiting slowly.
- **2b:** The experiment surges out of control — energy fluctuations,
  sparks showering, equipment shaking, camera pulling back as alarms flash.

Narration: "लेकिन शक्ति की तलाश में उसने एक ऐसी सीमा पार कर दी... जहाँ से वापसी संभव नहीं थी।"

## Scene 3 — THE TRANSFORMATION (00:20–00:30)

The experiment goes wrong.

- **3a:** Violent explosion, smoke and fire, damaged laboratory, debris
  flying, Victor thrown backwards shielding his face, camera shaking.
- **3b:** Through the smoke a figure rises — polished silver mask, deep
  green hooded cloak, mask catching the firelight. Slow push-in on the
  mask reveal. (First Doom clip: I2V from `doom_reference.webp`.)

Narration: "उसकी पहचान बदल गई... उसका चेहरा छिप गया... लेकिन उसके भीतर की आग और भी भयानक हो गई।"

## Scene 4 — THE RISE OF DOOM (00:30–00:40)

Doctor Doom walks through a grand castle.

- **4a:** Natural walking, cloak physics, detailed metal reflections,
  camera tracking backward, robotic guards motionless along the walls,
  torchlight, cinematic lighting.
- **4b:** He continues down the hall, turns his head to survey it, armor
  reflecting torchlight, cloak swaying naturally, low-angle shot.

Narration: "अब वह विक्टर नहीं था... दुनिया उसे एक नए नाम से जानने वाली थी — DOOM."

## Scene 5 — THE POWER (00:40–00:50)

Doctor Doom demonstrates his power.

- **5a:** Natural arm movement, fingers opening, green energy gathering
  and swirling in his palm, environmental lighting changing, cloak lifting
  in the energy wind.
- **5b:** He thrusts his arm forward — a green energy blast strikes a
  stone pillar, which explodes into debris and dust, shockwave rippling
  outward, camera following the projectile.

Narration: "उसकी ताकत सिर्फ विज्ञान नहीं थी... उसमें तकनीक थी, जादू था, और सत्ता हासिल करने की अटूट भूख थी।"

## Scene 6 — THE FINAL REVEAL (00:50–01:00)

Doctor Doom stands on a castle balcony overlooking a fictional kingdom.

- **6a:** Cloak moving in the wind, city lights below, camera slowly
  approaching from behind.
- **6b:** He turns slowly toward the camera, silver mask illuminated by
  green light, lightning flashing behind the castle, extreme close-up of
  the mask. Cut to black.

Final title card:

```
VICTOR VON DOOM
THE RISE OF DOOM
```

Narration: "दुनिया उसे खलनायक कह सकती है... लेकिन उसकी कहानी अभी खत्म नहीं हुई। यह सिर्फ शुरुआत है।"

## Acceptance (per clip, before assembly)

1. Is the character genuinely moving (not a still with camera motion)?
2. Are hands/arms natural? Does the cloak move?
3. Is the character recognisably the same as the reference?
4. Is the camera movement real? Is the environment animated?
5. Are the VFX (sparks, smoke, energy, debris) convincing?
6. Is the clip exactly 5 s / 121 frames at 1280×704, 24 fps?

Reject weak clips when quota permits regeneration. Do not waste GPU quota
on repeated blind retries — change one variable at a time (prompt, then
seed) and record what changed.
