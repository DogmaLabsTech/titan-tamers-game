# The titan bar: how a titan becomes a 3D model

Every titan starts as a picture on a card (`assets/cards/<id>.png`) and is built in Blender by a script, never by hand:
`scripts/titans/blender/build_<id>.py` sculpts it, paints it, gives it bones and moves and writes
`assets/titans/<id>.glb`. This page has the checklist a model must pass, the steps to make one, the tools, the
ready-made parts, and tips for the problems that come up most. The look itself (light, toon shading, colours, movement)
is in `docs/art-style.md`; the file formats are in `assets/titans/README.md`.

You need Blender 5.0 or newer and Godot 4.7, both on your PATH as `blender` and `godot`, and `xvfb-run` for the
pictures.

The shared steps and parts are in `scripts/titans/blender/titan_kit.py`: four legs, two legs, floating, wings, fins,
rock plates, leaves, flames, glow, cartoon eyes and mouths. Parts that belong to one family are in a module of their own
next to it: `water_kit.py`, `nature_kit.py`, `storm_kit.py`, `titans6_kit.py` and `ladder_kit.py`. `part_kit.py` joins round solids into one skin, with
`train_kit.py`, `deer_kit.py` and `shark_kit.py` for the families built that way. Four more give a titan
what paint cannot fake: `relief_kit.py` (real relief), `limb_kit.py` (legs with joints), `fire_kit.py` (fire that burns) and
`field_kit.py` (smooth fields: fur, lava, ice, stones). A builder has to ask for them: see "Relief, limbs, fire and sunk eyes" below. A new titan is one
new builder and the files it makes. A change to a kit reaches a titan only when its builder is run again, and every
builder uses `titan_kit.py`, so change the kit only when no part in it will do.

## Relief, limbs, fire and sunk eyes

Real relief, legs with joints, fire that burns and eyes set into the head can go into any builder. Each step stands alone:
take what the card asks for. Sparkit (`build_sparkit.py`, `sparkit_shape.py`) is the worked example: the numbers are for
its 0.89 m, so scale them with your titan.

1. **Modules:** `import limb_kit as lk` (a builder that calls `ladder_kit` `lk` keeps that: `import limb_kit as limbs`), `import relief_kit as rk`, and `import fire_kit as fk` for fire, next to `titan_kit as k`.
2. **Legs:** among the body's blobs, `lk.fore_leg(FRONT, s, thick=0.052) + lk.hind_leg(HIND, s, thick=0.055)`
   (two legs: `lk.arm(ARM, s)`, `lk.leg(LEG, s)`) in place of leg and paw blobs, with the same points the
   skeleton uses. `thick` is half a shin's width, `build` the muscle: 0.7 a slim pup, 1.5 a brute.
3. **Small forms:** give `soft_body` a `shape=` function that presses them into the sculpt before it is thinned out:
   `lk.pinch(...)` for a neck or waist, `lk.toe_clefts(body, toe, width=0.05, depth=0.022)` for each paw, `k.eye_rest(...)` only for a very
   big eye, then `k.eye_socket(body, HEAD, out, size)` with the eye's own numbers. `k.iron_folds(body)` right after
   `soft_body`. Nothing may move the skin after `bake_body`. Rocks and armour plates: `k.plate_seat(body, inside, out, half)` here, and
   `k.plate_on(bvh, inside, out, half, seed=n)` (`smooth=True`) with the same numbers later; the flat underside of `k.rock_on` hangs off a round limb.
   A plate's height runs up the body, on a back towards the tail; `up=` in both turns it.
