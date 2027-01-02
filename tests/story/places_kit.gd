class_name PlacesKit
extends GameTest
## One of the island's other places (PlaceMaps, PlaceArea, PlaceTravel), from a made-up save that holds
## every badge before the summit's. It is reached from Hearthfield's signpost's travel panel (each
## place by another way: keys, a tap, a click, the controller's A). Then, for a walk
## (test_place_walk_<place>.gd): its town and wild area are walked end to end and against their hedges
## without falling out or sticking. For a visit (test_place_visit_<place>.gd): the music follows town
## and wild; walking through a door goes into the right room and back out onto the same building's
## step; the healer heals, the shop sells, the gym fights with that place's leader team and gives its
## badge once; its buildings and trees fade when they hide the tamer and its lamps glow at night;
## wild titans come from the place's own pool and levels; Escape and Start close the travel panel
## (not opening the pause menu); and travel home shows Hearthfield again. Each file sets `place` and `walk`. Made-up saves only, never the player's.
## An error line in the run (a SCRIPT ERROR such as an invalid cast, or an engine ERROR) fails it, as
## tests/check.sh would, even when the test went on after it (ErrorWatch).

const SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "coins": 900, "balls": 9, "badges": ["first", "tide", "ember", "gale"], "fighters": [{"uid": "u0", "id": "blazehound", "nickname": "Zorb", "level": 45, "xp": 0, "hurt": 0}, {"uid": "u1", "id": "splashfin", "nickname": "Quix", "level": 45, "xp": 0, "hurt": 0}]}'
## How far (m) from a spot counts as there, and how long (s) a stretch of the walk may take.
const NEAR: float = 0.7
const STRETCH_TIME: float = 12.0
## Seconds without getting nearer that count as stuck.
const STUCK_TIME: float = 2.0
## How many wild titans are picked to check a place's pool and levels.
const SAMPLES: int = 400
## The walk runs this many times as fast: physics ticks this much more often, each the same 1/60 s of
## game time (Engine.time_scale), so the tamer moves exactly as it does in play (as RoomWalkKit).
const STEPS_PER_SECOND: int = 60
const SPEED_UP: int = 4

## The place (a PlaceMaps id) and whether to walk it (else visit it).
var place: String = ""
var walk: bool = false

var router: GameRouter
var file: String


func run() -> void:
	var watch: ErrorWatch = ErrorWatch.start()
	await visit_or_walk()
	no_error_lines(watch)


## A run's error lines fail it (as check.sh would), even when the test went on after them.
func no_error_lines(watch: ErrorWatch) -> void:
	var seen: PackedStringArray = watch.seen()
	watch.stop()
	check(seen.is_empty(), "no error lines in the run (%d: %s)" % [seen.size(), " | ".join(seen.slice(0, 3))])


func visit_or_walk() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/places-save.json" % checkout
	write(SAVE)
	await router.go("story")
	await settle()
	await steps(4)
	var ways: Array = [_by_key.bind(KEY_ENTER), _by_tap, _by_click, _by_button.bind(JOY_BUTTON_A)]
	await travel_by_panel(place, ways[PlaceMaps.PLACES.keys().find(place) % ways.size()])
	if travel().area == place:
		if walk:
			var normal_steps: int = Engine.max_physics_steps_per_frame
			Engine.physics_ticks_per_second = STEPS_PER_SECOND * SPEED_UP
			Engine.max_physics_steps_per_frame = 8 * SPEED_UP
			Engine.time_scale = SPEED_UP
			await walk_the_place(place)
			Engine.physics_ticks_per_second = STEPS_PER_SECOND
			Engine.max_physics_steps_per_frame = normal_steps
			Engine.time_scale = 1.0
		else:
			await music_follows(place)
			await things_fade_and_lamps_glow(place)
			await doors_lead_in_and_out(place)
			await heal_shop_and_gym(place)
			await wild_titans_are_the_places(place)
			await back_home()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func write(text: String) -> void:
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(text)
	out.close()
	GameSave.of(root).use_file(file)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func travel() -> PlaceTravel:
	return screen().get_node("PlaceTravel") as PlaceTravel


func life() -> BattleLife:
	return screen().get_node("BattleLife") as BattleLife


func doors() -> BuildingDoors:
	return screen().get_node("Doors") as BuildingDoors


func tamer() -> Tamer:
	return screen().tamer()


