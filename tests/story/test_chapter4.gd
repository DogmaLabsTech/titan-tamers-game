extends ChapterKit
## Chapter 4 (data/story/chapter4.json) played on a made-up save with chapters 1 to 3 done, with
## restarts between the phases: the road to Galecrest, a townsperson, Hackerlord on Windy Pass (his
## own titan model, the villain tune, paid once) and Juno's message; then (restarted) a trainer,
## Wren and the Gale Badge once with the road to the summit; then (restarted) nothing replays.


func run() -> void:
	if not await open_story("chapter4-save", 4, team(5, 24)):
		return
	match phase():
		1:
			await windy_pass()
			next_phase()
		2:
			await the_gym()
			next_phase()
		_:
			await after_the_badge()
			clear()
	finish()


func windy_pass() -> void:
	await nothing_replays("chapters 1 to 3 are done")
	check(title().contains("Galecrest"), "the goal line points to Galecrest (%s)" % title())
	await travel_by_sign("galecrest")
	var said: String = await talk_through("Rowan's message")
	check(said.contains("Galecrest!"), "Rowan's message greets Galecrest (%s)" % said)
	await calm()
	said = await talk_to_person("dot")
	check(said.contains("windmill spins backwards"), "Miller Dot tells of the windmills (%s)" % said)
	await into_wild("galecrest")
	said = await called_fight("hackerlord_4", 200, "villain")
	check(said.contains("I am Hackerlord") and said.contains("Starfall Summit"), "Hackerlord talks before and after (%s)" % said)
	said += await rest_of_talk("Juno's message")
	check(said.contains("Juno (message): Did you just beat HACKERLORD?"), "Juno's message follows (%s)" % said)
	await calm()
	check(title().contains("Wren"), "the goal line points to Wren (%s)" % title())


func the_gym() -> void:
	await be_in("galecrest")
	await nothing_replays("Hackerlord's scene")
	var said: String = await trainer_spots("skye", "galecrest")
	check(said.contains("Skye: Whoosh!"), "Skye spots and fights (%s)" % said)
	var talks: Array[String] = await gym_fight()
	check(talks[0].contains("Wren: I'm Wren."), "Wren has her own lines (%s)" % talks[0])
	check(talks[1].contains("Gale Badge") and talks[1].contains("Starfall Summit"), "Wren hands over the badge, then Rowan's message (%s)" % talks[1])
	for flag: String in ["got_gale", "ch4_done", "road_starfall-summit"]:
		check(saved_flags().has(flag), "saved: " + flag)
	check(title().contains("Starfall Summit"), "the goal line points on to the summit (%s)" % title())


func after_the_badge() -> void:
	await nothing_replays("the badge and the closing message")
	await be_in("galecrest")
	await into_wild("galecrest")
	await walk_north(14.0)
	await nothing_replays("Hackerlord does not come again")
	var said: String = await talk_to_person("tuck")
	check(said.contains("Starfall Summit is the top"), "Tuck's line follows the story (%s)" % said)
	check(party().badges.count("gale") == 1, "the Gale Badge once")
