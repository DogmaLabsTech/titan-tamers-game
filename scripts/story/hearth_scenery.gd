class_name HearthScenery
extends Node3D
## Hearthfield's ground pieces that are not props or buildings: the railway along the south edge (a gravel
## bank, ties, two steel rails, planks at the level crossing), the Garden Park creek (a stone-edged channel
## sunk into the lawn, flowing east from a culvert in the west hedge to the splash pool, with stone steps
## down to it, river stones and a gravel bar), the splash pool with its three bobbing jets and two paddling
## ducks, the market's string lights, and past the edges the back lane's shopfronts (west), the old
## neighbourhood's porch houses and a church spire (east) and the blue ridges far off. At night the
## backdrop's windows glow and warm pools of light lie under the lamps.
## Built when Story Mode opens (one mesh per material, a few draw calls); what blocks the tamer (the bank,
## the creek with a gap for the footbridge, the pool) is the scene builder's, from blocks().
## Numbers are here, easy to change. The scene builder adds this node under World as "HearthScenery".

## The railway: its middle line, the steel rails either side, and the heights the caboose (HearthTown) stands on.
const RAIL_Z: float = 16.6
const RAIL_GAUGE: float = 1.0
const BANK_TOP: float = 0.3
const TIE_TOP: float = 0.35
const RAIL_TOP: float = 0.45
## The bank's foot (north and south edges) and its flat top's.
const BANK_FOOT: Vector2 = Vector2(15.6, 17.6)
const BANK_FLAT: Vector2 = Vector2(15.85, 17.35)
const TIE_STEP: float = 0.62
const TIE_SIZE: Vector3 = Vector3(0.24, 0.07, 1.7)
## The main line behind the south hedge, where HearthLife's train passes: its middle, how far it reaches
## either side (past the game camera's view), and how high its stone bank lifts it (over the hedge, or the
## steep camera would hardly see the train; low enough that the train never covers a tamer at the rail bank).
const MAIN_LINE_Z: float = 20.3
const MAIN_LINE_RISE: float = 1.4
const MAIN_LINE_REACH: float = 34.0
const MAIN_TIE_STEP: float = 0.85
## The level crossing's planks, either side of the trail.
const CROSSING_HALF: float = 1.9
## The bank blocks the tamer from here south (the tamer stops at the line, as a child should).
const BANK_BLOCK_FROM: float = 15.7

## The creek: from the culvert in the west hedge east to the splash pool; its water lies WATER below the
## lawn in a channel DEPTH deep and WIDTH wide, edged with limestone blocks.
const CREEK_Z: float = -14.5
const CREEK_FROM: float = -17.5
const CREEK_TO: float = -5.0
const CREEK_WIDTH: float = 1.6
const CREEK_DEPTH: float = 0.4
const CREEK_WATER: float = -0.16
## The footbridge (HearthTown) crosses here: the creek's blocker leaves this gap (x), the bridge carries the tamer.
const BRIDGE_GAP: Vector2 = Vector2(-10.8, -9.2)
## The stone steps down to the water on the creek's south side (x from, to).
const STEPS_X: Vector2 = Vector2(-14.0, -11.6)
## The splash pool: middle (x, z) and radius; the three jets stand round its middle.
const POOL_MIDDLE: Vector2 = Vector2(-5.0, -14.5)
const POOL_RADIUS: float = 1.4
const JETS: int = 3
const DUCKS: int = 2

## The gym's name board on the garden fence west of its gate (the arch's own sign over the door is too small
## to read from the game's camera): its middle (BOARDS).
const GYM_BOARD: Vector3 = Vector3(6.3, 0.78, -2.98)
const BOARD_GREEN: Color = Color("#2f6b4f")
## The name boards big enough to read from the game's camera, each leaning back BOARD_LEAN degrees with its
## words painted on: [words, middle, width, letter height, board colour, letter colour, the stall it stands
## on (a PropRows model; it hides while that stall is see-through)]: the gym's on its fence and the two market
## stalls' over their awnings.
const BOARDS: Array[Array] = [
	["Garden Gym", GYM_BOARD, 2.2, 0.3, BOARD_GREEN, Color("#f2c85b"), ""],
	["Apples", Vector3(4.58, 2.62, 2.3), 1.9, 0.42, Color("#a5342a"), Color("#fff4dc"), "stall-apples"],
	["Flowers", Vector3(13.8, 2.5, 5.62), 1.9, 0.42, Color("#7a3f8f"), Color("#fff4dc"), "stall-flowers"],
]
const BOARD_LEAN: float = 50.0
## How far down a stall's board's posts reach, into the awning (m).
const BOARD_POST: float = 0.62
## The painted words on the signs: [words, the sign prop's spot (x, z), its turn (degrees, as in
## TownLayout.PROPS), where on the prop (from its foot, the prop's front +z), letter height (m), colour,
## how far the face leans back (degrees)]. The props are TownLayout's and WildLayout's; the shop, gym, inn,
## clinic, depot, caboose, plaque, arch, dock and lookout signs are part of HearthTown's models.
const SIGNS: Array[Array] = [
	["Garden Park\nSplash, play, rest", Vector2(-2.6, -11.5), 0.0, Vector3(0.0, 1.4, 0.14), 0.085, Color("#3a2a1c"), 0.0],
	["MILE\n0", Vector2(2.3, 13.5), 0.0, Vector3(0.0, 0.7, 0.125), 0.07, Color("#2f4a2a"), 0.0],
	["MILE\n1", Vector2(1.9, -20.5), 0.0, Vector3(0.0, 0.7, 0.125), 0.07, Color("#2f4a2a"), 0.0],
	["Look both\nways", Vector2(-2.3, 15.3), 0.0, Vector3(0.0, 1.45, 0.09), 0.07, Color("#2b2b2b"), 0.0],
	["Look both\nways", Vector2(2.3, 15.3), 0.0, Vector3(0.0, 1.45, 0.09), 0.07, Color("#2b2b2b"), 0.0],
	["Fresh\ntoday!", Vector2(-5.2, -5.2), 0.0, Vector3(0.0, 0.55, 0.135), 0.075, Color("#f4f1e6"), 11.5],
	["Take a book", Vector2(-3.6, 8.25), 0.0, Vector3(0.0, 1.025, 0.218), 0.035, Color("#f4f1e6"), 0.0],
	["Hearthfield", Vector2(-8.5, 17.25), 0.0, Vector3(0.0, 1.08, 0.036), 0.34, Color("#0c1f17"), 34.4],
	["Fossil Dig\nDig slow. Look close.", Vector2(7.2, -47.6), 0.0, Vector3(0.0, 1.4, 0.14), 0.07, Color("#3a2a1c"), 0.0],
]
## The street sign on the Main Street lamp at (-2.2, -4.5): two green blades, "Main St" across, "Trail"
## along the trail, at this height.
const STREET_SIGN: Vector3 = Vector3(-2.2, 2.35, -4.5)
const STREET_GREEN: Color = Color("#2f6b3a")

## The string lights over the market, as points they hang from (x, height, z), sagging between.
const STRING_LIGHTS: Array[Vector3] = [Vector3(2.4, 3.05, 1.5), Vector3(4.58, 2.6, 2.1), Vector3(8.6, 3.2, 1.55), Vector3(13.0, 3.05, 1.3)]
const BULB_STEP: float = 0.55
const SAG: float = 0.35

