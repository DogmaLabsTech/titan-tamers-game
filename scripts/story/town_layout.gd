class_name TownLayout
extends RefCounted
## Where everything in the first town stands, in metres (Godot: x right, y up, -z north, away from
## the camera). The scene builder places the pieces from here and the tests read the same numbers,
## so moving a house moves its wall in both.

## The hedge runs round the town at this distance from the middle.
const HALF: float = 18.0
const HEDGE_THICKNESS: float = 1.0
const HEDGE_HEIGHT: float = 1.4
## Grass reaches past the hedge so the edge of the world never shows: GROUND_SIZE wide, from the
## north hedge (where the wild area's own rolling ground takes over, WildLayout) to GROUND_SIZE / 2
## south of the middle.
const GROUND_SIZE: float = 90.0
const GROUND_NORTH: float = -HALF

## The plain house's footprint and wall height (scripts/story/blender/build_town_pieces.py makes it
## this size). A building whose own models are not made yet stands as a plain house.
const HOUSE_SIZE: Vector3 = Vector3(5.0, 2.8, 4.0)
## [plain model (used until the building's outside.glb is made), middle of the footprint, turned
## (0: the door faces south, +z, towards the camera, as every building's does), the building whose
## room its door leads into (BuildingList)]. The shop and the gym stand north of the cross path, the
## home and the Medical Center south of it, their doors on the south path. The gym's back is against
## the north hedge: nowhere to stand behind it, where its size would fill the screen.
const HOUSES: Array[Array] = [
	["house-red", Vector3(-8.0, 0.0, 5.6), 0.0, "home"],
	["house-blue", Vector3(-8.8, 0.0, -8.0), 0.0, "shop"],
	["house-blue", Vector3(8.6, 0.0, 5.0), 0.0, "medical"],
	["house-red", Vector3(8.7, 0.0, -13.3), 0.0, "gym"],
]
## The plain house's door, from its middle: across, and the footprint's front edge (the porch step
## starts there).
const DOOR_OFFSET: Vector3 = Vector3(0.7, 0.0, 2.0)
## The plain house's doorway (build_town_pieces.py): its front wall stands this far out from the
## middle, the opening is DOORWAY_HALF either side of the door's x, and the dark hall behind it
## reaches HALL_DEPTH in. A building's own model gives its own (house_shape()).
const DOOR_WALL_Z: float = 1.42
const DOORWAY_HALF: float = 0.5
const HALL_DEPTH: float = 1.1
## The porch step, from a house's door (x across, z out from the footprint's front edge): where the
## tamer stands for the door to open.
const STEP_HALF_WIDTH: float = 0.85
const STEP_DEPTH: float = 1.1

## Per house, worked out once (house_shape()).
static var _shapes: Array[Dictionary] = []

## The gate to the wild area, in the middle of the north hedge (scripts/story/gate.gd opens it).
const GATE_POSITION: Vector3 = Vector3(0.0, 0.0, -HALF)
const GATE_SIZE: Vector3 = Vector3(4.5, 2.7, 0.6)
## The stone posts either side of the doors (scripts/story/blender/build_gate.py): each blocks a box
## this big round its middle, this far from the gate's middle.
const GATE_POST_SIZE: Vector3 = Vector3(0.66, 2.7, 0.6)
const GATE_POST_X: float = 1.92
## The doorway between the posts (what the closed doors block).
const GATE_OPENING: float = 2.0 * GATE_POST_X - GATE_POST_SIZE.x

