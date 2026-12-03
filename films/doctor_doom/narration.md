# Narration — VICTOR VON DOOM: THE RISE OF DOOM

Language: Hindi. Six lines, one per scene, each ~8–10 s, timed to its
scene window. Narration is generated in separate scene-aligned segments
and placed at the scene start times during assembly.

> **Status: NOT GENERATED in Phase 2.** The lines below are the script
> only. Generation happens in Phase 11.

## The six lines (verbatim from the brief)

| Scene | Window | Hindi line |
|---|---|---|
| 1 | 00:00–00:10 | कभी वह सिर्फ एक इंसान था... एक ऐसा इंसान, जिसकी महत्वाकांक्षा उसकी प्रतिभा से भी बड़ी थी। |
| 2 | 00:10–00:20 | लेकिन शक्ति की तलाश में उसने एक ऐसी सीमा पार कर दी... जहाँ से वापसी संभव नहीं थी। |
| 3 | 00:20–00:30 | उसकी पहचान बदल गई... उसका चेहरा छिप गया... लेकिन उसके भीतर की आग और भी भयानक हो गई। |
| 4 | 00:30–00:40 | अब वह विक्टर नहीं था... दुनिया उसे एक नए नाम से जानने वाली थी — DOOM. |
| 5 | 00:40–00:50 | उसकी ताकत सिर्फ विज्ञान नहीं थी... उसमें तकनीक थी, जादू था, और सत्ता हासिल करने की अटूट भूख थी। |
| 6 | 00:50–01:00 | दुनिया उसे खलनायक कह सकती है... लेकिन उसकी कहानी अभी खत्म नहीं हुई। यह सिर्फ शुरुआत है। |

## Voice

- Mature Indian male, natural Hindi pronunciation, medium-low pitch.
- Deep, controlled voice; natural breathing; human pauses; emotional
  variation; clear diction; cinematic authority.
- Not excessively bass-heavy, not robotic, not monotonous, not artificially
  distorted.

## TTS plan (Phase 11)

**Primary — the existing proven path (Magnus voice).** Already used for
the 5-minute film (7 Hindi MP3s, deep regal male voice, verbatim script).
It is proven and sounds right; keep it for this film.

**Fallback — Kokoro-82M (₹0, local).** Apache 2.0, Hindi voices
(`hf_alpha`, `hf_beta`, `hm_omega`, `hm_psi`), ~330 MB, runs on CPU
(24 kHz output). Quality in Hindi is **unverified until a sample is heard**
— generate one line, listen, and only switch if it sounds cinematic.
Do NOT run TTS on the Kaggle GPU (it wastes GPU quota); run it on the
Muse VM CPU during assembly. Piper (`hi_IN`: `pratham`, `rohan`,
`priyamvada`) is a second fallback — more synthetic, per-voice licences.

If the Hindi voice sounds unnatural, do not silently accept it: record
the problem, try the next option, and report what was used.

## Output

Scene-aligned WAV/MP3 segments in `audio/narration/` (gitignored), named
`scene1-narration.mp3` … `scene6-narration.mp3`, placed at 0, 10, 20, 30,
40, 50 s in the final mix. Narration must stay clear: music and effects
sit ~30 dB below it (see `sound_design.md`).