## Past the edges: the back lane's downtown blocks behind the west hedge ([middle x, z, width (along z),
## height, depth (x), wall colour, awning colour]: two-storey brick and painted fronts, each with a shop
## window under a striped awning and lit windows upstairs, facing the town), the old neighbourhood's
## wooden porch houses east ([middle x, z, width (x), wall height, depth (z), siding, roof]), the church
## spire (its foot, height) and the far ridges.
const BACK_LANE: Array[Array] = [
	[-24.0, -12.0, 5.0, 4.6, 4.0, Color(0.56, 0.3, 0.24), Color(0.18, 0.42, 0.31)],
	[-24.5, -6.2, 6.0, 5.6, 4.5, Color(0.82, 0.74, 0.58), Color(0.78, 0.2, 0.17)],
	[-23.8, 0.2, 4.5, 4.0, 4.0, Color(0.42, 0.2, 0.17), Color(0.95, 0.78, 0.36)],
	[-24.3, 6.3, 5.5, 5.0, 4.2, Color(0.3, 0.42, 0.36), Color(0.24, 0.36, 0.62)],
	[-24.0, 12.4, 4.8, 4.4, 4.0, Color(0.6, 0.34, 0.26), Color(0.18, 0.42, 0.31)],
]
## The upstairs windows start over the sign band (m) and stop under the cornice (this far below the wall's
## top, its foot); each row takes at least WINDOW_ROW.
const UPSTAIRS_FROM: float = 2.85
const CORNICE_DROP: float = 0.4
const WINDOW_ROW: float = 1.15
const HOMES: Array[Array] = [
	[22.0, -10.0, 3.4, 2.4, 3.0, Color(0.95, 0.9, 0.78), Color(0.3, 0.33, 0.36)],
	[22.4, 3.0, 3.8, 2.6, 3.2, Color(0.62, 0.74, 0.8), Color(0.5, 0.22, 0.18)],
	[21.8, 10.6, 3.2, 2.3, 2.8, Color(0.96, 0.8, 0.45), Color(0.24, 0.3, 0.26)],
]
## A window pane's colour by day (blue sky in the glass); at night the panes glow WINDOW_LIGHT, as bright as
## WINDOW_GLOW when every lamp is lit. WINDOW_LIGHT is a deep amber, as light as the shared
## warm glow (DayCycle.glow_light_of): lit, but never white, so the window's frame shows
## (soften_windows() gives the town's own models it too).
const PANE: Color = Color(0.32, 0.42, 0.52)
const WINDOW_LIGHT: Color = Color(0.9, 0.56, 0.19)
const WINDOW_GLOW: float = DayCycle.NIGHT_GLOW
## Warm light pools on the ground at night under the lights DayCycle's LampPools does not reach (it pools
## the lamp posts and the doors' small lamps): [x, z, across]: the depot canopy's two lamps, the caboose's
## lantern, the clock tower's door, the gym's door and the market's string lights.
const POOLS: Array[Array] = [
	[-11.0, 14.3, 3.6], [-6.0, 14.3, 3.6], [6.0, 15.6, 2.6], [15.2, -5.6, 3.0],
	[8.7, -10.0, 3.4], [5.0, 2.0, 3.2], [9.5, 1.6, 3.2], [13.0, 1.6, 2.8],
]
## Lily pads on Whisper Meadow's lake (WildLayout's pond): [angle (degrees round the pond's middle),
## distance from it (m), radius (m), turned (degrees)]; every LILY_FLOWER_EVERY-th has a pink flower.
## Kept off the dock's side (east) and where the river comes in (west).
const LILY_PADS: Array[Array] = [
	[100.0, 2.6, 0.55, 10.0], [112.0, 3.1, 0.42, 80.0], [125.0, 2.2, 0.5, 200.0], [140.0, 3.3, 0.6, 140.0],
	[62.0, 3.0, 0.45, 300.0], [75.0, 2.1, 0.38, 30.0], [48.0, 3.4, 0.5, 250.0], [88.0, 3.5, 0.4, 120.0],
	[235.0, 2.8, 0.52, 60.0], [250.0, 3.3, 0.44, 170.0], [265.0, 2.4, 0.58, 310.0], [282.0, 3.2, 0.4, 20.0],
	[298.0, 2.7, 0.48, 230.0], [312.0, 3.4, 0.42, 90.0], [222.0, 3.5, 0.36, 280.0],
]
const LILY_FLOWER_EVERY: int = 3
const LILY_GREEN: Color = Color(0.3, 0.55, 0.22)
const LILY_PINK: Color = Color(0.96, 0.6, 0.78)
## The town's still shadows are merged per square this many metres across (_merge_shadows).
const SHADOW_AREA: float = 18.0
## The least share of a prop's triangles its shadow keeps: at the lowest detail a lamp post's loses its globes
## and basket, and a planter's tree its crown. (Half would cost the street 36,000 triangles.)
const PROP_SHADOW_DETAIL: float = 0.2
## The same for a building and a landmark: at the lowest detail the painted Greenhouse and the depot lose their roofs.
const HOUSE_SHADOW_DETAIL: float = 0.1
const POOL_COLOUR: Color = Color(1.0, 0.72, 0.38)
## How strong the pools are when every lamp is lit (their colour is added to the ground's).
const POOL_STRENGTH: float = 0.95
const SPIRE_FOOT: Vector3 = Vector3(25.0, 0.0, -3.0)
const SPIRE_HEIGHT: float = 12.0

const BALLAST: Color = Color(0.6, 0.57, 0.52)
const TIE: Color = Color(0.25, 0.17, 0.11)
const STEEL: Color = Color(0.42, 0.44, 0.47)
const STEEL_TOP: Color = Color(0.72, 0.74, 0.76)
const PLANK: Color = Color(0.48, 0.34, 0.22)
const LIMESTONE: Color = Color(0.8, 0.74, 0.62)
const STONE_BED: Color = Color(0.5, 0.48, 0.42)
const BRICK: Color = Color(0.56, 0.3, 0.24)
const ROOF: Color = Color(0.16, 0.18, 0.2)
const FLAT_ROOF: Color = Color(0.46, 0.43, 0.4)
const WHITE: Color = Color(0.88, 0.86, 0.8)
const VALLEY_MEADOW: Color = Color(0.4, 0.53, 0.17)
const VALLEY_WOODS: Color = Color(0.2, 0.36, 0.13)
const RIDGE: Color = Color(0.3, 0.42, 0.55)

var _jets: Array[MeshInstance3D] = []
## The lit panes' material and the light pools (their strength follows the lamps': night_light()).
var _panes: StandardMaterial3D
var _pools: MultiMeshInstance3D
var _pool_look: StandardMaterial3D
var _lit: float = -1.0
var _props: PropRows
var _see_through: SeeThrough
## What hides with the thing it stands on: [node, the building or the props, the prop's model] (follow_fade).
var _followers: Array[Array] = []
var _ducks: MultiMeshInstance3D
var _time: float = 0.0


func _ready() -> void:
	var solid := SurfaceTool.new()
	solid.begin(Mesh.PRIMITIVE_TRIANGLES)
	_railway(solid)
	_creek_banks(solid)
	_street_sign(solid)
	HearthLife.add_strings(solid)
	solid.generate_normals()
	var shown := MeshInstance3D.new()
	shown.name = "Solid"
	shown.mesh = solid.commit()
	shown.material_override = PropRows.toon_material()
	# Everything in it lies low (the rail bank, ties and rails, the creek's edging, the sign boards): its
	# shadow is a thin line nobody sees from the game's camera, and drawing it costs about 10k triangles
	# in each shadow split.
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(shown)
	# Past the edges, west and east: meshes of their own, so a view of the town's middle skips them.
	for side: String in ["West", "East"]:
		var far := SurfaceTool.new()
		far.begin(Mesh.PRIMITIVE_TRIANGLES)
		_backdrop(far, side == "West")
		far.generate_normals()
		var backdrop := MeshInstance3D.new()
		backdrop.name = "Backdrop" + side
		backdrop.mesh = far.commit()
		backdrop.material_override = PropRows.toon_material()
		# Its shadows fall on the ground past the edges, out of the game's views; at dusk the long light
		# would draw it into the shadow map anyway.
		backdrop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(backdrop)
	add_child(_main_line())
	add_child(_lit_panes())
	add_child(_light_pools())
	_add_valley()
	add_child(_far_ridges())
	add_child(_creek_water())
	_add_pool_life()
	add_child(_lily_pads())
	_add_string_lights.call_deferred()
	add_child(_signs())
	_add_boards()
	# HouseLife, LandmarkLife and the bushes come before this node under World, so their shadow copies are
	# made: merge them now, before DayCycle looks for lamps (its deferred _gather_pools), so no copy is
	# taken for a lamp of its own.
	_merge_shadows()
	for lit: String in ["Houses", "Landmarks", "Gate"]:
		var models: Node = get_parent().get_node_or_null(lit)
		if models != null:
			soften_windows(models)
	# The wild area's ground and the tufts build themselves after this node.
	HearthGround.dress.call_deferred(get_parent())


## Makes the lit windows of the models under `root` glow WINDOW_LIGHT, a deeper amber than the
## shared glow's, whatever strength DayCycle gives them. Small lamps (LampPools') keep their own bright glow.
static func soften_windows(root: Node) -> void:
	var windows: Array[BaseMaterial3D] = []
	for node: Node in root.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		if not LampPools.lamps_of(mesh).is_empty():
			continue
		windows.append_array(DayCycle.glow_materials_of(mesh))
	for material: BaseMaterial3D in windows:
		material.emission = WINDOW_LIGHT


## What blocks the tamer, as [middle, size] boxes on the ground: the rail bank and the creek either side
## of the footbridge's gap. The pool blocks as a circle (pool_block()).
static func blocks() -> Array[Array]:
	var half: float = TownLayout.HALF - TownLayout.HEDGE_THICKNESS / 2.0
	var out: Array[Array] = []
	var bank_depth: float = half - BANK_BLOCK_FROM
	out.append([Vector3(0.0, 0.6, BANK_BLOCK_FROM + bank_depth / 2.0), Vector3(2.0 * half, 1.2, bank_depth)])
	var block_w: float = CREEK_WIDTH - 0.3
	for span: Vector2 in [Vector2(-half, BRIDGE_GAP.x), Vector2(BRIDGE_GAP.y, POOL_MIDDLE.x)]:
		out.append([Vector3((span.x + span.y) / 2.0, 0.6, CREEK_Z), Vector3(span.y - span.x, 1.2, block_w)])
	return out


