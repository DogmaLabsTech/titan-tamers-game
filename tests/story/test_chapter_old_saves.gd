extends ChapterKit
## Saves from before the story with badges only (no flags) for every stage, from two badges to
## all five: each lands on the right chapter with a short welcome back from Grandpa Rowan (one,
## not one per chapter), never replays a finished scene, opens the right roads, and keeps every
## titan, coin, ball, card and unknown field. A second visit says nothing more. The Star Badge
## alone does not count as the ending: Hackerlord and Darklord still wait (the ending still plays).
## A save that played chapter 1 before chapters 2-5 were made and then won more badges is caught up
## the same way. Made-up saves of their own, never the player's.

## Badges held -> [what the welcome says, the goal line after it, the chapter's last flag, (the
## story flags the save already has)].
const STAGES: Array[Array] = [
	[["first", "tide"], "two badges", "Cinder Hollow", "ch2_done"],
	[["first", "tide", "ember"], "Three badges", "Galecrest", "ch3_done"],
	[["first", "tide", "ember", "gale"], "Four badges", "Starfall Summit", "ch4_done"],
	[["first", "tide", "ember", "gale", "star"], "All five badges", "Hackerlord", "got_star"],
	[["first", "tide", "ember"], "Three badges", "Galecrest", "ch3_done",
		["met_rowan", "first_catch", "beat_juno", "got_sprout", "ch1_done", "road_shellport"]],
]


func run() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	var half: Array = STAGES.slice(0, 2) if phase() == 1 else STAGES.slice(2)
	for stage: Array in half:
		file = "user://tests/%s/chapter-old-save-%d-%d.json" % [checkout, (stage[0] as Array).size(), stage.size()]
		await one_stage(stage)
		clear()
	if phase() == 1:
		next_phase()
	finish()


func one_stage(stage: Array) -> void:
	var badges: Array = stage[0]
	await router.go("menu")  # Out of Story Mode, so it opens fresh on the new save.
	await settle()
	clear()
	var old: Dictionary = {
		"version": 1, "titans": [{"id": "bubbo", "nickname": "Bub", "version": "normal"}],
		"fighters": [{"uid": "starter", "id": "cinderpup", "level": 18, "xp": 20, "hurt": 0},
			{"uid": "u2", "id": "splashfin", "level": 16, "xp": 0, "hurt": 3}],
		"coins": 321, "balls": 7, "badges": badges, "bag": {"potion": 2}, "something_new": {"kept": true},
	}
	if stage.size() > 4:
		old["flags"] = stage[4]
	write(old)
	GameSave.of(root).use_file(file)
	await router.go("story")
	await settle()
	story().box.speed_override = 8.0
	var said: String = await talk_through("the welcome back for %s" % [badges])
	await calm()
	var what: String = "%d badges%s" % [badges.size(), " after chapter 1" if stage.size() > 4 else ""]
	check(said.contains("Welcome back") and said.contains(stage[1]), "%s: Rowan's short welcome back (%s)" % [what, said])
	check(said.count("Welcome back") == 1, "%s: one welcome, not one per chapter" % what)
	check(not said.contains("Good morning") and not said.contains("Ding!") and not said.contains("Tip:"), "%s: no scene of a finished chapter, no first-time tips" % what)
	check(story().goal().contains(stage[2]), "%s: the goal line points on (%s)" % [what, story().goal()])
	check(party().has_flag(stage[3]) and party().has_flag("met_rowan"), "%s: the chapters before count as done" % what)
	for place: String in GamePlaces.ORDER.slice(0, mini(badges.size() + 1, GamePlaces.ORDER.size())):
		check(GamePlaces.is_open(place, party().badges, party().flags), "%s: %s is open" % [what, place])
	check(not party().has_flag("beat_darklord") and not party().has_flag("game_complete"), "%s: the ending is still ahead" % what)
	var data: Dictionary = saved()
	check(data["badges"] == badges, "%s: the badges are kept" % what)
	check(int(data["coins"]) == 321 and int(data["balls"]) == 7 and data.get("bag") == {"potion": 2.0}, "%s: coins, balls and bag are kept" % what)
	check((data["titans"] as Array).size() == 1 and (data["fighters"] as Array).size() == 2 and int(data["fighters"][0]["level"]) == 18, "%s: cards and titans are kept" % what)
	check(data.get("something_new") == {"kept": true}, "%s: fields this version does not know are kept" % what)
	await router.go("menu")
	await settle()
	await router.go("story")
	await settle()
	await nothing_replays("%s: a second visit" % what)
