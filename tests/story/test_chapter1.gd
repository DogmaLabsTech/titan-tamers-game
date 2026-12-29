extends GameTest
## Chapter 1 played start to finish on a fresh save (StoryLife, data/story/chapter1.json), with a
## restart half way and another before the last talk: Grandpa Rowan's welcome and gift, the tips, a townsperson, the first catch,
## Juno's fight, then (after the restart, which must remember all of it) a meadow trainer who spots
## the tamer, Hazel's talk and the gym, the Sprout Badge and Rowan's closing talk.
## Talking is driven by keyboard, controller, touch and mouse; Back and cancel never leave a talk.
## A made-up save of its own, never the player's.

var router: GameRouter
var file: String
## Which way the next line is moved on: 0 keyboard, 1 controller, 2 touch, 3 mouse.
var _way: int = 0


func run() -> void:
	router = GameRouter.of(root)
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/chapter1-save.json" % checkout
	if phase() == 1:
		clear()
	GameSave.of(root).use_file(file)
	await router.go("story")
	await settle()
	check(story() != null, "Story Mode has its story side")
	if story() == null:
		StoryLife.in_scripts = false
		return
	story().box.speed_override = 4.0
	if phase() == 1:
		await first_half()
		next_phase()
	elif phase() == 2:
		await second_half()
		next_phase()
	else:
		await last_part()
		clear()
	StoryLife.in_scripts = false


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func story() -> StoryLife:
	return screen().get_node_or_null("StoryLife") as StoryLife


func life() -> BattleLife:
	return screen().get_node_or_null("BattleLife") as BattleLife


func fight() -> BattleScreen:
	return life().fight


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func until(done: Callable, what: String, most: int = 900) -> bool:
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


## Reads every line of the open talk (and any that follow straight after) to the end, checking on
## the way that the world stands still. Returns the lines' text.
func talk_through(what: String) -> String:
	var said: String = ""
	if not await until(func() -> bool: return story().box.is_open(), what + " to start"):
		return said
	while story().box.is_open():
		check(screen().tamer().held, "the tamer stands still while " + what)
		check(not life().wild.is_physics_processing(), "the wild titans stand still while " + what)
		check(not (screen().get_node("PauseMenu") as PauseMenu).can_open(), "the pause menu stays shut while " + what)
		said += "%s: %s\n" % [story().box.who_label.text, story().box.text_label.text]
		if story().box.typing():
			await next_line()  # Shows the whole line at once ...
			check(story().box.is_open() and not story().box.typing(), "a press shows the whole line")
		await next_line()  # ... the next press goes on.
		await steps(2)
		if not story().box.is_open():
			# Another talk may follow at once (a tip, the next event).
			await until(func() -> bool: return story().box.is_open() or life().fight != null or life().panel.visible or (not story().busy() and story()._queue.is_empty()), "the story to go on")
	return said


## Waits until nothing in the story is running.
func calm() -> void:
	await until(func() -> bool: return not story().busy() and story()._queue.is_empty() and not story().box.is_open(), "the story to be calm")


func stand(at: Vector3, yaw: float = 0.0) -> void:
	screen().tamer().place_at(at, yaw)
	story()._last_feet = at
	await steps(3)


func first_half() -> void:
	check(not FileAccess.file_exists(file), "nothing written before the player does anything")
	await welcome()
	await a_townsperson()
	await into_the_meadow()
	await first_catch_and_juno()
	check(saved().get("flags", []).has("beat_juno"), "half way: beating Juno is saved")


func welcome() -> void:
	if not await until(func() -> bool: return story().box.is_open(), "Rowan's welcome"):
		return
	check(story().box.who_label.text == "Grandpa Rowan", "Grandpa Rowan greets a new player")
	check(screen().get_node("World").find_child("Comer_rowan", true, false) != null, "he walked up")
	await press_key(KEY_ESCAPE)
	await settle()
	check(current_scene is StoryScreen and story().box.is_open(), "Escape does not drop out of the talk")
	await press_button(JOY_BUTTON_B)
	await settle()
	check(current_scene is StoryScreen, "nor does B")
	var balls: int = life().party.balls
	var said: String = await talk_through("Rowan welcomes")
	check(said.contains("Tip:"), "a tip follows (%s)" % said)
	check(said.contains("Move with the stick"), "the moving tip shows first")
	await calm()
	check(life().party.balls == balls + 5 and life().party.item_count(GameItems.POTION) == 2, "Rowan gives 5 balls and 2 potions")
	var data: Dictionary = saved()
	check(data.get("flags", []).has("met_rowan") and data.get("flags", []).has("tip_move"), "meeting him and the tip are saved")
	check(title().contains("catch"), "the goal line says to catch a titan (%s)" % title())
	check(not screen().tamer().held and (screen().get_node("PauseMenu") as PauseMenu).can_open(), "the tamer walks again, the pause menu may open")
	await until(func() -> bool: return screen().get_node("World").find_child("Comer_rowan", true, false) == null, "Rowan to go home")