func steps(count: int) -> void:
	for k: int in count:
		await physics_frame


func until(done: Callable, what: String, most: int = 600) -> bool:
	for k: int in most:
		if done.call():
			return true
		await physics_frame
	check(false, "waited too long for " + what)
	return false


func _by_key(key: Key) -> void:
	await press_key(key)


func _by_button(button: JoyButton) -> void:
	await press_button(button)


func _by_tap() -> void:
	await tap(travel().prompt)


func _by_click() -> void:
	await click(travel().prompt)


## Stands by the signpost of where the tamer is, opens the panel `open_with` (a key, a button, a tap
## or a click on Travel) and picks place `id` (by tap), then waits for the trip.
func travel_by_panel(id: String, open_with: Callable) -> void:
	var sign: Vector3 = travel().sign_spot()
	tamer().place_at(sign + Vector3(1.2, 0.0, 0.4))
	screen().camera().snap()
	await steps(3)
	check(travel().prompt.visible, "%s: Travel shows by the signpost" % travel().area)
	await open_with.call()
	await steps(2)
	check(travel().panel.visible and tamer().held, "the travel panel opens (%s) and the tamer waits" % open_with)
	var area := Rect2(Vector2.ZERO, screen().size)
	check(area.encloses(travel().panel.get_global_rect()), "the panel fits on the screen (%s)" % travel().panel.get_global_rect())
	var choice: Button = travel().choices.get_node(id.to_pascal_case().replace("-", "")) as Button
	await tap(choice)
	check(travel().travelling() and not travel().panel.visible, "picking %s starts the trip" % id)
	await until(func() -> bool: return not travel().travelling(), "the trip to %s" % id)
	await steps(2)
	check(travel().area == id and travel().place != null, "the tamer is in %s" % id)
	check(tamer().global_position.distance_to(PlaceMaps.start(id)) < 0.3, "at its start (%s)" % tamer().global_position)
	check(not (screen().get_node("World/Houses") as Node3D).visible, "Hearthfield's town is not drawn there")
	check(doors().houses == travel().place.houses, "its doors are the ones that open")
	check(screen().camera().world_rect == PlaceMaps.ground_rect(id), "the camera keeps to its ground")
	check(not tamer().held, "the tamer can walk")


## Walks to `target` (the world, on the ground) as a player running with the stick would. False (and
## a failed check) when it does not get there or sticks; `lowest` and `outside` are filled in.
func walk_to(target: Vector3, id: String, report: Dictionary) -> bool:
	var best: float = INF
	var since: float = 0.0
	var time: float = 0.0
	var step: float = Engine.time_scale / Engine.physics_ticks_per_second  # Game time per tick.
	tamer().held = true
	while time < STRETCH_TIME:
		var at: Vector3 = tamer().global_position
		var gap := Vector2(target.x - at.x, target.z - at.z)
		if gap.length() < NEAR:
			tamer().held = false
			return true
		tamer().held = true
		tamer().held_push = gap.normalized()
		await physics_frame
		time += step
		report["lowest"] = minf(float(report["lowest"]), tamer().global_position.y)
		if not PlaceMaps.contains(id, tamer().global_position):
			report["outside"] = true
		if gap.length() < best - 0.05:
			best = gap.length()
			since = 0.0
		else:
			since += step
			if since > STUCK_TIME:
				break
	tamer().held = false
	tamer().held_push = Vector2.ZERO
	check(false, "%s: the tamer gets from %s to %s (stuck %.1f m off)" % [id, tamer().global_position, target, best])
	return false


