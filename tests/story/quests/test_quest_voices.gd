extends QuestPlay
## The voices of the secret quests: every line of theirs has a recording, by whoever says it; a passer-by says the line on the
## screen aloud and their mouth goes with it; "..." stays a silence.

const LONGEST: float = 9.0


func run() -> void:
	quest = "voices"
	every_line()
	await aloud()
	finish()


func every_line() -> void:
	var talks: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/story/voice/talks.json"))["lines"]
	var spoken: int = 0
	for whole: String in StoryLines.of_quests():
		var who: String = whole.get_slice(": ", 0)
		var said: String = whole.trim_prefix(who + ": ")
		var key: String = StoryVoice.key_of(who, said)
		if key.is_empty() or not ResourceLoader.exists(StoryVoice.path_of(key)):
			check(false, "no recording of %s" % whole)
			continue
		check(str(talks[key]["who"]) == who and str(talks[key]["say"]) == said, "%s says it, and nobody else (%s)" % [who, key])
		var seconds: float = (load(StoryVoice.path_of(key)) as AudioStream).get_length()
		check(seconds > 0.25 and seconds < LONGEST, "%s: a line's length (%.1f s)" % [whole, seconds])
		spoken += 1
	check(spoken >= 340, "all of them (%d)" % spoken)
	check(not StoryLines.of_quests().any(func(one: String) -> bool: return one.begins_with(": ")), "the narrator is only read")
	check(StoryVoice.key_of("Poppy", "...").is_empty() and not StoryLines.has_words("..."), "a silence is a silence")


func aloud() -> void:
	var voices: GameVoices = GameAudio.of(root).voices
	await begin(tamer_in("hearthfield", [-8.0, 2.0], 1))
	var poppy: StoryFigure = story().figures["poppy"]
	await stand(poppy.global_position + Vector3(0.0, 0.0, 1.3))
	await press_button(JOY_BUTTON_A)
	await until(func() -> bool: return story().box.is_open(), "Poppy talks")
	var heard: int = 0
	var widest: float = 0.0
	while story().box.is_open():
		var line: Dictionary = story().box.queue[0]
		if str(line["who"]) == "Poppy" and StoryLines.has_words(str(line["text"])):
			check(voices.current == story().box.voice() and str(StoryVoice.line(voices.current).get("who", "")) == "Poppy", "Poppy says \"%s\"" % line["text"])
			heard += 1
			for i: int in 40:
				widest = maxf(widest, poppy.life._open)
				await physics_frame
		else:
			check(voices.current.is_empty(), "nobody says \"%s\"" % line["text"])
		await next_line()
	check(heard >= 3 and widest > 0.4, "her mouth goes with it (%d lines, %.2f)" % [heard, widest])
	check(not voices.is_talking(), "and she is silent after the talk")
