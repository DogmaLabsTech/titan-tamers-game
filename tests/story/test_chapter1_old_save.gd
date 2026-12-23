extends GameTest
## A save from before the story (badges ["first"], titans, fighters, coins, no flags) is not asked
## to play chapter 1 again: Grandpa Rowan says a short welcome back, the chapter's flags are set,
## the goal line points on to Shellport, and everything the save had is kept.
## A made-up save of its own, never the player's.

var file: String


func run() -> void:
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/chapter1-old-save.json" % checkout
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var old: Dictionary = {
		"version": 1,
		"titans": [{"id": "bubbo", "nickname": "Bub", "version": "normal"}],
		"fighters": [{"uid": "starter", "id": "cinderpup", "level": 9, "xp": 20, "hurt": 0}],
		"coins": 77, "balls": 3, "badges": ["first"], "something_new": {"kept": true},
	}
	var f := FileAccess.open(file, FileAccess.WRITE)
	f.store_string(JSON.stringify(old))
	f.close()
	GameSave.of(root).use_file(file)
	await GameRouter.of(root).go("story")
	await settle()
	var story: StoryLife = current_scene.get_node_or_null("StoryLife") as StoryLife
	check(story != null, "Story Mode has its story side")
	if story == null:
		StoryLife.in_scripts = false
		return
	story.box.speed_override = 8.0
	var said: String = ""
	for i: int in 600:
		if story.box.is_open():
			said += story.box.text_label.text + "\n"
			story.box.advance()
			story.box.advance()
		elif not story.busy() and story._queue.is_empty() and i > 30:
			break
		await process_frame
		await physics_frame
	check(said.contains("Welcome back") and not said.contains("Good morning"), "a short welcome back, not the start (%s)" % said)
	check(not said.contains("Move with the stick"), "no moving tip for an old player")
	var life: BattleLife = current_scene.get_node("BattleLife") as BattleLife
	for flag: String in ["met_rowan", "first_catch", "beat_juno", "ch1_done"]:
		check(life.party.has_flag(flag), "chapter 1 counts as done: " + flag)
	check(story.goal().contains("Shellport"), "the goal line points to Shellport (%s)" % story.goal())
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(data["badges"] == ["first"], "the badge is kept")
	check(int(data["coins"]) == 77 and int(data["balls"]) == 3, "coins and balls are kept (%s, %s)" % [data["coins"], data["balls"]])
	check((data["titans"] as Array).size() == 1 and data["titans"][0]["id"] == "bubbo", "the cards are kept")
	check((data["fighters"] as Array).size() == 1 and int(data["fighters"][0]["level"]) == 9, "the titans are kept")
	check(data.get("something_new") == {"kept": true}, "fields this version does not know are kept")
	check(story.book.talk_of("hazel", story.has)["say"][0].contains("Back for more"), "Hazel greets an old champion")
	# A second visit: nothing more.
	await GameRouter.of(root).go("menu")
	await settle()
	await GameRouter.of(root).go("story")
	await settle()
	story = current_scene.get_node("StoryLife") as StoryLife
	await wait_frames(30)
	check(not story.box.is_open(), "the welcome back comes only once")
	await a_tamer_without_the_badge()
	StoryLife.in_scripts = false
	clear()


## A save from before the story with titans but no badge: Rowan says hello without the new-game
## gift, and the goal goes on from the first catch.
func a_tamer_without_the_badge() -> void:
	clear()
	var f := FileAccess.open(file, FileAccess.WRITE)
	f.store_string(JSON.stringify({
		"version": 1, "titans": [], "coins": 120, "balls": 4,
		"fighters": [{"uid": "starter", "id": "cinderpup", "level": 6, "xp": 0, "hurt": 0},
			{"uid": "z1", "id": "bubbo", "level": 4, "xp": 0, "hurt": 0}],
	}))
	f.close()
	GameSave.of(root).use_file(file)
	await GameRouter.of(root).go("menu")
	await settle()
	await GameRouter.of(root).go("story")
	await settle()
	var story: StoryLife = current_scene.get_node("StoryLife") as StoryLife
	story.box.speed_override = 8.0
	var said: String = ""
	for i: int in 600:
		if story.box.is_open():
			said += story.box.text_label.text + "\n"
			story.box.advance()
			story.box.advance()
		elif not story.busy() and story._queue.is_empty() and i > 30:
			break
		await process_frame
		await physics_frame
	var life: BattleLife = current_scene.get_node("BattleLife") as BattleLife
	check(said.contains("Look at all your titans") and not said.contains("Here are 5 Tamer Balls"), "a tamer's welcome, not the new game's (%s)" % said)
	check(life.party.balls == 4 and life.party.item_count(GameItems.POTION) == 0, "no new-game gift")
	check(life.party.has_flag("first_catch") and story.goal().contains("Juno"), "the story goes on from the first catch (%s)" % story.goal())


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)
