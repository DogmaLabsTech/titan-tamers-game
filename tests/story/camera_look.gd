extends SceneTree
## Pictures and numbers for comparing Story Mode's cameras (FollowCamera.style: the high one, and ShoulderRig's framings
## a, b and c). Not a test (the check does not run it); run it on a hidden screen, never on the real desktop, on the
## project's own (Mobile) renderer, from the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --audio-driver Dummy --resolution 1920x1080 --fixed-fps 60 --script tests/story/camera_look.gd -- \
##     --mode <compare|round|moments|edges|film> --out <folder> [--camera=<high|a|b|c>] [--place <id>] [--only <name,name>]
## compare: one still per spot of SPOTS, from the camera asked for (or each of --cameras high,a,b,c): <out>/<spot>-<camera>.jpg.
## round:   in one place (hearthfield or a PlaceMaps id, or "rooms") stands at spots all over it and looks TURNS ways
##          from each: <out>/<place>-<spot>-<turn>.jpg, and one JSON line per look ("LOOK {...}": draw calls, triangles,
##          the GPU's time, how far back the camera got), with one line of the high camera from each spot beside them.
## moments: a talk outdoors and at a counter, coming out of a door, the back against a wall, a person and a wild titan
##          close by, an evening: <out>/moment-<name>-<camera>.jpg.
## edges:   each side of a place's town and of its wild area, from 2.5 m before what stops the tamer there, looking
##          out: <out>/edge-<place>-<side>.jpg and a LOOK line each.
## film:    a walk and a turn round the town of --place, or --scene <room|talk|bike>: into the shop, a talk with someone,
##          a ride, all in Hearthfield (add --write-movie <dir>/f.png --fixed-fps 30 for the frames).
## A made-up save in user://tests/, never the player's.

const SAVE: String = '{"version": 1, "titans": [], "badges": ["first", "tide", "ember", "gale"]}'
const TURNS: int = 8
const SETTLE: int = 14
const MEASURED: int = 10
## Spots of Hearthfield to look round from: [name, feet (x, z)].
const HOME_SPOTS: Array[Array] = [
	["start", Vector2(0.0, 5.0)], ["south", Vector2(0.0, 11.2)], ["southwest", Vector2(-10.5, 11.2)],
	["southeast", Vector2(11.0, 11.2)], ["cross", Vector2(0.0, -1.0)], ["west", Vector2(-12.0, -1.0)],
	["east", Vector2(12.0, -1.0)], ["gate", Vector2(0.0, -14.5)], ["wild-south", Vector2(0.0, -24.0)],
	["wild-west", Vector2(-13.0, -30.0)], ["bridge", Vector2(-2.5, -33.0)], ["pond", Vector2(12.5, -33.0)],
	["wild-north", Vector2(-6.0, -48.0)], ["wild-northeast", Vector2(12.0, -50.0)],
]
## The stills to compare: [name, place, feet from the place's middle, which way it faces (degrees), hour, room].
const SPOTS: Array[Array] = [
	["street", "hearthfield", Vector2(0.0, 9.0), 0.0, 0.5, ""],
	["town", "galecrest", Vector2(0.0, 8.0), 0.0, 0.5, ""],
	["town2", "cinder-hollow", Vector2(0.0, 8.0), 0.0, 0.5, ""],
	["grass", "hearthfield", Vector2(-6.0, -27.0), 30.0, 0.4, ""],
	["bike", "hearthfield", Vector2(0.0, 10.0), 0.0, 0.5, ""],
	["room", "hearthfield", Vector2(0.0, 1.6), 0.0, 0.5, "shop"],
	["night", "hearthfield", Vector2(0.0, 9.0), 0.0, 0.0, ""],
]
## The film: [actions held, seconds, right stick].
const FILM: Array[Array] = [
	[[], 0.7, Vector2.ZERO],
	[[&"story_move_up", &"story_walk"], 2.2, Vector2.ZERO],
	[[&"story_move_up"], 0.75, Vector2.ZERO],
	[[&"story_move_up"], 0.62, Vector2(1.0, 0.0)],
	[[&"story_move_up"], 2.0, Vector2.ZERO],
	[[], 4.4, Vector2(0.75, 0.0)],
	[[&"story_move_up", &"story_move_left"], 1.0, Vector2.ZERO],
	[[&"story_move_down"], 2.6, Vector2.ZERO],
	[[], 0.8, Vector2.ZERO],
]
## The same for --scene room and bike.
const FILM_ROOM: Array[Array] = [
	[[], 0.8, Vector2.ZERO],
	[[&"story_move_up", &"story_walk"], 1.0, Vector2.ZERO],
	[[], 1.6, Vector2(0.7, 0.0)],
	[[], 2.6, Vector2(-0.8, 0.0)],
	[[], 1.0, Vector2(0.0, -0.6)],
	[[&"story_move_down"], 0.6, Vector2.ZERO],
	[[], 1.0, Vector2.ZERO],
]
const FILM_BIKE: Array[Array] = [
	[[], 1.4, Vector2.ZERO],
	[[&"story_move_up"], 1.6, Vector2.ZERO],
	[[&"story_move_up"], 0.7, Vector2(0.9, 0.0)],
	[[&"story_move_up"], 1.2, Vector2.ZERO],
	[[&"story_move_up"], 1.2, Vector2(-0.9, 0.0)],
	[[], 1.5, Vector2.ZERO],
]