## Trees inside the hedge (they block the way) and outside it (only scenery). The blocking circle is
## wider than the trunk so the tamer's head stays out of the crown.
const TREE_RADIUS: float = 0.9
## Hearthfield's trees: each spot's kind is TREE_KINDS' at the same index
## (StoryTrees draws each kind its own shape and colour, TREE_LOOKS).
const TREES: Array[Vector3] = [
	Vector3(-15.8, 0.0, -12.0), Vector3(-14.2, 0.0, 5.5), Vector3(3.2, 0.0, -14.5), Vector3(-15.0, 0.0, 11.0),
	Vector3(15.2, 0.0, -14.5), Vector3(15.8, 0.0, 0.2), Vector3(-13.0, 0.0, -16.6), Vector3(15.4, 0.0, 9.0),
	Vector3(3.8, 0.0, 7.8), Vector3(-15.2, 0.0, -6.0), Vector3(14.8, 0.0, 12.0),
]
# None stands at (-7.5, 15.6) or (8, 15.6): the depot and the caboose (HearthTown) stand there.
const TREE_KINDS: Array[String] = [
	"oak", "oak", "poplar", "poplar", "maple", "maple", "dogwood", "dogwood", "redbud", "magnolia", "magnolia",
]
## Per kind: [crown size across (x, z) and up, from the style tree's at TOWN_SIZE; inner leaf tint; outer
## leaf tint] (look_leaves' inner_tint and outer_tint: the style's are (0.55, 0.7, 0.62) and (1.05, 1.05, 0.8)).
## The season's look is set here: spring blossom on the dogwoods and redbuds, maples green (their autumn red
## is the commented tint).
const TREE_LOOKS: Dictionary[String, Array] = {
	"oak": [Vector3(1.25, 1.05, 1.25), Color(0.5, 0.66, 0.5), Color(0.98, 1.02, 0.74)],
	"poplar": [Vector3(0.78, 1.45, 0.78), Color(0.58, 0.76, 0.56), Color(1.12, 1.12, 0.72)],
	# Autumn: Color(0.9, 0.36, 0.22), Color(1.5, 0.62, 0.32).
	"maple": [Vector3(1.0, 0.95, 1.0), Color(0.56, 0.7, 0.52), Color(1.08, 1.06, 0.72)],
	# The leaf picture is green: blossom tints lift its red and blue far past 1 to turn it white or pink.
	"dogwood": [Vector3(0.95, 0.7, 0.95), Color(2.3, 1.2, 3.0), Color(3.1, 1.6, 4.0)],
	"redbud": [Vector3(0.85, 0.72, 0.85), Color(2.5, 0.42, 2.4), Color(3.3, 0.58, 3.1)],
	"magnolia": [Vector3(1.05, 1.1, 1.05), Color(0.34, 0.5, 0.42), Color(0.72, 0.86, 0.62)],
}
## North of the hedge is the wild area: its trees are WildLayout's.
const OUTER_TREES: Array[Vector3] = [
	Vector3(-24.0, 0.0, -8.0), Vector3(24.5, 0.0, -9.0), Vector3(-23.5, 0.0, 8.0), Vector3(23.0, 0.0, 7.0),
	# South of the main line the train runs on (HearthScenery.MAIN_LINE_Z).
	Vector3(-22.0, 0.0, 25.5), Vector3(21.0, 0.0, 25.0),
]

## Paths: [middle, size on the ground (x, z)]. The main path runs from the south to the gate, the
## cross path passes the shop's and the gym's doors, the south path the home's and the Medical
## Center's.
const PATH_WIDTH: float = 3.0
## Each path has a border of darker stones this wide on both sides.
const KERB_WIDTH: float = 0.25
const PATHS: Array[Array] = [
	[Vector3(0.0, 0.0, -1.0), Vector2(PATH_WIDTH, 34.0)],
	[Vector3(0.0, 0.0, -1.0), Vector2(26.0, PATH_WIDTH)],
	[Vector3(0.0, 0.0, 11.2), Vector2(24.0, PATH_WIDTH)],
]

## Where the tamer starts, on the main path near the south hedge, looking north.
const START: Vector3 = Vector3(0.0, 0.0, 5.0)

