extends QuestKit
## The secret quest "The Gray Egg" played whole on a made-up save, by the stick, the button and the talking box. Phase 1:
## Poppy among the town's passers-by, her secret, the nest, the prints (each wrong trail once), and the game closed on the way.
## Phase 2: on from there to the stump. Phase 3: the pipes (mistakes, the hint, hearing a tune again). Phase 4: closed in the
## middle of them and opened again, the door, Pinch lost to once and then beaten. Phase 5: opened again: the egg home, hatched, the prize once, and everybody's words after it.


func run() -> void:
	match phase():
		1:
			await the_secret()
			next_phase()
		2:
			await the_trail()
			next_phase()
		3:
			await the_tunes()
			next_phase()
		4:
			await pinch()
			next_phase()
		5:
			await home_again()
			clear()
	finish()


func begin(new_save: Dictionary = {}) -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/gray-egg.json" % checkout
	await open_again(new_save)
	await calm()


func the_secret() -> void:
	await begin(one_badge(Vector3(-8.0, 0.05, 2.0)))
	check(quests().things.is_empty() == false and thing("gray-nest") == null and thing("gray-prints") == null, "no nest and no prints before the secret (%s)" % [quests().things.keys()])
	check(not saved().has(QuestLog.FIELD), "a save without a quest has no section for them")
	check(not PauseQuests.any_found(party()), "and the pause menu says nothing")
	check((await talk_to_passer_by("mabel")).contains("Mabel: You have a badge"), "a passer-by has a name and something to say")
	check((await talk_to_passer_by("sunny")).contains("ask her why"), "one of them hints at Poppy")
	# The old stump is there to wonder about.
	await stand(thing("gray-stump").global_position + Vector3(0.0, 0.0, -1.5))
	check((await press_prompt("the stump before")).contains("no handle"), "the stump is a riddle before the quest")
	var said: String = await talk_to_passer_by("poppy")
	check(said.contains("keep a secret") and said.contains("titan nest") and said.contains("gray and cold"), "Poppy tells her secret (%s)" % said)
	check(saved()[QuestLog.FIELD] == {"done": {EGG: ["started"]}, "follow": EGG}, "the quest is in the player's save (%s)" % saved().get(QuestLog.FIELD))
	check(title() == quests().goal() and title().contains("nest"), "the goal line is the quest's (%s)" % title())
	await until(func() -> bool: return is_instance_valid(quests().note), "the note of a quest found")
	check((quests().note.find_child("Big", true, false) as Label).text == "The Gray Egg", "a note says which")
	check((await talk_to_passer_by("poppy")).contains("very top of the park"), "Poppy says again where to go")
	check(quests().notes.is_empty(), "the quest is found once")
	# The nest.
	await stand(park(-12.6, -44.6))
	await walk_up_to("gray-nest", Vector3.ZERO)
	check((thing("gray-nest") as QuestNest).eggs.size() == 2, "two eggs are in the nest")
	check((await press_prompt("the nest")).contains("closed eye"), "the prints are found")
	await calm()
	check(quests().book().parts_done(EGG, log_now()) == 1 and title().contains("boot prints"), "part 1 is done (%s)" % title())
	check(thing("gray-prints") != null, "the prints are there now")
	check((await press_prompt("the nest again")).contains("still gone"), "the nest says what is missing")
	await calm()
	# The first leg: the wrong trail, then the right one.
	await stand(park(-15.2, -48.6))
	await follow_trail("gray-prints", 0, "paw")
	check((await talk_through("the paws' end")).contains("wrong prints"), "the paws lead to a titan's bed")
	await calm()
	check((thing("gray-prints") as QuestPrints).leg == 0, "and the fork is still there")
	await stand(park(-14.6, -46.4))
	await follow_trail("gray-prints", 0, "eye")
	await steps(3)
	check((thing("gray-prints") as QuestPrints).leg == 1, "the closed eye leads on")
	check(saved()[QuestLog.FIELD]["done"][EGG].has("gray-prints-1"), "a leg walked is kept")


func the_trail() -> void:
	await begin()
	check(title().contains("boot prints") and (thing("gray-prints") as QuestPrints).leg == 1, "opened again, the prints go on where they were")
	for wrong: Array in [["star", "Stars under their boots"], ["duck", "Quack"]]:
		await stand(park(-3.0, -31.0))
		await follow_trail("gray-prints", 1, wrong[0])
		check((await talk_through("the %s prints' end" % wrong[0])).contains(wrong[1]), "the %s prints are somebody else's" % wrong[0])
		await calm()
	await stand(park(-4.6, -32.1))
	await follow_trail("gray-prints", 1, "eye")
	await steps(3)
	check((thing("gray-prints") as QuestPrints).leg == 2, "the second leg is done")
	await follow_trail("gray-prints", 2, "eye")
	check((await talk_through("the prints' end")).contains("no handle"), "they end at the stump")
	await calm()
	check(quests().book().parts_done(EGG, log_now()) == 2 and title().contains("tunes"), "part 2 is done (%s)" % title())


