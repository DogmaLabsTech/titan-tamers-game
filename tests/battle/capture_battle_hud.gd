extends SceneTree
## Stills of the fight's buttons, plates, box of lines and cards (FightHud, BattleScreen), with a
## made-up save (never the player's), at the window's size:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --rendering-driver opengl3 --audio-driver Dummy --resolution 1366x1024 --fixed-fps 30 \
##     --script tests/battle/capture_battle_hud.gd -- --out <folder> [--only <part,part>] [--film]
## --film also saves every frame of the parts "arrive" and "turn" (JPEGs) to look at the motion.

var out: String = "user://battle-hud"
var only: PackedStringArray = []
var film: bool = false
var fight: BattleScreen
var reel: String = ""
var frame: int = 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.has("--out"):
		out = args[args.find("--out") + 1]
	if args.has("--only"):
		only = args[args.find("--only") + 1].split(",")
	film = args.has("--film")
	DirAccess.make_dir_recursive_absolute(out)
	GameRouter.of(root).fade_time = 0.0
	for part: String in ["wild", "focus", "turn", "low", "gym", "team", "bag", "leave", "dizzy", "end", "night"]:
		if only.is_empty() or only.has(part):
			await call("part_" + part)
	quit(0)


func party(ids: Array, level: int) -> Party:
	var file: String = "user://tests/capture-%s/battle-hud.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(file + suffix)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	f.store_string('{"version": 1, "titans": [], "coins": 20}\n')
	f.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	var p: Party = Party.open(save, GameTitans.of(root))
	p.fighters.clear()
	for id: String in ids:
		p.fighters.append(Fighter.make(p.titans, id, level))
	p.balls = 5
	return p


func open(p: Party, their: Array, opening: String, gym: Dictionary = {}, where: Dictionary = {}) -> void:
	if fight != null:
		fight.queue_free()
		await wait(2)
	var foes: Array[Fighter] = []
	for pair: Array in their:
		foes.append(Fighter.make(p.titans, pair[0], pair[1]))
	fight = BattleScreen.new()
	fight.where = where
	root.add_child(fight)
	var b: Battle = Battle.start(p, foes, not gym.is_empty(), 7)
	if not gym.is_empty():
		b.gym_data = gym
	fight.begin(b, opening)
	draw_stage(false)


## The 3D stage is slow to draw without a graphics card, so it is drawn only for the stills (and films).
func draw_stage(on: bool) -> void:
	if fight != null and not film:
		(fight.root.get_node("StageView/Viewport") as SubViewport).render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED


func wait(n: int) -> void:
	for i: int in n:
		await process_frame
		if film and not reel.is_empty():
			frame += 1
			root.get_texture().get_image().save_jpg(out.path_join(reel).path_join("%04d.jpg" % frame), 0.9)


func start_reel(name: String) -> void:
	reel = name
	frame = 0
	if film:
		DirAccess.make_dir_recursive_absolute(out.path_join(name))


func still(name: String) -> void:
	draw_stage(true)
	await process_frame
	await process_frame
	root.get_texture().get_image().save_png(out.path_join(name + ".png"))
	draw_stage(false)


func until(done: Callable, limit: int = 900) -> void:
	for i: int in limit:
		if done.call():
			return
		await wait(1)


func choosing() -> bool:
	return fight.battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible


## A device's first press (so the highlight shows).
func use_pad() -> void:
	var press := InputEventJoypadButton.new()
	press.button_index = JOY_BUTTON_DPAD_UP
	press.pressed = true
	Input.parse_input_event(press)
	var up: InputEventJoypadButton = press.duplicate()
	up.pressed = false
	Input.parse_input_event(up)


func part_wild() -> void:
	start_reel("arrive")
	await open(party(["cinderpup", "bubbo", "vinelet"], 6), [["vinelet", 6]], "A wild Vinelet!")
	await wait(50)
	await still("wild")
	reel = ""


