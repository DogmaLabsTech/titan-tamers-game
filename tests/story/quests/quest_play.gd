class_name QuestPlay
extends QuestKit
## What the play-through tests of the secret quests share: a whole quest played on a made-up save with nothing but a controller
## (the stick and the one button), closed and opened again between the phases.

## Which quest, and the save's name.
var quest: String = ""


## Only the controller is held: whatever is pressed next is pressed on it.
func next_line() -> void:
	_way = 1
	await super()


func pad_prompt(what: String, read: bool = true) -> String:
	_way = 1
	return await press_prompt(what, read)


func pad_talk(id: String) -> String:
	_way = 0
	return await talk_to_passer_by(id)


## A player with `badges` badges standing at [x, z] of `area`, `more` flags besides, and `done` quests over.
func tamer_in(area: String, at: Array, badges: int, more: Array = [], done: Array = []) -> Dictionary:
	var here: Vector3 = spot_in(area, at)
	var save: Dictionary = one_badge(here, more)
	if badges >= 5:
		save = finished_save(more)
		save["flags"].append_array(["tip_move", "tip_bike", "tip_grass", "tip_catch", "tip_heal", "tip_shop", "tip_bag"])
		for event: Dictionary in JSON.parse_string(FileAccess.get_file_as_string("res://data/story/chapter6.json"))["events"].values():
			save["flags"].append_array(event.get("set", []))
	for chapter: String in DirAccess.get_files_at("res://data/story") if badges >= 5 else PackedStringArray():
		if chapter.ends_with(".json"):  # The trainers of the wild meadows are beaten: they walk up to nobody.
			var book: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://data/story/" + chapter))
			for trainer: String in (book.get("trainers", {}) if book is Dictionary else {}):
				if not save["flags"].has("beat_" + trainer):
					save["flags"].append("beat_" + trainer)
	save["place"] = {"area": area, "room": "", "x": here.x, "y": 0.05, "z": here.z, "yaw": 0.0}
	if not done.is_empty():
		save["quests"] = {"done": {}, "follow": ""}
		for one: String in done:
			save["quests"]["done"][one] = []
			var all := RegEx.create_from_string("\"quest\\.%s\\.([a-z0-9-]+)\"" % one)
			for flag: RegExMatch in all.search_all(FileAccess.get_file_as_string("res://data/story/quests/%s.json" % one)):
				if not save["quests"]["done"][one].has(flag.get_string(1)):
					save["quests"]["done"][one].append(flag.get_string(1))
	return save


func begin(new_save: Dictionary = {}) -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/%s.json" % [checkout, quest]
	await open_again(new_save)
	for tip: Variant in story().book.tips:
		party().set_flag(StoryBook.tip_flag(tip))
	await calm()


## The game is closed where the tamer stands (what the window's cross does).
func close_here() -> void:
	await steps(10)
	for keeper: Node in screen().find_children("*", "StoryPlace", true, false):
		check((keeper as StoryPlace).keep() == OK, "the spot is kept")


static func spot_in(area: String, at: Array) -> Vector3:
	return QuestThing.spot(area, at)


func here(at: Array) -> Vector3:
	return spot_in(story().area(), at)


func has(what: String) -> bool:
	return log_now().has("quest.%s.%s" % [quest, what])


func parts() -> int:
	return quests().book().parts_done(quest, log_now())


## Walks from spot to spot ([x, z] of the place), as far as `done` lets it.
func walk_way(way: Array, what: String, done: Callable = Callable()) -> void:
	for at: Array in way:
		if done.is_valid() and done.call():
			return
		await walk_to(here(at), what, done)


## Walks right onto `at`, to the middle, by the stick.
func step_on(at: Vector3, what: String, done: Callable) -> void:
	for k: int in 300:
		var now: Vector3 = screen().tamer().global_position
		var gap := Vector2(at.x - now.x, at.z - now.z)
		if done.call() or gap.length() < 0.05:
			break
		_stick(gap.normalized() * clampf(gap.length() * 2.0, 0.45, 1.0))
		await physics_frame
	check(done.call(), what)
	_stick(Vector2.ZERO)
	await physics_frame


## The quest's end: it is over, the prize came once, and nothing plays again after a restart.
func over_and_done(coins_before: int, coins: int, items: Dictionary = {}) -> void:
	check(quests().book().is_done(quest, log_now()) and log_now().follow.is_empty(), "the quest is done and the goal line is the story's")
	check(party().coins == coins_before + coins, "%d coins (%d)" % [coins, party().coins - coins_before])
	for item: String in items:
		check(party().item_count(item) == int(items[item]), "%s: %d" % [item, party().item_count(item)])
	check(saved()["unknown_field"] == {"kept": true}, "the rest of the save is as it was")
	var now: int = party().coins
	var titans: int = party().fighters.size()
	await begin()
	await nothing_replays("the quest's end")
	check(party().coins == now and party().fighters.size() == titans, "opened again: the prize came once")


## Turns every piece of the grid `id` right, walking up to each. `from` gives the side to stand on.
func turn_all(id: String, side: Vector3, only: int = -1) -> void:
	var grid: QuestGrid = thing(id) as QuestGrid
	for i: int in grid.turns.size():
		var cell: Dictionary = grid.data["cells"][i]
		if not cell.has("right") or grid.is_solved() or only >= 0 and i >= only:
			continue
		var round_: int = 2 if grid.theme() == "mirrors" or str(cell["piece"]) == "line" else 4
		while thing(id) == grid and not grid.is_solved() and posmod(grid.turns[i] - int(cell["right"]), round_) != 0:
			if grid.piece_at(quests().feet()) != i:
				await stand(grid._nodes[i].global_position + side)
			if not await until(func() -> bool: return quests().prompt.visible or grid.is_solved() or grid._lands, "the button at piece %d" % i, 200):
				return
			if grid.is_solved() or grid._lands:
				return
			check(grid.piece_at(quests().feet()) == i, "it is for piece %d (%d)" % [i, grid.piece_at(quests().feet())])
			await pad_prompt("turning piece %d" % i, false)


## Wins the called fight that comes now, and reads what is said after it.
func win_against(id: String, prize: int) -> String:
	await until(func() -> bool: return story().box.is_open() or fight() != null, id + " to come")
	var said: String = await talk_through(id, false) if story().box.is_open() else ""
	await until(func() -> bool: return fight() != null, id + "'s fight")
	check(fight().battle.is_trainer(), "%s is a trainer" % id)
	var coins: int = party().coins
	await win_fight()
	await until(func() -> bool: return story().box.is_open(), id + "'s last words")
	check(party().coins == coins + prize, "%s pays %d (%d)" % [id, prize, party().coins - coins])
	said += await talk_through(id + " lost")
	await calm()
	return said


## Loses the called fight that comes now, on purpose.
func lose_against(id: String) -> void:
	if story().box.is_open():
		await talk_through(id, false)
	await until(func() -> bool: return fight() != null, id + "'s fight")
	await steps(2)
	fight().time_scale = 6.0
	for f: Fighter in party().team():
		f.hurt = f.max_hp()
	fight().battle._mine_down()
	fight()._after_action()
	await end_fight()
	await talk_through(id + " won")
	await steps(20)
	if life().panel.visible and life().panel_buttons.get_child_count() > 0:
		await tap(life().panel_buttons.get_child(0) as Button)
	await calm()
	if (screen().get_node("Doors") as BuildingDoors).is_inside():
		await out_of_room()
