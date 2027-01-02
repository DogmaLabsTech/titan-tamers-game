# Credits and licences

Where everything in the game comes from. Whoever adds something made elsewhere adds a line here in the same pull request.

What you may do with this repository is in `NOTICE.md`. The things under "Made elsewhere" keep their own terms.

## Made elsewhere

| What | Where | From | Terms |
|---|---|---|---|
| Inter (font) | `assets/ui/fonts/` | The Inter Project Authors | SIL Open Font License 1.1, kept beside it in `inter-license.txt` |
| The tamer's body moves | baked into `assets/story/tamer/tamer.glb`, and fitted to the townspeople in `assets/story/folk/` | Mixamo (Adobe) | free to use inside games; the raw files may not be passed on |
| The opening film's orchestra | baked into `assets/story/opening/opening.ogv` | the FluidR3 GM sound font by Frank Wen | MIT |
| The tamer's base shape (head, shirt, joggers, shoes) | in `assets/story/tamer/tamer.glb` | made with Tripo Studio, an AI tool, then remodelled and painted for this game | the base model itself is not in this repository |
| Seven titans (Splashfin, Thornbeast, Tsunamaw, Blazehound, Zaplet, Grovecolossus, Emberclaw) and Sparkit's colours, eyes, whiskers, smile and static; the seven items; the card shop, binder and gem pictures | `assets/titans/`, `assets/items/`, `assets/pack/`, and their scripts in the `blender/` and `art/` folders under `scripts/` | made by mAgNiFiCeNtTaCo (GitHub) and sent in for this game | see "If you send in work" in `NOTICE.md` |
| The titan that walks with you, opening 1, 3, 5 or 10 packs, the Tamer's album, the comfort switches, the rematches, sorting the Titan-dex and the card binder, the lighting, the ball-shaped screen change, the rain and snow, the fusion mixes Lilybob and Galeshark | their scripts and tests under `scripts/` and `tests/` | made by mAgNiFiCeNtTaCo (GitHub) and sent in for this game, with changes of our own | see "If you send in work" in `NOTICE.md` |
| The cover picture in `README.md` | `docs/media/hero.jpg` | drawn by OpenAI's GPT-6.3 Astra from a picture of the game's own models; an illustration, not a screenshot | made for this game; it is not part of the game or its downloads |
| Four pictures in `README.md` | `docs/media/readme/` | made with Kling AI from pictures of the game's own models | not for business use, and Kling's mark stays on them; they are not part of the game or its downloads |
| Godot Engine 4.7 | runs the game; not in this repository | Godot Engine contributors | MIT; every download carries its licence text (`tools/make_release.sh`) |

## Made for this game

| What | How | Written down in |
|---|---|---|
| Music, jingles, cries, fight sounds | from code, no recordings or samples | `assets/audio/game/SOURCES.md` |
| Glim's voice in the Titan-dex | spoken by Kokoro v1.0 (hexgrad), an open speech model, Apache License 2.0 | `assets/dex/guide/SOURCES.md` |
| The voices of the people in the story | spoken by the same model, each a mix of its own voices | `assets/story/voice/SOURCES.md` |
| Story Mode sounds | from code | `assets/story/audio/SOURCES.md`, and `sound/SOURCES.md` in two of the places |
| Models: titans, people, buildings, props, items | Blender scripts in this repository | `docs/how-it-works.md`, `assets/titans/README.md` |
| Painted ground, map, dex and effect pictures | Python scripts in this repository | `docs/how-it-works.md` |
| The opening film | drawn by the scripts in `scripts/story/film/` from the game's own models | `scripts/story/film/README.md` |
| The game's icon | the game's own Tamer Ball model on a painted sky | `assets/icon/` |
| The pack's card back and silver crest | `scripts/pack/art/render.py` | the script |

The card art of the 39 titans in `data/titans.json`, in `assets/cards/` (fronts, backs and cut-outs): drawn by Benson, then polished and cleaned
up with Codex, an AI tool. The 3D models were made after the art. The drawings themselves are not in this repository.
`from_drawing` in `data/titans.json` is a mark the game uses on nine of them (the Titan-dex's "Began as a drawing" line);
it does not say who drew the others.
The ten titans in `data/new_titans.json` and the eight of the Fusion Lab have cards painted by a script from their own 3D models
(`scripts/fusion/paint_cards.py`).

## Stand-ins
Some pieces are plain stand-ins, made by scripts in this repository until better ones are made. A new one goes in under
the same name; no code changes.

| What | Where | The stand-in |
|---|---|---|
| The shopkeeper: portrait, full picture, shadow | `assets/pack/benny.webp`, `benny-shop.webp`, `benny-shadow.png` | drawn by `scripts/pack/art/draw_shopkeeper.py` |
| Menu, pack and element sounds | `assets/audio/`: `flip`, `charge`, `rip`, `sting`, `super`, `nature`, `water`, `fire`, `storm` (`.mp3`) | made by `scripts/game/sound/make_menu_sounds.py` |
| Two short tunes | `assets/audio/music/drumroll.mp3`, `fanfare.mp3` | the same script |
| Fight backdrops | `assets/backdrops/battle-*.webp` | the game's own painted places (`assets/game/team/place_*.webp`) |
| The older models of the look test | `assets/titans/compare/*-old.glb` | plain block-outs, `scripts/titans/blender/build_block_outs.py` |

## In the game
The credits the player sees are in `data/story/credits.json`. The full licence texts of Godot, the parts it is made of
and the Inter font are in `Licences.txt`, in every download.
