extends GameTest
## The controller's quick buttons in town and in a fight (TownButtons, FightButtons, FightPause), pressed as a player would.

const SAVE: String = '{"version": 1, "titans": [], "coins": 120, "balls": 3, "badges": ["first"], "flags": ["met_rowan", "first_catch", "beat_juno", "got_sprout", "ch1_done", "road_shellport"], "bag": {"potion": 2}, "fighters": [{"uid": "u0", "id": "blazehound", "nickname": "Zorb", "level": 20, "xp": 40, "hurt": 60}, {"uid": "u1", "id": "cinderpup", "nickname": "Quix", "level": 5, "xp": 10, "hurt": 0}]}'
## Clear lawn in the first town.
const SPOT: Vector3 = Vector3(6.0, 0.0, 9.0)

var file: String


func run() -> void:
	var folder: String = "user://tests/%s/" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = folder + "town-buttons.json"
	clear()
	DirAccess.make_dir_recursive_absolute(folder)
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(SAVE)
	out.close()
	GameAudio.of(root).use_settings_file(folder + "town-buttons-settings.json")
	GameSave.of(root).use_file(file)
	StoryLife.in_scripts = true
	await GameRouter.of(root).go("story")
	screen().tamer().place_at(SPOT)
	screen().camera().snap()
	await everybody_done()
	await a_wave_never_leaves()
	await the_titan_comes()
	await team_and_map_at_one_press()
	await the_view()
	await what_to_do_next()
	await nothing_while_held()
	await a_fight()
	StoryLife.in_scripts = false
	clear()


func clear() -> void:
	for f: String in [file, file + ".bak", file + ".tmp"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(f)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func menu() -> PauseMenu:
	return screen().get_node("PauseMenu") as PauseMenu


func life() -> BattleLife:
	return screen().get_node("BattleLife") as BattleLife


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


## Waits until `done` is true, `most` seconds at the longest.
func until(done: Callable, what: String, most: float = 15.0) -> bool:
	var end: int = Time.get_ticks_msec() + int(most * 1000.0)
	while Time.get_ticks_msec() < end:
		if done.call():
			return true
		await process_frame
	check(false, "timed out waiting for " + what)
	return false


## Whoever has something to say at the start is heard out, until nobody has held the tamer for a while.
func everybody_done() -> void:
	var story: StoryLife = screen().get_node("StoryLife") as StoryLife
	var calm: int = 0
	for i: int in 3000:
		calm = calm + 1 if menu().can_open() and not story.busy() else 0
		if calm > 60:
			return
		if story.box.is_open():
			story.box.advance()
		await process_frame
	check(false, "timed out waiting for the story to be done")


func a_wave_never_leaves() -> void:
	await press_button(JOY_BUTTON_B)
	await steps(3)
	check(screen().tamer().move() == Tamer.WAVE, "B waves (%s)" % screen().tamer().move())
	for i: int in 4:
		await press_button(JOY_BUTTON_B)
	check(GameRouter.of(root).current == "story" and not menu().is_open(), "and never leaves Story Mode")
	await until(func() -> bool: return screen().tamer().move() == Tamer.IDLE, "the wave's end")
	await press_button(JOY_BUTTON_Y)
	await until(func() -> bool: return screen().tamer().is_riding(), "the bike")
	await steps(60)
	await press_button(JOY_BUTTON_B)
	await until(func() -> bool: return not screen().tamer().is_riding(), "B to get off the bike")
	await steps(60)


func the_titan_comes() -> void:
	var settings: GameSettings = GameAudio.of(root).settings
	settings.walk_with_titan = false
	await steps(5)
	check(screen().tamer().buddy == null, "the titan stays at home")
	await press_button(JOY_BUTTON_X)
	check(settings.walk_with_titan, "X calls it out")
	await until(func() -> bool: return screen().tamer().buddy != null and screen().tamer().buddy.visible, "the titan")
	await wait_frames(80)
	screen().tamer().buddy._hop = 0.0
	screen().get_node("TownButtons").set("_called", 0.0)
	await press_button(JOY_BUTTON_X)
	check(screen().tamer().buddy._hop > 0.0, "and says hello when it is called")
	check(not life().shop.visible, "no shop out here")


func team_and_map_at_one_press() -> void:
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	check(menu().is_open() and menu().current == "Team" and paused, "RB opens the team")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	check(menu().current == "Bag", "once more is the bag")
	await press_button(JOY_BUTTON_B)
	check(not menu().is_open() and not paused, "Back goes on playing")
	await press_button(JOY_BUTTON_BACK)
	check(menu().current == "Map", "View opens the map")
	await press_button(JOY_BUTTON_BACK)
	check(not menu().is_open(), "and closes it")
	await press_key(KEY_T)
	check(menu().current == "Team", "T is the keyboard's")
	await press_key(KEY_ESCAPE)
	check(not menu().is_open(), "Escape goes on playing")
	await press_button(JOY_BUTTON_START)
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_B)
	check(menu().is_open() and menu().stack.size() == 1, "a menu opened by Start still goes back to its first page")
	await press_button(JOY_BUTTON_B)
	await press_button(JOY_BUTTON_TOUCHPAD)
	await wait_frames(2)
	check(menu().is_open() and root.gui_get_focus_owner() == menu().main_button("Dex"), "the touchpad brings the Titan-dex's card, one press away")
	await press_button(JOY_BUTTON_START)


