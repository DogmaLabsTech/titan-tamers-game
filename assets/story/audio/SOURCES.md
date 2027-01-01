# Story Mode sounds: where they come from

Every file here is self-made: synthesised from noise and tones with numpy by
`scripts/story/sound/make_sounds.py` (no recordings, no downloads), then encoded to Ogg Vorbis (mono, 32 kHz)
with ffmpeg. Made for this game; free to use, no outside licence applies.
Rebuild: `python3 scripts/story/sound/make_sounds.py --out assets/story/audio` (fixed seed).

| File | What | Source | Licence |
|---|---|---|---|
| `step-grass-1..4.ogg` | a soft swish with a few crackles (footstep on grass) | self-made (`step_grass`) | self-made |
| `step-cobble-1..4.ogg` | a hard heel tap on stone | self-made (`step_cobble`) | self-made |
| `step-dirt-1..4.ogg` | a dull thud with grit | self-made (`step_dirt`) | self-made |
| `step-wood-1..4.ogg` | a hollow knock on a plank (porch step) | self-made (`step_wood`) | self-made |
| `step-wet.ogg` | a slap and a few drops over a wet step | self-made (`step_wet`) | self-made |
| `step-snow.ogg` | the snow packing down under a shoe | self-made (`step_snow`) | self-made |
| `tyre-grass.ogg` | loop, 2 s: tyres swishing over grass | self-made (`tyre_loop`) | self-made |
| `tyre-cobble.ogg` | loop, 2 s: tyres drumming over cobbles | self-made (`tyre_loop`) | self-made |
| `tyre-dirt.ogg` | loop, 2 s: tyres crunching on dirt | self-made (`tyre_loop`) | self-made |
| `tyre-wood.ogg` | loop, 2 s: tyres over evenly spaced planks | self-made (`tyre_loop`) | self-made |
| `freewheel.ogg` | loop, 1 s: the freewheel's ticks while coasting | self-made (`freewheel`) | self-made |
| `bell.ogg` | the bike bell, two rings | self-made (`bell`) | self-made |
| `birds.ogg` | loop, 12 s: calls, trills and whistles over a faint hiss | self-made (`birds`) | self-made |
| `wind.ogg` | loop, 8 s: a soft whoosh (loudness follows TownWind's gusts in the game) | self-made (`wind`) | self-made |
| `water.ogg` | loop, 6 s: lapping water with small bubbles (the pond) | self-made (`water`) | self-made |
| `river.ogg` | loop, 6 s: running water, a rushing bed with gurgles and small splashes (near the river) | self-made (`river`) | self-made |
| `leaves.ogg` | loop, 6 s: rustling leaves (near trees) | self-made (`leaves`) | self-made |
| `door-open.ogg` | a latch click and a hinge creak | self-made (`door_open`) | self-made |
| `door-shut.ogg` | a soft thud and a latch click | self-made (`door_shut`) | self-made |
| `gate-open.ogg` | an iron clank and a long, low creak | self-made (`gate_open`) | self-made |
| `train-horn.ogg` | a far train horn: a two-note chord of detuned saws, swelling, a second short blast (Hearthfield) | self-made (`train_horn`) | self-made |
| `crossing-bell.ogg` | the level crossing's steady ding-ding | self-made (`crossing_bell`) | self-made |
| `tower-chime.ogg` | the clock tower's four soft bell notes | self-made (`tower_chime`) | self-made |
| `market.ogg` | loop, 10 s: a market murmur, pink noise with soft wordless voice blips | self-made (`market`) | self-made |
| `porch.ogg` | loop, 12 s: a porch swing's slow creak and a few pentatonic wind chimes | self-made (`porch`) | self-made |
| `peepers.ogg` | loop, 8 s: spring peepers, high rising chirps in clusters (the lake in the evening) | self-made (`peepers`) | self-made |
| `rain.ogg` | loop, 12 s: a steady shower, near drops pattering, a plop in a puddle now and then (Weather) | self-made (`rain`) | self-made |
| `snow.ogg` | loop, 12 s: the hush of falling snow, a faint glint of ice (Weather) | self-made (`snow`) | self-made |
