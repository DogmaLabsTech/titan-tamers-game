extends ChapterKit
## Chapter 5 and the ending (data/story/chapter5.json, data/story/credits.json) played on a made-up
## save with chapters 1 to 4 done and a full team of six, with restarts between the phases:
## the road to Starfall Summit, Juno's last fight and her teaming up (Big Potions), Sol and the
## Star Badge; then (restarted) Hackerlord on the Summit Trail, Darklord straight after him, the
## five crests shining, Diamondknite joining (at home: the team is full), the trip home to
## Hearthfield, the Island Champion talk, `game_complete` and the credits (ended by a tap); then
## (restarted) nothing replays and nothing is given twice, the map's goal says to find the
## star gate (test_star_gate.gd goes on from there), Hazel's rematch is at the rematch levels and pays a champion's prize once, the
## summit's rare titans come out, and the credits also end by mouse, keyboard and controller.


func run() -> void:
	if not await open_story("chapter5-save", 5, team(6, 30)):
		return
	match phase():
		1:
			await the_summit()
			next_phase()
		2:
			await the_ending()
			next_phase()
		_:
			await after_the_ending()
			clear()
	finish()


func the_summit() -> void:
	await nothing_replays("chapters 1 to 4 are done")
	check(title().contains("Starfall Summit"), "the goal line points to the summit (%s)" % title())
	await travel_by_sign("starfall-summit")
	var said: String = await talk_through("Rowan's message")
	check(said.contains("Starfall Summit!"), "Rowan's message greets the summit (%s)" % said)
	await calm()
	said = await talk_to_person("lumi")
	check(said.contains("five crests"), "Stargazer Lumi tells the crests' story (%s)" % said)
	await into_wild("starfall-summit")
	var potions: int = party().item_count(GameItems.BIG_POTION)
	said = await called_fight("juno_5", 120)
	check(said.contains("One more fight"), "Juno fights one last time (%s)" % said)
	said += await rest_of_talk("Juno teams up")
	await calm()
	check(said.contains("Let's stop him together"), "then she teams up (%s)" % said)
	check(party().item_count(GameItems.BIG_POTION) == potions + 3 and saved_flags().has("juno_team"), "she gives 3 Big Potions, saved")
	await out_of_wild()
	var talks: Array[String] = await gym_fight()
	check(talks[0].contains("Sol: I'm Sol."), "Sol has his own lines (%s)" % talks[0])
	check(talks[1].contains("Star Badge") and talks[1].contains("Hackerlord"), "Sol hands over the badge and points to Hackerlord (%s)" % talks[1])
	check(party().badges.count("star") == 1 and saved_flags().has("got_star"), "the Star Badge once, saved")
	check(title().contains("Hackerlord"), "the goal line says to stop Hackerlord (%s)" % title())


func out_of_wild() -> void:
	await stand(PlaceMaps.world(travel().area, Vector2(0.0, -10.0)))


