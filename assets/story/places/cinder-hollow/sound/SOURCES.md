# Cinder Hollow's own sounds: where they come from

Every file here is self-made: synthesised from noise and sine waves with numpy by `make_sounds.py` beside this
file (it borrows the helpers of `scripts/story/sound/make_sounds.py`), then encoded to Ogg Vorbis (mono, 32 kHz)
with ffmpeg. No recordings, no downloads. Made for this game; free to
use, no outside licence applies. Rebuild: `python3 assets/story/places/cinder-hollow/sound/make_sounds.py` (fixed seed).

| File | What | Where it plays |
|---|---|---|
| `mill-hum.ogg` | loop, 8 s: a low machine hum with a slow hammer thump every 2 s | near the Mill Works and the Forge Gym |
| `music-box.ogg` | loop, 12 s: the town tune's first phrase (TOWN_A in `scripts/game/sound/make_music.py`) as a tinkly music box | Carousel Green |
| `fire-crackle.ogg` | loop, 6 s: a soft flame roar with crackles and pops | the braziers and the gym's door |
| `train-far.ogg` | loop, 75 s: a 4.2 s two-note steam whistle and three chuffs once, then quiet | the south edge, by the parked engine: the train once every 75 s |
