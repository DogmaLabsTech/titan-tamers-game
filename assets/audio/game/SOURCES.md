# The game's music and sounds: where they come from

Every file here is self-made: the tunes are written as notes in `scripts/game/sound/make_music.py`, and every
instrument and drum is synthesised there from sine waves and noise with numpy (no recordings, no samples, no
downloads, no copied melodies), then encoded to Ogg Vorbis (32 kHz; music stereo, sounds mono) with ffmpeg. Made
for this game; free to use, no outside licence applies.
Rebuild: `python3 scripts/game/sound/make_music.py` (fixed seed; `--only <name> ...` for some files, `--only cries` for
the cries). Check: `python3 scripts/game/sound/make_music.py --check`
(every loop joins with no click, nothing reaches 0 dB, the music is equally loud, all under 12 MB; also run by
`tests/test_tools.py`). Played by the Audio autoload (`scripts/game/audio.gd`).

## Music (loops, played on the Music bus)

| File | Where it plays | What | Licence |
|---|---|---|---|
| `title.ogg` | the menu, Titan-dex, Rip a Pack, Multiplayer, Upload | 65 s, F major, 88 bpm: a gentle bell tune, then flute, strings, soft drums | self-made |
| `town.ogg` | Story Mode's town and its buildings (Hearthfield's; a place's own below) | 69 s, G major, 112 bpm, swung: flute, marimba and a toy lead over a bouncing bass | self-made |
| `wild.ogg` | the wild area (Hearthfield's) | 64 s, D major, 120 bpm: a skipping march with a soft horn in the middle | self-made |
| `fight.ogg` | a wild fight (kicks in at the VERSUS slam) | 53 s, E minor to G major, 144 bpm: a driving but friendly battle tune | self-made |
| `gym.ogg` | a gym leader's or another trainer's fight | 51 s, C minor to E flat major, 152 bpm: bolder, with horns and bigger drums | self-made |
| `villain.ogg` | a trainer fight against Hackeen, Hackerlord or Darklord (their name, or their titan in the team) | 55 s, D minor, 104 bpm: sneaky tiptoe plucks and a walking bass, silly not scary | self-made |
| `ending.ogg` | the story's ending and the credits | 72 s, C major, 80 bpm: warm and slow, strings and horn | self-made |
| `forge.ogg` | Cinder Hollow's town | 58 s, B flat major, 100 bpm: warm, steady and a little proud, horn and bell over anvil-like bells and a hammer beat | self-made |
| `forge_wild.ogg` | Cinder Hollow's wild area | 51 s, G minor to B flat, 112 bpm: the forge tune's march, horn and toy lead | self-made |
| `forge_room.ogg` | Cinder Hollow's buildings | 48 s, B flat major, 80 bpm: the forge tune softly, bell and flute, no drums to start | self-made |
| `river.ogg` | Shellport's town | 55 s, D major, 104 bpm with a lilt: light folk, flute, plucks and a wooden thumb piano, water dripping | self-made |
| `river_wild.ogg` | Shellport's wild area | 48 s, D major, 120 bpm: the river tune skipping along | self-made |
| `river_room.ogg` | Shellport's buildings | 48 s, D major, 80 bpm: the river tune quietly, thumb piano and flute, no drums | self-made |
| `thunder.ogg` | Galecrest's town | 58 s, A major, 132 bpm: bright and driving, a country twang over a train's pulse | self-made |
| `thunder_wild.ogg` | Galecrest's wild area | 53 s, A major, 144 bpm: the thunder tune faster, toy lead and horn | self-made |
| `thunder_room.ogg` | Galecrest's buildings | 46 s, A major, 84 bpm: the thunder tune laid back, twang and flute | self-made |

## Jingles (once, over the music, which ducks under them)

| File | When | Licence |
|---|---|---|
| `win.ogg` | a fight is won | self-made |
| `caught.ogg` | a titan is caught | self-made |
| `level_up.ogg` | a titan grows a level | self-made |
| `evolve.ogg` | a titan evolves | self-made |
| `badge.ogg` | a gym badge is won | self-made |

## Sounds (Sfx bus)

| File | What | Licence |
|---|---|---|
| `hit.ogg` | a thump and a smack | self-made |
| `super_hit.ogg` | a bigger hit with a crack and a sparkle (a strong-type move) | self-made |
| `weak_hit.ogg` | a soft, muffled thud (a weak-type move) | self-made |
| `guard.ogg` | a shield's ringing clang (guarding, and a guarded hit) | self-made |
| `heal.ogg` | four rising chimes and a shimmer | self-made |
| `dodge.ogg` | a quick whoosh | self-made |
| `faint.ogg` | a falling, wobbly tone | self-made |
| `throw.ogg` | the Tamer Ball leaves: a whoosh that rises and thins out as it flies off | self-made |
| `ball_rock.ogg` | the ball's knock, solid with the crystal ringing in it, as it hits, lands and rocks (pitched by moment) | self-made |
| `ball_open.ogg` | the ball springs open and the titan streams in: a click and a shimmer drawn up and in | self-made |
| `ball_shut.ogg` | the ball snaps shut round the titan: two quick clicks and a ring | self-made |
| `break_free.ogg` | the ball bursts open: a pop, a rush of air, glassy bits tinkling down | self-made |
| `button.ogg` | a soft click (every button but the menu's own, its cards) | self-made |
| `text_blip.ogg` | a tiny tick for each new line of text | self-made |
| `entrance.ogg` | a titan bursts in: a rushing whoosh rising into a boom | self-made |
| `versus.ogg` | the VERSUS slam: a deep boom, a metal clang and a crack | self-made |
| `super_sting.ogg` | super effective!: a bright rising horn stab and a sparkle (played with `super_hit`) | self-made |
| `power_move.ogg` | a power move's cutscene: a rising hum and rush that bursts in a flash | self-made |
| `heartbeat.ogg` | one beat of the catch game: lub-dub | self-made |
| `beat_good.ogg` | a tap right on the beat: a bright pop and chime | self-made |
| `beat_miss.ogg` | a tap off the beat: a soft low bonk | self-made |
| `catch_lock.ogg` | the ball clicks shut on a caught titan: a double click and a sparkle that runs up with its hop | self-made |
| `shout.ogg` | a tamer's battle shout: a bright rising "hup!" | self-made |
| `villain_laugh.ogg` | a villain's laugh: three falling, buzzing "ha"s (silly, not scary) | self-made |

## Battle cries (`cries/<titan id>.ogg`, Sfx bus)

One for every titan in `data/titans.json`, made by `scripts/game/sound/cries.py` (called by `make_music.py`): a voice of
harmonics sweeping a pitch curve through two mouth resonances, so it sounds like a shout. A family (one evolution line)
shares its vowel, curve and pitch; each stage is deeper and longer, with a low voice and breath under the big ones;
fire crackles, water wobbles and bubbles, nature breathes, storm buzzes with a zap, cosmic shimmers; the villains
(Hackeen, Hackerlord, Darklord) stutter like a broken radio. The titan's id seeds the rest, so it always sounds the
same. 0.5 to 1.5 s each, about 0.5 MB together. Played by `FightSound.cry(titan_id)`. Self-made, no licence applies.
