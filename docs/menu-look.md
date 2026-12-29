# The pause menu's look

Hand-cut, hand-painted paper over the stopped world, out of focus and in a warm light, with real 3D models as pictures. The first page, the bag and the pages
to pick from are made of it; every other page gets the theme by itself and builds on the same pieces. All of it is in
`scripts/game/` and `assets/game/menu/`.

| Piece | What it is | Use |
|---|---|---|
| `MenuLook` | colours, the theme, paper cards, pills, words, motion, sounds | `MenuLook.card("Name")`, `ink()` on paper, `light()` on the blue, `rounded()` for a name or a heading, `paper("sun")`, `pill()`, `section()`, `sparkle()`, `float_words()`, `toss()`, `sound(self, "page")` |
| `MenuTile` | a card to press: a picture in a small painted scene, a name, a line, a count, a level, a health bar | `MenuTile.make("Bag", "pack", colour, "Bag", "8 things")`, `show_titan(species)`, `show_level(n)`, `show_count(n)`, `show_meter(now, after)`, `show_asleep(true)`, `lock(true)`, `pin(icon)`, `chosen`, signal `looked_at` |
| `MenuIcon` | any item or menu model as a picture, drawn once; `lively(true)` moves it | `MenuIcon.make("potion", 120)` |
| `MenuPortrait` | a titan's head and shoulders, or all of it, taken from its 3D model | `MenuPortrait.make(fighter.species)`, `make(species, true)` for head to feet, `hop()`, `cheer()` (it was given something), `sleep(true)` |
| `TitanLids` | closes a titan's eyes for its picture: asleep, or happily | inside `PortraitTaker`; a titan whose eyes are not like the others' goes in `NEVER` |
| `PortraitTaker` | takes those pictures, one at a time, and keeps them | `MenuPortrait.prepare(node, titans)` ahead of time (the menu does it for the team), so no picture comes late |
| `MenuStage` | the big moving picture; a finger or the mouse turns it, a tap makes it jump | `show_item(id, colour)`, `show_titan(species)`, `celebrate()`, `pour(more_left, onto, flows)` (a bottle flies to `onto` and runs out over it), `mouth()` |
| `MenuStream` | a potion running from its bottle: a round stream that ends in a soft glow | `MenuStream.pour(page, mouth, target, colour)` (`mouth`: a function that says where it is now) |
| `MenuBottle` | a potion's model taken apart: its liquid and its cork, so it can be poured (the liquid lies level however it is tipped) or empty | inside the stage and the icons |
| `MenuScene` | the painted place behind a picture: a meadow, a sandy clearing under a wide sky, a gym's stage, a table in a small room (study, library, hobby, workshop) | inside the two above; `paint(kind)`, `tint()`, `grey()` |
| `MenuMeter` | a round health or XP bar, with an empty outline for what a potion would add | `show_share(now, after)`; `fill_to(to, seconds from now)` moves it there |
| `MenuHints` | the bottom line | made by the menu from a page's `acts()` and `tip()` |
| `MenuBackdrop` | the stopped world as a small still, out of focus | made by the menu |
| `MenuShelf` | keeps the menu's models and paintings loaded while the world plays | `shelf.keep(paths)`; a page with a new picture adds it in `PauseMenu._files()` |

## Rules

- **Words:** ink on paper (`MenuLook.ink`), cream on the blue (`MenuLook.light`). Never under 23 px at the 1366x1024 base.
  Short, kind and plain: young players read them.
