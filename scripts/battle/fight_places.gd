class_name FightPlaces
extends RefCounted
## How each place looks as a fight's stage (FightStage), as data: change a colour, a light or a
## particle here and every fight there follows. Five places (GamePlaces.ORDER), five settings:
## "wild" (the place's wild area: its field, rocks and trees), "town" (its square, its own
## buildings round it), "gym" (the square before its gym, spotlights at the gym's door) and "villain"
## (the same place at night, purple, with lightning) and "night" (the same night without the storm, purple dust
## in the air: a dark titan's, NightDust). The town grass colours are PlaceMaps' own
## (Hearthfield keeps the style's).

const WILD: String = "wild"
const TOWN: String = "town"
const GYM: String = "gym"
const VILLAIN: String = "villain"
const NIGHT: String = "night"
const SETTINGS: Array[String] = [WILD, TOWN, GYM, VILLAIN, NIGHT]

## The trainers whose fights are villain fights (the story's bad guys), as
## villain_key() makes them (lowercase, no spaces or hyphens: "Hacker Lord" and "Hackerlord" are
## the same). A trainer fight against one of these gets the night stage.
const VILLAINS: Array[String] = ["hackerlord", "hackeen", "darklord"]

## Per place:
##   sun: [colour, energy, rotation (degrees)]: the late-day light of the place.
##   haze: the far haze's colour (the style's warm haze when absent).
##   ground: [deep, light, dry] grass colours of the wild field (the town uses PlaceMaps' look).
##   earth: [light, dark] bare earth.
##   weather: the particles' kind (FightSet.WEATHER) and its two colours.
##   ring: the fight ring's glow in the wild and town.
##   wild_props: [model, x, z, turned, size] round the wild field: a name in assets/story/wild (drawn
##     as Story Mode's wild props), or a res:// model of the place's own (assets/story/places/<id>/...,
##     drawn with its own materials, solid as a whole; is_own_model). None stands on the path (test_fy_common; the town's neither).
##   tree_spots: where the wild field's trees stand (Vector4: x, z, turn, size), each place its own, none in
##     the gap before the landmark (LookProps.TREES when absent); trees: only the first so many of them (all
##     when absent).
##   groves: the place's own plants: [res:// model, [Vector4 x, z, turned, size, ...]], each model one row.
##   woods: the wood along the field's far side: {"kinds": [res:// models], "under": [bushes at its foot], "back": [far trees of a
##     second wood behind it], "count", "near"
##     (m back), "size"}. leaf_tint: what the leaves of both are multiplied by.
##   path: the way through the wild field, LookLand.PATH's keys (turn in degrees, shift, slope, bend, wave,
##     half width in m, through: both ways), its "kind" (LookLand.PATH_KINDS: earth, asphalt, slabs, planks)
##     and, for a made one, "colours" [light, dark] and "line" (asphalt's dashes).
##   water: a creek, LookLand.WATER's keys and "colours" [light, deep]; none when absent. The path crosses it.
##   patches: a second ground colour in patches: [colour, share of the ground 0 to 1, size in m].
##   town: the square, what is not TOWN_SQUARE's: "path" (over the wild field's path, which runs on through
##     the town's lawn), "water" (a creek there), "paving" (PAVING_KINDS), "colours" [stone, second stone, joint],
##     "shop" and "home" (where those buildings stand in a town fight: Vector3 x, z, turn), "lamps", "props",
##     "trees" (TOWN_SQUARE's shapes).
##   bare: true for ground without a blade of grass (sand).
##   flowers: the share of the field's flowers kept (0 none).
##   wind: how hard the grass and leaves blow (LookProps' wind strength, 1 the style's).
##   backdrop: the place's own landmarks to choose from, {"wild": [res:// models], "town": [...]}, or one list
##     for both: up to BACKDROP_MOST are shown, nearest to where the fight started first (as listed when
##     not known), the first in the gap between the HP bars. Left out: picked from all the place's own
##     landmarks with models (its place.gd "landmarks"; Hearthfield's HearthTown landmarks), the
##     fight's side first (town or wild area), nearest first, within BACKDROP_TRIANGLES; a number caps how
##     many; 0 or [] none.
##   evening: true where it is always evening: the villain's night light without its storm (FightStage.dark).
##   backdrop_parts: {model: [models]} drawn with a backdrop landmark that comes in pieces (a bridge and its
##     roof), all at the first one's foot.
const LOOKS: Dictionary[String, Dictionary] = {
	"hearthfield": {
		# Hearthfield: the warm valley haze, the rail trail's gravel,
		# dogwood and redbud petals, the town's blue-and-gold ring.
		"sun": [Color(1.0, 0.8, 0.58), 1.9, Vector3(-26.0, -55.0, 0.0)],
		"haze": Color("#f0d6b8"),
		"ground": [Color(0.2, 0.42, 0.08), Color(0.6, 0.76, 0.18), Color(0.8, 0.76, 0.3)],
		"earth": [Color("#c9ae84"), Color("#9c8462")],
		"weather": ["petals", Color("#fff4f6"), Color("#d9579b")],
		"ring": Color("#f0c030"),
		"wild_props": [["log", -8.5, -7.5, 70.0, 1.0], ["rock-big", 9.5, -9.5, 160.0, 1.0]],
		"flowers": 1.0, "wind": 1.0,
		# The rail trail: a straight, wide gravel rail trail that crosses the field, clover in the grass.
		"path": {"turn": 62.0, "shift": 0.4, "slope": 0.0, "bend": 0.35, "wave": 0.2, "half": 0.95, "through": true},
		"patches": [Color(0.3, 0.5, 0.2), 0.35, 2.4],
		"tree_spots": [Vector4(-6.4, -9.5, 0.0, 1.0), Vector4(6.6, -13.0, 70.0, 1.15), Vector4(-13.0, -19.0, 140.0, 1.3),
				Vector4(14.0, -20.0, 300.0, 1.25), Vector4(11.0, 7.5, 200.0, 1.1), Vector4(-9.5, 8.5, 30.0, 0.9)],
		"groves": [["res://assets/story/places/shellport/plants/laurel.glb", [Vector4(-10.4, -12.4, 20.0, 1.2), Vector4(10.6, -13.4, 140.0, 1.2), Vector4(-4.4, -17.0, 260.0, 1.1)]],
				["res://assets/story/places/galecrest/models/flowers-lace.glb", [Vector4(8.4, -10.4, 0.0, 1.2), Vector4(-11.4, -9.6, 90.0, 1.2)]]],
		"woods": {"kinds": ["res://assets/story/places/galecrest/models/oak.glb", "res://assets/story/places/shellport/plants/sycamore.glb"], "under": ["res://assets/story/places/shellport/plants/laurel.glb", "res://assets/story/places/shellport/plants/rhododendron.glb", "res://assets/story/places/shellport/plants/fern-clump.glb"], "back": ["res://assets/story/plants/far-green.glb"],
				"count": 18, "near": 26.0, "size": 1.2},
		"backdrop": {"wild": ["res://assets/story/places/hearth/picnic-shelter.glb", "res://assets/story/places/hearth/deer-lookout.glb", "res://assets/story/places/hearth/fossil-dig.glb"],
				"town": ["res://assets/story/places/hearth/caboose.glb", "res://assets/story/places/hearth/clock-tower.glb", "res://assets/story/places/hearth/depot.glb"]},
		"town": {"paving": "brick", "colours": [Color(0.66, 0.36, 0.27), Color(0.55, 0.29, 0.23), Color(0.78, 0.7, 0.6)],
				"shop": Vector3(-9.6, -12.6, 22.0), "home": Vector3(10.6, -15.2, -14.0),
				# Either side of the trail, which runs on through the lawn.
				"lamps": [Vector2(-5.4, -5.6), Vector2(6.6, -4.6), Vector2(-7.4, 1.2), Vector2(6.0, 5.0)],
				"trees": [Vector3(-19.0, -15.0, 1.3), Vector3(20.0, -10.0, 1.25), Vector3(-18.0, 6.0, 1.1), Vector3(19.0, 7.0, 1.2),
						Vector3(0.0, 20.0, 1.3), Vector3(-5.0, -24.0, 1.4), Vector3(9.0, -26.0, 1.3)]},
	},
	"shellport": {
		# Shellport's own palette: river-cobble greens, river gravel, a misty haze and a
		# teal ring. Its wild stage is the Tide Flats's bank: its own sycamores (one leaning over the field)
		# and firs behind, river stones and a mossy boulder, a trail marker and a lantern by the path,
		# ferns and trilliums, reeds at the water's edge.
		"sun": [Color(1.0, 0.95, 0.86), 2.0, Vector3(-34.0, -40.0, 0.0)],
		"haze": Color(0.84, 0.92, 0.94),
		"ground": [Color(0.24, 0.42, 0.24), Color(0.56, 0.72, 0.38), Color(0.79, 0.77, 0.54)],
		"earth": [Color(0.73, 0.68, 0.58), Color(0.6, 0.56, 0.47)],
		"weather": ["bubbles", Color(0.86, 0.93, 0.95), Color(1.0, 1.0, 1.0)],
		"ring": Color(0.27, 0.78, 0.85),
		"wild_props": [["reeds", -6.8, -5.5, 0.0, 1.1], ["reeds", 7.5, -6.5, 120.0, 1.0], ["reeds", -8.5, 3.0, 240.0, 0.9],
				["res://assets/story/places/shellport/plants/sycamore-lean.glb", -8.0, -12.5, 330.0, 1.1],
				["res://assets/story/places/shellport/plants/sycamore.glb", 10.0, -15.2, 40.0, 1.15],
				["res://assets/story/places/starfall-summit/fir-full.glb", -4.5, -17.0, 0.0, 1.2],
				["res://assets/story/places/starfall-summit/fir-slim.glb", 6.0, -16.0, 90.0, 1.0],
				["res://assets/story/places/shellport/plants/river-birch.glb", 13.0, -4.0, 200.0, 0.9],
				["res://assets/story/places/shellport/props/river-rocks.glb", -3.0, -8.4, 20.0, 1.2],
				["res://assets/story/places/shellport/props/mossy-boulder.glb", 6.8, -9.2, 140.0, 1.1],
				["res://assets/story/places/shellport/props/trail-blaze.glb", 2.6, -10.0, 200.0, 1.0],
				["res://assets/story/places/shellport/props/lantern-post.glb", -2.4, -11.6, 0.0, 1.0],
				["res://assets/story/places/shellport/props/stump-mushrooms.glb", 8.6, 4.0, 60.0, 1.2],
				["res://assets/story/places/shellport/props/trillium.glb", -7.2, 5.6, 0.0, 1.3],
				["res://assets/story/places/shellport/plants/fern-clump.glb", 9.6, -4.4, 0.0, 1.4],
				["res://assets/story/places/shellport/plants/fern-clump.glb", -9.4, -2.6, 90.0, 1.3],
				["rock-small", 6.5, 4.5, 30.0, 1.1], ["log", -10.0, -12.0, 80.0, 1.0]],
		"flowers": 0.4, "wind": 0.9,
		# A plank walk over the Tide River's creek to the covered bridge; moss and ferns in the grass.
		"path": {"turn": 0.0, "shift": 0.1, "slope": 0.0, "bend": 0.25, "wave": 0.3, "half": 0.75, "kind": "planks",
				"colours": [Color(0.68, 0.5, 0.34), Color(0.46, 0.31, 0.21)]},
		"water": {"turn": 84.0, "shift": 7.6, "slope": 0.0, "bend": 0.9, "wave": 0.28, "half": 1.5,
				"colours": [Color(0.36, 0.7, 0.72), Color(0.05, 0.3, 0.38)]},
		"patches": [Color(0.22, 0.4, 0.26), 0.45, 2.8],
		"tree_spots": [Vector4(-14.5, -14.0, 20.0, 1.1), Vector4(11.5, -20.0, 130.0, 1.3), Vector4(-15.0, 7.0, 240.0, 1.1)],
		"groves": [["res://assets/story/places/shellport/plants/laurel.glb", [Vector4(-11.4, -12.6, 20.0, 1.2), Vector4(12.4, -12.4, 140.0, 1.2)]]],
		"woods": {"kinds": ["res://assets/story/places/starfall-summit/fir-full.glb", "res://assets/story/places/starfall-summit/fir-slim.glb", "res://assets/story/places/shellport/plants/sycamore.glb"],
				"under": ["res://assets/story/places/shellport/plants/laurel.glb", "res://assets/story/places/shellport/plants/rhododendron.glb", "res://assets/story/places/shellport/plants/fern-clump.glb"], "back": ["res://assets/story/plants/far-pine.glb", "res://assets/story/plants/far-pine.glb", "res://assets/story/plants/far-green.glb"],
				"count": 18, "near": 26.0, "size": 1.2},
		"backdrop": {"wild": ["res://assets/story/places/shellport/landmarks/covered-bridge.glb", "res://assets/story/places/shellport/landmarks/bandstand.glb", "res://assets/story/places/shellport/landmarks/blockhouse.glb"],
				"town": ["res://assets/story/places/shellport/landmarks/bandstand.glb", "res://assets/story/places/shellport/landmarks/mill-wheel.glb", "res://assets/story/places/shellport/landmarks/blockhouse.glb"]},
		"backdrop_parts": {"res://assets/story/places/shellport/landmarks/covered-bridge.glb": ["res://assets/story/places/shellport/landmarks/covered-bridge-roof.glb"]},
		"town": {"paving": "cobble", "colours": [Color(0.5, 0.6, 0.63), Color(0.74, 0.64, 0.5), Color(0.27, 0.34, 0.33)],
				"shop": Vector3(9.8, -15.2, -14.0), "home": Vector3(-11.0, -11.0, 34.0),
				"lamps": [Vector2(-7.2, -2.6), Vector2(6.9, -4.2), Vector2(-5.8, 4.8), Vector2(7.6, 2.0)],
				"props": [["bench", 8.8, -0.6, -80.0], ["bench", -9.0, 1.2, 95.0], ["flower-bed", 3.9, -9.0, 0.0],
						["flower-bed", -5.6, -8.4, 25.0], ["well", 10.5, 6.0, 0.0], ["fence", -7.0, 10.5, 0.0], ["fence", -5.0, 10.5, 0.0]],
				"trees": [Vector3(-17.0, -14.0, 1.35), Vector3(17.0, -15.0, 1.3), Vector3(4.5, -25.0, 1.4), Vector3(-5.5, -22.0, 1.2),
						Vector3(19.0, 4.0, 1.2), Vector3(-19.0, 5.0, 1.15), Vector3(1.0, 21.0, 1.3)]},
	},
	"cinder-hollow": {
		# Cinder Hollow at ember dusk: a low western sun for long shadows, a warm haze
		# light enough for the stacks to show, the trail's olive meadow on red clay, embers.
		"sun": [Color(1.0, 0.62, 0.36), 1.7, Vector3(-14.0, -62.0, 0.0)],
		"haze": Color(0.72, 0.5, 0.4),
		"ground": [Color(0.27, 0.36, 0.15), Color(0.54, 0.62, 0.28), Color(0.78, 0.7, 0.4)],
		"earth": [Color(0.54, 0.35, 0.24), Color(0.36, 0.24, 0.18)],
		"weather": ["embers", Color(1.0, 0.62, 0.2), Color(0.85, 0.32, 0.12)],
		"ring": Color(1.0, 0.55, 0.2),
		"wild_props": [["rock-big", -7.5, -6.0, 20.0, 1.2], ["rock-big", 8.0, -10.2, 140.0, 1.0], ["rock-small", 6.5, 3.5, 110.0, 1.3],
				["rock-small", -7.0, 3.0, 0.0, 1.2], ["log", 11.0, -3.0, 175.0, 1.0], ["rock-big", -12.0, -14.0, 75.0, 1.4],
				# Ash Trail's own: a split-rail fence, a trail sign, asters and an ore cart from the mill
				["res://assets/story/places/cinder-hollow/props/fence-rail.glb", -5.4, -10.5, 10.0, 1.0],
				["res://assets/story/places/cinder-hollow/props/trail-sign.glb", -10.5, -1.0, 80.0, 1.0],
				["res://assets/story/places/cinder-hollow/props/asters.glb", 4.5, -8.5, 0.0, 1.2],
				["res://assets/story/places/cinder-hollow/props/ore-cart.glb", 12.0, -9.8, 200.0, 1.0],
				# the trail's camp fire ring (embers at night), the mossy log and ferns by the field;
				# its landmarks round the field come from the backdrop (FightPlaces.backdrop_of)
				["res://assets/story/places/cinder-hollow/props/fire-ring.glb", -7.5, -9.5, 0.0, 1.0],
				["res://assets/story/places/cinder-hollow/props/log-seat.glb", -9.0, -8.2, 60.0, 1.0],
				["res://assets/story/places/cinder-hollow/props/mushroom-log.glb", 9.5, -3.5, 100.0, 1.0],
				["res://assets/story/places/cinder-hollow/props/fern.glb", 8.0, -12.5, 0.0, 1.2],
				["res://assets/story/places/cinder-hollow/props/fern.glb", -11.0, -4.5, 140.0, 1.1]],
		"flowers": 0.25, "wind": 0.7,
		# Ash Trail's red clay trail, winding past behind the foe; fallen leaves under the trees.
		"path": {"turn": 112.0, "shift": 3.4, "slope": 0.0, "bend": 1.5, "wave": 0.24, "half": 0.8, "through": true},
		"patches": [Color(0.55, 0.36, 0.16), 0.35, 2.2],
		"tree_spots": [],
		"groves": [["res://assets/story/places/cinder-hollow/trees/maple.glb", [Vector4(-10.5, -11.5, 30.0, 1.1), Vector4(10.5, -15.5, 80.0, 1.2), Vector4(12.0, 8.5, 160.0, 0.9)]],
				["res://assets/story/places/cinder-hollow/trees/oak.glb", [Vector4(-6.2, -15.5, 200.0, 1.0), Vector4(15.0, -6.0, 310.0, 1.0)]],
				["res://assets/story/places/galecrest/models/sumac.glb", [Vector4(-12.4, -7.4, 0.0, 1.2), Vector4(6.6, -13.2, 120.0, 1.1)]],
				["res://assets/story/places/galecrest/models/flowers-goldenrod.glb", [Vector4(-10.4, -9.2, 0.0, 1.2), Vector4(10.6, -10.6, 90.0, 1.2)]]],
		"leaf_tint": Color(0.82, 0.76, 0.7),
		"woods": {"kinds": ["res://assets/story/places/cinder-hollow/trees/maple.glb", "res://assets/story/places/cinder-hollow/trees/hickory.glb", "res://assets/story/places/cinder-hollow/trees/pine-dark.glb", "res://assets/story/places/cinder-hollow/trees/pine-dark.glb"],
				"under": ["res://assets/story/places/galecrest/models/sumac.glb"], "back": ["res://assets/story/plants/far-pine.glb", "res://assets/story/plants/far-pine.glb", "res://assets/story/plants/far-orange.glb", "res://assets/story/plants/far-gold.glb"],
				"count": 18, "near": 25.0, "size": 1.1},
		"backdrop": {"wild": ["res://assets/story/places/cinder-hollow/landmarks/fire-tower.glb", "res://assets/story/places/cinder-hollow/landmarks/mill.glb", "res://assets/story/places/cinder-hollow/landmarks/star-dome.glb"],
				"town": ["res://assets/story/places/cinder-hollow/landmarks/carousel.glb", "res://assets/story/places/cinder-hollow/landmarks/depot.glb", "res://assets/story/places/cinder-hollow/landmarks/clock-tower.glb"]},
		"backdrop_parts": {"res://assets/story/places/cinder-hollow/landmarks/carousel.glb": ["res://assets/story/places/cinder-hollow/landmarks/carousel-ride.glb"]},
		"town": {"paving": "brick", "colours": [Color(0.66, 0.4, 0.3), Color(0.54, 0.31, 0.24), Color(0.8, 0.7, 0.58)],
				"shop": Vector3(10.2, -15.0, -16.0), "home": Vector3(-9.8, -13.2, 18.0),
				"lamps": [Vector2(-4.6, -6.0), Vector2(6.6, -4.6), Vector2(-7.5, -1.4), Vector2(7.5, 0.6)],
				"props": [["bench", 9.0, 2.4, -105.0], ["bench", -8.8, -3.4, 68.0], ["flower-bed", -9.0, 3.8, 70.0],
						["fence", 6.0, 10.5, 0.0], ["fence", 8.0, 10.5, 0.0]],
				"trees": [Vector3(-16.5, -9.0, 1.2), Vector3(17.0, -5.0, 1.25), Vector3(-5.2, -24.0, 1.4), Vector3(7.0, -22.0, 1.15),
						Vector3(-17.0, 8.0, 1.1), Vector3(2.0, 20.0, 1.3)]},
	},
	"galecrest": {
		"sun": [Color(1.0, 0.93, 0.82), 1.8, Vector3(-48.0, -30.0, 0.0)],
		# Galecrest: Windy Pass's wind sage, ochre
		# gravel, sumac-red and goldenrod leaves on the wind, a neon cyan ring, wind-bent pines; its own
		# Wind Arch, a walnut tree, limestone shelves, a split-rail fence, whirligigs and a sumac round
		# the field. The greens are deep: lighter ones go a pale mint in this light. The gravel
		# is the ridge path's ochre, and storm glass and a trail lantern light the stage.
		"haze": Color(0.72, 0.82, 0.9),
		"ground": [Color(0.17, 0.38, 0.14), Color(0.4, 0.6, 0.22), Color(0.68, 0.7, 0.38)],
		"earth": [Color(0.62, 0.5, 0.34), Color(0.48, 0.38, 0.26)],
		"weather": ["leaves", Color(0.85, 0.35, 0.2), Color(0.95, 0.8, 0.25)],
		"ring": Color(0.07, 0.77, 1.0),
		"wild_props": [["res://assets/story/places/galecrest/models/rock-arch.glb", -9.0, -14.0, 20.0, 1.0],
				["res://assets/story/places/galecrest/models/walnut.glb", 13.5, 1.5, 0.0, 1.0],
				["res://assets/story/places/galecrest/models/outcrop-big.glb", 9.5, -5.2, 60.0, 1.0],
				["res://assets/story/places/galecrest/models/limestone-shelf.glb", -9.0, -3.0, 70.0, 1.0],
				["res://assets/story/places/galecrest/models/split-rail-fence.glb", -2.5, 12.0, 85.0, 1.0],
				["res://assets/story/places/galecrest/models/whirligig-red.glb", 7.5, 6.0, 90.0, 1.0],
				["res://assets/story/places/galecrest/models/whirligig-blue.glb", -6.5, 7.5, 80.0, 1.0],
				["res://assets/story/places/galecrest/models/sumac.glb", 9.0, 3.5, 40.0, 1.0],
				["res://assets/story/places/galecrest/models/storm-glass-big.glb", -5.0, -10.5, 0.0, 1.3],
				["res://assets/story/places/galecrest/models/storm-glass-big.glb", -13.5, -5.0, 140.0, 1.1],
				["res://assets/story/places/galecrest/models/trail-lantern.glb", -8.5, 3.0, 0.0, 1.0]],
		"flowers": 0.6, "wind": 2.2,
		# The ridge road, asphalt with its yellow dashes, runs past behind the fight to the gateway's side.
		"path": {"turn": 68.0, "shift": 4.9, "slope": 0.0, "bend": 0.9, "wave": 0.12, "half": 1.5, "through": true, "kind": "asphalt",
				"colours": [Color(0.36, 0.38, 0.43), Color(0.25, 0.27, 0.32)], "line": Color(0.95, 0.76, 0.22)},
		"patches": [Color(0.62, 0.62, 0.3), 0.4, 3.4],
		"tree_spots": [],
		"groves": [["res://assets/story/places/galecrest/models/oak.glb", [Vector4(7.4, -15.0, 70.0, 1.0), Vector4(-15.0, -18.0, 140.0, 1.2), Vector4(17.0, -13.0, 300.0, 1.1), Vector4(-13.5, 6.5, 30.0, 0.9)]],
				["res://assets/story/places/galecrest/models/flowers-chicory.glb", [Vector4(-6.6, -9.4, 0.0, 1.2), Vector4(10.6, -8.8, 90.0, 1.2)]],
				["res://assets/story/places/galecrest/models/flowers-goldenrod.glb", [Vector4(5.4, -11.0, 0.0, 1.2), Vector4(-11.4, -11.0, 60.0, 1.2)]]],
		"woods": {"kinds": ["res://assets/story/places/galecrest/models/oak.glb", "res://assets/story/places/galecrest/models/pine-bent.glb", "res://assets/story/places/starfall-summit/fir-full.glb"],
				"under": ["res://assets/story/places/shellport/plants/laurel.glb", "res://assets/story/places/shellport/plants/rhododendron.glb", "res://assets/story/places/shellport/plants/fern-clump.glb"], "back": ["res://assets/story/plants/far-pine.glb", "res://assets/story/plants/far-green.glb"],
				"count": 18, "near": 26.0, "size": 1.05},
		# Named: Galecrest's merged sets and light cones stand at the place's origin as landmarks, and picked
		# nearest-first they would beat the theatre.
		"backdrop": {"wild": ["res://assets/story/places/galecrest/models/gateway.glb", "res://assets/story/places/galecrest/models/windpump.glb", "res://assets/story/places/galecrest/models/cave-knoll.glb"],
				"town": ["res://assets/story/places/galecrest/models/gale-sign.glb", "res://assets/story/places/galecrest/models/theatre.glb", "res://assets/story/places/galecrest/models/guitar-statue.glb"]},
		"town": {"path": {"turn": 90.0, "shift": 9.3, "bend": 0.0, "half": 1.2}, "paving": "asphalt", "colours": [Color(0.33, 0.35, 0.41), Color(0.9, 0.72, 0.25), Color(0.86, 0.84, 0.78)],
				"shop": Vector3(-9.8, -12.8, 20.0), "home": Vector3(10.0, -15.0, -10.0),
				"lamps": [Vector2(-5.2, -5.6), Vector2(5.2, -5.6), Vector2(-5.4, 5.4), Vector2(7.6, 1.2)],
				"props": [["bench", 8.9, -2.6, -72.0], ["bench", -8.9, -2.6, 72.0], ["flower-bed", -9.4, 2.4, 90.0],
						["flower-bed", 9.6, 4.6, 60.0]],
				"trees": [Vector3(-17.5, -11.0, 1.1), Vector3(17.5, -11.0, 1.1), Vector3(-19.0, 3.0, 1.2), Vector3(19.0, 3.0, 1.2),
						Vector3(0.0, 20.0, 1.2)]},
	},
	"starfall-summit": {
		# Starfall Summit: clear, cold high light, a lilac haze (the cloud sea),
		# grassy balds in the town's spruce greens and oat gold, stars; its own slate outcrops, cairns,
		# wind-flagged spruce and rhododendrons of every shape round the field, a bank of cloud behind it all.
		"sun": [Color(0.92, 0.95, 1.06), 1.9, Vector3(-40.0, -60.0, 0.0)],
		"haze": Color(0.76, 0.78, 0.94),
		"ground": [Color(0.14, 0.31, 0.2), Color(0.32, 0.46, 0.28), Color(0.76, 0.62, 0.36)],
		"earth": [Color(0.55, 0.48, 0.38), Color(0.42, 0.36, 0.29)],
		"weather": ["stars", Color(0.85, 0.85, 1.0), Color(1.0, 0.95, 0.6)],
		"ring": Color(0.86, 0.72, 1.0),
		"wild_props": [["res://assets/story/places/starfall-summit/rock-outcrop.glb", -7.5, -7.0, 30.0, 1.2],
				["res://assets/story/places/starfall-summit/rock-outcrop.glb", 10.0, -3.5, 160.0, 1.0],
				["res://assets/story/places/starfall-summit/rhodo-thicket.glb", 11.0, 7.5, 70.0, 0.9],
				["res://assets/story/places/starfall-summit/rhodo-catawba.glb", -10.5, 7.5, 200.0, 0.9],
				["res://assets/story/places/starfall-summit/rock-outcrop.glb", 12.0, -14.0, 300.0, 1.4],
				["res://assets/story/places/starfall-summit/rhodo-thicket.glb", -7.0, -14.5, 10.0, 1.3],
				["res://assets/story/places/starfall-summit/rhodo-dome.glb", 4.5, -12.0, 0.0, 1.2],
				["res://assets/story/places/starfall-summit/cairn.glb", -4.0, -11.5, 40.0, 1.3],
				["res://assets/story/places/starfall-summit/fir-flagged.glb", -15.0, -9.0, 0.0, 1.2],
				["res://assets/story/places/starfall-summit/fir-flagged.glb", 16.0, -10.0, 15.0, 1.0],
				["res://assets/story/places/starfall-summit/rhodo-old.glb", 7.5, -15.0, 0.0, 1.3],
				["res://assets/story/places/starfall-summit/rhodo-dome.glb", 14.5, -6.5, 340.0, 1.1],
				["res://assets/story/places/starfall-summit/cloud-bank.glb", 10.5, -30.0, 0.0, 1.5],
				["res://assets/story/places/starfall-summit/cloud-bank.glb", -21.0, -25.0, 200.0, 1.4],
				["res://assets/story/places/starfall-summit/cloud-bank.glb", 18.0, -26.0, 165.0, 1.6]],
		"flowers": 0.2, "wind": 1.8,
		# The long trail's flat stones climbing to the ruins; golden sedge on the bald (purple patches read as stains).
		"path": {"turn": 3.0, "shift": 0.0, "slope": 0.0, "bend": 0.9, "wave": 0.34, "half": 0.7, "kind": "slabs",
				"colours": [Color(0.62, 0.64, 0.7), Color(0.44, 0.46, 0.54)]},
		"patches": [Color(0.58, 0.52, 0.28), 0.4, 2.0],
		"tree_spots": [],
		"groves": [["res://assets/story/places/starfall-summit/fir-full.glb", [Vector4(-9.5, -18.5, 0.0, 1.1), Vector4(17.0, -17.0, 70.0, 1.1), Vector4(13.5, 3.0, 200.0, 0.9)]],
				["res://assets/story/places/starfall-summit/fir-young.glb", [Vector4(-12.4, -13.0, 40.0, 1.2), Vector4(8.4, -16.0, 200.0, 1.2)]],
				["res://assets/story/places/starfall-summit/rhodo-dome.glb", [Vector4(6.4, -11.6, 0.0, 1.2), Vector4(-9.6, -10.6, 120.0, 1.2)]]],
		"woods": {"kinds": ["res://assets/story/places/starfall-summit/fir-full.glb", "res://assets/story/places/starfall-summit/fir-slim.glb", "res://assets/story/places/starfall-summit/fir-slim.glb"],
				"under": ["res://assets/story/places/starfall-summit/fir-young.glb"], "back": ["res://assets/story/plants/far-pine.glb"],
				"count": 18, "near": 24.0, "size": 1.0},
		"backdrop": {"wild": ["res://assets/story/places/starfall-summit/cloudtop-ruins.glb", "res://assets/story/places/starfall-summit/trail-shelter.glb", "res://assets/story/places/starfall-summit/star-lookout.glb"],
				"town": ["res://assets/story/places/starfall-summit/summit-arch.glb", "res://assets/story/places/starfall-summit/star-lookout.glb", "res://assets/story/places/starfall-summit/trail-shelter.glb"]},
		"town": {"paving": "flags", "colours": [Color(0.52, 0.55, 0.64), Color(0.42, 0.45, 0.55), Color(0.32, 0.42, 0.33)],
				"shop": Vector3(10.4, -15.2, -18.0), "home": Vector3(-10.0, -12.8, 14.0),
				"lamps": [Vector2(-7.4, -1.4), Vector2(4.8, -6.0), Vector2(-5.0, 5.8), Vector2(7.5, -0.8)],
				"props": [["bench", -8.9, -4.4, 62.0], ["bench", 9.2, 2.8, -108.0], ["fence", -4.6, -9.6, 0.0], ["fence", 4.6, -9.6, 0.0]],
				"trees": [Vector3(-16.0, -17.0, 1.4), Vector3(6.6, -20.0, 1.1), Vector3(18.0, -14.0, 1.35), Vector3(-19.0, 1.0, 1.2),
						Vector3(-3.0, 21.0, 1.3), Vector3(17.0, 9.0, 1.2)]},
	},
	"lantern-hollow": {
		# Behind the first star gate (GamePlaces.BEYOND): always evening ("evening": the night's light, FightStage.dark),
		# dark blue-green grass with violet patches, mushrooms and lantern flowers for lamps, fireflies.
		"evening": true,
		"sun": [Color(0.7, 0.8, 1.0), 1.6, Vector3(-44.0, -64.0, 0.0)],
		"haze": Color(0.3, 0.3, 0.55),
		"ground": [Color(0.08, 0.24, 0.24), Color(0.19, 0.44, 0.36), Color(0.34, 0.46, 0.52)],
		"earth": [Color(0.42, 0.38, 0.5), Color(0.28, 0.25, 0.36)],
		"weather": ["stars", Color(1.0, 0.9, 0.45), Color(0.6, 1.0, 0.85)],
		"ring": Color(1.0, 0.74, 0.36),
		"wild_props": [["res://assets/story/places/lantern-hollow/moon-cap.glb", -7.6, -6.4, 20.0, 1.5],
				["res://assets/story/places/lantern-hollow/moon-cap.glb", 8.6, -9.0, 140.0, 1.7],
				["res://assets/story/places/lantern-hollow/moon-cap.glb", 9.6, 4.0, 220.0, 1.2],
				["res://assets/story/places/lantern-hollow/rose-cap.glb", 5.4, -7.4, 0.0, 1.7],
				["res://assets/story/places/lantern-hollow/rose-cap.glb", -9.4, 2.8, 90.0, 1.6],
				["res://assets/story/places/lantern-hollow/old-stone.glb", -5.6, -10.6, 14.0, 1.1],
				["res://assets/story/places/lantern-hollow/old-stone.glb", 11.6, -4.0, -30.0, 1.1],
				["res://assets/story/places/lantern-hollow/lantern-flower.glb", -10.4, -9.6, 20.0, 1.3],
				["res://assets/story/places/lantern-hollow/lantern-flower.glb", 6.6, -13.0, -20.0, 1.3],
				["res://assets/story/places/lantern-hollow/moon-flowers.glb", -6.6, 5.0, 0.0, 1.4],
				["res://assets/story/places/lantern-hollow/moon-flowers.glb", 7.4, -5.4, 80.0, 1.3],
				["res://assets/story/places/lantern-hollow/night-tree.glb", -13.5, -15.0, 0.0, 1.3],
				["res://assets/story/places/lantern-hollow/night-tree.glb", 14.0, -14.0, 120.0, 1.4],
				["res://assets/story/places/lantern-hollow/night-tree.glb", -6.4, -21.0, 60.0, 1.4],
				["res://assets/story/places/lantern-hollow/night-tree.glb", 7.4, -21.0, 200.0, 1.3]],
		"flowers": 0.15, "wind": 0.5,
		"path": {"turn": 12.0, "shift": 0.0, "slope": 0.0, "bend": 1.1, "wave": 0.3, "half": 0.8, "through": true},
		"patches": [Color(0.3, 0.24, 0.48), 0.42, 2.6],
		"trees": 0,
		"backdrop": {"wild": ["res://assets/story/places/lantern-hollow/lantern-tree.glb"], "town": ["res://assets/story/places/lantern-hollow/lantern-tree.glb"]},
	},
	"moonwater-cove": {
		# Behind the second star gate: the dry floor of a sea cave by moonlight, pale sand, rocks, corals and pearls, bubbles.
		"evening": true,
		"sun": [Color(0.72, 0.88, 1.0), 1.8, Vector3(-44.0, -64.0, 0.0)],
		"haze": Color(0.16, 0.34, 0.62),
		"ground": [Color(0.5, 0.47, 0.6), Color(0.74, 0.69, 0.78), Color(0.86, 0.8, 0.84)],
		"earth": [Color(0.86, 0.8, 0.82), Color(0.6, 0.56, 0.68)],
		"weather": ["bubbles", Color(0.7, 0.95, 1.0), Color(1.0, 0.8, 0.95)],
		"ring": Color(0.35, 0.92, 0.95),
		"wild_props": [["res://assets/story/places/moonwater-cove/tide-rock.glb", -7.8, -6.6, 20.0, 1.7],
				["res://assets/story/places/moonwater-cove/tide-rock.glb", 9.0, -9.4, 200.0, 2.0],
				["res://assets/story/places/moonwater-cove/tide-rock.glb", 9.8, 4.2, 110.0, 1.3],
				["res://assets/story/places/moonwater-cove/fan-coral.glb", 5.6, -7.6, 10.0, 1.5],
				["res://assets/story/places/moonwater-cove/fan-coral.glb", -10.6, -9.8, -20.0, 1.8],
				["res://assets/story/places/moonwater-cove/tube-coral.glb", -5.4, -10.4, 0.0, 1.5],
				["res://assets/story/places/moonwater-cove/tube-coral.glb", 12.0, -4.4, 90.0, 1.5],
				["res://assets/story/places/moonwater-cove/pearl-clam.glb", 6.8, -13.0, -20.0, 1.6],
				["res://assets/story/places/moonwater-cove/pearl-clam.glb", -9.6, 2.6, 60.0, 1.2],
				["res://assets/story/places/moonwater-cove/sea-flowers.glb", -6.6, 5.0, 0.0, 1.5],
				["res://assets/story/places/moonwater-cove/sea-flowers.glb", 7.6, -5.2, 80.0, 1.4],
				["res://assets/story/places/moonwater-cove/kelp.glb", -8.8, -13.0, 40.0, 2.0],
				["res://assets/story/places/moonwater-cove/kelp.glb", 11.0, -14.0, 160.0, 2.2],
				["res://assets/story/places/moonwater-cove/cove-wall.glb", -13.0, -15.0, 20.0, 1.8],
				["res://assets/story/places/moonwater-cove/cove-wall.glb", 14.0, -14.6, -20.0, 1.8],
				["res://assets/story/places/moonwater-cove/cove-wall.glb", -6.8, -21.0, 6.0, 1.9],
				["res://assets/story/places/moonwater-cove/cove-wall.glb", 7.4, -21.0, -6.0, 1.9]],
		"bare": true, "flowers": 0.0, "wind": 0.3,
		"path": {"turn": 12.0, "shift": 0.0, "slope": 0.0, "bend": 1.1, "wave": 0.3, "half": 0.8, "through": true},
		"patches": [Color(0.44, 0.42, 0.6), 0.35, 2.8],
		"trees": 0,
		"backdrop": {"wild": ["res://assets/story/places/moonwater-cove/shell-throne.glb"], "town": ["res://assets/story/places/moonwater-cove/shell-throne.glb"]},
	},
	"thunder-shelf": {
		# Behind the third star gate: the top of a floating rock late in a stormy afternoon, storm crystals, pillars of stone,
		# trees the wind has combed, heaped clouds behind.
		"sun": [Color(1.0, 0.82, 0.66), 1.5, Vector3(-30.0, -58.0, 0.0)],
		"haze": Color(0.62, 0.52, 0.78),
		"ground": [Color(0.12, 0.29, 0.31), Color(0.3, 0.52, 0.45), Color(0.56, 0.6, 0.5)],
		"earth": [Color(0.5, 0.46, 0.58), Color(0.34, 0.31, 0.44)],
		"weather": ["stars", Color(1.0, 0.9, 0.5), Color(0.55, 1.0, 0.95)],
		"ring": Color(0.45, 1.0, 0.9),
		"wild_props": [["res://assets/story/places/thunder-shelf/pillars.glb", -8.0, -6.8, 20.0, 1.4],
				["res://assets/story/places/thunder-shelf/pillars.glb", 9.4, -9.0, 200.0, 1.7],
				["res://assets/story/places/thunder-shelf/pillars.glb", 10.4, 4.4, 110.0, 1.2],
				["res://assets/story/places/thunder-shelf/storm-crystal.glb", 5.8, -7.4, 10.0, 1.7],
				["res://assets/story/places/thunder-shelf/storm-crystal.glb", -10.2, -10.2, 80.0, 2.2],
				["res://assets/story/places/thunder-shelf/storm-crystal.glb", -9.8, 3.0, 160.0, 1.5],
				["res://assets/story/places/thunder-shelf/wind-tree.glb", -6.0, -13.0, 0.0, 1.3],
				["res://assets/story/places/thunder-shelf/wind-tree.glb", 13.4, -6.0, 8.0, 1.2],
				["res://assets/story/places/thunder-shelf/wind-tree.glb", 8.0, -16.0, -6.0, 1.4],
				["res://assets/story/places/thunder-shelf/wind-flags.glb", -5.4, -8.8, 0.0, 1.4],
				["res://assets/story/places/thunder-shelf/wind-flags.glb", 7.8, -4.8, 10.0, 1.3],
				["res://assets/story/places/thunder-shelf/cloud-flowers.glb", -6.8, 5.0, 0.0, 1.5],
				["res://assets/story/places/thunder-shelf/cloud-flowers.glb", 7.0, -6.0, 80.0, 1.5],
				["res://assets/story/places/starfall-summit/cloud-bank.glb", 10.5, -30.0, 0.0, 1.5],
				["res://assets/story/places/starfall-summit/cloud-bank.glb", -21.0, -25.0, 200.0, 1.4],
				["res://assets/story/places/starfall-summit/cloud-bank.glb", 18.0, -26.0, 165.0, 1.6],
				["res://assets/story/places/starfall-summit/cloud-bank.glb", -8.0, -31.0, 90.0, 1.7]],
		"flowers": 0.15, "wind": 2.0,
		"path": {"turn": 10.0, "shift": 0.0, "slope": 0.0, "bend": 1.0, "wave": 0.32, "half": 0.7, "through": true},
		"patches": [Color(0.4, 0.38, 0.52), 0.38, 2.4],
		"trees": 0,
		"backdrop": {"wild": ["res://assets/story/places/thunder-shelf/storm-spire.glb"], "town": ["res://assets/story/places/thunder-shelf/storm-spire.glb"]},
	},
	"ember-deep": {
		# Behind the fourth star gate: deep in the mountain, always dark ("evening"), basalt columns, warm crystals, pots of lava.
		"evening": true,
		"sun": [Color(1.0, 0.74, 0.56), 2.3, Vector3(-46.0, -40.0, 0.0)],
		"haze": Color(0.62, 0.24, 0.26),
		"ground": [Color(0.38, 0.2, 0.24), Color(0.6, 0.34, 0.32), Color(0.78, 0.5, 0.38)],
		"earth": [Color(0.72, 0.48, 0.42), Color(0.46, 0.28, 0.32)],
		"weather": ["embers", Color(1.0, 0.55, 0.15), Color(1.0, 0.8, 0.35)],
		"ring": Color(1.0, 0.55, 0.2),
		"wild_props": [["res://assets/story/places/ember-deep/columns.glb", -8.0, -6.8, 20.0, 1.5],
				["res://assets/story/places/ember-deep/columns.glb", 9.4, -9.0, 200.0, 1.8],
				["res://assets/story/places/ember-deep/columns.glb", 10.4, 4.4, 110.0, 1.2],
				["res://assets/story/places/ember-deep/ember-crystals.glb", 5.8, -7.4, 10.0, 1.7],
				["res://assets/story/places/ember-deep/ember-crystals.glb", -10.2, -10.2, 80.0, 2.2],
				["res://assets/story/places/ember-deep/violet-crystals.glb", -9.8, 3.0, 160.0, 1.6],
				["res://assets/story/places/ember-deep/violet-crystals.glb", 12.6, -5.4, 30.0, 1.8],
				["res://assets/story/places/ember-deep/columns.glb", -14.0, -15.0, 0.0, 2.2],
				["res://assets/story/places/ember-deep/columns.glb", 14.0, -17.0, 40.0, 2.4],
				["res://assets/story/places/ember-deep/columns.glb", 4.6, -22.0, 80.0, 2.4],
				["res://assets/story/places/ember-deep/columns.glb", -5.6, -21.0, 130.0, 2.2],
				["res://assets/story/places/ember-deep/lava-pot.glb", -5.2, -8.4, 0.0, 1.3],
				["res://assets/story/places/ember-deep/lava-pot.glb", 8.4, -13.0, 60.0, 1.5],
				["res://assets/story/places/ember-deep/fire-ferns.glb", -6.8, 5.0, 0.0, 1.6],
				["res://assets/story/places/ember-deep/fire-ferns.glb", 7.0, -6.0, 80.0, 1.5],
				["res://assets/story/places/ember-deep/fire-ferns.glb", -6.6, -6.0, 190.0, 1.5],
				["res://assets/story/places/ember-deep/columns.glb", 20.0, -20.0, 200.0, 2.6],
				["res://assets/story/places/ember-deep/columns.glb", -20.0, -19.0, 300.0, 2.6]],
		"flowers": 0.0, "wind": 0.2,
		"path": {"turn": -8.0, "shift": 0.0, "slope": 0.0, "bend": 1.0, "wave": 0.3, "half": 0.7, "through": true},
		"patches": [Color(0.4, 0.22, 0.3), 0.4, 2.6],
		"trees": 0,
		"backdrop": {"wild": ["res://assets/story/places/ember-deep/heart-crystal.glb"], "town": ["res://assets/story/places/ember-deep/heart-crystal.glb"]},
	},
	"star-garden": {
		# Behind the last star gate: a lawn under all the stars, white trees in blossom, marble urns, planets, the great moon.
		"evening": true,
		"sun": [Color(0.9, 0.88, 1.0), 1.7, Vector3(-44.0, -60.0, 0.0)],
		"haze": Color(0.24, 0.2, 0.56),
		"ground": [Color(0.08, 0.26, 0.27), Color(0.2, 0.48, 0.4), Color(0.56, 0.78, 0.6)],
		"earth": [Color(0.66, 0.62, 0.82), Color(0.42, 0.4, 0.62)],
		"weather": ["stars", Color(1.0, 0.88, 0.5), Color(0.6, 0.95, 1.0)],
		"ring": Color(1.0, 0.82, 0.4),
		"wild_props": [["res://assets/story/places/star-garden/moon-tree.glb", -8.6, -7.4, 20.0, 1.4],
				["res://assets/story/places/star-garden/moon-tree.glb", 10.0, -9.6, 200.0, 1.6],
				["res://assets/story/places/star-garden/marble-urn.glb", 10.2, 4.2, 110.0, 1.5],
				["res://assets/story/places/star-garden/star-bush.glb", 5.8, -7.4, 10.0, 1.5],
				["res://assets/story/places/star-garden/moon-tree.glb", -12.0, -13.0, 80.0, 1.6],
				["res://assets/story/places/star-garden/marble-urn.glb", -9.4, 3.0, 160.0, 1.5],
				["res://assets/story/places/star-garden/star-bush.glb", -5.4, -8.6, 30.0, 1.4],
				["res://assets/story/places/star-garden/moon-tree.glb", 15.0, -16.0, 0.0, 1.8],
				["res://assets/story/places/star-garden/star-bush.glb", 8.6, -12.4, 0.0, 1.6],
				["res://assets/story/places/star-garden/star-lilies.glb", -6.6, 5.0, 0.0, 1.6],
				["res://assets/story/places/star-garden/star-lilies.glb", 7.0, -5.8, 80.0, 1.5],
				["res://assets/story/places/star-garden/star-lilies.glb", -6.8, -5.6, 190.0, 1.5],
				["res://assets/story/places/star-garden/moon-tree.glb", -20.0, -20.0, 60.0, 2.0],
				["res://assets/story/places/star-garden/planet-ring.glb", 22.0, -40.0, 10.0, 2.4],
				["res://assets/story/places/star-garden/planet-blue.glb", -26.0, -38.0, 10.0, 1.7]],
		"flowers": 0.35, "wind": 0.5,
		"path": {"turn": 6.0, "shift": 0.0, "slope": 0.0, "bend": 1.0, "wave": 0.3, "half": 0.7, "through": true},
		"patches": [Color(0.3, 0.3, 0.56), 0.36, 2.4],
		"trees": 0,
		"backdrop": {"wild": ["res://assets/story/places/star-garden/crescent.glb"], "town": ["res://assets/story/places/star-garden/crescent.glb"]},
	},
}