## The whole town (its three paths end to end) and the wild area (its path, every tall grass patch,
## every wanderer's home), then pushing at the hedges: never falling, never out of the place.
func walk_the_place(id: String) -> void:
	var data: Dictionary = PlaceMaps.of(id)
	var route: Array[Vector2] = [Vector2(0.0, 10.0), Vector2(-11.5, 10.0), Vector2(11.5, 10.0), Vector2(0.0, 10.0),
		Vector2(0.0, -1.0), Vector2(-12.5, -1.0), Vector2(12.5, -1.0), Vector2(0.0, -1.0)]
	for corner: Vector2 in data["wild_path"]:
		route.append(corner)
	var last: Vector2 = route[-1]
	for patch: Array in data["grass"]:
		route.append(patch[0])
		route.append(last)
	for home: Vector2 in data["homes"]:
		route.append(home)
		route.append(last)
	var back: Array = (data["wild_path"] as Array).duplicate()
	back.reverse()
	for corner: Vector2 in back:
		route.append(corner)
	route.append(PlaceMaps.START)
	var report: Dictionary = {"lowest": 0.0, "outside": false}
	var reached: int = 0
	for spot: Vector2 in route:
		if await walk_to(PlaceMaps.world(id, spot), id, report):
			reached += 1
		else:
			tamer().place_at(PlaceMaps.world(id, spot))
	check(reached == route.size(), "%s: the tamer walks the whole town and wild area (%d of %d spots)" % [id, reached, route.size()])
	# Running at each hedge (out past it) for a while: it stops at the hedge.
	var pushes: Array[Array] = [[Vector2(0.0, 12.5), Vector2(0.0, 30.0)], [Vector2(-12.0, 4.0), Vector2(-30.0, 4.0)],
		[Vector2(12.0, -1.0), Vector2(30.0, -1.0)], [Vector2(-15.0, -30.0), Vector2(-40.0, -30.0)],
		[Vector2(15.0, -40.0), Vector2(40.0, -40.0)], [Vector2(2.0, -50.0), Vector2(2.0, -80.0)]]
	for push: Array in pushes:
		tamer().place_at(PlaceMaps.world(id, push[0]))
		await steps(2)
		var target: Vector3 = PlaceMaps.world(id, push[1])
		tamer().held = true
		for k: int in 90:
			var at: Vector3 = tamer().global_position
			tamer().held_push = Vector2(target.x - at.x, target.z - at.z).normalized()
			await physics_frame
			report["lowest"] = minf(float(report["lowest"]), tamer().global_position.y)
		tamer().held = false
		tamer().held_push = Vector2.ZERO
		check(PlaceMaps.contains(id, tamer().global_position), "%s: the hedge stops the tamer running at it (%s)" % [id, tamer().global_position])
	check(float(report["lowest"]) > -0.5, "%s: the tamer never falls (lowest %.2f)" % [id, report["lowest"]])
	check(not bool(report["outside"]), "%s: and never leaves the place" % id)
	tamer().place_at(PlaceMaps.start(id))
	await steps(3)


## The town's tune in the town and its rooms, the wild tune past the opening.
func music_follows(id: String) -> void:
	var music: StoryMusic = screen().get_node("StoryMusic") as StoryMusic
	check(music.place_now() == "town", "%s: the town's tune at the start" % id)
	tamer().place_at(PlaceMaps.world(id, Vector2(0.0, -30.0)))
	await steps(3)
	check(music.place_now() == "wild", "%s: the wild tune in the wild area" % id)
	check(GamePlaces.where(id, "", tamer().global_position) == str(GamePlaces.PLACES[id]["wild"]), "%s: the map names the wild area" % id)
	tamer().place_at(PlaceMaps.start(id))
	await steps(3)
	check(music.place_now() == "town", "%s: the town's tune back in the town" % id)


## A building or a tree just south of the tamer (between it and the camera) fades; the town's lamps
## glow at night as Hearthfield's.
func things_fade_and_lamps_glow(id: String) -> void:
	var fader: SeeThrough = screen().see_through()
	var houses: HouseLife = travel().place.houses
	var house: Node3D = houses.get_child(0) as Node3D
	var size: Vector3 = houses.shapes[0]["size"]
	tamer().place_at(house.global_position - Vector3(0.0, 0.0, size.z / 2.0 + 0.6))
	await steps(30)
	check(fader.fade_of(house) > 0.3, "%s: the %s fades with the tamer behind it (%.2f)" % [id, houses.buildings[0], fader.fade_of(house)])
	# The first style tree (the kind that fades; Trees holds their bodies in order): a place may have
	# only its own kinds of tree, which never fade.
	var style: int = -1
	var trees: Array = PlaceMaps.of(id)["trees"]
	for i: int in trees.size():
		if style < 0 and str(PlaceKit.tree_spec(trees[i], i)["kind"]) == "style":
			style = i
	var trunk: Node3D = null
	if style >= 0:
		trunk = travel().place.get_node("Trees").get_child(0) as Node3D
		tamer().place_at(PlaceMaps.world(id, (PlaceKit.tree_spec(trees[style], style)["at"] as Vector2) + Vector2(0.0, -1.2)))
		await steps(30)
		check(fader.fade_of(trunk) > 0.3, "%s: a tree fades with the tamer behind it (%.2f)" % [id, fader.fade_of(trunk)])
	tamer().place_at(PlaceMaps.start(id))
	await steps(30)
	check(fader.fade_of(house) < 0.05 and (trunk == null or fader.fade_of(trunk) < 0.05), "%s: and both come back" % id)
	lamps_glow(id)


