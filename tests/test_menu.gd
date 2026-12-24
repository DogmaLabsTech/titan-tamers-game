extends GameTest
## The menu opens with the five modes, named exactly, as a row of cards; every mode opens its screen
## and Back returns, by tap, by click, by keyboard and by controller; Escape and Backspace go back
## (in Story Mode Escape opens the pause menu, so Backspace leaves it);
## the layout fits 4:3 (iPad) and 16:9 (ROG, PC): all five cards on screen, the front one big and in
## full colour, the others smaller and greyed but readable, nothing over the logo.

const NAMES: PackedStringArray = ["Story Mode", "Titan-dex", "Rip a Pack", "Multiplayer", "Upload a Titan"]
const SECTIONS: PackedStringArray = ["story", "dex", "pack", "multiplayer", "upload"]
const MIN_CARD_HEIGHT: float = 160.0
const MIN_BACK_HEIGHT: float = 120.0
## A grey card's name stays at least this big on screen (pixels of the layout).
const MIN_NAME_SIZE: float = 18.0
const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	await router.go(GameRouter.MENU)
	await settle()
	menu().skip_intro()
	check_names()
	await highlight_only_for_buttons()
	for size: Vector2i in SIZES:
		await check_layout(size)
	await pressing_a_card_shows_no_ring()
	await a_real_tap_acts_and_leaves_no_ring()
	await round_trips_by_pointer()
	await round_trips_by_keyboard()
	await round_trips_by_controller()
	await back_by_keyboard()
	await quick_switches()


## Opening a screen and leaving it before its first frame must not log errors (the highlight
## must not go to a card that is already gone). check.sh fails on any error line.
func quick_switches() -> void:
	await router.go("story")
	await router.back()
	await router.go("dex")
	await settle()
	check(router.current == "dex", "quick switches end on the last screen asked for")
	await router.back()
	await settle()


func menu() -> MainMenu:
	return current_scene as MainMenu


func check_names() -> void:
	check(menu() != null, "the game's first screen is the menu")
	if menu() == null:
		return
	var cards: Array[Button] = menu().tiles()
	check(cards.size() == 5, "five cards (got %d)" % cards.size())
	for i: int in mini(cards.size(), 5):
		var label: Label = cards[i].find_child("Name", true, false) as Label
		check(label != null and label.text == NAMES[i], "card %d is named %s" % [i, NAMES[i]])
		check(str(cards[i].get_meta("section")) == SECTIONS[i], "card %d opens %s" % [i, SECTIONS[i]])
		var picture: TextureRect = cards[i].find_child("Picture", true, false) as TextureRect
		check(picture != null and picture.texture != null and picture.texture.resource_path.begins_with("res://assets/menu/mode-"),
				"card %d shows its own mode picture" % i)
	check(menu().front_card() == cards[0], "Story Mode is in front when the game starts")


## With touch or a mouse there is no highlight ring; the first controller press shows it on the
## front card (the mode you came from) without moving the row, and it stays while the controller is
## in use.
func highlight_only_for_buttons() -> void:
	await tap(menu().find_child("Title", true, false) as Control)
	await router.go("dex")
	await router.back()
	await settle()
	check(root.gui_get_focus_owner() == null, "after a tap, the menu shows no highlight")
	check(menu().front_card() == menu().tiles()[1], "back from the Titan-dex, it is in front")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await wait_frames(2)
	check(root.gui_get_focus_owner() == menu().tiles()[1], "the first controller press highlights the front card, without moving (got %s)" % root.gui_get_focus_owner())
	check(menu().front_card() == menu().tiles()[1], "that first press does not turn the row")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await settle_row()
	check(root.gui_get_focus_owner() == menu().tiles()[2], "the next press turns the row and the highlight comes with the new front card (got %s)" % root.gui_get_focus_owner())
	menu().choose(0)
	await settle_row()