## Each gym's colour (its type): the ring, the spotlights' tint and the bunting in a gym fight.
const GYM_COLOURS: Dictionary[String, Color] = {
	"first": Color(0.45, 0.95, 0.35), "tide": Color(0.35, 0.75, 1.0), "ember": Color(1.0, 0.45, 0.15),
	"gale": Color(1.0, 0.92, 0.3), "star": Color(0.8, 0.55, 1.0),
}

## The villain's night: sky (top, horizon), ambient, moon light and the lightning's colour.
const NIGHT_SKY_TOP: Color = Color(0.07, 0.05, 0.2)
const NIGHT_SKY_MIDDLE: Color = Color(0.2, 0.12, 0.38)
const NIGHT_SKY_HORIZON: Color = Color(0.38, 0.27, 0.56)
const NIGHT_CLOUD: Color = Color(0.54, 0.51, 0.82)
const NIGHT_CLOUD_SHADE: Color = Color(0.17, 0.11, 0.32)
const NIGHT_AMBIENT: Color = Color(0.36, 0.42, 0.7)
const NIGHT_MOON: Color = Color(0.6, 0.7, 1.0)
const NIGHT_HAZE: Color = Color(0.15, 0.19, 0.38)
## How strong the moon is against the day's sun, and the shade and the light from behind of what the toon and leaf shaders
## draw (DayCycle's shade_light and back_light), and what it leaves of a titan's own colour: titans, trees and lamps sink into the night with the ground.
const NIGHT_MOON_SHARE: float = 0.95
const NIGHT_SHADE: Vector3 = Vector3(0.44, 0.48, 0.82)
const NIGHT_TITAN: Color = Color(0.74, 0.8, 0.96)
const NIGHT_BACK: Vector3 = Vector3(0.34, 0.2, 0.5)
## The lamps' warm light at night against the purple dark: the bulb, and the pool of it on the ground.
const NIGHT_LAMP: Color = Color(3.0, 1.9, 0.8)
const NIGHT_POOL: Color = Color(1.0, 0.6, 0.25)
## What black and white become in it (LookLight.grade_curve).
const NIGHT_LIFT: Color = Color(0.02, 0.018, 0.065)
const NIGHT_TINT: Color = Color(1.0, 0.98, 1.0)
const LIGHTNING: Color = Color(0.85, 0.7, 1.0)
const VILLAIN_RING: Color = Color(0.8, 0.3, 1.0)