## The small props (scripts/story/blender/build_props.py makes them; a model's front faces south,
## +z). Turned 0, 90, 180 or 270 degrees only, so their blocking boxes stay square to the paths.
## A row of pieces: [middle of the first piece, pieces, turned, model ("fence" when left out)]. The
## pieces are FENCE_LENGTH long and run along x (along z when turned 90 or 270). The shop's low brick
## planter walls and the gym's green and yellow picket fence close the two north gardens, with a gap where the door
## path comes through. (No fence in front of the inn: old saves and spots stand along Tree Street there.)
const FENCE_LENGTH: float = 2.0
const FENCES: Array[Array] = [
	[Vector3(-11.2, 0.0, -3.1), 2, 0.0, "planter-wall"],
	[Vector3(-5.4, 0.0, -3.1), 1, 0.0, "planter-wall"],
	[Vector3(4.8, 0.0, -3.1), 2, 0.0, "garden-fence"],
	[Vector3(10.6, 0.0, -3.1), 2, 0.0, "garden-fence"],
]
## Street lamps beside the main path, at both ends of the cross path and by the gate.
const LAMPS: Array[Vector3] = [
	Vector3(-2.2, 0.0, 13.4), Vector3(2.2, 0.0, 1.5), Vector3(-2.2, 0.0, -4.5), Vector3(2.2, 0.0, -10.5),
	Vector3(-12.6, 0.0, 1.3), Vector3(13.2, 0.0, 1.3), Vector3(3.0, 0.0, -16.2), Vector3(-3.0, 0.0, -16.2),
]
## The lamps' model: Hearthfield's green downtown lamp with two globes and a flower basket; the
## four along Main Street (LAMP_BANNERS, by index in LAMPS) carry a blue-and-gold banner too.
const LAMP_MODEL: String = "lamp-downtown"
const LAMP_BANNER_MODEL: String = "lamp-banner"
const LAMP_BANNERS: Array[int] = [1, 2, 4, 5]
## The town's props that neither fade nor glow are drawn merged per square this many metres across
## (PropRows.cell_size): one draw per square instead of one per model (the budget, docs/world-kit.md).
const PROP_CELL: float = 6.0
## The town's props no higher than about a knee, which cast no shadow (PropRows.flat_models): their
## shadow is a speck under them, and each costs triangles in both shadow splits.
const FLAT_PROPS: PackedStringArray = ["apple-crates", "milk-churns", "flower-barrel", "wheelbarrow-cans", "pumpkins", "flower-border"]
## The depot platform's top (HearthTown.PLATFORM_TOP): the props standing on it.
const PLATFORM_TOP: float = 0.3
## Everything else: [model, middle, turned], grouped by the town's scenes.
const PROPS: Array[Array] = [
	# 1. The depot (south strip).
	["platform-bench", Vector3(-6.2, PLATFORM_TOP, 14.9), 0.0],
	# Its box stays wholly on the platform (z 13.15 to 15.65).
	["luggage-cart", Vector3(-4.7, PLATFORM_TOP, 14.45), 90.0],
	["water-tank", Vector3(-15.5, 0.0, 14.2), 0.0],
	["milk-churns", Vector3(-14.0, 0.0, 15.4), 0.0],
	["crossbuck", Vector3(-2.3, 0.0, 15.3), 0.0],
	["crossbuck", Vector3(2.3, 0.0, 15.3), 0.0],
	["buffer-stop", Vector3(-16.3, 0.3, 16.58), 90.0],
	["buffer-stop", Vector3(16.3, 0.3, 16.58), 270.0],
	["handcar", Vector3(3.8, 0.43, 16.6), 90.0],
	["mile-post", Vector3(2.3, 0.0, 13.5), 0.0],
	# On the platform's west end: on the ground there it would stand half inside the platform.
	["flower-barrel", Vector3(-12.6, PLATFORM_TOP, 13.6), 0.0],
	["flower-barrel", Vector3(-3.6, 0.0, 13.4), 0.0],
	["baggage", Vector3(3.7, 0.0, 14.5), 0.0],
	# Over the rails, facing the town's camera: the station's name and the signal.
	["station-sign", Vector3(-8.5, 0.3, 17.25), 0.0],
	["signal-post", Vector3(5.0, 0.3, 17.25), 0.0],
	# 2. Tree Street porch (round the inn).
	["mailbox", Vector3(-4.8, 0.0, 8.3), 0.0],
	["little-library", Vector3(-3.6, 0.0, 8.25), 0.0],
	["tire-swing", Vector3(-12.8, 0.0, 5.5), 0.0],
	["birdbath", Vector3(-13.0, 0.0, 8.6), 0.0],
	["clothes-line", Vector3(-14.3, 0.0, 2.2), 90.0],
	["dog-house", Vector3(-13.3, 0.0, 3.3), 90.0],
	["flower-bed", Vector3(-6.7, 0.0, 2.3), 0.0],
	["bench-park", Vector3(-4.0, 0.0, 1.4), 180.0],
	# 3. Main Street (the lamps are LAMPS; the shop's planter walls are in FENCES).
	["bike-rack", Vector3(-3.2, 0.0, -3.9), 0.0],
	["news-box", Vector3(-2.35, 0.0, -5.6), 0.0],
	["hydrant", Vector3(12.6, 0.0, 1.1), 0.0],
	["trash-bin", Vector3(-2.4, 0.0, 1.15), 0.0],
	["brick-planter", Vector3(-8.5, 0.0, 1.55), 0.0],
	["brick-planter", Vector3(2.65, 0.0, -3.75), 0.0],
	["bench-park", Vector3(11.5, 0.0, 1.4), 180.0],
	["chalkboard", Vector3(-5.2, 0.0, -5.2), 0.0],
	# 4. The farmers market by the clinic (the string lights are StringLights').
	["stall-apples", Vector3(4.58, 0.0, 2.84), 0.0],
	["stall-flowers", Vector3(13.8, 0.0, 4.4), 270.0],
	["apple-crates", Vector3(3.9, 0.0, 4.15), 0.0],
	["pumpkins", Vector3(4.9, 0.0, 5.0), 0.0],
	["hay-bale", Vector3(15.6, 0.0, 6.5), 0.0],
	# Clear of the dogwood's trunk at (15.4, 9.0).
	["picnic-table", Vector3(13.9, 0.0, 7.6), 90.0],
	# 5. Garden Park.
	["picnic-table", Vector3(-13.2, 0.0, -10.9), 0.0],
	["bench-park", Vector3(-5.0, 0.0, -12.4), 180.0],
	["drinking-fountain", Vector3(-3.8, 0.0, -10.6), 0.0],
	["sign", Vector3(-2.6, 0.0, -11.5), 0.0],
	# 6. The Greenhouse gardens (the gym's front).
	["veg-bed", Vector3(6.0, 0.0, -6.9), 0.0],
	["veg-bed", Vector3(11.4, 0.0, -6.9), 0.0],
	["rose-arch", Vector3(8.7, 0.0, -5.6), 0.0],
	["wheelbarrow-cans", Vector3(12.6, 0.0, -4.7), 0.0],
	["sunflowers", Vector3(4.9, 0.0, -4.8), 0.0],
	["sunflowers", Vector3(6.8, 0.0, -4.8), 0.0],
	["scarecrow", Vector3(3.2, 0.0, -8.0), 0.0],
	# 7. College corner (by the clock tower).
	["bench-park", Vector3(15.0, 0.0, -5.4), 0.0],
	["notice-kiosk", Vector3(14.6, 0.0, -4.2), 0.0],
	["reading-statue", Vector3(15.3, 0.0, -10.8), 0.0],
	# 8. The porch lawns' flower borders, along the houses' fronts and Tree Street.
	["flower-border", Vector3(-9.75, 0.0, 8.75), 0.0],
	["flower-border", Vector3(-11.3, 0.0, 6.6), 90.0],
	["flower-border", Vector3(-9.2, 0.0, -5.1), 0.0],
	["flower-border", Vector3(-11.2, 0.0, -5.1), 0.0],
	["flower-border", Vector3(6.6, 0.0, 8.4), 0.0],
	["flower-border", Vector3(10.6, 0.0, 8.4), 0.0],
	["flower-border", Vector3(6.2, 0.0, -8.8), 0.0],
	["flower-border", Vector3(11.3, 0.0, -8.8), 0.0],
	["flower-border", Vector3(5.6, 0.0, 13.4), 0.0],
	["flower-border", Vector3(7.6, 0.0, 13.4), 0.0],
	["flower-border", Vector3(9.6, 0.0, 13.4), 0.0],
	# The town signpost by the start.
	["sign", Vector3(-2.9, 0.0, 7.8), 0.0],
]
## The box each model blocks, unturned: [size (x, height, z), its middle from the model's foot].
## A lamp blocks at its pole (its head is above the tamer); a sign at its post and the whole board
## (head height, so it must block where the tamer would walk into it sideways).
const PROP_BLOCKS: Dictionary[String, Array] = {
	"fence": [Vector3(2.0, 1.0, 0.2), Vector3(0.0, 0.5, 0.0)],
	"garden-fence": [Vector3(2.0, 1.0, 0.2), Vector3(0.0, 0.5, 0.0)],
	"lamp-post": [Vector3(0.4, 3.0, 0.4), Vector3(0.0, 1.5, 0.0)],
	"flower-bed": [Vector3(2.0, 0.5, 0.9), Vector3(0.0, 0.25, 0.0)],
	"sign": [Vector3(1.14, 1.7, 0.3), Vector3(0.0, 0.85, 0.0)],
	"well": [Vector3(1.7, 1.2, 1.7), Vector3(0.0, 0.6, 0.0)],
	"bench": [Vector3(1.6, 0.9, 0.5), Vector3(0.0, 0.45, 0.0)],
	# Hearthfield's own (scripts/story/blender/build_hearth_props.py). A zero size blocks nothing:
	# the rose arch's posts stand either side of the gym's door path, its roses over the tamer's head.
	"lamp-downtown": [Vector3(0.44, 3.0, 0.44), Vector3(0.0, 1.5, 0.0)],
	"lamp-banner": [Vector3(0.44, 3.0, 0.44), Vector3(0.0, 1.5, 0.0)],
	"bench-park": [Vector3(1.6, 0.9, 0.5), Vector3(0.0, 0.45, 0.0)],
	"platform-bench": [Vector3(1.6, 0.9, 0.5), Vector3(0.0, 0.45, 0.0)],
	"bike-rack": [Vector3(1.7, 0.9, 0.42), Vector3(0.0, 0.45, 0.12)],
	"news-box": [Vector3(0.5, 1.0, 0.46), Vector3(0.0, 0.5, 0.0)],
	"hydrant": [Vector3(0.44, 0.75, 0.38), Vector3(0.0, 0.375, 0.0)],
	"trash-bin": [Vector3(0.54, 1.0, 0.54), Vector3(0.0, 0.5, 0.0)],
	"brick-planter": [Vector3(1.42, 0.6, 1.42), Vector3(0.0, 0.3, 0.0)],
	"planter-wall": [Vector3(2.0, 0.6, 0.58), Vector3(0.0, 0.3, 0.0)],
	"chalkboard": [Vector3(0.58, 0.9, 0.42), Vector3(0.0, 0.45, 0.0)],
	"stall-apples": [Vector3(2.62, 2.0, 1.64), Vector3(0.0, 1.0, 0.0)],
	"stall-flowers": [Vector3(2.62, 2.0, 1.64), Vector3(0.0, 1.0, 0.0)],
	"apple-crates": [Vector3(0.9, 0.7, 0.46), Vector3(0.0, 0.35, 0.0)],
	"pumpkins": [Vector3(1.1, 0.5, 0.9), Vector3(0.0, 0.25, 0.0)],
	"hay-bale": [Vector3(1.12, 0.8, 0.64), Vector3(0.0, 0.4, 0.0)],
	"picnic-table": [Vector3(1.82, 0.8, 1.42), Vector3(0.0, 0.4, 0.0)],
	"luggage-cart": [Vector3(2.12, 0.9, 0.92), Vector3(0.23, 0.45, 0.02)],
	"water-tank": [Vector3(2.0, 3.0, 2.0), Vector3(0.0, 1.5, 0.0)],
	"milk-churns": [Vector3(0.94, 0.7, 0.52), Vector3(0.03, 0.35, 0.0)],
	"crossbuck": [Vector3(0.52, 3.0, 0.26), Vector3(0.0, 1.5, 0.0)],
	"buffer-stop": [Vector3(1.82, 1.0, 1.12), Vector3(0.0, 0.5, -0.11)],
	"handcar": [Vector3(1.02, 1.6, 1.52), Vector3(0.0, 0.8, 0.0)],
	"mile-post": [Vector3(0.26, 1.2, 0.26), Vector3(0.0, 0.6, 0.0)],
	"flower-barrel": [Vector3(0.74, 0.7, 0.74), Vector3(0.0, 0.35, 0.0)],
	"mailbox": [Vector3(0.36, 1.4, 0.5), Vector3(0.0, 0.7, 0.0)],
	"little-library": [Vector3(0.72, 1.6, 0.52), Vector3(0.0, 0.8, 0.0)],
	"tire-swing": [Vector3(0.82, 1.6, 0.24), Vector3(0.0, 0.8, 0.0)],
	"birdbath": [Vector3(0.68, 0.9, 0.68), Vector3(0.0, 0.45, 0.0)],
	"clothes-line": [Vector3(3.1, 1.9, 0.62), Vector3(0.0, 0.95, 0.0)],
	"dog-house": [Vector3(1.02, 1.1, 1.52), Vector3(0.0, 0.55, 0.2)],
	"drinking-fountain": [Vector3(0.52, 1.0, 0.56), Vector3(0.0, 0.5, 0.0)],
	"veg-bed": [Vector3(2.02, 0.6, 0.94), Vector3(0.0, 0.3, 0.0)],
	"rose-arch": [Vector3.ZERO, Vector3.ZERO],
	# Ankle to knee high: the tamer walks through.
	"flower-border": [Vector3.ZERO, Vector3.ZERO],
	"baggage": [Vector3(1.3, 0.9, 0.7), Vector3(-0.05, 0.45, 0.0)],
	"station-sign": [Vector3(2.8, 1.2, 0.5), Vector3(0.0, 0.6, 0.0)],
	"signal-post": [Vector3(0.4, 4.0, 0.4), Vector3(0.0, 2.0, 0.0)],
	"wheelbarrow-cans": [Vector3(1.42, 0.7, 0.98), Vector3(0.04, 0.35, 0.2)],
	"sunflowers": [Vector3(1.8, 1.6, 0.3), Vector3(0.0, 0.8, 0.0)],
	"scarecrow": [Vector3(1.06, 1.6, 0.66), Vector3(0.0, 0.8, 0.0)],
	"notice-kiosk": [Vector3(0.86, 2.0, 0.86), Vector3(0.0, 1.0, 0.0)],
	"reading-statue": [Vector3(0.98, 1.6, 0.98), Vector3(0.0, 0.8, 0.0)],
}


