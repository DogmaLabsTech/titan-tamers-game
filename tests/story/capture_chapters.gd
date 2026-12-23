extends SceneTree
## Stills of chapters 2 to 5 and the ending on a hidden screen: per chapter
## a townsperson's talk, the villain (or Juno) walking up, their talk and their fight, the gym
## leader in their own colours and the badge talk; then Darklord, the five crests shining,
## Diamondknite joining, the Island Champion talk at home and the credits. A made-up save of its
## own (chapter 1 done). From the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --rendering-driver opengl3 --resolution 1366x1024 --fixed-fps 30 --audio-driver Dummy \
##     --script tests/story/capture_chapters.gd -- --out <folder> [--suffix 1366] [--chapter 2..5 | end]
## Each still is <folder>/<name>-<suffix>.png. --chapter takes one chapter (the save has the ones
## before it done), "end" the ending; without it, all of them. A fight is left after its still and
## counted as won (the stills are of the story, the fights have their own tests).

## Per chapter: its place, a townsperson, the called fights in order (their event), the gym's
## leader, the badge event and the flags set before it starts (as if played up to it).
const CHAPTERS: Array[Dictionary] = [
	{"n": 2, "place": "shellport", "person": "pim", "fights": [["hackeen_1", "hackeen_1_comes"]], "leader": "marlo",
		"badge": "tide", "won": "marlo_won"},
	{"n": 3, "place": "cinder-hollow", "person": "sizzle", "fights": [["hackeen_2", "hackeen_2_comes"], ["juno_3", "juno_3_comes"]],
		"leader": "bram", "badge": "ember", "won": "bram_won"},
	{"n": 4, "place": "galecrest", "person": "dot", "fights": [["hackerlord_4", "hackerlord_4_comes"]], "leader": "wren",
		"badge": "gale", "won": "wren_won"},
	{"n": 5, "place": "starfall-summit", "person": "lumi", "fights": [["juno_5", "juno_5_comes"]], "leader": "sol",
		"badge": "star", "won": "sol_won"},
]

