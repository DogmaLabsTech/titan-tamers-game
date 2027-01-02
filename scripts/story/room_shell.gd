class_name RoomShell
extends Node3D
## Closes the room the tamer is in for the low camera (FollowCamera.rig), which looks up and along where the high one
## only looked down: a ceiling with beams and lamps over it, and past its missing front wall the floor, the side walls and the ceiling go on
## behind the camera. So no sky shows over the walls and no dark gap beside them. The room models stay as they are: the
## high camera still looks in from above (this is hidden then, and outdoors).
## Every face looks inward only, so the camera sees through one from outside. Nothing here blocks anything.

## How far it goes on past the room's front (m): further than the camera stands back there (ShoulderRig.ROOM_FRONT).
const ON: float = 5.0
## The floor's boards run on from the room's own, this wide (m), each a little lighter or darker (up to BOARD_SHADE) and
## between BOARD_LONG's two lengths, a dark GROOVE between them; all of it dims to FAR_DIM at the far end, away from the
## room, as the walls and the beams do.
const BOARD: float = 0.5
const BOARD_SHADE: float = 0.09
const BOARD_LONG: Vector2 = Vector2(1.2, 2.6)
const GROOVE: float = 0.008
const GROOVE_SHADE: float = 0.55
const FAR_DIM: float = 0.62
## The walls are this much of the way to FAR_DIM already where they leave the room: its own are shaded towards that corner.
const WALL_DIM: float = 0.45
## Each room as its model looks at its open front, in the room's own light (the same at any hour): "floor", and the
## walls from the floor up, [how high this colour goes (m), the colour]. The colours are unshaded, set by comparing
## pictures (camera_look.gd --mode round --place rooms), so the wall goes on as if the model did.
const LOOKS: Dictionary[String, Dictionary] = {
	"home": {"floor": Color(0.605, 0.638, 0.69), "wall": [[0.2, Color(0.2, 0.24, 0.4)], [0.88, Color(0.79, 0.79, 0.79)], [0.965, Color(0.2, 0.24, 0.4)],
			[2.72, Color(0.68, 0.78, 0.86)], [2.76, Color(0.78, 0.36, 0.29)], [3.0, Color(0.84, 0.84, 0.82)]]},
	"shop": {"floor": Color(0.591, 0.421, 0.302), "wall": [[0.2, Color(0.27, 0.18, 0.14)], [0.88, Color(0.43, 0.29, 0.21)], [0.965, Color(0.29, 0.19, 0.15)],
			[2.72, Color(0.25, 0.215, 0.4)], [2.76, Color(0.66, 0.49, 0.26)], [3.0, Color(0.29, 0.19, 0.15)]]},
	"medical": {"floor": Color(0.8, 0.556, 0.358), "wall": [[0.18, Color(0.6, 0.17, 0.21)], [0.88, Color(0.81, 0.8, 0.79)], [0.965, Color(0.6, 0.17, 0.21)],
			[2.72, Color(0.86, 0.79, 0.73)], [2.76, Color(0.8, 0.47, 0.51)], [3.0, Color(0.87, 0.85, 0.82)]]},
	"gym": {"floor": Color(0.86, 0.623, 0.388), "wall": [[0.89, Color(0.196, 0.255, 0.423), "accent"], [0.985, Color(0.8, 0.6, 0.3)], [1.33, Color(0.8, 0.74, 0.635)],
			[1.37, Color(0.8, 0.6, 0.3)], [1.87, Color(0.377, 0.501, 0.255), "type"], [1.91, Color(0.8, 0.6, 0.3)], [2.715, Color(0.86, 0.79, 0.66)],
			[2.765, Color(0.8, 0.6, 0.3)], [3.0, Color(0.196, 0.255, 0.423), "accent"]]},
	"daycare": {"floor": Color(0.72, 0.5, 0.31), "wall": [[0.18, Color(0.82, 0.63, 0.25)], [0.88, Color(0.83, 0.79, 0.7)], [0.965, Color(0.82, 0.63, 0.25)],
			[2.72, Color(0.57, 0.71, 0.77)], [2.76, Color(0.82, 0.63, 0.25)], [3.0, Color(0.84, 0.82, 0.77)]]},
}
## The gym above is Hearthfield's; the others' halls are tinted (GymLife.dress), and so is what goes on here: a band's
## third entry says by which of GymLife.LOOKS' colours, else by its "floor".
const GYM_AS_MADE: String = "nature"
## The ceiling is the same calm dusk in all of them, so the white coin count reads well on it.
const CEILING: Color = Color(0.2, 0.17, 0.25)
## Its planks run from the back to the front, this wide (m), each up to this much lighter or darker, a dark line between them.
const PLANK: float = 0.4
const PLANK_SHADE: float = 0.14
const PLANK_LINE: float = 0.014
## Beams under it, from wall to wall: how deep and wide (m), how far apart about, and their colour (each side of one
## a little lighter than its underside, so they stand out against the dusk). Drawn here and not in the models, so the
## high camera, which looks in from above, does not see them and the sun throws no bars of shade on the floor.
const BEAM: Vector2 = Vector2(0.15, 0.2)
const BEAM_EVERY: float = 1.45
const BEAMS: Dictionary[String, Color] = {
	"home": Color(0.4, 0.33, 0.33), "shop": Color(0.31, 0.215, 0.2), "medical": Color(0.44, 0.35, 0.37), "gym": Color(0.34, 0.26, 0.26),
	"daycare": Color(0.42, 0.33, 0.27),
}
## The lamps close under the ceiling, [x, z] from the room's middle, and their shades' colour; their light on the room is
## painted into its model (scripts/story/blender/room_finish.py: a Lamp at the same places).
const LAMPS: Dictionary[String, Array] = {
	"home": [Vector2(1.6, 0.6)], "shop": [Vector2(0.0, 0.6)], "medical": [Vector2(-1.7, 0.9), Vector2(1.7, 0.9)], "gym": [],
	"daycare": [Vector2(-1.7, 0.9), Vector2(1.7, 0.9)],
}
const SHADES: Dictionary[String, Color] = {"home": Color(0.72, 0.3, 0.2), "shop": Color(0.17, 0.4, 0.44), "medical": Color(0.7, 0.2, 0.25), "daycare": Color(0.31, 0.48, 0.74)}
const LAMP_LIT: Color = Color(1.0, 0.9, 0.68)
## A lamp's shape from its rim up, [how far out, how high over the rim] (m), its rim this far under the ceiling.
const LAMP: Array[Vector2] = [Vector2(0.31, 0.0), Vector2(0.3, 0.03), Vector2(0.24, 0.1), Vector2(0.12, 0.16), Vector2(0.06, 0.2)]
const LAMP_LOW: float = 0.2
const LAMP_SIDES: int = 20

