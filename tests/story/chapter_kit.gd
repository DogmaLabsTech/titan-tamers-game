class_name ChapterKit
extends GameTest
## What the chapter tests (tests/story/test_chapter2.gd .. test_chapter5.gd) share: a made-up save
## of their own (never the player's) with the earlier chapters done, Story Mode with its story side,
## and ways to play it as a player would: travel by the signpost, talk to people (keyboard,
## controller, touch and mouse in turn), meet a villain or a trainer and win the fight, the gym's
## leader, the badge and the closing message. Each check says what it saw.

## Every chapter's flags once it is done, as the welcome backs set them (data/story/chapter*.json).
const DONE_FLAGS: Dictionary[int, Array] = {
	1: ["met_rowan", "first_catch", "beat_juno", "got_sprout", "ch1_done", "road_shellport"],
	2: ["ch2_arrived", "beat_hackeen_1", "got_tide", "ch2_done", "road_cinder-hollow"],
	3: ["ch3_arrived", "beat_hackeen_2", "beat_juno_3", "got_ember", "ch3_done", "road_galecrest"],
	4: ["ch4_arrived", "beat_hackerlord_4", "got_gale", "ch4_done", "road_starfall-summit"],
}
const BADGES: Array[String] = ["first", "tide", "ember", "gale", "star"]

var router: GameRouter
var file: String
## Which way the next line is moved on: 0 keyboard, 1 controller, 2 touch, 3 mouse.
var _way: int = 0


## Opens Story Mode on the save `save_name`; in phase 1 it is written first: chapters before
## `chapter` done, their badges, `fighters` and the coins. False when Story Mode has no story side.
func open_story(save_name: String, chapter: int, fighters: Array) -> bool:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/%s.json" % [checkout, save_name]
	if phase() == 1:
		clear()
		var flags: Array = []
		for c: int in range(1, chapter):
			flags.append_array(DONE_FLAGS[c])
		write({"version": 1, "titans": [], "coins": 500, "balls": 10, "badges": BADGES.slice(0, chapter - 1),
			"flags": flags, "fighters": fighters, "unknown_field": {"kept": true}})
	GameSave.of(root).use_file(file)
	await router.go("story")
	await settle()
	check(story() != null, "Story Mode has its story side")
	if story() == null:
		StoryLife.in_scripts = false
		return false
	story().box.speed_override = 6.0
	return true


## Fighters for a made-up save: `count` titans at `level`.
static func team(count: int, level: int) -> Array:
	var ids: Array[String] = ["blazehound", "splashfin", "thornbeast", "voltjaw", "boulderback", "frostfang", "magmaw"]
	var out: Array = []
	for i: int in count:
		out.append({"uid": "t%d" % i, "id": ids[i % ids.size()], "level": level, "xp": 0, "hurt": 0})
	return out


func finish() -> void:
	StoryLife.in_scripts = false


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func write(data: Dictionary) -> void:
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out := FileAccess.open(file, FileAccess.WRITE)
	out.store_string(JSON.stringify(data))
	out.close()


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func story() -> StoryLife:
	return screen().get_node_or_null("StoryLife") as StoryLife


func life() -> BattleLife:
	return screen().get_node("BattleLife") as BattleLife


func fight() -> BattleScreen:
	return life().fight


func travel() -> PlaceTravel:
	return screen().get_node("PlaceTravel") as PlaceTravel


func party() -> Party:
	return life().party


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func until(done: Callable, what: String, most: int = 1200) -> bool:
	for i: int in most:
		if done.call():
			return true
		await process_frame
		await physics_frame
	check(false, "timed out waiting for " + what)
	return false


func saved() -> Dictionary:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(file))
	return data if data is Dictionary else {}


func saved_flags() -> Array:
	return saved().get("flags", [])


func title() -> String:
	return (screen().get_node("Title") as Label).text


