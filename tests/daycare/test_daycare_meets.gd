extends PlacesKit
## Where other parts of the game meet at the Titan Daycare: rain falls up to its door, is only heard inside and falls again
## outside; the whole visit works with a controller alone, with buttons the player has moved too, and the quick buttons
## (team, map, wave, call) stay out of the way while the counter is open; a fused titan can stay there, is still the
## player's in the Fusion Lab, and all of it comes back from the file.

const TOWN: String = "shellport"
const HOUSE: String = "daycare"
const MEET_SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Bloop"}], "coins": 900, "balls": 3, "badges": ["first", "tide"], "fighters": [{"uid": "f0", "id": "blazehound", "level": 20, "xp": 0, "hurt": 0}, {"uid": "f1", "id": "mossling", "level": 8, "xp": 0, "hurt": 0}, {"uid": "f2", "id": "bubbo", "nickname": "Bloop", "level": 6, "xp": 0, "hurt": 0}]}'
const QUICK: Array[JoyButton] = [JOY_BUTTON_RIGHT_SHOULDER, JOY_BUTTON_BACK, JOY_BUTTON_X, JOY_BUTTON_Y, JOY_BUTTON_LEFT_STICK, JOY_BUTTON_RIGHT_STICK, JOY_BUTTON_LEFT_SHOULDER]


func visit_or_walk() -> void:
	FollowCamera.opens_with = FollowCamera.START_STYLE
	router = GameRouter.of(root)
	router.fade_time = 0.0
	file = "user://tests/%s/daycare-meets.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	write(MEET_SAVE)
	await router.go("story")
	await settle()
	travel().go_now(TOWN)
	await steps(4)
	await rain_to_the_door()
	await quick_buttons_wait()
	await a_fused_titan_stays()
	await with_moved_buttons()
	Weather.force("")
	PadLayout.reset(PadLayout.XBOX)
	PadLayout.fit()
	clear()


func day() -> DaycareLife:
	return screen().get_node("DaycareLife") as DaycareLife


func party() -> Party:
	return life().party


func menu() -> PauseMenu:
	return screen().get_node("PauseMenu") as PauseMenu


func weather() -> Weather:
	return (screen().get_node("World/DayCycle") as DayCycle).weather


func drops() -> bool:
	return (weather().get_node("Drops") as Node3D).is_visible_in_tree()


func rain_to_the_door() -> void:
	Weather.force(Weather.RAIN)
	(screen().get_node("World/DayCycle") as DayCycle).apply()
	var index: int = travel().place.houses.buildings.find(HOUSE)
	var way: Vector3 = travel().place.houses.door_of(index)[1]
	tamer().place_at(doors().step_out_of(index)[0] + way * 1.4)
	screen().camera().snap()
	await wait_frames(3)
	check(weather().kind == Weather.RAIN and drops(), "it rains before the daycare")
	var sounds: PlaceSounds = weather().get_node("Sounds") as PlaceSounds
	var loud: float = sounds.gain_of(0)
	check(loud > 0.0, "and is heard")
	for k: int in 240:
		if doors().trip != BuildingDoors.Trip.OUTSIDE:
			break
		tamer().held = true
		tamer().held_push = Vector2(-way.x, -way.z) * 0.6
		await physics_frame
	tamer().held = false
	tamer().held_push = Vector2.ZERO
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE, "in out of the rain")
	await steps(90)
	check(doors().building == HOUSE and not drops(), "no drop falls in the daycare")
	check(weather().falls > 0.0 and sounds.gain_of(0) > 0.0 and sounds.gain_of(0) < loud * 0.6, "the rain is softer on its roof (%.2f, %.2f)" % [sounds.gain_of(0), loud])
	await leave_room()
	await wait_frames(3)
	check(drops() and travel().area == TOWN, "it still rains outside")