var camera: FollowCamera
## The gym's look now (one of GymLife.LOOKS; set with wear()).
var _gym: Dictionary = GymLife.LOOKS[GYM_AS_MADE]
var _shown: Variant = null
## Every room's: its colours are the mesh's own. Kept, or the graphics card's program for it goes with each room.
static var _paint: StandardMaterial3D


static func attach(screen: StoryScreen) -> void:
	var shell := RoomShell.new()
	shell.name = "RoomShell"
	shell.camera = screen.camera()
	shell.visible = false
	# With the rooms: BuildingDoors and PlaceTravel hide what is outdoors, never these.
	screen.get_node("World/Rooms").add_child(shell)
	# One stands ready from the start, hidden: DrawAhead has its look made with the world's, not as the first door opens.
	shell._build(BuildingList.NAMES[0])


## The gym takes the colours `look` (GymLife.dress, which comes on every trip).
func wear(look: Dictionary) -> void:
	_gym = look
	_shown = null


func _process(_delta: float) -> void:
	var room: Variant = camera.rig.room if camera.rig != null else null
	if room == _shown:
		return
	_shown = room
	visible = room != null
	for child: Node in get_children():
		child.queue_free()
	if room != null:
		_build(building_at(room as Vector3))


## The building whose room's floor is round `spot`.
static func building_at(spot: Vector3) -> String:
	var nearest: String = BuildingList.NAMES[0]
	for name: String in BuildingList.NAMES + BuildingList.LATER:
		if absf(BuildingList.room_origin(name).x - spot.x) < absf(BuildingList.room_origin(nearest).x - spot.x):
			nearest = name
	return nearest