## The place's lamps glow at night and not at noon: the shared lamp posts' row (PropRows) and its own
## models' "Glow" windows and lamps (its own props, trees and walls: ModelRows), whichever it has.
func lamps_glow(id: String) -> void:
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	var lamps: PropRows = travel().place.get_node("Props") as PropRows
	var own: Array[BaseMaterial3D] = []
	for node: Node in travel().place.find_children("*", "MultiMeshInstance3D", true, false):
		if node.get_parent() is ModelRows:
			for material: BaseMaterial3D in (node.get_parent() as ModelRows).glow_materials():
				if not own.has(material):
					own.append(material)
	var held: bool = day.held
	var time: float = day.time
	day.held = true
	day.time = 0.0
	day.apply()
	check(lamps.glow() > 0.0, "%s: its lamps glow at night (%.2f)" % [id, lamps.glow()])
	for material: BaseMaterial3D in own:
		check(is_equal_approx(material.emission_energy_multiplier, DayCycle.NIGHT_GLOW), "%s: its own %s glows at night" % [id, material.resource_path])
	day.time = 0.5
	day.apply()
	check(is_zero_approx(lamps.glow()), "%s: and not at noon" % id)
	for material: BaseMaterial3D in own:
		check(is_equal_approx(material.emission_energy_multiplier, DayCycle.DAY_GLOW), "%s: its own windows are dim at noon" % id)
	day.time = time
	day.held = held
	day.apply()


## Each building: walking up its step and through its open door goes into its room; walking out
## puts the tamer back before the same building's door in this place.
func doors_lead_in_and_out(id: String) -> void:
	var houses: HouseLife = travel().place.houses
	for i: int in houses.shapes.size():
		var building: String = houses.buildings[i]
		var door: Array[Vector3] = houses.door_of(i)
		var before: Vector3 = doors().come_out_of(i)
		tamer().place_at(doors().step_out_of(i)[0] + door[1] * 1.0, PI)
		await steps(2)
		var report: Dictionary = {"lowest": 0.0, "outside": false}
		tamer().held = true
		for k: int in 240:
			if doors().trip != BuildingDoors.Trip.OUTSIDE:
				break
			tamer().held = true
			tamer().held_push = Vector2(-door[1].x, -door[1].z) * 0.6
			await physics_frame
		tamer().held = false
		await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE, "%s: into the %s" % [id, building])
		check(doors().building == building, "%s: the %s's door leads into its room (%s)" % [id, building, doors().building])
		check(not travel().place.is_visible_in_tree(), "%s: the place is not drawn in the room" % id)
		tamer().held = true
		for k: int in 400:
			if doors().trip == BuildingDoors.Trip.OUTSIDE:
				break
			tamer().held = true
			tamer().held_push = Vector2(0.0, 1.0) * 0.6
			await physics_frame
		tamer().held = false
		tamer().held_push = Vector2.ZERO
		await steps(2)
		var out: Vector3 = tamer().global_position
		check(doors().trip == BuildingDoors.Trip.OUTSIDE and travel().place.is_visible_in_tree(), "%s: back out of the %s" % [id, building])
		check(Vector2(out.x - before.x, out.z - before.z).length() < 1.6, "%s: before the %s's door (%s, wanted %s)" % [id, building, out, before])
		check(PlaceMaps.contains(id, out), "%s: still in the place" % id)
	tamer().place_at(PlaceMaps.start(id))
	await steps(3)


func enter(building: String) -> void:
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	doors().start_inside(building, rooms.counter_spot(building), 0.0)
	await steps(5)


## Walks out of the room the tamer is in from just inside its door (the counters stand behind
## tables and rings: the room walks, tests/story/test_room_walk_*.gd, walk those ways).
func leave_room() -> void:
	tamer().place_at(BuildingDoors.room_arrival(doors().building), PI)
	await steps(2)
	for k: int in 400:
		if doors().trip == BuildingDoors.Trip.OUTSIDE:
			break
		tamer().held = true
		tamer().held_push = Vector2(0.0, 1.0) * 0.6
		await physics_frame
	tamer().held = false
	tamer().held_push = Vector2.ZERO
	await steps(2)