## Waits until the row has stopped sliding.
func settle_row() -> void:
	var until: int = Time.get_ticks_msec() + 2000
	while menu().is_sliding() and Time.get_ticks_msec() < until:
		await process_frame
	await wait_frames(2)


## The on-screen rectangle of a control, scale included.
func screen_rect(control: Control) -> Rect2:
	var xform: Transform2D = control.get_global_transform()
	return Rect2(xform.origin, control.size * xform.get_scale())


## At this window size: all five cards are on screen, the front one big and in colour, the others
## smaller and greyed with names still readable; no card touches the logo.
func check_layout(size: Vector2i) -> void:
	root.size = size
	await wait_frames(4)
	await create_timer(0.3).timeout
	var visible: Rect2 = root.get_visible_rect()
	var title: Label = menu().find_child("Title", true, false) as Label
	check(visible.encloses(title.get_global_rect()), "%s: the title is fully on screen" % size)
	var front: Button = menu().front_card()
	for card: Button in menu().tiles():
		var r: Rect2 = screen_rect(card)
		check(visible.encloses(r), "%s: %s is fully on screen (%s)" % [size, card.name, r])
		check(not title.get_global_rect().intersects(r), "%s: %s is clear of the title" % [size, card.name])
		var label: Label = card.find_child("Name", true, false) as Label
		var font_size: int = label.get_theme_font_size("font_size")
		var text_width: float = label.get_theme_font("font").get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
		check(text_width <= label.size.x, "%s: the name on %s fits on its card" % [size, card.name])
		var shown_size: float = font_size * card.get_global_transform().get_scale().y
		if card == front:
			check(r.size.y >= MIN_CARD_HEIGHT, "%s: the front card is at least %d px tall (got %d)" % [size, MIN_CARD_HEIGHT, r.size.y])
			check(is_zero_approx(menu().card_grey(card)), "%s: the front card is in full colour" % size)
		else:
			check(menu().card_grey(card) >= 0.99, "%s: %s beside it is greyed (got %.2f)" % [size, card.name, menu().card_grey(card)])
			check(r.size.y < screen_rect(front).size.y * 0.8, "%s: %s is smaller than the front card" % [size, card.name])
			check(shown_size >= MIN_NAME_SIZE, "%s: the name on %s is still readable (%.0f px)" % [size, card.name, shown_size])
			check((card.get_node("Face") as Control).modulate.a > 0.99, "%s: %s is shown, not faded" % [size, card.name])
	# The cards beside the front one do not cover each other.
	var by_x: Array[Button] = menu().tiles()
	by_x.sort_custom(func(a: Button, b: Button) -> bool: return screen_rect(a).position.x < screen_rect(b).position.x)
	for i: int in by_x.size() - 1:
		check(screen_rect(by_x[i]).end.x <= screen_rect(by_x[i + 1]).position.x + 0.5, "%s: %s and %s do not overlap" % [size, by_x[i].name, by_x[i + 1].name])


## Pressing a card with a finger or the mouse leaves no ring on it once let go (Godot focuses a
## pressed button). The press slides up off the card before letting go, so it does not open it.
func pressing_a_card_shows_no_ring() -> void:
	for how: String in ["finger", "mouse"]:
		var card: Button = menu().front_card()
		var at: Vector2 = centre_of(card)
		var away: Vector2 = centre_of(menu().find_child("Title", true, false) as Control)
		if how == "finger":
			var down := InputEventScreenTouch.new()
			down.position = at
			down.pressed = true
			await send(down)
			var slide := InputEventScreenDrag.new()
			slide.position = Vector2(at.x, away.y)
			slide.relative = Vector2(0.0, away.y - at.y)
			await send(slide)
			var up := InputEventScreenTouch.new()
			up.position = Vector2(at.x, away.y)
			await send(up)
		else:
			var press := InputEventMouseButton.new()
			press.button_index = MOUSE_BUTTON_LEFT
			press.position = at
			press.pressed = true
			await send(press)
			var slide := InputEventMouseMotion.new()
			slide.position = Vector2(at.x, away.y)
			slide.relative = Vector2(0.0, away.y - at.y)
			slide.button_mask = MOUSE_BUTTON_MASK_LEFT
			await send(slide)
			var release := InputEventMouseButton.new()
			release.button_index = MOUSE_BUTTON_LEFT
			release.position = Vector2(at.x, away.y)
			await send(release)
		await settle()
		check(root.gui_get_focus_owner() == null, "after a %s press on a card there is no ring (got %s)" % [how, root.gui_get_focus_owner()])
		check(router.current == GameRouter.MENU, "a press that slides off the card does not open it (%s)" % how)


