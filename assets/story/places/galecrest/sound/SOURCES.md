# Galecrest's sounds: where they come from

Every file here is made by `make_gale_sounds.py` (beside this file) from numpy noise and tones,
with the shared helpers of `scripts/story/sound/make_sounds.py`. No recordings, no downloads, no samples.

| File | What | Loop |
|---|---|---|
| crowd-roar.ogg | the far grandstand's crowd swelling and falling, 6 s | no |
| engine-pass.ogg | a race car going by with a doppler sweep, 2.4 s | no |
| train.ogg | a two-tone crossing bell and a low soft horn, 4.2 s | no |
| thunder.ogg | a long, low, far rumble, 5 s | no |
| neon-hum.ogg | a quiet 120 Hz hum with a little crackle | yes |
| busker.ogg | plucked chords (G C D G) | yes |
| creak-back.ogg | Dot's windpump turning backwards: low, rough groans | yes |
| creak-ahead.ogg | Dot's windpump turning the right way: smooth creaks | yes |
| cave-drip.ogg | drips with an echo | yes |
| turbine.ogg | a slow whoosh | yes |
| crowd-far.ogg | crowd-roar once in 55 s of silence (the kit's ambient sounds only loop) | yes |
| engine-far.ogg | engine-pass twice in 37 s | yes |
| train-far.ogg | train once in 97 s | yes |
| thunder-far.ogg | thunder once in 83 s | yes |

`../place.gd` plays the loops. The game does not play the one-shots by themselves: they are what the `-far` loops are
made of. Nothing plays `creak-ahead.ogg`. The ground's pictures (`../textures/ground-*.png`) are made by
`../textures/make_ground.py` with PIL and numpy, also from scratch.