4. **Eyes:** pass `bulge=0.2` to `k.cartoon_eye(...)`, or they stand out like goggles. An iris that glows (Magmaw's) is
   built in layers; `bulge` brings it in too.
5. **How it takes the light,** first lines of `shade(sh)`: fur `sh.fuzz(1.0, amount=0.75)`; scales `sh.rough(1.0, 0.56)` (under 0.5 reads as wet plastic); bare parts on fur
   (a nose, a horn, a pale muzzle), after it: `sh.plain(mask)`, then `sh.rough(mask, 0.2)` for a wet nose or horn, 0.7 for dull skin; water `sh.clear(1.0)` with `sh.rough(1.0, 0.15)`, only for a body made of water: a whale's or a shark's skin is wet, not clear, so `sh.rough` alone. Paint
   no white glints: the game draws them, where the sun is.
6. **Relief:** pass one to `bake_body(..., relief=...)`:
   `rk.fur_clumps(body, length=0.21, width=0.10, depth=0.004, strands=0.55, where=rk.by_point(coat))` for a coat, `rk.plates(...)` for rock, scales or bark,
   `rk.folds(...)`, `rk.muscle(...)`; several with `rk.together(...)`. Make it after everything that moves the skin. It moves the skin a little too: take
   `k.body_bvh(body)` after `bake_body`. `coat(co, n)` is 1 where the fur lies, 0 on nose and soles, and about 0.2 on the face,
   with a wide, soft border: where it stops at a line, the rest looks shaved. Scales: `rk.plates(..., lap=0.6)`, so they overlap.
   Few, big locks: a sixth to a quarter of the titan's height long; on a long, lean body wide and calm ones, or it looks streaky
   (1.4 m tall: `length=0.27, width=0.14, depth=0.016, strands=0.12`, with `ao=0.32` in `bake_body`). A coat is a choice:
   in this bright, simple town a calm or smooth one looks at home. Keep `sh.noise` down to fine strands. A build that stops with
   "the bake misses ...%" has a relief too deep for a tight spot (toes, lips, an ear on the head): fade it out there with `where`. What lies in the
   relief's grooves (lava, moss, dirt) is painted, and made to glow, with the mask `sh.groove()`; `sh.cracks` and `sh.scales` draw a pattern of
   their own that would run beside the plates, so leave them out where there is a relief.
7. **Fire:** one `fk.flame_mass(...)` per ear, tail or mane, then `fk.sink_under(body, fires)` before
   `bake_body` (it returns a list, as `k.flame_tongue` does; keep the coat's `where` at 0 under the fire), and `k.flame_licks(...)` in `shade` so the coat round it already burns.
8. **Build, import, look:** `tests/titans/import_titan.py <id>` (with a relief the normal picture is a `.png`: when it names a leftover
   `-normal.jpg`, delete that and its `.import`), then `capture_titan_kit.gd --each --titans <id> --times 0.5,0.0` and
   compare it with the card. Then the checklist below.

## The checklist

A titan is done when all of these are true. Each line names what checks it.

1. **It looks like its card** from the front, three-quarter, side and back, in the game's light, not only in Blender:
   `tests/titans/capture_titan_sheet.gd` puts the card beside the four views (see Tools). Check the colours there: the
   game's light and grade lift and wash colours out.
2. **The family reads as one family.** It shares its type's colours and parts with the others (fire: deep orange-red,
   painted flame tongues, glowing lava or embers, dark rock). Each stage is bigger and stronger than the one before it,
   at least 1.3 times as tall. The family tests in `tests/titans/` measure it (`test_fire_family.gd`,
   `test_water_family.gd`, `test_nature_family.gd`, `test_storm_family.gd`). Each lists its titans and evolution steps
   in constants at the top: add yours there.
3. **Budget:** under 25,000 triangles and 6 MB (`tests/titans/test_titan_model.gd`, every GLB in `assets/titans/`). Many
   titans need 11,000 to 15,000 triangles and 0.8 to 1.6 MB; the most detailed ones, such as Driplet and Voltjaw, need nearly all of it.
4. **Smooth, baked skin:** a sculpted, relaxed body with a baked colour picture and normal map. Hard parts (eyes, claws,
   rocks, flames) are separate pieces, painted by vertex; the kit does it. Glowing skin has a third baked picture,
   `<id>-glow`; a skin with fuzz, wet or clear spots has a small fourth one, `<id>-surface`.
5. **A clean mesh:** no loose parts floating off the body, no faces turned inside out, no two faces in the same place
   (they flicker, called z-fighting), no point without a bone. Look for them in the `.blend` in a posed frame as well as
   at rest. Overlapping UVs on flat-coloured parts are fine (they need no unwrap), and so are hidden faces where a part
   sinks into the skin.
6. **Four moves with weight:** `idle` (a loop), `attack`, `hit` and `walk` (a loop), sampled on every frame through key
   poses: anticipation, the strike, overshoot, settle. Loops meet themselves, and moves end on the pose they start from
   (`test_titan_model.gd`). A titan has at least 10 bones.
   A move starts out of a swaying idle: `attack` and `hit` are wholly themselves after 0.12 s, `walk` and the idle after
   them after 0.3 s (`TitanModel.blend_of`; a titan whose idle sways too far for that has a longer time of its own:
   `SLOWER`). Measure it with `tests/titans/measure_blends.gd -- <id>` when you change a move. A strike in a fight lands
   about 0.3 s in, so show the wind-up before that.
7. **Feet stay put:** a standing foot stays where it touched down, no skin goes below the ground in any frame, not even
   while a move blends into another, and no bone snaps there. The checks are in `test_titan_motion.gd`; the family tests
   above, `test_ladder_family.gd` and `test_titans6.gd` run them on their titans.
8. **Teeth and claws show:** `tests/titans/hard_parts.py` fails on one buried in the skin.
9. **Imported right:** the `.glb.import` uses `scripts/titans/titan_import.gd`; the colour, normal, surface and glow pictures are
   compressed (`compress/mode=2`, the normal map also `compress/normal_map=1`). The moves come in exactly as built: Godot's animation optimizer
   is off, because it moves feet (`test_titan_import.gd` allows 2 mm). `tests/titans/import_titan.py <id>` sets all of it.

## The recipe

1. **Read the card** and write down, in the builder's top comment, what must show: the body shape, the colours, the
   face, the parts, the height (stage 1 about 0.8 m, stage 2 about 1.4 to 1.7 m, stage 3 about 2.3 m or more), and the
   four moves in a few words.
2. **Copy the nearest builder** as a start and keep its order of steps:

   | For | Start from |
   |---|---|
   | four legs | `build_coalcub.py`, `build_cinderpup.py`; heavy: `build_thornbeast.py`; open-jawed: `build_frostfang.py` |
   | two legs | `build_magmaw.py`; small plants: `build_mossling.py`, `build_vinelet.py`; a boulder on its back: `build_boulderback.py` |
   | a big golem or giant | `build_emberclaw.py` (rock), `build_rooktan.py` (cut stones and moss), `build_grovecolossus.py` (tree) |
   | a dome on short legs | `build_pebblump.py` |
   | a smooth, molten blob | `build_magmite.py` |
   | a body of cut ice | `build_frostnip.py` |
   | armour plates | `build_voltjaw.py` |
   | long arms that curl | `build_abyssa.py` |
   | a floater | `build_bubbo.py`, `build_gustling.py` |
   | wings | `build_drageen.py` (skin), `build_skarn.py` (feathers) |
   | rising out of water, no legs | `build_tsunamaw.py` |
   | a long body on the ground | `build_hackerlord.py` |

3. **Sculpt the body** from blobs (`k.labelled`, `k.chain`, `k.path_chain`) and `k.soft_body`. A body budget of 9,600 to
   11,500 triangles leaves room for the hard parts. Voxel 0.006 m for a small titan, 0.009 to 0.011 m for a big one.
4. **Paint:** `base_colour` (per-vertex colour) and `masks` (three soft masks, edge at 0.5), then a `shade` function
   (`k.Shader`: regions, noise, spots, cracks, glow) baked by `k.bake_body`. When the skin glows, call
   `k.bake_body(..., keep_paint=True)` and then `k.bake_glow`: the glow is painted from the same vertex fields. Paint
   deeper and more saturated than the card (see "Colour and light" below).
5. **Hard parts** from the kit (see the parts list), each placed by a ray onto the skin so it sits on it.
6. **Skeleton:** `k.quadruped_bones` or `k.biped_bones` (plus extra bones such as ears), `k.build_rig`, `k.skin_body`,
   `k.attach_parts` (which bone each part rides).
7. **Moves:** key poses through `k.keyed` and `k.sampled`; walks from `k.quad_walk` or `k.biped_walk`, a floater's bob
   from `k.float_bob`. Then, in this order: `k.plant_feet` (holds standing feet; the build fails and names the foot and
   frame when a held foot is out of reach: lower the hips less or lift that foot earlier), `k.lift_feet` (no foot bone
   below the ground) and `k.ground_soles` (no sole skin below the ground).
8. **Finish:** `k.finish` joins the parts, exports the GLB and saves the `.blend`. Run the builder:

   ```
   blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_<id>.py -- \
       --out assets/titans/<id>.glb --blend-dir <scratch folder>
   ```

   `--texture-size 512` is quicker for a first look at the shape.
9. **Check the mesh** in `<scratch folder>/<id>.blend` (point 5 of the checklist).
10. **Import it:** `python3 tests/titans/import_titan.py <id>`. It always runs Godot's import first, so run it again
    after every rebuild.
11. **Look at it in the game's light** with `capture_titan_sheet.gd`, beside the card. Fix what differs and go back to
    step 3. Expect to do this several times.
12. **Look at the moves:** `capture_titan_sheet.gd --frames <folder> --move <clip>` for each move, and step through the
    frames.
13. **Test it:** add the titan to its family's test (or write one for a new family, as `test_storm_family.gd` extends
    the fire one) and its teeth and claws to `CHECKS` in `tests/titans/hard_parts.py`, then run

    ```
    godot --headless --path . --audio-driver Dummy --script tests/titans/test_fire_family.gd
    python3 tests/titans/hard_parts.py <id>
    tests/check.sh
    ```

