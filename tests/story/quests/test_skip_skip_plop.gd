extends QuestPlay
## "Skip, Skip, Plop!" in Shellport. Phase 1: before the lamps, then an old save with them lit, Winnie's book and Olga's
## picture. Phase 2: opened again, Lottie's picture and the book back to Winnie. One charm.


func run() -> void:
	quest = "skip-skip-plop"
	match phase():
		1:
			await the_book()
			next_phase()
		2:
			await the_boat()
			clear()
	finish()


func the_book() -> void:
	await begin(tamer_in("shellport", [0.0, 12.5], 5))
	check((await pad_talk("winnie")).contains("skipper"), "before the lamps Winnie wonders about Finn")
	check(not saved().has(QuestLog.FIELD) and not PauseQuests.any_found(party()), "no sign of a quest")
	await begin(tamer_in("shellport", [0.0, 12.5], 5, [], ["lamp-riddle"]))
	check(not log_now().done.has(quest) and log_now().follow.is_empty(), "lighting the lamps alone gives nothing away")
	var said: String = await pad_talk("winnie")
	check(said.contains("shore lamps") and said.contains("little stone") and has("started"), "Winnie's book (%s)" % said)
	check(log_now().follow == quest and title().contains("Olga"), "first to Olga (%s)" % title())
	await pad_talk("lottie")
	check(not has("shell") and parts() == 0, "Lottie waits for Olga's picture")
	check((await pad_talk("olga")).contains("Plop!") and parts() == 1, "the stone skips")
	await close_here()


func the_boat() -> void:
	await begin()
	check(has("skips") and title().contains("Lottie"), "opened again, the next page (%s)" % title())
	var coins: int = party().coins
	check((await pad_talk("lottie")).contains("shell") and parts() == 2, "a little boat")
	check(title().contains("Winnie") and party().item_count("lucky-charm") == 0, "the book goes back first")
	check((await pad_talk("winnie")).contains("four names"), "all four made the book")
	await over_and_done(coins, 0, {"lucky-charm": 1})
	check((await pad_talk("winnie")).contains("shore lamps"), "Winnie reads by the lamps again")
	check(party().item_count("lucky-charm") == 1 and log_now().has("quest.lamp-riddle.done"), "one charm and the lamps still lit")
