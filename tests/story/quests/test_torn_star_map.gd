extends QuestPlay
## The secret quest "The Torn Star Map" played whole with a controller. Phase 1: Nana Vesper, two of the pieces. Phase 2: opened
## again, the other two, the easel, the stars wrong (twice, for the hint). Phase 3: the stars joined, the prize once.


func run() -> void:
	quest = "torn-star-map"
	match phase():
		1:
			await pieces()
			next_phase()
		2:
			await easel()
			next_phase()
		3:
			await star_bird()
			clear()
	finish()


func pick_up(n: int) -> void:
	var piece: Vector3 = thing("star-piece-%d" % n).global_position
	await stand(piece + Vector3(0.0, 0.0, 1.9))
	await walk_to(piece, "to piece %d" % n, func() -> bool: return quests().prompt.visible)
	check((await pad_prompt("piece %d" % n)).contains("piece of the map"), "piece %d" % n)
	await calm()


func touch(i: int) -> void:
	var stars: QuestOrder = thing("star-stones") as QuestOrder
	await stand(stars._posts[i].global_position + Vector3(0.0, 0.0, 0.7))
	await until(func() -> bool: return quests().prompt.visible, "star %d's button" % i, 200)
	await pad_prompt("star %d" % i, false)


func pieces() -> void:
	await begin(tamer_in("starfall-summit", [0.0, 12.5], 5))
	var said: String = await pad_talk("vesper")
	check(said.contains("four pieces") and has("started"), "Vesper's map is torn (%s)" % said)
	check(title().contains("picnic"), "the goal hints where (%s)" % title())
	await pick_up(1)
	await pick_up(3)
	check(title().contains("log cabin"), "the next hint (%s)" % title())


func easel() -> void:
	await begin()
	check(thing("star-piece-1") == null and thing("star-piece-2") != null, "opened again, two are left")
	await stand(thing("star-easel").global_position + Vector3(0.0, 0.0, 1.3))
	check((await pad_prompt("the easel")).contains("waits for a map"), "the easel waits")
	await calm()
	await pick_up(4)
	await pick_up(2)
	check(parts() == 1 and title().contains("easel"), "part 1 is done (%s)" % title())
	await stand(thing("star-easel").global_position + Vector3(0.0, 0.0, 1.3))
	check((await pad_prompt("the map")).contains("ring"), "the map says how")
	await calm()
	var stars: QuestOrder = thing("star-stones") as QuestOrder
	await touch(0)
	await touch(1)
	check(stars.lit.size() == 2 and stars._lines.size() == 1, "two stars are joined by a line")
	await touch(4)
	check((await talk_through("wrong")).contains("dark again"), "a wrong star")
	await calm()
	check(stars.lit.is_empty() and stars._lines.is_empty(), "they go dark")
	await touch(3)
	await steps(60)
	check(stars._looks[0].emission_energy_multiplier > 0.2, "after two mistakes the first one glows")


func star_bird() -> void:
	await begin()
	var coins: int = party().coins
	for i: int in 7:
		await touch(i)
	check(has("bird"), "the star bird is whole")
	var said: String = await talk_through("Vesper comes")
	await calm()
	check(said.contains("as small as you"), "Vesper looks up (%s)" % said)
	await over_and_done(coins, 200, {"lucky-charm": 1, "wake-up-berry": 2})
	check((await pad_talk("vesper")).contains("every night"), "and is glad")