## Moves the open talk on by the next way in turn (keyboard, controller, touch, mouse).
func next_line() -> void:
	match _way % 4:
		0:
			await press_key(KEY_ENTER)
		1:
			await press_button(JOY_BUTTON_A)
		2:
			await tap(story().box.catcher)
		3:
			await click(story().box.catcher)
	_way += 1


## Reads every line of the open talk (and, with `follow`, any that follow at once: tips, the next
## event) to the end, the world standing still meanwhile. Returns "who: text" lines.
func talk_through(what: String, follow: bool = true) -> String:
	var said: String = ""
	if not await until(func() -> bool: return story().box.is_open(), what + " to start"):
		return said
	while story().box.is_open():
		check(screen().tamer().held, "the tamer stands still while " + what)
		said += "%s: %s\n" % [story().box.who_label.text, story().box.text_label.text]
		if story().box.typing():
			await next_line()
		await next_line()
		await steps(2)
		if follow and not story().box.is_open():
			await until(func() -> bool: return story().box.is_open() or fight() != null or life().panel.visible \
					or life().badge_card != null or story().credits != null or story().crests != null \
					or (not story().busy() and story()._queue.is_empty()), "the story to go on")
	return said


## Whatever talk comes next by itself (read already when it opened at once): "" when none starts.
func rest_of_talk(what: String) -> String:
	for i: int in 120:
		if story().box.is_open():
			return await talk_through(what)
		await physics_frame
	return ""


## Waits until nothing in the story runs.
func calm() -> void:
	await until(func() -> bool: return not story().busy() and story()._queue.is_empty() and not story().box.is_open(), "the story to be calm")


## Puts the tamer at `at` (the world) without a walk being counted.
func stand(at: Vector3, yaw: float = 0.0) -> void:
	screen().tamer().place_at(at, yaw)
	story()._last_feet = at
	await steps(3)


## Steps of the tamer that count as a walk (for distance hooks): `metres` in small steps north.
func walk_north(metres: float) -> void:
	var at: Vector3 = screen().tamer().global_position
	var done: float = 0.0
	while done < metres:
		at.z -= 0.5
		done += 0.5
		screen().tamer().place_at(at, 0.0)
		await physics_frame


## No talk starts by itself for a while (a restart must not replay a finished scene).
func nothing_replays(what: String) -> void:
	await steps(40)
	check(not story().box.is_open() and story()._queue.is_empty() and fight() == null, "nothing replays: " + what)


## Travels from the signpost where the tamer is to `id` (Travel tapped, the place tapped).
func travel_by_sign(id: String) -> void:
	await stand(travel().sign_spot() + Vector3(1.2, 0.0, 0.4))
	screen().camera().snap()
	await steps(2)
	check(travel().prompt.visible, "Travel shows by the signpost")
	await tap(travel().prompt)
	await steps(2)
	var choice: Button = travel().choices.get_node_or_null(id.to_pascal_case().replace("-", "")) as Button
	check(choice != null and travel().panel.visible, "the travel panel lists %s" % id)
	if choice == null:
		return
	await tap(choice)
	await until(func() -> bool: return not travel().travelling(), "the trip to " + id)
	check(travel().area == id, "the tamer is in %s" % id)
	story()._last_feet = screen().tamer().global_position


## Puts the tamer in place `id` at once if it is not there (after a restart).
func be_in(id: String) -> void:
	if travel().area != id:
		travel().go_now(id)
		await steps(3)
	story()._last_feet = screen().tamer().global_position


## Talks to townsperson `id` (walks up, presses accept or taps Talk); returns what they said.
func talk_to_person(id: String) -> String:
	var figure: StoryFigure = story().figures.get(id)
	check(figure != null and figure.is_inside_tree(), "%s stands in the world" % id)
	if figure == null:
		return ""
	await stand(figure.global_position + Vector3(1.2, 0.0, 0.0))
	check(story().near == id and story().talk_button.visible, "walking up to %s shows Talk" % id)
	if _way % 2 == 0:
		await press_button(JOY_BUTTON_A)
	else:
		await tap(story().talk_button)
	var said: String = await talk_through("talking to " + id)
	await calm()
	return said


