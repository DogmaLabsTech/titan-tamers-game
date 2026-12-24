extends GameTest
## The iPad plays sideways, on every screen and in every shape an iPad has (IPAD_SIZES). The game may only turn from one
## sideways way to the other, never upright (project.godot, the setting an iPad build would use), and on each
## screen every button a player sees is wholly on the screen, off its rounded corners and edges, big enough for a
## finger, and under no other button.

## How near the screen's edge a button may come, and how low the smallest one may be (units of the 1024 high base).
const EDGE: float = 10.0
const FINGER: float = 56.0

var router: GameRouter
var file: String


func run() -> void:
	it_never_stands_upright()
	router = GameRouter.of(root)
	var controls: GameInput = GameInput.of(root)
	controls.device = GameInput.IPAD
	controls.last_kind = GameInput.TOUCH
	StoryLife.in_scripts = true
	file = "user://tests/%s/ipad-shapes.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(JSON.stringify({"version": 1, "titans": [], "coins": 90, "balls": 5, "flags": ["met_rowan"],
		"items": {"potion": 2}, "fighters": [{"uid": "a", "id": "cinderpup", "level": 6}, {"uid": "b", "id": "vinelet", "level": 5}]}))
	out.close()
	GameSave.of(root).use_file(file)
	for size: Vector2i in IPAD_SIZES:
		root.size = size
		await wait_frames(2)
		await every_screen(size)
	root.size = BASE_SIZE
	StoryLife.in_scripts = false
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func it_never_stands_upright() -> void:
	var way: int = int(ProjectSettings.get_setting("display/window/handheld/orientation"))
	check(way == DisplayServer.SCREEN_SENSOR_LANDSCAPE, "the iPad plays sideways, either way round (got %d)" % way)
	var base := Vector2i(int(ProjectSettings.get_setting("display/window/size/viewport_width")), int(ProjectSettings.get_setting("display/window/size/viewport_height")))
	check(base == BASE_SIZE and base.x > base.y, "the screens are laid out wider than high (%s)" % base)
	for size: Vector2i in IPAD_SIZES:
		check(size.x > size.y, "%s is sideways" % size)


func every_screen(size: Vector2i) -> void:
	await router.go(GameRouter.MENU)
	await settle()
	(current_scene as MainMenu).skip_intro()
	await wait_frames(20)
	look("%s: the main menu" % size, size)
	for section: String in ["dex", "pack", "multiplayer", "upload"]:
		await router.go(section)
		await settle()
		await wait_frames(20)
		look("%s: %s" % [size, section], size)
	await router.go("story")
	await settle()
	await wait_frames(10)
	look("%s: Story Mode" % size, size)
	var life: BattleLife = current_scene.get_node("BattleLife") as BattleLife
	life.start_fight([Fighter.make(GameTitans.of(root), "bubbo", 5)] as Array[Fighter], false, "A wild Bubbo!")
	await _until(func() -> bool: return life.fight != null and life.fight.buttons.visible, "%s: the fight's buttons" % size)
	await _until(func() -> bool: return life.fight.hud.tiles().all(func(t: HudTile) -> bool: return not t.disabled or t == life.fight.hud.ball_button), "%s: they are ready" % size)
	await wait_frames(60)
	look("%s: a fight" % size, size)
	life.fight.battle.run_away()
	life.fight._after_action()
	life.fight._finish()
	await wait_frames(4)


func _until(done: Callable, what: String) -> void:
	for i: int in 1200:
		if done.call():
			return
		await process_frame
	check(false, "waited for " + what)


## Every button on the screen now.
func look(what: String, size: Vector2i) -> void:
	var screen: Rect2 = Rect2(Vector2.ZERO, size)
	var seen: Array[Button] = []
	for node: Node in root.find_children("*", "Button", true, false):
		var b: Button = node as Button
		if b.is_visible_in_tree() and b.mouse_filter != Control.MOUSE_FILTER_IGNORE and not _in_a_list(b) and _shows(b):
			seen.append(b)
	check(not seen.is_empty(), what + " has buttons")
	for i: int in seen.size():
		var at: Rect2 = seen[i].get_global_rect()
		check(screen.grow(-EDGE).encloses(at), "%s: %s is on the screen (%s)" % [what, seen[i].name, at])
		check(minf(at.size.x, at.size.y) >= FINGER, "%s: a finger finds %s (%s)" % [what, seen[i].name, at.size])
		for j: int in i:
			check(not seen[j].get_global_rect().grow(-2.0).intersects(at.grow(-2.0)), "%s: %s and %s are apart (%s, %s)" % [what, seen[j].name, seen[i].name, seen[j].get_global_rect(), at])


## In a list that scrolls, what is out of sight is a drag away.
func _in_a_list(b: Button) -> bool:
	var up: Node = b.get_parent()
	while up != null:
		if up is ScrollContainer:
			return true
		up = up.get_parent()
	return false


## Not one a screen keeps in place see-through, under what covers it.
func _shows(b: Button) -> bool:
	var up: Node = b
	while up is CanvasItem:
		if (up as CanvasItem).modulate.a < 0.05:
			return false
		up = up.get_parent()
	return true
