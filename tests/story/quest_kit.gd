class_name QuestKit
extends StarGateKit
## What the secret quests' tests and film share: a made-up save of a player who has the Sprout Badge, and ways to play a quest
## as a player does: by the stick, the button and the talking box.

const EGG: String = "gray-egg"


## A player who has just won the first badge, `more` flags besides, standing at `at` in Hearthfield.
static func one_badge(at: Vector3, more: Array = []) -> Dictionary:
	var flags: Array = DONE_FLAGS[1].duplicate()
	for tip: String in ["move", "bike", "grass", "catch", "heal", "shop", "bag"]:
		flags.append("tip_" + tip)
	flags.append_array(["beat_clover", "beat_puddle", "beat_gravel"])
	flags.append_array(more)
	return {"version": 1, "titans": [], "coins": 500, "balls": 10, "badges": BADGES.slice(0, 1), "flags": flags, "fighters": team(3, 12),
		"unknown_field": {"kept": true}, "place": {"area": GamePlaces.HEARTHFIELD, "room": "", "x": at.x, "y": at.y, "z": at.z, "yaw": 0.0}}


## `save` with `what` done in quest `id`.
static func with_quest(save: Dictionary, id: String, what: Array) -> Dictionary:
	save["quests"] = {"done": {id: what}, "follow": id}
	return save


func quests() -> QuestLife:
	return story().quests


func log_now() -> QuestLog:
	return party().quests


func thing(id: String) -> QuestThing:
	return quests().things.get(id)


static func park(x: float, z: float) -> Vector3:
	return QuestThing.spot(GamePlaces.HEARTHFIELD, [x, z])


## Walks to thing `id` from where the tamer is, until its button shows.
func walk_up_to(id: String, off: Vector3) -> void:
	await walk_to(thing(id).global_position + off, "to " + id, func() -> bool: return quests().near == thing(id) and quests().prompt.visible)


## Presses the quest's button by the next way in turn, and reads what comes of it ("" with `read` false).
func press_prompt(what: String, read: bool = true) -> String:
	await steps(2)
	check(quests().prompt.visible, "%s: its button shows" % what)
	match _way % 4:
		0:
			await press_key(KEY_ENTER)
		1:
			await press_button(JOY_BUTTON_A)
		2:
			await tap(quests().prompt)
		3:
			await click(quests().prompt)
	_way += 1
	return await talk_through(what) if read else ""


## Walks trail `mark` of leg `leg` of the prints `id`, spot by spot.
func follow_trail(id: String, leg: int, mark: String) -> void:
	for trail: Dictionary in thing(id).data["legs"][leg]["trails"]:
		if str(trail["mark"]) == mark:
			for at: Array in trail["line"]:
				if thing(id) == null or story().busy():
					return
				await walk_to(thing(id).here(at), "along the %s prints of leg %d" % [mark, leg], func() -> bool: return story().busy())


func pipes(id: String) -> QuestPipes:
	return thing(id) as QuestPipes


## Waits for the tune to be over, then walks to pipe `pipe` and blows into it.
func blow(id: String, pipe: int) -> void:
	await until(func() -> bool: return pipes(id).now == QuestPipes.Now.TURN, "the player's turn", 900)
	var before: Vector3 = pipes(id)._pipes[pipe].global_position + pipes(id).global_basis.z * 0.75
	await walk_to(before, "to pipe %d" % pipe, func() -> bool: return pipes(id).pipe_at(quests().feet()) == pipe)
	var count: int = pipes(id).played.size()
	await press_button(JOY_BUTTON_A)
	await steps(3)
	check(pipes(id) == null or pipes(id).played.size() > count, "pipe %d sounds" % pipe)


## Whistles every tune of `id` right, from the one the player is at.
func whistle_all(id: String) -> void:
	while pipes(id).tune < pipes(id)._tunes().size():
		for pipe: Variant in pipes(id)._tunes()[pipes(id).tune].duplicate():
			await blow(id, int(pipe))


## Talks to passer-by `id` from their free side (their friend stands on the other).
func talk_to_passer_by(id: String) -> String:
	var figure: StoryFigure = story().figures.get(id)
	check(figure != null, "%s stands in the town" % id)
	if figure == null:
		return ""
	var pair: String = figure.id.left(-1)
	var friend: StoryFigure = (figure.get_parent() as TownFolk).who(pair + ("b" if figure.id.ends_with("a") else "a"))
	await stand(figure.global_position + (figure.global_position - friend.global_position).normalized() * 1.2)
	check(story().near == id and story().talk_button.visible, "walking up to %s shows Talk (%s)" % [id, story().near])
	if _way % 2 == 0:
		await press_button(JOY_BUTTON_A)
	else:
		await tap(story().talk_button)
	var said: String = await talk_through("talking to " + id)
	await calm()
	return said