## A full tap (press and let go in place) on a button that keeps the screen open: the button acts,
## and no ring is left on it. (A card tap opens its section, so a plain button stands in for a
## button that stays, such as a popup's.)
func a_real_tap_acts_and_leaves_no_ring() -> void:
	var layout: Control = menu().find_child("Layout", true, false) as Control
	var button := Button.new()
	button.text = "zorblax"
	button.position = Vector2(500.0, 200.0)
	button.size = Vector2(300.0, 140.0)
	layout.add_child(button)
	await wait_frames(2)
	var taps: Array[int] = [0]
	button.pressed.connect(func() -> void: taps[0] += 1)
	for how: String in ["tap", "click"]:
		await poke(button, how)
		await wait_frames(2)
		check(taps[0] >= 1, "a real %s presses the button" % how)
		check(root.gui_get_focus_owner() == null, "after a real %s there is no ring (got %s)" % [how, root.gui_get_focus_owner()])
		taps[0] = 0
	button.queue_free()
	await wait_frames(2)


## Every mode by touch and by mouse: a tap or click on its grey card brings it to the front (and
## opens nothing), a second one opens it; Back returns with it still in front.
func round_trips_by_pointer() -> void:
	for how: String in ["tap", "click"]:
		for i: int in SECTIONS.size():
			var card: Button = menu().tiles()[i]
			if menu().front_card() != card:
				await poke(card, how)
				await settle()
				check(router.current == GameRouter.MENU, "a %s on the grey %s card opens nothing" % [how, SECTIONS[i]])
				check(menu().front_card() == card, "a %s on the grey %s card brings it to the front" % [how, SECTIONS[i]])
				await settle_row()
			await poke(menu().front_card(), how)
			await settle()
			check_section_open(SECTIONS[i], how)
			var back_button: Button = current_scene.find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Button
			if SECTIONS[i] == "story":
				# No Back there: Pause (a finger) or Escape, then Quit to menu.
				var pause: PauseMenu = current_scene.get_node("PauseMenu") as PauseMenu
				check(back_button == null and pause.button.size.y >= MIN_BACK_HEIGHT, "Story Mode has a big Pause button and no Back")
				check(pause.button.visible == (how == "tap"), "the Pause button shows for a finger only (%s)" % how)
				if how == "tap":
					await tap(pause.button)
				else:
					await press_key(KEY_ESCAPE)
				await create_timer(0.8).timeout  # The cards spring into place first.
				back_button = pause.main_button("MainMenu")
			else:
				check(back_button != null and back_button.size.y >= MIN_BACK_HEIGHT, "%s has a big Back button" % SECTIONS[i])
			if back_button != null:
				await poke(back_button, how)
			await settle()
			check(router.current == GameRouter.MENU and menu() != null, "Back from %s (%s) returns to the menu" % [SECTIONS[i], how])
			if menu() != null:
				check(menu().front_card() == menu().tiles()[i], "back from %s (%s), it is still in front" % [SECTIONS[i], how])
				check(is_equal_approx(menu().row_position(), float(i)), "back from %s, the row is already in place, not sliding" % SECTIONS[i])


func poke(control: Control, how: String) -> void:
	if how == "tap":
		await tap(control)
	else:
		await click(control)