func to_the_desk() -> void:
	if not doors().is_inside():
		doors().start_inside(HOUSE, BuildingDoors.room_arrival(HOUSE), 0.0)
		await steps(4)
	var spot: Vector3 = (day().room.find_child("Counter", true, false) as Node3D).global_position
	for k: int in 400:
		var gap := Vector2(spot.x - tamer().global_position.x, spot.z - tamer().global_position.z)
		if gap.length() < 0.5:
			break
		tamer().held = true
		tamer().held_push = gap.normalized() * 0.8
		await physics_frame
	tamer().held = false
	tamer().held_push = Vector2.ZERO
	await steps(3)
	check(day().at_counter(), "the tamer is at the desk")


func quick_buttons_wait() -> void:
	await to_the_desk()
	await press_button(JOY_BUTTON_A)
	await steps(3)
	check(day().panel != null, "A opens the counter")
	for button: JoyButton in QUICK:
		await press_button(button)
		await steps(2)
		check(day().panel != null and not menu().is_open() and not paused and tamer().held, "button %d opens nothing over the counter" % button)
	await press_button(JOY_BUTTON_B)
	await steps(3)
	check(day().panel == null and not tamer().held, "B closes the counter")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	await wait_frames(20)
	check(menu().is_open(), "at the desk RB opens the team")
	await press_button(JOY_BUTTON_START)
	await wait_frames(40)
	check(not menu().is_open() and not paused and day().at_counter(), "Start closes it and the desk is there again")


func a_fused_titan_stays() -> void:
	var titans: GameTitans = party().titans
	var mix: GameTitans.Titan = titans.get_titan("lilybob")
	check(mix != null and FusionRules.problem(party(), mix).is_empty(), "Mossling and Bubbo can make Lilybob")
	var made: Fighter = FusionRules.make(party(), mix)
	check(made != null and party().fighters.has(made), "Lilybob is made")
	if made == null:
		return
	check(Daycare.bring(party(), made.uid).is_empty(), "Lilybob stays at the daycare")
	day().fill()
	await steps(4)
	check(day().figures.has(made.uid) and day().figures[made.uid].is_visible_in_tree(), "and plays on a mat")
	check(FusionRules.problem(party(), mix) == FusionRules.HAVE_ONE % mix.name, "the Fusion Lab knows the player has one (%s)" % FusionRules.problem(party(), mix))
	GameSave.of(root).use_file(file)
	var again: Party = Party.open(GameSave.of(root), titans)
	var guest: Daycare.Guest = again.daycare.guest(made.uid)
	check(guest != null and guest.fighter.id == "lilybob" and guest.fighter.extra.get(FusionRules.FROM_FIELD) == ["mossling", "bubbo"], "the file has it whole")
	party().daycare.guest(made.uid).learned = 200
	var back: Daycare.PickUp = Daycare.pick_up(party(), made.uid)
	check(back != null and party().fighters.any(func(f: Fighter) -> bool: return f.id == "lilybob"), "and it comes home")


## Pick on X and the walking titan's button on A, kept in the save as the Controls page does it.
func with_moved_buttons() -> void:
	check(PadLayout.swap("a", "x", PadLayout.XBOX).is_empty(), "Pick and Call trade places")
	var kept: Error = party().persist_with(func(to: GameSave) -> void: to.set_field(PadLayout.FIELD, PadLayout.to_dict()))
	check(kept == OK, "and the save keeps it")
	GameInput.of(root).use_buttons()
	await to_the_desk()
	await press_button(JOY_BUTTON_A)
	await steps(3)
	check(day().panel == null, "A no longer opens the counter")
	await press_button(JOY_BUTTON_X)
	await steps(3)
	check(day().panel != null, "X does")
	await press_button(JOY_BUTTON_X)
	await steps(3)
	check(day().panel != null and day().panel.view == DaycarePanel.View.CHOOSE, "and picks a free mat")
	await press_button(JOY_BUTTON_B)
	await press_button(JOY_BUTTON_B)
	await steps(3)
	check(day().panel == null and not tamer().held, "B is Back as before")
