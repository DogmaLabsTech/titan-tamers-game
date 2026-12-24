# How Titan Tamers works

For anyone who wants to build, run or change the game: every folder, how to run and check it, and how the models are
made. New here? Start with `CONTRIBUTING.md`. All paths are from the top of the repository.

Built with Godot 4.7 (GDScript, Mobile renderer). Models are made in Blender.

## Devices
It runs on three devices that play together: the **iPad** (touch, held sideways, 4:3 to 3:2), the **ROG Ally** (controller and
touch screen, 16:9) and the **PC** (mouse, keyboard, maybe a controller, 16:9). The layout stretches to fit 4:3 and
16:9 (`project.godot`, stretch aspect "expand"), and every screen works with touch, mouse, keyboard and controller.
On the iPad the game plays sideways only, either way round (`display/window/handheld/orientation`). Its three shapes are
in `GameTest.IPAD_SIZES`: 1366x1024 (13-inch), 1486x1024 (11-inch, Air) and 1560x1024 (mini); `tests/test_ipad_shapes.gd`
opens every screen in each. There Story Mode's prompts (Talk, Heal, Shop, Travel) stand at the right thumb, over the bike
button (`ThumbPlace`, `scripts/story/thumb_place.gd`), and stay at the bottom on the ROG and the PC.

## Folders
- `project.godot`: the game's settings, the autoloads and the input actions. `default_bus_layout.tres`: the audio
  buses (Music and Sfx, under Master).
