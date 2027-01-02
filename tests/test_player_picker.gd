extends GameTest
## "Who is playing?" on the main menu (PlayerPicker): its button says whose game is open and stands clear of the rest in
## every shape of screen; controller, keyboard, mouse and finger reach it, pick a player and step back; the highlight
## never leaves it for the menu behind; it asks on its own once a game start when there are two saves or more; "New
## game" opens Story Mode with an empty save where the name and the film wait; and the next player gets nothing the
## last one left in the running game. Only made-up saves.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1486, 1024), Vector2i(1560, 1024), Vector2i(1920, 1080)]

var kit := PlayersKit.new("picker")
var router: GameRouter
var save: GameSave


func run() -> void:
	router = GameRouter.of(root)
	save = GameSave.of(root)
	await one_player_is_not_asked()
	await two_are_asked_once()
	await by_controller()
	await by_keyboard()
	await by_mouse_and_finger()
	await it_fits()
	await many_players()
	await what_was_not_saved_is_told()
	await a_new_game()
	kit.finish()


func menu() -> MainMenu:
	return current_scene as MainMenu


func picker() -> PlayerPicker:
	return menu().picker


func focused() -> Control:
	return root.gui_get_focus_owner()


func whose() -> String:
	return (picker().button.find_child("Whose", true, false) as Label).text


func saves(names: Array) -> void:
	kit.start()
	for i: int in names.size():
		kit.write(GamePlayers.file_of(i + 1).get_file(), PlayersKit.save_text(names[i], GameGyms.ORDER.slice(0, i % 6), 10 * (i + 1), ["bubbo", "driplet", "zaplet"][i % 3]))
	save.use_file(kit.first())


## The menu as when the game starts, its opening skipped with A.
func start_the_game() -> void:
	MainMenu.forget_session()
	router.came_from = ""
	if current_scene is MainMenu:
		reload_current_scene()
		await scene_changed
	else:
		await router.go(GameRouter.MENU)
	await settle()
	await wait_frames(4)
	check(menu().is_intro_playing(), "the opening plays")
	check(not picker().button.visible and not picker().is_asking(), "no players' button yet")
	await press_button(JOY_BUTTON_A)
	await wait_frames(4)


func one_player_is_not_asked() -> void:
	saves(["Zorb"])
	await start_the_game()
	check(not picker().is_asking() and picker().button.visible, "one player: nothing is asked, the button is there")
	check(whose() == "Zorb", "it says whose game is open (%s)" % whose())
	kit.write("save.json", '{"version": 1, "titans": []}')
	save.load_game()
	picker().say_whose()
	check(whose() == "Player 1", "a save without a name is Player 1 (%s)" % whose())


func two_are_asked_once() -> void:
	saves(["Zorb", "Quill"])
	GamePlayers.change_to(save, 2)
	await start_the_game()
	check(picker().is_asking(), "two saves: who is playing is asked as the game starts")
	check(picker().cards.size() == 3, "a card each, and one for a new game (%d)" % picker().cards.size())
	check(focused() == picker().cards[1], "the last player is under the highlight")
	await press_button(JOY_BUTTON_A)
	check(not picker().is_asking() and save.path == GamePlayers.file_of(2) and whose() == "Quill", "one press goes on as before")
	check(focused() == menu().front_card(), "with the menu's card under the highlight")
	await router.go("dex")
	await settle()
	await router.back()
	await settle()
	await wait_frames(10)
	check(not picker().is_asking(), "back from a section nothing is asked")


func by_controller() -> void:
	var card: Button = menu().front_card()
	await press_button(JOY_BUTTON_DPAD_UP)
	check(focused() == picker().button, "up goes to the players' button")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(focused() == card and menu().front_card() == card, "right comes back down without turning the cards")
	await press_button(JOY_BUTTON_DPAD_UP)
	await press_button(JOY_BUTTON_A)
	check(picker().is_asking() and focused() == picker().cards[1], "A asks, the open game first")
	var seen: Array[Control] = []
	for step: JoyButton in [JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_DOWN]:
		await press_button(step)
		check(focused() != null and picker().veil.is_ancestor_of(focused()), "the highlight stays in the question")
		seen.append(focused())
	check(seen[0] == picker().cards[2] and seen[4] == picker().back and seen[7] == picker().cards[0], "it goes along the cards and to Back")
	check(menu().front_card() == card, "and the menu's cards stay where they are")
	await press_button(JOY_BUTTON_B)
	check(not picker().is_asking() and save.path == GamePlayers.file_of(2) and focused() == picker().button, "B steps back, the same game open")
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_DPAD_LEFT)
	await press_button(JOY_BUTTON_A)
	check(save.path == kit.first() and int(save.get_field("coins")) == 10 and whose() == "Zorb", "the other card opens the other game")
	check(router.current == GameRouter.MENU and focused() == menu().front_card(), "back on the menu's card")


func by_keyboard() -> void:
	await press_key(KEY_UP)
	await press_key(KEY_ENTER)
	check(picker().is_asking(), "Enter asks")
	await press_key(KEY_TAB)
	check(picker().veil.is_ancestor_of(focused()), "Tab stays in the question")
	await press_key(KEY_ESCAPE)
	check(not picker().is_asking(), "Escape steps back")