func a_townsperson() -> void:
	var bramble: StoryFigure = story().figures.get("bramble")
	check(bramble != null, "Bramble stands in the town")
	if bramble == null:
		return
	await stand(bramble.global_position + Vector3(1.2, 0.0, 0.0))
	check(story().near == "bramble" and story().talk_button.visible, "walking up shows Talk")
	await press_button(JOY_BUTTON_A)
	var said: String = await talk_through("Bramble talks")
	check(said.contains("Bramble: Hello!"), "Bramble says hello (%s)" % said)
	await calm()
	screen().tamer()._set_riding(true)
	await tap(story().talk_button)
	check(story().box.is_open(), "a tap on Talk talks too")
	await talk_through("Bramble talks again")
	await calm()
	check(screen().tamer().is_riding(), "talking from the bike keeps the tamer on it")
	screen().tamer()._set_riding(false)
	await stand(Vector3(0.0, 0.0, 5.0))
	check(not story().talk_button.visible, "away from people, no Talk")


func into_the_meadow() -> void:
	await stand(Vector3(0.0, 0.0, -17.0))
	await stand(Vector3(0.0, 0.0, -19.5))
	var said: String = await talk_through("the catching tip")
	check(said.contains("Tamer Ball"), "the catching tip shows in the meadow (%s)" % said)
	await calm()


func first_catch_and_juno() -> void:
	var their: Array[Fighter] = [Fighter.make(GameTitans.of(root), "bubbo", 2)]
	life().start_fight(their, false, "A wild Bubbo!")
	await steps(2)
	if fight() == null:
		check(false, "a wild fight starts")
		return
	fight().time_scale = 6.0
	var battle: Battle = fight().battle
	battle.foe().take(battle.foe().hp() - 1)
	fight().refresh()
	battle.rng.seed = 1
	await tap(fight().ball_button)
	await until(func() -> bool: return fight().catch_game != null and fight().catch_game.running, "the catch game to start")
	fight().end_catch(1.0)
	await until(func() -> bool: return battle.phase == Battle.Phase.OVER, "the ball to settle")
	check(battle.outcome == "caught", "the first titan is caught (%s)" % battle.outcome)
	await end_fight()
	# Juno walks up: cancel in the middle of it does not leave Story Mode.
	# (The healing tip comes first, after any fight.)
	await until(func() -> bool:
		if story().box.is_open() and story().box.who_label.text == "Tip":
			story().box.advance()
			story().box.advance()
		return screen().get_node("World").find_child("Comer_juno", true, false) != null, "Juno to come")
	await press_key(KEY_ESCAPE)
	await press_button(JOY_BUTTON_B)
	await settle()
	check(current_scene is StoryScreen, "cancel while Juno walks up stays in Story Mode")
	var said: String = await talk_through("Juno comes")
	check(said.contains("Juno: Hey! There you are!"), "Juno walks up after the first catch (%s)" % said)
	check(life().party.has_flag("first_catch"), "the first catch is marked")
	await until(func() -> bool: return fight() != null, "Juno's fight")
	if fight() == null:
		return
	check(fight().battle.is_trainer() and not fight().ball_button.visible, "Juno's titans cannot be caught")
	var coins: int = life().party.coins
	await win_fight()
	said = await talk_through("Juno lost")
	check(said.contains("Aw, you won!"), "Juno says well done (%s)" % said)
	await calm()
	check(life().party.has_flag("beat_juno") and life().party.coins == coins + 25, "beating Juno pays 25 coins")
	check(title().contains("Hazel"), "the goal line points to Hazel (%s)" % title())


## Wins the fight on screen: each foe is nearly worn out and the first move ends it. `at_end`
## (optional) is called at the end card, before it is pressed.
func win_fight(at_end: Callable = Callable()) -> void:
	fight().time_scale = 6.0
	await until(func() -> bool:
		var b: Battle = fight().battle
		if b.phase == Battle.Phase.CHOOSE and not fight().popup.visible and not fight()._ball_busy():
			b.foe().hurt = b.foe().max_hp() - 1
			fight()._on_move(0)
		return b.phase == Battle.Phase.OVER, "the fight to be won", 3000)
	if at_end.is_valid():
		await until(func() -> bool: return fight().popup.visible, "the end card")
		at_end.call()
	await end_fight()


func end_fight() -> void:
	if not await until(func() -> bool: return fight() != null and fight().popup.visible and fight().popup_buttons.has_node("GoOn") and not (fight().popup_buttons.get_node("GoOn") as Button).disabled, "the end card"):
		return
	await wait_frames(2)
	await click(fight().popup_buttons.get_node("GoOn") as Button)
	await steps(4)
	check(fight() == null, "the fight closes")


func second_half() -> void:
	check(life().party.has_flag("beat_juno") and life().party.has_flag("met_rowan"), "after the restart the story remembers")
	check(title().contains("Hazel"), "the goal line still points to Hazel (%s)" % title())
	await steps(40)
	check(not story().box.is_open(), "no welcome again after a restart")
	await a_trainer_spots()
	await the_gym()