## The square is the fight's middle; the camera looks north (-z) from the south (+z). What stands round
## it and how it is paved is the place's own (look's "town"; TOWN where it says nothing), and its
## buildings are the place's own four. In a gym fight the gym stands behind the foe (GYM_AT), its door and
## sign in the gap between the HP bars; in a town fight a landmark does, the shop and the home at its sides.
const SQUARE_RADIUS: float = 7.5
const GYM_AT: Vector3 = Vector3(0.1, 0.0, -14.5)
const PAVING_KINDS: Array[String] = ["slabs", "brick", "cobble", "asphalt", "flags"]
## The square where a place says nothing: its paving, its buildings (x, z, turned degrees), lamps (x, z),
## benches and wells ([model, x, z, turned]) and trees (x, z, size).
const TOWN_SQUARE: Dictionary = {
	"paving": "slabs", "colours": [Color(0.78, 0.72, 0.62), Color(0.72, 0.66, 0.56), Color(0.55, 0.5, 0.44)],
	"shop": Vector3(-9.6, -12.6, 22.0), "home": Vector3(10.6, -15.2, -14.0),
	"lamps": [Vector2(-6.4, -4.4), Vector2(6.6, -4.6), Vector2(-7.4, 1.2), Vector2(7.2, 3.4)],
	"props": [["bench", 9.0, 0.5, -90.0], ["bench", -9.2, 0.0, 90.0], ["flower-bed", -4.4, -8.6, 0.0],
			["flower-bed", 6.2, -8.8, 0.0], ["fence", 5.0, 10.5, 0.0], ["fence", 7.0, 10.5, 0.0]],
	"trees": [Vector3(-19.0, -12.0, 1.3), Vector3(20.0, -10.0, 1.25), Vector3(-18.0, 6.0, 1.1), Vector3(19.0, 7.0, 1.2),
			Vector3(0.0, 20.0, 1.3), Vector3(-5.0, -24.0, 1.4), Vector3(9.0, -26.0, 1.3)],
}