## The pool's blocking circle: middle and radius.
static func pool_block() -> Array:
	return [Vector3(POOL_MIDDLE.x, 0.6, POOL_MIDDLE.y), POOL_RADIUS - 0.15]


## The ground the creek and pool take from the lawn (the grass shader leaves holes there to show the
## channel; the grass tufts keep off): [creek rect (x, z, half x, half z), pool (x, z, radius, 0)].
static func ground_holes() -> Array[Vector4]:
	var half_len: float = (CREEK_TO - CREEK_FROM) / 2.0
	return [Vector4(CREEK_FROM + half_len - 0.5, CREEK_Z, half_len + 0.5, CREEK_WIDTH / 2.0),
		Vector4(POOL_MIDDLE.x, POOL_MIDDLE.y, POOL_RADIUS, 0.0)]


## Ground the grass tufts keep off (GroundCover): the rail bank, the creek and the pool.
static func ground_rects() -> Array[Rect2]:
	var out: Array[Rect2] = []
	for box: Array in blocks():
		var middle: Vector3 = box[0]
		var size: Vector3 = box[1]
		out.append(Rect2(Vector2(middle.x - size.x / 2.0, middle.z - size.z / 2.0), Vector2(size.x, size.z)).grow(0.4))
	out.append(Rect2(POOL_MIDDLE - Vector2.ONE * POOL_RADIUS, Vector2.ONE * POOL_RADIUS * 2.0).grow(0.3))
	out.append(Rect2(Vector2(BRIDGE_GAP.x, CREEK_Z - CREEK_WIDTH / 2.0), Vector2(BRIDGE_GAP.y - BRIDGE_GAP.x, CREEK_WIDTH)).grow(0.4))
	# The main line behind the hedge.
	out.append(Rect2(Vector2(-MAIN_LINE_REACH, MAIN_LINE_Z - 1.5), Vector2(2.0 * MAIN_LINE_REACH, 3.0)))
	return out


## A box `size` round `middle` (its length, x, tipped up `pitch` radians, then turned `turn` radians
## about y) into `tool`, coloured `colour`.
static func box(tool: SurfaceTool, size: Vector3, middle: Vector3, colour: Color, turn: float = 0.0, pitch: float = 0.0) -> void:
	var h: Vector3 = size / 2.0
	var corners: Array[Vector3] = []
	for k: int in 8:
		var c := Vector3(h.x * (1 if k & 1 else -1), h.y * (1 if k & 2 else -1), h.z * (1 if k & 4 else -1))
		# Tipped up along its length (`pitch`, radians), then turned about y.
		corners.append(middle + c.rotated(Vector3.BACK, pitch).rotated(Vector3.UP, turn))
	var faces: Array[PackedInt32Array] = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
	# Lighter on top, darker low down, as the props are painted.
	for f: PackedInt32Array in faces:
		var quad: Array[Vector3] = [corners[f[0]], corners[f[1]], corners[f[2]], corners[f[3]]]
		for tri: Array in [[0, 1, 2], [0, 2, 3]]:
			for i: int in tri:
				var p: Vector3 = quad[i]
				var lift: float = 0.92 + 0.12 * clampf((p.y - middle.y + h.y) / maxf(size.y, 0.01), 0.0, 1.0)
				tool.set_color(Color(colour.r * lift, colour.g * lift, colour.b * lift, colour.a).srgb_to_linear())
				tool.add_vertex(p)


## A four-sided shape (its corners in order round it), one colour, facing up (Godot draws a triangle's
## clockwise side, tri()).
static func quad(tool: SurfaceTool, points: Array[Vector3], colour: Color) -> void:
	tri(tool, points[0], points[1], points[2], colour, Vector3.UP)
	tri(tool, points[0], points[2], points[3], colour, Vector3.UP)


## A triangle turned to face `facing` (its drawn side is the one whose corners run clockwise).
static func tri(tool: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, colour: Color, facing: Vector3) -> void:
	var points: Array[Vector3] = [a, b, c]
	if (b - a).cross(c - a).dot(facing) > 0.0:
		points = [a, c, b]
	for p: Vector3 in points:
		tool.set_color(colour.srgb_to_linear())
		tool.add_vertex(p)


func _railway(tool: SurfaceTool) -> void:
	var x0: float = -TownLayout.HALF
	var x1: float = TownLayout.HALF
	# The gravel bank: a flat top with sloping sides.
	quad(tool, [Vector3(x0, BANK_TOP, BANK_FLAT.x), Vector3(x0, BANK_TOP, BANK_FLAT.y), Vector3(x1, BANK_TOP, BANK_FLAT.y), Vector3(x1, BANK_TOP, BANK_FLAT.x)], BALLAST)
	quad(tool, [Vector3(x0, 0.0, BANK_FOOT.x), Vector3(x0, BANK_TOP, BANK_FLAT.x), Vector3(x1, BANK_TOP, BANK_FLAT.x), Vector3(x1, 0.0, BANK_FOOT.x)], BALLAST * 0.85)
	quad(tool, [Vector3(x0, BANK_TOP, BANK_FLAT.y), Vector3(x0, 0.0, BANK_FOOT.y), Vector3(x1, 0.0, BANK_FOOT.y), Vector3(x1, BANK_TOP, BANK_FLAT.y)], BALLAST * 0.8)
	# Loose ballast stones on the bank (a little lighter and darker), every so often.
	var rng := RandomNumberGenerator.new()
	rng.seed = 1217
	for i: int in 70:
		var x: float = rng.randf_range(x0, x1)
		if absf(x) < CROSSING_HALF:
			continue
		var z: float = rng.randf_range(BANK_FLAT.x, BANK_FLAT.y)
		box(tool, Vector3(0.12, 0.05, 0.1), Vector3(x, BANK_TOP + 0.02, z), BALLAST * rng.randf_range(0.75, 1.2), rng.randf() * TAU)
	# The ties, then the planks between the rails at the crossing.
	var x: float = x0 + 0.4
	while x < x1 - 0.3:
		box(tool, TIE_SIZE, Vector3(x, TIE_TOP - TIE_SIZE.y / 2.0, RAIL_Z), TIE * rng.randf_range(0.85, 1.15))
		x += TIE_STEP
	for z: float in [RAIL_Z - RAIL_GAUGE / 2.0 + 0.24, RAIL_Z, RAIL_Z + RAIL_GAUGE / 2.0 - 0.24, RAIL_Z - 0.75, RAIL_Z + 0.75]:
		box(tool, Vector3(2.0 * CROSSING_HALF, 0.06, 0.28), Vector3(0.0, RAIL_TOP - 0.03, z), PLANK * rng.randf_range(0.9, 1.1))
	# The ramps up to the crossing from the trail (looks only: the bank stops the tamer).
	quad(tool, [Vector3(-CROSSING_HALF, 0.0, BANK_FOOT.x - 0.4), Vector3(-CROSSING_HALF, RAIL_TOP - 0.06, RAIL_Z - 0.9), Vector3(CROSSING_HALF, RAIL_TOP - 0.06, RAIL_Z - 0.9), Vector3(CROSSING_HALF, 0.0, BANK_FOOT.x - 0.4)], PLANK * 0.8)
	# The two steel rails: web and a lighter worn top.
	for side: float in [-1.0, 1.0]:
		var z: float = RAIL_Z + side * RAIL_GAUGE / 2.0
		box(tool, Vector3(x1 - x0, RAIL_TOP - TIE_TOP - 0.02, 0.06), Vector3(0.0, (RAIL_TOP + TIE_TOP - 0.02) / 2.0, z), STEEL)
		box(tool, Vector3(x1 - x0, 0.025, 0.09), Vector3(0.0, RAIL_TOP - 0.0125, z), STEEL_TOP)


