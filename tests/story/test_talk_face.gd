extends GameTest
## Everybody who speaks has a face for the talking box (TalkFace; scripts/story/take_faces.gd takes them), and the box
## (TextBox) holds the longest line of the whole story: on every screen's shape, in the big words too, with the scene
## over it left free.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1486, 1024), Vector2i(1560, 1024), Vector2i(1920, 1080), Vector2i(1280, 720)]
## The most of the screen a box may take with the usual words, its longest line in it (a share of the height).
const MOST_OF_SCREEN: float = 0.34


func run() -> void:
	faces()
	who_is_who()
	await pictures_come()
	await lines_fit()
	await comes_and_goes()
	await the_pads_button_stands_clear()
	await a_small_one_on_a_page()
	await the_words_go_with_the_mouth()


func faces() -> void:
	var all: Dictionary[String, Array] = TalkFace.everyone()
	check(all.size() > 40, "the story's people are found (%d)" % all.size())
	var missing: Array[String] = []
	for id: String in all:
		if not ResourceLoader.exists(TalkFace.FOLDER % id):
			missing.append(id)
	check(missing.is_empty(), "no picture yet of %s: run scripts/story/take_faces.gd -- --only %s, then import" % [", ".join(missing), ",".join(missing)])
	var strip: Texture2D = load(TalkFace.FOLDER % "hazel")
	check(strip.get_width() == strip.get_height() * TextFace.CELLS, "a picture is a strip of %d (%s)" % [TextFace.CELLS, strip.get_size()])


func who_is_who() -> void:
	var hazel: TextBox.Look = TalkFace.of("Hazel")
	check(hazel.leader and hazel.role == TalkFace.LEADER_ROLE and hazel.crest == "nature", "Hazel is a gym's leader, with its crest")
	check(TalkFace.of("Juno (message)").path == TalkFace.of("Juno").path and not TalkFace.of("Juno").path.is_empty(), "Juno's messages have Juno's face")
	check(TalkFace.of("").who.is_empty() and TalkFace.of("").path.is_empty(), "nobody has none")
	check(TalkFace.of("Tip").emblem != null and TalkFace.of("Tip").path.is_empty(), "a tip has the Tamer Ball")
	check(TalkFace.of("Somebody New").emblem != null, "somebody without a picture has a crest")
	for id: String in TalkFace.everyone():
		var paint: Color = TalkFace.of(str((TalkFace.everyone()[id][1] as Dictionary).get("name", ""))).colour
		check(paint.get_luminance() < 0.62, "%s's paint leaves white words readable (%.2f)" % [id, paint.get_luminance()])


func pictures_come() -> void:
	var box := TalkBox.new()
	root.add_child(box)
	box.speed_override = 1.0
	box.say([{"who": "Hazel", "text": "Hello there, and welcome to the garden."}] as Array[Dictionary])
	for i: int in 120:
		if box.box.face.picture != null and box.box.look.strip != null:
			break
		await process_frame
	check(box.box.look.strip != null and box.box.face.visible, "the face comes, read beside the game")
	box.queue_free()
	await wait_frames(2)


## The longest line of all, and one of each speaker's, in both sizes of words.
func lines_fit() -> void:
	var longest: Dictionary = {"who": "Hazel", "text": ""}
	for one: Array in StoryLines.all():
		if str(one[1]).length() > str(longest["text"]).length():
			longest = {"who": str(one[0]), "text": str(one[1])}
	check(str(longest["text"]).length() > 50, "the story's lines are found (%d letters)" % str(longest["text"]).length())
	var settings: GameSettings = GameAudio.of(root).settings
	for big: bool in [false, true]:
		settings.big_words = big
		for size: Vector2i in SIZES:
			root.size = size
			await wait_frames(2)
			var area: Rect2 = root.get_visible_rect()
			for who: String in [longest["who"], ""]:
				var box := TalkBox.new()
				root.add_child(box)
				box.speed_override = 1000.0
				box.say([{"who": "Hazel", "text": "Hi!"}, {"who": who, "text": longest["text"]}] as Array[Dictionary])
				await wait_frames(20)
				var first: Rect2 = box.box.get_global_rect()
				box.advance()
				box.advance()
				await wait_frames(20)
				var now: Rect2 = box.box.get_global_rect()
				var what: String = "%s%s, %s" % [size, " big" if big else "", who if not who.is_empty() else "nobody"]
				check(first.is_equal_approx(now), "%s: the box stands still from line to line (%s, %s)" % [what, first, now])
				check(area.encloses(now), "%s: the box is on the screen (%s)" % [what, now])
				check(now.grow(1.0).encloses(box.text_label.get_global_rect()), "%s: the words are in the box (%s in %s)" % [what, box.text_label.get_global_rect(), now])
				check(box.text_label.get_visible_line_count() == box.text_label.get_line_count(), "%s: every row shows" % what)
				check(not box.text_label.get_global_rect().intersects(box.hint.get_global_rect()), "%s: the ball stands clear of the words" % what)
				check(big or now.size.y <= area.size.y * MOST_OF_SCREEN, "%s: most of the screen stays free (%.0f of %.0f)" % [what, now.size.y, area.size.y])
				box.queue_free()
				await wait_frames(1)
	settings.big_words = false
	root.size = BASE_SIZE
	await wait_frames(2)


