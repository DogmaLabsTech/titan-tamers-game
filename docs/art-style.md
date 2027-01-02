# Art style: the look bar

The look every model, scene and screen in Titan Tamers aims for, with the numbers behind it. The aim is a soft,
painted world: rounded creatures with readable shapes, gentle painted texture instead of fine detail, warm sunlight
and a hazy sky. The look test (`scenes/titans/look_test.tscn`) shows it in one small scene: the tamer and
Diamondknite in a field. Put a new model next to them to see whether it belongs.

The models, textures and shaders described here are made by scripts in this repository, so change the script and run
it again rather than editing its result. Don't copy, trace or import art from another game. Where a test guards a
number, the test is named beside it.

How a titan is built step by step is in `docs/titan-bar.md`; how a place is put together is in `docs/world-kit.md`.

## What gives the style its feel

- **Faces that carry the character.** Big eyes with a bold dark upper lid, a coloured iris and catch lights; thin
  brows; almost no modelled nose; one simple shadow shape across the face, framed by dark hair.
- **Cloth that looks like cloth.** Folds where it gathers, seams down the sides, and colour that shifts softly across a
  garment. Never one flat colour per part.
- **Hair in locks.** A few big pointed locks with volume and painted strands, not a smooth helmet.
- **A relaxed body.** Weight on one leg, arms a little bent and away from the body.
- **A field, not a lawn.** Dense, soft grass, darker at the root and lighter at the tip, in light and dark swathes that
  match the ground under it, waving in the wind and fading smoothly into the distance.
- **A field with things in it.** Flowers in patches, trees with soft leafy crowns, rocks, taller grass.
- **Earth with soft, broken edges.** Paths and bare patches with ragged grass edges, small pebbles, and land that rolls
  gently into hazy hills.
- **A painted sky.** Heaped white clouds, a deeper blue at the top, a pale hazy horizon and a warm glow round the sun.
- **Bold, clear colour.** A blue sky, strong greens and warm yellows, with good contrast.

## Shapes and proportions

- **Big readable shapes first.** A model must read as a silhouette at 64 px tall: head, body, arms, tail and the
  one or two signature parts (Diamondknite's sword, shield and crest; the tamer's swept hair and backpack).
- **Round, soft volumes.** No hard box corners on bodies or clothes. Edges that should look crisp (a sword, crystal
  spikes, a shield rim) are the only flat faces.
- **Parts are joined, never floating.** Arms grow out of the shoulders; held things sit in a closed fist or on a grip
  that starts inside it (Diamondknite's shield: a grip 0.155 m long from the fist's middle to the shield's back).
- **Tamer (a kid):** 1.64 m to the top of the hair; hips at 0.80 m (half the height); shoulder joints 0.31 m apart, 5
  cm inside the sleeve; hands reach mid-thigh (wrists at 0.75 m). The head, with its thick hair, is a little bigger
  than life: about 4.5 to the body (not a big-head chibi). Limbs are kid-sturdy, never stick-thin; the shirt and the
  joggers sit loose over them. Source: `scripts/story/blender/tamer_hero.py` (the face, the paint and the backpack;
  the hair's locks are in `tamer_hair.py`), its shoulders, armpits, arms and chest from `tamer_shape.py` and its hands
  from `tamer_hands.py`; the rest on the measures at the top of `tamer_body.py`, which the healer, the leaders and the
  shopkeeper share. The shape of the head, shirt, joggers and shoes comes from a stylised base model that isn't in the
  repository; the finished model is.
- **Stance:** at rest a character stands at ease, never at attention or in an A-pose: weight on one leg (the hips
  tilt, the free knee bends and its foot stands a little forward and out), elbows bent at least 15° (the tamer's about
  16 to 20°), arms a little away from the body. `tests/story/test_tamer.gd` checks the tamer's (elbows, hips, free
  knee).
- **Titans:** chunky and toy-like, wide stance, short legs, a head about a third of the body's width or more.
  Diamondknite: 1.85 m to the crest, helmet 0.58 m wide, feet 0.56 m apart. Source:
  `scripts/titans/blender/build_diamondknite.py`.

## Surface and texture

- **Smooth surfaces, no facets** in a close-up at 1366x1024. Bodies are subdivided (the tamer: one Subdivision
  Surface level on every part; titans: voxel remesh, then 14 passes of Laplacian relax, then decimate).
- **Painted, not photographic.** One colour texture per model holds soft colour variation in three sizes (big
  patches, small mottling, a light brush grain), soft shade baked into creases (ambient occlusion 0.5 strength,
  0.12 m reach) and a slightly lighter top (light from above, +8 %). No dirt, no wear, no photo noise.
- **Detail lives in the texture, not the mesh**: scales, belly plates, seams, stripes and blush are painted and also
  baked into a normal map, shallow and soft. Scale grooves are at most 30 % darker than the scale.
- **Cloth:** no weave; a few broad folds where cloth gathers (elbows, armpits, the shirt's hem, the joggers' hips,
  crotch and ankles), none elsewhere; side seams; ribbed cuffs, collar and socks. The shirt's stripes are drawn by
  measure, so they are crisp and run on from the body to the sleeves. Folds are painted; the normal map keeps only a
  trace of them (1 mm deep) and the seams and ribs. A garment changes colour softly: lighter at the shoulders and the
  front, darker low and at the back (`grad` in `PAINT`).
- **Skin:** soft and warm. Its crease shade is rosy, never grey (`ao_tint`), with a little blush on the cheeks and
  no shine.
- **Hair:** dark, so it frames the face: one thick, full shape in big smooth locks, a long fringe swept to the side
  just over the eyes, over the tops of the ears and longer at the nape. Soft strands in the paint and the normal map,
  a lighter band where it faces up (never spotty noise, which reads as dirt). Its locks swing softly behind the head,
  the tips and the nape most, the crown hardly (`TamerHair`, `scripts/story/tamer_hair.gd`: ten bones, a spring each;
  at rest it never moves).
- **Faces read as drawn, at a glance and up close**: big eyes (the white 6.8 by 4.3 cm on the tamer, a tall coloured
  iris that is darker under the lid and lighter low down, a dark pupil and two catch lights), a bold dark upper lid
  line, thickest towards the outer corner, running past it and flicking up; a short, warm lower lid stroke; short
  simple brows in the hair's colour, clear of the fringe; **a nose only as a small soft tip** with a painted shade
  stroke under it, on the side away from the sun; a small mouth, on the tamer one plain line with **no lips**, neither
  modelled nor painted, that opens onto teeth and tongue with no rim round it; ears. The tamer blinks now and then
  (the mesh shape `blink`: the drawn eye closes onto one soft line, there is no eyelid) and looks what it feels:
  `smile`, `joy` (eyes laughing shut), `wow` (the eyes wide too, `wide`), `worry` and `effort`, each move its own
  (`scripts/story/tamer_face.gd`). Standing, it glances aside (`glance`), up or down (`peer`) and breathes (`breath`,
  `scripts/story/tamer_life.gd`). Whites and irises get 16 sides (their outlines are lines in a close-up). Each eye
  layer stands at least 1.2 mm in front of the one under it (no flicker); only the thin lower lash is closer, 0.5 mm
  over the eye's edge.
- **Face shading:** the face's shading normals come from a smooth egg round the head (`shading_normals` in
  `tamer_hero.py` for the tamer, `face_normals` in `tamer_body.py` for the others; both use `FACE_EGG`), not from the
  modelled cheeks and jaw, so the toon light's shade falls across the face in one clean drawn shape.
  `tests/story/test_tamer.gd` checks the cheeks and jaw.
