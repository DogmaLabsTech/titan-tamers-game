extends ChapterKit
## Chapter 3 (data/story/chapter3.json) played on a made-up save with chapters 1 and 2 done, with
## restarts between the phases: the road to Cinder Hollow and Rowan's message, a townsperson,
## Hackeen again on the Ash Trail (paid once) and Juno straight after him; then (restarted) a
## trainer, Bram and the Ember Badge once with the road to Galecrest; then (restarted) nothing
## replays and neither Hackeen nor Juno comes back.


func run() -> void:
	if not await open_story("chapter3-save", 3, team(4, 20)):
		return
	match phase():
		1:
			await ash_trail()
			next_phase()
		2:
			await the_gym()
			next_phase()
		_:
			await after_the_badge()
			clear()
	finish()


func ash_trail() -> void:
	await nothing_replays("chapters 1 and 2 are done")
	check(title().contains("Cinder Hollow"), "the goal line points to Cinder Hollow (%s)" % title())
	await travel_by_sign("cinder-hollow")
	var said: String = await talk_through("Rowan's message")
	check(said.contains("Cinder Hollow!"), "Rowan's message greets Cinder Hollow (%s)" % said)
	await calm()
	check(title().contains("Ash Trail"), "the goal line says to look on the Ash Trail (%s)" % title())
	said = await talk_to_person("sizzle")
	check(said.contains("hot springs went cold"), "Auntie Sizzle tells of the springs (%s)" % said)
	await into_wild("cinder-hollow")
	said = await called_fight("hackeen_2", 150, "villain")
	check(said.contains("You again?!") and said.contains("Not again!"), "Hackeen talks before and after (%s)" % said)
	said = await called_fight("juno_3", 80)
	check(said.contains("Juno: There you are!") and said.contains("See you at the next crest!"), "Juno comes straight after and fights (%s)" % said)
	await calm()
	check(saved_flags().has("beat_hackeen_2") and saved_flags().has("beat_juno_3"), "both wins are saved")
	check(title().contains("Bram"), "the goal line points to Bram (%s)" % title())


func the_gym() -> void:
	await be_in("cinder-hollow")
	await nothing_replays("Hackeen and Juno")
	var said: String = await trainer_spots("flint", "cinder-hollow")
	check(said.contains("Flint: You look warm enough"), "Flint spots and fights (%s)" % said)
	var talks: Array[String] = await gym_fight()
	check(talks[0].contains("Bram: I'm Bram!"), "Bram has his own lines (%s)" % talks[0])
	check(talks[1].contains("Ember Badge") and talks[1].contains("Galecrest"), "Bram hands over the badge, then Rowan's message (%s)" % talks[1])
	check(party().badges.count("ember") == 1, "the Ember Badge once")
	for flag: String in ["got_ember", "ch3_done", "road_galecrest"]:
		check(saved_flags().has(flag), "saved: " + flag)
	check(title().contains("Galecrest"), "the goal line points on to Galecrest (%s)" % title())


func after_the_badge() -> void:
	await nothing_replays("the badge and the closing message")
	await be_in("cinder-hollow")
	await into_wild("cinder-hollow")
	await walk_north(22.0)
	await nothing_replays("nobody comes again on the Ash Trail")
	var said: String = await talk_to_person("pip")
	check(said.contains("Juno bought ten Potions"), "Pip's line follows the story (%s)" % said)
	check(party().badges == (["first", "tide", "ember"] as Array[String]), "the badges are all there (%s)" % [party().badges])
