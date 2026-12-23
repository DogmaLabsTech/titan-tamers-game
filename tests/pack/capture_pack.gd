extends SceneTree
## Screenshots of the Rip a Pack moments, on a hidden screen. From the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --resolution 1920x1080 \
##     --fixed-fps 30 --script tests/pack/capture_pack.gd -- --out <file.png> --moment <moment> [--pull common|legendary]
## Several moments in one run: --out <folder> --moment ready,peel,done writes <folder>/<size>-<moment>.png for each.
## Moments: ready, mid-rip (a mouse drag part way across), build-up (a second into the charge),
## cover (the card back on the pile), peel (the top card dragged part way), reveal (the first card
## uncovered), sides ("Check the sides" before any card), reveal-last (the last card uncovered), done,
## blink (the shop with Benny's eyes shut, mid-hop), versions (six copies of one titan, one of each version, and the card back; --titan <id>).
## The pull is fixed (--pull) and so are the versions; the cards go to a save file of its own, never
## the player's.

const PULLS: Dictionary[String, PackedStringArray] = {
	"common": ["bubbo", "pebblump", "vinelet", "magmite", "zaplet"],
	"legendary": ["bubbo", "cinderpup", "pebblump", "rooktan", "obsidraan"],
}
const VERSIONS: Dictionary[String, PackedStringArray] = {
	"common": ["normal", "normal", "normal", "sparkle", "shiny"],
	"legendary": ["normal", "sparkle", "shiny", "fullart", "gold"],
}


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	var moment: String = _arg("--moment", "ready")
	if out.is_empty():
		push_error("capture_pack: give -- --out <file.png>")
		quit(1)
		return
	var moments: PackedStringArray = moment.split(",")
	for one: String in moments:
		var file: String = out if moments.size() == 1 else out.path_join("%dx%d-%s.png" % [root.size.x, root.size.y, one])
		if not await _take(one, file):
			quit(1)
			return
	quit(0)


## Opens a fresh pack screen, plays it to `moment` and writes the picture; false when it could not be written.
func _take(moment: String, out: String) -> bool:
	DirAccess.make_dir_recursive_absolute(out.get_base_dir())
	var save_file: String = "user://tests/%s/capture-pack.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	for suffix: String in ["", ".bak"]:
		DirAccess.remove_absolute(save_file + suffix)
	GameSave.of(root).use_file(save_file)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go(GameRouter.MENU)
	await router.go("pack")
	await _frames(5)
	var screen: PackScreen = current_scene as PackScreen
	var pull: PackedStringArray = PULLS[_arg("--pull", "common")]
	screen.draw_pack = func() -> PackedStringArray: return pull
	var prints: PackedStringArray = VERSIONS[_arg("--pull", "common")]
	screen.draw_prints = func() -> PackedStringArray: return prints.duplicate()
	await _drive(screen, moment)
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(out)
	for suffix: String in ["", ".bak"]:
		DirAccess.remove_absolute(save_file + suffix)
	if err != OK:
		push_error("capture_pack: could not save %s (%s)" % [out, error_string(err)])
		return false
	print("saved %s (%dx%d)" % [out, image.get_width(), image.get_height()])
	return true


func _drive(screen: PackScreen, moment: String) -> void:
	if moment == "ready":
		await _frames(30)
		return
	if moment == "blink":
		await _frames(30)
		screen.keeper.cheer()
		screen.keeper.age = ShopKeeper.BLINK_SECONDS * 0.94
		await _frames(1)
		return
	if moment == "versions":
		_show_versions(screen, _arg("--titan", "blazehound"))
		await _frames(40)
		return
	var pack: Rect2 = screen.pack_view.get_global_rect()
	var y: float = pack.position.y + PackView.STRIP_HEIGHT
	var share: float = 0.45 if moment == "mid-rip" else 1.1
	await _drag(Vector2(pack.position.x + 10.0, y), Vector2(pack.position.x + 10.0 + pack.size.x * PackScreen.SWIPE_SHARE * share, y), moment != "mid-rip")
	if moment == "mid-rip":
		await _frames(2)
		return
	if moment == "build-up":
		await _frames(30)
		return
	screen.skip_build_up()
	await _frames(30)
	match moment:
		"cover":
			return
		"sides":
			screen.open_sides()
			await _frames(45)
			return
		"peel":
			screen.advance()
			await _frames(60)
			var middle: Vector2 = screen.top_card().get_global_transform() * (CardView.DESIGN / 2.0)
			await _drag(middle, middle + Vector2(150.0, 20.0), false)
			await _frames(10)
			return
	var turns: int = {"reveal": 1, "reveal-last": 5, "done": 6}.get(moment, 1)
	for i: int in turns:
		screen.advance()
		await _frames(60)


## The six versions of one titan and the card back, over the screen.
func _show_versions(screen: PackScreen, id: String) -> void:
	var titans: GameTitans = GameTitans.of(root)
	var area: Vector2 = screen.get_rect().size
	var shade := ColorRect.new()
	shade.color = Color(0.05, 0.06, 0.14)
	shade.size = area
	shade.z_index = 20
	screen.add_child(shade)
	var scale: float = minf((area.x - 100.0) / 4.0 / CardView.DESIGN.x, (area.y - 60.0) / 2.0 / CardView.DESIGN.y)
	for i: int in 7:
		var card := CardView.new()
		shade.add_child(card)
		card.show_titan(titans.get_titan(id), PackPrints.VERSIONS[mini(i, 5)], 2, titans.count())
		card.face_up = i < 6
		card.scale = Vector2.ONE * scale
		var cell: Vector2 = CardView.DESIGN * scale + Vector2(20.0, 20.0)
		var at: Vector2 = (area - cell * Vector2(4.0, 2.0)) / 2.0 + cell * Vector2(i % 4, i / 4)
		card.position = at + cell / 2.0 - CardView.DESIGN / 2.0


## A mouse drag from `from` to `to` in screen (window) pixels of the base layout.
func _drag(from: Vector2, to: Vector2, lift: bool = true) -> void:
	var xf: Transform2D = root.get_final_transform()
	var down := InputEventMouseButton.new()
	down.button_index = MOUSE_BUTTON_LEFT
	down.pressed = true
	down.position = xf * from
	_send(down)
	await _frames(2)
	for i: int in 8:
		var move := InputEventMouseMotion.new()
		move.button_mask = MOUSE_BUTTON_MASK_LEFT
		move.position = xf * from.lerp(to, (i + 1) / 8.0)
		_send(move)
		await _frames(1)
	if lift:
		var up := InputEventMouseButton.new()
		up.button_index = MOUSE_BUTTON_LEFT
		up.position = xf * to
		_send(up)


func _send(event: InputEvent) -> void:
	Input.parse_input_event(event)
	Input.flush_buffered_events()


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame
