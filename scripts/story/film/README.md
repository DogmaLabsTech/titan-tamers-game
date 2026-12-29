# The opening's film

The 69 seconds a new player sees after typing the hero's name: a star falls and breaks into the five crests, yesterday's
graduation, how titans are befriended, caught and matched, the five gyms, and the hero waking up at home. Every picture is
drawn here from the game's own models with Blender's Cycles.

The game plays `assets/story/opening/opening.ogv` (`OpeningFilm`) and draws the words over it from `film` in
`data/story/opening.json`, so the hero's name is the player's own.

## What you need
- Python 3.13 with `bpy` (Blender 5.2 as a package), `numpy`, `scipy`, `OpenEXR`, `Pillow`, `mido`
- `ffmpeg` with libtheora and libvorbis, `fluidsynth`, and the FluidR3 GM sound font at `/usr/share/sounds/sf2/FluidR3_GM.sf2`
- A folder for the pictures: `FILM_WORK` (default `~/titan-film`). It grows to about 2 GB and never goes in the repository.

## Making it
Run everything from this folder.

1. `python3 sky.py` makes the night sky; `python3 horizon.py` writes the island shot's camera and `python3 backdrop.py` the battles' sky (both used by the finish).
2. `python3 shot1.py --keep --pct 62 --spp 9`, and the same for the others. Each picture is one file, so a stopped run goes on
   where it was. About 20 seconds a picture on four cores, and up to 10 GB of memory, so one shot at a time.
   To try a change: `python3 shot9.py --frames 40,120 --pct 33 --out /tmp/look`.
3. `python3 sound_star.py`, then `python3 sound.py`: the music and sound, into `snd/film.wav`.
4. `python3 edit.py film.mp4`: the finish (glow, colour, cuts, dissolves) and a copy with the words in it, to watch.
5. The game's copy, without words:
   `ffmpeg -framerate 24 -i $FILM_WORK/frames/clean/%04d.png -i $FILM_WORK/snd/film.wav -vf hqdn3d=1.5:1.2:3:3,scale=1280:720 -pix_fmt yuv420p
   -c:v libtheora -q:v 7 -g 96 -c:a libvorbis -q:a 6 -shortest ../../../assets/story/opening/opening.ogv`, then an import.

## Which file is what
| File | What |
|---|---|
| `kit.py` | the scene, camera, light, a titan with bones that can be posed, `run()` |
| `place.py` | where the game's files and the work folder are |
| `people.py`, `square.py`, `fx.py` | faces and bodies; the town square; sparks, rings, lightning, the Tamer Ball |
| `hero.py` | the hero (shots 7, 9 and 11): the game's own model and face shapes, so the hero looks the same as in play; striped pyjamas for bed |
| `professor.py` | the professor (shots 5 and 10): the game's grown man with a face, hair, beard and glasses of their own |
| `plants.py`, `land.py`, `air.py`, `crest.py`, `sky.py` | grass and fur; sea and island; clouds and trails; the crests; the night sky |
| `shot1.py` to `shot4.py` | the falling star, the island, the five crests |
| `shot5.py`, `shot10.py`, `shot6.py`, `shotg.py` | the graduation, the professor (first and last words), the class, a titan growing |
| `shot7.py`, `shot8.py`, `shot9.py` | the catch, the four matchups, the gyms and the summit |
| `shot11.py` | waking up at home |
| `post.py`, `horizon.py`, `backdrop.py` | glow and colour; the haze where sea meets sky; the ends of the battles' painted sky |
| `voice.py` | lays spoken lines over the finished sound, line by line, with the music softer under them |
| `edit.py` | the order and length of the cuts (`CUTS`), the colour of each shot (`LOOK`) |

No two pictures in a row may be exactly the same (a flash of pure white, for one): the encoder leaves the second one out, and the
picture after it can then show at the wrong moment. Let a white flash fade by a hair instead of standing still.

When a cut changes length, move the words in `data/story/opening.json` and the times at the top of `sound.py` with it.