func the_tunes() -> void:
	await begin()
	# The first tune, with some mistakes: nothing is lost, and the next pipe glows.
	var lock: QuestPipes = pipes("gray-stump")
	await stand(park(-11.2, -25.6))
	await walk_to(park(-11.2, -23.4), "to the pipes")
	await until(func() -> bool: return lock.now == QuestPipes.Now.TURN, "the first tune")
	check(str(lock.played) == "[0, 2, 1]", "it whistles its tune (%s)" % [lock.played])
	for i: int in QuestPipes.TRIES:
		await blow("gray-stump", 3)
		check(lock.right == 0 and lock.tune == 0 and lock.now == QuestPipes.Now.WAIT, "a wrong pipe only hoots")
	await until(func() -> bool: return lock.now == QuestPipes.Now.TURN, "the tune again")
	await steps(40)
	check(lock._looks[0].emission_energy_multiplier > lock._looks[1].emission_energy_multiplier + 0.2, "after some mistakes the right pipe glows")
	for pipe: int in [0, 2, 1]:
		await blow("gray-stump", pipe)
	check(lock.tune == 1, "the first tune is right")
	await until(func() -> bool: return lock.now == QuestPipes.Now.TURN, "the second tune")
	await stand(thing("gray-stump").global_position + Vector3(0.0, 0.0, -1.5))
	check(quests().prompt.text == QuestPipes.LISTEN, "at the door the tune can be heard again")
	await press_prompt("listen again", false)
	check(lock.now == QuestPipes.Now.TUNE, "and it plays")


func pinch() -> void:
	await begin()
	check(pipes("gray-stump").tune == 1 and pipes("gray-stump").open == 0.0, "opened again, the first tune is still done")
	await stand(park(-11.2, -23.4))
	await whistle_all("gray-stump")
	check(log_now().has("quest.gray-egg.open"), "the last tune opens the door")
	var said: String = await talk_through("Pinch comes out", false)
	check(said.contains("I am in the Hush") and said.contains("never hatch"), "Pinch says who they are (%s)" % said)
	await until(func() -> bool: return fight() != null, "Pinch's fight")
	check(fight().battle.is_trainer() and fight().battle.foes.map(func(f: Fighter) -> int: return f.level) == [10, 10], "two levels under the player's best (%s)" % [fight().battle.foes.map(func(f: Fighter) -> int: return f.level)])
	await lose()
	check(not log_now().has("quest.gray-egg.egg"), "lost: the egg stays with Pinch")
	check((await talk_through("Pinch won")).contains("stays with the Hush"), "Pinch keeps it")
	# The healer's card, unless the last press took it along.
	await steps(20)
	if life().panel.visible and life().panel_buttons.get_child_count() > 0:
		await tap(life().panel_buttons.get_child(0) as Button)
	await calm()
	check(title().contains("Pinch"), "the goal is to get it back (%s)" % title())
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	if doors.is_inside():
		await out_of_room()
	await stand(thing("gray-stump").global_position + Vector3(0.0, 0.0, -1.5))
	check(quests().prompt.text == "Knock", "they can knock and try again")
	await press_prompt("knocking", false)
	await talk_through("Pinch again", false)
	await until(func() -> bool: return fight() != null, "the second fight")
	var coins: int = party().coins
	await win_fight()
	said = await talk_through("Pinch lost")
	await calm()
	check(said.contains("Doctor Quell") and said.contains("still warm"), "won: a name slips out, and the egg is back (%s)" % said)
	check(party().coins == coins + 60, "Pinch pays")
	check(quests().book().parts_done(EGG, log_now()) == 3 and title().contains("Bring the warm egg"), "part 3 is done (%s)" % title())
	check(thing("gray-prints") == null, "the prints are gone")


func lose() -> void:
	await steps(2)
	fight().time_scale = 6.0
	for f: Fighter in party().team():
		f.hurt = f.max_hp()
	fight().battle._mine_down()
	fight()._after_action()
	await end_fight()


func home_again() -> void:
	await begin()
	check(title().contains("Bring the warm egg"), "opened again with the egg in hand (%s)" % title())
	await stand(thing("gray-stump").global_position + Vector3(0.0, 0.0, -1.5))
	check((await press_prompt("the empty room")).contains("WE MOVED"), "the stump is empty")
	await calm()
	check((await talk_to_passer_by("poppy")).contains("must not get cold"), "Poppy hurries the player")
	await stand(park(-13.4, -45.6))
	await walk_up_to("gray-nest", Vector3.ZERO)
	check(quests().prompt.text == "Put the egg back", "the egg can go home")
	var titans_before: int = party().fighters.size()
	var coins: int = party().coins
	var said: String = await press_prompt("the egg goes home")
	check(said.contains("It moves!"), "it moves (%s)" % said)
	await calm()
	check(said.contains("It hatched!") and said.contains("stop them"), "Poppy comes and is happy (%s)" % said)
	check(party().fighters.size() == titans_before + 1 and party().fighters[-1].species.id == "mossling" and party().fighters[-1].level == 5, "the little one joins")
	check(party().coins == coins + 150 and party().item_count("big-potion") == 1, "and there is a prize")
	check(quests().book().is_done(EGG, log_now()) and log_now().follow.is_empty() and not title().contains("Poppy"), "the quest is done, the goal line is the story's (%s)" % title())
	check(saved()["unknown_field"] == {"kept": true}, "the rest of the save is as it was")
	await begin()
	check(party().fighters.size() == titans_before + 1 and party().coins == coins + 150, "opened again: the prize came once")
	await nothing_replays("the quest's end")
	check((thing("gray-nest") as QuestNest).eggs.size() == 1, "one warm egg is left in the nest")
	check((await talk_to_passer_by("poppy")).contains("wakes up one day"), "Poppy keeps the gray egg")
	check((await talk_to_passer_by("sunny")).contains("smiles again"), "and Sunny is glad")
