# Menu art

The main menu's scene layers and its five mode pictures, all rendered in headless Blender from the game's own models:
the tamer (`assets/story/tamer/tamer.glb`), the titans (`assets/titans/*.glb`), the town pieces, trees and plants
(`assets/story/`). The Rip a Pack picture also uses the shop's wrapper and card back
(`assets/pack/silver-crest.png`, `card-back.png`): render it again when those change. The script only poses, places
and lights them; it never changes a model.

## Rebuild
From the repo root (headless, about a minute and a half):

```sh
blender -b --factory-startup --python-exit-code 1 -P scripts/menu/blender/build_menu_scene.py -- \
    --out assets/menu --work <scratch folder>
```

`--part scene` or `--part modes` renders only that half; `--part modes --only story` one mode picture;
`--part scene --preview` lays the scene's layers together into `<work>/preview.webp` (without touching
`assets/menu/`) to check the picture.
The script prints where each layer sits in the painting (`@@JSON@@`); put those places in `LAYERS` in
`scenes/menu/build_menu.gd`, then rebuild the menu scene (`godot --headless --script scenes/menu/build_menu.gd`).

## Files
- `sky.webp`: the sunset sky (1280x720: soft, so smaller is enough).
- `cloud.webp`: one cloud; three copies, sized and turned differently, drift across the sky.
- `city.webp`: the far town (the game's houses, repeated and varied, with lit windows; town gates; trees) and the
  hills behind it. Its windows twinkle (`scenes/menu/twinkle.gdshader`).
- `hill.webp`: the near hill: grass, flowers, rocks, the path and a fence, with the tamer's and titan's shadows.
- `heroes.webp`: the tamer (idle_look move) and Diamondknite (idle move), seen from behind, looking at the town.
- `leaves-top.webp`, `leaves-bottom.webp`: a tree's crown in the top-right corner and a bush in the bottom-left.
- `mode-story.webp`, `mode-dex.webp`, `mode-pack.webp`, `mode-multiplayer.webp`, `mode-upload.webp`: the mode cards'
  pictures (512x512, rendered at 1024x1024). The card shows only rows about 85 to 427 of each (the card's size,
  `CARD_SIZE` in `scripts/menu/menu.gd`, and its border and name strip, `CARD_BORDER` and `NAME_HEIGHT` in
  `scenes/menu/build_menu.gd`): frame the pictures for that band.
  - `mode-story.webp`: the tamer walking up the path into town, the card shop on the left, the Medical Center on the
    right, home and the gym between and behind them (`assets/story/buildings/*/outside.glb`, in their game colours),
    with a lamp post and flower beds. Render it again when those buildings change.

The painting is 1920x1080. Every layer is rendered 10 % taller below it, so the menu can raise the painting without a
gap opening under the hill.