var out: String = ""
var screen: StoryScreen


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	out = _arg("--out", "")
	if out.is_empty():
		push_error("camera_look: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	var file: String = "user://tests/camera-look-%d.json" % OS.get_process_id()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var save: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	save.store_string(SAVE)
	save.close()
	GameSave.of(root).use_file(file)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	screen = current_scene as StoryScreen
	StoryControls.ensure_actions()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	await _frames(30)
	match _arg("--mode", "compare"):
		"compare":
			for style: String in _arg("--cameras", screen.camera().style).split(","):
				screen.camera().set_style(style)
				await _compare()
		"round":
			await _round(_arg("--place", GamePlaces.HEARTHFIELD))
		"moments":
			await _moments()
		"film":
			await _film()
		"edges":
			await _edges(_arg("--place", GamePlaces.HEARTHFIELD))
	DirAccess.remove_absolute(file)
	quit(0)


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame


func _wanted(name: String) -> bool:
	var only: String = _arg("--only", "")
	return only.is_empty() or name in only.split(",", false)


func _hour(at: float) -> void:
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = at
	day.apply()


func _go(place: String) -> void:
	var travel: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
	if travel.area != place:
		travel.go_now(place)
		await _frames(20)


func _feet(place: String, at: Vector2) -> Vector3:
	if place == GamePlaces.HEARTHFIELD:
		return Vector3(at.x, WildLayout.floor_height(at.x, at.y), at.y)
	return PlaceMaps.world(place, at)


func _save(name: String) -> void:
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var path: String = "%s/%s.jpg" % [out, name]
	if image.save_jpg(path, 0.9) != OK:
		push_error("camera_look: could not save " + path)


func _compare() -> void:
	var camera: FollowCamera = screen.camera()
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	for spot: Array in SPOTS:
		if not _wanted(spot[0]):
			continue
		await _go(spot[1])
		_hour(spot[4])
		var yaw: float = deg_to_rad(float(spot[3]))
		var room: String = spot[5]
		if room.is_empty():
			screen.tamer().place_at(_feet(spot[1], spot[2]), yaw)
			camera.snap()
		else:
			var at: Vector2 = spot[2]
			doors.start_inside(room, BuildingList.room_origin(room) + Vector3(at.x, 0.0, at.y), yaw)
		await _frames(40)
		if spot[0] == "bike":
			_ask_to_ride()
			await _frames(50)
			Input.action_press(StoryControls.UP)
			await _frames(130)
		await _save("%s-%s" % [spot[0], camera.style])
		if spot[0] == "bike":
			Input.action_release(StoryControls.UP)
			await _frames(10)
		if not room.is_empty():
			doors._back_in_town()
			screen.tamer().back_to_start()


func _ask_to_ride() -> void:
	var ask := InputEventAction.new()
	ask.action = StoryControls.RIDE
	ask.pressed = true
	Input.parse_input_event(ask)


## The spots to look round from in `place`.
func _spots(place: String) -> Array[Array]:
	if place == GamePlaces.HEARTHFIELD:
		return HOME_SPOTS
	var data: Dictionary = PlaceMaps.of(place)
	var spots: Array[Array] = [["start", PlaceMaps.START], ["southwest", Vector2(-11.5, 10.0)], ["southeast", Vector2(11.5, 10.0)],
		["cross", Vector2(0.0, -1.0)], ["west", Vector2(-12.5, -1.0)], ["east", Vector2(12.5, -1.0)]]
	var path: Array = data["wild_path"]
	for i: int in path.size():
		spots.append(["path%d" % i, path[i]])
	for i: int in (data["homes"] as Array).size():
		if i % 2 == 1:
			spots.append(["home%d" % i, data["homes"][i]])
	return spots


func _round(place: String) -> void:
	_hour(float(_arg("--time", "0.5")))
	if place == "rooms":
		await _round_rooms()
		return
	await _go(place)
	for spot: Array in _spots(place):
		if not _wanted(spot[0]):
			continue
		await _look_round(place, spot[0], func() -> void:
			screen.tamer().place_at(_feet(place, spot[1]))
			screen.camera().snap(), TURNS, TAU)


func _round_rooms() -> void:
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	for name: String in BuildingList.NAMES:
		var half: Vector2 = BuildingList.room_size(name) / 2.0
		for spot: Array in [["door", BuildingDoors.room_arrival(name) - BuildingList.room_origin(name)], ["middle", Vector3(0.0, 0.0, half.y * 0.3)]]:
			if _wanted(name):
				await _look_round(name, spot[0], func() -> void:
					doors.start_inside(name, BuildingList.room_origin(name) + (spot[1] as Vector3), 0.0), 5, 0.0)


## Stands the tamer with `stand` and looks `turns` ways: all the way round, or (`whole` 0) from one end of a room's
## turn to the other.
func _look_round(place: String, spot: String, stand: Callable, turns: int, whole: float) -> void:
	var camera: FollowCamera = screen.camera()
	var mine: String = camera.style
	camera.set_style(FollowCamera.HIGH)
	stand.call()
	await _frames(SETTLE)
	print("LOOK " + JSON.stringify(await _measured(place, spot, -1)))
	camera.set_style(mine)
	if camera.rig == null:
		return
	stand.call()
	for turn: int in turns:
		var towards: float = whole * turn / turns if whole > 0.0 else lerpf(ShoulderRig.ROOM_YAW, -ShoulderRig.ROOM_YAW, float(turn) / (turns - 1))
		camera.rig.look(towards)
		await _frames(SETTLE * 2)
		print("LOOK " + JSON.stringify(await _measured(place, spot, turn)))
		await _save("%s-%s-%d" % [place, spot, turn])


## Walks out from the middle in a few lanes per side and stands before the farthest thing that stops the tamer.
func _edges(place: String) -> void:
	_hour(0.5)
	await _go(place)
	var town := Vector2(0.0, -1.0)
	var wild := Vector2(-2.5, -36.0) if place == GamePlaces.HEARTHFIELD else Vector2(0.0, -36.0)
	for side: Array in [["town-west", town, Vector2.LEFT], ["town-south", town, Vector2.DOWN], ["town-east", town, Vector2.RIGHT],
			["wild-west", wild, Vector2.LEFT], ["wild-north", wild, Vector2.UP], ["wild-east", wild, Vector2.RIGHT]]:
		if not _wanted(side[0]):
			continue
		var way: Vector2 = side[2]
		var best := Vector2.ZERO
		var far: float = 0.0
		for lane: int in [0, -3, 3, -6, 6, -9, 9]:
			var from: Vector2 = side[1] + way.orthogonal() * lane
			var hit: float = _open_way(place, from, way)
			if hit > far + 0.5:
				far = hit
				best = from + way * maxf(hit - 2.5, 0.0)
		var yaw: float = atan2(-way.x, -way.y)
		screen.tamer().place_at(_feet(place, best), yaw)
		screen.camera().snap()
		if screen.camera().rig != null:
			screen.camera().rig.look(yaw)
		await _frames(SETTLE * 2)
		print("LOOK " + JSON.stringify(await _measured(place, side[0], 0)))
		await _save("edge-%s-%s" % [place, side[0]])


## How far (m, at most 40) a ray at knee height goes from `from` along `way`.
func _open_way(place: String, from: Vector2, way: Vector2) -> float:
	var start: Vector3 = _feet(place, from) + Vector3(0.0, 0.5, 0.0)
	var on := Vector3(way.x, 0.0, way.y)
	var query := PhysicsRayQueryParameters3D.create(start, start + on * 40.0, screen.tamer().collision_mask, [screen.tamer().get_rid()])
	query.hit_from_inside = true
	var hit: Dictionary = screen.tamer().get_world_3d().direct_space_state.intersect_ray(query)
	return 40.0 if hit.is_empty() else (hit["position"] as Vector3 - start).length()


func _measured(place: String, spot: String, turn: int) -> Dictionary:
	var gpu: PackedFloat64Array = []
	var cpu: PackedFloat64Array = []
	var draws: int = 0
	var triangles: int = 0
	for i: int in MEASURED:
		await process_frame
		var view: RID = root.get_viewport_rid()
		gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
		cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(view))
		draws = maxi(draws, int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
		triangles = maxi(triangles, int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))
	gpu.sort()
	cpu.sort()
	var camera: FollowCamera = screen.camera()
	return {"place": place, "spot": spot, "turn": turn, "camera": camera.style, "draws": draws, "triangles": triangles,
		"gpu_ms": snappedf(gpu[MEASURED / 2], 0.01), "cpu_ms": snappedf(cpu[MEASURED / 2], 0.01),
		"open": snappedf(camera.rig.open_share(), 0.01) if camera.rig != null else 1.0}