## One mesh, one draw call: the ceiling over all of it, and past the front the floor, the walls and the far end.
func _build(name: String) -> void:
	position = BuildingList.room_origin(name)
	var half: Vector2 = BuildingList.room_size(name) / 2.0
	var h: float = BuildingList.WALL_HEIGHT
	var look: Dictionary = LOOKS[name]
	var front: float = half.y + ON
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	_ceiling(tool, half, h)
	_beams(tool, half, h, front, BEAMS[name])
	for spot: Vector2 in LAMPS[name]:
		_lamp(tool, Vector3(spot.x, h - LAMP_LOW, spot.y), SHADES[name])
	_floor(tool, half, front, _tinted(name, look["floor"]))
	var from: float = 0.0
	for band: Array in look["wall"]:
		var up := Vector3(0.0, float(band[0]) - from, 0.0)
		var shade: Color = _tinted(name, band[1], str(band[2]) if band.size() > 2 else "floor")
		_face(tool, Vector3(-half.x, from, front), Vector3(0.0, 0.0, -ON), up, _dimmed(shade), _dimmed(shade, WALL_DIM))
		_face(tool, Vector3(half.x, from, half.y), Vector3(0.0, 0.0, ON), up, _dimmed(shade, WALL_DIM), _dimmed(shade))
		_face(tool, Vector3(half.x, from, front), Vector3(-2.0 * half.x, 0.0, 0.0), up, _dimmed(shade))
		from = band[0]
	if _paint == null:
		_paint = StandardMaterial3D.new()
		_paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_paint.vertex_color_use_as_albedo = true
		_paint.vertex_color_is_srgb = true
	var node := MeshInstance3D.new()
	node.name = "Shell"
	node.mesh = tool.commit()
	node.material_override = _paint
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)


static func _dimmed(colour: Color, share: float = 1.0) -> Color:
	return colour.darkened((1.0 - FAR_DIM) * share)


## The floor past the front: a dark ground and the boards on it, laid the same way each time.
func _floor(tool: SurfaceTool, half: Vector2, front: float, wood: Color) -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = 5
	var ground: Color = wood.darkened(GROOVE_SHADE)
	_face(tool, Vector3(-half.x, -0.012, front), Vector3(2.0 * half.x, 0.0, 0.0), Vector3(0.0, 0.0, -ON), ground)
	for i: int in ceili(2.0 * half.x / BOARD):
		var x: float = -half.x + i * BOARD
		var wide: float = minf(BOARD, half.x - x) - GROOVE
		var z: float = half.y
		while z < front - 0.01:
			var long: float = dice.randf_range(BOARD_LONG.x, BOARD_LONG.y)
			if z == half.y:
				long *= dice.randf_range(0.35, 1.0)
			long = minf(long, front - z)
			var own: Color = wood.darkened(BOARD_SHADE * dice.randf()) if dice.randf() < 0.6 else wood.lightened(BOARD_SHADE * 0.6 * dice.randf())
			var near: Color = _dimmed(own, (z - half.y) / ON)
			var far: Color = _dimmed(own, (z + long - half.y) / ON)
			_board(tool, Vector3(x + GROOVE / 2.0, -0.005, z), wide, long - GROOVE, near, far)
			z += long


## A board lying face up from `corner` (its end nearest the room), `wide` to the east and `long` to the south.
static func _board(tool: SurfaceTool, corner: Vector3, wide: float, long: float, near: Color, far: Color) -> void:
	var east := Vector3(wide, 0.0, 0.0)
	var south := Vector3(0.0, 0.0, long)
	for p: Array in [[corner + south, far], [corner, near], [corner + east, near], [corner + south, far], [corner + east, near], [corner + east + south, far]]:
		tool.set_color(p[1])
		tool.add_vertex(p[0])


## The ceiling's planks, over the room and past its front, laid the same way each time.
func _ceiling(tool: SurfaceTool, half: Vector2, h: float) -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = 9
	var from: float = -half.x - 0.3
	var south := Vector3(0.0, 0.0, 2.0 * half.y + ON + 0.6)
	var count: int = ceili((2.0 * half.x + 0.6) / PLANK)
	_face(tool, Vector3(from, h + 0.004, -half.y - 0.3), Vector3(count * PLANK, 0.0, 0.0), south, CEILING.darkened(0.45))
	for i: int in count:
		var shift: float = dice.randf_range(-PLANK_SHADE, PLANK_SHADE)
		var own: Color = CEILING.lightened(shift * 0.5) if shift > 0.0 else CEILING.darkened(-shift)
		_face(tool, Vector3(from + i * PLANK + PLANK_LINE / 2.0, h, -half.y - 0.3), Vector3(PLANK - PLANK_LINE, 0.0, 0.0), south, own)


