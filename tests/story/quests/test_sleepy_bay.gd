extends QuestPlay
## The secret quest "The Sleepy Bay" played whole with a controller. Phase 1: not before The Gray Egg, then Granny Pearl, the
## sleeper and some of the pipes. Phase 2: opened again, the pipes. Phase 3: the song stones (a fall, the hint, the walk), Lull
## lost to. Phase 4: Lull again, everybody awake, the prize once.


func run() -> void:
	quest = "sleepy-bay"
	match phase():
		1:
			await sleepers()
			next_phase()
		2:
			await gray_water()
			next_phase()
		3:
			await lullaby()
			next_phase()
		4:
			await awake()
			clear()
	finish()


func sleepers() -> void:
	await begin(tamer_in("shellport", [0.0, 12.5], 5))
	check((await pad_talk("pearl")).contains("first town"), "before The Gray Egg Pearl only hints at it")
	check(not has("started"), "and nothing begins")
	await begin(tamer_in("shellport", [0.0, 12.5], 5, [], ["gray-egg"]))
	var said: String = await pad_talk("pearl")
	check(said.contains("asleep") and has("started"), "Pearl is worried (%s)" % said)
	await stand(here([-6.4, -36.9]))
	await walk_to(thing("bay-sleeper").global_position, "to the sleeper", func() -> bool: return quests().prompt.visible)
	check((await pad_prompt("the sleeper")).contains("other side"), "it sleeps, and the water is gray")
	await calm()
	check(parts() == 1 and title().contains("old pipes"), "part 1 is done (%s)" % title())
	await stand(here([-14.4, -27.6]))
	await turn_all("bay-pipes", Vector3(0.55, 0.0, 0.55), 4)
	check(not has("water"), "the water is not through yet")


func gray_water() -> void:
	await begin()
	await stand(here([-14.4, -27.6]))
	await turn_all("bay-pipes", Vector3(0.55, 0.0, 0.55))
	check(has("water"), "the water runs")
	check((await talk_through("the water")).contains("lullaby"), "and somebody sings")
	await calm()
	check(parts() == 2 and thing("bay-stones") != null, "part 2 is done")


func walk_stones(stones: QuestStones, count: int) -> void:
	for i: int in count:
		if stones.is_solved():
			return
		var want: int = i + 1
		var at: Vector3 = stones._nodes[i].global_position
		await step_on(at, "onto stone %d" % i, func() -> bool: return stones.lit.size() >= want)
		check(stones.lit.size() == want, "stone %d is lit (%d)" % [i, stones.lit.size()])


func lullaby() -> void:
	await begin()
	var stones: QuestStones = thing("bay-stones") as QuestStones
	var start: Vector3 = stones._nodes[0].global_position + Vector3(1.1, 0.0, 0.2)
	for fall: int in 3:
		await stand(start)
		await walk_stones(stones, 3)
		await stand(start + Vector3(1.2, 0.0, 0.0))
		if fall == 0:
			check((await talk_through("a fall")).contains("only once"), "off the stones they go dark")
			await calm()
		check(stones.lit.is_empty() and stones.falls == fall + 1, "the stones are dark again")
	await steps(30)
	check(stones._looks[0].emission_energy_multiplier > 0.2, "after three falls the first one glows")
	await stand(start)
	await walk_stones(stones, stones._nodes.size())
	check(has("song"), "the lullaby is over")
	await until(func() -> bool: return story().box.is_open(), "Lull to come")
	await lose_against("lull_1")
	check(not has("awake"), "Lull won: they sleep on")


func awake() -> void:
	await begin()
	var titans: int = party().fighters.size()
	var coins: int = party().coins
	await stand(thing("bay-box").global_position + Vector3(0.9, 0.0, -0.6))
	check(quests().prompt.text == "Knock", "a knock on the song box brings Lull back")
	await pad_prompt("knock", false)
	var said: String = await win_against("lull_1", 90)
	check(said.contains("up is down") and said.contains("opens their eyes") and said.contains("not be quiet"), "Lull is beaten, all wake up (%s)" % said)
	check(thing("bay-sleeper") == null and has("done"), "nobody sleeps any more")
	check(party().fighters.size() == titans + 1 and party().fighters[-1].species.id == "driplet", "a Driplet joins")
	await over_and_done(coins + 90, 200, {"big-potion": 2})
	check((await pad_talk("pearl")).contains("Splash"), "Pearl loves the noise")