- **Big words are round:** page titles, section heads and names go through `MenuLook.rounded()` (an edge in the letters' own colour).
  Small words stay as they are, which reads better.
- **One yellow for what is pressed:** a card, a button or a tab with sun yellow on it is picked or says "press me". The only other
  yellow is in words on the blue (the coins, what to do next, what just happened).
- **Colours** come from `PAGE_COLOURS`, the pockets' colours and the titan types. Deeper shades are made with a power, not a
  dimmer, so gold does not go muddy.
- **Greyed is still readable:** a card that cannot be used goes a little pale and says why; it still takes the highlight and a press.
- **A press by finger or mouse picks first:** the second press, or the big button, uses. Only the highlight picks as it moves (the
  mouse crosses other cards on its way to the button).
- **Long names** come down in size a little (`MenuTile.show_name`, `MenuLook.fit()`) and have a row of their own, so all of a titan's name can be read
  (twelve capitals too).
- **What happens is seen in order:** a pick is saved at once, but the numbers, the words and the sound wait until the potion lands.
- **Titans are 3D:** on a card too (`MenuPortrait`), never the pixel cut-outs, which are for a titan without a model.
  The Album uses them for its flat stickers (`HudArt.face`). Its own sticker goes on the card and tab too.
- **Gold, gems and glass** have the menu's own materials (`MenuIcon.SHINY`), put on by themselves by the `.blend` material's name.
  A badge that is not won yet is weathered stone (`MenuIcon.lock()`, `carve()`), its curtain never its own colour.
- **Things stand in their picture:** a shadow under them and, in a meadow, a few blades of grass before their feet (the picture's
  shader does both; `MenuScene.kind` says where it is).
- **Motion is short:** cards spring in (0.02 s apart) and whole pages slide: motion, never a see-through card. A page slides in from the side its tab is on, its picture flies from its card to its tab and back, the menu drops away in 0.2 s, a picked card grows 3 % and its model
  hops and rocks. Nothing blocks input while it moves, but for one page: "who gets it" (`PauseChoice`) takes no tap on a card in its
  first 0.35 s, so quick taps that opened it never give a potion away.
- **Room for the ring:** the highlight stands 7 px off a card, so leave 18 px between cards. Lists use `MenuLook.roomy_scroll()`:
  it cuts nothing off until it really has to scroll.
- **Cheap:** a still picture is drawn once. Only the picked card, the stage and what jumps draw each frame (`only_what_moves_is_drawn`
  in the test), and the world behind the menu is not drawn at all.

## A page

A page is a `Control` given to `PauseMenu.push(page, title)`. All of these are optional: `first_focus()` (what the highlight
starts on), `refresh()` (called when the page comes back), `cancel_step()` (true when it undid a step of its own), `acts()`
(`[["pick", "Use"], ["back", "Back"]]`, shown as the device's own buttons; call `menu.show_hints()` when they change) and
`tip()` (one sentence for touch and mouse).
A page with a tab is listed in `PauseMenu.TABS`; LB, RB, Q and E turn to the next one. (`SHOWN_TABS` has the Titan-dex too: a
screen of its own, so its tab leaves the menu and the turning goes past it.) `MenuLook.SOUNDS` is the one place that says
what each act sounds like.

## The paper and the paintings

`scripts/game/paint_menu_art.py` paints them (numpy, and ImageMagick to pack them): the places (`scene_<name>.webp`; their
see-through part says how much a card's own colour dyes the paint), the sheets of paper (`paper`, `bright`, `picked`, `chosen`, `sun`,
`sun_bright`, `off`, each with a `_down`; `MenuLook.paper()` cuts them so that the torn edge is never stretched) and the brush
stroke behind a section's name (`swash`). About a minute:

    python3 scripts/game/paint_menu_art.py assets/game/menu/painted [meadow|sky|stage|study|library|hobby|workshop|paper]

## The models

`scripts/game/blender/build_menu_icons.py` builds the pages' pictures (team, pack, map, dex, binder, gear, home), the grass patch a titan
stands on (knoll) and the five gyms' badges (one family, an outline and an emblem each), in the item models' family (`scripts/items/blender/item_kit.py`):

    blender -b --factory-startup --python-exit-code 1 -P scripts/game/blender/build_menu_icons.py -- --out assets/game/menu --blend-dir <scratch folder> [--only pack,map]

Pictures of every page: `tests/game/capture_pause.gd` (usage at its top; `--bag` for the first page and the bag only).
