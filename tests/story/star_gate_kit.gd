class_name StarGateKit
extends ChapterKit
## What the star gate tests share (test_star_gate.gd, test_lantern_hollow.gd, test_moonwater_cove.gd, test_thunder_shelf.gd, test_ember_deep.gd,
## test_star_garden.gd): a made-up save of a player who has
## finished the story as a version before the star gates saved it (never the player's own), and the tamer walked by the
## stick, as a player holds it.

const HOLLOW: String = "lantern-hollow"
const COVE: String = "moonwater-cove"
const SHELF: String = "thunder-shelf"
const DEEP: String = "ember-deep"
const GARDEN: String = "star-garden"
## Every flag of the story up to the ending (the chapters' own data tests check they are real).
const ENDING: Array[String] = ["ch5_arrived", "beat_juno_5", "juno_team", "got_star", "beat_hackerlord_5", "beat_darklord",
	"crests_shone", "got_diamondknite", "game_complete"]


## A finished player's save, with `more` flags over the ending's.
static func finished_save(more: Array = []) -> Dictionary:
	var flags: Array = []
	for c: int in DONE_FLAGS:
		flags.append_array(DONE_FLAGS[c])
	flags.append_array(ENDING)
	flags.append_array(more)
	return {"version": 1, "titans": [], "coins": 500, "balls": 10, "badges": BADGES.duplicate(), "flags": flags,
		"fighters": team(6, 45), "unknown_field": {"kept": true}}


## Story Mode opened again on the save as it is now, or on `new_save` in its place (a restart, without one).
func open_again(new_save: Dictionary = {}) -> void:
	StoryPlace.force_on = true
	await router.go("menu")
	await settle()
	if not new_save.is_empty():
		clear()
		write(new_save)
	GameSave.of(root).use_file(file)
	await router.go("story")
	await settle()
	story().box.speed_override = 6.0


func home_gate() -> StarGate:
	return screen().get_node("World/StarGate") as StarGate


## The gate of the place the tamer is in.
func gate() -> StarGate:
	return home_gate() if travel().area == GamePlaces.HEARTHFIELD else travel().place.gate


## Walks the tamer to `target` as a player holding the stick would, until it is there, `done` says so, or it sticks.
func walk_to(target: Vector3, what: String, done: Callable = Callable()) -> bool:
	var best: float = INF
	var since: int = 0
	for k: int in 1500:
		var at: Vector3 = screen().tamer().global_position
		var gap := Vector2(target.x - at.x, target.z - at.z)
		if (done.is_valid() and done.call()) or gap.length() < 0.5:
			await _let_go()
			return true
		_stick(gap.normalized())
		await physics_frame
		if gap.length() < best - 0.05:
			best = gap.length()
			since = 0
		else:
			since += 1
			if since > 100:
				break
	await _let_go()
	check(false, "%s: the tamer gets there (stuck %.1f m off, at %s)" % [what, best, screen().tamer().global_position])
	return false


## Pushes the stick so that the tamer goes `push`'s way over the ground (y is south), however the camera has turned.
func _stick(push: Vector2) -> void:
	push = push.rotated(screen().tamer().view_yaw)
	for axis: int in 2:
		var move := InputEventJoypadMotion.new()
		move.axis = (JOY_AXIS_LEFT_X if axis == 0 else JOY_AXIS_LEFT_Y) as JoyAxis
		move.axis_value = push[axis]
		Input.parse_input_event(move)


func _let_go() -> void:
	_stick(Vector2.ZERO)
	await steps(2)