func by_mouse_and_finger() -> void:
	await click(picker().button)
	check(picker().is_asking(), "a click asks")
	var before: float = menu().row_position()
	await tap(menu().front_card())
	check(router.current == GameRouter.MENU and menu().row_position() == before, "the menu's cards take no tap under it")
	if not picker().is_asking():
		await tap(picker().button)
	await tap(picker().back)
	check(not picker().is_asking(), "a tap on Back steps back")
	await tap(picker().button)
	check(focused() == null, "no ring for a finger")
	await tap(picker().cards[1])
	check(save.path == GamePlayers.file_of(2) and whose() == "Quill", "a tap picks a player")


func it_fits() -> void:
	for size: Vector2i in SIZES:
		root.size = size
		await settle()
		var seen: Rect2 = menu().get_global_rect()
		var at: Rect2 = picker().button.get_global_rect()
		check(seen.encloses(at) and at.size.y >= GameTheme.BUTTON_MIN_HEIGHT, "%s: the button is on the screen, big enough for a finger (%s)" % [size, at])
		var others: Array[Control] = [menu().get_node("UI/Layout/Title") as Control]
		others.append_array(menu().tiles())
		if menu().way_out != null:
			others.append(menu().way_out.button)
		for other: Control in others:
			check(not at.intersects(other.get_global_rect()), "%s: clear of %s" % [size, other.name])
		picker().ask()
		await wait_frames(30)
		for card: Button in picker().cards:
			check(seen.encloses(card.get_global_rect()), "%s: %s is on the screen" % [size, card.name])
			for words: Node in card.find_children("*", "Label", true, false):
				check(card.get_global_rect().encloses((words as Label).get_global_rect()), "%s: %s of %s stays on its card" % [size, words.name, card.name])
		picker().close()
	root.size = SIZES[0]
	await settle()


## More than fit on one screen: the list scrolls to the card under the highlight.
func many_players() -> void:
	saves(["Zorb", "Quill", "Moss", "Wilhelmina X", "", "Fern", "Ash", "Pip"])
	await press_button(JOY_BUTTON_DPAD_DOWN)
	menu().front_card().grab_focus()
	picker().say_whose()
	picker().ask()
	await wait_frames(30)
	check(picker().cards.size() == 9 and focused() == picker().cards[0], "all eight and the new game")
	for i: int in 8:
		await press_button(JOY_BUTTON_DPAD_DOWN if i % 3 == 2 else JOY_BUTTON_DPAD_RIGHT)
	for i: int in 3:
		await press_button(JOY_BUTTON_DPAD_DOWN)
	await wait_frames(20)
	check(focused() in picker().cards.slice(6), "down goes to the last row (%s)" % focused())
	var room: Rect2 = picker()._scroll.get_global_rect()
	check(room.encloses(focused().get_global_rect()), "which is in sight (%s in %s)" % [focused().get_global_rect(), room])
	picker().close()


func what_was_not_saved_is_told() -> void:
	saves(["Zorb", "Quill"])
	save.set_field("coins", 99)
	save.unsaved = true
	var store: Callable = SafeWrite.store
	SafeWrite.store = func(_path: String, _bytes: PackedByteArray) -> Error: return ERR_FILE_CANT_WRITE
	picker().ask()
	await wait_frames(5)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)
	check(picker().is_asking() and picker().note.visible and save.path == kit.first(), "a full disk: it says so and stays")
	SafeWrite.store = store
	await press_button(JOY_BUTTON_B)
	check(int(save.get_field("coins")) == 99, "nothing is lost")
	save.save_game()


func a_new_game() -> void:
	var first: String = kit.text("save.json")
	RoomLife.come_back_to = "Shop"
	PlaceTravel.come_back_area = "shellport"
	menu().choose(2)
	await settle()
	picker().ask()
	await wait_frames(5)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(focused().name == "NewGame", "the new game's card (%s)" % focused())
	StoryLife.in_scripts = true
	HeroNameScreen.in_scripts = true
	Opening.in_scripts = true
	await press_button(JOY_BUTTON_A)
	await settle()
	check(router.current == "story", "New game opens Story Mode")
	check(save.path == GamePlayers.file_of(3) and save.titans.is_empty(), "with a save of its own, empty")
	check(RoomLife.come_back_to.is_empty() and PlaceTravel.come_back_area.is_empty(), "nothing of the last player's walk")
	var life: StoryLife = current_scene.get_node_or_null("StoryLife") as StoryLife
	check(life != null and life.opening != null, "the opening waits")
	for i: int in 300:
		if life.name_screen != null:
			break
		await process_frame
	check(life.name_screen != null, "after the name")
	check(not GamePlayers.has_save(3), "nothing is written before the name")
	life.name_screen.field.text = "Moss"
	life.name_screen.done()
	for i: int in 300:
		if GamePlayers.has_save(3) and not life.opening.part.is_empty():
			break
		await process_frame
	check(GamePlayers.look_at(3).name == "Moss", "the name makes the new save")
	check(life.opening != null and life.opening.part in ["film", "dream"], "then the film plays (%s)" % life.opening.part)
	check(kit.text("save.json") == first and GamePlayers.look_at(2).name == "Quill", "the others are as they were")
	check(GamePlayers.start_file() == GamePlayers.file_of(3), "and the new one opens first next time")
	StoryLife.in_scripts = false
	HeroNameScreen.in_scripts = false
	Opening.in_scripts = false
	await router.go(GameRouter.MENU)
	await settle()
	check(whose() == "Moss", "the menu says whose game it is (%s)" % whose())