## The healer heals, the shop sells a Potion, and the gym's leader fights with this place's team
## (GameGyms) and gives this place's badge, once.
func heal_shop_and_gym(id: String) -> void:
	var party: Party = life().party
	party.fighters[0].take(9)
	await enter("medical")
	check(life().prompt.visible and life().prompt.text == "Heal my titans", "%s: the healer offers to heal" % id)
	await tap(life().prompt)
	check(party.fighters[0].hurt == 0 and life().panel.visible, "%s: and heals" % id)
	await click(life().panel_buttons.get_node("Done") as Button)
	await leave_room()
	await enter("shop")
	check(life().buy_prompt.visible, "%s: the shop's counter" % id)
	await press_button(JOY_BUTTON_X)
	var coins: int = party.coins
	var potions: int = party.item_count(GameItems.POTION)
	await click(life().shop.buy_button(GameItems.POTION))
	check(party.item_count(GameItems.POTION) == potions + 1 and party.coins == coins - GameItems.price(GameItems.POTION), "%s: the shop sells a Potion" % id)
	await click(life().shop.done_button)
	await steps(2)
	await leave_room()
	check(doors().trip == BuildingDoors.Trip.OUTSIDE, "%s: out of the shop" % id)
	var gym_id: String = GamePlaces.gym_of(id)
	var gym: Dictionary = GameGyms.of(gym_id)
	var badge: String = gym["badge"]
	party.badges.erase(badge)
	await enter("gym")
	check(life().gym_id() == gym_id, "%s: its gym is %s" % [id, gym_id])
	await tap(life().prompt)
	check(life().panel.visible and life().asking.box.who_label.text == str(gym["leader"]), "%s: the box says who the leader is (%s)" % [id, life().asking.box.who_label.text])
	await click(life().panel_buttons.get_node("Fight") as Button)
	await steps(2)
	if life().fight == null:
		check(false, "%s: the gym fight starts" % id)
		return
	var battle: Battle = life().fight.battle
	var theirs: Array = []
	for f: Fighter in battle.foes:
		theirs.append([f.species.id, f.level])
	check(theirs == gym["team"], "%s: the leader's team is GameGyms' (%s)" % [id, theirs])
	check(battle.gym_data.get("badge") == badge, "%s: the fight gives the %s" % [id, gym["badge_name"]])
	var coins_before: int = party.coins
	life().fight.time_scale = 6.0
	await until(func() -> bool:
		if battle.phase == Battle.Phase.CHOOSE and not life().fight.popup.visible:
			battle.foe().take(battle.foe().hp() - 1)
			life().fight._on_move(0)
		return battle.phase == Battle.Phase.OVER, "%s: the gym fight to be won" % id, 4000)
	check(battle.outcome == "badge", "%s: won the badge (got %s)" % [id, battle.outcome])
	await end_fight()
	await until(func() -> bool: return life().badge_card != null, "%s: the badge screen" % id)
	if life().badge_card != null:
		var names: Array = life().badge_card.find_children("*", "Label", true, false).map(func(l: Label) -> String: return l.text)
		check(" ".join(names).contains(str(gym["badge_name"])), "%s: the badge screen shows the %s (%s)" % [id, gym["badge_name"], " ".join(names)])
		await until(func() -> bool: return life().badge_card.ready_for_press(), "%s: the badge screen takes a press" % id)
		life().badge_card.close()
		await steps(2)
	check(party.badges.count(badge) == 1 and party.coins == coins_before + int(gym["prize"]), "%s: the badge once and the prize (%d coins)" % [id, party.coins - coins_before])
	await tap(life().prompt)
	check(life().panel_text.text.contains("already have this badge"), "%s: asking again knows the badge is won" % id)
	await click(life().panel_buttons.get_node("NotNow") as Button)
	await steps(2)
	await leave_room()
	check(doors().trip == BuildingDoors.Trip.OUTSIDE and PlaceMaps.contains(id, tamer().global_position), "%s: out of the gym, in the place" % id)


