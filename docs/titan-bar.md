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
next to it: `water_kit.py`, `nature_kit.py`, `storm_kit.py`, `titans6_kit.py` and `ladder_kit.py`. A new titan is one
new builder and the files it makes. A change to a kit reaches a titan only when its builder is run again, and every
builder uses `titan_kit.py`, so change the kit only when no part in it will do.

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
3. **Budget:** under 25,000 triangles and 6 MB (`tests/titans/test_titan_model.gd`, every GLB in `assets/titans/`). Most
   titans need 11,000 to 15,000 triangles and 0.8 to 1.6 MB; spend more only where it clearly shows.
4. **Smooth, baked skin:** a sculpted, relaxed body with a baked colour picture and normal map. Hard parts (eyes, claws,
   rocks, flames) are separate pieces, painted by vertex; the kit does it. Glowing skin has a third baked picture,
   `<id>-glow`.
5. **A clean mesh:** no loose parts floating off the body, no faces turned inside out, no two faces in the same place
   (they flicker, called z-fighting), no point without a bone. Look for them in the `.blend` in a posed frame as well as
   at rest. Overlapping UVs on flat-coloured parts are fine (they need no unwrap), and so are hidden faces where a part
   sinks into the skin.
6. **Four moves with weight:** `idle` (a loop), `attack`, `hit` and `walk` (a loop), sampled on every frame through key
   poses: anticipation, the strike, overshoot, settle. Loops meet themselves, and moves end on the pose they start from
   (`test_titan_model.gd`). A titan has at least 10 bones.
7. **Feet stay put:** a standing foot stays where it touched down, no skin goes below the ground in any frame, not even
   while a move blends into another, and no bone snaps there. The checks are in `test_titan_motion.gd`; the family tests
   above, `test_ladder_family.gd` and `test_titans6.gd` run them on their titans.
8. **Teeth and claws show:** `tests/titans/hard_parts.py` fails on one buried in the skin.
9. **Imported right:** the `.glb.import` uses `scripts/titans/titan_import.gd`; the colour, normal and glow pictures are
   compressed (`compress/mode=2`, the normal map also `compress/normal_map=1`). `tests/titans/import_titan.py <id>` sets
   all of it.

## The recipe

1. **Read the card** and write down, in the builder's top comment, what must show: the body shape, the colours, the
   face, the parts, the height (stage 1 about 0.8 m, stage 2 about 1.4 to 1.7 m, stage 3 about 2.3 m or more), and the
   four moves in a few words.
2. **Copy the nearest builder** as a start and keep its order of steps:

   | For | Start from |
   |---|---|
   | four legs | `build_coalcub.py`, `build_cinderpup.py`; heavy: `build_thornbeast.py`; open-jawed: `build_frostfang.py` |
   | two legs | `build_magmite.py`, `build_magmaw.py`; small plants: `build_mossling.py`, `build_vinelet.py`; a shell: `build_boulderback.py` |
   | a big golem or giant | `build_emberclaw.py` (rock), `build_grovecolossus.py` (tree) |
   | a dome on short legs | `build_pebblump.py` |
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

Pictures are taken on a hidden screen. Start Godot with `env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1600x400x24"`
and `--display-driver x11 --rendering-driver opengl3`: Vulkan can fail on that screen, and without the first part Godot
may open a window on your own desktop instead. The full command is at the top of each script. These pictures come out a
little paler than the game on Vulkan, so use them for shape and placement, and paint a touch deeper than they seem to
need.

- `tests/titans/capture_titan_sheet.gd`: the card beside the model from the front, three-quarter, side and back, in the
  game's light and toon look (`-- --titan <id> --out <png>`). `--frames <folder> --move <clip>` saves every frame of a
  move instead; its top comment has the ffmpeg line for a video.
- `tests/titans/capture_titan_kit.gd`: close pictures of titans standing in Story Mode, by day and night (`-- --out
  <folder> --titans <id>,<id> --times 0.5,0.0 --views pair,face,face2,side,back`). Use it for skin, eyes and gloss.
- `tests/titans/capture_fire_family.gd`: titans wandering the wild area and in a fight (`--wild <id>,<id>` and
  `--theirs <id>` pick others than the fire family).
- `tests/titans/titan_views.py`: the same sheet as the first, rendered in Blender from the `.blend` (`--move <clip> --at
  <seconds>` poses it first). Quicker for shape; the colours are not the game's.
