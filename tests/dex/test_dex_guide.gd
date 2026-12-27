extends DexTest
## Glim, the Titan-dex's guide: it starts talking when a titan's page opens, says who it is once, goes through its sentences
## word by word with the voice and its mouth, starts anew on another tab or titan, stops at a press of its button and when
## the page closes, and never says what the player has not found out. Every spoken line has its sound file and its words.


func run() -> void:
	every_line_is_whole()
	await it_tells_about_a_titan()
	await it_says_who_it_is_once()
	await its_button_stops_and_starts_it()
	await its_words_stay_on_the_paper()
	await it_knows_what_the_player_knows()
	await every_titan_is_told()
	await music_goes_down_meanwhile()
	await the_hologram_is_built_and_turns()


## talks.json: every sentence has a sound file as long as it says, a start for each word, and a mouth for all of it.
func every_line_is_whole() -> void:
	var lines: Dictionary = DexTalk.book()["lines"]
	check(lines.size() >= 300, "there are spoken lines (got %d)" % lines.size())
	for key: String in lines:
		var line: Dictionary = lines[key]
		var sound: AudioStream = load(DexTalk.VOICE % key) as AudioStream
		check(sound != null and absf(sound.get_length() - float(line["seconds"])) < 0.12, "%s is spoken, as long as it says" % key)
		var starts: Array = line["words"]
		check(starts.size() == str(line["say"]).split(" ", false).size(), "%s: every word has its start" % key)
		for i: int in range(1, starts.size()):
			check(float(starts[i]) > float(starts[i - 1]) and float(starts[i]) < float(line["seconds"]), "%s: word %d comes after the one before" % [key, i])
		check(str(line["mouth"]).length() >= int(float(line["seconds"]) * DexTalk.mouths_a_second()), "%s: a mouth for all of it" % key)
	var titans_told: Dictionary = DexTalk.book()["titans"]
	for id: String in titans_told:
		check(GameTitans.of(root).get_titan(id) != null, "%s is a titan of the game" % id)
		for tab: String in DexTalk.TABS:
			check(not (titans_told[id].get(tab, []) as Array).is_empty(), "%s has lines for %s" % [id, tab])


func it_tells_about_a_titan() -> void:
	var dex: TitanDex = await open_dex(["cinderpup"])
	dex.open_titan("cinderpup")
	await wait_frames(2)
	var guide: DexGuide = dex.detail.guide()
	check(guide.is_talking() and guide.text().contains("This is Cinderpup"), "Glim tells about cinderpup at once (%s)" % guide.text())
	var words: Array[int] = []
	var mouths: Dictionary[int, bool] = {}
	var stop: int = Time.get_ticks_msec() + 6000
	while words.size() < 8 and Time.get_ticks_msec() < stop:
		await process_frame
		mouths[guide.glim.mouth] = true
		if guide.word() >= 0 and not words.has(guide.word()):
			words.append(guide.word())
	check(words.size() >= 8 and words == range(words[0], words[0] + words.size()), "the words light up one after another (%s)" % [words])
	check(mouths.size() >= 3, "its mouth moves (%s)" % [mouths.keys()])
	check(guide.player.stream != null and guide.words.text.contains("[bgcolor"), "with its voice, and the word is marked")
	await tap(dex.detail.tab_button("power"))
	check(guide.is_talking() and guide.text().begins_with("Cinderpup is a fire titan."), "on another tab it tells that (%s)" % guide.text())
	dex.detail.close()
	check(not guide.is_talking() and not guide.player.playing, "it stops when the page closes")


## Once each time the game is played, whichever page it is on.
func it_says_who_it_is_once() -> void:
	DexDetail._met = false
	var dex: TitanDex = await open_dex(["cinderpup"])
	dex.open_titan("cinderpup")
	await wait_frames(1)
	check(dex.detail.guide().text().contains("I'm Glim"), "the first time it says who it is")
	dex.detail.close()
	dex.open_titan("cinderpup")
	await wait_frames(1)
	check(not dex.detail.guide().text().contains("I'm Glim"), "and then no more")
	dex.detail.close()
	dex = await open_dex(["cinderpup"])
	dex.open_titan("cinderpup")
	await wait_frames(1)
	check(not dex.detail.guide().text().contains("I'm Glim"), "nor when the Titan-dex is opened again")
	dex.detail.close()


func its_button_stops_and_starts_it() -> void:
	var dex: TitanDex = await open_dex(["cinderpup"])
	dex.open_titan("cinderpup")
	await wait_frames(2)
	var guide: DexGuide = dex.detail.guide()
	check(guide.button.text == DexGuide.STOP, "while it talks its button says Stop")
	await tap(guide.button)
	check(not guide.is_talking() and guide.button.text == DexGuide.AGAIN and not guide.player.playing, "a tap stops it")
	check(not guide.text().is_empty() and not guide.words.text.is_empty(), "the words stay to read")
	await tap(guide.button)
	check(guide.is_talking(), "another tap says it again")
	dex.detail.close()