## The backdrop (look's "backdrop"): at most this many landmarks, and this many triangles in all
## (a fight stays under about 100,000 triangles with two titans). Counted at full detail: Hearthfield's painted depot and
## clock tower come to 22,818; so far behind the fight they are drawn at their lower details.
const BACKDROP_MOST: int = 3
const BACKDROP_TRIANGLES: int = 23000
## Where they stand (stage space: x, z, turned degrees). The first is the one the player sees while they
## choose: behind the foe, scaled down until no HP bar covers any of it on the narrowest screen (the iPad's 4:3):
## either it rises between the two bars (GAP_WIDTH across and up to GAP_HEIGHT), or it stays below them and may be
## wide (UNDER_WIDTH, up to UNDER_HEIGHT), whichever lets it stand bigger (m, at GAP_FROM m from the fight's camera; the gap narrows nearer). The others stand behind the camera, for the shots that look back
## (over the foe's shoulder), at most BACKDROP_WIDTH across and high: at the sides they would be half under the bars.
## In a gym fight the gym itself is in the gap, so only those two stand there.
const BACKDROP_SPOTS: Array[Vector3] = [Vector3(0.0, -18.0, 0.0), Vector3(-10.5, 14.5, 145.0), Vector3(11.0, 14.5, -142.0)]
const GAP_WIDTH: float = 3.7
const GAP_HEIGHT: float = 5.4
const UNDER_WIDTH: float = 9.0
const UNDER_HEIGHT: float = 2.67
const GAP_FROM: float = 26.2
const BACKDROP_WIDTH: float = 8.0