- **Cloth shading:** folds are broad painted strokes, three to five that read on each garment, never relief: the
  toon light's edge breaks into rags on small bumps. The tamer's cloth and limbs take evened-out shading normals
  (`EVEN` in `tamer_hero.py`), so the shade falls across a garment in one clean curve.
- **Materials:** roughness 0.9 for skin and cloth (the tamer's `M_Tamer`), 0.7 to 0.8 on the titans, 0.3 for metal
  and gems; specular low (0.2 on the tamer, 0.3 on titans). The tamer has one material with a colour and a normal
  texture; titans use one body material plus a few small flat-coloured parts.

## Palette

Colours are sRGB hex. Colour is bold and clear but never harsh (the grade: saturation 1.16, soft contrast): a clear
blue sky, strong greens and warm yellows in the field, and strong colour on a few signature parts.

| What | Colours |
|---|---|
| Tamer skin, lighter face, blush | `ecb490`, `f9cda6`, `e58a78` |
| Tamer shirt, its stripes, collar and cuffs | `b52234`, `3f4249`, `393c43` |
| Tamer joggers, socks, shoes, soles, laces | `2e3759`, `e6e6e4`, `212329`, `4c505b`, `5a5e69` |
| Tamer hair, hair light, backpack, blanket roll, leather | `261d1e`, `3e3331`, `d8a74c`, `4a8b84`, `7f4a2b` |
| Tamer eyes (white, iris, lash line), mouth | `ebe3da`, `3b2318`, `241512`, `6f3029` |
| Diamondknite body, back, belly | `279395`, `125969`, `bce1ce` |
| Diamondknite spikes, fins, crest, gem | `30353f`, `a21916`, `3069e1`, `e1383f` |
| Diamondknite blade, shield, steel, visor glow | `95e1f3`, `3873ce`, `c4c8ce`, `c4edff` |
| Ground grass (deep, light, dry) | `336b14`, `99c22e`, `ccc24d` |
| Grass blades (root deep and light, tip deep and light, dry tip) | `143d0a`, `42750f`, `57991a`, `cce038`, `ebd152` |
| Flowers (pink, white, yellow; centre) | `f56bad`, `f7f5e6`, `ffd640`; `ffdd76` |
| Leaves (base, tinted lighter outside and deeper inside), bark | `528c29`, `6b4f38` |
| Rock, moss (vertex paint) | `c5c0b8`, `a2bf73` |
| Bare earth (light, dark), pebbles | `9e734f`, `704f38`, `8c8070` |
| Sun, rim light | `ffebc4`, `bdd6ff` |
| Sky (top, middle, horizon), haze; clouds (lit, shade) | `175cb8`, `4599d6`, `9ed6e6`, `b8dbe6`; `fffbf2`, `99b3d6` |
| Toon shade (times the paint), edge blush | `dba8ad`, `ff8c6b` |

Sources: `tamer_hero.py` (`COLOURS`), `build_diamondknite.py` (materials and body colours),
`assets/titans/look/*.gdshader`, `scripts/titans/look_light.gd`, `scripts/titans/look_props.gd` and
`scripts/titans/blender/look_props.py`.

## Light and shadow

The style light is `LookLight` (`scripts/titans/look_light.gd`). A scene gets it from `LookLight.add_to(root)` or
`LookLight.make_environment()`, so the whole game shares one light.

- **Sun:** warm but not orange (`ffebc4`), energy 1.7, 40° above the horizon from 35° left of the camera's view; soft
  shadows (sun size 1.5°, blur 2.4, two cascades out to 20 m). On toon-shaded models a cast shadow is sharpened towards
  the crisp edge of the form's own shade; the two titans in a fight throw one but take none (`cast_share`), or their own
  would show saw-toothed on them. Every wild or fighting titan has a soft dark patch under it
  (`TitanFigure.stand_on_ground`).
- **Rim:** soft pale blue (`bdd6ff`), energy 0.7, low (18°) from behind and to the right, no shadows, and only a
  faint highlight (0.12) so skin and cloth never look shiny. It outlines bodies against the ground.
- **Skin under the light:** warm and matte in sun and in shade; check a face close-up after any light change.
- **Sky** (`assets/titans/look/look_sky.gdshader`): painted: a deep clear blue easing through turquoise to a pale
  horizon, a warm glow round the sun, and heaped white clouds (`look_clouds.gdshaderinc`, shared with Story Mode's
  sky): rows of round puffs, each shaded as a ball, bright on the sun's side, soft blue-grey at the foot, their feet in
  the haze; a few heaps float higher, over them a thin veil. The clouds stand still, so the sky's light is worked out
  once. A fight's sky takes its place's haze and sun (`LookLight.paint_sky`): Cinder Hollow's low red sun gets a warm
  evening sky, Starfall Summit's cold one stays blue. A friendly rematch outdoors keeps the walk's sky and sun instead.
  The sky also lights the ground's and grass's shade (all of it:
  Godot does not scale it by the ambient energy), so their
  shadows are blue-tinted, never black. Toon-shaded models and tree crowns use their own shade colour instead.
- **Haze:** depth fog from 20 m, full at 240 m, colour `b8dbe6`: the far hills fade into the sky's own haze. Story
  Mode's is full at 130 m (`DayCycle.HAZE_END`): its low camera looks along the ground to the hills, so what is far
  off lies deep in the air (the high camera sees about 40 m).
- **Shade is never black** (`LookLight.grade_curve`): the grade's last step is a curve that turns black into a soft
  dark colour (the *lift*: `090e1a` at noon, violet at sunset, deep blue at night) and white into a barely warm white
  (the *tint*). The lift fades fast, so the middle tones stay as painted.
- **Grade:** AgX tonemap with a gentle contrast of its own (1.22) and its white at 4 (the Mobile renderer keeps nothing
  brighter than 2, so the default 16 turns every sunlit wall grey), exposure 1.16, saturation 1.16, no contrast on top,
  the curve above, a soft glow above 1.1 (the visor, gems and the brightest cloud tops).

### Story Mode's day

`DayCycle.KEYS` (`scripts/story/day_cycle.gd`) holds every hour's sun, shade light, haze, sky, lift and tint; places
tint them (`docs/world-kit.md`, "sky and light"). What each hour is for:

- **Noon:** the style's light: friendly colour, soft blue shade.
- **Evening (0.65 to 0.73):** a low amber sun under a rose sky, long violet shadows. The light never comes from lower than 22°
  (`LOWEST_LIGHT`), or the ground would get no sun at all.
- **Night:** moonlit blue you can read, with warm lamps, warm light on the tamer and a soft halo round the brightest stars. Shade and moonlight hold more green than a plain blue
  would: green grass throws no blue back, so under a blue light it goes black.
- **Shadows** are 0.86 dark by day and 0.6 by moonlight (`SHADOW_DAY`, `SHADOW_NIGHT`): a full moon shadow cuts black
  slabs through the lamplight. A titan always has a soft dark patch under its feet, and in a fight the sun's own shadow
  too (`TitanFigure.stand_on_ground`).
- **Nothing that moves floats:** the same patch lies under everything else that moves in Story Mode (`SoftPatches`,
  `scripts/story/soft_patches.gd`): the tamer on foot, on the bike and carried by the wind, the people, the staff in the
  rooms, the villains, the animals, the pushed crystals. All of them are one draw call. It leans with the ground, draws in and fades under a leap
  (gone 1.2 m up), is 0.5 dark where the sun's own shadow lies too and 0.6 without or past it (the low camera's shadows
  end at 16 m), and its dark blue is darker than the ground at night, or moonlight would lose it. Something new that moves:
  `SoftPatches.put_under(node, size)` once (`tests/story/test_soft_patches.gd` finds what has none). What stands still for good has its
  shade baked into its paint instead.
