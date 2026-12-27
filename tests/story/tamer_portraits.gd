extends SceneTree
## Portraits of the tamer in the town, from every side, at a held time of day: the face, the whole
## kid from the front, side and back, the game's own camera, the walk, the run, the throw and the
## bike. Not a test (the check does not run it); on a hidden screen, from
## the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1366x1024x24" godot --path . --display-driver x11 \
##     --rendering-driver opengl3 --audio-driver Dummy --resolution 1366x1024 --fixed-fps 30 \
##     --script tests/story/tamer_portraits.gd -- --out-dir <dir> [--time 0.5] [--only face,front,...]
## --time is DayCycle's (0 midnight, 0.5 noon, 0.8 dusk). For the Mobile renderer use
## --rendering-method mobile --rendering-driver vulkan instead of opengl3.
## A move's shot freezes its clip at a share of its length on the model itself (the game's own
## blending is off for it), so the same frame comes out every time.
## Writes <dir>/<shot>.png.

## shot: [clip, share of it (-1 plays the game's idle), eye from the feet, look at from the feet, fov].
const SHOTS: Dictionary[String, Array] = {
	"face": [&"idle", 0.0, Vector3(0.28, 1.5, -0.95), Vector3(0.0, 1.43, 0.0), 30.0],
	"face-front": [&"idle", 0.0, Vector3(0.0, 1.47, -1.0), Vector3(0.0, 1.42, 0.0), 30.0],
	"straight": [&"idle", 0.0, Vector3(0.0, 1.3, -3.0), Vector3(0.0, 0.8, 0.0), 34.0],
	"front": [&"idle", 0.0, Vector3(0.95, 1.35, -2.85), Vector3(0.0, 0.8, 0.0), 34.0],
	"side": [&"idle", 0.0, Vector3(3.0, 1.2, -0.2), Vector3(0.0, 0.8, 0.0), 34.0],
	"back": [&"idle", 0.0, Vector3(-1.1, 1.6, 2.8), Vector3(0.0, 0.8, 0.0), 34.0],
	"above": [&"idle", 0.0, Vector3(0.0, 4.6, 2.7), Vector3(0.0, 0.8, 0.0), 30.0],
	"walk": [&"walk", 0.06, Vector3(2.6, 1.2, -1.4), Vector3(0.0, 0.8, 0.0), 34.0],
	"run": [&"run", 0.22, Vector3(2.6, 1.2, -1.4), Vector3(0.0, 0.8, 0.0), 34.0],
	"throw-back": [&"throw", 0.32, Vector3(2.4, 1.2, -1.9), Vector3(0.0, 0.85, 0.0), 38.0],
	"throw": [&"throw", 0.48, Vector3(2.4, 1.2, -1.9), Vector3(0.0, 0.85, -0.1), 38.0],
	"throw-end": [&"throw", 0.63, Vector3(2.4, 1.2, -1.9), Vector3(0.0, 0.8, -0.1), 38.0],
	"ride": [&"ride", 0.1, Vector3(2.6, 1.2, -1.5), Vector3(0.0, 0.75, 0.0), 38.0],
	"bike": [&"ride_idle", 0.0, Vector3(3.0, 1.1, -0.3), Vector3(0.0, 0.8, 0.0), 38.0],
	"bike-back": [&"ride", 0.35, Vector3(-1.5, 1.5, 2.4), Vector3(0.0, 0.75, 0.0), 38.0],
	"game": [&"run", 0.22, FollowCamera.OFFSET, Vector3(0.0, 1.0, 0.0), 0.0],
	"ride-game": [&"ride", 0.1, FollowCamera.OFFSET, Vector3(0.0, 1.0, 0.0), 0.0],
}
## The faces (TamerFace), standing: the move whose look it is, and seconds into it. Each is seen like "face-front".
const FACES: Dictionary[String, Array] = {"face-smile": [&"wave", 0.8], "face-joy": [&"cheer", 0.3], "face-wow": [&"fall", 0.1],
	"face-worry": [&"watch", 0.1], "face-effort": [&"push", 0.1], "face-shut": [&"stretch", 1.2]}
const ON_BIKE: Array[String] = ["ride", "bike", "bike-back", "ride-game"]
## The shots with a ball in the right hand (the ball goes at half of the throw), how big it is (m)
## and where its middle sits from the wrist, in the hand at rest (palm inwards, fingers down).
const WITH_BALL: Array[String] = ["throw-back", "throw"]
const BALL_SIZE: float = 0.085
const BALL_AT: Vector3 = Vector3(-0.059, -0.078, -0.004)
const SETTLE_FRAMES: int = 6