14. **Commit** the builder and everything it made (`assets/titans/<id>*`). A sheet beside the card and a video of the
    moves help in the pull request; don't commit them.

## Tools

- `tests/titans/capture_titan_sheet.gd`: the card beside the model from the front, three-quarter, side
  and back, in the game's light and toon look. Run on a hidden screen (`env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1600x400x24"` with `--rendering-driver opengl3`, the
  usage at the top of the script), `-- --titan <id> --out <png>`; `--frames <folder> --move <clip>` saves every frame of a move instead.
- `tests/titans/capture_titan_kit.gd`: close pictures of titans standing in Story Mode, by day and night (`-- --out <folder>
  --titans <id>,<id> --times 0.5,0.0 --views pair,face,face2,side,back`). Use it for skin, eyes and gloss. `--each` instead gives every titan one
  strip an hour: front, three-quarter, side, back.
- `tests/titans/titan_kit_checks.py` (run by `test_titan_kit.gd`): checks what the kit promises on a small throwaway body: relief, the
  surface picture through the export, eye sockets, limbs.
- `tests/titans/titan_views.py`: the same sheet rendered in Blender from the `.blend` (`--move <clip>
  --at <seconds>` poses it first). Quicker for shape; the colours are not the game's.
- `tests/titans/import_titan.py <id>...`: Godot's import plus the import settings every titan needs.
- `tests/titans/glb_stats.py <file.glb>`: a model's triangles, size, bones, clips and bounds.
- `tests/titans/kit_parts_smoke.py`: builds a throwaway titan from kit parts that few titans use (wings, fins, leaves,
  floating, flame locks and their paint, a glow region, a rock). Run it after any change to the kit.
- `tests/dex/capture_dex.gd -- --out <folder> --all --shots <id>`: a titan's page in the Titan-dex.

## The kit's parts

In `titan_kit.py`, section 7 onwards (`k`), and three modules next to it: `limb_kit.py` (`lk`), `relief_kit.py` (`rk`), `fire_kit.py` (`fk`).