## The main line behind the south hedge: a stone bank with a gravel bed, ties and two rails, in a mesh of its own (seen
## only from the south of town).
func _main_line() -> MeshInstance3D:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var x: float = MAIN_LINE_REACH
	var z: float = MAIN_LINE_Z
	var up := Vector3(0.0, MAIN_LINE_RISE, 0.0)
	var top: float = MAIN_LINE_RISE + TIE_TOP - 0.05
	# The bank's limestone walls in blocks of two shades, and a coping along their tops.
	var block: float = 2.0
	for side: float in [-1.0, 1.0]:
		for k: int in roundi(2.0 * x / block):
			for row: int in 2:
				var tone: float = 0.82 + 0.14 * fposmod(sin(k * 7.3 + row * 3.1 + side) * 11.7, 1.0)
				var from: float = -x + block * k
				var y0: float = MAIN_LINE_RISE * 0.5 * row
				tri(tool, Vector3(from, y0, z + side * 1.3), Vector3(from + block, y0, z + side * 1.3), Vector3(from + block, y0 + MAIN_LINE_RISE * 0.5, z + side * 1.3), LIMESTONE * tone, Vector3(0.0, 0.0, side))
				tri(tool, Vector3(from, y0, z + side * 1.3), Vector3(from + block, y0 + MAIN_LINE_RISE * 0.5, z + side * 1.3), Vector3(from, y0 + MAIN_LINE_RISE * 0.5, z + side * 1.3), LIMESTONE * tone, Vector3(0.0, 0.0, side))
		box(tool, Vector3(2.0 * x, 0.14, 0.24), Vector3(0.0, MAIN_LINE_RISE + 0.03, z + side * 1.28), LIMESTONE)
	quad(tool, [Vector3(-x, top, z - 0.95), Vector3(-x, top, z + 0.95), Vector3(x, top, z + 0.95), Vector3(x, top, z - 0.95)], BALLAST)
	for side: float in [-1.0, 1.0]:
		quad(tool, [Vector3(-x, MAIN_LINE_RISE, z + side * 1.3), Vector3(-x, top, z + side * 0.95), Vector3(x, top, z + side * 0.95), Vector3(x, MAIN_LINE_RISE, z + side * 1.3)], BALLAST * 0.82)
		box(tool, Vector3(2.0 * x, RAIL_TOP - TIE_TOP + 0.05, 0.08), up + Vector3(0.0, (RAIL_TOP + TIE_TOP - 0.05) / 2.0, z + side * RAIL_GAUGE / 2.0), STEEL_TOP)
	var at: float = -x + 0.3
	while at < x:
		quad(tool, [up + Vector3(at, TIE_TOP, z - 0.85), up + Vector3(at, TIE_TOP, z + 0.85), up + Vector3(at + TIE_SIZE.x, TIE_TOP, z + 0.85), up + Vector3(at + TIE_SIZE.x, TIE_TOP, z - 0.85)], TIE)
		at += MAIN_TIE_STEP
	tool.generate_normals()
	var shown := MeshInstance3D.new()
	shown.name = "MainLine"
	shown.mesh = tool.commit()
	shown.material_override = PropRows.toon_material()
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return shown


## The valley past the ground's edges: green land rolling up into low wooded hills, so from high up the town
## lies in a valley and not on a flat card. One mesh per side ("Valley<side>"), none of it in the game's own
## views (they are skipped there).
func _add_valley() -> void:
	var east: float = WildLayout.GROUND_HALF_WIDTH - 1.0
	var south: float = TownLayout.GROUND_SIZE / 2.0 - 0.5
	var north: float = WildLayout.GROUND_NORTH + 1.0
	var sides: Dictionary[String, Rect2] = {
		"West": Rect2(-190.0, -200.0, 190.0 - east, 360.0), "East": Rect2(east, -200.0, 190.0 - east, 360.0),
		"North": Rect2(-east, -200.0, 2.0 * east, 200.0 + north), "South": Rect2(-east, south, 2.0 * east, 160.0 - south),
	}
	for side: String in sides:
		var tool := SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		var rect: Rect2 = sides[side]
		var cells := Vector2i(maxi(2, roundi(rect.size.x / 12.0)), maxi(2, roundi(rect.size.y / 12.0)))
		for i: int in cells.x:
			for k: int in cells.y:
				var p: Array[Vector3] = []
				for c: Vector2i in [Vector2i(i, k), Vector2i(i, k + 1), Vector2i(i + 1, k + 1), Vector2i(i + 1, k)]:
					var at: Vector2 = rect.position + rect.size * Vector2(float(c.x) / cells.x, float(c.y) / cells.y)
					p.append(Vector3(at.x, valley_height(at), at.y))
				# Meadow low down, woods on the slopes.
				var up: float = clampf((p[0].y + p[2].y) / 12.0, 0.0, 1.0)
				var tone: float = 0.92 + 0.16 * fposmod(sin(i * 12.9 + k * 78.2) * 43.7, 1.0)
				var colour: Color = VALLEY_MEADOW.lerp(VALLEY_WOODS, up) * tone
				tri(tool, p[0], p[1], p[2], colour, Vector3.UP)
				tri(tool, p[0], p[2], p[3], colour * 0.96, Vector3.UP)
		tool.generate_normals()
		var shown := MeshInstance3D.new()
		shown.name = "Valley" + side
		shown.mesh = tool.commit()
		shown.material_override = PropRows.toon_material()
		shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(shown)


## How high the valley's land lies at `at`: just under the ground's edge, then rising in uneven hills.
static func valley_height(at: Vector2) -> float:
	var out: float = maxf(absf(at.x) - WildLayout.GROUND_HALF_WIDTH, maxf(at.y - TownLayout.GROUND_SIZE / 2.0, WildLayout.GROUND_NORTH - at.y))
	var rise: float = smoothstep(2.0, 70.0, out)
	var hills: float = 0.55 + 0.25 * sin(at.x * 0.07 + 1.3) * cos(at.y * 0.05) + 0.2 * sin(at.y * 0.11 + at.x * 0.03)
	return -0.25 + 15.0 * rise * hills


func _creek_banks(tool: SurfaceTool) -> void:
	var half_w: float = CREEK_WIDTH / 2.0
	var floor_y: float = -CREEK_DEPTH
	var rng := RandomNumberGenerator.new()
	rng.seed = 1514
	# The channel's bed (dark river stones) under the water, into the pool.
	quad(tool, [Vector3(CREEK_FROM - 0.6, floor_y, CREEK_Z - half_w), Vector3(CREEK_FROM - 0.6, floor_y, CREEK_Z + half_w),
		Vector3(CREEK_TO, floor_y, CREEK_Z + half_w), Vector3(CREEK_TO, floor_y, CREEK_Z - half_w)], STONE_BED)
	# River stones on the bed and a pale gravel bar.
	for i: int in 46:
		var at := Vector3(rng.randf_range(CREEK_FROM, CREEK_TO - 0.6), floor_y + 0.06, CREEK_Z + rng.randf_range(-half_w + 0.15, half_w - 0.15))
		box(tool, Vector3(rng.randf_range(0.12, 0.3), 0.12, rng.randf_range(0.1, 0.24)), at, STONE_BED * rng.randf_range(0.8, 1.5), rng.randf() * TAU)
	box(tool, Vector3(1.6, 0.2, 0.5), Vector3(-7.4, floor_y + 0.1, CREEK_Z + 0.35), Color(0.72, 0.64, 0.5))
	# The limestone block walls, north and south, with their blocks' coping on the lawn; the steps on
	# the south side.
	for side: float in [-1.0, 1.0]:
		var x: float = CREEK_FROM - 0.6
		while x < CREEK_TO:
			var length: float = minf(rng.randf_range(0.5, 0.8), CREEK_TO - x)
			var z: float = CREEK_Z + side * (half_w + 0.12)
			var steps: bool = side > 0.0 and x >= STEPS_X.x and x + length <= STEPS_X.y
			if not steps:
				box(tool, Vector3(length - 0.03, CREEK_DEPTH + 0.06, 0.26), Vector3(x + length / 2.0, -CREEK_DEPTH / 2.0 + 0.03, z), LIMESTONE * rng.randf_range(0.86, 1.08))
			x += length
	# Three steps down to the water, from the lawn's edge.
	for k: int in 3:
		var depth: float = 0.32
		var top: float = -0.1 - 0.12 * k
		box(tool, Vector3(STEPS_X.y - STEPS_X.x, 0.12 + 0.12 * k, depth), Vector3((STEPS_X.x + STEPS_X.y) / 2.0, top - (0.06 + 0.06 * k) + 0.06, CREEK_Z + half_w + 0.28 - depth * (k + 0.5) + 0.16), LIMESTONE * (1.0 - 0.04 * k))
	# The culvert's stone face in the west hedge: a limestone block with a dark arch.
	box(tool, Vector3(0.5, 1.0, 2.6), Vector3(CREEK_FROM - 0.4, 0.3, CREEK_Z), LIMESTONE * 0.92)
	box(tool, Vector3(0.1, 0.5, 1.2), Vector3(CREEK_FROM - 0.1, -0.05, CREEK_Z), Color(0.08, 0.08, 0.1))
	box(tool, Vector3(0.56, 0.12, 2.8), Vector3(CREEK_FROM - 0.4, 0.86, CREEK_Z), LIMESTONE)
	# The pool's round stone rim (16 blocks) and bed.
	var sides: int = 16
	for k: int in sides:
		var a: float = TAU * k / sides
		var at := Vector3(POOL_MIDDLE.x + cos(a) * (POOL_RADIUS + 0.12), -0.12, POOL_MIDDLE.y + sin(a) * (POOL_RADIUS + 0.12))
		# Leave the creek's mouth open on the west.
		if cos(a) < -0.9:
			continue
		box(tool, Vector3(0.3, 0.36, 2.0 * PI * POOL_RADIUS / sides + 0.06), at, LIMESTONE * (0.95 + 0.06 * sin(k * 3.1)), -a)
	for k: int in sides:
		var a0: float = TAU * k / sides
		var a1: float = TAU * (k + 1) / sides
		var c := Vector3(POOL_MIDDLE.x, floor_y + 0.05, POOL_MIDDLE.y)
		tri(tool, c, c + Vector3(cos(a1), 0.0, sin(a1)) * POOL_RADIUS, c + Vector3(cos(a0), 0.0, sin(a0)) * POOL_RADIUS, Color(0.36, 0.62, 0.7), Vector3.UP)