func the_ending() -> void:
	await be_in("starfall-summit")
	await nothing_replays("Juno and Sol")
	await into_wild("starfall-summit")
	var said: String = await called_fight("hackerlord_5", 250, "villain")
	check(said.contains("Master... I need help!"), "Hackerlord calls for help (%s)" % said)
	said = await called_fight("darklord", 400, "villain")
	check(said.contains("Juno: Look out!") and said.contains("I am Darklord") and said.contains("don't want to obey me"), "Darklord comes, fights and loses (%s)" % said)
	check(saved_flags().has("beat_darklord"), "beating Darklord is saved")
	said = await talk_through("Juno comes", false)
	check(said.contains("You beat Darklord!"), "Juno runs up (%s)" % said)
	await until(func() -> bool: return story().crests != null, "the crests to shine")
	if story().crests != null:
		check(story().crests.balls.size() == 5, "five crests shine")
		check(story().music_now == "ending", "the ending's tune plays")
	said = await talk_through("the crests shine")
	check(said.contains("five crests shine together") and said.contains("Diamondknite wants to join"), "the static clears and Diamondknite comes (%s)" % said)
	var knights: Array = party().fighters.filter(func(f: Fighter) -> bool: return f.id == "diamondknite")
	check(knights.size() == 1, "Diamondknite joins once")
	check(party().fighters.size() == 7 and party().fighters[6].id == "diamondknite" and not party().team().has(knights[0]),
			"the team was full, so Diamondknite waits at home")
	check(saved_flags().has("got_diamondknite"), "the gift is saved")
	await until(func() -> bool: return travel().area == GamePlaces.HEARTHFIELD and not travel().travelling(), "the trip home")
	check(travel().area == GamePlaces.HEARTHFIELD, "everyone meets in Hearthfield")
	said += await rest_of_talk("the champion talk")
	check(said.contains("Grandpa Rowan: Welcome home!") and said.contains("Island Champion") and said.contains("Marlo:"), "Rowan names the Island Champion, with everyone (%s)" % said)
	await until(func() -> bool: return story().credits != null, "the credits")
	var roll: CreditsRoll = story().credits
	check(saved_flags().has("game_complete"), "the game is complete, saved before the credits")
	if roll != null:
		await until(func() -> bool: return roll.showing() and roll.time > CreditsRoll.SKIP_AFTER, "the credits to roll")
		var words: String = " ".join(roll.column.get_children().filter(func(n: Node) -> bool: return n is Label).map(func(l: Label) -> String: return l.text))
		check(words.contains("39 of the titans drawn by") and words.contains("Benny"), "the credits name who drew and who made it (%s)" % words)
		check(GameAudio.of(root).current == "ending", "the credits play the ending tune")
		check(screen().tamer().held, "the tamer waits during the credits")
		await tap(roll.catcher)
	await until(func() -> bool: return story().credits == null, "the credits to end by a tap")
	said = await rest_of_talk("the after-game tip")
	check(said.contains("Rare titans"), "a tip tells of the after-game (%s)" % said)
	check(said.contains("The old star gate in Whisper Meadow is glowing"), "and Rowan's message of the star gate (%s)" % said)
	await calm()
	check(saved_flags().has("gate_told"), "said once, saved")
	check(not screen().tamer().held and travel().area == GamePlaces.HEARTHFIELD, "the player roams Hearthfield again")
	check(title().contains("star gate"), "the goal line leads to the star gate (%s)" % title())


func after_the_ending() -> void:
	await nothing_replays("the ending")
	var fighters: int = party().fighters.size()
	for hook_name: String in ["open", "flag:beat_darklord", "flag:crests_shone", "flag:got_diamondknite"]:
		story().hook(hook_name)
	await nothing_replays("the ending's hooks again")
	check(party().fighters.size() == fighters and party().fighters.filter(func(f: Fighter) -> bool: return f.id == "diamondknite").size() == 1,
			"a second run gives nothing more")
	await the_map_goal()
	await hazels_rematch()
	await rare_summit_titans()
	await credits_end_every_way()


func the_map_goal() -> void:
	await press_key(KEY_ESCAPE)
	await steps(2)
	var menu: PauseMenu = screen().get_node("PauseMenu") as PauseMenu
	check(menu.is_open(), "the pause menu opens")
	await tap(menu.main_button("Map"))
	await steps(2)
	var map: PauseMap = menu.stack[-1] as PauseMap if not menu.stack.is_empty() else null
	check(map != null and map.goal_label.text.contains("star gate"), "the map shows the story's goal (%s)" % (map.goal_label.text if map != null else ""))
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ESCAPE)
	await steps(3)
	check(not menu.is_open(), "the pause menu closes")


func hazels_rematch() -> void:
	for round: int in 2:
		var coins: int = party().coins
		var talks: Array[String] = await gym_fight_levels()
		if round == 0:
			check(talks[0].contains("rematch"), "Hazel asks the champion for a rematch (%s)" % talks[0])
			check(talks[1].contains("champion's prize") and party().coins == coins + BattleRules.REMATCH_COINS + 200,
					"the first rematch win pays a champion's prize (%d)" % (party().coins - coins))
			check(saved_flags().has("rematch_first_1"), "the rematch prize is saved")
		else:
			check(talks[1].is_empty() and party().coins == coins + BattleRules.REMATCH_COINS, "a second rematch pays its few coins (%d)" % (party().coins - coins))
		check(party().badges.count("first") == 1, "no second badge")
		await out_of_room()


