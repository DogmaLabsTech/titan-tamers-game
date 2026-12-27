class_name RoomShell
extends Node3D
## Closes the room the tamer is in for the low camera (FollowCamera.rig), which looks up and along where the high one
## only looked down: a ceiling over it, and past its missing front wall the floor, the side walls and the ceiling go on
## behind the camera. So no sky shows over the walls and no dark gap beside them. The room models stay as they are: the
## high camera still looks in from above (this is hidden then, and outdoors).
## Every face looks inward only, so the camera sees through one from outside. Nothing here blocks anything.

## How far it goes on past the room's front (m): further than the camera stands back there (ShoulderRig.ROOM_FRONT).
const ON: float = 5.0
## The floor's boards run away from the front, this wide (m), every other one this much darker.
const BOARD: float = 0.5
const BOARD_SHADE: float = 0.05
## Each room as its model looks at its open front, in the room's own light (the same at any hour): "floor", and the
## walls from the floor up, [how high this colour goes (m), the colour]. The colours are unshaded, set by comparing
## pictures (camera_look.gd --mode round --place rooms), so the wall goes on as if the model did.
const LOOKS: Dictionary[String, Dictionary] = {
	"home": {"floor": Color(0.62, 0.65, 0.69), "wall": [[0.25, Color(0.19, 0.26, 0.43)], [3.0, Color(0.735, 0.765, 0.795)]]},
	"shop": {"floor": Color(0.562, 0.395, 0.296), "wall": [[0.25, Color(0.72, 0.54, 0.3)], [2.92, Color(0.208, 0.188, 0.306)], [3.0, Color(0.72, 0.54, 0.3)]]},
	"medical": {"floor": Color(0.756, 0.55, 0.37), "wall": [[0.25, Color(0.6, 0.2, 0.22)], [2.92, Color(0.905, 0.835, 0.712)], [3.0, Color(0.8, 0.55, 0.6)]]},
	"gym": {"floor": Color(0.86, 0.623, 0.383), "wall": [[0.82, Color(0.196, 0.255, 0.423), "accent"], [0.86, Color(0.8, 0.6, 0.3)], [1.23, Color(0.8, 0.74, 0.635)],
			[1.27, Color(0.8, 0.6, 0.3)], [1.78, Color(0.377, 0.501, 0.255), "type"], [1.82, Color(0.8, 0.6, 0.3)], [3.0, Color(0.9, 0.82, 0.685)]]},
}
## The gym above is Hearthfield's; the others' halls are tinted (GymLife.dress), and so is what goes on here: a band's
## third entry says by which of GymLife.LOOKS' colours, else by its "floor".
const GYM_AS_MADE: String = "nature"
## The ceiling is the same calm dusk in all of them, so the white coin count reads well on it.
const CEILING: Color = Color(0.2, 0.17, 0.25)

var camera: FollowCamera
## The gym's look now (one of GymLife.LOOKS; set with wear()).
var _gym: Dictionary = GymLife.LOOKS[GYM_AS_MADE]
var _shown: Variant = null


static func attach(screen: StoryScreen) -> void:
	var shell := RoomShell.new()
	shell.name = "RoomShell"
	shell.camera = screen.camera()
	shell.visible = false
	# With the rooms: BuildingDoors and PlaceTravel hide what is outdoors, never these.
	screen.get_node("World/Rooms").add_child(shell)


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
	for name: String in BuildingList.NAMES:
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
	_face(tool, Vector3(-half.x - 0.3, h, -half.y - 0.3), Vector3(2.0 * half.x + 0.6, 0.0, 0.0), Vector3(0.0, 0.0, 2.0 * half.y + ON + 0.6), CEILING)
	var boards: int = ceili(2.0 * half.x / BOARD)
	for i: int in boards:
		var x: float = -half.x + i * BOARD
		var wide: float = minf(BOARD, half.x - x)
		var wood: Color = _tinted(name, look["floor"])
		_face(tool, Vector3(x, -0.005, front), Vector3(wide, 0.0, 0.0), Vector3(0.0, 0.0, -ON), wood.darkened(BOARD_SHADE) if i % 2 == 1 else wood)
	var from: float = 0.0
	for band: Array in look["wall"]:
		var up := Vector3(0.0, float(band[0]) - from, 0.0)
		var shade: Color = _tinted(name, band[1], str(band[2]) if band.size() > 2 else "floor")
		_face(tool, Vector3(-half.x, from, front), Vector3(0.0, 0.0, -ON), up, shade)
		_face(tool, Vector3(half.x, from, half.y), Vector3(0.0, 0.0, ON), up, shade)
		_face(tool, Vector3(half.x, from, front), Vector3(-2.0 * half.x, 0.0, 0.0), up, shade)
		from = band[0]
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.vertex_color_use_as_albedo = true
	paint.vertex_color_is_srgb = true
	var node := MeshInstance3D.new()
	node.name = "Shell"
	node.mesh = tool.commit()
	node.material_override = paint
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)


## `colour` as the gym wears it now: as much lighter or darker as its tint is than the one it was measured with.
func _tinted(name: String, colour: Color, by: String = "floor") -> Color:
	if name != "gym":
		return colour
	var now: Color = (_gym[by] as Color).srgb_to_linear()
	var made: Color = (GymLife.LOOKS[GYM_AS_MADE][by] as Color).srgb_to_linear()
	var own: Color = colour.srgb_to_linear()
	return Color(minf(own.r * now.r / made.r, 1.0), minf(own.g * now.g / made.g, 1.0), minf(own.b * now.b / made.b, 1.0)).linear_to_srgb()


## A plain face from `corner`, `along` and `up` from there, seen from the side where `up` points up and `along` right.
static func _face(tool: SurfaceTool, corner: Vector3, along: Vector3, up: Vector3, colour: Color) -> void:
	for p: Vector3 in [corner, corner + up, corner + along + up, corner, corner + along + up, corner + along]:
		tool.set_color(colour)
		tool.add_vertex(p)