- `scenes/`: scenes, each built by a `build_*.gd` script next to it
  (`godot --headless --script scenes/menu/build_menu.gd`). Never edited by hand.
  - `menu/`: the main menu (the first screen): an evening scene in moving layers and a row of mode cards, an
    opening and an intro (animation in `scripts/menu/menu.gd`; its shaders sit next to the builder).
  - `story/`: Story Mode, the first town and the wild area behind its gate, one scene (`build_story.gd`; where
    things stand is `scripts/story/town_layout.gd` and `scripts/story/wild_layout.gd`). The island's other places
    are not in the scene: they are built when the tamer travels there (see Travel below).
  - `dex/`: the Titan-dex. `multiplayer/`: the Multiplayer lobby. `pack/`: Rip a Pack.
  - `upload/`: Upload a Titan.
  - `titans/`: the titan showcase (`build_showcase.gd`: a plain block-out beside the finished Diamondknite; it can
    show any titan, beside its block-out where there is one) and the look test (`build_look_test.gd`: the tamer and
    Diamondknite, toon-shaded (`LookToon`), on ground and grass with trees, rocks and flowers (`LookProps`) under the
    style's light, `LookLight` in `scripts/titans/look_light.gd`; Story Mode and the fights reuse all three).
  - `build_theme.gd`: builds `assets/ui/game_theme.tres` from `scripts/core/theme.gd`.
- `scripts/`: the game code, one folder per section plus `menu/` and `core/`.
  - `core/`: the shared ground every section uses. Autoloads: `Router` (switch screens, Back), `Titans` (the titan
    data), `Save` (the save file), `Controls` (input and which device). Plus `GameTheme` (colours, font, buttons),
    `ScreenKit` (Back button, titles, backdrops), `SectionScreen` (base for a section's screen) and `SceneBuilder`
    (base for builders). In code reach an autoload with `GameRouter.of(self)`, `GameTitans.of(self)`,
    `GameSave.of(self)` or `GameInput.of(self)`; builders and tests cannot use the bare names.
  - `items/`: the item models' loader (`ItemModel`), the Tamer Ball's 3D throw (`BallThrow`, used by the fight)
    and their Blender builder (`blender/build_items.py`; see "Item models" below).
  - `game/`: the whole game's data and shared pieces, and its music and sound. `GameItems` (`game_items.gd`: the items,
    their prices and effects, and the card pack's price), `GameGyms` (`game_gyms.gd`: the five gyms' teams, badges
    and prizes), `GamePlaces` (`game_places.gd`: the island's places for the map, which are open (a place's road flag
    `road_<place>` or the badge before it), why a closed one is closed, the goal line, and the check of the save's
    `place` field), `PlaceMaps` (`place_maps.gd`: each other place's layout, look, wild titans and their levels, as
    data) and `ShopPanel` (`shop_panel.gd`: the shop's counter). The screens that show
    coins, items and badges: `ItemPicture` (`item_picture.gd`: an item's 3D model turning in a small picture of its
    own), `Purse` (`purse.gd`: the coins and balls as their models, counting when they change), `HealView`
    (`heal_view.gd`: the healer's team health bars) and `BadgeCard` (`badge_card.gd`: the badge screen). The pause menu:
    `PauseMenu` (`pause_menu.gd`) and its pages `pause_home.gd` (the first one), `pause_team.gd`, `pause_rename.gd`, `pause_bag.gd`,
    `pause_map.gd`, `pause_settings.gd`, `pause_controls.gd` and `pause_choice.gd` (a list to pick from), built from the shared look in
    `menu_*.gd` (`MenuLook`, `MenuTile`, `MenuIcon`, `MenuStage`...; `docs/menu-look.md`). The hero's name: `HeroName` (`hero_name.gd`: the save's `hero_name`
    field, "Tamer" when left blank) and `HeroNameScreen` (`hero_name_screen.gd`: where it is typed, at the start of a
    game, once in an older save, and from Settings). Sound: the autoload `Audio` (`GameAudio`, `audio.gd`: `music(name)`
    crossfades, `sfx(name)`, `jingle(name)` ducks the music; reach it with `GameAudio.of(self)`); it moves every
    other sound player onto the Sfx bus and makes buttons click (not the menu's own buttons, its cards). `GameSettings`
    (`game_settings.gd`): music volume, sound volume and text speed in `user://settings.json`, never the save; a
    broken file gives the defaults. `StoryMusic` (`story_music.gd`: town, rooms, wild) and `FightSound`
    (`fight_sound.gd`: the fight's music, which can wait for the VERSUS slam, every titan's own cry, the stings
    for the big moments, hits, heals, dodges, the ball, the jingles), each added by one call.
    The music and sounds are made by `sound/make_music.py`, the cries by `sound/cries.py` (see `assets/audio/game/SOURCES.md`).
- `data/titans.json`: every titan and move.
  `data/story/`: the story, one file per chapter (people, trainers, talks, goals, events, tips); its format is
  `data/story/README.md`.
- `assets/`: only files the game loads: `cards/` (titan card art, fronts and backs; cut-outs in `cut/`),
  `backdrops/`, `audio/` (`game/`: the game's music, jingles and fight sounds, all self-made, see its
  `SOURCES.md`), `ui/` (font and theme), `menu/` (the main menu's scene layers and mode pictures,
  rendered in Blender from the game's models by `scripts/menu/blender/build_menu_scene.py`),
  `titans/` (the 3D titans, `<id>.glb`, with their baked textures; `compare/` holds plain block-outs
  for the look test), `items/` (the item models: Tamer Ball, the four supplies, the coin, the first badge),
  and one folder per section (`story/`: the town pieces, `props/`, `wild/` (the wild area's props), `shaders/`,
  `audio/` (Story Mode's sounds, all self-made, see its `SOURCES.md`) and, in `story/tamer/`, the tamer;
  see Assets below).
- `tools/`: `write_input_map.gd` (input actions into `project.godot`), `capture.gd` (screenshots on a hidden screen),
  `normalize_scene.py` (used by the check to compare scenes), `make_release.sh` (the builds to download) and
  `licence_text.gd` (Godot's licence texts, for those builds).
- `docs/art-style.md`: the art style every model and scene aims for (shapes, texture, palette, light, grass,
  movement, budgets, do and don't pictures).
- `tests/`: `check.sh` (the automatic check; `check_parts.py` deals it out in parts and adds them up) and the tests:
  `test_*.gd` here and in each section's `tests/<section>/`, and `test_*.py` for the tools and for the check itself (on a made-up game, `check_kit.py`).

## Run
- Check: `tests/check.sh` (needs `godot` 4.7, `python3`, `git` and `flock` on PATH). It type-checks every
  script, runs every scene builder (and fails when a committed scene no longer matches its builder), starts the game, and runs every test.
  It takes over an hour, never opens the player's save, and works on uncommitted changes too. Only one runs at a time in one copy of the repo.
- The same check in parts, for a commit with nothing changed or added since (about 25 minutes each):
  `tests/check.sh --part 1/3`, `tests/check.sh --part 2/3` and `tests/check.sh --part 3/3`, then `tests/check.sh --add-up 3`.
  Only the last one says whether everything passed: it fails when a part is missing, failed or ran on another commit, when a
  file is not as committed, or when anything was not checked exactly once. Any number of parts up to 99 works. Run them in
  one copy of the repo, one after another or side by side, and leave its files alone meanwhile. After a failure that was
  not the code's ("stopped after 120 s" on a busy computer), that part alone can be run again.
- Play on this computer: `godot --path .`
- Builds to download (Windows, Mac and Linux, zipped, in `build/`): `tools/make_release.sh`. It needs Godot's export
  templates for 4.7. The settings are `export_presets.cfg`; the version is `config/version` in `project.godot`, and
  the Windows and Mac settings repeat it.
- Screenshot (on a hidden screen):
  `env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 --resolution 1920x1080 --fixed-fps 30 --script tools/capture.gd -- --out shot.png [--section dex] [--highlight]`

- Story Mode's walk, for a speed profile or a video: `tests/story/walk_tour.gd` (the town) and
  `tests/story/wild_tour.gd` (from the town through the gate, round the wild area and back; town and wild measured
  apart). How to run them is at their top.
  The moves videos (walk then run, and the bike ride with `-- --bike`): `tests/story/moves_tour.gd`, same way. Turn
  the frames into a video with `ffmpeg -framerate 30 -i <dir>/frame%08d.png -c:v libx264 -pix_fmt yuv420p out.mp4`.
  A Story Mode screenshot with the tamer at a chosen spot: `tests/story/capture_story.gd` (usage at its top).
  Stills of the whole outdoors in one run (the game camera at thirteen spots and close-ups of the paths, hedges,
  props, the four buildings' fronts, the gate, the water, the log, the cliff and the sky):
  `tests/story/outdoor_stills.gd` (usage at its top).
- The titan look test (a plain block-out beside the finished titan): screenshots, a frozen attack and turntable
  video frames of any titan with `tests/titans/capture_showcase.gd` (same `xvfb-run` line, `--titan <id>`;
  usage at its top).
- The look test (`scenes/titans/look_test.tscn`, the look `docs/art-style.md` describes): stills, frozen moves,
  close-ups of the tamer (`--close face` or `kid`) and a turntable with `tests/titans/capture_look_test.gd`; its speed
  with `tests/titans/profile_look_test.gd` (both: usage at their top).

The game opens on the main menu: an evening scene rendered in Blender from the game's own models (the tamer and
Diamondknite on a hill, looking out over the town; `assets/menu/`, how to rebuild it in its README) in layers that
drift at different depths, with clouds, twinkling city lights, swaying grass and leaves, the two breathing, birds
now and then. Along the bottom, the five modes are a row of cards: the one in front is big and in colour, the others
greyed beside it. Tap or click a grey card to bring it to the front and the front card to open it; swipe or drag the
row, turn the mouse wheel, or use the arrow keys, d-pad or stick, and Enter or A to open. The row goes round (after
Upload a Titan comes Story Mode). The first time the game starts, an opening plays (the scene rises into view from
the sky and the logo arrives), then the intro (the logo shines, the cards pop up); any tap, click, key or button
skips both. Coming back from a section only fades the cards up, with that mode in front. The menu's speed profile,
video and stills: `scripts/menu/menu_tour.gd` (how to run it is at its top).
- Story Mode opens a small town where the tamer walks and runs (WASD or arrows, a controller's left stick or d-pad, or
  the on-screen stick on touch screens; a small push walks, a full push runs; keys and the d-pad run, Shift or the
  controller's left shoulder held walks) and rides a bike (B, the controller's Y, or the bike button on touch screens,
  gets on and off). The pause menu (`scripts/game/pause_menu.gd`): the Pause button (top left, there only while
  touch is used), Escape or the controller's Start open it and the world stands still (Backspace and the controller's
  B never leave Story Mode: Quit to menu does).
  Tabs along the top, LB and RB, or Q and E go from page to page. Its pages: Team (every fighter as a card, and the
  picked one big and alive in the painted place of its type, asleep when worn out, with level, XP, health and moves in
  plain words; Move, or dragging a card by its dots, swaps two, in the team or with one at home, never putting a
  worn-out titan in front; Rename with the keyboard, the letter buttons or Surprise me; Give item; its pieces are
  `scripts/game/team_*.gd`, its places painted by `scripts/game/paint_team_art.py`, its icons by `draw_team_icons.py`,
  stills with `tests/game/capture_team.gd`), Bag (every item as its 3D model in its pocket, with counts; the picked
  one stands big, turns under a finger and says what it does; a Potion or Berry is given from there; the five badges),
  Map (the island's places, where you are and the goal line), Titan-dex (its Back comes back to the same spot), Card
  binder (the cards you own, see Rip a Pack below), Settings (music and sound volume, text speed, and a Controls page
  for the device in use) and Quit to menu. Text speed (`GameSettings.text_speed`) sets how fast the talking box types its
  lines. Cancel steps back one page; Start closes it. Every change is written at once. Where the tamer stands is kept
  in the save's `place` field when the player leaves Story Mode, closes the game or opens the menu, and the tamer
  comes back there (a spot with no floor or no room for the tamer, or a bad value, gives the town's start;
  `scripts/story/story_place.gd`). Script runs never read or write it unless a test turns it on
  (`StoryPlace.force_on`), so tours and stills never touch a real save. Stills of every page:
  `tests/game/capture_pause.gd` (usage at its top). Its Map page (`pause_map.gd`) is a painted island that slides and
  grows (`MapView`, `map_view.gd`, with `assets/game/map/board.gdshader`): places under their names and gym badges
  (`MapPin`), you-are-here, the goal's star and the road there (`MapLife`), and a card about the chosen place with
  Travel (`MapCard`). A closed place is a pencil drawing until it opens. Its art is made by scripts:
  `scripts/game/map/render_map.py` builds the island in Blender from `island.py` (coast, hills, rivers, roads, woods)
  and the game's own models, `paint_map.py` paints it with brush strokes into `assets/game/map/` (usage at the top of
  each). After moving a place's `map` spot in `GamePlaces`, change `island.py` too and make the art again. Test:
  `tests/game/test_map.gd`; stills: `tests/game/capture_map.gd`.
- Travel: besides Hearthfield there are Shellport, Cinder Hollow, Galecrest and Starfall Summit, each a town (home,
  shop, Medical Center, gym; their doors lead into the same rooms as Hearthfield's) with a wild area of its own north
  of it (its own tall grass, titans and levels). A signpost by each town's start (Hearthfield's is the sign at the
  crossroads) opens a travel panel (touch, mouse, keys or controller); a closed place says why ("The road is closed.
  Win the Sprout Badge first."). A place opens with its road flag or the badge before it, the map shows which are
  open, and the saved place may be in any open one. Each place is data in `scripts/game/place_maps.gd`, built far from
  Hearthfield in the same scene when the tamer arrives (`scripts/story/place_area.gd`) and freed when they leave; the
  travel itself is `scripts/story/place_travel.gd`. The world kit (`docs/world-kit.md`) makes each place its own by
  data and models alone: its file `assets/story/places/<id>/place.gd` adds keys over its `PlaceMaps` entry (own
  buildings, landmarks, props and trees, ground, terrain, sky and light, sounds, tunes, people's looks), built by
  `place_kit.gd`, `place_terrain.gd`, `place_sounds.gd` and `model_rows.gd` in `scripts/story/`; stills of a place
  from fixed views: `tests/story/capture_place.gd`. Each gym's leader, badge and prize come from `GameGyms`. Stills of
  every place and the panel: `tests/story/places_stills.gd` (usage at its top). Each place is walked end to end
  (`tests/story/test_place_walk_<place>.gd`) and visited (doors, healer, shop, gym, wild titans:
  `tests/story/test_place_visit_<place>.gd`), both through `tests/story/places_kit.gd`. The gate in the north hedge
  swings open when the tamer comes near; behind it lies the wild area: rolling ground, a dirt path round a pond, a
  river that runs in from the forest under the west hedge, under a wooden bridge on the path (walk or ride over it;
  the water's edge stops the tamer elsewhere) and into the pond, tall grass that bends as the tamer walks through it,
  rocks, logs, flowers, big trees, hedges and a rock cliff that keep the tamer in, and past the hedges the start of a
  forest (near trees, undergrowth, a darker floor and a dark treeline further back). It is the same scene, so walking
  through the gate needs no loading. The town's four buildings are the home, the shop, the Medical Center and the gym
  (`TownLayout.HOUSES` places them), each its own model, every door facing south (the camera): the shop and the gym
  north of the cross path (the gym's back against the north hedge), the home and the Medical Center south of it on the
  south path. A building's door opens when the tamer stands on its step; walking on through it, the screen fades and
  the tamer stands in that building's 3D room (`scripts/story/building_doors.gd`); walking out through the room's door
  gap puts it back on the step, facing away. The bike stays outside (the doorway is blocked to a rider, and it cannot
  be ridden indoors). Each building is read from `assets/story/buildings/<name>/building.json` (the building contract,
  `scripts/story/building_list.gd`; a furniture block may have rounded corners, so round furniture blocks round and
  the tamer slides round it); a building without models of its own stands as the plain house with a placeholder room
  of the contract's size. The rooms stand in the same scene, far south of the town (nothing to load); inside, the
  camera keeps its angle but comes in closer, the light is the same at any hour, and the outdoors is not drawn. The
  rooms read the player's save and never write it (`scripts/story/room_life.gd`): the home's card wall shows the first
  four cards the player owns and its titan bed and the Medical Center's nursery beds the player's titans (empty frames
  and beds for an empty save); the healer and the gym leader stand at their desks and Benny behind his counter (a flat
  shopkeeper picture, `assets/pack/benny.webp`; a model at `assets/story/buildings/shop/benny.glb`, which is not
  there, would take its place). At the shop's counter, "Rip a pack" (the button, Enter, Space or the controller's A)
  opens the pack screen, and its Back returns into the shop. A visit to all four (profile, video, room stills, with a
  made-up save): `tests/story/doors_tour.gd` (usage at its top). Each building's front by day and by night:
  `tests/story/buildings_stills.gd` (usage at its top). The home from the game camera, at each place the player goes,
  and close-ups of its furniture: `tests/story/home_stills.gd`; the same for the Medical Center (and its healer):
  `tests/story/medical_stills.gd`; for the five gyms, their members and gates: `tests/story/gym_stills.gd`. Each room
  from above with its collision drawn on and the walkway widths in the log: `tests/story/capture_room_walls.gd` (usage
  at its top). `tests/story/test_room_walk_<name>.gd` walk each room by the stick from the door to every place the
  player wants to reach and out again, with walkways at least 0.9 m wide. The day goes round in 12 minutes of play and keeps its hour over other screens
  (`scripts/story/day_cycle.gd`): the sun crosses the sky and the light, shadows, haze and colours follow it (blue
  noon, gold evening, soft dusk, a calm blue night lit by the moon, dawn); noon is the look test's light (`LookLight`:
  its sun, haze and grade with its soft shade curve, without its glow), and the toon-shaded tamer, bike, props and
  tree crowns take their shade and the style's rim light from `DayCycle` too; from dusk to dawn the buildings' windows
  and lamp posts glow and a small warm light shines over the tamer. The camera follows like a soft spring with no
  bounce, looks a little ahead the way the tamer goes, pulls back a bit at a run and more on the bike, and never shows
  past the edge of the world (`scripts/story/follow_camera.gd`). A sped-up day for a video or a speed profile:
  `tests/story/day_tour.gd`; `walk_tour.gd` and `capture_story.gd` take `--time <0 to 1>` to hold a time of day (0
  midnight, 0.5 noon). Every town at noon, dusk and night in one run, to see what a change to the light, the sky or a
  shared shader does: `tests/story/capture_light.gd` (usage at its top). Story Mode sounds alive but calm
  (`scripts/story/story_sound.gd`): footsteps that change with the ground (grass, cobbles, dirt, the wooden porch
  step; `scripts/story/ground_kind.gd` says which), softer at a walk; the bike's tyres by ground and speed, the
  freewheel's ticks while coasting and its bell on getting on; birds, wind that rises with the gusts the trees sway
  to, water near the pond and leaves near trees; the house doors creak open and thud shut, the gate creaks open. They
  play on the Sfx bus, so the pause menu's sound volume covers them; Story Mode can also turn them down itself
  (`StorySound.volume` and `muted`). The sounds are made by `python3 scripts/story/sound/make_sounds.py --out
  assets/story/audio` (numpy and ffmpeg). A video with sound: `tests/story/sound_tour.gd` (how to run it is at its
  top).
- Fighting and catching (Story Mode, `scripts/battle/`): wild titans wander in the wild area and others hide in
  tall grass that rustles; walking into either starts a turn-based fight (tap, A, Enter or Space when the rings meet
  to dodge). A tired wild titan can be caught with a Tamer Ball by calming it in the Heartbeat catch game (tap as
  the closing heart meets the one round the titan; `scripts/battle/catch_game.gd`, its shaders in
  `assets/battle/catch/`); the ball is the 3D model, thrown in an arc, knocking against the titan, springing open beside
  it and taking it in as light, rocking three times, then clicking shut with a hop and gold stars or bursting open
  while the camera closes in and the box of lines tells each step; after a perfect catch game it flies gold, and it
  keeps further out from a big titan
  (`scripts/items/ball_throw.gd`, its light and lid `scripts/items/ball_look.gd`;
  pictures and video: `tests/items/capture_ball_throw.gd`).
  A team of 6 levels up and evolves. The fight's Bag button uses an item on a team titan (the Lucky Charm: on the
  next throw, never in a gym); that takes the turn, and Back or cancel closes the bag. The Medical Center's counter
  heals and shows each team titan's health bar filling to full (and the Tamer Balls it gives a player who has
  none and cannot buy one), the shop's counter ("Shop", left of "Rip a pack"; X or E) sells every item with its
  turning 3D model, the player's count and a Buy button with the price and the coin, and the gym leader says who
  they are and fights for the badge (the gym's team, badge, badge model and prize are data:
  `scripts/game/game_gyms.gd`). Before the leader come the gym's two members, in order (`GameGyms.MEMBERS`;
  `scripts/story/gym_life.gd`): one straight carpet leads from the door to the leader with two gates across it, each
  member stands before theirs, and beating them opens it (kept as the flag `beat_<member>`; a lost fight is tried
  again by walking up again or with Talk). A save with the badge finds every gate open. The one gym room is dressed
  for each gym (`GymLife.LOOKS`: its type's colours, fires, mark and centrepiece, with the members' titans (and a guest or two) on the benches; a ring of light lies round the mat to go to next, and beaten members cheer: `gym_cheer.gd`). A first win shows the badge screen (the badge's 3D model, its name, who gave it,
  the prize). The coins and balls show top right as their models in the shop, and for a few seconds after they
  change anywhere (coins won in the wild count up on the way back); losing wakes the tamer healed in the Medical Center. Cards are never used in
  fights. A turn is a choice: a foe shows its big move ("gathers power") or its guard a turn ahead; a SUPER hit
  (or a fired-up one) breaks either, a guard or a titan swapped in (it comes in on guard) stops the big one with nothing lost, and a
  block, a counter or two dodges in a row leave ours "fired up" (its next hit does half more); an attack other than the last one is a combo (a quarter
  more), which pays to mix two attacks of like power (a SUPER hit still beats a combo). A press just too early
  halves the hit, ours hangs on at 1 health instead of going down from over half, a tired wild titan hits softly and never mends out of
  reach of a ball, a foe lost to is gentler the next time (remembered while the game is open, never saved), and the team's others get half the
  XP. Wild titans play, trainers pick well, leaders plan (`BattleRules.Wits`), and hits are nudged so fights stay
  a fair length (`BattleRules.evened`). Over the fight, `fight_cues.gd` shows what the foe is up to in a bubble by its
  head that names one button and frames it (drawn by `cue_art.gd`), `fight_acts.gd` moves the titans for it (a foe
  gathering power crouches and glows, a shield stops the big move, the last hit throws the foe back), and `fight_pace.gd` sets the rhythm (quick waits, the last hit in
  slow motion, a shorter entrance for a foe met before); `BattleLife` adds both. To tune it: `tests/battle/fight_lab.gd`
  plays hundreds of fights as four kinds of player and prints a table; `tests/battle/capture_flow.gd` films it.
  The numbers are in `battle_rules.gd`; the turns are `battle.gd` (no screen) and the look is
  `battle_screen.gd`, so another kind of fight can replace those two. The fight's stage is built from where it starts
  (`fight_stage.gd`, the looks in `fight_places.gd`): each place's wild area (the style's field in its colours,
  its own rocks, logs and reeds), its town square (one layout in the place's colours: paving, the game's buildings, lamps, benches, trees, bunting), the
  gym's own arena (`fight_arena.gd`: its floor, posts, rails, showpieces and crests, spotlights from the posts) or, for a
  villain, the same place at night with lamps lit and lightning; a painted ring, the place's particles and the cutscene
  backdrop (`fight_set.gd`). In the wild an old ring of the place's stones stands round the titans on a short lawn
  (`fight_grass.gd`). The arena models are `assets/battle/arena/*.glb`, made by `scripts/battle/blender/build_gym_arenas.py`
  and `build_field_marks.py` (headless Blender; `-- --out assets/battle/arena --blend-dir <folder for the .blend files>`), painted by the
  shaders beside them. The two titans live while they wait (`titan_figure.gd`, `titan_gaze.gd`): they breathe, watch each
  other, brace, shake off a hit and droop when worn out (`weary`); see it with `tests/battle/capture_fighter_life.gd`. Only
  what the fight's cameras and the anime shots see is drawn, to stay under 100,000 triangles; `tests/battle/test_fight_stage.gd` checks no camera sees the world's edge or a solid thing in front
  of a titan or trainer. Pictures of every stage: `tests/battle/capture_fight_stages.gd`; titans
  stand by their stage (1.35, 1.75 or 2.2 m). The look is anime: slanted move tiles at the right thumb (type icon,
  power, SUPER! or weak), Bag, Team and Run at the left, Throw! in the middle, plates with segmented health, XP,
  status and the team strip (`fight_hud.gd`); a camera that cuts between named shots (`fight_camera.gd`); speed
  lines, flashes, slams, shouts, VERSUS and the dodge ring (`fight_screen_fx.gd`). Each fight opens with an
  entrance (a wild titan bursts out by its type and stage, a gym leader's name slams in, a villain glitches and
  drops in, our tamer calls our titan out, then VERSUS and the music) and a power move plays a cutscene, in full
  the first time in a fight and short after; a tap or the accept button skips either (`fight_shows.gd`, on
  `fight_show.gd`; scripts skip them unless they set `BattleScreen.shows_in_scripts`). Fire streams, water beams,
  vines, bolts and stars fly at the target and a plain strike dashes in; a super hit freezes a beat, flashes and
  shakes, and the damage rises off the target; bars run down; titans step in out of a flash, are called back into one, sag when worn
  out (ours too when the fight is lost), run off when let go, and a dizzy one has stars (`fight_fx.gd`); the
  end card waits for the last move to play. While the player is not choosing, a box of lines takes the
  buttons' place. Level-ups and evolutions play in 3D before the end card (`growth_scene.gd`: the camera comes
  close; an evolving titan's model glows and becomes the new one's). Titans with no 3D model show their card
  cut-out. Pictures: `tests/battle/capture_battle.gd`; a fight, a catch, a swap, a level-up and an evolution
  as stills and frames for videos: `tests/battle/capture_fight_tour.gd`; a whole fight with its scenes, as
  frames: `tests/battle/capture_anime_fight.gd`; every effect on its own, frame by frame, day or night:
  `tests/battle/capture_fx.gd`; its speed: `tests/battle/profile_fight.gd` (`--place`, `--setting`);
  the bag, the counter and paid packs: `tests/battle/capture_bag_shop.gd` (usage at their tops). The coins, the shop, healing and the first badge played
  from the game camera, stills and video frames: `tests/game/screens_tour.gd` (usage at its top).
- The story (`scripts/story/story_life.gd`, played from `data/story/` by `StoryBook`): a goal line at the top (in
  place of the "Story Mode" title) always says what to do next. People stand in the town and the rooms; walking up to
  one shows a Talk button (or press Enter, Space or A), and the talking box at the bottom (`scripts/story/talk_box.gd`)
  shows who speaks, the words typing out at the text speed setting; a tap, click, accept or cancel shows the whole
  line, then the next. While anyone talks the tamer, the wild titans and the counters stand still and Back is hidden,
  so Back or cancel never leaves a talk. People are existing models in the toon look with a colour of their own
  (`scripts/story/story_figure.gd`). Trainers in the wild see the tamer once, show "!", walk up, talk and fight
  (`Battle.start_trainer`: their titans come one after another, cannot be caught, and the last pays a prize); once
  beaten they only chat. First-time tips (moving, the bike, catching, grass, healing, the bag, the shop) show once
  each. Chapter 1: Grandpa Rowan walks up with a welcome and 5 Tamer Balls and 2 Potions; after the first catch (or
  30 m into the meadow) Juno, the rival, walks up and fights; four townspeople, three meadow trainers; Hazel talks
  before the gym fight and hands over the Sprout Badge after the badge screen; at home Rowan's closing talk points to Shellport.
  Chapters 2 to 5 (Shellport and Marlo, Cinder Hollow and Bram, Galecrest and Wren, Starfall Summit and Sol): four
  townspeople and two trainers in each place, Grandpa Rowan's and Juno's "messages", the villains Hackeen (chapters 2
  and 3), Hackerlord (4 and 5) and Darklord (the last fight), shown as their own titan models over the villain tune,
  Juno's fights in chapters 3 and 5, each leader in their own colours handing over their badge once, and a closing
  message that opens the next road. The ending: the five crests shine (`CrestsGlow`), Diamondknite joins (home when
  the team is full), everyone meets in Hearthfield, the Island Champion talk, `game_complete` and the credits
  (`CreditsRoll`, from `data/story/credits.json`, over the ending tune). After it: gym rematches at higher levels
  (`GameGyms.REMATCH_BOOST`, a champion's prize once each) and Obsidraan and Crownadon on the Summit Trail.
  A save that already has badges gets one short welcome back and counts the chapters before as done. Under a test or
  tool script the story stays off unless the script sets `StoryLife.in_scripts`. Stills of every talk, tip and
  trainer: `tests/story/capture_talk.gd`; of chapters 2 to 5 and the ending: `tests/story/capture_chapters.gd`
  (usage at their tops).
- Items (`scripts/game/game_items.gd`, prices in coins): Tamer Ball 10 (for catching), Potion 15 (heals 30% of a
  titan's max health), Big Potion 35 (70%), Wake-Up Berry 40 (a worn-out titan gets up at 50%), Lucky Charm 50 (the
  next throw's catch chance +0.2). A card pack costs 20 (`GameItems.PACK_PRICE`). Coins come from winning fights; a
  new player starts with 50.
- The save's fields beside `version` and `titans` (the card collection), all added by the game and written only
  after the player does something: `fighters`, `coins`, `balls`, `badges` (ids `first` (the Sprout Badge), `tide`,
  `ember`, `gale`, `star`), `bag` (item id to count, not the balls; written once it holds something), `flags`
  (the story moments passed, a list of names; written once there is one) and `place` (where the tamer stood:
  `{"area", "room", "x", "y", "z", "yaw"}`, written once the tamer has walked somewhere; a bad one stays as it was
  until then) and `kinds_had` (every species the player ever had, so the Titan-dex keeps one that grew up or was traded
  away: `DexBook.caught_ids`). Code reads and changes them through
  `Party` (`scripts/battle/party.gd`: `has_flag`/`set_flag`, `item_count`/`add_item`/`take_item`, `buy`,
  `set_place`, `swap`/`rename`/`use_item`, then `persist()`), which merges when two copies of the game wrote the
  save: flags and badges add up, coins, balls and each item move by what this copy used or got, and this copy's
  place wins once it moved. Old saves load unchanged and only gain fields.
- The fight's effects are painted by `FxKit` (`scripts/battle/fx_kit.gd`): each type's three colours, a sheet of
  painted cards and a noise tile (`assets/battle/fx/fx_sheet.png`, `fx_noise.png`, made by
  `python3 scripts/battle/fx_art/paint_fx.py assets/battle/fx`), solid pieces (`fx_shapes.glb`: `blender -b
  --factory-startup -P scripts/battle/blender/build_fx_shapes.py -- --out assets/battle/fx/fx_shapes.glb --preview
  <file.png>`) and eight shaders (`fx_*.gdshader`). `FightFx` moves them all on the fight's clock; `GrowthScene` uses the same kit.
- Wild titans (`scripts/battle/wild_life.gd`): wanderers walk with their model's walk at their feet's pace, turn
  smoothly, lean with the slope and keep clear of rocks, logs, trees, water and each other; flat stand-ins face the
  camera and bob a step at a time. A wanderer turns to the tamer and hops before the fight; a hidden one leaps out
  of the grass at it. A video from the game camera (or close up): `tests/battle/wild_titans_tour.gd` (how to run it
  is at its top).
- The Titan-dex is a painted field book: two pages of cards (caught titans as photos, the others as ink shapes with "???")
  and a page per titan (a caught titan stands there as its 3D model in the painted place of its type: drag it, or push the
  right stick, to spin it, and Say hi! makes it jump; one not caught yet has a clue where to look). The photos and ink shapes
  (`assets/dex/photos/`, `shapes/`) are taken from the models by `scripts/dex/take_photos.gd`: run it again, then import,
  when a titan's model changed. The painted art is made by `scripts/dex/paint_dex_art.py`. Speed
  profile: `tests/dex/profile_dex_model.gd`; screenshots of it with a made-up collection: `tests/dex/capture_dex.gd` (same `xvfb-run` line,
  `-- --out shot.png [--open <titan id>]`).
- Multiplayer: one device hosts and shows a game number, the others type it and meet in a lobby (home Wi-Fi, UDP
  24816, nothing listens until Host).
  From another player's row: **Trade** swaps one story fighter each (`Party` "fighters"; level, xp and nickname
  kept; both press Confirm; a player keeps at least one) and **Fight** is a friendly fight of two leads with the
  Battle rules' numbers, run by the host, that saves nothing. A trade writes in two steps so a drop loses or doubles
  nothing: the asked player's fighter goes on hold, the asker swaps, then the hold ends; after a drop between the
  two the hold ends the next time both meet in a lobby (or at once when the asked player steps away), on the asker's answer, which only the asker's save can
  prove (`scripts/multiplayer/deal_desk.gd`, `trade_book.gd`; save fields `trade_key`, `trade_secret`, never
  sent, `trades_done`, `trade_pending`). Lobby version 2: an older copy is told to update.
  Stills of the trade and fight views: `tests/multiplayer/capture_deal.gd` (usage at its top).
- Rip a Pack opens packs of 5 titan cards for 20 coins each (swipe, drag or hold A to rip; the coins are paid and
  the cards saved in one write the moment the pack opens, `PackOpening.buy`). With too few coins the pack stays
  shut and Benny says how to earn some; a save that cannot be written opens nothing and takes nothing. Screenshots of each moment (ripping, build-up, reveal): `tests/pack/capture_pack.gd` (usage at its top).
  The card binder (`scripts/pack/card_binder.gd`, worked out by `binder_book.gd`) shows the cards you own, ten to a
  page in Titan-dex order (every titan that can come from a pack, plus any other titan you have a card of): the most
  special version you have, "x2" and up for doubles, a dark shape for a missing one, "x of y collected", and a card
  opens big with a button for each version you have. It opens from the pause menu and from "My binder" on the shop's
  end panel (`binder_overlay.gd`). Cards are only for collecting: fights never read them. A pack puts its titans on
  the save's `cards_new` list in its own write; they show "New!" until their page has been seen. A save without that
  field shows nothing new, and looking at its binder writes nothing. Stills: `tests/pack/capture_binder.gd`.
  The shop, the gems and the binder are modelled in Blender by `scripts/pack/blender/build_shop_set.py`, `build_gems.py` and
  `build_binder.py` (`pack_pictures.sh` there puts their pictures in the game); the foil is painted by
  `scripts/pack/art/paint_foil.py` and the shopkeeper's stand-in picture drawn by `scripts/pack/art/draw_shopkeeper.py`.
- Upload a Titan takes a photo of a drawing (the camera on the iPad, a picked photo on the PC), keeps it in a queue
  and sends it to a home server when one is set and reachable (the address is a setting, empty here:
  `HomeClient.HOME_SETTING` in `scripts/upload/home_client.gd` says how; code in `scripts/upload/`, tests in `tests/upload/`).

## Assets made in Blender
Made headless by a script and exported as GLB with no textures (and no UVs). In the tables below, "Mesh notes" lists
what a mesh checker may warn about in a model and why it is harmless. Each piece is one mesh with one material whose
colours are vertex colours, so it costs one draw call; `scripts/story/piece_import.gd` (set as each GLB's import
script) makes Godot use those colours. A house costs three: its window glass and lantern are a second "Glow" surface
(piece_import adds a soft warm light, which `DayCycle` turns up from dusk to dawn), and its front door is a mesh of
its own (`Door`, origin on the hinge) that `scripts/story/house_life.gd` swings open when the tamer stands on the
porch step (the four buildings' own models, under `assets/story/buildings/`, have their `Door` and "Glow" too); it
also puffs a plain house's chimney smoke (the plain houses stand in only for a building without models of its own).
The free-standing bushes sway in the wind (the small bushes built into each house do not)
(`assets/story/shaders/piece_wind.gdshader`; the wind itself is `town_wind.gdshaderinc` and, for code,
`scripts/story/town_wind.gd`). `tests/check.sh` runs headless, which compiles no shaders: after changing a shader,
take a `capture_town.gd` screenshot and look for shader errors in its output. `scripts/story/town_pieces.gd` lists
which model each kind of piece uses, says how each kind sways and where the bushes stand (`BUSHES`). Every tree in
Story Mode (town, wild area and forest) is the look test's style tree (`assets/titans/look/look_props.glb`) in its
cheap far form only (its camera is always 14 m up or more), drawn by `scripts/story/story_trees.gd` and swaying in its
leaves shader. Story Mode does not draw the three tree models below or the wild area's two rock models, and does not
read the tree kinds in `town_pieces.gd` and the forest's spots; the tree models are for the menu's picture builder
(`scripts/menu/blender/build_menu_scene.py`). Rebuild (Blender 4.2 or newer): `blender -b --factory-startup -P
scripts/story/blender/build_town_pieces.py -- --out assets/story --blend-dir <scratch folder>` (it also re-writes the
houses and trees; with Blender 5.3 their files come out a few bytes different though nothing in them changed, so keep
the committed ones unless you changed them; the gate is `build_gate.py`'s, below). After changing `piece_import.gd`,
delete the pieces' files in `.godot/imported/` so Godot imports them again. Screenshots of the town and each piece
(and, with `--frames`, two moments of the wind): `tests/story/capture_town.gd`.

The tamer and its bike: `blender -b --factory-startup -P scripts/story/blender/build_bike.py -- --out
assets/story/tamer --blend-dir <scratch folder>`, then the same with `build_tamer.py` (its ride moves read the bike's
measures). The moves and how the game plays them are at the top of `build_tamer.py`, `scripts/story/tamer.gd`,
`scripts/story/tamer_moves.gd` and `scripts/story/tamer_pose.gd` (the lean, the head's look-ahead, feet on slopes and
smooth changes between moves, on top of the clips); close-ups of the moves (all but the start step):
`tests/story/tamer_closeup.gd`; for a side-by-side video of two builds of the tamer: `tests/story/motion_compare.gd`
(a side view of a route) and `tests/story/moves_compare.gd` (every move on foot plus the jump, or with `--bike`
getting on, riding, stopping and getting off; front, three-quarter or side, at 60 frames a second for half speed); the
kid walking a loop in the look test: `tests/titans/walk_look_test.gd`. The kid's body moves (idle, walk, run, stop,
turn, jump, land; start blends the captured idle and walk) are motion capture from Mixamo, fitted onto the kid by
`scripts/story/blender/retarget_tamer.py` (called by `build_tamer.py`). It reads the packs from the folder in
`TT_MIXAMO` (your own downloads; `~/mixamo` when it is not set) and unpacks the files it needs into
`~/.cache/titan-tamers-mixamo/` (never into the repo: only the fitted moves, baked into `tamer.glb`, are committed).
Character animations: Mixamo (Adobe), royalty-free in games; the raw files are never shared.

| File | What | Triangles | Size (bytes) | Mesh notes |
|---|---|---|---|---|
| `assets/story/house-red.glb` | house, red roof, cream walls, green shutters; 5 x 4 m footprint (porch and step inside it), 4.65 m to the chimney top; a doorway onto a dark hall and a separate `Door` (56 triangles) that swings in | 2696 + 56 | 254120 | 4 duplicate points where the front wall's panels meet its corners (hidden under the corner boards) |
| `assets/story/house-blue.glb` | the same house, blue roof, peach walls, mustard shutters | 2696 + 56 | 254124 | the same |
| `assets/story/tree.glb` | round leafy tree, 3.9 m tall: dark rounded leaf masses under a layer of pointed, sunlit leaves | 671 | 30448 | none |
| `assets/story/tree-pine.glb` | tall fir, 4 m: skirts of drooping branches, light at the tips | 184 | 6888 | none |
| `assets/story/tree-fruit.glb` | fruit tree with red fruit, 3.3 m, leafed like the round one | 586 | 23360 | none |
| `assets/story/bush.glb` | round bush, 1.3 m wide, 0.78 m tall: seven soft leaf masses grown into one another, its outline broken by single leaves, with four flowers; its leaves are painted on by its shader (`piece_wind.gdshaderinc`, the hedges' leaf picture) | 661 | 24272 | 1 hidden back-to-back face pair |
| `assets/story/town-gate.glb` | gate to the wild, 4.5 m wide (its wall box), 3 m to the post tops; one mesh on a 3-bone skeleton (`frame`, `door_left`, `door_right`) so `scripts/story/gate.gd` swings the doors; made by `build_gate.py` (below) | 1024 | 126156 | none |
| `assets/story/tamer/tamer.glb` | the tamer, a kid 1.59 m tall (`docs/art-style.md`): cap, a drawn-style face (big eyes with a bold lid line, a green iris, a small nose), brown hair in chunky locks framing the face, jacket with collar, zip and rolled cuffs, a horned crest on cap, jacket and pack, a ball on the belt, backpack with a blanket roll, shorts, shoes, hands with fingers; it blinks (the mesh shape `blink`); one smooth skinned mesh (the face's shading normals from a smooth egg, for the toon light) painted by one baked 2048 colour texture (`tamer_tamer-colour.jpg`, `compress/mode=2`) and one baked normal map for seams, ribs and hair strands (`tamer_tamer-normal.jpg`); 24 bones (spine, chest, neck, head, fingers and thumbs, `pack` and `cap` that follow through on springs); moves (motion capture from Mixamo, fitted to the kid, see above) `idle` (8.3 s, standing at ease, breathing, a little sway), `idle_look` (8.3 s, one idle cycle: looks left and right, then shades its eyes with the right hand), `walk` (1.455 m a cycle, heel to toe), `run` (2.621 m a cycle), `start` (a whole first step off from idle, 0.77 m, into the walk), `turn` (steps round), `stop` (a run to a stop, then two settling steps), `jump` and `land` (not used by Story Mode), and, made in the build with the captured moves' weight, `ride` (one crank turn, the weight into each pedal), `ride_idle` (8.3 s, one foot down, breathing with the idle) `mount` (0.6 s, played backwards to get off) and `throw` (1.4 s, the ball goes at half of it; not played by the game); the build strips the colour profile Blender 5.3 writes into the JPEGs (Godot cannot read it) | 19688 | 2274600 | 85 doubled points on the cap peak; 143 hidden back-to-back face pairs (where parts and hair locks tuck into the body); no open or non-manifold edges and nothing enclosed |
| `assets/story/tamer/bike.glb` | the tamer's bike, a kid's bike: teal frame, spoked wheels with mudguards, sprung saddle, basket, lamp, bell; parts the game turns: `WheelFront`, `WheelBack`, `Crank` with `PedalL`/`PedalR` (vertex colours, `piece_import.gd`) | 8816 | 456860 | UV overlap (flat colours, no textures) |
| `assets/story/buildings/home/outside.glb` | the tamer's home outside: cottage, 5.93 x 4.46 m footprint, 5.52 m high, 2 materials, a separate `Door` that swings in; facts in `building.json`; made by `build_home.py` (its hall and door sill are dark down to the door line; `blender -b --factory-startup -P scripts/story/blender/build_home.py -- --out assets/story/buildings/home`, Blender 5.0+; stills: `tests/story/capture_building_home.gd --view outside\|inside --out <file>`) | 7728 + 188 | 472848 | duplicate points, glued back-to-back faces, parts below the ground |
| `assets/story/buildings/home/inside.glb` | the home inside: 9 x 7 m room, card wall (Card1..4), badge board (Badge1..8), titan bed (TitanSpot1), Npc and Counter; painted like the titans and items: two meshes, `Room` (floor, walls, rugs) and `Base` (furniture), each with a baked 2048 colour texture (wood grain, quilt stitches, crease shade; Godot takes them out as `inside_room-colour.jpg` and `inside_base-colour.jpg`; the builder writes those files itself, byte for byte as Godot would, because Godot never writes over them; don't delete them by hand); 3 materials (Room, Palette, Glow); stills from the game camera: `tests/story/home_stills.gd` | 6204 + 22638 | 2463560 | hidden back-to-back faces, the textures labelled Non-Color in Blender (on purpose, see `paint_and_bake`), lowest point -0.29 (floor slab) |
| `assets/story/buildings/shop/outside.glb` | Benny's shop outside: cottage shop, teal roof, card-pack window, striped awning, "Benny's Cards" roof sign, OPEN sign on a separate `Door` that swings in; 6.5 x 4.5 m footprint, 5.0 m high | 8932 + 652 | 665268 | ~100% UV overlap (box UVs, only pictures use them); 689 + 132 duplicate points (touching parts, not welded); 234 hidden back-to-back faces; lowest point -0.075 (bush sinks into the ground) |
| `assets/story/buildings/shop/inside.glb` | Benny's shop inside: collector's den, 9 x 7 m room, 3 m walls, open front with a door gap; card wall (Card1..20), lit pack table, counter, supply shelf and cases with the four supplies; empties Npc, Counter, TitanSpot1..2; spots and blocks in `building.json` | 17608 | 867828 | ~100% UV overlap; 418 duplicate points; 169 hidden back-to-back faces; lowest point -0.25 (floor slab) |
| `assets/story/buildings/medical/outside.glb` | the Medical Center outside: glasshouse dome, 2 materials; made by `build_medical.py` (`blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_medical.py -- --out assets/story/buildings/medical --blend-dir <scratch>`, then `godot --headless --path . --audio-driver Dummy --import`) | 10876 | 401384 | back-to-back faces, plank-corner duplicates, floor slab below the origin |
| `assets/story/buildings/medical/inside.glb` | the Medical Center inside: nursery ward, four beds (TitanSpot1..4 on their cushions' tops), framed pink panels with wall lamps and charts, cloth privacy screens, check-in desk with bell, clipboard and flowers (Npc, Counter), the healer's cabinet with potions and a first-aid box, leafy plants, braided rug, side windows; painted like the home's inside (`scripts/story/blender/room_paint.py`): two meshes, `Room` and `Ward`, each with a baked 2048 colour texture (`inside_room-colour.jpg`, `inside_ward-colour.jpg`, written by the builder as Godot takes them out: don't delete them by hand); 3 materials (Room, Palette, Glow); stills from the game camera: `tests/story/medical_stills.gd` | 5608 + 23704 | 2690228 | hidden back-to-back faces, the textures labelled Non-Color in Blender (on purpose, see `paint_and_bake`), 7 duplicate points, lowest point -0.29 (floor slab) |
| `assets/story/buildings/medical/healer.glb` | the healer, one of the game's people (see `assets/story/people/`): a long white coat with red trims and a red heart over a red skirt, long wavy brown hair; faces +z, out of the room | 15828 | 1286752 | see `assets/story/people/` |
| `assets/story/buildings/gym/outside.glb` | Gym 1 outside: the arena, 4 materials (Accent = type colour); made by `build_gym.py` (`blender -b --factory-startup -P scripts/story/blender/build_gym.py -- --out assets/story/buildings/gym`; its door's fire bowls' flames are soft teardrops) | 11306 | 442976 | hidden back-to-back faces (95), lowest point below 0 by design |
| `assets/story/buildings/gym/inside.glb` | The gyms' hall (every town's gym is this one room, 9 by 12 m; `GymLife` dresses it), painted like the home's and the Medical Center's (parts from `scripts/story/blender/room_kit.py`, `gym_parts.py` and `gym_crown.py` (the columns' domed tops, the fires, the fire mark), paint from `room_paint.py`; `build_gym.py -- --only inside` builds only this): plank floor, plaster walls over a navy wainscot; one straight carpet from the door up two steps to the leader's dais and throne with nothing on it but flat mats, numbered 1 and 2 where the gym's members stand (each far enough before their gate that its padlock shows over their head), and a gold-rimmed one with the gym's mark before the leader (empties Member1..2, and Aside1..2 by the benches, where they step to), a gold tick for each won mat (Done1..2); two fences across the hall, each with a double gate (Gate1Left.. one leaf's mesh used four times, on its hinge, made open: folded back behind the fence) between posts with fire bowls (Flame1Left.. one fire's mesh used six times, on Glow; `GymLife` draws them with `assets/story/gym_fire.gdshader` and lights them with `gym_glow.gdshader`); a padlock that parts with each gate; columns along the walls, benches (the members' titans sit there, and a guest where a seat is left), a winner's cup either side of the throne, the badge case (Badge1..8), the banner, the "GYM" sign, the gym's banner down each column (facing the way in, so its mark reads) and a band in its colour along the side walls, the leader's cape (Cape, where they stand); the type's mark in five versions (EmblemNature, Water, Fire, Storm, Cosmic: the game shows one). A plinth in each of four corners (`GymLife.CORNERS`) holds the gym's centrepiece (`props.glb`). Three baked 2048 colour textures (`inside_room-colour.jpg`, `inside_hall-colour.jpg`, `inside_trim-colour.jpg`, written by the builder as Godot takes them out: don't delete them by hand); 6 materials (Room, Palette, Glow, and Accent, Type and Third, whose texture holds only light and shade and whose base colours are the trim's, the gym type's and the columns'); faces nobody can see are left out (`drop_hidden`), so the parts are open underneath; stills of the five gyms in play: `tests/story/gym_stills.gd` | 29840 | 2881808 | on purpose: the five marks share their places (the game shows one), 35 pairs of hidden faces in the walls and trim that lie on each other, open undersides |
| `assets/story/buildings/gym/props.glb` | The five gyms' centrepieces (`gym_props.py`; `build_gym.py -- --only props` builds only this), painted like the hall, one baked 2048 colour texture (`props_props-colour.jpg`): Nature (a blossom tree in a pot), Water (a fountain with a drop on it), Fire (a ring of stones and logs; `GymLife` burns it), Storm (a pinwheel out of a cloud) and Cosmic (a ringed planet between two stars). StormTurns and CosmicTurns are their turning parts, each about its own origin | 11724 | 1149668 | on purpose: the five stand in one place (the game shows one), hidden faces of stones, logs and cloud inside each other |
| `assets/story/buildings/gym/leader.glb` | Hazel, the gym leader, one of the game's people (see `assets/story/people/`): a short leaf-green jacket with gold bands and a gold leaf, brown shorts, tall boots, auburn hair in a high ponytail; faces +z; the other gyms' leaders wear their own colours, skin and hair on this model (`PeopleLooks.LEADERS`) | 16054 | 1364252 | see `assets/story/people/` |
| `assets/story/people/*.glb` | the townspeople: `boy`, `tinkerer`, `girl`, `explorer` (kids), `man`, `woman`, `grandpa`, `grandma`; made by `build_people.py` (with the healer and the gym leader: `blender -b --factory-startup -P scripts/story/blender/build_people.py -- --blend-dir <scratch> [--only girl,man]`, then `godot --headless --path . --audio-driver Dummy --import`; parts in `people_kit.py`, `people_clothes.py`, `people_hair.py`, moves in `people_motion.py`). Built at the tamer's measures and grown to each build; one skinned mesh on 22 of the tamer's bones, one material, a baked 1024 colour texture and normal map; the paint is nearly white and each point carries its colour and which part it belongs to, so `PeoplePaint` dresses one model as many people (who wears what: `PeopleLooks`); blend shapes `blink` and `talk` (the mouth); clips `idle` (4 s), `fidget` (a habit of their own), `talk`, `wave`, `walk`. `PersonLife` blinks, looks at the tamer and picks the clips. Pictures in the game: `tests/story/people_portraits.gd` | 15033 to 16798 each | 1262960 to 1375364 each | on all but `woman` and the healer, 1 to 20 pairs of faces that lie on one another (`girl` 20, `tinkerer` 17), not visible in the game; points split at the seams, hidden back-to-back faces |

The gate: `blender -b --factory-startup -P scripts/story/blender/build_gate.py -- --out assets/story --blend-dir
<scratch folder>` (`build_town_pieces.py` does not make it).

The small town props are one mesh each with one material, coloured by vertex colours, soft-edged and
smooth-shaded in the style (the game
draws every copy of a prop in one call, `scripts/story/prop_rows.gd`; the lamp posts' row uses the `prop_glow`
shader, so their glass lights up at night with one setting and no light per lamp). Faces no one can see (inside
another part, or on the ground looking down) are left out of the build. The fence and the sign (the parts cut from an
outline, `slab()`) come out about 100 bytes different on every build with the same shape; the other four are
byte-stable. Rebuild: `blender -b
--factory-startup -P scripts/story/blender/build_props.py -- --out assets/story/props --blend-dir <scratch folder>`.
Where they stand: `scripts/story/town_layout.gd`.

| File | What | Triangles | Size (bytes) | Mesh notes |
|---|---|---|---|---|
| `assets/story/props/fence.glb` | white picket fence piece, 2 m long, 0.9 m tall, soft-edged rails and flat pickets | 158 | 11280 | UV overlap (no textures) |
| `assets/story/props/lamp-post.glb` | iron street lamp, 3.1 m tall: stepped foot, tapering pole, lantern of warm glass in an iron frame under a flat-faced little roof | 246 | 15976 | UV overlap; 4 n-gons (flat pole ends) |
| `assets/story/props/flower-bed.glb` | planked wooden flower bed with corner posts, 2 x 0.9 m, 0.52 m to the top bloom: twelve flowers, each on a stem out of a rosette of leaves, a cupped bloom of five rounded petals round a raised yellow heart; casts no shadow (`PropRows.SHADOWLESS`) | 1724 | 98500 | UV overlap; 16 duplicate points; 82 hidden back-to-back face pairs (planks, posts) |
| `assets/story/props/sign.glb` | sign post with a capped post, a framed two-plank board and a raised arrow to the gate, 1.7 m | 426 | 24728 | UV overlap; 8 duplicate points; 26 hidden back-to-back face pairs |
| `assets/story/props/well.glb` | well of rounded stones in two courses under capstones, winch and crank, rope and bucket, shingled roof shut along its ridge and resting on the posts, 2.57 m | 1844 | 104812 | UV overlap; 9 n-gons (flat tube ends) |
| `assets/story/props/bench.glb` | wooden bench of soft-edged slats on slim iron sides with arm rests, 1.6 m long | 320 | 20812 | UV overlap; 4 hidden back-to-back face pairs |

The outdoors' painted ground, paths, hedges and water read four small tiling pictures in `assets/story/ground/`
(`docs/art-style.md`, "Grass and ground"). Repaint: `uv run --with pillow --with numpy python3
scripts/story/paint/make_ground_paint.py [grass] [earth] [leaf] [water]` (seeded: the same pictures every time).

The wild area's props, drawn the same way (`prop_rows.gd`) where `scripts/story/wild_layout.gd` puts them. Rebuild:
`blender -b --factory-startup -P scripts/story/blender/build_wild_props.py -- --out assets/story/wild --blend-dir
<scratch folder>` (add names to build only those; the stones, leaves, blooms and firs are shaped by
`scripts/story/blender/nature_kit.py`, the export is `piece_kit.py`'s). Its big trees and the forest round it are the
style trees (`story_trees.gd`), and its rocks are the look test's lighter ones (`Rock_BigLow`, `Rock_SmallLow`,
`PropRows.STYLE_MODELS`): the two rock models below only give their blocking boxes. Every prop row is drawn in the
toon shading (`LookToon`).

| File | What | Triangles | Size (bytes) | Mesh notes |
|---|---|---|---|---|
| `assets/story/wild/rock-big.glb` | mossy boulder with two smaller stones, 1.7 x 1.3 m, 1.1 m tall | 886 | 24028 | none |
| `assets/story/wild/rock-small.glb` | pair of small stones, 0.7 m | 304 | 9128 | none |
| `assets/story/wild/log.glb` | fallen log, 2.4 m: ridged bark, moss along its top in broken patches, cut ends with rings, a branch stub and three toadstools | 951 | 26800 | none |
| `assets/story/wild/flowers.glb` | clump of eleven open wild flowers in mixed colours over a cushion of leaves, 1 m | 277 | 18336 | none |
| `assets/story/wild/reeds.glb` | long arching reeds and four cattails rising from a cushion of leaves, for the pond's edge, 1.45 m | 359 | 17440 | lowest point 0.16 m below the ground (stands in the shallows) |
| `assets/story/wild/cliff.glb` | one piece of the rock cliff, 7.2 x 3.2 m, 4.9 m tall: broken columns of leaning blocks with mossy ledges and dark cracks, a hanging turf lip, fallen stones at the foot | 965 | 30432 | lowest point 0.1 m below the ground (sunk in) |

The river's and the forest edge's props, made the same way by `scripts/story/blender/build_river_props.py` (same
command, other script). The bridge's deck follows `WildLayout.deck_height()` (`tests/story/test_river.gd` checks it);
the game walks on a deck shape made from the same numbers.

| File | What | Triangles | Size (bytes) | Mesh notes |
|---|---|---|---|---|
| `assets/story/wild/bridge.glb` | arched wooden bridge, 8 m long, 3 m between its rails, 20 planks on two beams, hand rails, corner stones | 932 | 34920 | lowest point 0.23 m below the ground (corner stones sunk into the banks) |
| `assets/story/wild/bank-stones.glb` | a few wet stones and moss for the river's banks, 0.9 m | 160 | 5704 | lowest point 0.04 m below the ground (half sunk) |
| `assets/story/wild/undergrowth.glb` | low clump of leaves and fern fronds for the forest's edge, 1.4 m | 128 | 7940 | none |
| `assets/story/wild/treeline.glb` | dark band of five cone treetops, 8 m long, 7.4 m tall, far back in the forest | 196 | 9708 | none |

The ground, paths, hedge, grass tufts and sky are shaders in `assets/story/shaders/` (no textures); so are the wild
area's rolling ground with its dirt path, the river's banks and the forest floor (`wild_ground`), the pond
(`pond_water`: ripples, shore foam, sky light), the river (`river_water`, on a ribbon `scripts/story/river_water.gd`
makes: streaks, ripples and foam flecks that drift downstream, foam along the edges) and
the tall grass (`tall_grass`: sways and bends away from the tamer). The town's cobbled paths are painted into the
grass (`grass_ground` with `cobble_path.gdshaderinc`; `scripts/story/path_edge.gd` gives it the paths and mirrors the
edge for the tests): worn stones of varied size with a broken, mossy edge where grass creeps in, rounded by shading
alone. The short tufts in town and in the wild area part round the tamer's feet and the bike's wheels and spring back
(`grass_tuft`, `scripts/story/grass_push.gd`). The tamer leaves footprints on dirt, the muddy shore and (fainter)
grass, none on cobbles, wood or water, a tyre track on dirt and small dust puffs at steps on dry dirt; they fade after a few
seconds (`scripts/story/ground_marks.gd`, `ground_mark`: two draw calls in all). Close-ups of the ground:
`tests/story/capture_ground.gd`; a video of the marks and the grass: `tests/story/ground_tour.gd` (how to run both is
at their top). Everything that moves loops with Godot's hourly
restart of shader time, so it never jumps (the looping helpers are in `town_noise.gdshaderinc`). The wind that
sways the bushes is a shader too (`piece_wind`, with `piece_wind_faded` for a bush that fades); it loops
by its own rule, every speed a whole number of turns an hour (`town_wind.gdshaderinc`, `piece_wind.gdshaderinc`).

The titans (`scripts/titans/` holds the loader `TitanModel`). Each is sculpted, rigged and animated by its own
script, `scripts/titans/blender/build_<id>.py`, on top of the shared steps in `titan_kit.py`, and keeps to the iPad
budget of 25k triangles and 6 MB (`tests/titans/test_titan_model.gd` checks it). Its body is painted by a baked colour
texture and normal map (scales, belly plates, spots), and a glowing one also by a glow picture (lava, embers),
embedded in the GLB as JPEG; Godot extracts them next to it (`<id>_<id>-colour.jpg`, `<id>_<id>-normal.jpg`,
`<id>_<id>-glow.jpg`), and their `.import` must say `compress/mode=2` (the normal map also `compress/normal_map=1`;
`tests/titans/import_titan.py <id>` sets them), or they take five times the iPad's memory (the test checks it). Hard parts have flat
colours. The export strips the colour profile Blender writes into the JPEGs (Godot 4.7 cannot read it and
the body would show white). Each `.glb.import` sets `import_script/path` to `scripts/titans/titan_import.gd`. Rebuild one (15 to 30 s):
`blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_<id>.py -- --out
assets/titans/<id>.glb --blend-dir <scratch folder>`. How to make a new one, and what it must meet:
`docs/titan-bar.md` (the nature family's own parts, moss, bark, leaves, flowers, vines, thorns, mushrooms and a toothy
grin, are in `nature_kit.py`).

Shape knobs and part maps (to change a titan's shape without editing its script) exist only for Diamondknite, Bubbo,
Blazehound and Drageen: each of those four build scripts names 4 to 8 knobs (horn or tail length, belly fullness, fin
or ear size...) in one `KNOBS` list, listed in `assets/titans/<id>.knobs.json`, and takes `--overrides <json>` ({knob
name: number}; a bad name or a value outside the knob's range is refused); with `--parts-out <json>` it writes the
part map `assets/titans/<id>.parts.json` (which part every vertex and every bit of the body texture belongs to: "Left
eye", "Tail", "Belly"). The GLB and how the game loads it do not change. Format and rules: `assets/titans/README.md`.
Checks: `tests/titans/titan_shapes.py` (`coverage`, `knobs` and `defaults` run in `tests/check.sh` through
`tests/titans/test_titan_shapes.gd`; `extremes` and `edges`, about 25 minutes, by hand after a change to a builder or
the kit; `extremes` also needs a mesh-check script that is not in this repository, see `assets/titans/README.md`).
Without Blender the test fails with SKIPPED unless `TT_ALLOW_NO_BLENDER=1`. Teeth and claws standing out of the skin,
not buried: `tests/titans/hard_parts.py` (no Blender; in `tests/check.sh` through `tests/titans/test_hard_parts.gd`).

| File | What | Triangles | Size (bytes) | Mesh notes |
|---|---|---|---|---|
| `assets/titans/diamondknite.glb` | Diamondknite, 1.85 m to the crest; smooth relaxed skin, soft painted scales and belly plates, crystal-shard spikes, three-claw hands, the sword in the card-right hand and the shield on a grip in the card-left fist; 26 bones; `idle` (2 s loop), `attack` (1.2 s: wind-up, fast slash, overshoot, tail follow-through), `hit` (0.6 s) and `walk` (1 s loop) | 14550 | 1628236 | UV overlap on the flat-coloured parts; 222 hidden back-to-back face pairs (helmet trim); lowest point 4 mm under the ground (toe claws) |
| `assets/titans/bubbo.glb` | Bubbo, the round puffer fish, 0.91 m tall, floating with its top 0.95 m up; smooth body with baked soft shade, bubble spots, cream belly, pink cheeks, eyes with a bold lid line, puffy rounded fins; 10 bones; moves with weight: `idle` (3 s bob, fins and tail lagging), `attack` (1.6 s: draws back and squashes, puffs up in a lunge, overshoots, lets the air out), `hit` (0.8 s) and `walk` (1 s loop, swimming on the spot) | 11806 | 844656 | UV overlap on the flat-coloured parts; floats 4.4 cm above the ground at rest and never touches it in any move (`tests/titans/test_titan_motion.gd`) |
| `assets/titans/blazehound.glb` | Blazehound, the fire dog, 1.42 m to the top of the flames, 1.79 m long; the card's sturdy build, smooth fur with baked soft shade, a mane and tail of soft curling flame locks (part of the body, painted red at the root to yellow at the tip), rounded ears; 22 bones; `idle` (3 s), `attack` (1.6 s: crouch, pounce, landing, a hop back), `hit` (0.8 s) and `walk` (0.8 s trot loop); paws held where they stand in idle, attack and hit (`titan_kit.plant_feet`) | 12848 | 1209600 | UV overlap on the flat-coloured parts |
| `assets/titans/drageen.glb` | Drageen, the winged dragon, 2.0 m to the wing tips; the card's big round head and eyes with lid lines, leaf belly, spots, shaped legs, softly cupped wing skins, smooth skin with baked soft shade; 24 bones; `idle` (3 s, slow wing beats), `attack` (1.4 s: wings drawn back, a fast forward sweep, overshoot, settle), `hit` (0.7 s) and `walk` (1.1 s loop); feet held where they stand in idle, attack and hit | 12920 | 1166516 | UV overlap on the flat-coloured parts; 1 hidden back-to-back face pair (a lid line on the skin) |
| `assets/titans/cinderpup.glb` | Cinderpup (the fire family, `docs/titan-bar.md`), the ember puppy, 0.80 m tall to the tip of its tail flame; deep orange-red fur with a cream muzzle, chest and belly, long hanging ear flaps ending in flame, fire painted into the ears and tail with curling flame tongues growing out of it, big cartoon eyes, a wide open smile; 30 bones; `idle` (4 s), `attack` (1.5 s: a play bow, a pounce, a hop back), `hit` (0.9 s) and `walk` (0.7 s trot loop) | 24698 | 2048732 | UV overlap on the parts painted by vertex; a few hidden back-to-back face pairs |
| `assets/titans/coalcub.glb` | Coalcub (the fire family), the charcoal bear cub, 0.76 m tall; soft dark fur with glowing ember spots and rings (a baked glow picture), glowing gold eyes, a grey muzzle and big nose; 21 bones; `idle` (3 s), `attack` (1.5 s: rears up and smashes both paws down), `hit` (0.8 s) and `walk` (0.9 s waddle loop) | 14412 | 1086808 | UV overlap on the flat-coloured parts; 10 hidden back-to-back face pairs |
| `assets/titans/magmite.glb` | Magmite (the fire family), the glossy lava blob, 0.76 m tall; drippy arms with glowing drops, hot glowing bubbles, big shiny eyes, a wide open smile; 18 bones; `idle` (2 s wobble), `attack` (1.4 s: squash back, stretch forward, wobble home), `hit` (0.8 s) and `walk` (0.8 s waddle loop) | 14072 | 1089852 | UV overlap on the flat-coloured parts |
| `assets/titans/magmaw.glb` | Magmaw (the fire family, Magmite's next stage), the lava brute, 1.53 m tall (1.76 m with its right fist raised, as it stands in every move); rock armour (big boulders on its shoulders, gauntlets round its forearms, rocks capping its fists), a wide open laughing mouth sunk into the head (dark, glowing deep inside) with a few big triangle teeth and two lower tusks, slanted angry glowing eyes under a heavy brow, lava dots and a hot belly; 18 bones; `idle` (2.5 s), `attack` (1.6 s: rears back and slams the raised fist down), `hit` (0.8 s) and `walk` (1 s stomp loop) | 13778 | 1524904 | UV overlap on the flat-coloured parts; 1 hidden back-to-back face pair |
| `assets/titans/emberclaw.glb` | Emberclaw (the fire family, Blazehound's next stage), the lava-rock golem, 2.3 m tall; dark rock plates with glowing cracks between them (wider and hotter towards a glowing core in the chest), rock plates on the shoulders, forearms and back, three thick claws per hand hooking inwards (dark orange root, glowing yellow tip) and the same on the toes, glowing eyes, rock teeth; 18 bones; `idle` (3 s), `attack` (1.8 s: a huge claw swipe), `hit` (0.9 s) and `walk` (1.2 s stomp loop) | 13358 | 1604776 | UV overlap on the flat-coloured parts; 1 hidden back-to-back face pair |
| `assets/titans/driplet.glb` | Driplet (the water family, `docs/titan-bar.md`), the glossy sky-blue raindrop, 0.77 m tall; one smooth drop with a leaning point, big brown eyes, a small smile, flippers and little feet, bubbles and light pooling low in it, and a splash round its point: one thick ring of water that runs down the forehead, with fingers ending in beads (its own picture, `driplet_driplet-splash.jpg`), gold sparkles and a baked glow; 39 bones, some of them for its face (brows, squeezed eyes, an open mouth); `idle` (4 s: looks to both sides, wobbles), `attack` (1.3 s: springs and throws its water forward), `hit` (1 s) and `walk` (0.73 s bouncy waddle loop) | 24892 | 2038664 | not measured |
| `assets/titans/splashfin.glb` | Splashfin (the water family, Driplet's next stage), the muscled surfing shark, 1.76 m tall with its left arm raised in a flex (as it stands in every move); navy skin with a lighter chest, pecs and abs, matt black sunglasses, a wide toothy grin, teal fins (head crest, back, shoulders, forearms, calves) and a long tail to a crescent fin; its surfboard and wave stay on the card; 22 bones; `idle` (2.5 s), `attack` (1.5 s: a big right hook), `hit` (0.8 s) and `walk` (1 s swagger loop) | 13236 | 1054544 | UV overlap on the flat-coloured parts |
| `assets/titans/tsunamaw.glb` | Tsunamaw (the water family, Splashfin's next stage), the huge whale sea monster, 2.63 m tall, rising out of a ring of teal wave (`water_kit.splash_sheet`) that hides where it meets the ground; jaws gaping (dark red inside, a tongue, big triangle teeth top and bottom), green jaw and belly, dark spots, tan barnacles, flippers, a back fin and a tail fluke; the wave and the body's foot never move; 15 bones; `idle` (3 s), `attack` (1.8 s: rears back gaping, lunges into a bite), `hit` (0.8 s) and `walk` (1.2 s surge loop) | 14480 | 1155772 | UV overlap on the flat-coloured parts; 265 hidden back-to-back face pairs where the wave's bands meet |
| `assets/titans/frostnip.glb` | Frostnip (the water family), the chubby ice seal pup, 0.66 m tall; ice blue (lilac in the shade) with big dark blue eyes, red cheeks, a white puffy muzzle, icicle whiskers, a fan of ice crystals on its tail and white snowflakes bent onto its skin (`water_kit.snowflake`); 21 bones; `idle` (2 s), `attack` (1.4 s: rears up and belly-flops forward), `hit` (0.7 s) and `walk` (0.8 s waddling scoot loop) | 14756 | 1485612 | UV overlap on the flat-coloured parts |
| `assets/titans/frostfang.glb` | Frostfang (the water family, Frostnip's next stage), the snarling ice wolf, 1.18 m tall, 1.52 m long; deep blue fur with spiky tufts and a bushy tail, cool white muzzle, ruff, legs and tail tip, angry glowing ice-blue eyes under a heavy brow, the jaw wide open (a jaw bone, a dark mouth, few big icy fangs), cut ice plates on the shoulders, forearms and shins with shoulder spikes, icy claws; 25 bones; `idle` (2.5 s), `attack` (1.4 s: crouches back, lunges with a snapping bite), `hit` (0.7 s) and `walk` (0.8 s prowl loop) | 13768 | 1358728 | UV overlap on the flat-coloured parts |
| `assets/titans/pebblump.glb` | Pebblump (the nature family, `docs/titan-bar.md`), the mossy pebble, 0.73 m tall; a round grey-brown stone dome with a cap of moss dripping down its sides (`nature_kit.moss`: clumps, not cells), an earthy underside, big round white eyes, a leafy tuft on top, short legs on stone feet; 18 bones; `idle` (3 s), `attack` (1.4 s: a head-butt with its whole weight), `hit` (0.8 s) and `walk` (0.9 s trot loop) | 14084 | 1064968 | UV overlap on the flat-coloured parts; 1 hidden back-to-back face pair; lowest point 6 mm above the ground at rest (the stone feet) |
| `assets/titans/mossling.glb` | Mossling (the nature family), the moss sprite, 0.72 m tall; a fuzzy round moss body, a leaf cap hugging its head with a sprout on top, big eyes, pink cheeks, an acorn carried on its back on a strap over its shoulder (the strap never rides the arm); 19 bones; `idle` (2.5 s), `attack` (1.4 s: a two-arm bash in a hop), `hit` (0.8 s) and `walk` (0.8 s waddle loop) | 14334 | 1162944 | UV overlap on the flat-coloured parts |
| `assets/titans/vinelet.glb` | Vinelet (the nature family), the vine sprout, 0.80 m tall; a body that is a rope of vines with a brown wooden one swelling down the belly into a big curl, hair of thick vines rolling back over its crown to a loop behind its left ear, big cream-and-olive eyes, hands of broad veined leaves on brown wrists, a tail with a big and a small curl; 37 bones, some of them for its face (eyes shut, a smile, an oh, a laugh); `idle`, `attack` (44 frames: a vine lash), `hit` and `walk` (its shape is `scripts/titans/blender/vinelet_shape.py`) | 24672 | 2461792 | not measured |
| `assets/titans/boulderback.glb` | Boulderback (the nature family, Pebblump's next stage), the rock turtle, 1.6 m tall; a huge grey boulder shell with moss on top and a brown rim, tan belly plates, rock plates on its forearms and shins over orange seams, a smug toothy grin (`nature_kit.grin`), cocky eyes, its left fist raised as on the card; 20 bones; `idle` (3 s), `attack` (1.6 s: a fist smash), `hit` (0.9 s) and `walk` (1.1 s stomp loop) | 14180 | 1359216 | UV overlap on the flat-coloured parts |
| `assets/titans/thornbeast.glb` | Thornbeast (the nature family, Mossling's next stage), the thorn beast, 1.1 m tall and 2.04 m long; a heavy, low green body with a big broad head, a cream jaw, a wide toothy grin with lower fangs, yellow eyes under heavy brows, crimson thorns curving back along its back and tail and brown rock plates (each rides one bone, so it keeps its size), flowering vines (blue, orange, purple), pale claws; 21 bones; `idle` (3 s), `attack` (1.5 s: a lunging charge), `hit` (0.8 s) and `walk` (1 s trot loop) | 14942 | 1479380 | UV overlap on the flat-coloured parts |
| `assets/titans/grovecolossus.glb` | Grovecolossus (the nature family, Thornbeast's next stage), the walking forest, 2.82 m to the top of its canopy; a giant of living wood with deep bark grooves and moss, a tall carved face (heavy brow, long nose, glowing green eyes in dark sockets, a wooden smile, a beard of roots and moss) in front of a canopy of cloud-like tree crowns on branches (dark underneath, leaves sticking out), long arms of braided roots to its knees with big splayed hands, mushrooms (some glowing), root feet; 18 bones; `idle` (3.5 s sway), `attack` (1.8 s: a two-arm smash), `hit` (1 s) and `walk` (1.4 s loop) | 14424 | 1497200 | UV overlap on the flat-coloured parts; 6 hidden back-to-back face pairs (leaves) |
| `assets/titans/rockcor.glb` | Rockcor, the mossy boulder on four stubby moss feet, 0.97 m to the middle buddy's moss; panda patches round two big eyes, a fluffy moss cap with curly lobes, three face-buddies (round stones with moss bushes, the middle one beaked); `idle`, `attack`, `hit` and `walk` | 14086 | 1452836 | UV overlap on the flat-coloured parts |
| `assets/titans/diamondhead.glb` | Diamond Head , the runner with a faceted diamond for a head, 1.14 m tall, a face on its table, teal knobs, a crystal gem, fur top and collar, red arms and legs; `idle`, `attack` (a headbutt rush), `hit` and `walk` | 11500 | 974688 | UV overlap on the flat-coloured parts |
| `assets/titans/rockceen.glb` | Rock Ceen , the three-headed vine golem, 2.0 m tall; a laughing x-eyed head, a happy middle one and a worried one in a brown cap with a blue gem, vines and moss, a red flower, red leaves, blue shards and a blue left fist; `idle`, `attack` (a fist smash), `hit` and `walk` | 14716 | 1487776 | UV overlap on the flat-coloured parts |
| `assets/titans/cristallord.glb` | Cristal Lord , the floating pink wisp wrapped in black hair ribbons, its lowest tendril 0.12 m up and its crystal 1.69 m up (1.57 m from tendril to crystal); one round pink face with big purple eyes, a red diamond mark, a crown of hair with a red crystal, a beard, pink halo blades, glowing pink fists; `idle` (float), `attack` (Cristl fist), `hit` and `walk` (a glide) | 13468 | 1101976 | UV overlap on the flat-coloured parts; lowest point above the ground (it floats) |
| `assets/titans/darklord.glb` | Dark Lord , the faceless shaggy beast, 1.9 m to its tufts (2.26 m to the tip of the flame in its raised hand); black-purple fur locks streaked pink, grey-purple chest fur, pink claws, the raised Dark Hand holding a pink flame; `idle`, `attack` (the Dark Hand thrust), `hit` and `walk` (a heavy stomp) | 14272 | 1186048 | UV overlap on the flat-coloured parts |
| `assets/titans/hackerlord.glb` | Hacker Lord , the one-eyed green croc-cat, 1.0 m to its crest, 1.45 m to its tail's hook; long toothy snout, black ears with green tufts, a spike crest, ball-tipped whiskers, two clawed front legs, a black-blotched serpent body coiling on the ground; `idle`, `attack` (Hack: a lunge and snap), `hit` and `walk` (the coil slithering) | 10440 | 992752 | UV overlap on the flat-coloured parts |
| `assets/titans/hackeen.glb` | Hackeen , the silver one-eyed sky serpent, floating with its lowest curve 0.17 m up and its crest 1.46 m up; a green smile, a fan of green crest spikes, green diamond marks, green arms with wrist rings, three-fingered hands, green ovals along the tail and a green tail fin; `idle` (hover), `attack` (Hack: a dart with both hands thrust out), `hit` and `walk` (swimming) | 8406 | 764144 | UV overlap on the flat-coloured parts; lowest point above the ground (it floats) |
| `assets/titans/rooktan.glb` | Rooktan (the ladder's top titans, `docs/titan-bar.md`), the mossy stone gorilla, 2.5 m tall; dark cracked-stone skin, a big head with a heavy brow and square jaw, long arms ending in head-sized stone fists, mossy grey boulders with orange lichen on the shoulders, lighter flat slabs on the chest and belly, thick legs on big stone feet; 18 bones; `idle`, `attack` (a two-fisted smash), `hit` and `walk` (a knuckle-walk stomp loop) | 13200 | 1302720 | UV overlap on the flat-coloured parts |
| `assets/titans/gnashor.glb` | Gnashor (the ladder's top titans), the plump upright crocodile, 2.5 m tall; a wide open grin of glowing cyan teeth, a pale plated belly, strong arms held out in front with big four-clawed hands, green scales with a bold ridge of dark back scutes, a ridged tail curling up behind; 26 bones (a jaw and tail bones); `idle`, `attack` (a lunging snap), `hit` and `walk` (a waddle loop) | 13508 | 1445960 | UV overlap on the flat-coloured parts |
| `assets/titans/skarn.glb` | Skarn (the ladder's top titans), the lilac storm eagle, 3.1 m tall to its wing tips; great raised wings of separate thick feathers in three layers with dark cloud swirls, a fluffy ruff, a big hooked beak, scaled shins, talons and a bundle of yellow lightning streaming from its right leg; 21 bones; `idle`, `attack` (a wing beat and dive), `hit` and `walk` | 14930 | 1530920 | UV overlap on the flat-coloured parts; one hidden back-to-back face pair where two feather quills cross |
| `assets/titans/abyssa.glb` | Abyssa (the ladder's top titans), the hovering kraken, 2.4 m tall; a crusted teal mantle with orange-brown blotches, huge glowing amber eyes, eight thick tentacles arching up round it with glowing blue and violet spots and suckers on their curls (baked glow); 35 bones; `idle` (floating), `attack` (the front tentacles lash), `hit` and `walk` (a drifting glide) | 14932 | 1502344 | UV overlap on the flat-coloured parts; the body floats above the ground on purpose |
| `assets/titans/obsidraan.glb` | Obsidraan (the ladder's top titans), the obsidian beast on four heavy legs, 3.1 m tall to its horn tips; a big blocky head of faceted black glass, glowing violet veins (baked glow), jagged shards down the back, rings of layered shards down the legs, glowing eyes and four violet crystal horns; 20 bones; `idle`, `attack` (rears and lunges), `hit` and `walk` (a heavy prowl loop) | 11354 | 1409720 | UV overlap on the flat-coloured parts |
| `assets/titans/crownadon.glb` | Crownadon (the ladder's top titans), the golden kaiju, 4 m tall to its wing tips; great raised wings of separate thick glowing feathers in three layers set with sparkles, a big head under a crest of lilac crystals, a smiling snout, golden armour plates on the chest, belly and shoulders, a ridge of plates down the neck and tail, glowing starlight sparkles (baked glow); 26 bones; `idle`, `attack` (rears back with the wings spread and slams its arms down), `hit` and `walk` (a stomping loop) | 14812 | 1644036 | UV overlap on the flat-coloured parts |
| `assets/titans/sparkit.glb` | Sparkit (the storm family, `docs/titan-bar.md`), the spark kitten, 0.88 m tall; cream fur with a soft lilac underside and tail, a light muzzle and brow tufts, a curly scalloped ruff, a tail plume of curls, pink-lined ears, big cartoon eyes, lightning-bolt whiskers and crackling arcs on chest, hips, head and tail; 24 bones; `idle`, `attack` (a crouch, a pounce, a hop back), `hit` and `walk` (trot loop) | 13584 | 1440380 | UV overlap on the flat-coloured parts; 7 hidden back-to-back face pairs |
| `assets/titans/voltjaw.glb` | Voltjaw (the storm family, Sparkit's next stage), the armoured storm wolf, 1.57 m tall as it stands (1.61 m at rest, the tail plume raised, which the family test measures); glossy armour plates standing off the skin, each riding one bone (`storm_kit.shell_plate`): five lime bands across the back, a lime helmet, lime plates over the shoulders and thighs each with a deep blue lightning bolt glowing cyan cut into it, lime bracers on the forearms and shins; an orange underside, gaping jaws (upper and lower jaw round a dark hollow glowing cyan, a snarling row of big jagged fangs, arcs across the mouth), slanted glowing eyes under a brow ridge, two-tone claws, a thick blazing plume tail of curls; a baked glow picture; 23 bones; `idle`, `attack`, `hit` and `walk` | 14648 | 1499184 | UV overlap on the flat-coloured parts |
| `assets/titans/stormzilla.glb` | Stormzilla (the storm family, Voltjaw's next stage), the storm-cloud kaiju, 2.44 m tall; dark storm-blue hide lumpy with cloud puffs (its back, crown, shoulders, thighs and flanks), a crown of yellow jagged spikes down its back and tail, arcs between the spike tips, thick lightning bolts running over its skin, a big broad head with glowing yellow eyes under heavy scowling brows, a grinning snout with big fangs, three claws a foot; 21 bones; `idle`, `attack`, `hit` and `walk` (stomp loop) | 14936 | 1569840 | UV overlap on the flat-coloured parts; 1 hidden back-to-back face pair; 5 enclosed parts (inside the grin) |
| `assets/titans/gustling.glb` | Gustling (the storm family), the baby breeze cloud, 0.83 m tall, floating; white puffs with a pale blue shade under them, a curly cream tuft on top, big dark shiny eyes, rosy cheeks and a small smile, striped blue-and-yellow wind curls on both sides; 10 bones (each curl, each eye and the smile on its own); `idle` (3 s drift), `attack` (1.6 s: breathes in and puffs a gust), `hit` (0.8 s) and `walk` (1 s drift loop) | 12400 | 943580 | UV overlap on the flat-coloured parts; 2 hidden back-to-back face pairs; floats (lowest point 15 cm up as it floats, 1 cm at rest) |
| `assets/titans/galeforce.glb` | Galeforce (the storm family, Gustling's next stage), the smug tornado, 1.41 m tall, hovering; a blue funnel with a rolled open top and a dark curl of wind inside it, layered blue, orange and purple wisps of wind peeling off it to points, winding purple wind bands and purple and orange wind streaks, a thin tail hooking up at its tip, big glowing cyan slanted eyes under heavy scowling brows, a sly smirk, slim crossed arms with fists, leaves, pebbles and orange cogs caught in its wind; 10 bones (a four-bone tail, each eye and the smirk on its own); `idle` (3 s sway), `attack` (1.6 s: leans back, spins a full turn as it lunges), `hit` (0.8 s) and `walk` (1 s loop) | 14536 | 1244912 | UV overlap on the flat-coloured parts; 10 hidden back-to-back face pairs |
| `assets/titans/zaplet.glb` | Zaplet (the storm family, one stage), the cheeky spark ball, 0.73 m tall, bouncing; deep orange with pale freckles, a crown of blue flame tongues over its top and back, big blue slanted eyes under cocky brows, a white toothy grin, blue nub feet, a yellow lightning trail; 10 bones (two for the crest, one for each bolt, each eye and the grin); `idle` (3 s bob), `attack` (1.6 s: winds back, dashes forward), `hit` (0.8 s) and `walk` (1 s, two hops) | 13124 | 986312 | UV overlap on the flat-coloured parts; 1 hidden back-to-back face pair; floats (lowest point 13 cm up) |
| `assets/titans/look/look_props.glb` | the look test's and Story Mode's field props (`docs/art-style.md`, "Trees, rocks and flowers"): `Tree_Trunk` (616), `Tree_Crown` (224 leaf cards, 448), `Rock_Big` (1052), `Rock_Small` (312) and `Flower` (17); the far tree (`Tree_FarTrunk` 85 and `Tree_FarCrown`, 39 big cards round a small dark heart, 98: `LookLod`, blended from the near tree by distance; Story Mode also draws the trees' shadows with it); `Rock_BigLow` (304) and `Rock_SmallLow` (90), the same rocks with fewer cuts for Story Mode's wild area; meshes only, drawn by `LookProps` with `look_leaves.png` and `look_bark.png`. Rebuild (a few seconds): `blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/look_props.py -- --out assets/titans/look` | 3022 | 126328 | UV overlap (the bark repeats, the leaf atlas is shared, the rocks' UV is a plain top-down one: their paint is vertex colours); one five-sided face (the flower's centre); roots under the ground on purpose; checked as two sets (the near props, then the far tree and light rocks), as the game draws them: in one file the two copies of each rock sit at the same spot and read as z-fighting |
| `assets/titans/compare/*-old.glb` | plain block-outs, only for the look test (`scenes/titans/showcase.tscn`); made by `scripts/titans/blender/build_block_outs.py` | 960 | small | none |

## Item models
The Tamer Ball, the four supplies (Potion, Big Potion, Wake-Up Berry, Lucky Charm), the coin and the first gym's
badge, in `assets/items/`. Our own designs. Made headless by `scripts/items/blender/build_items.py` (the ball:
`build_tamer_ball.py`, run the same way) on top of
`item_kit.py`: each part painted (soft colour from low to high, mottling, a lighter side to the sun, crease shade;
cut crystal shaded flat facet by facet), the paint baked into one colour texture (embedded as PNG; Godot extracts
it as `<id>_<id>-colour.png`, whose `.import` must say `compress/mode=2`), and the materials only say how it
shines: `M_Paint` (matte), `M_Gem`, `M_Gold`, `M_Glass` (see-through). Rebuild all (about a minute):
`blender -b --factory-startup --python-exit-code 1 -P scripts/items/blender/build_items.py -- --out assets/items
--blend-dir <scratch folder>` (`--only potion,coin` for some). Each stands with its origin at its bottom
middle, its front to +z. Show one with `ItemModel.make(id, tall)` (`scripts/items/item_model.gd`): the matte parts
toon-shaded like the titans, the shiny ones keep their own material (the toon light turns crystal facets white).
The shop sells them and the fight's bag uses them (`scripts/game/game_items.gd`). Checks:
`tests/items/test_item_models.gd` (every model loads, under 5000 triangles, at most 4 materials, its texture
compressed, standing on the ground at its size) and `tests/items/test_battle_ball.gd` (the throw, frame by frame,
for a catch and a break-out). Pictures of all of them from three angles under the style's light:
`tests/items/capture_items.gd` (how to run it is at its top).

| File | What | Triangles | Size (bytes) | Mesh notes |
|---|---|---|---|---|
| `assets/items/tamer-ball.glb` | the Tamer Ball, 0.19 m from horn to horn: a round crystal ball in big facets, its two halves rimmed in gold, hinged at the back; the lower in a gold setting of four leaf claws, the upper with two chubby horns, a ring with a small stone and a shield clasp with the horned T; a bright bowl and a star of light inside. Three meshes (Bottom, Top, Core), one material (`tamer_ball.gdshader`) | 4832 | 726748 | open edges where the crystal and the bowl end inside the gold rims |
| `assets/items/potion.glb` | Potion, 0.21 m: a round glass flask of red potion with a lighter surface line and bubbles against the glass, a rolled glass lip, a cork, twine wound round the neck and knotted, a paper label with a printed edge, stitches and a red heart, two glints on the glass | 3662 | 571624 | 38 hidden back-to-back face pairs (the label's print on its paper); 1 duplicate point (a tube's tip) |
| `assets/items/big-potion.glb` | Big Potion, 0.28 m, richer than the Potion: a tall shouldered bottle of blue potion (surface line, bubbles), a gold foot ring and a gold collar, a rolled lip, a cork under a red wax seal that drips down the neck with a stamped gold heart, a label with a gold printed edge, stitches and a gold heart, two glints | 4644 | 658608 | 31 hidden back-to-back face pairs (the label's print on its paper) |
| `assets/items/wake-up-berry.glb` | Wake-Up Berry, 0.19 m: three plump glossy purple berries of different sizes, each with a soft crease, a dimple holding a star of sepals and a bright highlight; a stem and two cupped leaves with raised midribs and side veins | 3160 | 1013864 | 6 duplicate points (the veins' tips); 1 hidden back-to-back face pair |
| `assets/items/lucky-charm.glb` | Lucky Charm, 0.17 m: a golden four-leaf clover with a cut green gem in its middle, on a stem tied with a red bow | 2208 | 715292 | 2 duplicate points (a tube's tip) |
| `assets/items/coin.glb` | the coin, 6 cm, standing on its edge: a raised rim, a milled edge, a ring of beads and the horned T on its face, a star on its back | 3208 | 353832 | 62 hidden back-to-back face pairs (the raised emblem's back on the face) |
| `assets/items/badge-1.glb` | the first gym's badge, 7 cm: a gold hexagon (the badge boards' slots are hexagons), navy enamel, the horned T in gold, a white stud at each corner, a pin on the back | 1652 | 319504 | 10 hidden back-to-back face pairs (the emblem's back) |