var out: String = ""
var suffix: String = ""
var file: String = ""
var last_still: String = ""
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
		push_error("capture_chapters: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	StoryLife.in_scripts = true
	file = "user://tests/capture-chapters-%s.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	_clear()
	var fighters: Array = []
	for i: int in 6:
		fighters.append({"uid": "c%d" % i, "id": ["blazehound", "splashfin", "thornbeast", "voltjaw", "boulderback", "frostfang"][i],
			"level": 30, "xp": 0, "hurt": 0})
	var which: String = _arg("--chapter", "all")
	var first: int = 6 if which == "end" else (2 if which == "all" else which.to_int())
	var flags: Array = ["tip_move", "tip_bike", "tip_catch", "tip_grass", "tip_heal", "tip_bag", "tip_shop"]
	for c: int in range(1, first):
		flags.append_array(ChapterKit.DONE_FLAGS.get(c, []))
	# The wild trainers count as beaten: one spotting the tamer would start a fight of their own.
	var called: Array = ["hackeen_1", "hackeen_2", "juno_3", "hackerlord_4", "juno_5", "hackerlord_5", "darklord"]
	for trainer: String in StoryBook.shared().trainers:
		if not called.has(trainer):
			flags.append("beat_" + trainer)
	if first == 6:
		flags.append_array(["ch5_arrived", "beat_juno_5", "juno_team", "got_star"])
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var f := FileAccess.open(file, FileAccess.WRITE)
	f.store_string(JSON.stringify({"version": 1, "titans": [], "coins": 500, "balls": 10,
		"badges": ChapterKit.BADGES.slice(0, first - 1), "flags": flags, "fighters": fighters}))
	f.close()
	GameSave.of(root).use_file(file)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await _frames(10)
	screen = current_scene as StoryScreen
	story = screen.get_node("StoryLife") as StoryLife
	story.box.speed_override = 100.0
	for chapter: Dictionary in CHAPTERS:
		if which == "all" or int(chapter["n"]) == first:
			await _chapter(chapter)
	if which == "all" or which == "end":
		if which == "end":
			_travel().go_now("starfall-summit")
			await _frames(5)
		await _ending()
	StoryLife.in_scripts = false
	_clear()
	quit(0)


func _travel() -> PlaceTravel:
	return screen.get_node("PlaceTravel") as PlaceTravel


func _chapter(c: Dictionary) -> void:
	var name: String = "ch%d" % c["n"]
	var place: String = c["place"]
	_travel().go_now(place)
	await _frames(5)
	await _until_open()
	await _read_all({"Ding!": name + "-arrive"})
	await _talk_beside(c["person"], name + "-talk-" + str(c["person"]))
	await _read_all({})
	await _stand(PlaceMaps.world(place, Vector2(0.0, -24.0)))
	for fight: Array in c["fights"]:
		await _called(name, fight[0], fight[1])
	await _gym(name, c)


## A called trainer walks up (still), talks (still), fights (still), and is beaten. Their own
## trigger brings them (the tamer stands in the wild area); if it has not within a moment, `event` runs.
func _called(name: String, id: String, event: String) -> void:
	for i: int in 90:
		if screen.get_node("World").find_child("Comer_" + id, true, false) != null:
			break
		await process_frame
	if screen.get_node("World").find_child("Comer_" + id, true, false) == null and not story.busy():
		story.run_event(event)
	await _until(func() -> bool: return screen.get_node("World").find_child("Comer_" + id, true, false) != null)
	await _frames(25)
	await _shot("%s-%s-comes" % [name, id])
	await _until_open()
	await _shot("%s-%s-talk" % [name, id])
	await _read_all({})
	await _until(func() -> bool: return story.life.fight != null)
	await _frames(40)
	await _shot("%s-%s-fight" % [name, id])
	await _leave_as_won(id)
	# What is said after, up to the next one walking up (their walk is a still of its own).
	await _read_all({}, false, func() -> bool: return _comer_other_than(id))


func _comer_other_than(id: String) -> bool:
	for node: Node in screen.get_node("World").find_children("Comer_*", "", true, false):
		if node.name != "Comer_" + id:
			return true
	return false


## Wins the fight quickly (each foe one hit from fainting; any card in between is clicked on).
func _leave_as_won(_id: String) -> void:
	var fight: BattleScreen = story.life.fight
	fight.time_scale = 6.0
	for foe: Fighter in fight.battle.foes:
		foe.hurt = foe.max_hp() - 1
	await _until(func() -> bool:
		var b: Battle = fight.battle
		if b.phase == Battle.Phase.OVER:
			return true
		if fight.popup.visible:
			for button: Node in fight.popup_buttons.get_children():
				if button is Button and not (button as Button).disabled:
					(button as Button).pressed.emit()
					break
		elif b.phase == Battle.Phase.CHOOSE and not fight._ball_busy():
			fight._on_move(0)
		return false)
	if fight.battle.phase != Battle.Phase.OVER:
		var names: Array = []
		for button: Node in fight.popup_buttons.get_children():
			names.append(button.name)
		push_warning("capture_chapters: fight not over: phase %s, popup %s %s, ball %s, foe %s/%s, top %s" % [fight.battle.phase,
				fight.popup.visible, names, fight._ball_busy(), fight.battle.foe().hurt, fight.battle.foe().max_hp(),
				story.life.get_children().map(func(n: Node) -> String: return n.name)])
	await _until(func() -> bool: return story.life.fight == null or (fight.popup.visible and fight.popup_buttons.has_node("GoOn") \
			and not (fight.popup_buttons.get_node("GoOn") as Button).disabled))
	if story.life.fight != null and not fight.popup_buttons.has_node("GoOn"):
		push_warning("capture_chapters: no end card: popup %s %s, kids %s" % [fight.popup.visible,
				fight.popup_buttons.get_children().map(func(n: Node) -> String: return "%s:%s" % [n.name, n.get("text")]),
				fight.get_children().map(func(n: Node) -> String: return "%s:%s" % [n.name, n.get("visible")])])
	for tries: int in 20:
		if story.life.fight == null:
			break
		await _frames(15)
		if fight.popup.visible and fight.popup_buttons.has_node("GoOn"):
			(fight.popup_buttons.get_node("GoOn") as Button).pressed.emit()
		elif tries > 5:
			push_warning("capture_chapters: fight stays: phase %s outcome %s popup %s %s done %s growth %s" % [fight.battle.phase,
					fight.battle.outcome, fight.popup.visible, fight.popup_buttons.get_children().map(func(n: Node) -> String: return n.name),
					fight._done, fight._growth_pending()])
	await _until(func() -> bool: return story.life.fight == null)
	await _frames(5)


func _gym(name: String, c: Dictionary) -> void:
	var rooms: RoomLife = screen.get_node("RoomLife") as RoomLife
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	for member: Dictionary in GameGyms.members_of(story.life.gym_id()):
		story.life.party.set_flag(GameGyms.beaten_flag(member["id"]))
	doors.start_inside("gym", rooms.counter_spot("gym"), 0.0)
	await _frames(20)
	story.life.accept()
	await _until_open()
	await _shot("%s-gym-%s" % [name, c["leader"]])
	await _read_all({})
	await _until(func() -> bool: return story.life.panel.visible)
	story.life.close_panel()
	story.life.party.badges.append(str(c["badge"]))
	story.run_event(str(c["won"]))
	await _until_open()
	await _shot("%s-gym-badge" % name)
	await _read_all({})
	screen.tamer().place_at(BuildingDoors.room_arrival(doors.building), PI)
	await _frames(2)
	for i: int in 400:
		if doors.trip == BuildingDoors.Trip.OUTSIDE:
			break
		screen.tamer().held = true
		screen.tamer().held_push = Vector2(0.0, 0.6)
		await physics_frame
	screen.tamer().held = false
	screen.tamer().held_push = Vector2.ZERO
	await _frames(10)


func _ending() -> void:
	var place: String = "starfall-summit"
	await _stand(PlaceMaps.world(place, Vector2(0.0, -24.0)))
	await _called("ch5", "hackerlord_5", "hackerlord_5_comes")
	await _until(func() -> bool: return screen.get_node("World").find_child("Comer_darklord", true, false) != null)
	await _frames(25)
	await _shot("ch5-darklord-comes")
	await _until_open()
	await _read_all({"I am Darklord": "ch5-darklord-talk"})
	await _until(func() -> bool: return story.life.fight != null)
	await _frames(40)
	await _shot("ch5-darklord-fight")
	await _leave_as_won("darklord")
	await _read_all({}, true)
	await _until(func() -> bool: return story.crests != null)
	await _until(func() -> bool: return story.crests == null or story.crests.time > CrestsGlow.FLASH_AT - 0.3)
	await _shot("end-crests")
	await _until_open()
	await _read_all({"Diamondknite wants": "end-diamondknite", "From today": "end-champion"}, true)
	await _until(func() -> bool: return story.credits != null and story.credits.time > 6.0)
	await _shot("end-credits")
	await _until(func() -> bool: return story.credits != null and story.credits.time > 20.0)
	await _shot("end-credits-later")
	story.credits.skip()
	await _frames(10)
	await _read_all({})
	await _frames(20)
	await _shot("end-free-in-hearthfield")


func _clear() -> void:
	for end: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + end):
			DirAccess.remove_absolute(file + end)


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame


func _until(done: Callable, most: int = 2400) -> void:
	var by: int = Time.get_ticks_msec() + 60000
	for i: int in most:
		if done.call():
			return
		if Time.get_ticks_msec() > by:
			break
		await process_frame
	push_warning("capture_chapters: waited in vain after still %s (busy %s, holds %d, queue %d, box %s, fight %s, panel %s)" % [last_still,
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
	last_still = name


## Reads the open talk to the end (and talks straight after it); a line whose speaker or start is
## a key of `shots` is saved under that name. `through` keeps waiting while a show or a trip runs.
func _read_all(shots: Dictionary, through: bool = false, stop: Callable = Callable()) -> void:
	var by: int = Time.get_ticks_msec() + 90000
	for i: int in 6000:
		if Time.get_ticks_msec() > by:
			push_warning("capture_chapters: talk went on too long (box %s, busy %s, fight %s)" % [story.box.is_open(), story.busy(), story.life.fight != null])
			return
		if stop.is_valid() and stop.call():
			return
		if story.box.is_open():
			await _frames(3)
			for key: String in shots:
				if story.box.who_label.text == key or story.box.text_label.text.begins_with(key):
					await _shot(shots[key])
					shots.erase(key)
					break
			story.box.advance()
			story.box.advance()
		elif story.credits != null or story.life.fight != null or story.life.panel.visible or (not through and not story.busy() and story._queue.is_empty()):
			return
		elif through and story.crests != null:
			return
		await process_frame


func _stand(at: Vector3) -> void:
	screen.tamer().place_at(at)
	story._last_feet = screen.tamer().global_position
	screen.camera().snap()
	await _frames(5)


func _talk_beside(id: String, name: String) -> void:
	var figure: StoryFigure = story.figures[id]
	var front: Vector3 = figure.global_transform.basis.z * -1.2
	await _stand(figure.global_position + front)
	await _frames(10)
	story.talk_to_near()
	await _until_open()
	await _shot(name)