func the_view() -> void:
	var rig: ShoulderRig = screen().camera().rig
	rig.look(rig.yaw + 2.0, 30.0)
	await press_button(JOY_BUTTON_RIGHT_STICK)
	await create_timer(1.6).timeout
	check(absf(angle_difference(rig.yaw, screen().tamer().drawn_yaw())) < 0.05, "the right stick's click looks where the tamer looks (%.2f off)" % angle_difference(rig.yaw, screen().tamer().drawn_yaw()))
	var usual: float = rig._back
	for pull: Array in [[JOY_AXIS_TRIGGER_RIGHT, 0.75, "RT comes closer"], [JOY_AXIS_TRIGGER_LEFT, 1.4, "LT sees more"]]:
		var motion := InputEventJoypadMotion.new()
		motion.axis = pull[0]
		motion.axis_value = 1.0
		await send(motion)
		await create_timer(2.2).timeout
		check(rig._back < usual * pull[1] if pull[1] < 1.0 else rig._back > usual * pull[1], "%s (%.2f, usually %.2f)" % [pull[2], rig._back, usual])
		motion.axis_value = 0.0
		await send(motion)
		await create_timer(2.2).timeout
		check(absf(rig._back - usual) < 0.15, "and it is back as it was (%.2f)" % rig._back)
	check(not menu().is_open(), "the triggers do nothing else")


func what_to_do_next() -> void:
	var story: StoryLife = screen().get_node("StoryLife") as StoryLife
	story._goal_age = 60.0
	story._still = 0.0
	story.goal_label.modulate.a = 0.0
	await press_button(JOY_BUTTON_LEFT_STICK)
	check(story.goal_label.modulate.a > 0.9 and not story.goal_label.text.is_empty(), "the left stick's click says what to do next")


func nothing_while_held() -> void:
	screen().tamer().held = true
	for button: JoyButton in [JOY_BUTTON_RIGHT_SHOULDER, JOY_BUTTON_BACK, JOY_BUTTON_TOUCHPAD, JOY_BUTTON_X, JOY_BUTTON_B]:
		await press_button(button)
	check(not menu().is_open(), "while something else has the tamer nothing opens")
	screen().tamer().held = false
	await steps(2)


## The fight takes presses again (it is deaf for a moment after each card).
func rested(fight: BattleScreen) -> void:
	await wait_frames(3)
	await until(func() -> bool: return fight._deaf <= 0.0 and fight._settle <= 0.0, "the fight to listen")


