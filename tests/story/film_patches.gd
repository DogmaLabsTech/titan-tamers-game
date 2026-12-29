extends StarGateKit
## Films of the soft patch on the ground (SoftPatches) under what leaves it: the tamer carried by the wind over Thunder
## Shelf's gap, the pigeons flying up, the bike over the rolling land. Played by the stick, on made-up saves. Not part of
## tests/check.sh. Recorded by Godot itself, one run a scene:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --fixed-fps 60 --write-movie <scene>.avi \
##     --script tests/story/film_patches.gd -- --scene wind|birds|bike
## The recording has the project's own size (an override.cfg changes it, as for capture_star_gate.gd). It prints
## "FILM FROM <frame>" and "FILM TO <frame>": the part to keep.

const SCENES: Dictionary[String, Array] = {
	"wind": [SHELF, Vector2(-0.6, -3.4)],
	"birds": [GamePlaces.HEARTHFIELD, Vector2(-9.2, -1.6)],
	"bike": [GamePlaces.HEARTHFIELD, Vector2(0.0, -21.5)],
}


func run() -> void:
	RenderingServer.render_loop_enabled = false
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var scene: String = args[args.find("--scene") + 1]
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	file = "user://tests/film-patches-%d.json" % OS.get_process_id()
	await _open(SCENES[scene][0], SCENES[scene][1])
	RenderingServer.render_loop_enabled = true
	print("FILM FROM %d" % Engine.get_process_frames())
	match scene:
		"wind":
			var winds: WindStones = travel().place.winds
			await steps(20)
			await walk_to(PlaceMaps.world(SHELF, PlaceMaps.of(SHELF)["winds"][0][0]), "into the first ring", func() -> bool: return winds.flights > 0)
			await until(func() -> bool: return winds.flights > 0 and winds.flight.is_empty(), "set down", 500)
			await steps(50)
		"birds":
			screen().camera().rig.look(deg_to_rad(-112.0), 20.0)
			await steps(30)
			await walk_to(Vector3(-6.9, 0.0, -1.3), "to the pigeons")
			await steps(130)
		"bike":
			await press_key(KEY_B)
			await steps(50)
			for corner: Vector2 in [WildLayout.PATH[2], WildLayout.PATH[3]]:
				await walk_to(Vector3(corner.x, 0.0, corner.y), "over the rolling land")
			await steps(40)
	print("FILM TO %d" % Engine.get_process_frames())
	clear()
	finish()


func _open(area: String, spot: Vector2) -> void:
	var data: Dictionary = finished_save(["seen_opening", "gate_told", "hollow_found", "wick_met", "cove_told", "cove_found", "ebb_met", "shelf_told",
			"shelf_found", "nim_met"])
	for tip: String in ["move", "bike", "grass", "catch", "heal", "shop", "bag", "after_game"]:
		data["flags"].append("tip_" + tip)
	data["flags"].append_array(["beat_clover", "beat_puddle", "beat_gravel", "beat_dash"])
	var at: Vector3 = Vector3(spot.x, WildLayout.height(spot.x, spot.y), spot.y) if area == GamePlaces.HEARTHFIELD else PlaceMaps.world(area, spot)
	data["place"] = {"area": area, "room": "", "x": at.x, "y": at.y, "z": at.z, "yaw": 0.0 if area != GamePlaces.HEARTHFIELD or spot.y < 0.0 and spot.x == 0.0 else -PI / 2.0}
	await open_again(data)
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = 0.5
	day.apply()
	life().wild.process_mode = Node.PROCESS_MODE_DISABLED
	if travel().place != null:
		travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	for item: Node in screen().find_children("*", "CanvasLayer", true, false):
		item.set(&"visible", false)
	for item: Node in screen().get_children():
		if item is Control:
			(item as Control).visible = false
	await steps(30)