## House `index`'s measures: "size" (footprint x, height, z), "door_x", "front" (the footprint's
## front edge, from its middle), "wall" (where the door stands), "half" (half the doorway's width),
## "hall" (how deep the hall behind the door is), "model" (the scene drawn) and "plain" (true for the
## plain house, which has a chimney). From the building's
## building.json and its outside.glb's Door mesh, or the plain house's.
static func house_shape(index: int) -> Dictionary:
	if _shapes.is_empty():
		for i: int in HOUSES.size():
			_shapes.append(_shape_of(HOUSES[i], HearthTown.outside(str(HOUSES[i][3]))))
	return _shapes[index]


## The measures (as house_shape()) of building `name` (BuildingList) standing anywhere: another
## place's copy of it (PlaceArea). Its own model's, or the plain house's while that is not made.
static func building_shape(name: String, own_model: String = "") -> Dictionary:
	return _shape_of(["house-blue", Vector3.ZERO, 0.0, name], own_model)


## `own_model`: a model drawn in place of the building's shared outside (Hearthfield's own,
## HearthTown.outside()); it keeps the building's contract, so only its door's width is read from it.
static func _shape_of(house: Array, own_model: String = "") -> Dictionary:
	var building: Dictionary = BuildingList.building(str(house[3]))
	var outside: String = building["outside"] if own_model.is_empty() else own_model
	if outside.is_empty() or bool(building["placeholder"]):
		return {"size": HOUSE_SIZE, "door_x": DOOR_OFFSET.x, "front": HOUSE_SIZE.z / 2.0, "wall": DOOR_WALL_Z,
				"half": DOORWAY_HALF, "hall": HALL_DEPTH, "model": TownPieces.path(str(house[0])), "plain": true}
	var footprint: Array = building["footprint"]
	var size := Vector3(float(footprint[0]), float(footprint[1]), float(footprint[2]))
	var width: float = BuildingList.door_width(str(house[3])) if own_model.is_empty() else BuildingList.model_door_width(own_model)
	var wall: float = float(building["door"][1])
	return {"size": size, "door_x": float(building["door"][0]), "front": size.z / 2.0, "wall": wall,
			"half": width / 2.0, "hall": minf(width + 0.05, wall + size.z / 2.0 - 0.3), "model": outside, "plain": false}