## A gym fight (as gym_fight) that also checks the leader fights at the rematch levels.
func gym_fight_levels() -> Array[String]:
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	(screen().get_node("Doors") as BuildingDoors).start_inside("gym", rooms.counter_spot("gym"), 0.0)
	await steps(6)
	await calm()
	await press_key(KEY_ENTER)
	# The leader talks once a visit (the second round here comes straight back in, so no new visit).
	await until(func() -> bool: return story().box.is_open() or life().panel.visible, "Hazel or the question")
	var intro: String = await talk_through("Hazel talks") if story().box.is_open() else ""
	await until(func() -> bool: return life().panel.visible, "the gym's question")
	await click(life().panel_buttons.get_node("Fight") as Button)
	await steps(2)
	if fight() == null:
		check(false, "the rematch starts")
		return [intro, ""]
	var levels: Array = fight().battle.foes.map(func(f: Fighter) -> int: return f.level)
	var wanted: Array = GameGyms.of("first")["team"].map(func(e: Array) -> int: return GameGyms.rematch_level(int(e[1])))
	check(levels == wanted and levels.all(func(l: int) -> bool: return l >= GameGyms.REMATCH_FLOOR), "the rematch is at higher levels (%s)" % [levels])
	await win_fight()
	var after: String = await rest_of_talk("after the rematch")
	await calm()
	return [intro, after]


func rare_summit_titans() -> void:
	travel().go_now(GamePlaces.HEARTHFIELD)
	await steps(3)
	var home: WildLife = life().wild
	check(home.rare == (["fossiblaze"] as Array[String]) and not home.titans_here().has("fossiblaze"), "Fossiblaze woke up in the wild area at home, a rare one (%s)" % [home.rare])
	check(range(200).any(func(_i: int) -> bool: return home.pick_species() == "fossiblaze"), "and is met now and then")
	travel().go_now("starfall-summit")
	await steps(3)
	var wild: WildLife = travel().place.wild
	check(wild.rare == (["obsidraan", "crownadon", "nibula"] as Array[String]), "Obsidraan, Crownadon and Nibula live on the Summit Trail now (%s)" % [wild.rare])
	var met: Dictionary = {}
	for i: int in 300:
		var species: String = wild.pick_species()
		if wild.rare.has(species):
			met[species] = true
			var level: int = wild.level_for(true, species)
			check(level >= 40 and level <= 45, "a rare one is at a high level (%d)" % level)
	check(met.size() == 3, "all three are met now and then (%s)" % [met.keys()])
	check(not travel().place.wild.pool.has("obsidraan"), "they are rare, not in the usual pool")


func credits_end_every_way() -> void:
	var ways: Array[Callable] = [
		func(roll: CreditsRoll) -> void: await click(roll.catcher),
		func(_roll: CreditsRoll) -> void: await press_key(KEY_ENTER),
		func(_roll: CreditsRoll) -> void: await press_button(JOY_BUTTON_A),
		func(_roll: CreditsRoll) -> void: await press_button(JOY_BUTTON_B),
		func(_roll: CreditsRoll) -> void: await press_key(KEY_ESCAPE),
	]
	for way: Callable in ways:
		var roll: CreditsRoll = CreditsRoll.make()
		var ended: Array[bool] = [false]
		roll.finished.connect(func() -> void: ended[0] = true)
		story().add_child(roll)
		await steps(2)
		await way.call(roll)
		check(not ended[0], "a press in the first second does not skip the credits")
		await until(func() -> bool: return roll.time > CreditsRoll.SKIP_AFTER, "a second of credits")
		await way.call(roll)
		await steps(2)
		check(ended[0] and not is_instance_valid(roll), "the credits end by %s" % way)
		check(current_scene is StoryScreen and not (screen().get_node("PauseMenu") as PauseMenu).is_open(), "and nothing else takes the press")
