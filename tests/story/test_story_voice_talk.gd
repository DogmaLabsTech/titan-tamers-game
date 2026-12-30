extends ChapterKit
## Voices in Story Mode itself: a townsperson says the line on the screen and their mouth goes with it, a line with the hero's
## name in it is said too, the healer answers, the gym's leader speaks behind the counter, asks the gym's question aloud and calls out in the
## ring, and whoever leaves in the middle of a talk leaves in silence. A made-up save of its own.

var voices: GameVoices


func run() -> void:
	voices = GameAudio.of(root).voices
	if not await open_story("voice-talk", 2, team(3, 30)):
		finish()
		return
	await calm()
	await a_townsperson()
	await a_line_with_the_heros_name()
	await the_healer()
	await the_gym_leader()
	await leaving_is_silent()
	finish()


## Waits until `done`, at most three seconds of the game.
func soon(done: Callable) -> bool:
	for i: int in 180:
		if done.call():
			return true
		await physics_frame
	return false


func a_townsperson() -> void:
	var figure: StoryFigure = story().figures["bramble"]
	await stand(figure.global_position + Vector3(1.2, 0.0, 0.0))
	await press_button(JOY_BUTTON_A)
	check(await soon(func() -> bool: return story().box.is_open()), "Bramble talks")
	check(not voices.current.is_empty() and voices.current == story().box.voice(), "and says it aloud (%s)" % voices.current)
	check(await soon(func() -> bool: return figure.life._open > 0.4), "the mouth opens with the voice")
	voices.hush()
	check(await soon(func() -> bool: return figure.life._open == 0.0), "and is shut when it is silent")
	await talk_through("Bramble's lines")
	check(not figure.life.mouth_from.is_valid() and not voices.is_talking(), "nobody speaks after the talk")
	await calm()


func a_line_with_the_heros_name() -> void:
	HeroName.keep(party(), "Mio")
	story().tell(story().book.lines(["Wait for me! {hero}, you are a titan tamer now!"], "rowan"))
	await steps(2)
	check(story().box.text_label.text.contains("Mio, you are"), "the name stands on the screen (%s)" % story().box.text_label.text)
	check(voices.current == story().box.voice() and not voices.current.is_empty(), "and the line is said, without it")
	await talk_through("the name")
	await calm()


func the_healer() -> void:
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	(screen().get_node("Doors") as BuildingDoors).start_inside("medical", rooms.counter_spot("medical"), 0.0)
	await steps(6)
	await rest_of_talk("the medical center's tip")
	await calm()
	await press_key(KEY_ENTER)
	check(await soon(func() -> bool: return life().panel.visible), "the healer answers")
	check(voices.current == StoryVoice.key_of(BattleLife.HEALER, life().panel_text.text) and not voices.current.is_empty(), "aloud (%s)" % life().panel_text.text)
	var mouth: PersonLife = PersonLife.give(rooms.keeper_of("Medical"))
	check(await soon(func() -> bool: return mouth._open > 0.4), "and their mouth goes with it")
	await click(life().panel_buttons.get_node("Done") as Button)
	check(not voices.is_talking(), "and is silent when the panel is closed")
	await out_of_room()
	await calm()


func the_gym_leader() -> void:
	members_beaten()
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	(screen().get_node("Doors") as BuildingDoors).start_inside("gym", rooms.counter_spot("gym"), 0.0)
	await steps(6)
	await calm()
	await press_key(KEY_ENTER)
	check(await soon(func() -> bool: return story().box.is_open()), "Hazel talks")
	check(story().box.voice().begins_with("hazel/") and voices.current == story().box.voice(), "aloud (%s)" % voices.current)
	var mouth: PersonLife = story().gym.leader_life()
	check(mouth != null and await soon(func() -> bool: return mouth._open > 0.4), "and her mouth goes with it")
	await talk_through("Hazel's lines")
	check(await soon(func() -> bool: return life().panel.visible), "the gym's question")
	check(voices.current == StoryVoice.key_of("Hazel", BattleLife.gym_question("first", true)), "she asks it aloud (%s)" % voices.current)
	BattleScreen.shows_in_scripts = true
	await click(life().panel_buttons.get_node("Fight") as Button)
	check(await soon(func() -> bool: return voices.current == StoryVoice.key_of("Hazel", FightShows.LEADER_LINE % "Hazel")), "and calls out in the ring (%s)" % voices.current)
	BattleScreen.shows_in_scripts = false
	await until(func() -> bool: return fight().show_playing() == null, "the entrance to end")
	await win_fight()
	await rest_of_talk("what follows the fight")
	await calm()


func leaving_is_silent() -> void:
	voices.say(StoryVoice.key_of("Sol", "Win, and all five crests can shine together!"))
	await router.go("menu")
	check(not voices.is_talking(), "leaving Story Mode ends what somebody was saying")