## What the square of place `place` is like: TOWN_SQUARE with the place's own over it.
static func town(place: String) -> Dictionary:
	return TOWN_SQUARE.merged(look(place).get("town", {}), true)


## The trees of `of_look`'s wild field (its "tree_spots", the first "trees" of them).
static func trees_of(of_look: Dictionary) -> Array[Vector4]:
	var out: Array[Vector4] = []
	out.assign(of_look.get("tree_spots", LookProps.TREES))
	return out.slice(0, int(of_look.get("trees", out.size())))


## Where the place's own plants stand beside its wild field: the style's trees and the look's "groves".
static func plants_of(of_look: Dictionary) -> Array[Vector4]:
	var out: Array[Vector4] = trees_of(of_look)
	for grove: Array in of_look.get("groves", []):
		out.append_array(grove[1])
	return out


## Every model drawn for backdrop landmark `path` at place `place`: itself and its "backdrop_parts".
static func parts_of(place: String, path: String) -> Array[String]:
	var out: Array[String] = [path]
	out.append_array((look(place).get("backdrop_parts", {}) as Dictionary).get(path, []))
	return out


## Place `place`'s own landmarks with models: [[model path, its middle in the world]].
static func landmarks_of(place: String) -> Array[Array]:
	var out: Array[Array] = []
	if place == GamePlaces.HEARTHFIELD:
		for entry: Array in HearthTown.all():
			# Not the pieces the tamer walks on (footbridge, culvert, dock): flat, no scenery.
			if HearthTown.LOW.has(str(entry[0])):
				continue
			out.append([HearthTown.model(str(entry[0])), HearthTown.middle(entry)])
		return out
	if not PlaceMaps.has(place):
		return out
	for entry: Variant in PlaceMaps.of(place).get("landmarks", []):
		# "backdrop": false keeps a landmark out (ground laid over the wild path, hills).
		if entry is Dictionary and (entry as Dictionary).has("model") and (entry as Dictionary).has("at") \
				and (entry as Dictionary).get("backdrop", true) != false:
			out.append([str(entry["model"]), PlaceMaps.world(place, entry["at"] as Vector2)])
	return out


## The models of the fight's backdrop at place `place` (the look's "backdrop", or picked from its
## landmarks: those on the fight's side (its wild area when `wild`, else its town) first, then the other
## side's), nearest to `at` first when known: the first stands in the gap between the HP bars.
static func backdrop_of(place: String, at: Variant, wild: bool) -> Array[String]:
	var wanted: Variant = look(place).get("backdrop", BACKDROP_MOST)
	if wanted is Dictionary:
		wanted = (wanted as Dictionary).get("wild" if wild else "town", [])
	var out: Array[String] = []
	if wanted is Array:
		out.assign(wanted)
		if at is Vector3:
			# The nearest to the tamer first (in the gap between the bars): what they were just looking at.
			var far: Dictionary[String, float] = {}
			for mark: Array in landmarks_of(place):
				far[mark[0]] = minf(far.get(mark[0], INF), (at as Vector3).distance_to(mark[1]))
			# As listed when neither is nearer (a model that is no landmark of the place has no distance).
			var listed: Array[String] = out.duplicate()
			out.sort_custom(func(a: String, b: String) -> bool:
				var from_a: float = far.get(a, INF)
				var from_b: float = far.get(b, INF)
				return from_a < from_b or (from_a == from_b and listed.find(a) < listed.find(b)))
		return out.slice(0, BACKDROP_MOST)
	var most: int = mini(int(wanted), BACKDROP_SPOTS.size())
	var marks: Array[Array] = landmarks_of(place)
	var from: Vector3 = at if at is Vector3 else Vector3.INF
	# The same side's landmarks first (nearest first when `at` is known), then the other side's.
	var same: Array[Array] = marks.filter(func(m: Array) -> bool: return GamePlaces.in_wild(place, m[1]) == wild)
	var other: Array[Array] = marks.filter(func(m: Array) -> bool: return GamePlaces.in_wild(place, m[1]) != wild)
	if from != Vector3.INF:
		var nearer: Callable = func(a: Array, b: Array) -> bool: return from.distance_to(a[1]) < from.distance_to(b[1])
		same.sort_custom(nearer)
		other.sort_custom(nearer)
	marks = same + other
	var triangles: int = 0
	for mark: Array in marks:
		var path: String = mark[0]
		if out.size() >= most or out.has(path) or not ResourceLoader.exists(path):
			continue
		var cost: int = ModelRows.triangles_of(path)
		if triangles + cost > BACKDROP_TRIANGLES:
			continue
		triangles += cost
		out.append(path)
	return out


