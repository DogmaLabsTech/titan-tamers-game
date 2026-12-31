extends QuestPlay
## The secret quest "The Last Egg" played whole with a controller. Phase 1: not before the story's end and the Hush's four quests,
## Juniper, Pinch, two friends on their stones (one on a wrong one first). Phase 2: opened again, the other two, the door, the note,
## the cure (a wrong mix, closed after the first colour). Phase 3: the rest of it, Doctor Quell lost to and then beaten.
## Phase 4: the last egg kept warm, hatched, the prize once, and everybody's words after it.

const HUSH: Array[String] = ["gray-egg", "sleepy-bay", "upside-down-storehouse", "shh-tiptoe"]
const BEATEN: Array = ["beat_pinch_1", "beat_lull_1", "beat_whist_1", "beat_tiptoe_1"]


func run() -> void:
	quest = "last-egg"
	match phase():
		1:
			await two_friends()
			next_phase()
		2:
			await the_door()
			next_phase()
		3:
			await quell()
			next_phase()
		4:
			await hatch()
			clear()
	finish()


func doors() -> BuildingDoors:
	return screen().get_node("Doors") as BuildingDoors


func inside(x: float, z: float) -> Vector3:
	return QuestRoom.origin("hideout") + Vector3(x, 0.0, z)


func go_in() -> void:
	await stand(thing("last-door").to_global(Vector3(0.0, 0.0, 1.2)))
	await until(func() -> bool: return quests().prompt.visible, "the door's button", 200)
	check(quests().prompt.text == QuestDoor.GO_IN, "the round door is open (%s)" % quests().prompt.text)
	await pad_prompt("in", false)
	await until(func() -> bool: return doors().in_hidden() and doors().trip == BuildingDoors.Trip.INSIDE, "the hideout")


func press_at(at: Vector3, what: String, read: bool = false) -> String:
	await stand(at)
	await until(func() -> bool: return quests().prompt.visible, what + "'s button", 300)
	return await pad_prompt(what, read)


## Asks friend `i` along and leads them to plate `plate`.
func lead(i: int, plate: int, way: Array) -> void:
	var friends: QuestLead = thing("last-friends") as QuestLead
	if friends.ones[i]["is"] == QuestLead.Is.WAITS:
		await stand((friends.ones[i]["node"] as Node3D).global_position + Vector3(0.9, 0.0, 0.5))
		check(quests().prompt.text == "Come with me!", "friend %d can come (%s)" % [i, quests().prompt.text])
		await pad_prompt("friend %d" % i)
		await calm()
	check(friends.leading() == 1, "one friend comes along")
	await walk_way(way + [[friends.data["plates"][plate]["at"][0], -46.2]], "to plate %d" % plate)
	check(quests().prompt.text.begins_with("Stand here"), "a stone to stand on (%s)" % quests().prompt.text)
	await pad_prompt("stand here", false)


func two_friends() -> void:
	await begin(tamer_in("starfall-summit", [0.0, 12.5], 5))
	check((await pad_talk("juniper")).contains("No eggs hatched"), "before the Hush's quests Juniper only wonders")
	await begin(tamer_in("starfall-summit", [0.0, 12.5], 5, BEATEN, HUSH))
	check((await pad_talk("juniper")).contains("very quietly") and has("started"), "Juniper sends the player to the ruins")
	var said: String = await press_at(thing("last-pinch").global_position + Vector3(0.6, 0.0, 1.1), "Pinch", true)
	check(said.contains("I left the Hush") and said.contains("let me help") and has("pinch"), "Pinch cries, the Darklord helps (%s)" % said)
	await calm()
	check(title().contains("Lead each friend"), "the goal says what to do (%s)" % title())
	await lead(3, 2, [[-9.0, -38.0], [-10.4, -42.0], [-11.2, -44.6]])
	check((await talk_through("the wrong stone")).contains("light as a feather"), "Odette knows it is not hers")
	await calm()
	await lead(3, 3, [])
	await until(func() -> bool: return has("last-friends-4-home"), "Odette on her stone")
	await lead(2, 2, [[-11.4, -42.6], [-11.4, -45.0]])
	await until(func() -> bool: return has("last-friends-3-home"), "Toby on his stone")
	check(not has("open"), "two are not enough")


