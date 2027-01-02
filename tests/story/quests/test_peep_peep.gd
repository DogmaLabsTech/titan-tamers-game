extends QuestPlay
## The secret quest "Peep, Peep" played whole with a controller. Phase 1: Otis and his shoes, one baby led to the pond, a
## second one frightened by the geese. Phase 2: closed with one home, opened again, the others brought home, the prize once.


func run() -> void:
	quest = "peep-peep"
	match phase():
		1:
			await first_baby()
			next_phase()
		2:
			await all_home()
			clear()
	finish()


func babies() -> QuestLead:
	return thing("peep-babies") as QuestLead


func first_baby() -> void:
	var save: Dictionary = one_badge(Vector3(-8.0, 0.05, 2.0))
	save["badges"] = []
	await begin(save)
	check((await pad_talk("otis")).contains("My titan loves it"), "before the first badge Otis only squeaks")
	check(not has("started"), "and there is no quest")
	await begin(tamer_in("hearthfield", [-8.0, 2.0], 1))
	check(babies() == null, "nobody is lost yet")
	var said: String = await pad_talk("otis")
	check(said.contains("ran away") and has("started"), "Otis asks for help (%s)" % said)
	check(title().contains("three babies"), "the goal says what to look for (%s)" % title())
	# The first one, home round the geese.
	await stand(here([14.4, -26.4]))
	await walk_to(babies().ones[2]["node"].global_position, "to the baby at the tower", func() -> bool: return quests().prompt.visible)
	check(quests().prompt.text == QuestLead.CALL, "its button calls it along (%s)" % quests().prompt.text)
	await pad_prompt("come along", false)
	check(babies().leading() == 1, "it comes along")
	await walk_way([[16.5, -29.5], [15.25, -30.75], [14.0, -31.5], [13.25, -37.4]], "to the pond", func() -> bool: return has("peep-babies-3-home"))
	await until(func() -> bool: return has("peep-babies-3-home"), "the first one home")
	# The second one runs into a goose.
	await stand(here([-9.0, -42.6]))
	await walk_to(babies().ones[1]["node"].global_position, "to the baby in the grass", func() -> bool: return quests().prompt.visible)
	await pad_prompt("come along", false)
	await walk_way([[-6.0, -42.0], [-2.5, -42.0], [0.5, -43.2]], "at the goose", func() -> bool: return story().box.is_open())
	check((await talk_through("the goose")).contains("HONK"), "the goose frightens it")
	await calm()
	check(babies().leading() == 0 and babies().ones[1]["is"] == QuestLead.Is.WAITS and not has("peep-babies-2-home"), "it ran back and waits")
	check(has("met") == false, "one is still to be found")


func all_home() -> void:
	await begin()
	check(babies().ones[2]["is"] == QuestLead.Is.HOME and babies().ones[1]["is"] == QuestLead.Is.WAITS, "opened again: one is home, the others wait")
	var coins: int = party().coins
	var balls: int = party().balls
	# Both at once, in a line.
	await stand(here([-13.4, -29.6]))
	await walk_to(babies().ones[0]["node"].global_position, "to the baby at the hedge", func() -> bool: return quests().prompt.visible)
	await pad_prompt("come along", false)
	check(has("met") and title().contains("not near the geese"), "all three are found (%s)" % title())
	await walk_way([[-5.0, -33.0], [-4.5, -33.5], [-2.0, -41.0], [-2.5, -42.0], [-5.75, -41.75], [-9.6, -43.2]], "to the baby in the grass", func() -> bool: return quests().prompt.visible)
	await pad_prompt("come along", false)
	check(babies().leading() == 2, "two follow in a line")
	await walk_way([[-6.0, -42.0], [-3.25, -41.75], [1.0, -41.5], [6.25, -42.5], [8.25, -42.5], [9.5, -41.75], [13.0, -38.25]], "to the pond", func() -> bool: return story().busy())
	var said: String = await talk_through("Otis comes")
	await calm()
	check(said.contains("All three are home") and said.contains("tiptoe"), "Otis is glad (%s)" % said)
	check(party().balls == balls + 5, "five balls")
	await over_and_done(coins, 100)
	check((await pad_talk("otis")).contains("on tiptoe now"), "Otis walks on tiptoe")
