extends QuestPlay
## The secret quest "The Upside-Down Storehouse" played whole with a controller. Phase 1: not before The Sleepy Bay, then Toby's
## riddle, the clock, the door behind the mill, closed inside. Phase 2: the crates (one push too many, the lever, the way
## across), the three hoods with a wrong guess each, Whist lost to. Phase 3: Whist beaten, the letter, Toby.


func run() -> void:
	quest = "upside-down-storehouse"
	match phase():
		1:
			await riddle()
			next_phase()
		2:
			await crates()
			next_phase()
		3:
			await whist()
			clear()
	finish()


func doors() -> BuildingDoors:
	return screen().get_node("Doors") as BuildingDoors


func to_door() -> void:
	await stand(thing("store-door").to_global(Vector3(0.0, 0.0, 1.2)))
	await until(func() -> bool: return quests().prompt.visible, "the door's button", 200)


func go_in() -> void:
	await to_door()
	check(quests().prompt.text == QuestDoor.GO_IN, "the door is open (%s)" % quests().prompt.text)
	await pad_prompt("in", false)
	await until(func() -> bool: return doors().in_hidden() and doors().trip == BuildingDoors.Trip.INSIDE, "the room")


func riddle() -> void:
	await begin(tamer_in("cinder-hollow", [0.0, 12.5], 5))
	check((await pad_talk("toby")).contains("sleepy titans"), "before The Sleepy Bay Toby only wonders")
	await to_door()
	check((await pad_prompt("the door")).contains("no handle"), "the door is a riddle")
	await begin(tamer_in("cinder-hollow", [0.0, 12.5], 5, ["beat_pinch_1", "beat_lull_1"], ["gray-egg", "sleepy-bay"]))
	var said: String = await pad_talk("toby")
	check(said.contains("cannot clap") and has("started"), "Toby has a riddle (%s)" % said)
	await stand(thing("store-clock").global_position + Vector3(0.4, 0.0, 0.9))
	check((await pad_prompt("the clock")).contains("Knock three times"), "it is the clock")
	await calm()
	check(parts() == 1 and title().contains("Knock"), "part 1 is done (%s)" % title())
	await to_door()
	check(quests().prompt.text == "Knock" and (await pad_prompt("knock")).contains("Up is down"), "the door opens")
	await calm()
	await go_in()
	await close_here()
	check(screen().camera().is_current(), "the view is the tamer's")


func room_at(at: Vector3) -> void:
	await stand(at)
	await until(func() -> bool: return quests().prompt.visible, "a button there", 200)


func push(crates_: QuestCrates, from: Vector2i, count: int = 1) -> void:
	await room_at(crates_.spot_of(from))
	for k: int in count:
		var before: int = crates_.pushes
		await until(func() -> bool: return quests().prompt.visible and quests().prompt.text == QuestCrates.PUSH, "a crate to push from %s" % from, 200)
		await pad_prompt("push", false)
		check(crates_.pushes == before + 1, "it moves")
		await steps(40)
		if k + 1 < count:
			from += Vector2i(0, -1)
			await stand(crates_.spot_of(from))


func crates() -> void:
	await begin()
	check(not doors().is_inside() and QuestThing.spot("cinder-hollow", [6.0, -21.3]).distance_to(screen().tamer().global_position) < 1.5, "closed inside, the game opens before the door (%s; %s; door %s)" % [screen().tamer().global_position, saved().get("place"), thing("store-door").global_position])
	await go_in()
	var floor_: QuestCrates = thing("store-crates") as QuestCrates
	await push(floor_, Vector2i(4, 10), 3)
	await room_at(floor_._lever.global_position + Vector3(0.9, 0.0, 0.0))
	check(quests().prompt.text == QuestCrates.AGAIN, "the lever starts over")
	await pad_prompt("the lever", false)
	await steps(5)
	check(floor_.crates.has(Vector2i(4, 9)) and floor_.crates.has(Vector2i(3, 8)), "every crate is back")
	await push(floor_, Vector2i(3, 9), 2)
	check(floor_.holes.size() == 1, "one hole is full")
	await push(floor_, Vector2i(4, 10))
	await push(floor_, Vector2i(5, 8))
	await push(floor_, Vector2i(3, 9), 3)
	check(floor_.holes.is_empty(), "both holes are full")
	await stand(floor_.spot_of(Vector2i(3, 8)))
	await walk_to(floor_.spot_of(Vector2i(3, 4)), "across", func() -> bool: return has("across"))
	check((await talk_through("across")).contains("Three hoods"), "three hoods wait")
	await calm()
	var hoods: QuestPick = thing("store-hoods") as QuestPick
	for i: int in 3:
		await room_at(hoods._nodes[i].global_position + Vector3(0.0, 0.0, 1.1))
		check((await pad_prompt("hood %d" % i)).contains(["party", "nobody", "stand on my head"][i]), "hood %d talks" % i)
		await calm()
	await room_at(hoods._nodes[0].global_position + Vector3(0.0, 0.0, 1.1))
	check((await pad_prompt("a wrong hood")).contains("only a helper"), "not this one")
	await calm()
	await room_at(hoods._nodes[1].global_position + Vector3(0.0, 0.0, 1.1))
	await pad_prompt("the real one", false)
	await until(func() -> bool: return story().box.is_open(), "Whist to speak")
	await lose_against("whist_1")
	check(has("found") and not party().has_flag("beat_whist_1"), "Whist won")


func whist() -> void:
	await begin()
	check(title().contains("Beat Whist"), "the goal is Whist (%s)" % title())
	await go_in()
	var floor_: QuestCrates = thing("store-crates") as QuestCrates
	check(floor_.holes.is_empty(), "the way across is still there")
	await room_at(thing("store-whist").global_position + Vector3(0.0, 0.0, 1.2))
	check(quests().prompt.text == "Talk", "Whist can be talked to (%s, %s)" % [quests().prompt.text, quests().near])
	await pad_prompt("Whist", false)
	var said: String = await win_against("whist_1", 110)
	check(said.contains("Take the key") and said.contains("cave that snores"), "Whist gives up the key, a letter lies there (%s)" % said)
	check(thing("store-whist") == null and title().contains("Tell Toby"), "now to Toby (%s)" % title())
	await out_of_room()
	var coins: int = party().coins
	var balls: int = party().balls
	check((await pad_talk("toby")).contains("eggs never hatch"), "Toby hears it all")
	check(party().balls == balls + 5, "five balls")
	await over_and_done(coins, 250)
	check((await pad_talk("toby")).contains("sleep like a log"), "Toby sleeps well")