## A back-lane block's upstairs window rows, for a block `height` m tall: [middle height, pane height] each,
## between the shop's sign band (UPSTAIRS_FROM) and the cornice, sills and heads included (WINDOW_ROW apart);
## none for a block too low to have an upstairs (under about 3.9 m).
static func upstairs_windows(height: float) -> Array[Vector2]:
	var rows: Array[Vector2] = []
	var room: float = height - CORNICE_DROP - UPSTAIRS_FROM
	# Too low a block has no upstairs (its sign band reaches its cornice).
	if room < 0.6:
		return rows
	var count: int = maxi(1, floori(room / WINDOW_ROW))
	var step: float = room / count
	var pane: float = minf(0.85, step - 0.3)
	for row: int in count:
		rows.append(Vector2(UPSTAIRS_FROM + step * (row + 0.5), pane))
	return rows


## What stands past the edges: the back lane (west) or the old neighbourhood and the church (east).
func _backdrop(tool: SurfaceTool, west: bool) -> void:
	if west:
		_back_lane(tool)
	else:
		_neighbourhood(tool)


## The back lane's downtown blocks: walls, a limestone cornice and a dark parapet round a flat roof
## with a vent and a skylight; on the town side (+x) a shopfront (a striped awning over the shop window,
## a door, a sign band) and sills under the upstairs windows (the panes themselves are _lit_panes').
func _back_lane(tool: SurfaceTool) -> void:
	for b: Array in BACK_LANE:
		var at := Vector3(float(b[0]), 0.0, float(b[1]))
		var size := Vector3(float(b[4]), float(b[3]), float(b[2]))
		var wall: Color = b[5]
		var front: float = at.x + size.x / 2.0
		box(tool, size, at + Vector3(0.0, size.y / 2.0, 0.0), wall)
		box(tool, Vector3(size.x + 0.3, 0.22, size.z + 0.3), at + Vector3(0.0, size.y - 0.25, 0.0), LIMESTONE)
		box(tool, Vector3(size.x + 0.2, 0.3, size.z + 0.2), at + Vector3(0.0, size.y + 0.15, 0.0), ROOF)
		# The flat roof inside the parapet, with a vent box and a skylight on it.
		box(tool, Vector3(size.x - 0.3, 0.06, size.z - 0.3), at + Vector3(0.0, size.y + 0.32, 0.0), FLAT_ROOF)
		box(tool, Vector3(0.8, 0.5, 0.9), at + Vector3(-size.x * 0.15, size.y + 0.6, size.z * 0.2), STEEL)
		box(tool, Vector3(1.0, 0.25, 0.7), at + Vector3(size.x * 0.1, size.y + 0.45, -size.z * 0.22), PANE)
		# The shopfront: a dark sign band, the awning in two-colour stripes sloping out, the door.
		box(tool, Vector3(0.08, 0.4, size.z * 0.86), Vector3(front + 0.04, 2.55, at.z), Color(0.16, 0.2, 0.2))
		var stripes: int = 6
		var awning: Color = b[6]
		for k: int in stripes:
			var w: float = size.z * 0.8 / stripes
			var z: float = at.z - size.z * 0.4 + w * (k + 0.5)
			box(tool, Vector3(0.9, 0.05, w), Vector3(front + 0.42, 2.2, z), awning if k % 2 == 0 else WHITE, 0.0, -0.35)
		box(tool, Vector3(0.06, 1.9, 0.8), Vector3(front + 0.03, 0.95, at.z + size.z * 0.3), Color(0.2, 0.14, 0.1))
		box(tool, Vector3(0.1, 0.12, size.z * 0.5), Vector3(front + 0.05, 0.3, at.z - size.z * 0.08), LIMESTONE)
		var n: int = int(size.z / 1.2)
		for row: Vector2 in upstairs_windows(size.y):
			for k: int in n:
				var z: float = at.z - size.z / 2.0 + 0.6 + 1.2 * k
				box(tool, Vector3(0.14, 0.08, 0.66), Vector3(front + 0.06, row.x - row.y / 2.0 - 0.05, z), LIMESTONE)
				box(tool, Vector3(0.12, 0.08, 0.66), Vector3(front + 0.05, row.x + row.y / 2.0 + 0.05, z), LIMESTONE * 0.9)


## The old neighbourhood east of the hedge: wooden houses with a pitched roof, a deep front porch facing
## the town (-x) on posts, and a brick chimney; and the church with its spire.
func _neighbourhood(tool: SurfaceTool) -> void:
	for h: Array in HOMES:
		var at := Vector3(float(h[0]), 0.0, float(h[1]))
		var size := Vector3(float(h[2]), float(h[3]), float(h[4]))
		var roof: Color = h[6]
		box(tool, size, at + Vector3(0.0, size.y / 2.0, 0.0), h[5])
		var half: float = size.x / 2.0 + 0.25
		var rise: float = 0.5
		for side: float in [-1.0, 1.0]:
			var slab: float = sqrt(half * half + rise * rise * 4.0)
			box(tool, Vector3(slab, 0.1, size.z + 0.4), at + Vector3(side * half / 2.0, size.y + rise, 0.0), roof, 0.0, -side * atan2(rise * 2.0, half))
		box(tool, Vector3(0.1, rise * 2.0, size.z * 0.9), at + Vector3(0.0, size.y + rise * 0.9, 0.0), h[5])
		box(tool, Vector3(1.2, 0.12, size.z * 0.8), at + Vector3(-size.x / 2.0 - 0.6, 0.12, 0.0), PLANK)
		box(tool, Vector3(1.3, 0.08, size.z * 0.86), at + Vector3(-size.x / 2.0 - 0.6, size.y * 0.8, 0.0), roof)
		for z: float in [-0.4, 0.4]:
			box(tool, Vector3(0.1, size.y * 0.8, 0.1), at + Vector3(-size.x / 2.0 - 1.1, size.y * 0.4, size.z * z), WHITE)
		box(tool, Vector3(0.06, 1.5, 0.7), at + Vector3(-size.x / 2.0 - 0.03, 0.85, 0.0), Color(0.3, 0.2, 0.14))
		box(tool, Vector3(0.45, 1.4, 0.45), at + Vector3(size.x * 0.25, size.y + 1.0, size.z * 0.3), BRICK)
	# The church: a white tower and its spire.
	box(tool, Vector3(2.4, 7.0, 2.4), SPIRE_FOOT + Vector3(0.0, 3.5, 0.0), WHITE)
	box(tool, Vector3(2.7, 0.3, 2.7), SPIRE_FOOT + Vector3(0.0, 7.1, 0.0), WHITE * 0.9)
	var tip: Vector3 = SPIRE_FOOT + Vector3(0.0, SPIRE_HEIGHT, 0.0)
	var base_y: float = 7.25
	var r: float = 1.2
	var ring: Array[Vector3] = []
	for k: int in 4:
		var a: float = TAU * k / 4.0 + PI / 4.0
		ring.append(SPIRE_FOOT + Vector3(cos(a) * r * 1.414 * 0.7, base_y, sin(a) * r * 1.414 * 0.7))
	for k: int in 4:
		var out: Vector3 = (ring[k] + ring[(k + 1) % 4]) / 2.0 - SPIRE_FOOT
		tri(tool, ring[k], tip, ring[(k + 1) % 4], Color(0.3, 0.36, 0.42), Vector3(out.x, 0.0, out.z))
	box(tool, Vector3(0.06, 0.8, 0.06), tip + Vector3(0.0, 0.4, 0.0), Color(0.85, 0.7, 0.3))
	box(tool, Vector3(0.4, 0.06, 0.06), tip + Vector3(0.0, 0.6, 0.0), Color(0.85, 0.7, 0.3))