## Walks from place `id`'s town through the opening in its north hedge into the wild area.
func into_wild(id: String) -> void:
	await stand(PlaceMaps.world(id, Vector2(0.0, -14.0)))
	await stand(PlaceMaps.world(id, Vector2(0.0, -17.5)))


## A called trainer (a villain, Juno) walks up and fights: their lines, the fight (no catching), the
## win and their lines after it (not what follows: the tests read that); they pay `prize` once.
## `music` (optional): the tune the event plays while they walk up. Returns everything said.
func called_fight(id: String, prize: int, music: String = "") -> String:
	if not await until(func() -> bool: return screen().get_node("World").find_child("Comer_" + id, true, false) != null, id + " to come"):
		return ""
	var comer: StoryFigure = screen().get_node("World").find_child("Comer_" + id, true, false) as StoryFigure
	var model: String = str(story().book.who(id).get("model", "tamer"))
	if model.begins_with(StoryFigure.TITAN):
		check(comer.model is TitanModel and (comer.model as TitanModel).titan_id == model.trim_prefix(StoryFigure.TITAN),
				"%s is shown with its own titan model (%s)" % [id, comer.model])
	if not music.is_empty():
		check(story().music_now == music, "%s's scene plays the %s tune (%s)" % [id, music, story().music_now])
	if comer.life != null and await until(func() -> bool: return story().box.visible, id + "'s words"):
		check(comer.player.current_animation == StoryFigure.TALK, "%s moves their mouth and hands as they talk (%s)" % [id, comer.player.current_animation])
	var said: String = await talk_through(id + " talks")
	if model.begins_with(StoryFigure.TITAN) and is_instance_valid(comer):
		# A titan's model looks along its +z: it must look at the tamer it walked up to.
		var to_tamer: Vector3 = screen().tamer().global_position - comer.global_position
		var front: Vector3 = comer.model.global_basis.z
		to_tamer.y = 0.0
		front.y = 0.0
		check(to_tamer.normalized().dot(front.normalized()) > 0.7, "%s's titan faces the tamer (%.2f)" % [id, to_tamer.normalized().dot(front.normalized())])
	if not await until(func() -> bool: return fight() != null, id + "'s fight"):
		return said
	check(fight().battle.is_trainer() and not fight().ball_button.visible, "%s's titans cannot be caught" % id)
	var theirs: Array = fight().battle.foes.map(func(f: Fighter) -> Array: return [f.species.id, f.level])
	var wanted: Array = (story().book.trainers[id]["team"] as Array).map(func(e: Array) -> Array: return [str(e[0]), int(e[1])])
	check(theirs == wanted, "%s fights with the team in the data (%s)" % [id, theirs])
	var coins: int = party().coins
	await win_fight()
	said += await talk_through(id + " lost", false)
	check(party().has_flag("beat_" + id) and saved_flags().has("beat_" + id), "beating %s is saved" % id)
	check(party().coins == coins + prize, "%s pays %d coins once (got %d)" % [id, prize, party().coins - coins])
	return said


## A trainer standing in place `id`'s wild area spots the tamer coming near, walks up and fights.
func trainer_spots(trainer: String, place: String, from: float = 8.0) -> String:
	var figure: StoryFigure = story().figures.get(trainer)
	check(figure != null, "%s stands in %s" % [trainer, place])
	if figure == null:
		return ""
	var data: Dictionary = story().book.trainers[trainer]
	var toward: Vector3 = PlaceMaps.world(place, Vector2(0.0, float(data["at"][1]))) - figure.global_position
	var near: Vector3 = figure.global_position + toward.normalized() * (float(data["spot"]) - 0.6)
	await stand(near + toward.normalized() * from)
	await stand(near)
	await until(func() -> bool: return figure.mark.visible or story().box.is_open(), trainer + " to spot the tamer")
	var said: String = await talk_through(trainer + " talks")
	if not await until(func() -> bool: return fight() != null, trainer + "'s fight"):
		return said
	var coins: int = party().coins
	await win_fight()
	said += await talk_through(trainer + " lost")
	await calm()
	check(party().has_flag("beat_" + trainer) and party().coins == coins + int(data["prize"]), "%s pays %d coins" % [trainer, data["prize"]])
	return said