func end_fight() -> void:
	var fight: BattleScreen = life().fight
	if not await until(func() -> bool: return fight.popup.visible and fight.popup_buttons.has_node("GoOn") and not (fight.popup_buttons.get_node("GoOn") as Button).disabled, "the end card"):
		return
	await wait_frames(2)
	await click(fight.popup_buttons.get_node("GoOn") as Button)
	await steps(4)
	check(life().fight == null, "the fight closes")


## Many picks of the place's wild titans: every one from its pool, at its levels; and a real meeting
## with one of its wanderers starts a fight with that titan.
func wild_titans_are_the_places(id: String) -> void:
	var data: Dictionary = PlaceMaps.of(id)
	var wild: WildLife = travel().place.wild
	var pool: Array = data["pool"]
	var levels: Vector2i = data["levels"]
	var seen: Dictionary[String, bool] = {}
	var bad: Array[String] = []
	for k: int in SAMPLES:
		var species: String = wild.pick_species()
		var level: int = wild.level_for(k % 2 == 0)
		seen[species] = true
		if not pool.has(species) or level < levels.x or level > levels.y:
			bad.append("%s %d" % [species, level])
	check(bad.is_empty(), "%s: every wild titan is from its pool and levels (%s)" % [id, bad.slice(0, 5)])
	check(seen.size() == pool.size(), "%s: and every titan of its pool turns up (%d of %d)" % [id, seen.size(), pool.size()])
	check(not wild.wanderers.is_empty(), "%s: wild titans wander there" % id)
	check(life().live_wilds() == ([wild] as Array[WildLife]), "%s: its wild titans are the only ones met (not Hearthfield's)" % id)
	for w: Dictionary in wild.wanderers:
		check(pool.has(w["species"]) and int(w["level"]) >= levels.x and int(w["level"]) <= levels.y, "%s: a wanderer from its pool: %s %d" % [id, w["species"], w["level"]])
	WildLife.meet_in_scripts = true
	wild._calm = 0.0
	var w0: Dictionary = wild.wanderers[0]
	var node: Node3D = w0["node"]
	tamer().place_at(node.global_position + Vector3(0.0, 0.2, 0.0))
	await until(func() -> bool: return life().fight != null, "%s: a wanderer to start a fight" % id)
	WildLife.meet_in_scripts = false
	if life().fight == null:
		return
	var foe: Fighter = life().fight.battle.foe()
	check(foe.species.id == w0["species"] and foe.level == int(w0["level"]), "%s: the fight is with that titan (%s %d)" % [id, foe.species.id, foe.level])
	life().fight.time_scale = 6.0
	life().fight.battle.run_away()
	life().fight._after_action()
	await end_fight()
	tamer().place_at(PlaceMaps.start(id))
	await steps(3)


## Back to Hearthfield from the last place: its town is drawn again, its doors and camera are back.
func back_home() -> void:
	await travel_by_panel_home()
	check(travel().area == GamePlaces.HEARTHFIELD and travel().place == null, "home again")
	check((screen().get_node("World/Houses") as Node3D).visible, "Hearthfield's town is drawn again")
	check(doors().houses == screen().get_node("World/Houses"), "its own doors open again")
	check(screen().camera().world_rect == FollowCamera.WORLD, "the camera keeps to its ground")
	check(tamer().global_position.distance_to(TownLayout.START) < 0.3, "at its start")
	check(life().live_wilds() == ([life().wild] as Array[WildLife]) and life().wilds.size() == 1, "and only Hearthfield's wild titans are met (%d kept)" % life().wilds.size())


func travel_by_panel_home() -> void:
	tamer().place_at(travel().sign_spot() + Vector3(1.2, 0.0, 0.4))
	await steps(3)
	var pause: PauseMenu = screen().get_node("PauseMenu") as PauseMenu
	var closers: Array = [_by_key.bind(KEY_ESCAPE), _by_button.bind(JOY_BUTTON_START)]
	for close: Callable in closers:
		await press_key(KEY_ENTER)
		await steps(2)
		check(travel().panel.visible, "the panel opens")
		await close.call()
		await steps(2)
		check(not travel().panel.visible and not pause.is_open() and not tamer().held, "%s closes the panel, not opening the pause menu" % close)
	await press_key(KEY_SPACE)
	await steps(2)
	check(travel().panel.visible, "Space opens the panel too")
	await tap(travel().choices.get_node("Hearthfield") as Button)
	await until(func() -> bool: return not travel().travelling(), "the trip home")
	await steps(2)