## The box house `index` blocks, as an AABB on the ground.
static func house_box(index: int) -> AABB:
	var size: Vector3 = house_shape(index)["size"]
	var middle: Vector3 = HOUSES[index][1]
	return AABB(middle - Vector3(size.x / 2.0, 0.0, size.z / 2.0), size)


## Where house `index`'s door is, from its unturned middle, on the footprint's front edge (the step
## and the path start there).
static func door_offset(index: int) -> Vector3:
	var shape: Dictionary = house_shape(index)
	return Vector3(float(shape["door_x"]), 0.0, float(shape["front"]))


## House `index`'s porch step, from its unturned middle.
static func step_box(index: int) -> AABB:
	return step_box_of(house_shape(index))


## The porch step of a house with measures `shape` (house_shape()), from its unturned middle.
static func step_box_of(shape: Dictionary) -> AABB:
	var door := Vector3(float(shape["door_x"]), 0.0, float(shape["front"]))
	return AABB(Vector3(door.x - STEP_HALF_WIDTH, -0.5, door.z), Vector3(2.0 * STEP_HALF_WIDTH, 2.0, STEP_DEPTH))


## The step and, behind it, the doorway and hall: a tamer anywhere in it keeps the door open.
static func step_and_hall(index: int) -> AABB:
	return step_and_hall_of(house_shape(index))


