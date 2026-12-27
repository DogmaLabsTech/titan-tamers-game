extends SceneTree
## Film stills of the tamer's small acts as the game plays them (not a test; the check does not run it): standing, walking,
## running, turning round on the spot, being bored (the look round, the stretch, the toe tap), shoving at a wall, dropping and landing, "no room for the bike",
## speeding up and braking on the bike, and what it does with people and things (`people`). From the repo root, on a hidden screen, never on the real desktop:
##   xvfb-run -a -s "-screen 0 640x640x24" godot --path . --display-driver x11 --resolution 640x640 --fixed-fps 30 \
##     --script tests/story/tamer_acts_film.gd -- --out-dir <dir> [--every 5] [--only stretch,push] [--view front|side|face|feet]
## Writes <dir>/<act>-<nnn>.png, one of every `--every` frames.

const VIEWS: Dictionary[String, Vector3] = {"front": Vector3(1.8, 1.35, -2.7), "side": Vector3(3.2, 1.2, 0.0),
	"face": Vector3(0.45, 1.5, -1.45), "feet": Vector3(1.5, 0.35, -0.5)}
## Where each looks, from the feet.
const AIMS: Dictionary[String, Vector3] = {"front": Vector3(0.0, 0.82, 0.0), "side": Vector3(0.0, 0.82, 0.0), "face": Vector3(0.0, 1.32, 0.0),
	"feet": Vector3(0.0, 0.28, 0.0)}
## Up against a wall the camera stands back from it instead.
const WALL_EYE := Vector3(-2.7, 1.4, 1.3)
## Where the films at a wall put one up.
const BY_WALL := Vector3(0.0, 0.0, 11.0)
const ACTS: Array[String] = ["idle", "walk", "run", "turn", "look", "stretch", "tap", "push", "fall", "no", "bike", "people"]
## What it does with people and things (Tamer.act()): [move, the thing in its hands].
const PEOPLE: Array[Array] = [[Tamer.NOD, ""], [Tamer.TELL, ""], [Tamer.WAVE, ""], [Tamer.HOLD_UP, "potion"], [Tamer.HOORAY, ""], [Tamer.STARTLE, ""],
	[Tamer.GIVE, "tamer-ball"], [Tamer.READ, TamerThing.PHONE], [Tamer.LOOK_MAP, TamerThing.MAP], [Tamer.REACH, ""]]

var _camera: Camera3D
var _tamer: Tamer
var _dir: String = ""
var _every: int = 5
var _eye: Vector3 = VIEWS["front"]
var _aim: Vector3 = AIMS["front"]


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	_dir = _arg("--out-dir", "")
	_every = int(_arg("--every", "5"))
	if _dir == "" or not VIEWS.has(_arg("--view", "front")):
		push_error("usage: -- --out-dir <dir> [--every 5] [--only <acts>] [--view front|side|face|feet]")
		quit(1)
		return
	_eye = VIEWS[_arg("--view", "front")]
	_aim = AIMS[_arg("--view", "front")]
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	StoryControls.ensure_actions()
	var screen: StoryScreen = current_scene as StoryScreen
	_tamer = screen.tamer()
	_camera = Camera3D.new()
	_camera.fov = 38.0
	screen.get_node("World").add_child(_camera)
	_camera.current = true
	for layer: Node in screen.find_children("*", "CanvasLayer", true, false):
		(layer as CanvasLayer).visible = false
	for control: Node in screen.find_children("*", "Control", true, false):
		(control as Control).visible = false
	var only: PackedStringArray = _arg("--only", ",".join(ACTS)).split(",")
	for act: String in ACTS:
		if act in only:
			await call("_run_" if act == "run" else "_" + act)
	quit(0)


## Films `seconds` of what goes on as `act`.
func _film(act: String, seconds: float, eye: Vector3 = _eye) -> void:
	for i: int in roundi(seconds * 30.0):
		var turn := Basis(Vector3.UP, _tamer.drawn_yaw())
		_camera.global_position = _tamer.drawn_position() + turn * eye
		_camera.look_at(_tamer.drawn_position() + _aim)
		await process_frame
		if i % _every == 0:
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("%s/%s-%03d.png" % [_dir, act, i])


