extends QuestPlay
## The secret quest "The Lamp Riddle" played whole with a controller. Phase 1: Skipper Finn, two of the glasses. Phase 2: opened
## again, the third, the riddle, the lamps wrong (twice, for the hint) and right. Phase 3: the boat, into a rock once, closed
## halfway. Phase 4: home.


func run() -> void:
	quest = "lamp-riddle"
	match phase():
		1:
			await glasses()
			next_phase()
		2:
			await riddle()
			next_phase()
		3:
			await boat_out()
			next_phase()
		4:
			await boat_home()
			clear()
	finish()


func pick_up(id: String, off: Array) -> void:
	var glass: Vector3 = thing(id).global_position
	await stand(glass + Vector3(off[0], 0.0, off[1]))
	await walk_to(glass, "to " + id, func() -> bool: return quests().prompt.visible)
	await pad_prompt(id)
	await calm()
	check(thing(id) == null, "%s is taken along" % id)


func glasses() -> void:
	await begin(tamer_in("shellport", [0.0, 12.5], 5))
	check(thing("lamp-red") == null and thing("lamp-posts") == null, "nothing is there before")
	var said: String = await pad_talk("finn")
	check(said.contains("Bean") and has("started") and title().contains("red glass"), "Finn asks for help (%s; %s)" % [said, title()])
	await pick_up("lamp-red", [2.2, 0.6])
	check(title().contains("green glass"), "the goal goes on (%s)" % title())
	await pick_up("lamp-blue", [-1.0, 2.0])
	check(title().contains("green glass") and parts() == 0, "in any order (%s)" % title())


func riddle() -> void:
	await begin()
	check(thing("lamp-red") == null and thing("lamp-green") != null, "opened again, one glass is left")
	await stand(thing("lamp-note").global_position + Vector3(1.0, 0.0, 0.6))
	check(not quests().prompt.visible, "the note is for later")
	await pick_up("lamp-green", [0.4, 1.8])
	check(parts() == 1 and title().contains("Read the riddle"), "part 1 is done (%s)" % title())
	await stand(thing("lamp-note").global_position + Vector3(1.0, 0.0, 0.6))
	check((await pad_prompt("the riddle")).contains("strawberry"), "the riddle can be read")
	await calm()
	var lamps: QuestOrder = thing("lamp-posts") as QuestOrder
	for k: int in 2:
		await at_lamp(lamps, 2)
		await at_lamp(lamps, 1)
		if k == 0:
			check((await talk_through("wrong")).contains("frog"), "a wrong one says to think again")
			await calm()
		check(lamps.lit.is_empty(), "and all go out")
	await steps(60)
	check(lamps._looks[2].emission_energy_multiplier > 0.2, "after two mistakes the next one glows")
	for i: int in [2, 0, 3, 1]:
		await at_lamp(lamps, i)
	check(has("lit"), "the lamps are lit")
	check((await talk_through("lit")).contains("no rock"), "and there is the boat")
	await calm()
	check(parts() == 2 and thing("lamp-boat") != null, "part 2 is done")


func at_lamp(lamps: QuestOrder, i: int) -> void:
	await stand(lamps._posts[i].global_position + Vector3(0.85, 0.0, 0.0))
	check(quests().prompt.text == QuestOrder.LIGHT, "lamp %d can be lit" % i)
	await pad_prompt("lamp %d" % i, false)


func sail(way: String) -> void:
	var boat: QuestBoat = thing("lamp-boat") as QuestBoat
	await stand(boat._lamps[way].global_position + Vector3(1.0, 0.0, 0.0))
	await until(func() -> bool: return quests().prompt.visible, "the %s lamp's button" % way)
	check(quests().prompt.text == QuestBoat.SHINE[way], "it is the %s lamp's (%s)" % [way, quests().prompt.text])
	await pad_prompt("shine " + way, false)


func boat_out() -> void:
	await begin()
	var boat: QuestBoat = thing("lamp-boat") as QuestBoat
	await sail("yellow")
	check((await talk_through("bonk")).contains("BONK"), "into the rock: bonk")
	await calm()
	await until(func() -> bool: return boat.course.is_empty(), "the boat to be back")
	check(boat.at_stop == 0 and not has("lamp-boat-1"), "nothing is lost")
	check(quests().over == boat and quests().shot != null, "the view stands over the river")
	await sail("blue")
	await until(func() -> bool: return has("lamp-boat-1"), "the first stretch")


func boat_home() -> void:
	await begin()
	var boat: QuestBoat = thing("lamp-boat") as QuestBoat
	check(boat.at_stop == 1, "opened again: the boat waits where it was")
	var coins: int = party().coins
	await sail("yellow")
	await until(func() -> bool: return has("lamp-boat-2"), "the second stretch")
	await sail("blue")
	var said: String = await talk_through("Bean is home")
	await calm()
	check(quests().shot == null and screen().camera().is_current(), "the view is the tamer's own again")
	check(said.contains("not scared") and said.contains("Skipper Finn: Bean!"), "Bean and Finn are glad (%s)" % said)
	await over_and_done(coins, 150, {"lucky-charm": 1})
	check((await pad_talk("finn")).contains("home for supper"), "Finn has something new to say")
