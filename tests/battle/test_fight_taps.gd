extends GameTest
## A press in a fight does one thing: a tap that only hurries the words, or skips a scene, plays no move, and
## the second half of a double tap (finger, mouse or the controller's A) does not answer the card the first one
## opened, nor press what it uncovered. Every finger counts, also while a thumb rests on the glass (it holds the
## iPad, or was on the walking stick when the wild titan came). A made-up save of its own.

const SHAPES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
const HOWS: Array[String] = ["mouse", "finger", "second finger"]
const THUMB_AT: Vector2 = Vector2(150.0, 850.0)

var file: String
var fight: BattleScreen


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/fight-taps.json" % checkout
	Engine.max_fps = 60
	await a_tap_on_the_words_plays_no_move()
	await the_second_half_of_a_double_tap_plays_no_move()
	await skipping_the_entrance_plays_no_move()
	await every_finger_dodges()
	for size: Vector2i in SHAPES:
		root.size = size
		await a_double_tap_on_run_only_asks(size)
		await a_double_tap_on_leave_only_asks_in_a_gym(size)
		await a_double_tap_on_a_potion_only_asks_who(size)
	root.size = BASE_SIZE
	await a_twice_on_a_potion_only_asks_who()
	await a_twice_on_back_plays_no_move()
	fight.queue_free()
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func open(ids: Array, gym: bool = false) -> void:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	GameSave.of(root).use_file(file)
	var p := Party.new()
	p.save = GameSave.of(root)
	p.titans = GameTitans.of(root)
	p.bag = {"potion": 2} as Dictionary[String, int]
	for id: String in ids:
		var f: Fighter = Fighter.make(p.titans, id, 8)
		f.hurt = 10
		p.fighters.append(f)
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(Battle.start(p, [Fighter.make(p.titans, "bubbo", 12)] as Array[Fighter], gym, 5), "Test fight")
	await until(func() -> bool: return fight.buttons.visible or fight.show_playing() != null, "the fight opens")
	await wait_frames(3)


func until(ready: Callable, what: String) -> void:
	for i: int in 2400:
		if ready.call():
			return
		await process_frame
	check(false, "in time: " + what)


## One press or lift at `at`, by mouse, by a finger, or by a second finger while a thumb rests on the glass.
func touch(how: String, at: Vector2, down: bool) -> void:
	if how == "mouse":
		var click_event := InputEventMouseButton.new()
		click_event.button_index = MOUSE_BUTTON_LEFT
		click_event.position = at
		click_event.pressed = down
		await send(click_event)
		return
	await finger(1 if how == "second finger" else 0, at, down)


func finger(index: int, at: Vector2, down: bool) -> void:
	var event := InputEventScreenTouch.new()
	event.index = index
	event.position = at
	event.pressed = down
	await send(event)


func touch_once(how: String, at: Vector2) -> void:
	await touch(how, at, true)
	await touch(how, at, false)


## Twice in one breath: the fight's clocks stand still between the two, so a slow machine does not turn a double
## tap into two.
func touch_twice(how: String, at: Vector2) -> void:
	await touch_once(how, at)
	fight.set_process(false)
	await touch_once(how, at)
	fight.set_process(true)


## The thumb goes down first when `how` asks for it (and is lifted by rest_no_thumb).
func rest_thumb(how: String) -> void:
	if how == "second finger":
		await finger(0, THUMB_AT, true)


func rest_no_thumb(how: String) -> void:
	if how == "second finger":
		await finger(0, THUMB_AT, false)


## The foe has hit and the last line stands in the box: a tap to go on, where a button comes, brings the buttons
## and presses none of them.
func a_tap_on_the_words_plays_no_move() -> void:
	for how: String in HOWS:
		await open(["cinderpup", "bubbo"])
		await rest_thumb(how)
		fight.time_scale = 4.0
		fight._on_move(1)
		await until(func() -> bool: return fight.battle.phase == Battle.Phase.CHOOSE and fight._reading() and fight._later.is_empty(), "the last line stands in the box")
		fight.set_process(false)  # it stands until the tap, however slow this machine is
		await touch_once(how, centre_of(fight.move_buttons[0]))
		fight.set_process(true)
		check(fight.buttons.visible, "a tap by %s on the words brings the buttons" % how)
		check(fight.battle.phase == Battle.Phase.CHOOSE, "one tap by %s on the words plays no move" % how)
		await rest_no_thumb(how)


## The buttons have just come under a tap: its second half presses none of them.
func the_second_half_of_a_double_tap_plays_no_move() -> void:
	for how: String in HOWS:
		await open(["cinderpup"])
		await rest_thumb(how)
		fight.set_process(false)
		fight._deaf = BattleScreen.DEAF
		await touch_once(how, centre_of(fight.move_buttons[0]))
		check(fight.battle.phase == Battle.Phase.CHOOSE, "a second tap at once by %s plays no move" % how)
		fight._deaf = 0.0
		await touch_once(how, centre_of(fight.move_buttons[0]))
		check(fight.battle.phase != Battle.Phase.CHOOSE, "a later one by %s does" % how)
		fight.set_process(true)
		await rest_no_thumb(how)