static func step_and_hall_of(shape: Dictionary) -> AABB:
	var step: AABB = step_box_of(shape)
	var back: float = float(shape["wall"]) - float(shape["hall"])
	return AABB(Vector3(step.position.x, step.position.y, back), Vector3(step.size.x, step.size.y, step.end.z - back))


## The parts of house `index`'s blocking box round the open doorway, as [size, middle] from its
## unturned foot: left and right of the doorway, and behind the hall. Together with doorway_box()
## they fill the whole footprint, as house_box() does.
static func house_parts(index: int) -> Array[Array]:
	return house_parts_of(house_shape(index))


static func house_parts_of(shape: Dictionary) -> Array[Array]:
	var size: Vector3 = shape["size"]
	var half := Vector2(size.x / 2.0, size.z / 2.0)
	var left: float = float(shape["door_x"]) - float(shape["half"])
	var right: float = float(shape["door_x"]) + float(shape["half"])
	var hall_back: float = float(shape["wall"]) - float(shape["hall"])
	var h: float = size.y
	return [
		[Vector3(left + half.x, h, size.z), Vector3((left - half.x) / 2.0, h / 2.0, 0.0)],
		[Vector3(half.x - right, h, size.z), Vector3((right + half.x) / 2.0, h / 2.0, 0.0)],
		[Vector3(right - left, h, hall_back + half.y), Vector3(float(shape["door_x"]), h / 2.0, (hall_back - half.y) / 2.0)],
	]