## Which titans they have and which roads are open decide what it says.
func it_knows_what_the_player_knows() -> void:
	var dex: TitanDex = await open_dex(["cinderpup"])
	dex.open_titan("cinderpup")
	dex.detail.open_tab("grows")
	check(not dex.detail.guide().text().contains("Blazehound"), "blazehound is not caught: Glim does not name it (%s)" % dex.detail.guide().text())
	dex.detail.open_tab("home")
	check(dex.detail.guide().text().contains("not open yet"), "the road to Cinder Hollow is closed, and Glim says so (%s)" % dex.detail.guide().text())
	dex = await open_dex(["cinderpup", "blazehound"])
	GameSave.of(root).set_field("badges", ["first", "tide"])
	dex.open_titan("cinderpup")
	dex.detail.open_tab("grows")
	check(dex.detail.guide().text().contains("Blazehound") and not dex.detail.guide().text().contains("Emberclaw"), "blazehound is caught, emberclaw is not (%s)" % dex.detail.guide().text())
	dex.detail.open_tab("home")
	check(dex.detail.guide().text().contains("tall grass"), "the road is open now (%s)" % dex.detail.guide().text())
	dex.detail.close()
	GameSave.of(root).set_field("badges", [])


## Every titan, on every tab, in whole words.
func every_titan_is_told() -> void:
	var dex: TitanDex = await open_dex(all_ids())
	for t: GameTitans.Titan in titans.all():
		dex.open_titan(t.id)
		for tab: String in DexTalk.TABS:
			dex.detail.open_tab(tab)
			var says: String = dex.detail.guide().text()
			check(says.contains(t.name), "%s %s: Glim names it (%s)" % [t.id, tab, says])
			check(not says.contains("%") and not says.contains("  "), "%s %s: whole words (%s)" % [t.id, tab, says])
		dex.detail.close()
	var line: DexTalk.Line = DexTalk.unspoken("One two. Three!")
	check(line.starts.size() == 3 and line.seconds > line.starts[2] and line.mouth.length() == roundi(line.seconds * DexTalk.mouths_a_second()), "unspoken words have their time too")


func music_goes_down_meanwhile() -> void:
	var dex: TitanDex = await open_dex(["cinderpup"])
	dex.open_titan("cinderpup")
	await wait_frames(4)
	var audio: GameAudio = GameAudio.of(root)
	check(audio.duck < 0.7, "the music goes down while Glim talks (%.2f)" % audio.duck)
	dex.detail.close()
	check(await until(func() -> bool: return is_equal_approx(audio.duck, 1.0)), "and comes back (%.2f)" % audio.duck)


## A caught titan comes as a hologram that is built up and turns by itself.
func the_hologram_is_built_and_turns() -> void:
	var dex: TitanDex = await open_dex(["cinderpup"])
	dex.open_titan("cinderpup")
	var view: DexModelView = dex.detail.model_view()
	check(not view.is_built(), "the hologram starts to build")
	check(await until(func() -> bool: return view.is_built()), "and then stands whole")
	var look: ShaderMaterial = (view.get_node("View") as CanvasItem).material as ShaderMaterial
	check(look.shader.resource_path.ends_with("holo.gdshader") and is_equal_approx(look.get_shader_parameter(&"made"), 1.0), "drawn as light, all of it")
	var before: float = view.angle()
	await wait_frames(20)
	check(view.angle() > before, "it turns by itself")
	dex.detail.close()
	await wait_frames(2)


## Whatever the words and however wide the paper, they stay on it, big enough to read.
func its_words_stay_on_the_paper() -> void:
	var dex: TitanDex = await open_dex(["cinderpup", "driplet"])
	dex.open_titan("cinderpup")
	await wait_frames(2)
	var guide: DexGuide = dex.detail.guide()
	var says: Array[PackedStringArray] = []
	for id: String in ["cinderpup", "driplet", "magmaw", "stormzilla"]:
		for tab: String in ["about", "home"]:
			var lines: PackedStringArray = []
			for line: DexTalk.Line in DexTalk.lines(root, titans.get_titan(id), tab, {}):
				lines.append(line.say)
			says.append(lines)
	var wide: float = guide.size.x
	var over: PackedStringArray = []
	for less: int in range(0, 400, 4):
		guide.size.x = wide - less
		for lines: PackedStringArray in says:
			var talk: Array[DexTalk.Line] = []
			for one: String in lines:
				talk.append(DexTalk.unspoken(one))
			guide.say(talk)
			await wait_frames(1)
			if guide.words.get_content_height() > guide.words.size.y + 1.0:
				over.append("%d wide: %s (%d in %d)" % [guide.words.size.x, " ".join(lines).left(40), guide.words.get_content_height(), guide.words.size.y])
	check(over.is_empty(), "Glim's words stay on the paper at every width: %d do not, first %s" % [over.size(), "" if over.is_empty() else over[0]])
	guide.size.x = wide
	dex.detail.close()