- **Four legs:** `k.quadruped_bones(spine, front, hind, tail, extra)` (Blazehound's bone names) and
  `k.quad_walk(t, swing, fold, bob, sink, tail, tail_swing, roll)`.
- **Two legs:** `k.biped_bones(spine, arm, leg, tail, extra)` (Drageen's names) and `k.biped_walk(...)`.
  A hand goes back as its own foot goes forward. An arm or wing held out to the side does that by a turn about the upright (Drageen,
  Skarn), and a broad chest that turns the other way undoes it (Diamondknite). `tests/titans/test_titan_whole.gd` (`SWINGING`) checks it.
- **Limbs with joints:** `lk.fore_leg`, `lk.hind_leg`, `lk.arm`, `lk.leg` (blobs with shoulder, elbow, thigh, knee and hock from the skeleton's own
  points), `lk.pinch` (draws a neck or waist in), `lk.toe_clefts`.
- **Relief:** `bake_body(..., relief=)` presses a height into a dense copy of the body and bakes the pictures from it, so it costs no
  triangles; the body follows the broad part, soles stay flat. The normal and surface pictures then travel as PNG (about 1.2 MB more a titan):
  a JPEG bends the locks by a quarter of their own tilt. `rk.fur_clumps`, `rk.plates`, `rk.folds`, `rk.muscle`, `rk.together`, `rk.by_point`.
- **How a spot takes the light:** `sh.rough(mask, value)`, `sh.fuzz(mask)`, `sh.clear(mask)`, `sh.plain(mask)` (takes both off again); a body that calls none gets no surface picture and
  one even gloss.
- **Fire:** `fk.Lick`, `fk.flame_mass` (licks fused into one skin; the game cuts and colours it), `fk.sink_under`.
- **Floating:** `k.float_bob(t, height, bob, squash)`; keep the lowest point above the ground in every move.
- **Wings and fins:** `k.wing(...)`, `k.wing_skin(...)`, `k.scalloped(...)`, `k.fin(...)`.
- **Rocks:** `k.rock(...)` and `k.rock_on(bvh, inside, out, half, sink, seed)` (a boulder or plate on the
  skin, flat faces); `k.plate_on(bvh, inside, out, half, seed)` with `k.plate_seat(...)`: a chunky plate whose rim follows the skin, in a lip.
- **Leaves:** `k.leaf(base, direction, normal, length, width, curl, fold)`.
- **Flames:** `k.flame_tongue(...)` (one closed tongue painted from a deep red root over orange to a yellow tip; the game makes it glow and lick) and
  `k.flame_cluster(...)` (a few tongues rising together). So a flame grows out of the fur: paint the fire into the coat
  with `k.flame_licks(sh, mask, ember, orange, yellow)`, root the tongues inside the ear or tail and pass the coat's
  colour there as `root=` (the root is lit like fur and swells into the flame). Cinderpup makes its own, fuller flames (`build_cinderpup.py`);
  `k.FLAME_PALETTE` holds their materials. For fire that burns: `fk.flame_mass` (above).
- **Glow:** `Shader.cracks` (lava between rock plates), `Shader.glow_spots` (embers, lava dots),
  `Shader.glow_region`, `Shader.add_glow`, baked by `k.bake_glow`.
- **Faces:** `k.cartoon_eye(...)` (one painted dome laid on the skin: iris lit from below, deep pupil, catch lights,
  tapered lid line; `white=` adds the white round the iris, `look=` moves the gaze, `slant=` for an angry eye,
  `blink=False` for eyes that never close; a glowing iris is built in layers, without a white),
  `k.eye_rest(...)` (flattens the skin a little under a big eye, so it keeps its shape from the side: call it on the
  soft body, before painting), `k.eye_socket(...)` (a hollow and a low brow round it, so the head covers the eye's edge; with `bulge=0.2`),
  `k.iron_folds(body)` (smooths a folded corner that would catch the light as a white chip: right after `soft_body`),
  `k.open_smile(...)` (a wide happy open mouth with a tongue), `k.toothy_mouth(...)` (a big grin of pointed
  teeth), `k.laughing_mouth(...)` and `k.fang(...)` (a wide open mouth with a few triangle teeth and
  tusks; with `k.hollow(...)` sunk into the head), `k.on_skin(...)` (lays a thin shape onto a round jaw),
  `k.curve_on(...)` (a line along the skin), `k.claw(...)` (`rings=` for a hooked claw),
  `k.two_tone_claw(...)` (a hooked claw in a root and a tip part), `k.cone(...)`.
- **Feet:** `k.plant_feet`, `k.lift_feet`, `k.ground_soles`.

Painted detail, on the `Shader` (`sh`) inside a builder's `shade`:

- **Molten or melted things:** `field_kit.py`: body, limbs and drips as smooth fields run together (`f.tube`, `f.melt`), the mesh laid exactly on
  them (`f.skin_of`); metaballs show as lumps on a shiny skin. A drip's bead stays round in a squash only if its arm does not hang under the bone
  that squashes (`free_arms`) and each drip rides one bone as a whole (`arm_weights`, both in `build_magmite.py`).
- **Drawn marks on the skin:** a snowflake or a sliver of light is a picture or a shape the bake's shader lays on from outside
  (`shade_with` in `build_frostnip.py`): sharp however few triangles the skin has, and it can never stand off a round head as a part does.
- **Many marks at once:** eighty embers as shader nodes take minutes to bake. Work out one picture instead: `f.where(ob, size)` gives the place and the way out of
  the skin under every pixel of its net, `f.picture` hands the result to the shader (`heat_picture` in `build_coalcub.py`: how deep in an ember each spot lies, one number
  that gives the glow, the red rim, the orange and the yellow heart). Keep a mark off the edge of a tuft (`split`), or it breaks in two.
- **Tufts of fur:** `f.Tuft` is one big tuft as a smooth field; melt it into the coat it grows from (`f.onto` finds its root). Few, broad and close to the coat reads as fur, many
  or thin ones as leaves. Tufts leave folds narrower than a cell: `f.skin_of(..., close=True)` fills them. A tuft rides the part it is rooted on, and where a leg folds up under one,
  look at the walk from behind.
- **Eyes squeezed shut:** a small drawn line on a bone of its own, folded away at rest, takes the eye's place in a hit or a blink (`lash.L/R`, `act_face` in `build_coalcub.py`).
- **A blink of its own:** the toon shader shuts a painted eye up and down only, so one that lies on a round cheek leaves a dark patch there for a moment. Such a titan blinks in its
  `idle` instead: `k.cartoon_eye(..., blink=False)` and an `idle` row in `EYES` (`build_voltjaw.py`, `build_frostfang.py`). Look for the patch with `capture_titan_kit.gd`, from the side.
- **Shaggy fur, not petals** (`build_frostfang.py`): draw the tufts out to keener points (`f.Tuft(..., sharp=1.15)`), give two of every three a smaller one beside it (`grow(..., forked=True)`), and
  paint each dark at the root and light at its end, the light starting in a jagged line across it (`paint`). A tuft that hardly stands off the skin sinks in and shows as a lump: leave it out.
- **Cut ice:** `ice(corners)` in `build_frostfang.py` makes a block round a few corners: flat faces, no two of one tone, a line of light along each edge, wider on some than on others,
  slanting bars of light on the largest. Several overlapping blocks read as armour, one big block as a crate.
- **A walk without twitching legs:** legs that are nearly straight jump when `lift_feet` bends them back frame by frame. Lay the paws' path on the ground and bend the legs to it
  (`step_out` in `build_coalcub.py`), the body rolling up over the side that carries it.
- **Armour as fields:** give every part its own field (`part_fields` in `build_voltjaw.py`) and melt them with a small softness: plates stand off the skin with a clean step and the whole
  is still one skin. The same fields give the paint (each spot has the colour of the nearest part, with a dark line where two are equally near) and the weights (a plate
  moves as a whole, a joint bends under the plate above it). Where a joint opens as it bends, leave out the dark line and paint the limb one plain colour, or the gap reads as a hole.
- **Heaped clouds** (`CLOUD` in `build_stormzilla.py`): puffs as balls of their own size, laid by hand and melted with a small softness, a dark line where two meet. Even rows of
  one size read as a cobblestone wall.
- **Crystals** (`crystal` in `build_stormzilla.py`): a ragged flat outline drawn from the card, thick in the middle, each facet a tone of its own by how it faces a drawn sun. Never let the kit
  turn loose facets outwards: it guesses wrong for some and leaves holes; turn them by their winding.
- **A mouth that shuts at rest and opens wide:** build the jaw a few degrees open (`OPEN`, `swung`), or the lips melt into one and tear when it roars, and let every move shut it (`biting`).
- **A net of large pieces:** `f.lay_charts(ob, piece)` lays a few hundred charts, one or more to a part, in place of thousands of crumbs: painted lines stay sharp. `f.fill_round` fills the
  picture round them, so no dirt shows along their edges when the game draws it small.
- **Long arms that curl** (`build_abyssa.py`): each tentacle is a skin of its own, rings of points square across a rope (`tentacle_skin`), so it bends without
  creasing; it comes out of a ringed cuff that belongs to the body as out of a sleeve, which hides the join. Its weights go by how far along it a point is (`shares`).
  A big swing is posed by which way each link points (`laid`), not by angles added up: those curl it into a knot. Then `on_the_ground` turns one joint until its
  lowest point touches the ground. `crossings` measures how deep neighbours pass through each other in every move and stops the build over 5 mm (`TOUCH`): keep sideways swings small.
- **A long open jaw** (`build_gnashor.py`): each jaw is a box along its own line from the hinge (`Jaw`), hollowed from inside; the build stops if a tooth's root is off its
  jaw. The skin under the jaw hangs partly on the neck (`loose`) and has a soft shade in place of a dark line, or it smears when the head goes back. Give the tongue and the gullet a wide,
  soft join: in a narrow fold beside them the thinned skin crosses itself. Look at the frame where the jaws shut: they stop about ten degrees short, or a fang comes out through the other jaw.
- **Scales on a bent arm** (`around` in `build_gnashor.py`): lay them on each straight length by itself and keep whole ones only, away from the elbow; along one bent line they break into splinters.
- **Blinks look wrong in OpenGL pictures:** Godot's OpenGL renderer hands a boned skin's shader wrong tangents, so an eye drawn there shuts to a brown patch and bumps are lit
  askew. The model is not at fault: `test_titan_whole.gd` checks the tangents. Look at a blink in the Mobile renderer.
- **Wings drawn flat** (`Wing` in `build_skarn.py`): draw the card's wing in a plane of its own (out, up), layer over layer, each a flat shape with a thickness, and let `bent` cup the
  whole. Give each layer clearly more thickness than the one it lies on (quills 3 cm, scallops 4, clouds 6, front edge 8): where two come within a few millimetres they break up into dark
  crumbs. The clouds swell in the middle (`puffs`), and swirls are painted, each on one layer only. A foot that grips needs a bone for its toes.
- **Paint by numbers:** `Paint` in `build_abyssa.py` works out each pixel's colour and glow from where it lies (how far along and round a tentacle, which scale), so
  a stripe or a sucker's ring stays sharp however thin the skin is made.
- **A body of stones** (`build_rooktan.py`): a stone is a field of flat faces with soft edges (`Stone`), stones that move together are one closed skin on one bone
  (`PIECES`), so rock never bends or stretches; let neighbours sit a few cm inside each other and the joints stay shut. Lift the shoulder boulder along with
  a raised arm (`shoulders`), or the arm comes out through it. Moss is part of the stone's own field, a raised cap whose lower edge hangs in tufts (`Stone.mossy`), and the paint
  asks the same function where it lies. Too thick a moss on a small stone tears the skin: the build stops and names the piece.
- **Hair as strands** (`Strand`, `bunch`, `combed` in `build_cristallord.py`): long hair is a bundle of tapering ropes that wind about one drawn path and part at its end, hair on a
  head is ropes combed over a ball. Each measures how far along and across it a point lies, so the paint can lay one thin shine to a lock, side by side in a band; two shines to a
  lock read as wood grain, a wide one as a leaf's rib. A hair arm must leave its head clear of the locks beside it, or raising it pulls a dark sheet out of them.
- **More than one mouth** (`MOUTHS`, `MOUTH_NOW`): drawn lines and an open mouth lie on the skin, each on a bone of its own; all but one are folded small, just under the skin.
- **A mouth built open** (`build_crownadon.py`): built shut, its lips melt together and the paint inside is lost. So the jaw is drawn shut, swung down 15 degrees about its hinge
  (`swung`) and only then joined to the head; every move turns it back up 3 degrees further than that (`SHUT_JAW`), its lip just inside the upper one. The top of the neck
  shows behind the tongue then: paint it as part of the mouth. Hard parts look paler in the game than their numbers (their colours sit on their points): pick them darker and
  richer than the skin next to them.
- **Wings of skin** (`Wing` in `build_drageen.py`): drawn flat like Skarn's, but as two parts: `spar`, round bones along drawn lines, and `web`, the skin inside a drawn hem, 2.5 cm
  thick and pushed out behind where it is furthest from a bone, so it catches the light like a sail. Spots strewn on the fields themselves (`strew`), not on the net's points, stay
  where they are when a shape knob or another computer makes a slightly different net. A saturated red on blue bleeds to lilac in the game's compressed pictures: give it a darker rim.
- **A body along one path** (`WAY`, `mark_out`, `GIVE` in `build_hackeen.py`): a serpent is one smooth rope through drawn points. Its marks sit at shares of that path, front and back,
  each laid flat on the skin there, so they follow when the path is redrawn. A tail that folds under itself reads as a bent leg from the usual three-quarter view: lead the fold
  towards the viewer, bring the rest back behind it, leave daylight between the two, and let the joints in the fold give least.
- **A serpent that knows its belly** (`Serpent`, `KNOTS`, `ovals` in `build_hackerlord.py`): each point of its path also says which way the belly faces, so however it winds, the
  paint knows the way round it: ovals over the back, a pale belly with plates. Slide each skin point along the path until it lies square to it, or spots smear on the outside of a bend.
  A coil on the ground bends least when its bones hang from the root and slide; the part that rises swings from the last of them.
- **A jaw of its own** (`Snout`, `build_jaw`): a swept snout's lower jaw is a second closed piece on its own bone, its flat top in the upper one: it opens with nothing to stretch.
- **Shaggy fur** (`Lock`, `shaggy`, `ring` in `build_darklord.py`): every tuft is a big blade with one smaller companion beside its root, set in rings that overlap like roof tiles,
  and all of it melts into one skin. The paint picks the tuft a spot belongs to by the smallest distance *without its sign*, or a deep tuft wins over the one that shows. Hanging
  sleeves and fringes want at least 1.2 cm of air to the body and legs, measured in the resting pose: nearer than that the net joins them and an arm that lifts pulls strings of
  skin along. A flame in its hand is `fire_kit.py`'s, on bones of its own that sway; its light heart keeps its own colour in every kind of fire (`look_toon.gd`).
- **A cut gem** (`cut` in `build_diamondhead.py`): a hull round a few corners, laid so the facets come out as the card draws them (keep the corners of a facet that holds a
  face in one plane). Each facet has one tone by the way it looks, deeper towards its foot, a rim no wider than 3 mm that is bright only round the front facet, and a few get a
  spark, a small bright copy of themselves in the corner nearest the sun. Bright rims of one width on every facet read as a wire cage.
- **A ruff of fur** (`shoulder_fur`, `mat`): tufts laid with `f.onto` where a line from inside leaves the bare body, so they drape over it and none dives through; under
  them a mat 1.3 cm thick, or each tuft stands alone like a leaf.
- **Blocks over a glowing body** (`build_obsidraan.py`): one skin of three layers. A smooth body that glows and bends (`core`); a crust of flat-faced blocks round points
  strewn over it, with a crack between any two that opens or shuts from place to place (`Crust`, `gap`); and the bigger rocks and shards set by hand (`block`, `shard`).
  Each block rides one bone. What stretches in a big move is the crack, so where two blocks ride different bones it is always open, and lit evenly: a shut one smears its
  edge lines across the gap. Next to a block the glowing body goes along with it (`stuck` in `set_weights`), or the seam tears into spikes. Flat faces read as glass when each
  has a tone of its own, big ones are cut once more by a change of tone, and shards run from a dark root to a light tip.
- **Hewn stone** (`Hewn` in `build_rockceen.py`): build the shape as smooth fields first, spread points evenly over it and cut a flat face at each: chiselled planes on a skin that still
  bends at its joints. The paint asks which face a spot is on: a tone for each, a dark crack between some, a worn light edge between others. Leave the front of a head uncut (`calm`), or an edge
  runs through an eye.
- **Moss that belongs:** lay it in runs, a line of spots that overlap (`runs`): over the shoulders, down the outside of an arm, round a leg. Single patches read as stickers. Its tufts are part of
  the field and the paint uses the same cells, so every tuft is light on top. Two heads side by side need a gap (`apart`), or their caps grow into one.
- **Arms by where they point** (`reaching` in `build_rockceen.py`): a key pose adds a push (left, back, up, seen from the chest) to the way the upper arm and the forearm lie at rest; heavy arms swing up and round without a twist.
- **Moving a kit eye's points** (to set it deeper) spoils its lights and tangents, and the game shuts the eye along those: call `f.light_flat(ob, nrm)`
  after it, on every painted part of the eye. It also takes off the faces that look back into the head: in the game those move the wrong way in a blink, a thin
  dark line across the skin. `tests/titans/test_titan_whole.gd` checks every painted eye.
- **A titan that is all head:** a fight turns the bones `neck` and `head` (`TitanGaze`, up to 42 degrees) and moves loose `drop.*` bones along with them.
  So everything that belongs to the face, and everything a drop falls from, has to hang from those two: on a body without a neck put them low and
  the rest of it on them (`bones` in `build_magmite.py`). `tests/titans/test_titan_turn.gd` checks it; look at it with `capture_titan_sheet.gd --turn 42`.
  Such a titan bows with its whole body, so it also needs a smaller droop: `TitanGaze.ALL_HEAD`.
- **Fur:** `sh.fur(weight, length, width)`: brushed tufts, darker at the root and lighter at the tip, combed down the sides
  and back along the top, in the colour and the normal map. `weight` is a mask: keep it off noses, pads and horn.
- **Water and slime:** `sh.water(deep, light, size, amount)`: soft light and dark pools under the surface.
- **Soft marks:** `sh.oval(centre, facing, half, turn, soft, bend)` is a mask for a spot, cheek or glint laid on the body;
  `sh.tint(mask, colour, amount)` paints it. A gloss glint also wants a lower roughness there.
- **Shade:** `bake_body` adds a slow warm-to-cool drift over the whole body and a colourful crease shade with lighter ridges
  (`rich=0` switches both off); `finish()` paints every separate part darker where it meets the skin (`contact_shade`).

Water parts, in `water_kit.py` (`w`):

- `w.splash_sheet(bvh, centre, mats, height, tongues, ...)`: one wavy sheet of water round the skin, painted from clear
  water at its foot to white foam along its crests, a drop at each tall crest, `bubbles=` in it, sparkles (Tsunamaw's
  wave). Driplet's splash is a smooth field of its own, `splash_field` in `driplet_shapes.py`.
- `w.snowflake(...)`: a six-armed flake bent onto the skin.
- `w.ride_together(body, parts, at)`: a face's parts all ride one set of weights.
- `w.gape_surface(bvh, air, direction)`: where a ray from the air of an open mouth meets a jaw. Root teeth there.
- `w.WATER_PALETTE`: the water's materials.

Nature parts, in `nature_kit.py` (`nk`):

- **Skin:** `nk.moss` (clumps with fuzz between them), `nk.bark` (grooves running along the body), `nk.stone` (plates
  and speckle); each paints a mask of the `k.Shader`.
- **Plants:** `nk.leaves` (many leaves in one part; with `vein=`, each a `nk.veined_leaf` with a pale mid-rib in a
  second material), `nk.flower`, `nk.stem` and `nk.vine_tube` (a tube that never twists, so its sides never cross),
  `nk.curl_points` (a spiral), `nk.smooth_path`, `nk.leaf_cap` (a leaf hugging a dome, laid onto the skin by rays),
  `nk.acorn`, `nk.mushroom`, `nk.thorn` (a hooked `k.claw`).
- **Faces:** `nk.white_eye` (a big white eye with `k.cartoon_eye` laid on it and an outline), `nk.grin` (a toothy grin
  laid on the jaw: a dark opening, tooth tiles 2 mm clear of it, a lip line).
- **Weights:** `nk.ride_chain` (a part bends along a chain of bones, as a tail vine), `nk.pin_region` (a region of the
  body follows one bone, as a shell or a canopy on the chest), `nk.ride_heaviest` (each hard part rides the one bone
  under it, so thorns and plates never bend like rubber: "skin" parts stretch with the skin), `nk.drop_bones` (takes
  some bones off a skinned part, as a strap off the arm it lies beside).

Storm parts, in `storm_kit.py` (`st`):

- **Lightning:** `st.bolt(...)` (a flat zigzag bolt of two nested layers, yellow outside, a pale core;
  `st.BOLT_PALETTE`), `st.arc(st.arc_points(a, b), ...)` (a thin crackling tube between two points, cyan).
- **Wind:** `st.swirl(...)` (a flat ribbon winding into a spiral with a stripe), `st.cog(...)`; Galeforce's loops of wind are its
  builder's own (`Loop` in `build_galeforce.py`).
- **Fur:** `st.locks(...)` (curly locks round a spot, metaballs for the sculpt: a ruff, a tuft, a plume).
- **Armour:** `st.shell_plate(...)` (a real plate cast onto the skin, standing off it, to ride one bone
  rigidly; for plates that are part of the skin see "Armour as fields"), `st.on_plate(...)` (bends a
  flat part such as a cut bolt onto a plate's curve), `st.zigzag(...)` (the jagged path a bolt follows).

## What made a titan look unlike its card, and the fix

What a part tends to look like when it goes wrong, and what works instead. Look at every part at the size it has in a
fight as well as close up. The titan named is a working example.

### Colour and light

| Problem | What works |
|---|---|
| Colours pale and flat in the game | Paint deeper and more saturated than the card, and check them only in `capture_titan_sheet.gd` |
| Ice blues wash out to white, whites turn cream | Much deeper blues; paint whites a cool blue-white, because the warm sun turns a neutral white cream (Frostnip, Frostfang) |
| Pale fur turns peach | Paint it cooler, with a lilac underside (Sparkit) |
| Pinks and flames come out nearly white | Colours well below full brightness, little emission (Dark Lord) |
| Gold turns tan or cream | Saturated, rough gold with almost no blue, the green 0.65 to 0.85 of the red: less turns it orange in the warm light of a fight (Crownadon) |
| Glowing lightning washes out to white | Emission 1.0 to 1.2 for thin arcs and bolts, up to 1.6 for thick bolts on the skin, 2.0 only for a bolt's core |
| Glowing claws or cracks turn pale | Less glow: strong glow turns pale (Emberclaw) |
| Gloss gives pink shine patches | A skin that bends in even curves takes roughness 0.30 (Magmite); a lumpy one needs 0.5 |
| A glowing body looks like caramel at night | Less paint and more light of its own (`k.bake_glow`), orange rather than yellow, and less of it in the darker flows, so they stay apart (Magmite) |
| Ice looks like blue plastic | Broad cut planes of blue, aqua and lilac painted in the skin (a voronoi pattern, barely bent, no lines between its cells), roughness 0.17 (Frostnip) |
| Black glass or armour looks pale | Rough (0.75 to 0.8): shiny flat faces mirror the pale sky (Obsidraan) |
| A strong colour bleeds into the one beside it | The JPEG keeps colour in blocks of 16 pixels: pack the charts of two strong colours further apart (`part_charts`), and begin the second colour a little beyond the cut (`COLLAR`, Bubbo) |
| A small raised form tears the edge of every shadow into flares | A low dome on a few corners has no smooth shade: paint it (a ring, a clear inside, a glint) with a soft dome in the normal map (Bubbo's bubbles) |
| A pale dashed line where two closed skins cross | The nearest skin is a toss-up there: ask too which of them faces as the point does (`shell_at`, Rockcor) |
| The edge of its own shadow runs down the body in streaks | Tall thin triangles round a wide body: give it more of them and its smooth parts fewer (`thin_out`, a weight for the thinning, Galeforce) |
| A lighter chest or belly looks like a stuck-on patch | Soft-edged masks made of rounds (a belly oval, two chest blobs), never straight edges (Magmaw) |

### Faces

| Problem | What works |
|---|---|
| Eyes shut to a slanted smear | `f.light_flat` after moving a kit eye's points (Magmite, Frostnip) |
| The face and hanging parts come apart when the head turns | Put `neck` and `head` low, with eyes, mouth, arms and drips all on them (Magmite) |
| The face nearly touches the ground when the titan is worn out | `TitanGaze.ALL_HEAD` caps its droop, sniff and tilt (Magmite) |
| No eyes for a frame as the drawn shut eyes take over | The line comes a frame before the eye goes and stays a frame longer; both hide just under the skin (12 mm), so a blend between two moves shows one of them (`act_face`, Bubbo) |
| Eyes small or flat | Bigger `k.cartoon_eye` (half width 0.045 to 0.08 m on a titan 0.8 m tall); `slant=` and a brow ridge that juts out over them for an angry titan (Magmaw). A dark brow line looks angrier than a brow lump |
| Eyes on a stone face look dead | Add an eye white, with the iris a little smaller inside it (Rockcor) |
| A big eye's pupil flickers against the iris | `k.cartoon_eye` has fixed facets: past a half width of about 0.12 m push the pupil 4 mm proud of the iris (Abyssa) |
| A friendly mouth looks like small fangs | A wide open mouth with a tongue and an up-curling line: `k.open_smile` (Magmite) |
| A grin bulges off a round jaw, or looks like a grille stuck on it | Cut a real room into the head's field, narrower towards the back so that nobody looks through it from the side, the lower lip and fangs on a `jaw` bone, the light low at its back (Magmaw), or a lower jaw flung wide like a shovel with light in the throat (Voltjaw) |
| Grass shows through an open mouth from the side | Walls inside the cheeks (Voltjaw) |
| Teeth look like white specks | A band sunk a little behind the lips, a few big teeth painted on it; two `cheek` bones pull its corners down when it is hurt (Boulderback) |
| Teeth stand inside the jaw or on top of the head | Cast each from a point in the air of the open mouth, up onto the muzzle and down onto the jaw: `w.gape_surface` refuses a start inside the body (Frostfang, Tsunamaw). Make the jaw long and low enough to leave air |
| A mouth is swallowed by the chest | Head and jaw well in front of the chest with a real gap, held open in every move; paint the inside by which way the skin faces, not by a box (Tsunamaw) |
| A mouth sinks out of sight on a round face | A lighter patch set into the skin, with a dark rim line and gap lines over it (Zaplet) |
| The head sinks into the shoulders or the canopy | Raise it and push it forward on a neck (Emberclaw, Grovecolossus) |
| A fierce titan looks cute | Heavier chest, bigger head, narrow slanted eyes under a brow, the jaw on its own bone hanging open with a few big fangs (Frostfang) |

### Fur, hair, feathers and flames

| Problem | What works |
|---|---|
| Ears melt into the head | Long flat flaps hanging down its sides, in a darker colour with a still darker inner side (Cinderpup) |
| Flames look like paper shards | Pointed tongues that curl softly, a few rising together with their roots spread: `k.flame_cluster` (Dark Lord), or a flame of its own shape (Cinderpup) |
| Fluff disappears when the body is smoothed | Curly locks in rows (`st.locks`): round blobs melt, curly locks survive; or closed leaves of fur fused into the sculpt (Sparkit, `sparkit_shape.py`) |
| A tail looks like a second head or like paper blades | A plume of locks swept towards the tip, with no dark marks in it (Sparkit, Voltjaw) |
| Ribbons of hair look like spikes | `t6.hair_lock(..., fullness=, wave=)`: wide most of the way, rounded near the tip, rippling; for long hair see "Hair as strands" (Cristal Lord) |
| Wings look like flat sheets or spiky fans | Separate thick feathers with blunt ends in three layers (long ones from the wrist, a second row from the arm, short ones in front), a quill joining each to the arm; or layers drawn flat and cupped as a whole (Skarn, see "Wings drawn flat") |

### Rock, claws and armour

| Problem | What works |
|---|---|
| Rocks look like pebbles, or like cut coal | One great block a shoulder and a few slabs a forearm, their edges worn broad (`stone` in `build_magmaw.py`). Look at them small, as in a fight |
| Lava cracks look like a giraffe's pattern, or like letters | Thin, deep red-orange cracks, wider and hotter towards one soft core; never a second, finer pattern on top (Emberclaw) |
| Glowing cracks make a full honeycomb | Cracks that open wide in places and shut to dark seams in others (`molten` in `build_obsidraan.py`) |
| Claws look like straw or needles | Three per hand, thick, spaced apart, hooked inwards, clear of the ground: `k.two_tone_claw`, or `k.claw(..., rings=6)` |
| Claws hide in the paw | Root each where a ray from the paw's centre leaves its front, fanned across it, pointing forward (Frostfang) |
| Painted armour looks like stripes | Real plates (`st.shell_plate`, rigid on one bone, 3 to 6 cm off the skin; or a field of its own for each, see "Armour as fields") in a colour that stands out from the skin. Cut bolts into them in a dark colour with a glowing core. Cast parts onto a plate from outside, or the ray finds its sunk underside first (Voltjaw) |
| Rock bends and stretches at the joints | Build the body from stones, each on one bone (see "A body of stones", Rooktan) |
| Tentacles look like short stubs | Long and thick: they dip to the ground, then arch up round the body and curl over (Abyssa) |
| Thorns, plates or a strap bend like rubber | One bone each: `nk.ride_heaviest`; take the arm bones off a strap with `nk.drop_bones` (Thornbeast, Mossling) |
| Arms and hands get lost beside the body | Move them out in front and make them as big as on the card: fists as large as the head (Rooktan) |
| Holes show between an arm and the body from behind | Join each arm to the body with blobs, move the arms in, widen the waist |

### Plants and moss

| Problem | What works |
|---|---|
| Moss looks like a pattern of cells | `nk.moss`: soft clumps with noise between them, the light mix low (Pebblump) |
| Moss on a stone looks like a mushroom cap | Leaves of moss in rows that hang over each other (`leaves`), of very different sizes, over a round bush of clumps on a small stone; leaves beside each other share their green, or they look like roof tiles. Feet of moss: rows of short leaves lying flat, each foot leaning in and reaching deep into the belly (Rockcor); for a blanket over a boulder a raised cap in the stone's own field (Rooktan, `Stone.mossy`) |
| A leaf cap floats over the head | `nk.leaf_cap(..., bvh=...)`: every point laid onto the skin by a ray from the head's centre, lifted 1 cm (Mossling) |
| A coil looks like a letter | A thick coil with few turns on a darker disc behind it (Vinelet) |
| A plant body looks flat | A body twisted from separate vines, with light and dark lines winding along each (`strands` in `build_vinelet.py`), and clusters of broad veined leaves (Vinelet) |
| A tree's canopy looks like smooth balls | Each crown a ring of bumpy lumps, dark underneath and light on top, real leaves sticking out of its edges, branches between the crowns (Grovecolossus) |
| Bark arms look smooth | Strands of lumps winding down a thin core, grooves baked between them, big splayed hands (Grovecolossus) |
| A flower looks like a disc | Five petals spaced apart and tipped outward |

### Water, wind and lightning

| Problem | What works |
|---|---|
| A splash looks like cotton balls, paper petals or a bowl | One continuous wavy sheet with few, wide, rounded crests (pointed ones look like a crown), thick at its foot (`bulk`), foam only at the foot and the edge, a drop touching each tall crest: `w.splash_sheet` (Tsunamaw) |
| Snowflakes stand off a round head like stickers | Paint them into the skin (Frostnip, see "Drawn marks on the skin"), or bend every point onto it with `w.snowflake` |
| A cloud body looks like a dumpling | A few big puffs well apart round the outline: closer than about 1.6 radii they melt into one rim (Gustling) |
| A whirlwind looks like a smooth cone or a block | Two winds as fields running down one funnel side by side (`WINDS`), each rolled out at its lower lip; the open top tipped to the front, points of wind flying off its rim the way it turns (`flicks`, Galeforce) |
| A whirlwind stands still in its own wind | Loops of wind on bones of their own, small enough to lie inside the funnel (`sunk` measures how small): a loop comes out, runs round it, sinks in and goes back unseen (`running`). A bone that only ever turns on jumps by half a turn where two moves blend (Galeforce) |
| Loops of wind look like sawn-off pipes from behind | Thin ribbons that lean out as the funnel does and rise and fall on their way, both ends drawn out to points and sunk deep (Galeforce) |
| Knobs grow into blunt stumps when the body puffs up | One bone in its middle carries all of them, a knob's middle the most and its flanks less (`set_weights`): grown, it draws them out to points (Bubbo) |
| Little friends on its back look glued on | Closed skins of their own on bones of their own: they ride on top however flat the body is squashed (`together`), and hop, lean and look by themselves (Rockcor) |
| Painted lightning looks like marble or a map | Thin tubes laid on the skin (`st.arc`, attached as "skin") |
| Lightning looks like cracks on the ground or spider legs | A fan of bolts from one spot, each a few slanting blades stepped off one another; blue at the root, a deep yellow to its point, with little emission (Skarn) |
| A raised fist goes into the ground as it strikes | Pose arms by where they point (`reaching` in `build_magmaw.py`), not by angles, and look for skin under the ground in every frame, not only at the feet |
| Tentacles look like stubs | Long and thick: they dip low, then arch up round the body and curl over (Abyssa) |
| Spots merge into a band, or are too small | Lay each mark at its share of the body's path, a long oval at half its radius, one per segment (`mark_out`, Hackeen; `ovals`, Hacker Lord) |

## Mesh problems, and the fix

**Two faces in one place (z-fighting).** It shows as flicker, and it can appear only in a posed frame.

- Keep layers at least 1 to 2 mm apart: glints on the iris surface, a pupil with some depth, a tongue proud of its
  mouth, tooth tiles 2 mm clear of the skin and the opening. Feathers need at least their own thickness between them.
- Solids that cross each other are fine. Only faces lying in one plane fight, so let a line or sucker cross the skin
  steeply: centre a tube on the skin and give it an odd number of sides (7).
- Parts that grow from one spot (leaves, locks, fins, twigs) share a plane at the root: spread the roots and turn each
  its own way. `t6.ClashGuard` re-rolls a lock that would lie level with one before it.
- Mirrored or neighbouring blades and plates: tilt each a few degrees differently and sink them to different depths.
- Ribbons, bands and lines that cross each need a height or radius of their own. A bolt's two layers must not end in
  one plane.
- A plate that wraps far round the body runs into the next one: make the bands narrower where they meet.
- A dome iris inside a big eye white crosses it at a shallow angle: with a white, `t6.eye` builds the iris and pupil as
  caps that follow it, 1.5 mm out.

**Shapes that fold onto themselves.**

- A tube along a coil twists until its sides cross: use `nk.vine_tube`, and fewer turns so the loops don't touch.
- A swirl's eye must be wider than its ribbon, and a zigzag's corners not too sharp.
- Never let a row of a surface close to nothing: keep it a few percent wide.
- The pole of a flattened ellipsoid crowds its triangles together: merge them after `k.on_skin`.
- A fin is inside out when its outline runs the other way round its root than the other fins'.

**Parts that float or ride the wrong bone.**

- Drops, sparkles and far feathers must touch something: a drop its sheet, a feather a short quill to the arm.
- `k.attach_parts` takes a dictionary with one key per bone. A repeated key silently drops the parts of the first, which
  are then left without weights: put them in one list.
- Scattered pieces joined into one part ride one bone, so in a posed frame the far ones leave the skin. Attach them as
  "skin": each point then follows the skin under it.
- Face parts that each copy a different nearest point's weights drift apart when the face moves: `w.ride_together`.
- `k.attach_parts` reads the name "body" as "copy the skin's weights", so call a floater's main bone something else,
  such as "cloud" or "ball".
- A soft blob and a hard part need different labels ("Tail curl", "Tail leaves").
- To reach 10 bones, give a small floater's eyes and mouth bones that turn about a point inside the head (they slide
  over the skin, as Bubbo's do), and its curls, bolts or crest a bone each. `k.merge_groups` takes those bones off the
  skin.

## Moves that go wrong, and the fix

- **Skin dips under the ground when the hips sink,** because heel and paw skin is partly weighted to the shin or
  forearm: `k.ground_soles` raises that foot until the skin clears the ground. It leaves 2 mm to spare, because the game
  uses four bone weights a point and Blender uses more. If a titan still dips in the game, lift that move a few
  millimetres.
- **`k.ground_soles` only watches the soles.** Skin between the hind legs in a crouch, curled claws, long shin fur, hand
  claws and a rock fist in a smash can go under too. Tip the hips, tip the claws up, keep the fur short, bend the
  forearm up at the hit frames.
- **Parts on a swinging bone sweep down with it:** let lightning or shards low on a leg ride the hips, or place them
  higher.
- **A held foot is out of reach:** the move rears or sinks too far for the leg. A leg that is nearly straight at rest
  cannot be planted: bend it a little.
- **A move does not end on its first pose:** `FLOOR` sits above the toe tips at rest, so `k.plant_feet` bends the legs
  from the first frame. Keep `FLOOR` at or below the toe tips.
- **A bone snaps when a move blends in:** something changes too fast near the start, such as a tail tip flickering in
  size. Make it a slow change.
- **A titan rising out of water** keeps its wave and the body's foot on bones that never move, so swaying never pushes
  it under the ground.
- **A long body on the ground** hangs off the chest bone, so the chest tips its far end into the floor: no roll in the
  walk, the coil a few centimetres up, and the first coil bone turning back by the chest's pitch (Hacker Lord).
- **A floater has no feet to plant:** `ladder_kit.lowest_skin` fails the build when any posed frame puts skin under the
  ground.
- **A flexed arm looks like a wave:** fold the forearm back over the upper arm (Splashfin). Crossed arms look like a box
  from the side when they stand off the chest: keep them slim and snug, with fists.
