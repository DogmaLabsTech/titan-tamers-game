extends SceneTree
## Stills of chapter 1's talks on a hidden screen: Rowan's welcome, each
## tip, the four townspeople, Juno, the three meadow trainers (spotting the tamer, then talking),
## a trainer's fight, Hazel before and after the gym, and Rowan's closing talk. A made-up save of
## its own. From the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --resolution 1366x1024 \
##     --audio-driver Dummy --script tests/story/capture_talk.gd -- --out <folder> [--suffix 1366]
## Each still is <folder>/<name>-<suffix>.png.

var out: String = ""
var suffix: String = ""
var file: String = ""
var story: StoryLife
var screen: StoryScreen


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	out = _arg("--out", "")
	suffix = _arg("--suffix", "%dx%d" % [root.size.x, root.size.y])
	if out.is_empty():
		push_error("capture_talk: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	StoryLife.in_scripts = true
	file = "user://tests/capture-talk-%s.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	_clear()
	GameSave.of(root).use_file(file)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await _frames(10)
	screen = current_scene as StoryScreen
	story = screen.get_node("StoryLife") as StoryLife
	story.box.speed_override = 100.0
	# Rowan's welcome, then the moving tip.
	await _until_open()
	await _shot("welcome")
	await _read_all({"Tip": "tip-move"})
	# The goal line alone.
	await _frames(20)
	await _shot("goal-line")
	for id: String in ["bramble", "tinker", "wisp", "thistle"]:
		await _talk_beside(id, "talk-" + id)
	# Tips.
	for tip: Dictionary in story.book.tips:
		if str(tip["id"]) == "move":
			continue
		story._queue.append(story._show_tip.bind(tip))
		await _until_open()
		await _shot("tip-" + str(tip["id"]))
		await _read_all({})
	# Juno walks up in the meadow.
	await _stand(Vector2(0.0, -19.5))
	story.life.party.set_flag("met_rowan")
	story.run_event("juno_comes")
	await _until_open()
	await _shot("talk-juno")
	await _read_all({})
	await _until(func() -> bool: return story.life.fight != null)
	await _frames(30)
	await _shot("fight-juno")
	story.life.fight.battle.run_away()
	story.life.fight._after_action()
	await _until(func() -> bool: return story.life.fight != null and story.life.fight.popup_buttons.has_node("GoOn"))
	await _frames(40)
	(story.life.fight.popup_buttons.get_node("GoOn") as Button).pressed.emit()
	await _frames(10)
	await _read_all({})
	# Each meadow trainer spots the tamer.
	for id: String in ["puddle", "clover", "gravel"]:
		var figure: StoryFigure = story.figures[id]
		var at: Vector3 = figure.global_position
		var toward: Vector3 = figure.global_transform.basis.z * -1.0
		await _stand(Vector2(at.x + toward.x * 3.5, at.z + toward.z * 3.5))
		await _until(func() -> bool: return figure.mark.visible)
		await _frames(4)
		await _shot("spot-" + id)
		await _until_open()
		await _shot("talk-" + id)
		await _read_all({})
		await _until(func() -> bool: return story.life.fight != null)
		await _frames(5)
		story.life.fight.battle.run_away()
		story.life.fight._after_action()
		await _until(func() -> bool: return story.life.fight != null and story.life.fight.popup_buttons.has_node("GoOn"))
		await _frames(40)
		(story.life.fight.popup_buttons.get_node("GoOn") as Button).pressed.emit()
		await _frames(10)
		await _read_all({})
		await _stand(Vector2(0.0, -20.0))
		await _frames(10)
	# Hazel before the fight, then with the badge.
	var rooms: RoomLife = screen.get_node("RoomLife") as RoomLife
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	story.life.party.set_flag("first_catch")
	for member: Dictionary in GameGyms.members_of(GameGyms.FIRST):
		story.life.party.set_flag(GameGyms.beaten_flag(member["id"]))
	doors.start_inside("gym", rooms.counter_spot("gym"), 0.0)
	await _frames(20)
	story.life.accept()
	await _until_open()
	await _shot("talk-hazel")
	await _read_all({})
	story.life.close_panel()
	story.life.party.badges.append("first")
	story.run_event("hazel_won")
	await _until_open()
	await _shot("talk-hazel-badge")
	await _read_all({})
	# Rowan's closing talk at home.
	doors.start_inside("home", rooms.counter_spot("home"), 0.0)
	await _frames(20)
	await _shot("home-rowan")
	story.talk_to_near()
	await _until_open()
	await _read_all({"It is!": "talk-rowan-closing"})
	await _frames(10)
	await _shot("goal-done")
	StoryLife.in_scripts = false
	_clear()
	quit(0)


func _clear() -> void:
	for end: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + end):
			DirAccess.remove_absolute(file + end)


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame


func _until(done: Callable, most: int = 1200) -> void:
	for i: int in most:
		if done.call():
			return
		await process_frame
	push_warning("capture_talk: waited in vain (busy %s, holds %d, queue %d, box %s, fight %s, panel %s)" % [
			story.busy(), story.holds(), story._queue.size(), story.box.is_open(), story.life.fight != null, story.life.panel.visible])


func _until_open() -> void:
	await _until(func() -> bool: return story.box.is_open())
	await _frames(4)


func _shot(name: String) -> void:
	if DisplayServer.get_name() == "headless":
		print("still (headless, not saved) ", name)
		return
	await RenderingServer.frame_post_draw
	var path: String = out.path_join("%s-%s.png" % [name, suffix])
	root.get_texture().get_image().save_png(path)
	print("still ", path)


## Reads the open talk to the end (and talks straight after it); a line whose speaker or start is
## a key of `shots` is saved under that name.
func _read_all(shots: Dictionary) -> void:
	for i: int in 4000:
		if story.box.is_open():
			await _frames(3)
			for key: String in shots:
				if story.box.who_label.text == key or story.box.text_label.text.begins_with(key):
					await _shot(shots[key])
					shots.erase(key)
					break
			story.box.advance()
			story.box.advance()
		elif not story.busy() and story._queue.is_empty():
			return
		await process_frame


func _stand(at: Vector2) -> void:
	screen.tamer().place_at(Vector3(at.x, WildLayout.height(at.x, at.y), at.y))
	story._last_feet = screen.tamer().global_position
	screen.camera().snap()
	await _frames(5)


func _talk_beside(id: String, name: String) -> void:
	var figure: StoryFigure = story.figures[id]
	var front: Vector3 = figure.global_transform.basis.z * -1.2
	await _stand(Vector2(figure.global_position.x + front.x, figure.global_position.z + front.z))
	await _frames(10)
	story.talk_to_near()
	await _until_open()
	await _shot(name)
	await _read_all({})