- **Rooms** keep noon's light with a softer shade (`room_values`): their lamps do the rest.
- **Shade by direction** (`SKY_SHADE`, outdoors): 0.7 of the shade's light comes from the sky's small light picture:
  cooler from above, warmer from the sun's side, the ground's bounce from below. So a wall, a roof and the ground each
  have a shade of their own. Toon-shaded models do the same in their shader (`shade_sky`, `shade_bounce`), leaves and
  titans with `shade_high` and `shade_low`.

### Every renderer alike

The Compatibility renderer (opengl3) hands shaders their colours as sRGB, not linear. A shader that multiplies colours
together must read them with `LOOK_IN` and write `ALBEDO` and `EMISSION` with `LOOK_OUT` (`look_space.gdshaderinc`), or
its shade comes out near black there. Both do nothing on the Mobile renderer. The Compatibility renderer also adds a sun
with shadows to the shade as sRGB, so it gets 0.36 of the sun's strength (`LookLight.sun_share`). Look at every light
change on both with `tests/story/capture_light.gd` (every town, any hours, one run).

## Toon shading

Every person and titan is drawn with the toon shader (`assets/titans/look/look_toon.gdshader`), put on by
`LookToon.apply(model)` (`scripts/titans/look_toon.gd`), which keeps each part's painted texture, normal map
(toned down to 0.45), vertex colours and glow. See-through and two-sided materials keep their own.

- **Two tones:** where the sun reaches, the full painted colour (still following the form a little, `form`
  0.18); past the edge, the shade: the paint times a warm, rosy `dba8ad` at 0.62. Never grey: the sky's blue
  ambient is off on these models.
- **The edge** sits at n·l = 0.02 and is crisp but slightly soft (0.035 either side). A thin warm band (`ff8c6b`,
  0.22) runs along the lit side of it: blush on skin, a glow in cloth.
- **Rim:** a thin line (the outer 22 % of the outline, 0.45 strong) where a light reaches round the body.
- **Shine:** only on shiny parts (metal, gems, a blade): a small crisp highlight, from the original material's
  roughness and metalness; skin and cloth get none.
- **Faces:** smoothed face normals (see Surface and texture) so the shade is one clean drawn shape.
- `tests/titans/test_look_test.gd` checks every surface of the tamer and the titan uses it with its own texture
  and normal map, metal gets a highlight, matte paint none, and a see-through material keeps its own.
- **Mobile renderer only:** no SSAO, SSR or volumetric fog. Soft contact shade comes from the baked crease shade in
  each texture and the sky light.

## People's skin, hair and cloth

The townspeople, the gym leaders, the healer and Benny (`assets/story/folk`, materials named `M_Folk_...`) have their own shader,
`look_toon_person.gdshader`: the same toon light plus `assets/titans/look/look_person.gdshaderinc`, which reads from the points'
colour (alpha) whether they are skin, hair, cloth or shoes. The hero keeps the plain one.

- **Skin:** a wide, warm edge between light and shade, so a cheek turns round instead of being cut in two.
- **Hair:** painted strands and a soft shine across the locks.
- **Cloth:** real threads (`folk_fabric.py`), a different one for each cloth, in the colour and in the normal map (`PERSON_DEPTH` 0.7),
  under the same broad folds; a faint sheen where it turns away. Threads are finer than a finger is wide: across a street they
  must melt into one plain colour.
- **Shoes:** a sole, a toe cap, panels, stitches and laces.
- It must be named in `DayCycle`'s shader lists and in `StoryAhead.LOOKS`, like the titans' own.

How the townspeople, the leaders and the healer are built (Benny in his shop has builders and settings of his own):

- **Outline first.** Everybody is known at 64 px by hair, build and clothes alone; no two outlines have more than 80 % in common. A hook smaller
  than 10 cm (3 px) is not there. The arms make a gap beside the trunk.
- **A raised hand does something one can name** (`folk_stances.py`): it holds a strap, lies in a pocket, on the belt or behind the back, or the
  arm hangs with a soft bend. A forearm across the belly with a hand that touches nothing is what the eye catches first. `HOLDS` find the
  finished clothes with a ray, so the hand lies on the strap and not before it; a manner's `spots` moves the place. A hand that tells or
  swings is kept outside the clothes (`kept_clear`): it is found where it would go through, and gives way early and softly. Other hands move an
  outline by only 2 to 5 %; where two people are alike it takes other clothes (shorter or wider trousers: 10 %), so measure after every change.
- **An arm that hangs, hangs as the hero's does**: close to the trousers, the elbow softly bent backwards and not out, the thumb in front, the fingers
  loose. A hand made for a bag's handles is only half closed, or it is a fist when no bag is in it.