func skipping_the_entrance_plays_no_move() -> void:
	BattleScreen.shows_in_scripts = true
	for how: String in HOWS:
		await open(["cinderpup"])
		await until(func() -> bool: return fight.show_playing().takes_a_skip(), "the entrance can be skipped")
		await rest_thumb(how)
		if how == "second finger":
			# The thumb's own touch may have skipped it: a new one, with the thumb already there.
			await open(["cinderpup"])
			await until(func() -> bool: return fight.show_playing().takes_a_skip(), "the entrance can be skipped")
		var at: Vector2 = centre_of(fight.move_buttons[0])
		await touch_once(how, at)
		check(fight.show_playing() == null, "a tap by %s skips the entrance" % how)
		fight.set_process(false)
		await touch_once(how, at)
		check(fight.battle.phase == Battle.Phase.CHOOSE, "a double tap by %s that skips it plays no move" % how)
		fight.set_process(true)
		await rest_no_thumb(how)
	BattleScreen.shows_in_scripts = false


func every_finger_dodges() -> void:
	for how: String in HOWS:
		await open(["cinderpup"])
		await rest_thumb(how)
		fight.battle.phase = Battle.Phase.ENEMY
		fight.battle._foe_acts()
		for i: int in 40:
			if fight.battle.phase == Battle.Phase.DODGE:
				break
			fight.battle.phase = Battle.Phase.ENEMY
			fight.battle._foe_acts()
		fight._after_action()
		await until(func() -> bool: return fight.dodge_time >= BattleRules.DODGE_TIME - BattleRules.DODGE_EARLY + 0.02, "the ring is nearly closed")
		await touch_once(how, Vector2(700.0, 500.0))
		check(fight.dodge_pressed >= 0.0, "a tap by %s on the closing ring dodges" % how)
		await rest_no_thumb(how)


## The Run button's card asks; the second tap, where Leave may have come, leaves nothing. A later one does.
func a_double_tap_on_run_only_asks(size: Vector2i) -> void:
	for how: String in (HOWS if size == BASE_SIZE else ["finger"] as Array[String]):
		await open(["cinderpup"])
		await rest_thumb(how)
		await touch_twice(how, centre_of(fight.run_button))
		check(fight.popup.visible and fight.battle.outcome.is_empty(), "%s: a double tap by %s on Run only asks" % [size, how])
		if fight.popup.visible:
			fight.set_process(false)
			await touch_once(how, centre_of(fight.popup_buttons.get_node("Leave")))
			check(fight.battle.outcome.is_empty(), "%s: wherever on the card its second half is" % size)
			fight.set_process(true)
			await until(func() -> bool: return fight._deaf <= 0.0, "the card listens")
			await touch_once(how, centre_of(fight.popup_buttons.get_node("Leave")))
			check(fight.battle.outcome == "fled", "%s: a new tap by %s on Leave leaves" % [size, how])
		await rest_no_thumb(how)


func a_double_tap_on_leave_only_asks_in_a_gym(size: Vector2i) -> void:
	await open(["cinderpup"], true)
	await touch_twice("finger", centre_of(fight.run_button))
	check(fight.popup.visible and fight.battle.outcome.is_empty(), "%s: in a gym too" % size)


func a_double_tap_on_a_potion_only_asks_who(size: Vector2i) -> void:
	await open(["cinderpup", "bubbo", "driplet"])
	fight.open_bag()
	await until(func() -> bool: return fight._deaf <= 0.0, "the bag listens")
	await wait_frames(3)
	await touch_twice("finger", centre_of(fight.popup_buttons.get_node("Potion")))
	check(fight.battle.party.item_count("potion") == 2 and fight.battle.phase == Battle.Phase.CHOOSE, "%s: a double tap on the Potion uses none" % size)
	check(fight.popup.visible and fight.popup_buttons.has_node("Titan2"), "%s: it asks who it is for" % size)
	await until(func() -> bool: return fight._deaf <= 0.0, "the card listens")
	await touch_once("finger", centre_of(fight.popup_buttons.get_node("Titan2")))
	check(fight.battle.party.item_count("potion") == 1 and fight.battle.party.team()[2].hurt < 10, "%s: a new tap on the third titan heals that one" % size)


func a_twice_on_a_potion_only_asks_who() -> void:
	await open(["cinderpup", "bubbo"])
	await press_button(JOY_BUTTON_DPAD_UP)
	fight.open_bag()
	await until(func() -> bool: return fight._deaf <= 0.0 and root.gui_get_focus_owner() == fight.popup_buttons.get_node("Potion"), "the highlight is on the Potion")
	await press_button(JOY_BUTTON_A)
	fight.set_process(false)
	await press_button(JOY_BUTTON_A)
	fight.set_process(true)
	check(fight.battle.party.item_count("potion") == 2 and fight.popup_buttons.has_node("Titan0"), "A twice on the Potion uses none and asks who it is for")
	await until(func() -> bool: return fight._deaf <= 0.0, "the card listens")
	await press_button(JOY_BUTTON_A)
	check(fight.battle.party.item_count("potion") == 1, "a new A heals the highlighted one")


func a_twice_on_back_plays_no_move() -> void:
	await open(["cinderpup"])
	await press_button(JOY_BUTTON_DPAD_UP)
	fight.open_bag()
	await until(func() -> bool: return fight._deaf <= 0.0 and root.gui_get_focus_owner() != null, "the bag listens")
	(fight.popup_buttons.get_node("Back") as Button).grab_focus()
	await press_button(JOY_BUTTON_A)
	fight.set_process(false)
	await press_button(JOY_BUTTON_A)
	fight.set_process(true)
	check(not fight.popup.visible and fight.battle.phase == Battle.Phase.CHOOSE, "A twice on Back closes the bag and plays no move")