## After another restart with the badge won but not yet shown to Rowan: no welcome back (that is
## only for saves from before the story), the goal still says to show him.
func last_part() -> void:
	await steps(40)
	check(not story().box.is_open(), "no welcome back for a player who won the badge in the story")
	check(title().contains("Rowan"), "the goal line still says to show Rowan (%s)" % title())
	await rowans_closing()


func a_trainer_spots() -> void:
	var puddle: StoryFigure = story().figures.get("puddle")
	check(puddle != null, "Puddle stands in the meadow")
	if puddle == null:
		return
	var home: Vector3 = puddle.global_position
	await stand(Vector3(0.0, WildLayout.height(0.0, -22.0), -22.0))
	await steps(3)
	await stand(Vector3(0.0, WildLayout.height(0.0, -25.5), -25.5))
	await until(func() -> bool: return puddle.mark.visible or story().box.is_open(), "Puddle to spot the tamer")
	check(screen().tamer().held, "the tamer waits while Puddle walks up")
	var said: String = await talk_through("Puddle talks")
	check(said.contains("Puddle: Stop right there!"), "Puddle challenges (%s)" % said)
	check(Vector2(puddle.global_position.x - home.x, puddle.global_position.z - home.z).length() > 0.5, "Puddle walked up")
	await until(func() -> bool: return fight() != null, "Puddle's fight")
	if fight() == null:
		return
	var coins: int = life().party.coins
	await win_fight(func() -> void:
		var data: Dictionary = saved()
		check(data.get("flags", []).has("beat_puddle") and int(data.get("coins", 0)) == coins + 30,
				"the win over Puddle is saved with the prize, before the end card"))
	said = await talk_through("Puddle lost")
	check(said.contains("Oh no, my Bubbo!"), "Puddle's after line (%s)" % said)
	await calm()
	check(life().party.has_flag("beat_puddle") and life().party.coins == coins + 30, "Puddle pays 30 coins")
	check(puddle.global_position.distance_to(home) < 0.05, "Puddle went back to the spot")
	await stand(puddle.global_position + Vector3(-1.2, 0.0, 0.0))
	check(story().near == "puddle", "Puddle can be talked to now")
	await press_key(KEY_SPACE)
	said = await talk_through("Puddle chats")
	check(said.contains("pond") and fight() == null and life().panel.visible, "Puddle chats, then offers a rematch (%s)" % said)
	await click(life().panel_buttons.get_node("NotNow") as Button)
	await calm()


## Hazel, with her gym's members beaten before (their fights: tests/story/test_gym_battles_first.gd).
func the_gym() -> void:
	for member: Dictionary in GameGyms.members_of(GameGyms.FIRST):
		life().party.set_flag(GameGyms.beaten_flag(member["id"]))
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	(screen().get_node("Doors") as BuildingDoors).start_inside("gym", rooms.counter_spot("gym"), 0.0)
	await steps(6)
	await calm()
	check(life().prompt.visible, "Hazel's counter offers a fight")
	await press_key(KEY_ENTER)
	var said: String = await talk_through("Hazel talks")
	check(said.contains("Hazel: I'm Hazel"), "Hazel has her own lines before the fight (%s)" % said)
	await until(func() -> bool: return life().panel.visible, "the gym's question")
	await click(life().panel_buttons.get_node("NotNow") as Button)
	await steps(3)
	await press_key(KEY_ENTER)
	await steps(3)
	check(life().panel.visible and not story().box.is_open(), "asking again the same visit goes straight to the question")
	await click(life().panel_buttons.get_node("Fight") as Button)
	await steps(2)
	check(fight() != null and fight().battle.gym and not fight().battle.is_trainer(), "the gym fight starts")
	if fight() == null:
		return
	await win_fight()
	# The badge screen (BadgeCard) comes first; Hazel talks once it is closed.
	await until(func() -> bool: return life().badge_card != null, "the badge screen")
	check(not story().box.is_open(), "Hazel waits behind the badge screen")
	if life().badge_card != null:
		await steps(int(BadgeCard.SETTLE * 60) + 10)
		await press_key(KEY_ENTER)
	said = await talk_through("Hazel gives the badge")
	check(said.contains("Sprout Badge"), "Hazel hands over the Sprout Badge (%s)" % said)
	await calm()
	check(life().party.badges.has("first"), "the badge is the player's")
	check(title().contains("Rowan"), "the goal line says to show Rowan (%s)" % title())


func rowans_closing() -> void:
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	(screen().get_node("Doors") as BuildingDoors).start_inside("home", rooms.counter_spot("home"), 0.0)
	await steps(6)
	await calm()
	check(story().figures.has("rowan") and story().near == "rowan", "Rowan stands at home, ready to talk")
	await click(story().talk_button)
	var said: String = await talk_through("Rowan's closing talk")
	check(said.contains("Sprout Badge") and said.contains("Shellport"), "his closing talk points to Shellport (%s)" % said)
	await calm()
	check(life().party.has_flag("ch1_done") and saved().get("flags", []).has("ch1_done"), "chapter 1 is done and saved")
	check(title().contains("Shellport"), "the goal line points on to Shellport (%s)" % title())