## Wins the fight on screen: each foe nearly worn out, the first move ends it.
func win_fight() -> void:
	fight().time_scale = 6.0
	await until(func() -> bool:
		var b: Battle = fight().battle
		if b.phase == Battle.Phase.CHOOSE and not fight().popup.visible and not fight()._ball_busy():
			b.foe().hurt = b.foe().max_hp() - 1
			fight()._on_move(0)
		return b.phase == Battle.Phase.OVER, "the fight to be won", 3000)
	await end_fight()


func end_fight() -> void:
	if not await until(func() -> bool: return fight() != null and fight().popup.visible and fight().popup_buttons.has_node("GoOn") and not (fight().popup_buttons.get_node("GoOn") as Button).disabled, "the end card"):
		return
	await wait_frames(2)
	await click(fight().popup_buttons.get_node("GoOn") as Button)
	await steps(4)
	check(fight() == null, "the fight closes")


## Marks the members of the gym of the place the tamer is in as beaten, as winning their fights does
## (those are played in tests/story/test_gym_battles_<gym>.gd): the way to the leader is open.
func members_beaten() -> void:
	for member: Dictionary in GameGyms.members_of(life().gym_id()):
		party().set_flag(GameGyms.beaten_flag(member["id"]))


## In the gym of the place the tamer is in (its members beaten): the leader's lines, the question, the fight won, the
## badge screen (a new badge), then what is said after. Returns [the leader's lines, after].
func gym_fight() -> Array[String]:
	members_beaten()
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	(screen().get_node("Doors") as BuildingDoors).start_inside("gym", rooms.counter_spot("gym"), 0.0)
	await steps(6)
	await calm()
	check(life().prompt.visible, "the leader's counter offers a fight")
	await press_key(KEY_ENTER)
	var intro: String = await talk_through("the leader talks")
	await until(func() -> bool: return life().panel.visible, "the gym's question")
	await click(life().panel_buttons.get_node("Fight") as Button)
	await steps(2)
	check(fight() != null and fight().battle.gym and not fight().battle.is_trainer(), "the gym fight starts")
	if fight() == null:
		return [intro, ""]
	var new_badge: bool = not party().badges.has(str(fight().battle.gym_data.get("badge", "")))
	await win_fight()
	if new_badge:
		await until(func() -> bool: return life().badge_card != null, "the badge screen")
		if life().badge_card != null:
			await until(func() -> bool: return life().badge_card.ready_for_press(), "the badge screen takes a press")
			await press_key(KEY_ENTER)
	var after: String = ""
	await steps(4)
	if story().box.is_open() or not story()._queue.is_empty():
		after = await talk_through("after the gym fight")
	await calm()
	return [intro, after]


## Leaves the room the tamer is in, back to the town outside its door.
func out_of_room() -> void:
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	screen().tamer().place_at(BuildingDoors.room_arrival(doors.building), PI)
	await steps(2)
	for i: int in 400:
		if doors.trip == BuildingDoors.Trip.OUTSIDE:
			break
		screen().tamer().held = true
		screen().tamer().held_push = Vector2(0.0, 0.6)
		await physics_frame
	screen().tamer().held = false
	screen().tamer().held_push = Vector2.ZERO
	await steps(3)
	story()._last_feet = screen().tamer().global_position