## The beams across the ceiling: the side towards the front, the underside, the side towards the back.
func _beams(tool: SurfaceTool, half: Vector2, h: float, front: float, whole: Color) -> void:
	var wood: Color = whole
	var count: int = roundi((half.y + front) / BEAM_EVERY)
	var along := Vector3(2.0 * half.x, 0.0, 0.0)
	for i: int in count:
		var z: float = -half.y + (half.y + front) * (i + 0.5) / count
		wood = _dimmed(whole, clampf((z - half.y) / ON, 0.0, 1.0))
		var low := Vector3(-half.x, h - BEAM.x, z)
		var wide := Vector3(0.0, 0.0, BEAM.y / 2.0)
		_face(tool, low + wide, along, Vector3(0.0, BEAM.x, 0.0), wood)
		_face(tool, low - wide, along, 2.0 * wide, wood.darkened(0.3))
		_face(tool, low - wide + along, -along, Vector3(0.0, BEAM.x, 0.0), wood.darkened(0.15))
		# A lit line along the lower edge.
		_face(tool, low + wide + Vector3(0.0, 0.0, 0.002), along, Vector3(0.0, 0.018, 0.0), wood.lightened(0.18))


## A lamp with an enamel shade, its rim's middle at `middle`: the shade from outside, darker upwards, and lit from below.
func _lamp(tool: SurfaceTool, middle: Vector3, shade: Color) -> void:
	for i: int in LAMP_SIDES:
		var a := Vector3(cos(TAU * i / LAMP_SIDES), 0.0, sin(TAU * i / LAMP_SIDES))
		var b := Vector3(cos(TAU * (i + 1) / LAMP_SIDES), 0.0, sin(TAU * (i + 1) / LAMP_SIDES))
		for k: int in LAMP.size() - 1:
			var low: Vector2 = LAMP[k]
			var top: Vector2 = LAMP[k + 1]
			var paint: Color = Color(0.72, 0.52, 0.28) if k == 0 else shade.lightened(0.12 * maxf(0.0, a.x * 0.5 + a.z * 0.6)).darkened(0.1 * k)
			_quad(tool, middle + b * low.x + Vector3.UP * low.y, middle + a * low.x + Vector3.UP * low.y,
				middle + a * top.x + Vector3.UP * top.y, middle + b * top.x + Vector3.UP * top.y, paint)
		var rim: float = LAMP[0].x * 0.96
		for p: Array in [[Vector3.ZERO, Color(1.0, 0.98, 0.9)], [b * rim, LAMP_LIT], [a * rim, LAMP_LIT]]:
			tool.set_color(p[1])
			tool.add_vertex(middle + p[0] + Vector3.UP * 0.004)


## A face with its corners in the order they are seen from outside, starting low left.
static func _quad(tool: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, colour: Color) -> void:
	for p: Vector3 in [a, c, b, a, d, c]:
		tool.set_color(colour)
		tool.add_vertex(p)


## `colour` as the gym wears it now: as much lighter or darker as its tint is than the one it was measured with.
func _tinted(name: String, colour: Color, by: String = "floor") -> Color:
	if name != "gym":
		return colour
	var now: Color = (_gym[by] as Color).srgb_to_linear()
	var made: Color = (GymLife.LOOKS[GYM_AS_MADE][by] as Color).srgb_to_linear()
	var own: Color = colour.srgb_to_linear()
	return Color(minf(own.r * now.r / made.r, 1.0), minf(own.g * now.g / made.g, 1.0), minf(own.b * now.b / made.b, 1.0)).linear_to_srgb()


## A plain face from `corner`, `along` and `up` from there, seen from the side where `up` points up and `along` right;
## its colour runs to `there` at its far end along `along`, when that is given.
static func _face(tool: SurfaceTool, corner: Vector3, along: Vector3, up: Vector3, colour: Color, there: Color = colour) -> void:
	for p: Array in [[corner, colour], [corner + up, colour], [corner + along + up, there], [corner, colour], [corner + along + up, there], [corner + along, there]]:
		tool.set_color(p[1])
		tool.add_vertex(p[0])