func _moments() -> void:
	var camera: FollowCamera = screen.camera()
	var tamer: Tamer = screen.tamer()
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	_hour(0.5)
	var other: StoryFigure = StoryFigure.make("someone", "grandpa", Color(0.5, 0.7, 1.0))
	screen.get_node("World").add_child(other)
	var box := TalkBox.new()
	root.add_child(box)
	camera.talk_box = box
	if _wanted("talk"):
		tamer.place_at(Vector3(0.0, 0.0, 3.0))
		camera.snap()
		other.stand_at(Vector2(0.4, 1.6))
		other.face(tamer.global_position)
		other.talk(true)
		box.say([{"who": "Grandpa", "text": "Your titan looks strong. Did you know they grow when they win?"}] as Array[Dictionary])
		camera.talk_with = other
		await _frames(150)
		await _save("moment-talk-" + camera.style)
		camera.talk_with = null
		box.advance()
		box.advance()
	if _wanted("counter"):
		var doors_in: BuildingDoors = screen.get_node("Doors") as BuildingDoors
		var keeper: Node3D = (screen.get_node("RoomLife") as RoomLife).keeper_of("shop")
		doors_in.start_inside("shop", (screen.get_node("RoomLife") as RoomLife).counter_spot("shop"), 0.0)
		await _frames(20)
		camera.talk_with = keeper
		await _frames(150)
		await _save("moment-counter-" + camera.style)
		camera.talk_with = null
		doors_in._back_in_town()
	if _wanted("near"):
		other.stand_at(Vector2(0.9, 5.2))
		tamer.place_at(Vector3(0.0, 0.0, 3.0))
		camera.snap()
		await _frames(60)
		await _save("moment-near-" + camera.style)
	other.queue_free()
	if _wanted("doorstep"):
		var step: Array = doors.step_out_of(0)
		tamer.place_at(step[0], step[1])
		camera.snap()
		await _frames(60)
		await _save("moment-doorstep-" + camera.style)
	if _wanted("wall"):
		tamer.place_at(Vector3(-8.0, 0.0, 8.6), 0.0)
		camera.snap()
		if camera.rig != null:
			camera.rig.look(PI)
		await _frames(90)
		await _save("moment-wall-" + camera.style)
	if _wanted("titan"):
		var wild: WildLife = (screen.get_node("BattleLife") as BattleLife).wild
		if not wild.wanderers.is_empty():
			wild.set_physics_process(false)
			var figure: Node3D = wild.wanderers[0]["node"]
			tamer.place_at(figure.global_position + Vector3(-0.7, 0.3, 1.8))
			camera.snap()
			await _frames(60)
			await _save("moment-titan-" + camera.style)
	if _wanted("evening"):
		_hour(0.78)
		tamer.place_at(_feet(GamePlaces.HEARTHFIELD, Vector2(0.0, -24.0)))
		camera.snap()
		if camera.rig != null:
			camera.rig.look(PI * 0.6)
		await _frames(60)
		await _save("moment-evening-" + camera.style)
	box.queue_free()