func _stand(at: Vector3 = Vector3(0.0, 0.0, 12.0), yaw: float = 0.0) -> void:
	_tamer.place_at(at, yaw)
	for i: int in 20:
		await process_frame


func _idle() -> void:
	await _stand()
	await _film("idle", 5.0)


func _walk() -> void:
	await _stand()
	Input.action_press(StoryControls.WALK_SLOW)
	Input.action_press(StoryControls.UP)
	await _film("walk", 2.2)
	Input.action_release(StoryControls.UP)
	Input.action_release(StoryControls.WALK_SLOW)
	await _film("walk-end", 0.8)


## Sets off, runs, turns right round and runs back, then stops.
func _run_() -> void:
	await _stand()
	Input.action_press(StoryControls.UP)
	await _film("run", 1.7)
	Input.action_release(StoryControls.UP)
	Input.action_press(StoryControls.DOWN)
	await _film("run-turn", 1.3)
	Input.action_release(StoryControls.DOWN)
	await _film("run-end", 1.2)


## Turns round on the spot, twice, and stands.
func _turn() -> void:
	await _stand()
	for way: StringName in [StoryControls.DOWN, StoryControls.UP]:
		Input.action_press(way)
		await _film("turn-" + String(way).get_slice("_", 2), 0.25)
		Input.action_release(way)
		await _film("turn-" + String(way).get_slice("_", 2) + "-end", 0.9)


func _bored(act: String, which: int) -> void:
	await _stand()
	_tamer._bored_next = which
	_tamer._next_look = 0.2
	await _film(act, _tamer.moves().length(Tamer.BORED[which]) + 0.8)


func _look() -> void:
	await _bored("look", 0)


func _stretch() -> void:
	await _bored("stretch", 1)


func _tap() -> void:
	await _bored("tap", 3)


func _push() -> void:
	await _stand(BY_WALL + Vector3(0.0, 0.0, 1.4))
	var wall: Node3D = _plain_wall()
	Input.action_press(StoryControls.UP)
	await _film("push", 3.0, WALL_EYE)
	Input.action_release(StoryControls.UP)
	await _film("push-end", 0.8, WALL_EYE)
	wall.queue_free()


## A bare wall in the open, so nothing stands before the camera.
func _plain_wall() -> Node3D:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(2.6, 2.2, 0.3)
	shape.shape = box
	shape.position.y = 1.1
	var look := MeshInstance3D.new()
	var brick := BoxMesh.new()
	brick.size = box.size
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.72, 0.62, 0.48)
	brick.material = paint
	look.mesh = brick
	shape.add_child(look)
	body.add_child(shape)
	body.position = BY_WALL
	_tamer.get_parent().add_child(body)
	return body


func _fall() -> void:
	await _stand()
	_tamer.global_position.y += 2.2
	await _film("fall", 2.0)


func _no() -> void:
	# Its back to the wall: the bike's rear wheel would be in it.
	await _stand(BY_WALL + Vector3(0.0, 0.0, 0.5), PI)
	var wall: Node3D = _plain_wall()
	await process_frame
	_tap_ride()
	await _film("no", 2.0)
	wall.queue_free()


func _bike() -> void:
	await _stand()
	_tap_ride()
	await _film("bike-on", 1.2)
	Input.action_press(StoryControls.UP)
	await _film("bike-go", 2.0)
	Input.action_release(StoryControls.UP)
	await _film("bike-brake", 2.4)
	_tap_ride()
	await _film("bike-off", 1.4)


func _people() -> void:
	for entry: Array in PEOPLE:
		await _stand()
		_tamer.act(entry[0], entry[1])
		var reads: bool = entry[0] in [Tamer.READ, Tamer.LOOK_MAP]
		await _film(entry[1] if reads else String(entry[0]), 2.6 if reads else _tamer.moves().length(entry[0]) + 0.4)
		if reads:
			_tamer.end_act()
			await _film("read-end", 0.6)


func _tap_ride() -> void:
	for pressed: bool in [true, false]:
		var tap := InputEventAction.new()
		tap.action = StoryControls.RIDE
		tap.pressed = pressed
		Input.parse_input_event(tap)