func the_door() -> void:
	await begin()
	var friends: QuestLead = thing("last-friends") as QuestLead
	check(friends.ones[3]["is"] == QuestLead.Is.HOME and friends.ones[0]["is"] == QuestLead.Is.WAITS, "opened again, two stand on their stones")
	await stand(thing("last-door").to_global(Vector3(0.0, 0.0, 1.2)))
	check((await pad_prompt("the door")).contains("no handle"), "the door is shut")
	await calm()
	await lead(1, 1, [[-11.0, -42.4], [-11.6, -45.6], [-14.6, -46.75]])
	await until(func() -> bool: return has("last-friends-2-home"), "Pearl on her stone")
	await lead(0, 0, [[-7.0, -42.6], [-10.0, -42.3], [-11.4, -43.0], [-11.4, -45.4], [-14.6, -46.75]])
	check((await talk_through("the door opens")).contains("Go in!"), "the door opens")
	await calm()
	check(parts() == 1, "part 1 is done")
	await go_in()
	check((await press_at(inside(-1.5, -4.9), "the note", true)).contains("purple like a plum"), "the note tells the cure")
	await calm()
	await pour(0)
	await pour(2)
	check((await talk_through("puff")).contains("makes gray"), "the wrong two go puff")
	await calm()
	await pour(0)
	await pour(1)
	check(has("last-pot-1"), "orange")
	await close_here()


func pour(i: int) -> void:
	var pot: QuestMix = thing("last-pot") as QuestMix
	await until(func() -> bool: return pot._shows == 0.0, "the pot to be ready")
	await press_at(pot._jars[i].global_position + [Vector3(-0.9, 0.0, 0.4), Vector3(0.0, 0.0, 0.95), Vector3(0.9, 0.0, 0.4)][i], "jar %d" % i)


func quell() -> void:
	await begin()
	await go_in()
	var pot: QuestMix = thing("last-pot") as QuestMix
	check(pot.done == 1, "opened again, orange is still done")
	await pour(1)
	await pour(2)
	await pour(0)
	await pour(2)
	check(has("cure"), "the cure is mixed")
	await until(func() -> bool: return story().box.is_open(), "steps to be heard")
	check((await talk_through("the cure", false)).contains("Click, clack"), "somebody comes")
	await lose_against("quell_1")
	check(not has("beaten"), "Quell won")
	check(title().contains("Beat Doctor Quell"), "the goal is Quell (%s)" % title())
	await go_in()
	await press_at(thing("last-quell").global_position + Vector3(0.0, 0.0, 1.2), "Quell")
	var said: String = await win_against("quell_1", 300)
	check(said.contains("tiny recipe") and said.contains("ever said sorry") and said.contains("getting cold"), "Quell tells why (%s)" % said)
	check(parts() == 3 and thing("last-quell") == null and thing("last-quell-now") != null, "her hood is off")
	await close_here()


func hatch() -> void:
	await begin()
	check(title().contains("last egg warm"), "the goal is the egg (%s)" % title())
	await go_in()
	var coins: int = party().coins
	var titans: int = party().fighters.size()
	var balls: int = party().balls
	var nest: QuestNest = thing("last-nest") as QuestNest
	await stand(nest.global_position + Vector3(-0.3, 0.0, 1.2))
	for k: int in 6:
		await until(func() -> bool: return quests().prompt.visible, "the egg's button", 200)
		check(quests().prompt.text == "Keep it warm", "the egg wants to be warm (%s)" % quests().prompt.text)
		await pad_prompt("warm it", false)
		await steps(8)
	var said: String = await talk_through("the egg")
	await calm()
	check(said.contains("little sun") and said.contains("I am its mom") and said.contains("every nest"), "it hatches in Quell's hands (%s)" % said)
	check(party().fighters.size() == titans + 1 and party().fighters[-1].species.id == "vinelet", "a Vinelet joins")
	check(party().balls == balls + 10, "ten balls")
	check(thing("last-shelves-gray") == null and thing("last-shelves-warm") != null and thing("last-baby") != null, "every egg on the shelves is awake")
	check((await press_at(thing("last-quell-now").global_position + Vector3(0.6, 0.0, 1.1), "Quell now", true)).contains("loves noise"), "Quell likes it loud")
	await calm()
	check((await press_at(thing("last-helper").global_position + Vector3(-0.3, 0.0, 1.2), "Pinch now", true)).contains("new job"), "Pinch has friends")
	await calm()
	await out_of_room()
	await over_and_done(coins, 500)
	check((await pad_talk("juniper")).contains("Eggs hatch everywhere"), "eggs hatch everywhere")
