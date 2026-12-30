extends SceneTree
## Films the changes between screens and places as a player meets them (GameRouter, PlaceTravel): the menu into Story Mode,
## a trip by signpost, the Titan-dex and back (doors: door_film.gd). Not a test (the check does not
## run it). A made-up save, never written. From the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --resolution 1920x1080 --fixed-fps 60 \
##     --script tests/story/film_wipes.gd -- --out <folder>
## Writes <folder>/<number>.jpg, one a frame: ffmpeg -framerate 60 -i <folder>/%05d.jpg -pix_fmt yuv420p <file>.mp4

const TOWN: String = "shellport"

var router: GameRouter
var _out: String = ""
var _count: int = 0


func _initialize() -> void:
	_run.call_deferred()


func _save_frame() -> void:
	root.get_texture().get_image().save_jpg(_out.path_join("%05d.jpg" % _count), 0.93)
	_count += 1


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	_out = args[args.find("--out") + 1]
	DirAccess.make_dir_recursive_absolute(_out)
	router = GameRouter.of(root)
	var save: GameSave = GameSave.of(root)
	save.use_file("user://tests/%s/film-wipes-never-written.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12))
	save.titans.clear()
	for id: String in ["cinderpup", "driplet", "vinelet"]:
		save.add_titan(id, "Made-up " + id)
	var usual: float = router.fade_time
	router.fade_time = 0.0
	await router.go(GameRouter.MENU)
	(current_scene as MainMenu).skip_intro()
	router.fade_time = usual
	await _frames(20)
	RenderingServer.frame_post_draw.connect(_save_frame)
	await _frames(45)
	print("MARK menu ", _count)
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	(screen.get_node("BattleLife") as BattleLife).party.badges.assign(["first", "tide", "ember", "gale"])
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = 0.45
	day.apply()
	await _frames(50)
	print("MARK travel ", _count)
	var travel: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
	travel.go(TOWN)
	while travel.travelling():
		await process_frame
	await _frames(60)
	print("MARK dex ", _count)
	await router.go("dex")
	await _frames(60)
	print("MARK back ", _count)
	await router.back()
	await _frames(60)
	print("MARK end ", _count)
	quit(0)


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame
