extends StarGateKit
## Stills of what moves and the soft patch on the ground under it (SoftPatches), from the game's own low camera, on a
## made-up save. Not part of tests/check.sh. It uses nothing of SoftPatches, so it runs without
## them too. From the repo root:
##   xvfb-run -a -s "-screen 0 1280x720x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --fixed-fps 30 --script tests/story/capture_patches.gd -- \
##     --out <folder> [--shots walk,bike] [--times noon,night] [--size 1280x720] [--profile]
## Files: <out>/<shot>-<time>.png. --profile prints each shot's draw calls, triangles and frame time as well.

const TIMES: Dictionary[String, float] = {"dawn": 0.27, "noon": 0.5, "dusk": 0.73, "night": 0.92}
## Each shot: [place, where the tamer stands (x, z from the place's middle), the camera's turn (degrees), how far it looks
## down, what else].
const SHOTS: Dictionary[String, Array] = {
	"walk": [GamePlaces.HEARTHFIELD, Vector2(0.0, 6.0), 0.0, 16.0, ""],
	"bike": [GamePlaces.HEARTHFIELD, Vector2(0.0, 6.0), 60.0, 14.0, "ride"],
	"people": [GamePlaces.HEARTHFIELD, Vector2(-7.6, 2.4), -20.0, 14.0, ""],
	"street": [GamePlaces.HEARTHFIELD, Vector2(0.0, 14.0), 0.0, 6.0, ""],
	"trainer": [GamePlaces.HEARTHFIELD, Vector2(2.2, -23.4), -20.0, 12.0, ""],
	"slope": [GamePlaces.HEARTHFIELD, Vector2(-9.5, -30.0), 30.0, 14.0, ""],
	"wild": [GamePlaces.HEARTHFIELD, Vector2(1.7, -39.4), 26.0, 14.0, "wild"],
	"deer": [GamePlaces.HEARTHFIELD, Vector2.INF, 0.0, 10.0, "deer"],
	"pigeons": [GamePlaces.HEARTHFIELD, Vector2(-4.4, 2.8), 0.0, 16.0, "pigeons"],
	"shop": [GamePlaces.HEARTHFIELD, Vector2.INF, 0.0, 12.0, "shop"],
	"villain": [GamePlaces.HEARTHFIELD, Vector2(0.0, 7.0), 0.0, 16.0, "villain"],
	"shellport": ["shellport", Vector2(-2.6, -1.4), 20.0, 12.0, ""],
	"summit": ["starfall-summit", Vector2(3.4, 10.6), -30.0, 12.0, ""],
	"hollow": [HOLLOW, Vector2(-1.6, -2.4), 20.0, 12.0, ""],
	"shelf": [SHELF, Vector2(-1.6, -1.6), 20.0, 14.0, ""],
	"garden": [GARDEN, Vector2(-1.6, -1.0), 20.0, 14.0, ""],
	"deep": [DEEP, Vector2(-5.0, -3.4), 0.0, 16.0, ""],
	"gate": [GamePlaces.HEARTHFIELD, Vector2(-7.6, -50.6), 20.0, 16.0, ""],
}
## What opens the last star gate, everybody met.
const GARDEN_OPEN: Array[String] = ["gate_told", "hollow_found", "wick_met", "hollow_lit", "hollow_prize", "cove_told", "cove_found", "ebb_met", "cove_dry", "cove_prize",
		"shelf_told", "shelf_found", "nim_met", "shelf_awake", "shelf_prize", "deep_told", "deep_found", "garnet_met", "deep_calm", "deep_prize", "garden_told", "garden_found", "twyla_met"]


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func run() -> void:
	RenderingServer.render_loop_enabled = false
	var out: String = _arg("--out", ProjectSettings.globalize_path("user://captures/patches"))
	DirAccess.make_dir_recursive_absolute(out)
	var parts: PackedStringArray = _arg("--size", "1280x720").split("x")
	DisplayServer.window_set_size(Vector2i(int(parts[0]), int(parts[1])))
	root.size = Vector2i(int(parts[0]), int(parts[1]))
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	file = "user://tests/capture-patches-%d.json" % OS.get_process_id()
	var shots: PackedStringArray = _arg("--shots", ",".join(SHOTS.keys())).split(",")
	var times: PackedStringArray = _arg("--times", "noon,night").split(",")
	for shot: String in shots:
		await _open(SHOTS[shot])
		for time_name: String in times:
			var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
			day.held = true
			day.time = TIMES[time_name]
			day.apply()
			await _pose(SHOTS[shot])
			RenderingServer.render_loop_enabled = true
			for i: int in 2:
				await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("%s/%s-%s.png" % [out, shot, time_name])
			if OS.get_cmdline_user_args().has("--profile"):
				await _profile(shot, time_name)
			RenderingServer.render_loop_enabled = false
	clear()
	finish()