- **An arm turns as a real one does** (`folk_arms.py`): the elbow is a hinge, the upper arm turns in its shoulder so that the forearm can fold, the
  palm turns with the whole forearm and never at the wrist alone, and the wrist only bends. A wave swings from the elbow and the hand trails a
  moment behind it with open, loose fingers. People wave in five ways (`HELLOS`), tell with one of four gestures (`TALKS`) and have a habit of
  their own (`HABITS`: a scratched head, a hand at the chin, a stroked beard, glasses pushed up, hair behind the ear).
- **Clothes are solid** (`folk_layers.py`): cloth 8 to 14 mm thick with an inside, over a second layer, with cuffs, hems, pockets, straps and
  buttons that stand off. A sleeve and its trunk become two surfaces only where the sleeve comes free of it (`Top.leaves`), and in the crook the
  cloth passes softly from the arm to the trunk (`softened`), or it gapes and tears when the arm moves. A cuff goes with the arm, all of it, and
  is at most one and a half times the wrist; a short sleeve ends well over an elbow that bends far. A short sleeve's edge stands 1 cm free of the
  trunk (else the trunk bites a piece out of it), and a stout person does not grow into the armpits (`piece.crook`). What hangs over both legs
  says so (`piece.hangs`), what has no sleeves too (`piece.sleeveless`), and what is carried keeps its shape on a stout person (`piece.carried`).
  Shoulders fall from the neck and round over into the arm (`Grown.fall`), or they are a coat hanger. One function a person in `folk_outfits.py`.
- **Cloth has one side: what is seen from behind is not there.** With every stride one looks in, so an open front, a skirt, a shawl and a wide
  short sleeve keep their inside, a low shoe is closed before its roll (`shoes(instep=True)`), a pack has a side towards the back, and a lock
  must not reach out of the box it is worked out in (`Mane`), or it is a tube cut open. **What lies over another layer has to know it**: a
  shirt's collar over a waistcoat (`collar(over=)`), a pocket over the highest fold under it (`padded`), else that comes through in islands.
- **Walk everybody before you call them done.** Below the crotch the cloth of a trouser leg goes with that leg alone (`leg_only`): by the
  nearest bone a wide hem is pulled to the other shin with every stride. Up a lifted trouser leg one sees a sock and dark cloth, not the
  street behind it (`Legs.inside`). Each leg is shaded for itself (`creases(strides=)`), or the other one's shade shows on it as soon as
  they part. Trousers that end at the knee hang from the thigh alone, a long skirt or coat swings out behind with the calves (`follow`,
  `calf`), or they come through it. A cape goes with the trunk and only on the shoulders half with a raised arm (`behind_arms`), and ends
  before a puffed sleeve; hands clasped behind the back hold it in (`cape(held=)`), or it passes between them. A point's weights add up to
  1: what one bone gives up another takes, or that part follows the first one all the way. A vest is the trunk's cloth with an oval hole for
  the arm (`Top(hole=)`), not a jacket with a stump of a sleeve.
- **Thin or flat things are not carved.** Marching cubes and thinning keep cloth, hair and bodies; a hat's brim, a bag's flap or a cape's folds
  they smear into dents. Those are laid out: `sheet` (a cape, a cap's peak), `slab` (a bag, its flap, its pocket), `turned` (a hat, a basket).
  The painter reads a fold off the nearest points of the fine surface, so its rows lie as close as its columns, or the shade comes in blocks.
- **A dark dent or slit in the cloth** is nearly always a triangle that thinning left as long as a hand and a few mm high: it tips over when the
  body grows, and the normals round it turn to nonsense. `tidied` flips them; deep folds near a hem need a smooth inside (`shell(inner=)`). A small
  hole one looks through is a jump in the shape: folds measured along the arm must meet at the elbow (`arm_at`), and a sleeve that draws in fast
  needs its slope taken out (`Top.arm`). `mended` closes what the thinning still tears.
- **A dark wedge with straight edges**, as between the legs in every stride: the thinning left one corner for two sides of the cloth, and its
  normal suits only one of them. `parted` gives it a twin. **A hem with dark teeth**: some of the cut edge's triangles run round to the inside. A
  sewn hem in even rows lies over it (`turned_hem`, after `straight_hem`).
- **A stain with a sharp edge** is another place's paint: a patch of the texture that lies over itself. `charts(single=True)` takes it apart.
  Or the lining's: the painter reads shade and folds off the nearest points, so each side of thin cloth has to find its own (`piece.sides`).
- **A build that hangs or dies without a word** met a perfectly even ring or row of points: SciPy's `cKDTree` cannot take one inside Blender.
  Make the ring a little uneven.
- **Prints** (`folk_prints.py`): one bold pattern a person, at least 4 cm a figure. Paint can only darken a part's colour: for a light print the
  part's colour is the print's and the ground is laid darker.
- **Hair is clumps** (`folk_manes.py`, `folk_tresses.py`): broad, flat, of different widths, tapering, over a layer of its own about half as
  light. Many alike read as ropes, clumps wrapped sideways as a turban, thin tips that stand off as horns. The dark layer goes down to the
  nape (`to_the_nape`), or skin shows up into the hair from behind; with a long beard down to the collar (`to_the_collar`), or a slit of
  neck shows between the two, and over the wide foot of a strong neck (`foot`). Long open hair swings in three parts, less at its roots and
  later at its ends (`hair_calm`), or it swings like a board.
- **Things only some wear** (`piece.choice`, `folk_extras.py`), so that people who share a model differ too. Only what reaches outside the body
  counts at 64 px: it takes a sixth of the body's own area to bring two outlines down to 86 %. So a scarf's ends show beside an arm, a cape is
  longer on one side, a bag shows beside the hip, and a net, a kite, a basket, a lute or wings stand up behind a shoulder; a second hair differs
  in volume. But a thing hangs as it would in a room: a scarf's ends lie over the shoulder and fall behind the arm at 45 to 60 degrees, at most
  0.22 m beside it (`thrown`; ends that stand out sideways look like a storm). Only `wren`'s blows in the wind (`blown`).
- **One sees what carries them.** A handbag's handles go through the fingers of the left hand (`handbag`; the manner says `carry`, and that arm
  hangs), any other bag hangs by rings on a strap that lies on the clothes, also on dungarees or a shawl over them (`slung`, `Over`); on a stout
  person its ends stay at the bag (`piece.tied`). The bag lies flat against the hip or the skirt, its top leaning in (`lean`): measure the gap
  on the finished, posed person, for growing changes it by up to 10 cm, and a bag a hand's width away looks as if it floats.
