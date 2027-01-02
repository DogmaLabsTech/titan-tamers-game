# Clothes
The clothing shop, and hats and colours for the hero, all modelled and painted by our own scripts: no downloaded models, pictures or photos.
- `blender/hat_kit.py` the kit, `blender/hats/<name>.py` one hat each, `blender/build_hats.py` builds them into `assets/clothes/hats`. `Fit` in the kit brings a hat onto his head: rim at the top of the brows, close all round.
- Other colours: `COLOURS` in a hat's file, painted into `assets/clothes/hats/colours/<hat>--<colour>.jpg`; `<hat>--<colour>` is what HatFit.wear() takes.
- `hat_fit.gd` puts a hat on the hero and shapes the hair to it (tucked in, the fringe drawn up; his own hair is back when it comes off), whatever the hero's model, as long as the head stays where it is.
- `blender/build_hoodie.py` the hoodie and the jacket (`star-jacket`), cut from the hero's own shirt, into `assets/clothes/tops`; `$HOODIE_LOOK` paints another colour (`colours/<top>--<colour>.jpg`). Run all six again for a new `tamer.glb`.
- `top_fit.gd` puts one on over his shirt, as a second surface of his own mesh. With a hat, always through `TopFit.outfit()` or `HeroClothes.dress()`: the order counts.
- `hat_arms.gd` leads his raised arms round a wide brim (HatFit adds it).
- `tests/clothes/test_hats.gd` checks all of it: nothing sticks out of a hat, no arm goes through one.
- Pictures: `tests/clothes/hat_view.gd`, `hat_scene.gd`, `top_view.gd` (how to run: their first lines).

## The shop
- `clothes_door.gd` the wagon in the town, `clothes_shop.gd` the screen (`scenes/clothes/build_clothes.gd` builds its scene), `clothes_stage.gd` the room, the hero and the mirror, `clothes_tile.gd` a card.
- `clothes_list.gd` what is sold and for how much, `wardrobe.gd` what is the player's and what he wears (in the save), `hero_clothes.gd` puts it on him.
- A new hat: build it, add it to `WARES` and `HAT_COLOURS`. A new hoodie or jacket: build it, one line in `WARES`. A new colour for his clothes: one line in `WARES`. Then `take_ware_pictures.gd` for its cards (`assets/clothes/pictures`), and import. Ids are written in saves: never change one.
- `blender/build_outfit_mask.py` which part of the hero's paint is shirt, stripe, trousers, shoe, bag, strap or bedroll (`assets/clothes/outfit`): again whenever `tamer.glb` is built anew.
- `blender/build_shop_wagon.py` the wagon, `assets/clothes/shop-wagon.glb`; `tests/clothes/wagon_view.gd` takes its picture.
- `blender/build_shop_room.py` (its kit: `shop_kit.py`) the shop's inside, `assets/clothes/shop-room.glb`; `tests/clothes/room_view.gd` takes its picture.
- Tests: `test_tops.gd` (hoodies and jackets on him), `test_wardrobe.gd` (saves), `test_clothes_shop.gd` (the screen), `test_clothes_door.gd` (the town).