func a_fight() -> void:
	var foe: Array[Fighter] = [Fighter.make(GameTitans.of(root), "bubbo", 12)]
	life().start_fight(foe, false, "A wild Bubbo!")
	var fight: BattleScreen = life().fight
	var quick: FightButtons = fight.get_node("FightButtons") as FightButtons
	if not await until(func() -> bool: return quick.choosing(), "the fight's buttons"):
		return
	await rested(fight)
	var battle: Battle = fight.battle
	await press_button(JOY_BUTTON_X)
	check(fight.popup.visible and fight.popup_title.text == "Your bag", "X opens the bag (%s)" % fight.popup_title.text)
	await rested(fight)
	await press_button(JOY_BUTTON_B)
	await rested(fight)
	await press_button(JOY_BUTTON_Y)
	check(fight.popup.visible and fight.popup_title.text == "Who goes in?", "Y swaps titans (%s)" % fight.popup_title.text)
	await rested(fight)
	await press_button(JOY_BUTTON_B)
	await rested(fight)
	await press_button(JOY_BUTTON_BACK)
	check(fight.popup.visible and fight.popup_text.text.contains("Water beats Fire."), "View tells what beats what")
	for strong: String in BattleRules.BEATS:
		check(BattleRules.type_multiplier(strong, BattleRules.BEATS[strong]) > 1.0, "and it is so: %s" % strong)
	await rested(fight)
	await press_button(JOY_BUTTON_B)
	await rested(fight)
	await press_button(JOY_BUTTON_LEFT_STICK)
	check(fight.popup.visible and fight.popup_text.text.contains("Bubbo"), "the left stick's click reads the last lines again (%s)" % fight.popup_text.text)
	await rested(fight)
	await press_button(JOY_BUTTON_B)
	await rested(fight)
	fight.bag_button.grab_focus()
	await press_button(PadLayout.TRIGGER_LEFT)
	await wait_frames(2)
	check(root.gui_get_focus_owner() in fight.move_buttons, "LT shows a good move (%s)" % root.gui_get_focus_owner())
	var balls: int = battle.party.balls
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	check(battle.party.balls == balls and battle.phase == Battle.Phase.CHOOSE, "RB throws nothing at a fresh titan")
	await press_button(JOY_BUTTON_RIGHT_STICK)
	check(battle.phase == Battle.Phase.CHOOSE and quick._cheered > 0.0, "a cheer costs no turn")
	await looks_round(fight, quick)
	# Pause: the fight stands still, with the controller's picture; any way out goes on.
	for way: JoyButton in [JOY_BUTTON_START, JOY_BUTTON_B, JOY_BUTTON_A]:
		await press_button(JOY_BUTTON_START)
		check(paused and fight.has_node("FightPause"), "Start pauses the fight")
		await press_button(JOY_BUTTON_X)
		check(not fight.popup.visible, "nothing of the fight hears a button then")
		await wait_frames(2)
		await press_button(way)
		await wait_frames(3)
		check(not paused and not fight.has_node("FightPause") and not fight.popup.visible and battle.phase == Battle.Phase.CHOOSE, "%d goes on, and does nothing in the fight" % way)
	var potions: int = battle.party.item_count(GameItems.POTION)
	await press_button(JOY_BUTTON_LEFT_SHOULDER)
	await rested(fight)
	check(fight.popup_title.text.begins_with("Potion on who"), "LB asks who gets the potion (%s)" % fight.popup_title.text)
	check(root.gui_get_focus_owner() != null and root.gui_get_focus_owner().name == &"Titan0", "the titan that fights first (%s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_A)
	check(battle.party.item_count(GameItems.POTION) == potions - 1, "and A gives it")
	# The dodge on the trigger.
	if await until(func() -> bool: return battle.phase == Battle.Phase.DODGE and fight.dodge_time > BattleRules.DODGE_DEAF and battle.ring_time() - fight.dodge_time <= battle.dodge_window() * 0.9, "the foe's attack"):
		await press_button(PadLayout.TRIGGER_RIGHT)
		check(fight.dodge_pressed >= 0.0, "RT dodges")
	# A tired foe: RB throws.
	await until(func() -> bool: return quick.choosing(), "the next turn")
	battle.foe().hurt = battle.foe().max_hp() - 1
	fight.refresh()
	await wait_frames(30)
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	check(battle.phase == Battle.Phase.THROWN and battle.party.balls == balls - 1, "RB throws the ball at a tired one")


## The right stick swings the view round the two titans while the player chooses: both stay in the picture, no button goes
## away, and it goes back by itself.
func looks_round(fight: BattleScreen, quick: FightButtons) -> void:
	var own: Callable = quick.stick
	var home: Vector3 = fight.camera.position
	var heart: Vector2 = fight._heart_point()
	var size: Vector2 = fight.root.size
	for way: Vector2 in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP, Vector2.DOWN]:
		quick.stick = func() -> Vector2: return way
		await create_timer(1.0).timeout
		var eye: Vector3 = fight.camera.position
		check(eye.distance_to(home) > 0.6, "the right stick looks round (%s: %.2f m)" % [way, eye.distance_to(home)])
		if way.x != 0.0:
			check(signf(eye.x - home.x) == -way.x, "pushed %s the view turns that way" % way)
		else:
			check(signf(eye.y - home.y) == way.y, "pushed %s it looks that way" % way)
		for side: int in 2:
			var at: Vector2 = fight.on_screen(fight.chest_of(side))
			check(Rect2(size * 0.08, size * Vector2(0.84, 0.62)).has_point(at), "titan %d stays in the picture (%s, %s)" % [side, way, at])
		check(quick.choosing() and fight.buttons.visible, "with the buttons there")
		check(fight._heart_point().distance_to(heart) < 2.0, "the heart to calm would wait where the titan stands in the still view")
	# A card, and then the turn: the still view again.
	await press_button(JOY_BUTTON_X)
	await create_timer(1.2).timeout
	check(fight.camera.position.distance_to(home) < 0.03, "with the bag open the view is home, however the stick is pushed (%.3f)" % fight.camera.position.distance_to(home))
	await rested(fight)
	await press_button(JOY_BUTTON_B)
	await rested(fight)
	quick.stick = own
	await create_timer(1.2).timeout
	check(fight.camera.position.distance_to(home) < 0.03, "let go, it is home again")