## House `index`'s doorway pocket, from the hall's back to the footprint's front edge, as [size,
## middle] from its unturned foot: blocked while the door is shut (HouseLife).
static func doorway_box(index: int) -> Array:
	return doorway_box_of(house_shape(index))


static func doorway_box_of(shape: Dictionary) -> Array:
	var hall_back: float = float(shape["wall"]) - float(shape["hall"])
	var front: float = float(shape["front"])
	var h: float = (shape["size"] as Vector3).y
	return [Vector3(2.0 * float(shape["half"]), h, front - hall_back), Vector3(float(shape["door_x"]), h / 2.0, (front + hall_back) / 2.0)]


## Where house `index`'s doorway is in the town (where its door stands, at the door's middle) and
## which way is out of it.
static func door_of(index: int) -> Array[Vector3]:
	var house: Array = HOUSES[index]
	var shape: Dictionary = house_shape(index)
	var turned: float = deg_to_rad(float(house[2]))
	var at: Vector3 = (house[1] as Vector3) + Vector3(float(shape["door_x"]), 0.0, float(shape["wall"])).rotated(Vector3.UP, turned)
	return [at, Vector3.BACK.rotated(Vector3.UP, turned)]


## The short path from each door to the first path across the town south of it: [middle, size (x, z)].
static func door_paths() -> Array[Array]:
	var out: Array[Array] = []
	for i: int in HOUSES.size():
		var house: Array = HOUSES[i]
		var door: Vector3 = (house[1] as Vector3) + door_offset(i).rotated(Vector3.UP, deg_to_rad(float(house[2])))
		var to_z: float = INF
		for path: Array in PATHS:
			var middle: Vector3 = path[0]
			var size: Vector2 = path[1]
			if size.x > size.y and middle.z > door.z and absf(door.x - middle.x) < size.x / 2.0:
				to_z = minf(to_z, middle.z)
		out.append([Vector3(door.x, 0.0, (door.z + to_z) / 2.0), Vector2(1.2, to_z - door.z)])
	return out