## The backdrop's window panes, in one mesh of their own: blue glass by day, glowing warm at night
## (set_night_light): the back lane's shop windows and upstairs windows, the porch houses' windows either side
## of their doors, and the church tower's two windows.
func _lit_panes() -> MeshInstance3D:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for b: Array in BACK_LANE:
		var at := Vector3(float(b[0]), 0.0, float(b[1]))
		var size := Vector3(float(b[4]), float(b[3]), float(b[2]))
		var front: float = at.x + size.x / 2.0
		box(tool, Vector3(0.06, 1.3, size.z * 0.46), Vector3(front + 0.03, 1.05, at.z - size.z * 0.08), PANE)
		var n: int = int(size.z / 1.2)
		for row: Vector2 in upstairs_windows(size.y):
			for k: int in n:
				var z: float = at.z - size.z / 2.0 + 0.6 + 1.2 * k
				box(tool, Vector3(0.06, row.y, 0.55), Vector3(front + 0.03, row.x, z), PANE)
	for h: Array in HOMES:
		var at := Vector3(float(h[0]), 0.0, float(h[1]))
		var size := Vector3(float(h[2]), float(h[3]), float(h[4]))
		for z: float in [-0.3, 0.3]:
			box(tool, Vector3(0.06, 0.8, 0.6), at + Vector3(-size.x / 2.0 - 0.03, 1.2, size.z * z), PANE)
	box(tool, Vector3(0.06, 0.9, 0.6), SPIRE_FOOT + Vector3(-1.23, 5.5, 0.0), PANE)
	box(tool, Vector3(0.06, 1.2, 0.6), SPIRE_FOOT + Vector3(-1.23, 2.4, 0.0), PANE)
	tool.generate_normals()
	var shown := MeshInstance3D.new()
	shown.name = "LitPanes"
	shown.mesh = tool.commit()
	_panes = StandardMaterial3D.new()
	_panes.vertex_color_use_as_albedo = true
	_panes.roughness = 0.3
	_panes.emission_enabled = true
	_panes.emission = WINDOW_LIGHT
	_panes.emission_energy_multiplier = 0.0
	shown.material_override = _panes
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return shown


## The warm light pools on the ground under the other lights (POOLS): soft round spots added
## to the ground's colour, one MultiMesh, no shadow; hidden by day (set_night_light).
func _light_pools() -> MultiMeshInstance3D:
	var spots: Array[Vector3] = []
	for pool: Array in POOLS:
		spots.append(Vector3(float(pool[0]), float(pool[2]), float(pool[1])))
	var disc := PlaneMesh.new()
	disc.size = Vector2.ONE
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = disc
	multi.instance_count = spots.size()
	for i: int in spots.size():
		var across: float = spots[i].y
		# Just over the ground (and over the platform's planks where the depot's lamps stand).
		var y: float = HearthTown.PLATFORM_TOP + 0.02 if spots[i].z > 13.15 and spots[i].z < 15.65 and spots[i].x < -4.0 else 0.04
		multi.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(across, 1.0, across)), Vector3(spots[i].x, y, spots[i].z)))
	_pools = MultiMeshInstance3D.new()
	_pools.name = "LightPools"
	_pools.multimesh = multi
	_pools.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var spot := GradientTexture2D.new()
	spot.fill = GradientTexture2D.FILL_RADIAL
	spot.fill_from = Vector2(0.5, 0.5)
	spot.fill_to = Vector2(1.0, 0.5)
	var fade := Gradient.new()
	fade.set_color(0, Color(1.0, 1.0, 1.0, 1.0))
	fade.set_color(1, Color(1.0, 1.0, 1.0, 0.0))
	fade.add_point(0.45, Color(1.0, 1.0, 1.0, 0.55))
	spot.gradient = fade
	_pool_look = StandardMaterial3D.new()
	_pool_look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_pool_look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_pool_look.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_pool_look.albedo_texture = spot
	_pool_look.albedo_color = Color(POOL_COLOUR, 0.0)
	_pool_look.disable_fog = true
	_pools.material_override = _pool_look
	_pools.visible = false
	return _pools


## Where each lily pad lies (LILY_PADS): on the lake's face, turned and sized (the pad mesh is 1 m across, so
## it is scaled by twice the radius).
static func lily_spots() -> Array[Transform3D]:
	var spots: Array[Transform3D] = []
	for p: Array in LILY_PADS:
		var a: float = deg_to_rad(float(p[0]))
		var at := WildLayout.POND_MIDDLE + Vector3(cos(a), 0.0, -sin(a)) * float(p[1])
		at.y = WildLayout.WATER_LEVEL + 0.015
		var across: float = float(p[2]) * 2.0
		spots.append(Transform3D(Basis(Vector3.UP, deg_to_rad(float(p[3]))).scaled(Vector3(across, 1.0, across)), at))
	return spots


## The lake's lily pads (lily_spots()): a round pad with a notch, flat on the water, and on every third a
## pink flower; one MultiMesh each (pads, flowers), in the props' toon shading, casting no shadow.
func _lily_pads() -> Node3D:
	var holder := Node3D.new()
	holder.name = "LilyPads"
	var pad := SurfaceTool.new()
	pad.begin(Mesh.PRIMITIVE_TRIANGLES)
	var sides: int = 12
	for k: int in sides - 1:
		var a0: float = TAU * (k + 0.5) / sides
		var a1: float = TAU * (k + 1.5) / sides
		var shade: Color = LILY_GREEN * (0.92 + 0.12 * float(k % 3) / 2.0)
		tri(pad, Vector3.ZERO, Vector3(cos(a0), 0.0, sin(a0)) * 0.5, Vector3(cos(a1), 0.0, sin(a1)) * 0.5, shade, Vector3.UP)
	pad.generate_normals()
	var flower := SurfaceTool.new()
	flower.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k: int in 5:
		var a: float = TAU * k / 5.0
		var tip := Vector3(cos(a), 0.6, sin(a)) * 0.13
		var left := Vector3(cos(a - 0.5), 0.0, sin(a - 0.5)) * 0.05
		var right := Vector3(cos(a + 0.5), 0.0, sin(a + 0.5)) * 0.05
		tri(flower, left + Vector3(0.0, 0.02, 0.0), tip + Vector3(0.0, 0.02, 0.0), right + Vector3(0.0, 0.02, 0.0), LILY_PINK, Vector3(cos(a), 0.5, sin(a)))
	box(flower, Vector3(0.05, 0.05, 0.05), Vector3(0.0, 0.04, 0.0), Color(0.98, 0.85, 0.3))
	flower.generate_normals()
	var pads: Array[Transform3D] = lily_spots()
	var flowers: Array[Transform3D] = []
	for i: int in pads.size():
		if i % LILY_FLOWER_EVERY == 0:
			flowers.append(Transform3D(Basis(Vector3.UP, float(i)), pads[i].origin + Vector3(0.0, 0.005, 0.0)))
	for pair: Array in [["Pads", pad.commit(), pads], ["Flowers", flower.commit(), flowers]]:
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.mesh = pair[1]
		var spots: Array[Transform3D] = pair[2]
		multi.instance_count = spots.size()
		for i: int in spots.size():
			multi.set_instance_transform(i, spots[i])
		var row := MultiMeshInstance3D.new()
		row.name = pair[0]
		row.multimesh = multi
		row.material_override = PropRows.toon_material()
		row.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.add_child(row)
	return holder


