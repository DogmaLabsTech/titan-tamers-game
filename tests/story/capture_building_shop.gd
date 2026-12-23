extends SceneTree
## Stills of Benny's Card Shop (assets/story/buildings/shop/, built by
## scripts/story/blender/build_shop.py): outside on the style's land and grass, and the den inside,
## each with the tamer standing by for scale, seen from the follow camera's angle (FollowCamera:
## OFFSET from the tamer's feet, looking at LOOK_AT, 50 degree view), under the style's light
## (LookLight) with the toon shader (LookToon) on the building and the tamer. The "-close" views
## keep the same angle at CLOSE_PULL of the distance, centred on the building instead of the
## tamer. Inside, the card frames get real cards, the way the game will fill the Card nodes. Not a
## test (the check does not run it); run it on a hidden screen, from the
## repo root, once per screen size:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1366x1024 --script tests/story/capture_building_shop.gd -- --out-dir <dir>
## Writes <dir>/shop-<view>-<w>x<h>.png for the views outside, outside-close, inside, inside-close.

const SHOP: String = "res://assets/story/buildings/shop/"
const TAMER_MODEL: String = "res://assets/story/tamer/tamer.glb"
const VIEWS: Array[String] = ["outside", "outside-close", "inside", "inside-close"]
## Where the tamer stands: on the path in front of the shop door, and inside by the pack table.
const OUTSIDE_FEET: Vector3 = Vector3(1.2, 0.0, 3.6)
const INSIDE_FEET: Vector3 = Vector3(-1.6, 0.0, 1.6)
## What the close views centre on (as if the tamer stood there): the shop's front, the room's middle.
const OUTSIDE_CLOSE: Vector3 = Vector3(0.0, 0.0, 1.2)
const INSIDE_CLOSE: Vector3 = Vector3(0.0, 0.0, 0.2)
const CLOSE_PULL: float = 0.7
## The cards put in the frames (assets/cards/<name>.png), in turn.
const CARDS: Array[String] = ["bubbo", "cinderpup", "drageen", "vinelet", "blazehound", "zaplet",
	"pebblump", "darklord", "magmite", "gustling"]
## The den's dark surround (the void round the cut-away room).
const DEN_VOID: Color = Color(0.165, 0.133, 0.2)
const FRAMES: int = 40

var _world: Node3D
var _camera: Camera3D


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out_dir: String = _arg("--out-dir", "")
	if out_dir.is_empty():
		push_error("capture_building_shop: give -- --out-dir <dir>")
		quit(1)
		return
	var size: Vector2i = DisplayServer.window_get_size()
	for view: String in VIEWS:
		_build(view.begins_with("inside"))
		var close: bool = view.ends_with("close")
		var feet: Vector3 = INSIDE_FEET if view.begins_with("inside") else OUTSIDE_FEET
		if close:
			feet = INSIDE_CLOSE if view.begins_with("inside") else OUTSIDE_CLOSE
		var pull: float = CLOSE_PULL if close else 1.0
		_camera.position = feet + FollowCamera.OFFSET * pull
		_camera.look_at(feet + FollowCamera.LOOK_AT, Vector3.UP)
		for i: int in FRAMES:
			await process_frame
		await RenderingServer.frame_post_draw
		var path: String = out_dir.path_join("shop-%s-%dx%d.png" % [view, size.x, size.y])
		var err: Error = root.get_texture().get_image().save_png(path)
		if err != OK:
			push_error("capture_building_shop: could not save %s (%s)" % [path, error_string(err)])
			quit(1)
			return
		print("saved %s" % path)
	quit(0)


## A fresh world for one view: the light, the ground or the den's void, the building, the tamer.
func _build(inside: bool) -> void:
	if _world != null:
		_world.free()
	_world = Node3D.new()
	_world.name = "World"
	root.add_child(_world)
	LookLight.add_to(_world)
	_camera = Camera3D.new()
	_camera.fov = 50.0
	_world.add_child(_camera)
	_camera.make_current()
	var building: Node3D = (load(SHOP + ("inside.glb" if inside else "outside.glb")) as PackedScene).instantiate() as Node3D
	_world.add_child(building)
	var tamer: Node3D = (load(TAMER_MODEL) as PackedScene).instantiate() as Node3D
	_world.add_child(tamer)
	if inside:
		var env: Environment = (_world.get_node("LookEnvironment") as WorldEnvironment).environment
		env.background_mode = Environment.BG_COLOR
		env.background_color = DEN_VOID
		env.fog_enabled = false
		_fill_cards(building)
		tamer.position = INSIDE_FEET
		tamer.rotation.y = deg_to_rad(120.0)
	else:
		_world.add_child(LookGround.make())
		var clear: Array[Vector2] = []
		# No grass under the building or on the tamer's feet.
		var x: float = -3.4
		while x <= 3.4:
			var z: float = -2.4
			while z <= 2.6:
				clear.append(Vector2(x, z))
				z += 0.4
			x += 0.4
		clear.append(Vector2(OUTSIDE_FEET.x, OUTSIDE_FEET.z))
		_world.add_child(LookGrass.plant(7, clear))
		tamer.position = OUTSIDE_FEET
		tamer.rotation.y = PI + 0.25
	LookToon.apply(building)
	LookToon.apply(tamer)
	var player: AnimationPlayer = tamer.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if player != null and player.has_animation(&"idle"):
		player.play(&"idle")


## Puts a card picture on each Card node, as the game will (a card's face is CARD_W by CARD_H; the
## art is square, so the middle of it shows).
func _fill_cards(building: Node3D) -> void:
	var i: int = 1
	while building.has_node("Card%d" % i):
		var spot: Node3D = building.get_node("Card%d" % i) as Node3D
		var quad := MeshInstance3D.new()
		var mesh := QuadMesh.new()
		mesh.size = Vector2(0.46, 0.642)
		quad.mesh = mesh
		var mat := StandardMaterial3D.new()
		# The second row starts three cards on, so the rows differ.
		var pick: int = (i - 1) + (3 if i > 10 else 0)
		mat.albedo_texture = load("res://assets/cards/%s.png" % CARDS[pick % CARDS.size()]) as Texture2D
		mat.uv1_scale = Vector3(0.72, 1.0, 1.0)
		mat.uv1_offset = Vector3(0.14, 0.0, 0.0)
		mat.roughness = 0.8
		quad.material_override = mat
		quad.position = Vector3(0.0, 0.0, 0.002)
		spot.add_child(quad)
		i += 1
