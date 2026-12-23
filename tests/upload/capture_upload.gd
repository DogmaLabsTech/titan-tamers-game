extends SceneTree
## Screenshots of Upload a Titan, with made-up doodles only and the fake home server (never the
## real one). Run on a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --resolution 1920x1080 \
##     --fixed-fps 30 --script tests/upload/capture_upload.gd -- --out <file.png> --view form|waiting|sent
## form: the form half filled. waiting: two drawings waiting, the home server away.
## sent: the home server took them.

const FOLDER: String = "user://capture-upload/"


func _initialize() -> void:
	_run.call_deferred()


func _arg(arg_name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(arg_name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


## A made-up doodle: a round body with eyes and feet in `ink` on paper.
func doodle(ink: Color, seed_value: int) -> PackedByteArray:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var img := Image.create_empty(1200, 900, false, Image.FORMAT_RGB8)
	img.fill(Color(0.98, 0.96, 0.9))
	var centre := Vector2i(600 + rng.randi_range(-80, 80), 430)
	var radius: int = rng.randi_range(220, 300)
	for y: int in range(centre.y - radius, centre.y + radius):
		for x: int in range(centre.x - radius, centre.x + radius):
			var d: float = Vector2(x - centre.x, (y - centre.y) * 1.2).length()
			if d < radius and d > radius - 14:
				img.set_pixel(x, y, ink)
			elif d < radius - 14:
				img.set_pixel(x, y, ink.lightened(0.6))
	for eye: int in [-1, 1]:
		img.fill_rect(Rect2i(centre.x + eye * 90 - 25, centre.y - 80, 50, 60), Color(0.1, 0.1, 0.15))
	img.fill_rect(Rect2i(centre.x - 200, centre.y + radius - 60, 110, 40), ink)
	img.fill_rect(Rect2i(centre.x + 90, centre.y + radius - 60, 110, 40), ink)
	return img.save_jpg_to_buffer(0.9)


func _run() -> void:
	var out: String = _arg("--out", "")
	var which: String = _arg("--view", "form")
	if out.is_empty():
		push_error("capture_upload: give -- --out <file.png>")
		quit(1)
		return
	_clear(FOLDER)
	var server := FakeHomeServer.new()
	root.add_child(server)
	UploadScreen.queue_dir = FOLDER
	UploadScreen.server_url = server.start() if which != "waiting" else "http://127.0.0.1:9"
	if which != "form":
		var queue := DrawingQueue.new(FOLDER)
		queue.load_list()
		queue.add(DrawingRules.make_form("Puddle Pup", "water", "quadruped", "small", ["Splash"]), PhotoPrep.prepare(doodle(Color(0.2, 0.45, 0.9), 1)), 1764331000000)
		queue.add(DrawingRules.make_form("Zorblax", "storm", "serpent", "big", ["Zap Zap", "Big Roar"]), PhotoPrep.prepare(doodle(Color(0.95, 0.7, 0.1), 2)), 1764332000000)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go(GameRouter.MENU)
	await router.go("upload")
	var screen: UploadScreen = current_scene as UploadScreen
	for i: int in 600:
		if screen.passes > 0:
			break
		await process_frame
	if which == "form":
		screen.picker.picked.emit(doodle(Color(0.85, 0.25, 0.3), 3))
		screen.button("Confirm/ConfirmActions/UseButton").pressed.emit()
		screen.name_edit().text = "Zorblax"
		screen.button("Form/FormBox/TypeSection/Choices/TypeFire").button_pressed = true
		screen.button("Form/FormBox/BodySection/Choices/BodyBiped").button_pressed = true
		screen.move_edits()[0].text = "Fire Stomp"
	for i: int in 30:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(out)
	server.stop()
	_clear(FOLDER)
	if err != OK:
		push_error("capture_upload: could not save %s (%s)" % [out, error_string(err)])
		quit(1)
		return
	print("saved %s (%dx%d)" % [out, image.get_width(), image.get_height()])
	quit(0)


func _clear(path: String) -> void:
	if not DirAccess.dir_exists_absolute(path):
		return
	for sub: String in DirAccess.get_directories_at(path):
		_clear(path + sub + "/")
	for file: String in DirAccess.get_files_at(path):
		DirAccess.remove_absolute(path + file)
	DirAccess.remove_absolute(path)