## True for a wild_props model that is a file of the place's own (a res:// path), not a shared wild name.
static func is_own_model(model: String) -> bool:
	return model.begins_with("res://")


## Looks that exist only while a test runs (add_test_look): made-up data, as PlaceMaps' test places.
static var _test_looks: Dictionary[String, Dictionary] = {}


## The look of place `place` (Hearthfield's for one it does not know).
static func look(place: String) -> Dictionary:
	if _test_looks.has(place):
		return _test_looks[place]
	return LOOKS.get(place, LOOKS[GamePlaces.HEARTHFIELD])


## Adds a made-up look `data` for place `id` while a test runs (pass where() a "place" of `id` by hand).
static func add_test_look(id: String, data: Dictionary) -> void:
	_test_looks[id] = data


static func remove_test_look(id: String) -> void:
	_test_looks.erase(id)


## Where a fight stands, for FightStage: {"place": a GamePlaces id, "setting": one of SETTINGS,
## "gym": the gym id (a gym fight), "wild": in the wild area (a villain's stage follows it), "at":
## where the tamer stood in the world (null when not known; the backdrop's nearest landmarks)}.
## A gym fight is in its gym; a villain's fight is the villain setting wherever it starts; any
## other is the place's wild area or town by where the tamer is, at night when the wild titan is a `dark` one.
static func where(place: String, in_wild: bool, gym: String = "", villain: bool = false, at: Variant = null, dark: bool = false) -> Dictionary:
	var known: String = place if LOOKS.has(place) else GamePlaces.HEARTHFIELD
	var setting: String = WILD if in_wild else TOWN
	if villain:
		setting = VILLAIN
	elif not gym.is_empty():
		setting = GYM
	elif dark:
		setting = NIGHT
	return {"place": known, "setting": setting, "gym": gym, "wild": in_wild and gym.is_empty(), "at": at}