## The town's still shadows in shadow-only meshes, one per SHADOW_AREA square ("TownShadows<x>_<z>", under this
## node so they hide with the town): the buildings' and landmarks' shadow copies (BuildingList.cheap_shadows)
## at HOUSE_SHADOW_DETAIL, the bushes at their lowest detail, the town's props (PropRows) at PROP_SHADOW_DETAIL
## (HearthTown.shadow_mesh). Each copy would cost a draw per shadow split; a square's cost one.
## The doors and the clock's hands cast none.
func _merge_shadows() -> void:
	var world: Node = get_parent()
	var to_local: Transform3D = global_transform.affine_inverse()
	# [mesh, where in the world, how much of its detail to keep] each.
	var casters: Array[Array] = []
	for holder: String in ["Houses", "Landmarks"]:
		var node: Node = world.get_node_or_null(holder)
		if node == null:
			continue
		for found: Node in node.find_children(BuildingList.SHADOW_NODE, "MeshInstance3D", true, false):
			var shadow: MeshInstance3D = found as MeshInstance3D
			if shadow.get_parent().name == "Door":
				# A door stands in its wall's own shadow (it swings inwards): nobody sees its shadow, and each
				# copy would cost a draw per shadow split.
				shadow.get_parent().remove_child(shadow)
				shadow.queue_free()
				continue
			casters.append([shadow.mesh, shadow.global_transform, HOUSE_SHADOW_DETAIL])
			shadow.get_parent().remove_child(shadow)
			shadow.queue_free()
	var bushes: Node = world.get_node_or_null("Bushes")
	if bushes != null:
		for found: Node in bushes.find_children("*", "MeshInstance3D", true, false):
			var bush := found as MeshInstance3D
			if bush.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
				casters.append([bush.mesh, bush.global_transform, 0.0])
				bush.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var props: PropRows = world.get_node_or_null("Props") as PropRows
	if props != null:
		for copy: Array in props.shadow_copies():
			casters.append([copy[0], copy[1], PROP_SHADOW_DETAIL])
		props.drop_shadows()
	# One mesh per SHADOW_AREA square, so the shadow pass skips the squares out of view.
	var areas: Dictionary[Vector2i, Array] = {}
	for caster: Array in casters:
		if caster[0] == null:
			continue
		var stands: Transform3D = caster[1]
		var one: ArrayMesh = HearthTown.shadow_mesh(caster[0], caster[2])
		if one.get_surface_count() == 0:
			continue
		var origin: Vector3 = stands.origin
		var area := Vector2i(floori(origin.x / SHADOW_AREA), floori(origin.z / SHADOW_AREA))
		if not areas.has(area):
			areas[area] = [PackedVector3Array(), PackedInt32Array()]
		var points: PackedVector3Array = areas[area][0]
		var order: PackedInt32Array = areas[area][1]
		var place: Transform3D = to_local * stands
		var arrays: Array = one.surface_get_arrays(0)
		var start: int = points.size()
		for p: Vector3 in arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array:
			points.append(place * p)
		for index: int in arrays[Mesh.ARRAY_INDEX] as PackedInt32Array:
			order.append(start + index)
		areas[area] = [points, order]
	for area: Vector2i in areas:
		var arrays: Array = []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = areas[area][0]
		arrays[Mesh.ARRAY_INDEX] = areas[area][1]
		var merged := ArrayMesh.new()
		merged.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var shadows := MeshInstance3D.new()
		shadows.name = "TownShadows%d_%d" % [area.x, area.y]
		shadows.mesh = merged
		shadows.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		add_child(shadows)


## The far ridges round the valley: soft hazy blue humps far
## past the town and the wild area, unshaded so the haze colour reads at every time of day.
func _far_ridges() -> MeshInstance3D:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	# [middle x, z, half length, height, turned]: north (behind the wild area), west and east, south.
	var ridges: Array[Array] = [[-40.0, -150.0, 90.0, 34.0, 0.0], [60.0, -165.0, 80.0, 40.0, 0.0],
		[-120.0, -40.0, 80.0, 30.0, PI / 2.0], [120.0, -30.0, 80.0, 28.0, PI / 2.0], [0.0, 120.0, 90.0, 38.0, 0.0]]
	for ridge: Array in ridges:
		var middle := Vector3(float(ridge[0]), -2.0, float(ridge[1]))
		var half: float = float(ridge[2])
		var tall: float = float(ridge[3])
		var turn: float = float(ridge[4])
		var steps: int = 24
		for k: int in steps:
			var u0: float = float(k) / steps
			var u1: float = float(k + 1) / steps
			var h0: float = tall * (sin(u0 * PI) * 0.8 + 0.2 * sin(u0 * 9.0 + middle.x))
			var h1: float = tall * (sin(u1 * PI) * 0.8 + 0.2 * sin(u1 * 9.0 + middle.x))
			var a := Vector3(lerpf(-half, half, u0), 0.0, 0.0).rotated(Vector3.UP, turn) + middle
			var b := Vector3(lerpf(-half, half, u1), 0.0, 0.0).rotated(Vector3.UP, turn) + middle
			var top_colour: Color = RIDGE.lightened(0.25).srgb_to_linear()
			var foot: Color = RIDGE.srgb_to_linear()
			for p: Array in [[a, foot], [a + Vector3(0.0, maxf(h0, 0.0), 0.0), top_colour], [b + Vector3(0.0, maxf(h1, 0.0), 0.0), top_colour],
					[a, foot], [b + Vector3(0.0, maxf(h1, 0.0), 0.0), top_colour], [b, foot]]:
				tool.set_color(p[1])
				tool.add_vertex(p[0])
	var shown := MeshInstance3D.new()
	shown.name = "FarRidges"
	shown.mesh = tool.commit()
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.vertex_color_use_as_albedo = true
	look.cull_mode = BaseMaterial3D.CULL_DISABLED
	shown.material_override = look
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return shown


## The creek's water: a ribbon from the culvert into the pool, flowing east (the river's shader), and the
## pool's round surface.
func _creek_water() -> MeshInstance3D:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half_w: float = CREEK_WIDTH / 2.0
	var flow := Color(1.0, 0.5, 0.0)
	var corners: Array[Array] = [
		[Vector3(CREEK_FROM - 0.6, CREEK_WATER, CREEK_Z - half_w), Vector2(-half_w, 0.0)],
		[Vector3(CREEK_TO + POOL_RADIUS * 0.6, CREEK_WATER, CREEK_Z - half_w), Vector2(-half_w, CREEK_TO + POOL_RADIUS * 0.6 - CREEK_FROM + 0.6)],
		[Vector3(CREEK_TO + POOL_RADIUS * 0.6, CREEK_WATER, CREEK_Z + half_w), Vector2(half_w, CREEK_TO + POOL_RADIUS * 0.6 - CREEK_FROM + 0.6)],
		[Vector3(CREEK_FROM - 0.6, CREEK_WATER, CREEK_Z + half_w), Vector2(half_w, 0.0)],
	]
	for i: int in [0, 1, 2, 0, 2, 3]:
		tool.set_color(flow)
		tool.set_uv(corners[i][1])
		tool.add_vertex(corners[i][0])
	var sides: int = 20
	var c := Vector3(POOL_MIDDLE.x, CREEK_WATER + 0.005, POOL_MIDDLE.y)
	for k: int in sides:
		var a0: float = TAU * k / sides
		var a1: float = TAU * (k + 1) / sides
		for p: Vector3 in [c, c + Vector3(cos(a0), 0.0, sin(a0)) * POOL_RADIUS, c + Vector3(cos(a1), 0.0, sin(a1)) * POOL_RADIUS]:
			tool.set_color(flow)
			var off: Vector3 = p - c
			tool.set_uv(Vector2(off.z * 0.6, off.x + 40.0))
			tool.add_vertex(p)
	tool.generate_normals()
	var water := MeshInstance3D.new()
	water.name = "CreekWater"
	water.mesh = tool.commit()
	var look: ShaderMaterial = RiverWater.material().duplicate() as ShaderMaterial
	look.set_shader_parameter("half_width", half_w)
	look.set_shader_parameter("deep", Color("#2f7f9e"))
	look.set_shader_parameter("shallow", Color("#5fb3c4"))
	water.material_override = look
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return water


func _add_pool_life() -> void:
	var spray := StandardMaterial3D.new()
	spray.albedo_color = Color(0.9, 0.97, 1.0, 0.7)
	spray.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	spray.roughness = 0.1
	for k: int in JETS:
		var jet := MeshInstance3D.new()
		jet.name = "Jet%d" % k
		var column := CylinderMesh.new()
		column.top_radius = 0.03
		column.bottom_radius = 0.08
		column.height = 1.0
		column.radial_segments = 8
		column.rings = 1
		column.material = spray
		jet.mesh = column
		var a: float = TAU * k / JETS
		jet.position = Vector3(POOL_MIDDLE.x + cos(a) * 0.45, CREEK_WATER, POOL_MIDDLE.y + sin(a) * 0.45)
		jet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(jet)
		_jets.append(jet)
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = PropRows.prop_mesh("duck")
	multi.instance_count = DUCKS
	_ducks = MultiMeshInstance3D.new()
	_ducks.name = "Ducks"
	_ducks.multimesh = multi
	_ducks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_ducks.material_override = PropRows.toon_material()
	add_child(_ducks)
	_move_pool(0.0)


func _process(delta: float) -> void:
	_time += delta
	_move_pool(_time)
	set_night_light(night_light())
	_hide_followers()


## `shown` (a flag, a stall's board) hides while what it stands on is mostly see-through, as a house's smoke
## does (SeeThrough.SMOKE_HIDES), or it would cover the tamer or hang in the air: `on` is that building's node,
## or the PropRows with the first copy of `model`.
func follow_fade(shown: Node3D, on: Node, model: String = "") -> void:
	if on == null:
		push_error("HearthScenery: %s has nothing to stand on" % shown.name)
		return
	_followers.append([shown, on, model])