- **A hat of a model's own fits the hair it is worn with** (the game presses hair flat only under a place's hat): the straw hats of both grannies
  over their low bun (`hair_b`); `snow_grandpa`'s flat cap, `short_lady`'s straw hat and `curtains_boy`'s felt hat over their own hair (`hair_a`);
  `beard_man`'s over either. `cap_boy`'s cap belongs to his first hair; `knit_grandpa`'s is a `hat`, and he looks finished without it.
- **What one person wears, things included, has at most 28,500 triangles, 27,000 on average** (two towns stand full of them). Cheapest places to
  save: curls under curls, linings nobody sees, soles.
- **One family of builds:** small kids 1.42 to 1.48 m without hair, middle 1.52 to 1.58, big 1.60 to 1.68, women 1.70 to 1.80, men 1.78 to 1.90,
  older people 1.55 to 1.70; the head shrinks a little with age.

## Titan skin

A titan's own model (`assets/titans/<id>.glb`) has a shader of its own, `look_toon_titan.gdshader`: the same toon
shading plus `assets/titans/look/look_titan.gdshaderinc`, set up by `LookToon.titan_skin()`. People, props and
buildings have none of it. A new titan shader must be named in `DayCycle.SHADE_SHADERS`, or it stays as bright as noon
all night.

- **Two tones, softer:** the edge sits at 0.08 and is 0.16 either side, cast shadows as soft, `form` 0.34, normal map
  0.85, so baked fur and scales show and round limbs stay round. The edge blush is 0.3.
- **A shade with form:** cooler and lighter towards the sky, warmer and darker towards the ground, and a strong colour
  goes a little quieter in it, never hotter; near white paint (foam, cream) goes cool. At night a strong colour gets
  darker but stays itself (red red, green green): the light on it loses the sky's blue. Grey, black and white fur
  still turn with the hour.