func comes_and_goes() -> void:
	var settings: GameSettings = GameAudio.of(root).settings
	for gentle: bool in [false, true]:
		settings.gentle_effects = gentle
		var box := TalkBox.new()
		root.add_child(box)
		var ends: Array[int] = []
		box.finished.connect(func() -> void: ends.append(1))
		box.say([{"who": "Bramble", "text": "One."}] as Array[Dictionary])
		box._process(0.02)
		check((box.box.offset_transform_position.y > 1.0) != gentle, "gentle %s: %s" % [gentle, "it only fades in" if gentle else "it comes up"])
		await until_there(box)
		box.layer = 40
		box._process(0.02)
		check(box.view.layer == 40, "what is seen goes with the box's own layer, as over the opening's film")
		box.advance()
		box.advance()
		check(not box.is_open() and ends.size() == 1 and not box.visible and box.view.visible, "gentle %s: closed at once, and gone a moment later" % gentle)
		for i: int in 30:
			box._process(0.02)
		check(not box.view.visible, "gentle %s: gone" % gentle)
		box.queue_free()
		await wait_frames(1)
	settings.gentle_effects = false


func until_there(box: TalkBox) -> void:
	for i: int in 20:
		box._process(0.02)
	check(is_equal_approx(box.box.modulate.a, 1.0) and absf(box.box.offset_transform_position.y) < 0.5, "it stands in its place")


## A prompt for a controller shows the button that presses it: left of the words, however long they are.
func the_pads_button_stands_clear() -> void:
	await press_button(JOY_BUTTON_DPAD_UP)
	for words: String in ["Talk", "Heal my titans", "Fight the gym leader"]:
		var b := Button.new()
		b.text = words
		b.custom_minimum_size = Vector2(420.0, float(GameTheme.BUTTON_MIN_HEIGHT))
		root.add_child(b)
		TextLook.button(b, TextLook.PLAIN, "a", 12.0)
		await wait_frames(4)
		var glyph: PadGlyph = b.get_children(true).filter(func(n: Node) -> bool: return n is PadGlyph)[0]
		var room: StyleBox = b.get_theme_stylebox("normal")
		var wide: float = b.get_theme_font("font").get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, b.get_theme_font_size("font_size")).x
		var from: float = room.get_margin(SIDE_LEFT) + (b.size.x - room.get_minimum_size().x - wide) * 0.5
		check(glyph.visible and glyph.position.x >= 10.0, "%s: the A stands in the button (%.0f)" % [words, glyph.position.x])
		check(glyph.position.x + glyph.size.x <= from - 4.0, "%s: clear of the words (%.0f, they begin at %.0f)" % [words, glyph.position.x + glyph.size.x, from])
		check(from + wide <= b.size.x - 10.0, "%s: the words fit (%.0f of %.0f)" % [words, from + wide, b.size.x])
		b.queue_free()
		await wait_frames(1)


## The daycare's counter: Posy's box is as wide as the page leaves it, and higher when her line needs it.
func a_small_one_on_a_page() -> void:
	check(TalkFace.everyone().has(DaycareLife.KEEPER_ID), "Posy has a face")
	var settings: GameSettings = GameAudio.of(root).settings
	for big: bool in [false, true]:
		settings.big_words = big
		var row := HBoxContainer.new()
		row.position = Vector2(60.0, 200.0)
		row.size = Vector2(930.0, 0.0)
		root.add_child(row)
		var box := TextBox.new(TextBox.SMALL)
		box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(box)
		box.show_who(TalkFace.of(DaycareLife.KEEPER))
		for line: String in DaycareLife.LINES:
			box.say(line)
			await wait_frames(3)
			var what: String = "Posy%s: %s" % [" big" if big else "", line.left(20)]
			check(is_equal_approx(box.size.x, 930.0), "%s: as wide as its row (%.0f)" % [what, box.size.x])
			check(box.get_global_rect().encloses(box.text_label.get_global_rect()), "%s: the words are in the box (%s in %s)" % [what, box.text_label.get_global_rect(), box.get_global_rect()])
			check(box.size.y <= (216.0 if big else 140.0), "%s: it leaves the page its room (%.0f)" % [what, box.size.y])
		row.queue_free()
		await wait_frames(1)
	settings.big_words = false


## A line without a recording: the mouth goes while its letters come, and shuts after.
func the_words_go_with_the_mouth() -> void:
	var box := TalkBox.new()
	root.add_child(box)
	box.speed_override = 1.0
	TalkFace.ahead(["Hazel"] as Array[String])
	box.say([{"who": "Hazel", "text": "A line that is long enough to see her mouth open and shut a few times."}] as Array[Dictionary])
	for i: int in 120:
		if box.box.look.strip != null:
			break
		await process_frame
	box.box.face._blink_in = 100.0
	var seen: Dictionary[int, bool] = {}
	for i: int in 40:
		box._process(0.02)
		seen[box.box.face.cell()] = true
	check(seen.has(TextFace.OPEN) and seen.has(TextFace.SHUT), "the mouth opens and shuts (%s)" % [seen.keys()])
	box.advance()
	box._process(0.02)
	check(not box.typing() and box.box.face.cell() == TextFace.SHUT, "and is shut once the words stand")
	box.box.face._blink_in = 0.01
	box._process(0.02)
	check(box.box.face.cell() == TextFace.ASLEEP, "it blinks")
	box.queue_free()