## The hedges as [middle, size]: south, west, east and the north one in two halves, with the gate
## in the gap between them.
static func hedges() -> Array[Array]:
	var long: float = HALF * 2.0 + HEDGE_THICKNESS
	var height: float = HEDGE_HEIGHT
	var gap_half: float = GATE_SIZE.x / 2.0 - 0.2
	var side: float = HALF - gap_half
	var side_middle: float = gap_half + side / 2.0 + HEDGE_THICKNESS / 4.0
	var side_length: float = side + HEDGE_THICKNESS / 2.0
	return [
		[Vector3(0.0, height / 2.0, HALF), Vector3(long, height, HEDGE_THICKNESS)],
		[Vector3(-HALF, height / 2.0, 0.0), Vector3(HEDGE_THICKNESS, height, long)],
		[Vector3(HALF, height / 2.0, 0.0), Vector3(HEDGE_THICKNESS, height, long)],
		[Vector3(-side_middle, height / 2.0, -HALF), Vector3(side_length, height, HEDGE_THICKNESS)],
		[Vector3(side_middle, height / 2.0, -HALF), Vector3(side_length, height, HEDGE_THICKNESS)],
	]


## Every prop as [model, middle, turned]: fence rows split into pieces, then the lamps and the rest.
static func prop_spots() -> Array[Array]:
	var out: Array[Array] = []
	for row: Array in FENCES:
		var along: Vector3 = Vector3.RIGHT.rotated(Vector3.UP, deg_to_rad(float(row[2]))) * FENCE_LENGTH
		var model: String = str(row[3]) if row.size() > 3 else "fence"
		for i: int in int(row[1]):
			out.append([model, (row[0] as Vector3) + along * i, float(row[2])])
	for i: int in LAMPS.size():
		out.append([LAMP_BANNER_MODEL if i in LAMP_BANNERS else LAMP_MODEL, LAMPS[i], 0.0])
	out.append_array(PROPS)
	return out


## Models with a blocking box that do not stand in Hearthfield but do in the island's
## other places (scripts/game/place_maps.gd), so they keep their PROP_BLOCKS entries.
const OTHER_PLACE_MODELS: Array[String] = ["bench", "fence", "lamp-post", "well"]


## True when model `model` blocks the tamer at all (a zero-sized PROP_BLOCKS box blocks nothing).
static func prop_blocks(model: String) -> bool:
	return (PROP_BLOCKS[model][0] as Vector3) != Vector3.ZERO


## The box a prop blocks, as an AABB in the town.
static func prop_box(model: String, middle: Vector3, turned: float) -> AABB:
	var block: Array = PROP_BLOCKS[model]
	var size: Vector3 = block[0]
	var centre: Vector3 = middle + (block[1] as Vector3).rotated(Vector3.UP, deg_to_rad(turned))
	if is_equal_approx(fposmod(turned, 180.0), 90.0):
		size = Vector3(size.z, size.y, size.x)
	return AABB(centre - size / 2.0, size)


## All paths as [middle, size (x, z)]: the two long ones and the door paths.
static func all_paths() -> Array[Array]:
	var out: Array[Array] = PATHS.duplicate()
	out.append_array(door_paths())
	return out