func _open(shot: Array) -> void:
	RenderingServer.render_loop_enabled = false
	var data: Dictionary = finished_save(["seen_opening"] + (GARDEN_OPEN if shot[0] == GARDEN else []))
	for tip: String in ["move", "bike", "grass", "catch", "heal", "shop", "bag", "after_game"]:
		data["flags"].append("tip_" + tip)
	var area: String = shot[0]
	var spot: Vector2 = shot[1] if (shot[1] as Vector2).is_finite() else (Vector2.ZERO if area == GamePlaces.HEARTHFIELD else PlaceMaps.of(area)["start"])
	var at: Vector3 = Vector3(spot.x, 0.0, spot.y) if area == GamePlaces.HEARTHFIELD else PlaceMaps.world(area, spot)
	data["place"] = {"area": area, "room": "", "x": at.x, "y": at.y, "z": at.z, "yaw": 0.0}
	await open_again(data)
	story().process_mode = Node.PROCESS_MODE_DISABLED
	life().wild.process_mode = Node.PROCESS_MODE_DISABLED
	for item: Node in screen().find_children("*", "CanvasLayer", true, false):
		item.set(&"visible", false)
	for item: Node in screen().get_children():
		if item is Control:
			(item as Control).visible = false


## Stands the tamer and the camera where the shot wants them, and what else it shows.
func _pose(shot: Array) -> void:
	var walker: Tamer = screen().tamer()
	var turn: float = deg_to_rad(float(shot[2]))
	var spot: Vector2 = shot[1]
	var animals: HearthLife = screen().get_node_or_null("World/HearthLife") as HearthLife
	match str(shot[4]):
		"deer":
			spot = (HearthLife.DEER[0][0] as Vector2) + Vector2(1.0, 5.0)
		"wild":
			# A big one where the land rolls.
			if screen().get_node_or_null("World/Wild") == null:
				var big: TitanFigure = TitanFigure.make(GameTitans.of(root).get_titan("thornbeast"), 1.6)
				big.name = "Wild"
				big.stand_on_ground(false)
				screen().get_node("World").add_child(big)
				life().wild._stand({"node": big, "yaw": 0.6}, Vector2(0.0, -43.0))
		"shop":
			(screen().get_node("Doors") as BuildingDoors).start_inside("shop", (screen().get_node("RoomLife") as RoomLife).counter_spot("shop") + Vector3(0.9, 0.0, 0.8), 0.0)
			spot = Vector2.INF
		"villain":
			if screen().get_node_or_null("World/Person_hackeen_1") == null:
				var villain: StoryFigure = story().make_figure("hackeen_1", story().book.who("hackeen_1"))
				screen().get_node("World").add_child(villain)
				villain.stand_at(Vector2(1.6, 4.0), 180.0)
	if spot.is_finite():
		var at: Vector3 = Vector3(spot.x, WildLayout.height(spot.x, spot.y), spot.y) if shot[0] == GamePlaces.HEARTHFIELD else PlaceMaps.world(shot[0], spot)
		walker.place_at(at + Vector3.UP * 0.05, turn)
	await steps(30)
	if str(shot[4]) == "ride" and not walker.is_riding():
		walker.call(&"_on_ride_pressed")
		await steps(60)
	screen().camera().snap()
	if screen().camera().rig != null and str(shot[4]) != "shop":
		screen().camera().rig.look(turn, float(shot[3]))
	await steps(6)


func _profile(shot: String, time_name: String) -> void:
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	var spent: float = 0.0
	var thinking: float = 0.0
	var took: PackedFloat32Array = []
	for i: int in 40:
		var from: int = Time.get_ticks_usec()
		await RenderingServer.frame_post_draw
		took.append((Time.get_ticks_usec() - from) / 1000.0)
		spent += RenderingServer.viewport_get_measured_render_time_cpu(root.get_viewport_rid())
		thinking += Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0
	took.sort()
	print("PROFILE %s %s draw_calls=%d triangles=%d frame=%.1f ms (median) process=%.2f ms" % [shot, time_name,
			Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
			took[took.size() / 2], thinking / 40.0])
