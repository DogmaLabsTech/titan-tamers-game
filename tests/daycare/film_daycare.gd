extends SceneTree
## A short film of the Titan Daycare, played by the controller's own buttons with a made-up save (never the player's). From the
## repo root, one part at a time (they join with ffmpeg):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --display-driver x11 --rendering-driver opengl3 --rendering-method gl_compatibility \
##     --path . --resolution 1920x1080 --fixed-fps 60 --write-movie <dir>/walk.avi --script tests/daycare/film_daycare.gd -- --part walk
## (Movie Maker films in the project's own size; an override.cfg with [display] window/size/viewport_width=1920 and
## window/size/viewport_height=1080, in a copy of the repo, makes it 16:9.)
## Parts: walk (from the bridge to the door), leave (to the desk; a titan stays), home (later: it comes home grown and evolved).

const TOWN: String = "shellport"
const LV: String = '{"id": "%s", "uid": "%s", "nickname": "%s", "level": %d, "xp": %d}'

var screen: StoryScreen
var life: DaycareLife
var tamer: Tamer


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame


func _seconds(time: float) -> void:
	await _frames(roundi(time * 60.0))


func _press(button: JoyButton) -> void:
	for down: bool in [true, false]:
		var event := InputEventJoypadButton.new()
		event.button_index = button
		event.pressed = down
		Input.parse_input_event(event)
		await _frames(5)


func _save(later: bool) -> String:
	var team: Array[String] = [LV % ["tsunamaw", "f0", "", 19, 0], LV % ["bubbo", "f2", "Bloop", 6, 20], LV % ["zaplet", "f3", "", 9, 60]]
	var toast: String = LV % ["cinderpup", "f1", "Toast", 8, 40]
	var there: String = ""
	if later:
		there = ', "daycare": {"titans": [{"fighter": %s, "xp": 810}]}' % toast
	else:
		team.insert(1, toast)
	return '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Bloop"}], "fighters": [%s], "coins": 250, "balls": 5, "badges": ["first"]%s}' % [", ".join(team), there]


func _run() -> void:
	var part: String = _arg("--part", "walk")
	var file: String = "user://tests/film-daycare-%s/save.json" % part
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var save: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	save.store_string(_save(part == "home"))
	save.close()
	GameSave.of(root).use_file(file)
	var black := CanvasLayer.new()
	black.layer = 100
	var cover := ColorRect.new()
	cover.color = Color.BLACK
	cover.set_anchors_preset(Control.PRESET_FULL_RECT)
	black.add_child(cover)
	root.content_scale_size = Vector2i(1366, 1024)  # The game's own size, whatever override.cfg makes the film's.
	root.add_child(black)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	RenderingServer.render_loop_enabled = false
	await router.go("story")
	screen = current_scene as StoryScreen
	life = screen.get_node("DaycareLife") as DaycareLife
	tamer = screen.tamer()
	(screen.get_node("PlaceTravel") as PlaceTravel).go_now(TOWN)
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = 0.42
	day.apply()
	life.shows = true
	await _press(JOY_BUTTON_LEFT_SHOULDER)  # The controller is what is used: its own marks show.
	if part == "walk":
		tamer.place_at(PlaceMaps.world(TOWN, Vector2(0.4, 11.2)), deg_to_rad(-100.0))
	else:
		life.doors.start_inside(DaycareRoom.NAME, BuildingDoors.room_arrival(DaycareRoom.NAME), 0.0)
	screen.camera().snap()
	await _seconds(1.0)
	RenderingServer.render_loop_enabled = true
	await _frames(20)
	print("FILM FROM %d" % Engine.get_frames_drawn())
	var fade: Tween = create_tween()
	fade.tween_property(cover, "color:a", 0.0, 0.5)
	await call("_" + part)
	print("FILM TO %d" % Engine.get_frames_drawn())
	DirAccess.remove_absolute(file)
	quit()


func _go(spots: Array[Vector3], push: float = 1.0) -> void:
	for spot: Vector3 in spots:
		for k: int in 600:
			var gap := Vector2(spot.x - tamer.global_position.x, spot.z - tamer.global_position.z)
			if gap.length() < 0.35:
				break
			tamer.held = true
			tamer.held_push = gap.normalized() * push
			await physics_frame
	tamer.held_push = Vector2.ZERO
	tamer.held = false


func _walk() -> void:
	await _seconds(0.8)
	var houses: HouseLife = (screen.get_node("PlaceTravel") as PlaceTravel).place.houses
	var step: Vector3 = life.doors.step_out_of(houses.buildings.find("daycare"))[0]
	await _go([PlaceMaps.world(TOWN, Vector2(2.2, 13.8)), PlaceMaps.world(TOWN, Vector2(5.0, 13.9)), step + Vector3(-1.2, 0.0, 0.0)] as Array[Vector3], 0.7)
	for k: int in 200:
		if life.doors.trip != BuildingDoors.Trip.OUTSIDE:
			break
		tamer.held = true
		tamer.held_push = Vector2(0.6, 0.0)
		await physics_frame
	tamer.held_push = Vector2.ZERO
	for k: int in 200:
		if life.doors.trip == BuildingDoors.Trip.INSIDE:
			break
		await physics_frame
	tamer.held = false
	await _seconds(0.3)


func _desk() -> void:
	var spot: Vector3 = (life.room.find_child("Counter", true, false) as Node3D).global_position
	await _go([spot] as Array[Vector3], 0.7)
	tamer.held = true
	tamer.held_push = Vector2(0.0, -0.4)  # Turns to Posy.
	await _seconds(0.25)
	tamer.held_push = Vector2.ZERO
	tamer.held = false
	await _seconds(0.9)


func _leave() -> void:
	await _seconds(1.0)
	await _desk()
	await _press(JOY_BUTTON_A)
	await _seconds(2.6)
	await _press(JOY_BUTTON_A)
	await _seconds(1.6)
	await _press(JOY_BUTTON_DPAD_RIGHT)
	await _seconds(0.9)
	await _press(JOY_BUTTON_A)
	await _seconds(3.0)
	await _press(JOY_BUTTON_B)
	await _seconds(0.5)
	await _go([life.room.global_position + Vector3(-0.6, 0.0, 1.6)] as Array[Vector3], 0.6)
	tamer.place_at(tamer.global_position, 0.3)
	await _seconds(2.4)


func _home() -> void:
	await _desk()
	await _press(JOY_BUTTON_A)
	await _seconds(3.0)
	await _press(JOY_BUTTON_A)
	await _seconds(2.4)
	await _press(JOY_BUTTON_A)
	await _seconds(3.0)
	await _press(JOY_BUTTON_A)
	while life.panel == null or not life.panel.visible or life.panel.view != DaycarePanel.View.HOME:
		await process_frame
	await _seconds(4.0)
	await _press(JOY_BUTTON_A)
	await _seconds(0.8)
	await _press(JOY_BUTTON_B)
	await _seconds(1.2)