func part_focus() -> void:
	await open(party(["cinderpup", "bubbo", "vinelet"], 6), [["bubbo", 6]], "A wild Bubbo!")
	await wait(20)
	use_pad()
	await wait(20)
	await still("focus")
	fight.bag_button.grab_focus()
	await wait(15)
	await still("focus-bag")
	fight.move_buttons[1].button_pressed = false
	root.gui_release_focus()
	GameInput.of(root)


func part_turn() -> void:
	start_reel("turn")
	var p: Party = party(["cinderpup", "bubbo", "vinelet"], 6)
	p.fighters[0].hurt = 6
	await open(p, [["vinelet", 9]], "A wild Vinelet!")
	await wait(30)
	fight.move_buttons[0].pressed.emit()
	await wait(9)
	await still("turn-move")
	await until(func() -> bool: return fight.message.text.contains("loses"))
	await wait(14)
	await still("turn-lines")
	await until(func() -> bool: return fight.battle.phase == Battle.Phase.DODGE)
	await until(choosing)
	await wait(30)
	await still("turn-after")
	reel = ""


func part_low() -> void:
	var p: Party = party(["cinderpup", "bubbo", "vinelet", "sparkit", "pebblump", "zaplet"], 6)
	p.fighters[0].hurt = p.fighters[0].max_hp() - 3
	p.fighters[0].xp = 2
	p.fighters[2].hurt = p.fighters[2].max_hp()
	p.fighters[1].hurt = 9
	await open(p, [["splashfin", 6]], "A wild Splashfin!")
	fight.battle.foe().take(fight.battle.foe().hp() - 3)
	fight.refresh()
	await wait(70)
	await still("low")


func part_gym() -> void:
	await open(party(["cristallord", "bubbo", "vinelet"], 14), [["vinelet", 9], ["vinelet", 9], ["vinelet", 12]], "Leader Hazel!", {"leader": "Hazel"})
	await wait(50)
	await still("gym")


func part_team() -> void:
	var p: Party = party(["cinderpup", "bubbo", "vinelet", "sparkit", "pebblump", "zaplet"], 6)
	p.fighters[2].hurt = p.fighters[2].max_hp()
	p.fighters[1].hurt = 9
	await open(p, [["splashfin", 7]], "A wild Splashfin!")
	await wait(20)
	fight._on_swap()
	await wait(25)
	await still("team")


func part_bag() -> void:
	var p: Party = party(["cinderpup", "bubbo", "vinelet"], 6)
	for item: String in GameItems.bag_items():
		p.add_item(item, 2)
	p.fighters[1].hurt = 9
	await open(p, [["splashfin", 7]], "A wild Splashfin!")
	await wait(20)
	fight.open_bag()
	await wait(25)
	await still("bag")
	fight._pick_item(GameItems.POTION)
	await wait(25)
	await still("bag-who")


func part_leave() -> void:
	await open(party(["cinderpup"], 6), [["splashfin", 7]], "A wild Splashfin!")
	await wait(20)
	fight._ask_run()
	await wait(25)
	await still("leave")


func part_dizzy() -> void:
	await open(party(["cinderpup"], 6), [["vinelet", 5]], "A wild Vinelet!")
	await wait(20)
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.refresh()
	fight._on_move(0)
	await until(func() -> bool: return fight.popup.visible)
	await wait(40)
	await still("dizzy")


func part_end() -> void:
	var p: Party = party(["cinderpup", "bubbo"], 6)
	p.fighters[0].xp = BattleRules.XP_PER_LEVEL - 1
	await open(p, [["vinelet", 5]], "A wild Vinelet!")
	await wait(20)
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.refresh()
	fight._on_move(0)
	await until(func() -> bool: return fight.popup.visible)
	await wait(30)
	fight._let_go()
	await until(func() -> bool: return fight.popup.visible)
	await wait(40)
	await still("end")


func part_night() -> void:
	await open(party(["crownadon", "bubbo", "vinelet"], 20), [["diamondhead", 20]], "Hackerlord!", {}, FightPlaces.where("hearthfield", false, "", true))
	await wait(50)
	await still("night")