func _film() -> void:
	_hour(0.5)
	# The room, the talk and the ride are Hearthfield's, whatever --place says.
	if _arg("--scene", "walk") == "walk":
		await _go(_arg("--place", GamePlaces.HEARTHFIELD))
	var camera: FollowCamera = screen.camera()
	camera.snap()
	var legs: Array[Array] = FILM
	match _arg("--scene", "walk"):
		"room":
			(screen.get_node("Doors") as BuildingDoors).start_inside("shop", BuildingDoors.room_arrival("shop"), 0.0)
			legs = FILM_ROOM
		"bike":
			screen.tamer().place_at(_feet(GamePlaces.HEARTHFIELD, Vector2(0.0, 12.0)))
			camera.snap()
			_ask_to_ride()
			legs = FILM_BIKE
		"talk":
			await _film_talk()
			return
	for leg: Array in legs:
		for action: StringName in leg[0]:
			Input.action_press(action)
		var push: Vector2 = leg[2]
		var left: float = leg[1]
		while left > 0.0:
			await process_frame
			var delta: float = root.get_process_delta_time()
			left -= delta
			# What the right stick does (no controller is connected here).
			if camera.rig != null:
				camera.rig.turn_by(push * push.length() * ShoulderRig.STICK_SPEED * delta / ShoulderRig.DRAG_TURN)
		for action: StringName in leg[0]:
			Input.action_release(action)


## Someone in the street says two lines, then the view goes back to how it was.
func _film_talk() -> void:
	var camera: FollowCamera = screen.camera()
	var tamer: Tamer = screen.tamer()
	var other: StoryFigure = StoryFigure.make("someone", "grandpa", Color(0.5, 0.7, 1.0))
	screen.get_node("World").add_child(other)
	other.stand_at(Vector2(0.4, 1.6))
	tamer.place_at(Vector3(0.0, 0.0, 3.0))
	camera.snap()
	await _frames(30)
	other.face(tamer.global_position)
	other.talk(true)
	tamer.held = true
	camera.talk_with = other
	# StoryLife, which owns the game's own box, does not run in scripts.
	camera.talk_box = TalkBox.new()
	screen.add_child(camera.talk_box)
	camera.talk_box.say([{"who": "Grandpa", "text": "Your titan looks strong."}, {"who": "Grandpa", "text": "Did you know they grow when they win?"}] as Array[Dictionary])
	for line: int in 2:
		await _frames(100)
		if camera.talk_box.typing():
			camera.talk_box.advance()
		camera.talk_box.advance()
	camera.talk_with = null
	other.talk(false)
	tamer.held = false
	await _frames(60)
	other.queue_free()
