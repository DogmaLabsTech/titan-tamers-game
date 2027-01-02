extends SceneTree
## Stills of the Titan Daycare, from the game itself with a made-up save (never the player's), to look at. From the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --display-driver x11 --rendering-driver opengl3 --audio-driver Dummy --path . \
##     --script tests/daycare/capture_daycare.gd -- --out <folder> [--size 1366x1024] [--time 0.5] [--shots landing,path,room,...]
## Shots: landing, path, back, night (outside), door, room, desk (inside), beds, choose, ask, poor, postcard, home, empty (the counter).

const LV: String = '{"id": "%s", "uid": "%s", "nickname": "%s", "level": %d, "xp": %d}'
const OUTSIDE: Dictionary[String, Vector3] = {"landing": Vector3(0.0, 12.5, -75.0), "path": Vector3(5.0, 10.2, -140.0),
	"back": Vector3(13.6, 10.6, 130.0), "door": Vector3(6.3, 13.85, -90.0), "north": Vector3(0.6, 6.0, -145.0)}

var screen: StoryScreen
var out: String = "/tmp/daycare"


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame


static func save_text(coins: int = 72) -> String:
	var team: Array[String] = [LV % ["blazehound", "f0", "", 15, 0], LV % ["bubbo", "f1", "Bloop", 6, 20], LV % ["zaplet", "f2", "", 9, 60], LV % ["mossling", "f3", "", 4, 0],
		LV % ["pebblump", "f4", "Rocky", 8, 0], LV % ["gustling", "f5", "", 7, 10], LV % ["frostnip", "f6", "", 5, 0]]
	var guests: Array[String] = ['{"fighter": %s, "xp": 330}' % (LV % ["cinderpup", "g0", "Toast", 8, 20]), '{"fighter": %s, "xp": 640}' % (LV % ["vinelet", "g1", "", 9, 0])]
	return '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Bloop"}], "fighters": [%s], "coins": %d, "badges": ["first"], "daycare": {"titans": [%s]}}' % [", ".join(team), coins, ", ".join(guests)]


func _run() -> void:
	out = _arg("--out", out)
	DirAccess.make_dir_recursive_absolute(out)
	var parts: PackedStringArray = _arg("--size", "1366x1024").split("x")
	var size := Vector2i(int(parts[0]), int(parts[1]))
	DisplayServer.window_set_size(size)
	root.size = size
	var file: String = "user://tests/capture-daycare-%d/save.json" % OS.get_process_id()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var save: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	save.store_string(save_text())
	save.close()
	GameSave.of(root).use_file(file)
	RenderingServer.render_loop_enabled = false
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	screen = current_scene as StoryScreen
	var travel: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
	travel.go_now("shellport")
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = float(_arg("--time", "0.5"))
	day.apply()
	for shot: String in _arg("--shots", "landing,path,door,room,desk,beds,choose,ask,home").split(","):
		await _take(shot)
	DirAccess.remove_absolute(file)
	quit()


func _take(shot: String) -> void:
	var life: DaycareLife = screen.get_node("DaycareLife") as DaycareLife
	var tamer: Tamer = screen.tamer()
	if OUTSIDE.has(shot):
		var at: Vector3 = OUTSIDE[shot]
		tamer.place_at(PlaceMaps.world("shellport", Vector2(at.x, at.y)), deg_to_rad(at.z))
		screen.camera().snap()
		await _frames(30)
	else:
		if not life.doors.is_inside():
			life.doors.start_inside("daycare", BuildingDoors.room_arrival("daycare"), 0.0)
			await _frames(20)
		if shot != "room":
			tamer.place_at(BuildingList.room_origin("daycare") + Vector3(-3.3, 0.0, 1.75), 0.0)
			screen.camera().snap()
			await _frames(20)
		if not ["room", "desk"].has(shot) and life.panel == null:
			life.shows = false
			life.open()
		await _frames(4)
		match shot:
			"beds", "empty":
				life.panel.show_beds()
			"choose":
				life.panel.show_choose()
			"ask":
				life.panel._on_guest("g0")
			"poor":
				life.party.coins = 24
				life.panel._on_guest("g1")
			"postcard", "home":
				life.party.coins = 172
				if life.panel.view != DaycarePanel.View.POSTCARD:
					life.panel._on_guest("g1")
					life.panel._take_home()
				if shot == "home":
					life.panel.step_back()
		RenderingServer.render_loop_enabled = true  # The faces on the cards are photographed.
		await _frames(45)
	RenderingServer.render_loop_enabled = true
	await _frames(3)
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/%s.png" % [out, shot])
	print("shot %s %d" % [shot, Time.get_ticks_msec()])
	RenderingServer.render_loop_enabled = false