var _screen: StoryScreen


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


## Hides everything drawn over or beside the kid that is not the world: the buttons, panels and
## touch controls, and the signs' floating words.
func _only_the_world() -> void:
	var world: Node = _screen.get_node("World")
	for layer: Node in root.find_children("*", "CanvasLayer", true, false):
		(layer as CanvasLayer).visible = false
	for node: Node in root.find_children("*", "Control", true, false):
		if not node.is_ancestor_of(world):
			(node as Control).visible = false
	for words: Node in world.find_children("*", "Label3D", true, false):
		(words as Label3D).visible = false


## The game's ball, held in the kid's right hand.
func _ball_in_hand(sk: Skeleton3D) -> Node3D:
	var hold := BoneAttachment3D.new()
	hold.bone_name = "hand.R"
	sk.add_child(hold)
	var ball: Node3D = ItemModel.make("tamer-ball", BALL_SIZE)
	LookToon.apply(ball)
	hold.add_child(ball)
	# The model stands on its bottom: lowered so BALL_AT is its middle.
	(ball.get_node(ItemModel.MODEL_NODE) as Node3D).position.y = -BALL_SIZE / 2.0
	# The place is told in the model's own axes; the attachment turns with the bone.
	var rest: Transform3D = sk.get_bone_global_rest(sk.find_bone("hand.R"))
	ball.position = rest.basis.inverse() * BALL_AT
	return ball


func _run() -> void:
	var out: String = _arg("--out-dir", "")
	if out.is_empty():
		push_error("usage: -- --out-dir <dir> [--time 0.5] [--only face,front]")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	var only: PackedStringArray = _arg("--only", ",".join(SHOTS.keys() + FACES.keys())).split(",")
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	_screen = current_scene as StoryScreen
	var day: DayCycle = _screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = fposmod(_arg("--time", "0.5").to_float(), 1.0)
	day.apply()
	var tamer: Tamer = _screen.tamer()
	tamer.place_at(TownLayout.START)
	var game_fov: float = _screen.camera().fov
	for n: int in 40:
		await process_frame
	# The model is posed by its own player from here: the game's blending is switched off.
	var player: AnimationPlayer = tamer.look().find_children("*", "AnimationPlayer", true, false)[0]
	for tree: Node in tamer.find_children("*", "AnimationTree", true, false):
		(tree as AnimationTree).active = false
	tamer.set_process(false)
	tamer.set_physics_process(false)
	var bike: Bike = tamer.find_children("*", "Bike", true, false)[0]
	var ball: Node3D = _ball_in_hand(tamer.look().find_child("Skeleton3D", true, false) as Skeleton3D)
	var pose := TamerPose.new(tamer.look().find_child("Skeleton3D", true, false) as Skeleton3D)
	var face := TamerFace.new(pose.skeleton())
	var camera := Camera3D.new()
	_screen.get_node("World").add_child(camera)
	camera.current = true
	for shot: String in only:
		var how: Array = SHOTS["face-front" if FACES.has(shot) else shot]
		if not player.has_animation(how[0]):
			print("no move %s, so no %s" % [how[0], shot])
			continue
		bike.set_shown(ON_BIKE.has(shot))
		if ON_BIKE.has(shot):
			var share: float = how[1]
			bike.turn_to(0.4, share * TAU if how[0] == &"ride" else Bike.IDLE_CRANK)
		ball.visible = WITH_BALL.has(shot)
		player.play(how[0])
		player.seek(player.get_animation(how[0]).length * float(how[1]), true)
		player.pause()
		var look: Array = FACES.get(shot, [how[0], player.current_animation_position])
		face.pose(look[0], look[1])
		pose.blink(0.0, face.shut())
		pose.shoulders()
		_only_the_world()
		var feet: Vector3 = tamer.drawn_position()
		camera.fov = game_fov if float(how[4]) == 0.0 else float(how[4])
		camera.look_at_from_position(feet + (how[2] as Vector3), feet + (how[3] as Vector3))
		for n: int in SETTLE_FRAMES:
			await process_frame
		await RenderingServer.frame_post_draw
		var path: String = out.path_join(shot + ".png")
		var err: Error = root.get_texture().get_image().save_png(path)
		print("saved " + path if err == OK else "could not save %s (%s)" % [path, error_string(err)])
	quit(0)
