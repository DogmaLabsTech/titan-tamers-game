extends SceneTree
## The kid walking about the look test (scenes/titans/look_test.tscn), for a
## video: standing in idle, the start step, one lap of a loop in front of Diamondknite at a
## walk, then idle again. The walk is put at the point of its cycle the ground covered says (as
## Story Mode does: Tamer.WALK_STRIDE), so the feet stay where they land. Not a test (the check does
## not run it); run it on a hidden screen, from the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 --resolution 1920x1080 \
##     --fixed-fps 30 --write-movie <dir>/frame.png --script tests/titans/walk_look_test.gd
## then: ffmpeg -framerate 30 -i <dir>/frame%08d.png -c:v libx264 -pix_fmt yuv420p -crf 18 walk.mp4

const SCENE: String = "res://scenes/titans/look_test.tscn"
## The loop: an ellipse this wide and deep (metres, half sizes), its near edge just left of the kid's spot,
## going away from the camera and to the left of Diamondknite (clear of the titan).
const LOOP: Vector2 = Vector2(0.75, 0.85)
## Where the loop's middle is, from the kid's spot (x to the left, away from the titan).
const LOOP_SHIFT: Vector3 = Vector3(-0.2, 0.0, -0.85)
## The angle (radians) on the ellipse of the kid's spot: its near edge.
const NEAR: float = PI * 0.5
## Seconds standing before and after, and how fast it gets going (m/s², to the walking speed).
const STAND_BEFORE: float = 1.5
const STAND_AFTER: float = 2.5
const SPEED_UP: float = 2.6
## Seconds the walk takes to ease into idle at the end.
const SETTLE: float = 0.35
const FPS: float = 30.0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var look: LookTest = (load(SCENE) as PackedScene).instantiate() as LookTest
	root.add_child(look)
	var tamer: Node3D = look.get_node("Tamer") as Node3D
	var player: AnimationPlayer = look.tamer_player()
	var home: Vector3 = tamer.position
	var centre: Vector3 = home + LOOP_SHIFT
	var lap: float = _ellipse_length()
	var dt: float = 1.0 / FPS
	_place(tamer, centre, 0.0)
	player.play(&"idle")
	for i: int in int(STAND_BEFORE * FPS):
		await process_frame
	# Getting going: the start step by the ground covered, then the walk by its phase.
	var went: float = 0.0
	var speed: float = 0.0
	player.play(&"start", 0.05)
	player.pause()
	while went < lap:
		speed = minf(speed + SPEED_UP * dt, Tamer.WALK_SPEED)
		went = minf(went + speed * dt, lap)
		_place(tamer, centre, went / lap)
		if went < Tamer.START_DISTANCE:
			player.seek(went / (Tamer.START_DISTANCE * Tamer.START_OVER) * player.current_animation_length, true)
		else:
			if player.current_animation != &"walk":
				player.play(&"walk", 0.0)
				player.pause()
			var phase: float = fposmod(Tamer.START_PHASE + (went - Tamer.START_DISTANCE) / Tamer.WALK_STRIDE, 1.0)
			player.seek(phase * player.current_animation_length, true)
		await process_frame
	player.play(&"idle", SETTLE)
	for i: int in int(STAND_AFTER * FPS):
		await process_frame
	quit()


## The kid on the loop at `share` of a lap (0 its own spot, going round to the left), facing along it.
func _place(tamer: Node3D, centre: Vector3, share: float) -> void:
	var a: float = NEAR - TAU * _angle_at(share)
	var at := Vector3(LOOP.x * cos(a), 0.0, LOOP.y * sin(a))
	var along := Vector3(-LOOP.x * sin(a), 0.0, LOOP.y * cos(a)) * -1.0
	tamer.position = centre + at
	# The model faces -z.
	tamer.rotation.y = atan2(-along.x, -along.z)


## The ellipse's angle share (0 to 1) at `share` of its length (so the kid goes at an even speed).
func _angle_at(share: float) -> float:
	var want: float = share * _ellipse_length()
	var steps: int = 720
	var went: float = 0.0
	var before := Vector2(LOOP.x * cos(NEAR), LOOP.y * sin(NEAR))
	for i: int in range(1, steps + 1):
		var a: float = NEAR - TAU * i / steps
		var now := Vector2(LOOP.x * cos(a), LOOP.y * sin(a))
		var piece: float = before.distance_to(now)
		if went + piece >= want:
			return (i - 1 + (want - went) / maxf(piece, 1e-6)) / steps
		went += piece
		before = now
	return 1.0


func _ellipse_length() -> float:
	var steps: int = 720
	var total: float = 0.0
	var before := Vector2(LOOP.x * cos(NEAR), LOOP.y * sin(NEAR))
	for i: int in range(1, steps + 1):
		var a: float = NEAR - TAU * i / steps
		var now := Vector2(LOOP.x * cos(a), LOOP.y * sin(a))
		total += before.distance_to(now)
		before = now
	return total