- **Coat and rim:** a soft falloff in from the outline (sky blue in the shade, the sun's own colour in the light) in
  place of the thin rim line.
- **Gloss** comes from the painted roughness (0.55 and rougher: none; 0.15: full): a soft sun sheen and the sky at the
  outline, and on polished parts (roughness 0.3 and smoother, a wet nose) a crisp sun spot in it. Water, a wet nose
  and polished shell have it; fur and stone do not.
- **Spot by spot** (titans built with `sh.rough`, `sh.fuzz` or `sh.clear`): a small picture, `<id>-surface`, says how
  each spot takes the light (green roughness; red 0 clear, 0.5 plain, 1 fuzz) in place of one gloss for the whole
  body. Fuzz has a halo at the outline, a softer edge and no highlight; wet spots mirror a soft window of sky that
  moves with the camera; clear water is deep in its middle, bright at its thin edge, with light moving inside. It is
  never see-through.
- **Eyes** (`M_EyePaint`): lit softly with no hard shade across them, one even tone, white catch lights by day and
  night, and a quick blink every few seconds (about 0.2 s, now and then two). `M_EyePaintStill` is the same eye
  without the blink; eyes built in separate parts (`LookToon.EYE_PARTS`) get the soft light only. A titan does not
  blink while it attacks or is hit, nor while idle comes back after it (`TitanModel` tells its own meshes:
  `eyes_held`).
- **Flames** (`M_FlamePaint`): one painted tongue, deep red (or the coat's own colour, `root=`) at its root, where it
  is lit like fur, and yellow at the tip, where it glows and licks.
- **Fire** (`M_BurningFire...`, `look_toon_flame.gdshader`): the model is only the hull; rising noise eats its edges
  into tongues and colours it by heat (pale heart, the paint's colour, deep rim). At the root it is the coat, lit like
  the coat. Cut out, never blended; the cutting fades with distance.
- **The water it stands in** (Tsunamaw's wave: `TitanSurf`, `look_toon_surf.gdshader`, `look_surf.gdshaderinc`): moves
  by itself, never a stiff ring on the body. Crests and foam run round it, pale lanes and rings of foam run down and
  out. The outer water hangs behind the titan by up to 0.32 s and catches up, the lip sloshes when it starts, stops,
  bites or is hit, a whirl drags it round, and under a leap it rises as a column with its foot on the ground. It never
  tips. No move has to tell it: it goes by where the body was. Stirred water is whiter and throws more drops. Look at
  it with `tests/battle/capture_surf.gd`.
- `tests/titans/test_titan_skin.gd` checks that every titan has the skin and people and props do not, and the painted
  eyes and flames of Cinderpup, Driplet and Vinelet (add a titan with such eyes to `KIT_BUILT`);
  `tests/titans/capture_titan_kit.gd` takes close pictures in Story Mode by day and night. The Titan-dex, the Team
  page and the menu's portraits show titans with this skin too (`LookToon.apply`).

## Grass and ground

All the land comes from one small tiling picture of soft noise (`assets/titans/look/land_noise.png`, made from a
fixed seed by `LookLand`, `scripts/titans/look_land.gd`). The land's height and the field's light and dark
patches are worked out from it once, at the start, on the CPU; the shaders only read the same picture to paint.
`tests/titans/test_look_test.gd` checks the CPU and shader numbers match.

- **Land** (`LookGround`, `scripts/titans/look_ground.gd`): a round sheet 320 m across in rings, finer near the
  middle. Flat within 3.2 m of the action (where the models stand), gentle rolls up to 0.65 m high by 12 m out,
  soft hills from 55 m that rise up to 18 m by 200 m and fade into the haze; the path is worn 4 cm into it.
- **Ground paint** (`assets/titans/look/look_ground.gdshader`): grass colour in soft light and dark swathes (the
  same patches the blades take), a soft mottle and a round grain that fades before a speck is a pixel (never noise
  drawn stretched: it reads as a motion blur), a few dry patches. Bare earth: a worn oval under the
  models (4.6 by 2.9 m) and a winding path (1.1 m wide) off to the back left, with ragged, broken grass edges,
  darker damp patches, grit and small pebbles.
- **Grass** (`LookGrass`, `scripts/titans/look_grass.gd` with `look_grass.gdshader`): clumps of thin blades, 0.16
  to 0.38 m tall and 2.6 cm wide at the root, leaning out and curving. Two fields, one draw call each: near, 3400
  clumps of 9 blades within 9 m; far, 4200 lighter clumps of 5 blades out to 26 m that shrink to nothing from
  15 m, so the grass fades into the painted ground with no line. Each clump stands on the land and takes the
  field's tint at its root: dark at the root, light at the tip, some dry tips.
- **Wind** (`assets/titans/look/look_wind.gdshaderinc`, shared by the grass and the flowers so they bend
  together; change a wind setting with `LookProps.set_wind`, which sets it on all of them): gusts roll across the
  field in waves (0.11 m at the tip, the bending tips catching the light so a lighter
  band moves over the grass) plus a quick flutter per clump (0.018 m); the root never moves. Every wind speed is a
  whole number of turns an hour, so nothing jumps when the clock wraps.
- **Grass keeps off feet and earth:** no clump within 0.45 m of a foot or a tail tip, none on the bare earth, and
  they thin and shrink over the 0.8 m next to it, so the edge is soft and broken. `tests/titans/test_look_test.gd`
  checks all three, and that every root is on the land.
- Grass is lit like the ground (its normal leans 75 % to straight up), matte, with a little light through the tips,
  so the field reads as one soft surface.

**Outdoors in Story Mode and the other places** most of the finish is painted once, as the high camera
sees it (that one never turns). The low camera, which the game opens with
(`FollowCamera.START_STYLE`), turns all the way round, so new paint must look right from every side
and from 1.5 m up. Four small tiling pictures and the paving (`assets/story/ground/`), the four made by
`scripts/story/paint/make_ground_paint.py` from fixed seeds and handed to the materials by `GroundPaint`
(`scripts/story/ground_paint.gd`):

- **Grass** (`grass_paint.gdshaderinc`, `town_grass()`): a field of overlapping tufts standing up the screen, dark and
  cool at the root, light and warm at the tip, over swathes of deep and light green. Every ground reads this one
  function, so they meet without a seam. It also gives back how light the blade is at a point: paths, banks and shores
  add it to their edge, so the grass hangs over them blade by blade.
- **Earth** (`earth_paint.gdshaderinc`): trodden flat, small clods, crumbs, and stones pressed in, lit from the top left:
  Hearthfield's wild path, the river's banks, the pond's shore, the other places' wild paths (`earth_path.gdshader`) and
  second ground.
- **Paving** (`paving_paint.gdshaderinc`, `assets/story/ground/paving_paint.png`, made by
  `scripts/story/paint/make_paving_paint.py`): bricks, herringbone, flagstones, boards, gravel and plain stone, six painted
  tiles in one texture array that hold light and shape, not colour, so every town lays them in its own colours. One read a
  pixel, on the paths only, through smaller copies (no shimmer). Pieces lean light and dark one by one and in broad
  stretches, so no repeat shows; the middle of a path is rubbed pale, its joints sandy; moss creeps in along the sides.
  Keep its import on VRAM compressed with high quality off: high quality (BPTC) took a town up to twice as long to draw in
  software, with no difference to see.
- **Edges:** kerbs stand whole with tufts of lawn hanging over them here and there; trails run out in broad soft bites with
  the blades over them. Earth and pebbles show where the grass gives out, in patches. Never a ruler line, never a dark rim.
- **Painted marks** (`painted_mark.gdshader`, `GroundPaint.mark()`): a picture laid on the ground holds the colours (a few
  centimetres a pixel); its `kinds` picture says what each spot is made of, and the shader gives it the paths' own grain.
- **Leaves** (`leaf_paint.gdshaderinc`): the hedges, in overlapping leaves that turn towards and away from the sun.
- **Water** (`water_paint.gdshaderinc`): ponds and rivers: a web of light over the shallows, soft swells, thin wave
  lines and broken foam at the shore, sparkles.
- **The sky on the water** (`water_sky.gdshaderinc`, sums in `look_mirror.gdshaderinc`): every water gives back the hour's sky, a little
  from above (0.05) and most of it far out (0.86), with the clouds as soft painted patches. Sparkles and a broken path of
  light lie on the sun's side only (by night the moon's). It is worked out from a few colours, never read off the screen.
  `WaterSky` hands those over through the project's `shader_globals`, so a new water only includes the file and calls
  `water_mirror()`, with `specular_disabled` and `SPECULAR = 0.0` (or the engine shines over it a second time).
  Puddles and shallows are `marks` with `"water": true`; a fight's creek takes its own place's sky (`FightStage`).
- **Rain and snow** (`weather_ground.gdshaderinc`, `Weather`): one shader global, `weather_now` (how wet, how hard it
  rains, how much snow lies), reaches every ground and water at once. Wet ground goes dark, paving takes the sky's
  shine, puddles grow in its low spots with the drops' rings on them; snow leaves blades and stone tops out. A new
  ground calls `weather_on()` and `weather_mirror()`, a new water adds `weather_rings()` to its slope. A closed sky is
  grey but never gloomy (`Weather.closed_over()`): the shade stays as light as the hour's. Nothing in it flashes.
- **Gusts** (`town_grass_gust()`): bands of light that travel with the wind over the painted ground, its tufts and the
  tall grass together.
- **Tufts** (`GroundCover.tuft_mesh()`, 10 triangles) are only the accent on the painted field: they stand in drifts
  with open lawn between (`GroundCover.drift()`), not spread evenly.
- A new outdoor material that includes one of the paints must call `GroundPaint`; `tests/story/test_ground_paint.gd`
  finds one without its picture (it would draw white).

## Trees, rocks and flowers

The look test and Story Mode share these. Models are built in headless Blender by `scripts/titans/blender/look_props.py`
(`assets/titans/look/look_props.glb` with `look_leaves.png` and `look_bark.png`, every random choice from one
seed) and placed by `LookProps` (`scripts/titans/look_props.gd`), standing on the drawn ground: rocks one MultiMesh, one
draw call, per kind; trees and flowers one per kind and patch of ground, for their level of detail (below).

- **Trees:** a gently bent trunk 2.9 m to the fork with flared roots and four branches into the crown (616 triangles),
  the bark a painted picture of wandering ridges and broken cracks wrapped round it, toon-shaded. The crown is 224 leaf
  cards (0.7 to 0.95 m) over seven rounded puffs, each card one painted puff of overlapping leaves from a 2x2 atlas
  (lighter towards its top, each leaf shading the one below), cut out where the picture is see-through (448 triangles).
  The cards stand upright and face out, so the painted light always comes from above; more of them
  lie on the tops and the south side, where Story Mode's high camera looks. A card's normals point
  partly out from its own puff and partly out
  from the whole crown, so the crown is one soft shape with its puffs showing, in two tones (a sunny yellow-green, a
  cool deep green in the shade), inner and lower cards darker, swaying gently, more at the top (`look_leaves.gdshader`).
  **Crowns cast no shadow**, because a cut-out shadow costs too much GPU time; trunks do. In Story Mode a tree with no
  shadow seems to float (most of all from the high camera), so there the cheap far crown and trunk are drawn into the
  shadow alone (shadow-only rows in 16 m patches, up to `LookLod.SHADOW_TO`, 40 m: the farthest ground on the high
  camera's screen, the top corners at 16:9 on the bike, is 39.2 m away, inside the sun's 42 m of shadow; the sun's
  shadows fade out over the last tenth of those 42 m, from 37.8 m, so the trees in the top corners already cast
  slightly fainter shadows). With the low camera the sun's shadows end at 16 m (`scripts/story/low_view_cost.gd`).
- **Level of detail** (`LookLod`, `scripts/titans/look_lod.gd`): far off, a tree is the cheap far tree (a trunk of 85
  triangles and a crown of 39 big cards round a closed dark heart, 98: 183 against 1064), and in the look test the two
  are blended over 22 to 28 m by a fixed screen-door pattern, the near tree keeping fewer of its pixels and the far one
  more, so nothing pops. The Mobile renderer has no fade of its own. Story Mode draws only the far tree:
  it was made for a camera 14 m up or more (`FollowCamera.OFFSET`). The low camera comes near trees and
  still gets the far one, to save triangles. Flowers: far off, they thin out to about a third (those whose
  wind phase is under `LookLod.FLOWER_KEEP`), the others shrinking away over 15 to 22 m. Each patch's
  range is widened by how far its copies stand from its middle, as Godot measures to the
  patch's box. `tests/titans/look_lod_kit.gd` checks it wherever trees or flowers are drawn. Story Mode's far crowns
  take no cast shadow (`look_leaves_unshadowed`).
- **The towns' own trees and bushes** (Cinder Hollow, Galecrest, Starfall Summit, Hearthfield's bush and coloured crowns, and the woods on the
  far hills): `scripts/story/blender/build_trees.py` builds them all from leaf cards over puffs, as above, on the kit Shellport's
  plants use (`plant_kit.py`). They share one picture, `assets/story/plants/trees.png` (`build_tree_picture.py`, `tree_sheet.py`:
  leaves, fir boughs, blossom heads and barks, nearly without colour), and each leaf's own colour is its vertex colour, so a new
  autumn red or a new tree costs no new picture. `plant_import.gd` gives them the swaying leaf shader with that colour
  (`look_leaves_tinted.gdshader`). Rebuild one with `--only maple`; the colours are the lists at the top of the script.
- **Rocks:** boulders cut by a few broad flat faces and worn round at the edges, a flat foot sunk into the ground (a
  boulder with a small stone leaning on it, 1052 triangles; a stone, 312), painted in vertex colours: warm grey with
  lighter worn edges, dark creases and foot, moss on top in patches with broken edges. Toon-shaded. Story Mode's wild
  area uses the same rocks lighter (`Rock_BigLow` 304, `Rock_SmallLow` 90). One function makes every stone in the game:
  `stone()` in `scripts/story/blender/nature_kit.py`, which also holds the leaves, blooms and firs of the wild props.
- **Stone with a place of its own** (behind the star gates, and Shellport's cliffs): a model's vertex colours times one painted
  picture for the whole place, so a rock is still one draw. `scripts/story/blender/build_stone_paint.py` paints the pictures
  (`assets/story/paint/stone/`): a height map is carved, then lit from the upper left as a painter would, with quiet parts
  between the worked ones (`calmed`; without them a wall is a net of cracks). `scripts/story/blender/rock_kit.py` builds the rock and lays every face on its picture:
  columns for Ember Deep (basalt) and Thunder Shelf (slate), rock the tide has worn for Moonwater Cove, splinters with star
  dust and veined marble for the Star Garden, dressed stone, bark and leaves for Lantern Hollow, beds of sandstone with moss on their
  ledges for the gorge. How much sky a point sees is baked into its colours (`open_sky`). `scripts/story/rock_import.gd` puts
  the picture on when Godot imports the model. Paint what a rock is made of, not noise: a player should tell the place from one stone.
- **Flowers:** a stem and five petals turned to the sky (17 triangles), the head just over the grass (0.36 m
  tall, sized 0.85 to 1.25). Patches of one colour (pink, white or yellow), bunched towards the middle, one flower
  in eight another colour so patches mix at their edges; about 2000 in the look test. They sway in the grass's
  wind.
- **Tall grass clumps:** the grass's own clump 2.3 times its size, a few round each tree and rock foot and some
  scattered, in the grass's shader.
- **Placement:** trees and rocks at chosen spots that frame the main view and fill the turntable; flowers and clumps
  from a seed. Nothing on the bare earth (0.2 m clear), within 0.5 m of a foot or inside a tree's or rock's foot; trees
  and rocks 2 m or more from a model. `tests/titans/test_look_test.gd` checks the counts, the seed, the clearances and
  the shared wind.

## Movement

- **Weight:** every move starts with anticipation (a small move the other way first: the tamer leans back before
  starting off; Diamondknite winds the sword back over 6 frames before a 4-frame slash), and ends with overshoot and
  settle (the slash goes past, then eases back over 13 frames).
- **Every titan gives by its weight** (`scripts/battle/titan_bounce.gd`): it crouches before it springs, is pressed down as it lands
  (down in 0.07 s, still after 0.44 s) and shoots up a little too tall as it evolves. Small soft ones give 1.2 times as much as drawn, blobs and
  clouds 1.25, big ones 0.6; stone, shell, metal and armour 0.2 to 0.5, and bend their knees instead. A new titan of stone or in armour
  goes into `HARD_ONES`, a blob or a cloud into `JELLIES`. It never moves the moment a blow lands (`tests/battle/test_titan_bounce.gd`).
- **Follow-through:** loose parts lag and settle on damped springs: the tamer's backpack (2.4 Hz, damping 0.3), the
  hair (as a whole a little, the bone `cap`, 3.6 Hz, 0.24; its locks in the game, 2.7 to 3.6 Hz, about 0.46), fingers
  curl more at a run; Diamondknite's tail bones each swing 1.6 frames after the one before, with 70 % of the swing.
- **Small joints** (`scripts/story/blender/tamer_joints.py`): nothing at the end of a limb is one stiff piece. The
  collar bones lift and swing with the arms, the toes stay flat on the ground while the heel peels up over the foot's
  ball, each finger closes a little before or after its neighbour, an open hand spreads, a loose one hangs with its
  little finger bent the most. They are worked out from the pose, for every move alike; a hand that holds something
  stays on it.
- **Captured, then pushed:** the tamer's body moves are motion capture (Mixamo), fitted onto the kid's own skeleton
  and size by `scripts/story/blender/retarget_tamer.py`, then pushed a little towards the cartoon: about 1.15 to 1.3
  times the arm swing, 1.4 times the spine's and 1.9 times the chest's turn at a walk, 1.1 times the walk's bounce, a
  bigger breath and sway in idle, arms 7° further out from the body than captured (the kid's hips and joggers are
  wider than the capture's) and elbows 18° more bent standing. Never stiff-realistic, never floaty. `CREDITS.md` has
  the credit.
- **Feet stay planted:** a foot on the ground does not slide. The tamer's walk, run and start lock each stance foot,
  and a swinging foot stays 3.5 cm up until it lands on its spot (checked in `tests/story/test_tamer.gd` and
  `test_motion.gd`, flat and on a slope).
- **No pops in play:** every move on foot and the blends between them are watched as the game plays them
  (`tests/story/test_moves.gd`, `moves_are_smooth_in_play`): bone turn speed, sudden changes of it, and the hands' skin
  clear of the body; the bike moves the same way, per move, with hands on the grips (`tests/story/test_moves_bike.gd`,
  `bike_moves_are_smooth_in_play`, which also plants a one-frame snap in each and must catch it); and standing low on a
  slope (the river bank) the arms swing out as the hips drop, so the bent thighs never meet the hands
  (`tests/story/test_wall_stop.gd`). Titans: Blazehound's paws and Drageen's feet are held where they stand in idle,
  attack and hit (`titan_kit.plant_feet` bends the leg to the held spot; a fast move hops or lifts a foot to move it),
  and the build fails if a standing foot's leg falls more than 1 cm short of its spot or a loop's legs do not meet at
  its seam; tails settle to rest by a move's last frame; Diamondknite is the exception: its attack slides a foot. Walks
  loop on the spot, so their stance feet move back with the stride. Clips are smooth curves through key poses, sampled
  on every frame (`titan_kit.keyed`), the tails following late (`titan_kit.follow`). Step through them frame by frame to
  check them by eye.
- **Idle breathes:** standing at ease (see Stance), the captured idle breathes, sways over the standing leg and shifts
  its weight from foot to foot about every four seconds, a little bigger than captured; never a frozen pose. Moves
  that start or end standing (start, stop, turn, mount) begin and end on the idle's stance.
- **The throw** (`throw`, 1.4 s, no capture of it: made in `build_tamer.py`): the weight goes back and the chest turns
  away as the ball comes up behind the shoulder, the left foot steps in, the hips lead, then the chest, then the arm;
  the ball goes at half of the clip (`THROW_RELEASE`), the palm behind the ball and the wrist snapping over after it,
  and the arm carries on down across the body.
- **The bike moves** (no capture of them: made in `build_tamer.py` to match the captured ones' weight): riding, the
  weight goes into each pedal in turn (the hips rock 4° towards the leg reaching down, the chest pulls against
  them, the body leans 2° further into each push, the feet ankle, the pushing hand squeezes) while the head stays
  steady; standing on the bike, the weight is on the foot on the ground and the body breathes and sways with the
  captured idle (one idle cycle long), looking about now and then; getting on (0.6 s): down into the knees and up with
  the right foot over the saddle while the bike pops out of a puff of dust right under them (`scripts/story/bike.gd`),
  so no leg ever goes through it, one foot down and one on its pedal, a small sink past the seat and up. Getting off
  is the same move backwards.
- **Smooth keys:** clips are keyed every frame at 30 fps; loops match at the seam (no pop).
- **Every move has a clear key pose** you could hold as a still and still read the action.

## Budgets (iPad)

What the iPad can draw smoothly. The GPU times are for a desktop graphics card of the GTX 1060 class, which stands in
for the iPad: what fits in 3 ms there fits the iPad's frame. A card's own speed changes from run to run, so compare a
change with the scene before it, measured in turn.

| What | Budget | Checked by |
|---|---|---|
| Tamer (hero character) | 20,000 triangles, 1 material, one 2048 colour texture (JPEG), 56 bones (22 small ones for shoulders, toes and fingers, ten for the locks of the hair), at most 4 bone weights a point | triangles: `tests/story/test_motion.gd`; bones: `tests/story/test_tamer.gd`; texture size: the build (`--texture-size`, default 2048) |
| The bike | 9,000 triangles | `tests/story/test_moves_bike.gd` |
| A titan | 25,000 triangles, 6 MB file, 2048 colour and normal textures | `tests/titans/test_titan_model.gd` |
| Look test at 1366x1024 | 3 ms GPU (mean) | `tests/titans/profile_look_test.gd` |
| Titan-dex page with a turning titan at 1366x1024 | 150 draw calls, 100,000 triangles, 3 ms GPU | `tests/dex/profile_dex_model.gd` |
| Story Mode, every game-camera view of a place | 245 draw calls, 132,000 triangles (`docs/world-kit.md`, "Budget") | `tests/check_budget.sh`; frame time: `tests/story/walk_tour.gd -- --profile`, `tests/story/wild_tour.gd -- --profile` |

About half the titans use 8,000 to 15,000 triangles and 0.8 to 1.6 MB, the others 20,000 to 24,900 and 1.9 to 4.4 MB.
Go towards the limit only where it clearly shows: Cinderpup (its own flames, a baked glow, a face that moves), Driplet
(a splash with its own picture) and Vinelet (vines, wood and leaves in one baked picture).

Ways to save when a scene is over:

- Drop the faces no one sees: inside another part, on the ground, inside a bush.
- Make slim or tiny parts (fence pickets, a lamp's glass) plain boxes.
- Take the shadow off things that lie flat or stand no higher than the grass: each model is drawn again for every pass
  of the sun's shadow.
- Give what is drawn many times a cheap far version ("Trees, rocks and flowers"). A row of props (`PropRows`) is drawn
  whole when any copy of it is in view.

## Do and don't

| Don't | Do |
|---|---|
| flat blocks, a sticker face, a big chibi head | a smooth body, natural kid proportions, a painted face with eyes that read |
| lumpy skin, hard dark scale grooves | relaxed smooth skin, soft painted scales, shade baked into creases |
| a shield floating in front of the hand, smooth cone spikes | the shield held on a grip in the fist, flat-faced crystal shards |
| a dark studio with no ground or sky | warm sun, cool rim, painted sky, haze, grass and earth |

## Checking a new model against the bar

1. Build it, then look at the mesh in Blender: no loose parts, no faces turned inside out, no two faces lying in the
   same place (they flicker in the game), and every point of a moving model weighted to a bone.
2. Take close-ups at 1366x1024 from the front, three-quarter, side and back: no facets, no floating parts.
3. Put it in the look test beside the tamer (`scenes/titans/look_test.tscn`, pictures with
   `tests/titans/capture_look_test.gd`): does it belong?
4. Film its moves and step through them frame by frame: no pops, no sliding feet.
5. Run the test that checks its budget (the table above) and `tests/titans/profile_look_test.gd`.