- `tests/titans/import_titan.py <id>...`: Godot's import plus the import settings every titan needs.
- `tests/titans/glb_stats.py <file.glb>`: a model's triangles, size, bones, clips and bounds.
- `tests/titans/kit_parts_smoke.py`: builds a throwaway titan from kit parts that few titans use (wings, fins, leaves,
  floating, flame locks and their paint, a glow region, a rock). Run it after any change to the kit.
- `tests/dex/capture_dex.gd -- --out <folder> --all --shots <id>`: a titan's page in the Titan-dex.

## The kit's parts

All in `titan_kit.py`, section 7 onwards. `k` is the kit.

- **Four legs:** `k.quadruped_bones(spine, front, hind, tail, extra)` (Blazehound's bone names) and
  `k.quad_walk(t, swing, fold, bob, sink, tail, tail_swing, roll)`.
- **Two legs:** `k.biped_bones(spine, arm, leg, tail, extra)` (Drageen's names) and `k.biped_walk(...)`.
- **Floating:** `k.float_bob(t, height, bob, squash)`; keep the lowest point above the ground in every move.
- **Wings and fins:** `k.wing(...)`, `k.wing_skin(...)`, `k.scalloped(...)`, `k.fin(...)`.
- **Rocks:** `k.rock(...)` and `k.rock_on(bvh, inside, out, half, sink, seed)` (a boulder or plate on the skin, flat
  faces).
- **Leaves:** `k.leaf(base, direction, normal, length, width, curl, fold)`.
- **Flames:** `k.flame_tongue(...)` (one closed tongue painted from a deep red root over orange to a yellow tip; the
  game makes it glow and lick) and `k.flame_cluster(...)` (a few tongues rising together). So a flame grows out of the
  fur: paint the fire into the coat with `k.flame_licks(sh, mask, ember, orange, yellow)`, root the tongues inside the
  ear or tail and pass the coat's colour there as `root=` (the root is lit like fur and swells into the flame).
  Cinderpup makes its own, fuller flames (`build_cinderpup.py`); `k.FLAME_PALETTE` holds their materials.
- **Glow:** `Shader.cracks` (lava between rock plates), `Shader.glow_spots` (embers, lava dots), `Shader.glow_region`,
  `Shader.add_glow`, baked by `k.bake_glow`.
- **Faces:** `k.cartoon_eye(...)` (one painted dome laid on the skin: iris lit from below, deep pupil, catch lights,
  tapered lid line; `white=` adds the white round the iris, `look=` moves the gaze, `slant=` for an angry eye,
  `blink=False` for eyes that never close; a glowing iris keeps a layered eye without a white), `k.eye_rest(...)`
  (flattens the skin a little under a big eye, so it keeps its shape from the side: call it on the soft body, before
  painting), `k.iron_folds(body)` (smooths a folded corner that would catch the light as a white chip: right after
  `soft_body`), `k.open_smile(...)` (a wide happy open mouth with a tongue), `k.toothy_mouth(...)` (a big grin of
  pointed teeth), `k.laughing_mouth(...)` and `k.fang(...)` (a wide open mouth with a few triangle teeth and tusks; with
  `k.hollow(...)` sunk into the head), `k.on_skin(...)` (lays a thin shape onto a round jaw), `k.curve_on(...)` (a line
  along the skin), `k.claw(...)` (`rings=` for a hooked claw), `k.two_tone_claw(...)` (a hooked claw in a root and a tip
  part), `k.cone(...)`.
- **Feet:** `k.plant_feet`, `k.lift_feet`, `k.ground_soles`.

Painted detail, on the `Shader` (`sh`) inside a builder's `shade`:

- **Fur:** `sh.fur(weight, length, width)`: brushed tufts, darker at the root and lighter at the tip, combed down the
  sides and back along the top, in the colour and the normal map. `weight` is a mask: keep it off noses, pads and horn.
- **Water and slime:** `sh.water(deep, light, size, amount)`: soft light and dark pools under the surface.
- **Soft marks:** `sh.oval(centre, facing, half, turn, soft, bend)` is a mask for a spot, cheek or glint laid on the
  body; `sh.tint(mask, colour, amount)` paints it. A gloss glint also wants a lower roughness there.
- **Shade:** `k.bake_body` adds a slow warm-to-cool drift over the whole body and a colourful crease shade with lighter
  ridges (`rich=0` switches both off); `k.finish` paints every separate part darker where it meets the skin.

Water parts, in `water_kit.py` (`w`):

- `w.splash_sheet(bvh, centre, mats, height, tongues, ...)`: one wavy sheet of water round the skin, painted from clear
  water at its foot to white foam along its crests, a drop at each tall crest, `bubbles=` in it, sparkles (Tsunamaw's
  wave). Driplet's splash is a smooth field of its own, `splash_field` in `build_driplet.py`.
- `w.ice_shard(...)` and `w.ice_plate(...)`: ice spikes and cut ice plates on the skin.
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
- **Wind:** `st.swirl(...)` (a flat ribbon winding into a spiral with a stripe, Gustling's curls), `st.helix_band(...)`
  (a band winding round a funnel, Galeforce's streaks), `st.wind_blade(...)` (a thick wisp of wind peeling off a funnel
  to a point), `st.cog(...)`.
- **Fur:** `st.locks(...)` (curly locks round a spot, metaballs for the sculpt: a ruff, a tuft, a plume).
- **Armour:** `st.shell_plate(...)` (a real plate cast onto the skin, standing off it, to ride one bone rigidly:
  Voltjaw's bands, helmet, shoulder and thigh plates, bracers), `st.on_plate(...)` (bends a flat part such as a cut bolt
  onto a plate's curve), `st.zigzag(...)` (the jagged path a bolt follows).

Two more modules hold the parts of other groups:

- `titans6_kit.py` (`t6`; Rockcor, Diamond Head, Rock Ceen, Cristal Lord, Dark Lord, Hacker Lord and Hackeen): a cheaper
  eye with an optional white (`t6.eye`), a line on the skin (`t6.line_on`), an x eye (`t6.cross_eye`), an open mouth,
  moss paint, hair locks (`t6.hair_lock`), spikes, `t6.ClashGuard` (keeps loose locks and blades from lying in one
  plane), and `t6.lowest_skin` (names the skin under the ground when `k.ground_soles` fails).
- `ladder_kit.py` (Rooktan, Gnashor, Skarn, Abyssa, Obsidraan and Crownadon): slabs and plates, crystals, thick rounded
  feathers (`ladder_kit.feather`), suckers, moss blankets (`ladder_kit.moss_cap`) and a floater's ground check
  (`ladder_kit.lowest_skin`).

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
| Gold turns tan or cream | Saturated, rough gold with no blue in the colour and green about 0.6 of the red (Crownadon) |
| Glowing lightning washes out to white | Emission 1.0 to 1.2 for thin arcs and bolts, up to 1.6 for thick bolts on the skin, 2.0 only for a bolt's core |
| Glowing claws or cracks turn pale | Less glow: strong glow turns pale (Emberclaw) |
| Gloss gives pink shine patches | Roughness 0.5, not 0.35 (Magmite) |
| Black glass or armour looks pale | Rough (0.75 to 0.8): shiny flat faces mirror the pale sky (Obsidraan) |
| A lighter chest or belly looks like a stuck-on patch | Soft-edged masks made of rounds (a belly oval, two chest blobs), never straight edges (Magmaw, Gnashor) |

### Faces

| Problem | What works |
|---|---|
| Eyes small or flat | Bigger `k.cartoon_eye` (half width 0.045 to 0.08 m on a titan 0.8 m tall); `slant=` and a brow ridge that juts out over them for an angry titan (Magmaw). A dark brow line looks angrier than a brow lump |
| Eyes on a stone face look dead | Add an eye white, with the iris a little smaller inside it (Rockcor) |
| A big eye's pupil flickers against the iris | `k.cartoon_eye` has fixed facets: past a half width of about 0.12 m push the pupil 4 mm proud of the iris (Abyssa) |
| A friendly mouth looks like small fangs | A wide open mouth with a tongue and an up-curling line: `k.open_smile` (Magmite) |
| A grin bulges off a round jaw, or looks like a grille stuck on it | Cut a real mouth into the sculpt with `k.hollow`, dark at the lips, and use `k.laughing_mouth(..., carved=True)`: a few big triangle teeth with gaps between them (Magmaw, Voltjaw) |
| Teeth look like white specks | `nk.grin`: a few big tooth tiles on a dark opening, with a lip line (Boulderback) |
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
| Fluff disappears when the body is smoothed | Curly locks in rows (`st.locks`): round blobs melt, curly locks survive (Sparkit) |
| A tail looks like a second head or like paper blades | A plume of locks swept towards the tip, with no dark marks in it (Sparkit, Voltjaw) |
| Ribbons of hair look like spikes | `t6.hair_lock(..., fullness=, wave=)`: wide most of the way, rounded near the tip, rippling (Cristal Lord) |
| Wings look like flat sheets or spiky fans | Separate thick feathers with blunt ends in three layers (long ones from the wrist, a second row from the arm, short ones in front), a quill joining each to the arm (Skarn, Crownadon) |

### Rock, claws and armour

| Problem | What works |
|---|---|
| Rocks look like pebbles | Boulders a third of the body's width on each shoulder, a ring of plates round each forearm, a few rocks capping each fist (Magmaw) |
| Lava cracks look like a giraffe's pattern, or like letters | Thin, deep red-orange cracks, wider and hotter towards one soft core; never a second, finer pattern on top (Emberclaw) |
| Glowing cracks make a full honeycomb | Dark seams between all the blocks, glow along only some of them, chosen by noise (Obsidraan) |
| Claws look like straw or needles | Three per hand, thick, spaced apart, hooked inwards, clear of the ground: `k.two_tone_claw`, or `k.claw(..., rings=6)` |
| Claws hide in the paw | Root each where a ray from the paw's centre leaves its front, fanned across it, pointing forward (Frostfang) |
| Painted armour looks like stripes | Real plates (`st.shell_plate`, rigid on one bone, 3 to 6 cm off the skin) in a colour that stands out from the skin. Cut bolts into them in a dark colour with a glowing core. Cast parts onto a plate from outside, or the ray finds its sunk underside first (Voltjaw) |
| Thorns, plates or a strap bend like rubber | One bone each: `nk.ride_heaviest`; take the arm bones off a strap with `nk.drop_bones` (Thornbeast, Mossling) |
| Arms and hands get lost beside the body | Move them out in front and make them as big as on the card: fists as large as the head (Rooktan, Gnashor) |
| Holes show between an arm and the body from behind | Join each arm to the body with blobs, move the arms in, widen the waist (Rooktan) |

### Plants and moss

| Problem | What works |
|---|---|
| Moss looks like a pattern of cells | `nk.moss`: soft clumps with noise between them, the light mix low (Pebblump) |
| Moss on a stone looks like a mushroom cap | A round bush of clumps, or a cap with small lobes along its lower edge (Rockcor); `ladder_kit.moss_cap` for a blanket over a boulder (Rooktan) |
| A leaf cap floats over the head | `nk.leaf_cap(..., bvh=...)`: every point laid onto the skin by a ray from the head's centre, lifted 1 cm (Mossling) |
| A coil looks like a letter | A thick coil with few turns on a darker disc behind it (Vinelet) |
| A plant body looks flat | A body twisted from separate vines, with light and dark lines winding along each (`strands` in `build_vinelet.py`), and clusters of broad veined leaves (Vinelet) |
| A tree's canopy looks like smooth balls | Each crown a ring of bumpy lumps, dark underneath and light on top, real leaves sticking out of its edges, branches between the crowns (Grovecolossus) |
| Bark arms look smooth | Strands of lumps winding down a thin core, grooves baked between them, big splayed hands (Grovecolossus) |
| A flower looks like a disc | Five petals spaced apart and tipped outward (Rock Ceen) |

### Water, wind and lightning

| Problem | What works |
|---|---|
| A splash looks like cotton balls, paper petals or a bowl | One continuous wavy sheet with few, wide, rounded crests (pointed ones look like a crown), thick at its foot (`bulk`), foam only at the foot and the edge, a drop touching each tall crest: `w.splash_sheet` (Tsunamaw) |
| Snowflakes stand off a round head like stickers | `w.snowflake` bends every point onto the skin (Frostnip) |
| A cloud body looks like a dumpling | A few big puffs well apart round the outline: closer than about 1.6 radii they melt into one rim (Gustling) |
| A whirlwind looks like a smooth cone or a block | Stacked rings, every other one fatter, a rolled lip of small lumps round the open top, tight wind bands, and thick `st.wind_blade` wisps peeling off in staggered rings, flaring out and curling up at the tip (Galeforce) |
| Painted lightning looks like marble or a map | Thin tubes laid on the skin (`st.arc`, attached as "skin") |
| Lightning looks like cracks on the ground or spider legs | One bundle of thick zigzags streaming the same way, a deep yellow with little emission (Skarn) |
| Tentacles look like stubs | Long and thick: they dip low, then arch up round the body and curl over (Abyssa) |
| Spots merge into a band, or are too small | `Shader.spots` with a size about a tenth of the body (Hacker Lord); on a tail, long ovals at half its radius, one per segment (Hackeen) |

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
