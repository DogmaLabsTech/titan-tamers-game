extends QuestPlay
## The secret quest "Shh, Tiptoe!" played whole with a controller. Phase 1: not before the storehouse, Odette, the cave, seen by a
## lantern (and stood back), past both. Phase 2: opened again, the mirrors, Tiptoe lost to. Phase 3: Tiptoe beaten, the map, Odette.


func run() -> void:
	quest = "shh-tiptoe"
	match phase():
		1:
			await sneak()
			next_phase()
		2:
			await mirrors()
			next_phase()
		3:
			await tiptoe()
			clear()
	finish()


func doors() -> BuildingDoors:
	return screen().get_node("Doors") as BuildingDoors


func to_cave() -> void:
	await stand(thing("den-door").to_global(Vector3(0.0, 0.0, 1.2)))
	await until(func() -> bool: return quests().prompt.visible, "the cave's button", 200)


func go_in() -> void:
	await to_cave()
	check(quests().prompt.text == QuestDoor.GO_IN, "the cave is open (%s)" % quests().prompt.text)
	await pad_prompt("in", false)
	await until(func() -> bool: return doors().in_hidden() and doors().trip == BuildingDoors.Trip.INSIDE, "the cave")


func inside(x: float, z: float) -> Vector3:
	return QuestRoom.origin("den") + Vector3(x, 0.0, z)


## Waits until guard `i` is as far off to one side as it goes, walking away.
func wait_for_dark(guards: QuestSneak, i: int) -> void:
	await until(func() -> bool: return absf((guards.guards[i]["node"] as Node3D).global_position.x - inside(0, 0).x) > 3.0, "guard %d to be far" % i, 1500)


func sneak() -> void:
	await begin(tamer_in("galecrest", [0.0, 12.5], 5))
	check((await pad_talk("odette")).contains("named Toby"), "before the storehouse Odette only wonders")
	await begin(tamer_in("galecrest", [0.0, 12.5], 5, ["beat_pinch_1", "beat_lull_1", "beat_whist_1"], ["gray-egg", "sleepy-bay", "upside-down-storehouse"]))
	var said: String = await pad_talk("odette")
	check(said.contains("big rock") and has("started"), "Odette hears it snore (%s)" % said)
	await to_cave()
	check((await pad_prompt("listen")).contains("Only on tiptoe"), "the cave snores")
	await calm()
	check(parts() == 1, "part 1 is done")
	await go_in()
	var guards: QuestSneak = thing("den-guards") as QuestSneak
	# Right into the light.
	await until(func() -> bool: return absf((guards.guards[0]["node"] as Node3D).global_position.x - inside(0, 0).x) < 1.0, "the first guard in the middle", 1500)
	await walk_to(inside(0.0, 6.4), "into the light", func() -> bool: return guards.caught > 0)
	check((await talk_through("shh")).contains("behind the rocks"), "seen: a word how to do it")
	await calm()
	check(screen().tamer().global_position.distance_to(inside(0.0, 8.7)) < 0.6, "back at the start, nothing lost (%s)" % screen().tamer().global_position)
	await steps(120)
	await wait_for_dark(guards, 0)
	await walk_to(inside(0.0, 4.4), "between the rocks")
	check(guards._safe == 1, "the gap in the rocks is safe")
	await wait_for_dark(guards, 1)
	check(guards.caught == 1, "seen only that once (%d)" % guards.caught)
	await walk_to(inside(0.0, -1.0), "past the second", func() -> bool: return has("past"))
	check((await talk_through("past them")).contains("sleep on straw"), "past both of them")
	await calm()
	await close_here()


func mirrors() -> void:
	await begin()
	check(parts() == 2 and title().contains("mirrors"), "part 2 is done (%s)" % title())
	await go_in()
	check(thing("den-guards") == null, "the hoods are gone")
	await stand(inside(0.0, -1.4))
	await turn_all("den-mirrors", Vector3(-0.6, 0.0, 0.7))
	check(has("light"), "the sun is in")
	await until(func() -> bool: return story().box.is_open(), "it to wake up")
	var said: String = await talk_through("the light", false)
	check(said.contains("somebody big"), "everybody wakes up (%s)" % said)
	await until(func() -> bool: return story().box.is_open() or fight() != null, "Tiptoe to speak")
	await lose_against("tiptoe_1")
	check(not party().has_flag("beat_tiptoe_1"), "Tiptoe won")


func tiptoe() -> void:
	await begin()
	check(title().contains("Beat Tiptoe"), "the goal is Tiptoe (%s)" % title())
	await go_in()
	await stand(thing("den-tiptoe").global_position + Vector3(0.0, 0.0, 1.2))
	await until(func() -> bool: return quests().prompt.visible, "Tiptoe's button", 200)
	await pad_prompt("Tiptoe", false)
	var said: String = await win_against("tiptoe_1", 140)
	check(said.contains("on the mountain") and said.contains("Hat, shell, key, feather"), "Tiptoe gives up the map (%s)" % said)
	check(thing("den-sleeper-1") == null and thing("den-awake-1") == null, "the little ones are out in the sun")
	await out_of_room()
	var coins: int = party().coins
	var titans: int = party().fighters.size()
	check((await pad_talk("odette")).contains("fluffy slippers"), "Odette laughs")
	check(party().fighters.size() == titans + 1 and party().fighters[-1].species.id == "gustling", "a Gustling joins")
	await over_and_done(coins, 300)
	check((await pad_talk("odette")).contains("Keep the feather"), "Odette is glad")