## Story Mode is left by its pause menu: open it (Escape or Start), three times down
## to Quit to menu, and pick it.
func quit_story(open_it: Callable, down: Callable, pick: Callable) -> void:
	await open_it.call()
	await wait_frames(4)
	for i: int in 3:
		await down.call()
	await pick.call()


## Every mode by keyboard: arrows turn the row, Enter opens, Escape (in Story Mode: its pause menu's Quit
## to menu) returns to the same card.
func round_trips_by_keyboard() -> void:
	for i: int in SECTIONS.size():
		await turn_to(i, "keyboard")
		check(root.gui_get_focus_owner() == menu().tiles()[i], "the arrow keys bring %s to the front, highlighted" % SECTIONS[i])
		await press_key(KEY_ENTER)
		await settle()
		check_section_open(SECTIONS[i], "Enter")
		if SECTIONS[i] == "story":
			await quit_story(press_key.bind(KEY_ESCAPE), press_key.bind(KEY_DOWN), press_key.bind(KEY_ENTER))
		else:
			await press_key(KEY_ESCAPE)
		await settle()
		check(router.current == GameRouter.MENU and menu() != null, "the keyboard's way back from %s returns to the menu" % SECTIONS[i])
		check(root.gui_get_focus_owner() == menu().tiles()[i], "back on the menu, the highlight is on %s again" % SECTIONS[i])


func round_trips_by_controller() -> void:
	for i: int in SECTIONS.size():
		await turn_to(i, "controller")
		var focused: Control = root.gui_get_focus_owner()
		check(focused == menu().tiles()[i], "the d-pad brings %s to the front, highlighted" % SECTIONS[i])
		await press_button(JOY_BUTTON_A)
		await settle()
		check_section_open(SECTIONS[i], "controller A")
		if SECTIONS[i] == "story":
			await quit_story(press_button.bind(JOY_BUTTON_START), press_button.bind(JOY_BUTTON_DPAD_DOWN), press_button.bind(JOY_BUTTON_A))
		else:
			await press_button(JOY_BUTTON_B)
		await settle()
		check(router.current == GameRouter.MENU and menu() != null, "the controller's way back from %s returns to the menu" % SECTIONS[i])
		var back_on: Control = root.gui_get_focus_owner()
		check(back_on == menu().tiles()[i], "back on the menu, the highlight is on %s again" % SECTIONS[i])


## Turns the row to card `index` with the right arrow or d-pad right (after touch or mouse the
## first press only shows the highlight).
func turn_to(index: int, how: String) -> void:
	await nudge(how, "up")  # shows the highlight, moves nothing
	var guard: int = 0
	while menu().front_card() != menu().tiles()[index] and guard < 6:
		await nudge(how, "right")
		guard += 1
	await settle_row()


func nudge(how: String, way: String) -> void:
	if how == "keyboard":
		await press_key(KEY_UP if way == "up" else KEY_RIGHT)
	else:
		await press_button(JOY_BUTTON_DPAD_UP if way == "up" else JOY_BUTTON_DPAD_RIGHT)


func back_by_keyboard() -> void:
	for key: Key in [KEY_ESCAPE, KEY_BACKSPACE]:
		await router.go("dex")
		await settle()
		check_section_open("dex", "router")
		await press_key(key)
		await settle()
		check(router.current == GameRouter.MENU, "%s goes back to the menu" % OS.get_keycode_string(key))


func check_section_open(section: String, how: String) -> void:
	var scene: Node = current_scene
	check(router.current == section, "%s opens %s (router says %s)" % [how, section, router.current])
	check(scene != null and scene.scene_file_path == GameRouter.SCREENS[section], "%s shows the %s screen" % [how, section])
	if scene == null:
		return
	var title: Label = scene.find_child("Title", true, false) as Label
	check(title != null and title.text == GameRouter.TITLES[section], "the %s screen shows its name" % section)