func _hide_followers() -> void:
	if _see_through == null:
		_see_through = get_parent().get_parent().get_node_or_null("SeeThrough") as SeeThrough
		if _see_through == null:
			return
	for follower: Array in _followers:
		var model: String = follower[2]
		var faded: float = _see_through.fade_of(follower[1]) if model == "" else _see_through.fade_of_prop(model, 0, follower[1] as PropRows)
		(follower[0] as Node3D).visible = faded < SeeThrough.SMOKE_HIDES


## How lit the town's lamps are now (0 by day, 1 at night): the town props' lamp glow (DayCycle sets it).
func night_light() -> float:
	if _props == null:
		_props = get_parent().get_node_or_null("Props") as PropRows
	return clampf(_props.glow() / DayCycle.LAMP_GLOW, 0.0, 1.0) if _props != null else 0.0


## Lights the backdrop's windows and the pools under the lamps `amount` (0 off, 1 full night).
func set_night_light(amount: float) -> void:
	if is_equal_approx(amount, _lit):
		return
	_lit = amount
	_panes.emission_energy_multiplier = WINDOW_GLOW * amount
	_pool_look.albedo_color = Color(POOL_COLOUR, POOL_STRENGTH * amount)
	# By day the pools are not drawn at all (no cost).
	_pools.visible = amount > 0.01


## How brightly the backdrop's windows glow now (tests read it).
func pane_glow() -> float:
	return _panes.emission_energy_multiplier


## The light pools (tests read them).
func pools() -> MultiMeshInstance3D:
	return _pools


## The jets bob up and down out of step; the ducks paddle slow circles round the pool, facing their way.
func _move_pool(t: float) -> void:
	for k: int in _jets.size():
		var tall: float = 0.35 + 0.3 * (0.5 + 0.5 * sin(t * 1.7 + k * 2.1))
		var jet: MeshInstance3D = _jets[k]
		jet.scale = Vector3(1.0, tall, 1.0)
		jet.position.y = CREEK_WATER + tall / 2.0
	if _ducks == null:
		return
	for k: int in DUCKS:
		var a: float = t * 0.25 + PI * k
		var r: float = 0.95
		var at := Vector3(POOL_MIDDLE.x + cos(a) * r, CREEK_WATER - 0.02, POOL_MIDDLE.y + sin(a) * r)
		# The duck's head is +x in its model: face along the circle (anticlockwise seen from above).
		var heading: float = -a - PI / 2.0
		_ducks.multimesh.set_instance_transform(k, Transform3D(Basis(Vector3.UP, heading), at))


## The string lights: warm bulbs hanging along sagging wires, glowing with the lamps (the town props'
## glow material, which DayCycle lights at dusk).
func _add_string_lights() -> void:
	var spots: Array[Transform3D] = []
	var wire := SurfaceTool.new()
	wire.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in STRING_LIGHTS.size() - 1:
		var a: Vector3 = STRING_LIGHTS[i]
		var b: Vector3 = STRING_LIGHTS[i + 1]
		var n: int = maxi(int(a.distance_to(b) / BULB_STEP), 2)
		var last: Vector3 = a
		for k: int in n + 1:
			var u: float = float(k) / n
			var p: Vector3 = a.lerp(b, u) - Vector3(0.0, SAG * 4.0 * u * (1.0 - u), 0.0)
			if k > 0:
				var mid: Vector3 = (p + last) / 2.0
				var along: Vector3 = p - last
				# Each piece runs bulb to bulb, sloping with the sag.
				var level: float = Vector2(along.x, along.z).length()
				box(wire, Vector3(along.length(), 0.015, 0.015), mid, Color(0.15, 0.15, 0.15), -atan2(along.z, along.x), atan2(along.y, level))
				spots.append(Transform3D(Basis.IDENTITY, p))
			last = p
	var wires := MeshInstance3D.new()
	wires.name = "StringWires"
	wires.mesh = wire.commit()
	wires.material_override = PropRows.toon_material()
	wires.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(wires)
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = PropRows.prop_mesh("string-bulb")
	multi.instance_count = spots.size()
	for i: int in spots.size():
		multi.set_instance_transform(i, spots[i])
	var bulbs := MultiMeshInstance3D.new()
	bulbs.name = "StringBulbs"
	bulbs.multimesh = multi
	bulbs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var props: PropRows = get_parent().get_node_or_null("Props") as PropRows
	bulbs.material_override = props.glow_material() if props != null else PropRows.prop_material()
	add_child(bulbs)


## How many bulbs hang on the string lights (tests read it).
func bulb_count() -> int:
	var bulbs: MultiMeshInstance3D = get_node_or_null("StringBulbs") as MultiMeshInstance3D
	return bulbs.multimesh.instance_count if bulbs != null else 0


## The street sign's two green blades on the Main Street lamp, "Main St" across and "Trail" along.
func _street_sign(tool: SurfaceTool) -> void:
	for k: int in 2:
		box(tool, Vector3(0.62, 0.15, 0.02), STREET_SIGN + Vector3(0.0, 0.17 * k, 0.0), STREET_GREEN, PI / 2.0 * k)


## The big name boards (BOARDS), white-edged, leaning back so the game's camera reads them: a mesh each
## ("Board<k>") with its words, so a stall's hides with its stall.
func _add_boards() -> void:
	var lean: float = deg_to_rad(BOARD_LEAN)
	for k: int in BOARDS.size():
		var entry: Array = BOARDS[k]
		var tool := SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		var middle: Vector3 = entry[1]
		# Built along z and tipped about it (box's pitch), then turned a quarter so it leans back about x.
		var board := Vector3(0.05, float(entry[3]) + 0.2, float(entry[2]))
		var back := Vector3(0.0, sin(lean), -cos(lean)) * 0.012
		box(tool, board, middle, entry[4], PI / 2.0, -lean)
		box(tool, board + Vector3(-0.01, 0.08, 0.08), middle + back, WHITE, PI / 2.0, -lean)
		if str(entry[6]) != "":
			# Two posts down to the stall's awning.
			for side: float in [-1.0, 1.0]:
				box(tool, Vector3(0.06, BOARD_POST, 0.06), middle + back * 4.0 + Vector3(side * float(entry[2]) * 0.35, -BOARD_POST / 2.0, 0.0), PLANK)
		tool.generate_normals()
		var shown := MeshInstance3D.new()
		shown.name = "Board%d" % k
		shown.mesh = tool.commit()
		shown.material_override = PropRows.toon_material()
		shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(shown)
		var words: Label3D = painted(str(entry[0]), float(entry[3]), entry[5])
		words.name = "Words"
		words.basis = Basis(Vector3.RIGHT, -lean)
		words.position = middle + words.basis * Vector3(0.0, 0.0, 0.03)
		shown.add_child(words)
		if str(entry[6]) != "":
			follow_fade(shown, get_parent().get_node_or_null("Props"), str(entry[6]))


## The signs' painted words and the street sign's (the big boards carry their own: _add_boards).
func _signs() -> Node3D:
	var holder := Node3D.new()
	holder.name = "Signs"
	for sign: Array in SIGNS:
		var at: Vector2 = sign[1]
		# A wild sign's post stands on the rolling ground (WildLayout.ground_at), a town one on the flat.
		var foot := WildLayout.ground_at(at.x, at.y) if at.y < -TownLayout.HALF else Vector3(at.x, 0.0, at.y)
		var turn := Basis(Vector3.UP, deg_to_rad(float(sign[2])))
		var words: Label3D = painted(str(sign[0]), float(sign[4]), sign[5])
		words.position = foot + turn * (sign[3] as Vector3)
		words.basis = turn * Basis(Vector3.RIGHT, -deg_to_rad(float(sign[6])))
		holder.add_child(words)
	# The blades themselves are boxes in the solid mesh (_street_sign): one draw for the whole scenery.
	for k: int in 2:
		var turn := Basis(Vector3.UP, PI / 2.0 * k)
		var middle: Vector3 = STREET_SIGN + Vector3(0.0, 0.17 * k, 0.0)
		for side: float in [1.0, -1.0]:
			var words: Label3D = painted("Main St" if k == 0 else "Trail", 0.09, Color("#f4f1e6"))
			words.position = middle + turn * Vector3(0.0, 0.0, 0.012 * side)
			words.basis = turn * Basis(Vector3.UP, 0.0 if side > 0.0 else PI)
			holder.add_child(words)
	return holder


## Words painted on a board: `height` m tall letters in `colour`, lit by the day like the board.
static func painted(text: String, height: float, colour: Color) -> Label3D:
	var words := Label3D.new()
	words.text = text
	words.font_size = 48
	words.pixel_size = height / 48.0
	words.outline_size = 0
	words.modulate = colour
	words.shaded = true
	words.double_sided = false
	words.alpha_cut = Label3D.ALPHA_CUT_OPAQUE_PREPASS
	words.line_spacing = -6.0
	words.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return words
