extends SceneTree
## Pictures of the fighting side of Story Mode, with a made-up save (never the player's):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1366x1024 --fixed-fps 30 --script tests/battle/capture_battle.gd -- --out <folder>

var out: String = "user://battle-shots"


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.has("--out"):
		out = args[args.find("--out") + 1]
	DirAccess.make_dir_recursive_absolute(out)
	var save: GameSave = GameSave.of(root)
	save.use_file("user://tests/capture/battle-save.json")
	for suffix: String in ["", ".bak"]:
		DirAccess.remove_absolute("user://tests/capture/battle-save.json" + suffix)
	save.use_file("user://tests/capture/battle-save.json")
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await _wait(30)
	var screen: StoryScreen = current_scene as StoryScreen
	var life: BattleLife = screen.get_node("BattleLife") as BattleLife
	var tamer: Tamer = screen.tamer()
	var wanderer: Node3D = life.wild.wanderers[0]["node"]
	tamer.place_at(wanderer.position + Vector3(0.0, 0.3, 2.5))
	screen.camera().snap()
	await _wait(40)
	_shot("1-wild")
	life.wild.start_rustle()
	tamer.place_at(life.wild.rustle.position + Vector3(0.0, 0.3, 3.0))
	screen.camera().snap()
	await _wait(12)
	_shot("2-rustle")
	var titans: GameTitans = GameTitans.of(root)
	life.party.fighters.append(Fighter.make(titans, "bubbo", 4))
	var their: Array[Fighter] = [Fighter.make(titans, "vinelet", 4)]
	life.start_fight(their, false, "A wild Vinelet!")
	await _wait(30)
	_shot("3-fight")
	var fight: BattleScreen = life.fight
	fight.battle.play(0)
	fight.battle.foe_turn()
	fight._after_action()
	await _wait(30)
	_shot("4-dodge")
	await _wait(40)
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.refresh()
	await _wait(5)
	fight._on_ball()
	await _wait(20)
	_shot("5-throw")
	# A calm titan and a seed whose first roll is under the catch chance, so 6-caught is a catch.
	var chance: float = fight.battle.chance_for(1.0)
	var probe := RandomNumberGenerator.new()
	var seed_found: int = -1
	for s: int in 500:
		probe.seed = s
		if probe.randf() < chance - 0.02:
			seed_found = s
			break
	if seed_found < 0:
		push_warning("capture_battle: no seed catches (chance %.2f); 6-caught may show a break-out" % chance)
	else:
		fight.battle.rng.seed = seed_found
	# Every beat on time (the catch is decided when the game ends).
	fight.end_catch(1.0)
	# The 3D throw, the rocking and the catch play out (about 4 s); the end card then opens.
	for i: int in 600:
		if fight.popup.visible:
			break
		await _wait(1)
	if fight.battle.outcome != "caught" or not fight.popup.visible:
		push_warning("capture_battle: no catch end card (outcome '%s', card %s); 6-caught shows the fight" % [fight.battle.outcome, fight.popup.visible])
	_shot("6-caught")
	fight._finish()
	await _wait(5)
	var rooms: RoomLife = screen.get_node("RoomLife") as RoomLife
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	for building: String in ["shop", "medical", "gym"]:
		doors.start_inside(building, rooms.counter_spot(building), 0.0)
		await _wait(20)
		_shot("7-" + building)
	life.open_shop()
	await _wait(8)
	_shot("8-shop-menu")
	life.close_panel()
	life.start_gym()
	await _wait(30)
	_shot("9-gym-fight")
	quit(0)


func _wait(frames: int) -> void:
	for i: int in frames:
		await process_frame


func _shot(name: String) -> void:
	root.get_texture().get_image().save_png(out.path_join(name + ".png"))
