extends QuestPlay
## The secret quest "The Runaway Kite" played whole with a controller. Phase 1: Jasper, the kite in the wild meadow, some of the
## wheels, closed. Phase 2: all the wheels, the kite home, the prize once.


func run() -> void:
	quest = "runaway-kite"
	match phase():
		1:
			await gone()
			next_phase()
		2:
			await down()
			clear()
	finish()


func gone() -> void:
	await begin(tamer_in("galecrest", [0.0, 12.5], 5))
	var said: String = await pad_talk("jasper")
	check(said.contains("sneezed") and has("started"), "Jasper lost his kite (%s)" % said)
	await stand(thing("kite-note").global_position + Vector3(0.3, 0.0, 1.2))
	check((await pad_prompt("the kite")).contains("too high"), "there it is")
	await calm()
	check(parts() == 1 and title().contains("wind wheels"), "part 1 is done (%s)" % title())
	await turn_all("kite-wheels", Vector3(0.0, 0.0, 0.85), 2)
	check(not has("down"), "it is still up there")
	var grid: QuestGrid = thing("kite-wheels") as QuestGrid
	await until(func() -> bool: return grid.flight.is_empty(), "the kite to be back", 2400)


func down() -> void:
	await begin()
	var coins: int = party().coins
	await turn_all("kite-wheels", Vector3(0.0, 0.0, 0.85))
	var said: String = await talk_through("Jasper comes")
	await calm()
	check(said.contains("big brother") and has("down"), "Jasper has his kite (%s)" % said)
	await over_and_done(coins, 150, {"big-potion": 3})
	check((await pad_talk("jasper")).contains("both hands"), "Jasper holds on")
