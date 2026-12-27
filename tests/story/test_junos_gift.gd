extends ChapterKit
## Juno's three Big Potions (data/story/chapter5.json) when the game was closed right after her last fight, before she
## gave them: she sends them the next time Story Mode opens, once, right after that fight and after the ending too.
## Made-up saves of their own, never the player's.


func run() -> void:
	var before: Array = ["ch5_arrived", "beat_juno_5"]
	await a_lost_gift("right after the fight", before, 4)
	await a_lost_gift("the Star Badge won since", before + ["got_star"], 5)
	await a_lost_gift("the game completed since", before + ["got_star", "beat_hackerlord_5", "beat_darklord", "crests_shone",
			"got_diamondknite", "game_complete"], 5)
	finish()


func a_lost_gift(when: String, flags: Array, badges: int) -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	await router.go("menu")  # Out of Story Mode, so it opens fresh on the new save.
	await settle()
	file = "user://tests/%s/junos-gift.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	clear()
	var done: Array = []
	for chapter: int in DONE_FLAGS:
		done.append_array(DONE_FLAGS[chapter])
	write({"version": 1, "titans": [], "coins": 500, "balls": 10, "badges": BADGES.slice(0, badges), "flags": done + flags,
		"fighters": team(3, 40), "bag": {"big-potion": 1}})
	GameSave.of(root).use_file(file)
	await router.go("story")
	await settle()
	story().box.speed_override = 8.0
	var said: String = await rest_of_talk("Juno's message")
	await calm()
	check(said.contains("Big Potions") and said.count("A message from Juno") == 1, "%s: Juno sends her potions (%s)" % [when, said])
	check(int((saved().get("bag", {}) as Dictionary).get("big-potion", 0)) == 4, "%s: three Big Potions, saved (%s)" % [when, saved().get("bag")])
	await router.go("menu")
	await settle()
	await router.go("story")
	await settle()
	await nothing_replays(when)
	check(party().item_count(GameItems.BIG_POTION) == 4, "%s: only once (%d)" % [when, party().item_count(GameItems.BIG_POTION)])
	clear()