## Whether a fight in `setting` is at night.
static func is_night(setting: String) -> bool:
	return setting == VILLAIN or setting == NIGHT


## Whether a trainer named `who` is one of the villains.
static func is_villain(who: String) -> bool:
	return VILLAINS.has(villain_key(who))


## A name as VILLAINS holds it: lowercase, without spaces, hyphens or dots.
static func villain_key(who: String) -> String:
	return who.to_lower().replace(" ", "").replace("-", "").replace(".", "")


## The fight's where, from the Story's area and room, where the tamer stands and the Battle.
static func of_fight(area: String, room: String, at: Vector3, battle: Battle) -> Dictionary:
	# A trainer's fight is a "gym" Battle too (one titan after another): in the gym are its leader's and
	# those of its members, who are met in its room (GameGyms.MEMBERS).
	var gym: String = ""
	if battle != null and battle.gym and not battle.is_trainer():
		gym = gym_id_of(battle.gym_data, area)
	elif battle != null and battle.is_trainer() and room == GameGyms.IN_GYM:
		gym = GamePlaces.gym_of(area)
	var villain: bool = battle != null and is_villain(battle.trainer_name)
	return where(area, room.is_empty() and GamePlaces.in_wild(area, at), gym, villain, at if room.is_empty() else null,
		battle != null and not battle.gym and battle.foe().species.dark)


## The gym id (GameGyms) whose data is `data`, or place `area`'s gym when none matches.
static func gym_id_of(data: Dictionary, area: String) -> String:
	for id: String in GameGyms.ORDER:
		if GameGyms.GYMS[id] == data:
			return id
	return GamePlaces.gym_of(area)