## Every spot of the place beyond `id` that a player would want (`todo`, its path, tall grass and titans' homes), walked to
## from its start along the path; then running at its edge on all four sides. `task`: what there is to do, which rests.
func every_corner(id: String, todo: Array[Vector2], task: Node) -> void:
	life().wild.process_mode = Node.PROCESS_MODE_DISABLED
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	task.process_mode = Node.PROCESS_MODE_DISABLED
	story().process_mode = Node.PROCESS_MODE_DISABLED
	var data: Dictionary = PlaceMaps.of(id)
	var spots: Array[Vector2] = todo.duplicate()
	spots.append_array(data["wild_path"])
	for g: Array in data["grass"]:
		spots.append(g[0])
	spots.append_array(data["homes"])
	Engine.time_scale = 3.0
	Engine.physics_ticks_per_second = 180
	Engine.max_physics_steps_per_frame = 24
	var reached: int = 0
	for spot: Vector2 in spots:
		await stand(PlaceMaps.start(id))
		var ok: bool = true
		for corner: Vector2 in data["wild_path"]:
			if ok and corner.y > spot.y - 1.0:
				ok = await walk_to(PlaceMaps.world(id, corner), "the path to %s" % spot)
		reached += 1 if ok and await walk_to(PlaceMaps.world(id, spot), "to %s" % spot) else 0
	check(reached == spots.size(), "every spot can be walked to from the path (%d of %d)" % [reached, spots.size()])
	for push: Vector2 in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
		await stand(PlaceMaps.world(id, Vector2(-8.0 if push.x < 0.0 else 8.0, -10.0 if push.y >= 0.0 else -24.0)))
		_stick(push)
		await steps(400)
		await _let_go()
		check(PlaceMaps.contains(id, screen().tamer().global_position) and screen().tamer().global_position.y > -0.5,
				"its edge holds (%s: %s)" % [push, screen().tamer().global_position - PlaceMaps.origin(id)])
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 60
	Engine.max_physics_steps_per_frame = 8
	await stand(PlaceMaps.start(id))
	for part: Node in [life().wild, travel().place.wild, task, story()]:
		part.process_mode = Node.PROCESS_MODE_INHERIT


## The wild titan of kind `species` in the place the tamer is in ({}: none).
func guardian(species: String) -> Dictionary:
	for w: Dictionary in travel().place.wild.wanderers:
		if str(w["species"]) == species:
			return w
	return {}


## Walking up to it starts a fight with it, and it can be caught as any wild titan.
func meet_the_guardian(species: String, level: int) -> void:
	var here: String = travel().area
	var at: Vector3 = (guardian(species)["node"] as Node3D).global_position
	await stand(at + Vector3(0.0, 0.0, 4.5))
	WildLife.meet_in_scripts = true
	await walk_to(at, "to the guardian", func() -> bool: return life().meeting() or fight() != null)
	await until(func() -> bool: return fight() != null, "the guardian's fight")
	WildLife.meet_in_scripts = false
	if fight() == null:
		return
	check(fight().battle.foe().species.id == species and fight().battle.foe().level == level, "it is the guardian, level %d" % level)
	check(not fight().battle.is_trainer() and fight().ball_button.visible, "and it can be caught")
	await until(func() -> bool: return fight().battle.phase == Battle.Phase.CHOOSE and not fight().run_button.disabled, "the player's turn")
	await tap(fight().run_button)
	await steps(40)  # A new card takes no tap at once.
	await tap(fight().popup_buttons.get_node("Leave") as Button)
	await end_fight()
	await calm()
	check(travel().area == here and not screen().tamer().held, "and after it the tamer is back in the place")


## The pause menu's map: it says where the tamer is, shows them where the gate stands, and offers no trip.
func the_map(id: String) -> void:
	await press_key(KEY_ESCAPE)
	await steps(2)
	var menu: PauseMenu = screen().get_node("PauseMenu") as PauseMenu
	await tap(menu.main_button("Map"))
	await steps(2)
	var map: PauseMap = menu.stack[-1] as PauseMap if not menu.stack.is_empty() else null
	check(map != null and map.where_label.text == "You are here: " + GamePlaces.title(id), "the map says where you are (%s)" % (map.where_label.text if map != null else ""))
	check(map != null and map.here_area == GamePlaces.on_map(id), "and shows it at the gate's place")
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ESCAPE)
	await steps(3)
	check(not menu.is_open(), "the pause menu closes")


## Worn out in place `id`, the tamer wakes in the Medical Center of the town the gate stands in, as the end card says.
func lose_to_a_wild_one(id: String) -> void:
	await stand(PlaceMaps.start(id))
	life().start_fight([Fighter.make(GameTitans.of(root), "vinelet", 9)] as Array[Fighter], false, "Lost here")
	await until(func() -> bool: return fight() != null, "a wild one's fight")
	if fight() == null:
		return
	await steps(2)
	fight().time_scale = 6.0
	for f: Fighter in party().team():
		f.hurt = f.max_hp()
	fight().battle._mine_down()
	check(fight().battle.outcome == "lost", "lost (%s)" % fight().battle.outcome)
	fight()._after_action()
	await end_fight()
	await rest_of_talk("what waits at home")
	await calm()
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	check(travel().area == GamePlaces.on_map(id) and doors.building == "medical", "it wakes in the Medical Center (%s, %s)" % [travel().area, doors.building])
	check(party().fighters.all(func(f: Fighter) -> bool: return f.hurt == 0) and not screen().tamer().held, "healed and free to go")


func finish() -> void:
	StoryPlace.force_on = false
	super.finish()
