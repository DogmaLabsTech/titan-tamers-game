extends SceneTree
## Films the foe's attack and what the player answers, in the real fight on a made-up save (never the player's):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1920x1080 --fixed-fps 60 --script tests/battle/film_duel.gd -- --out <folder> \
##     [--mine cinderpup] [--foe blazehound] [--level 12] [--move 1] [--big] [--brief] --press 0.25,0.07x2,spam,none
## --press: one attack each. A number: the press that many seconds before the ring ends. With x<n>: the foe
## answers <n> counters and every press is that good (x<n>! : but the last one is missed). spam: a press six
## times a second. --big: the foe has gathered power. --brief: from the ring on, without the wind-up. early: one press far too early, then one in time. Only the attacks are drawn, so it goes
## as fast as the pictures do (--every 3: only every third, for a quick look). Frames: <folder>/00000.jpg on; what happened when: <folder>/lines.txt.

const TAIL: int = 40

var out: String
var fight: BattleScreen
var battle: Battle
var count: int = 0
var lines: PackedStringArray = []


func _initialize() -> void:
	_run.call_deferred()


func _arg(key: String, default: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	return args[args.find(key) + 1] if args.has(key) else default


func _run() -> void:
	out = _arg("--out", "user://film-duel")
	DirAccess.make_dir_recursive_absolute(out)
	var save: GameSave = GameSave.of(root)
	save.use_file("user://tests/capture/film-duel-%s.json" % out.md5_text())
	var titans: GameTitans = GameTitans.of(root)
	var party: Party = Party.open(save, titans)
	var level: int = int(_arg("--level", "12"))
	party.fighters.clear()
	party.fighters.append(Fighter.make(titans, _arg("--mine", "cinderpup"), level))
	var foe: Array[Fighter] = [Fighter.make(titans, _arg("--foe", "blazehound"), level)]
	battle = Battle.start(party, foe, false, 7)
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(battle, "Ready!")
	FightPace.attach(fight, true)
	BattleScreen.shows_in_scripts = true
	battle.said.connect(func(text: String, who: String) -> void: lines.append("%d %s %s" % [count, who, text]))
	RenderingServer.render_loop_enabled = false
	for word: String in _arg("--press", "0.25").split(","):
		for i: int in 40:
			await process_frame
		await _attack(word)
	var file := FileAccess.open(out + "/lines.txt", FileAccess.WRITE)
	file.store_string("\n".join(lines) + "\n")
	file.close()
	print("frames ", count)
	quit()


func args_has(key: String) -> bool:
	return OS.get_cmdline_user_args().has(key)


func _attack(word: String) -> void:
	battle.mine().hurt = 0
	battle.foe().hurt = 0
	battle.fired_up = false
	battle.phase = Battle.Phase.ENEMY
	fight.refresh()
	lines.append("%d --- %s" % [count, word])
	battle.incoming_big = args_has("--big")
	fight._wound_up = args_has("--brief")
	battle._attack_us(battle.moves_of(battle.foe())[int(_arg("--move", "1"))])
	fight._after_action()
	var answers: int = int(word.get_slice("x", 1)) if word.contains("x") else 0
	var before: float = float(word.get_slice("x", 0)) if word[0].is_valid_int() else -1.0
	var after: int = 0
	for frame: int in 1500:
		var rounds: int = battle.chain_round()
		battle.foe_answers = 99.0 if rounds < answers else 0.0
		if battle.phase == Battle.Phase.DODGE and fight.show_playing() == null:
			var left: float = battle.ring_time() - fight.dodge_time
			var misses: bool = word.ends_with("!") and rounds >= answers
			match word:
				"spam":
					if frame % 10 == 0:
						fight.press_dodge()
				"early":
					if (left < 1.15 and battle.stumbles == 0) or left <= 0.25:
						fight.press_dodge()
				_:
					if before >= 0.0 and not misses and left <= minf(before, battle.counter_window() * 0.8 if before < BattleRules.DODGE_COUNTER else before) + 0.001:
						fight.press_dodge()
		elif battle.phase != Battle.Phase.DODGE:
			after += 1
		await _picture()
		if after > TAIL and fight.camera.shot_name == "wide" and not fight.camera.moving() and not fight.fx.acting():
			return


func _picture() -> void:
	if count % int(_arg("--every", "1")) != 0:
		await process_frame
		count += 1
		return
	RenderingServer.render_loop_enabled = true
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_jpg("%s/%05d.jpg" % [out, count], 0.94)
	RenderingServer.render_loop_enabled = false
	count += 1
