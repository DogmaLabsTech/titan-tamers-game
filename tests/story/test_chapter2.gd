extends ChapterKit
## Chapter 2 (data/story/chapter2.json) played on a made-up save with chapter 1 done, with restarts
## between the phases: the road to Shellport, Grandpa Rowan's message on arrival, a townsperson,
## Hackeen in Tide Flats (his own titan model, the villain tune, a fight he pays for once), Rowan's
## message after it; then (restarted) a trainer who spots the tamer, Marlo (in his own colours) and
## the Tide Badge handed over once with Rowan's closing message and the road to Cinder Hollow; then
## (restarted) nothing replays, Hackeen stays away, a rematch hands nothing over again, and a
## leader's line event runs before the gym's question.


func run() -> void:
	if not await open_story("chapter2-save", 2, team(3, 14)):
		return
	match phase():
		1:
			await tide_flats()
			next_phase()
		2:
			await the_gym()
			next_phase()
		_:
			await after_the_badge()
			clear()
	finish()


func tide_flats() -> void:
	await nothing_replays("chapter 1 is done")
	check(title().contains("Shellport"), "the goal line points to Shellport (%s)" % title())
	await travel_by_sign("shellport")
	var said: String = await talk_through("Rowan's message")
	check(said.contains("Grandpa Rowan (message)") and said.contains("Shellport"), "Rowan's message greets Shellport (%s)" % said)
	await calm()
	check(saved_flags().has("ch2_arrived"), "arriving is saved")
	check(title().contains("Tide Flats"), "the goal line says to look in Tide Flats (%s)" % title())
	var pause: Button = (screen().get_node("PauseMenu") as PauseMenu).button
	var goal: Label = screen().get_node("Title") as Label
	check(goal.get_global_rect().position.x >= pause.get_global_rect().end.x, "a long goal line starts right of the Pause button (%s, %s)" % [goal.get_global_rect(), pause.get_global_rect()])
	var purse: Purse = life().purse
	check(goal.get_global_rect().end.x <= purse.get_global_rect().position.x, "a long goal line ends left of the coins (%s, %s)" % [goal.get_global_rect(), purse.get_global_rect()])
	said = await talk_to_person("pim")
	check(said.contains("Captain Pim: Our harbour lamp"), "Captain Pim tells of the lamp (%s)" % said)
	await into_wild("shellport")
	said = await called_fight("hackeen_1", 100, "villain")
	check(said.contains("Hackeen: Hee hee! I'm Hackeen!") and said.contains("No fair!"), "Hackeen talks before and after (%s)" % said)
	said += await rest_of_talk("Rowan's message after Hackeen")
	check(said.contains("Grandpa Rowan (message): Hackeen? Then Hackerlord"), "Rowan's message after it says Hackerlord is behind it (%s)" % said)
	await calm()
	check(story().music_now.is_empty(), "the villain tune stops after the scene")
	check(title().contains("Marlo"), "the goal line points to Marlo (%s)" % title())


func the_gym() -> void:
	check(party().has_flag("beat_hackeen_1") and party().has_flag("ch2_arrived"), "after the restart the story remembers")
	await be_in("shellport")
	await nothing_replays("Hackeen's scene")
	await into_wild("shellport")
	await nothing_replays("Hackeen does not come again")
	var said: String = await trainer_spots("coral", "shellport")
	check(said.contains("Coral: Hi!") and said.contains("Wow, you are fast!"), "Coral spots and fights (%s)" % said)
	var coins: int = party().coins
	var talks: Array[String] = await gym_fight()
	check(talks[0].contains("Marlo: Ahoy! I'm Marlo"), "Marlo has his own lines (%s)" % talks[0])
	var keeper: Node3D = (screen().get_node("RoomLife") as RoomLife).keeper_of("Gym")
	check(keeper.scene_file_path == PeopleLooks.leader_path("marlo") and not PeoplePaint.meshes_of(keeper).is_empty(),
			"the gym's leader is Marlo himself, not Hazel (%s)" % keeper.scene_file_path)
	check(talks[1].contains("Tide Badge") and talks[1].contains("Cinder Hollow"), "Marlo hands over the badge, then Rowan's message (%s)" % talks[1])
	check(party().badges.count("tide") == 1 and party().coins == coins + int(GameGyms.of("tide")["prize"]), "the Tide Badge once, with its prize")
	for flag: String in ["got_tide", "ch2_done", "road_cinder-hollow"]:
		check(saved_flags().has(flag), "saved: " + flag)
	check(title().contains("Cinder Hollow"), "the goal line points on to Cinder Hollow (%s)" % title())
	await out_of_room()
	travel().go_now(GamePlaces.HEARTHFIELD)
	await steps(3)
	keeper = (screen().get_node("RoomLife") as RoomLife).keeper_of("Gym")
	check(keeper.scene_file_path == PeopleLooks.leader_path("hazel"), "back home the gym's leader is Hazel again (%s)" % keeper.scene_file_path)


func after_the_badge() -> void:
	await nothing_replays("the badge and the closing message")
	await be_in("shellport")
	await nothing_replays("arriving again")
	var said: String = await talk_to_person("shelly")
	check(said.contains("Splashy"), "Shelly knows about the badge (%s)" % said)
	await into_wild("shellport")
	await walk_north(14.0)
	await nothing_replays("no Hackeen after the badge")
	# A leader's line event runs before the gym's question (it may set what the question asks).
	story().book.events["probe_before_question"] = {"set": ["probe_flag"]}
	(story().book.people["marlo"]["lines"] as Array)[1]["then"] = "probe_before_question"
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	(screen().get_node("Doors") as BuildingDoors).start_inside("gym", rooms.counter_spot("gym"), 0.0)
	await steps(6)
	await press_key(KEY_ENTER)
	said = await talk_through("Marlo again")
	check(said.contains("Back for more?"), "Marlo greets a winner (%s)" % said)
	await until(func() -> bool: return life().panel.visible, "the gym's question")
	check(party().has_flag("probe_flag"), "the leader's event ran before the question opened")
	(story().book.people["marlo"]["lines"] as Array)[1].erase("then")
	await click(life().panel_buttons.get_node("Fight") as Button)
	await steps(2)
	var foes: Array = fight().battle.foes.map(func(f: Fighter) -> int: return f.level) if fight() != null else []
	check(foes == GameGyms.of("tide")["team"].map(func(e: Array) -> int: return int(e[1])), "before the ending a rematch is at the gym's own levels (%s)" % [foes])
	var coins: int = party().coins
	await win_fight()
	await steps(20)
	check(not story().box.is_open() and life().badge_card == null, "a rematch hands nothing over again")
	check(party().badges.count("tide") == 1 and party().coins == coins + BattleRules.REMATCH_COINS, "a rematch pays its few coins, no second badge")
