class_name PauseHandbook
extends VBoxContainer
## Four pages under Settings. The pictures are the Album's flat stickers, even on the big buttons.

const NOTE: String = "res://assets/story/quests/note.svg"

var menu: PauseMenu
var first: Button
var playing: Label
var player: AudioStreamPlayer
var show: CanvasLayer
var buttons: ButtonGroup


static func make(of_menu: PauseMenu, page: String = "Handbook") -> PauseHandbook:
	var book := PauseHandbook.new()
	book.name = page
	book.menu = of_menu
	book.add_theme_constant_override("separation", 22)
	book.alignment = BoxContainer.ALIGNMENT_CENTER
	match page:
		"Tips":
			book._tips()
		"Types":
			book._types()
		"Films":
			book._films()
		"Tunes":
			book._tunes()
		_:
			book._cover()
	return book


func first_focus() -> Control:
	return first


func acts() -> Array:
	if first == null:
		return [["back", "Back"]]
	return [["pick", "Open" if name == &"Handbook" else "Pick"], ["back", "Back"]]


func tip() -> String:
	match name:
		&"Handbook":
			return "Pick a page."
		&"Films":
			return "Pick a film to watch again."
		&"Tunes":
			return "Pick a tune to hear it again."
	return ""


func _grid(across: int) -> GridContainer:
	var grid := GridContainer.new()
	grid.name = "Grid"
	grid.columns = across
	grid.add_theme_constant_override("h_separation", 24)
	grid.add_theme_constant_override("v_separation", 20)
	add_child(grid)
	return grid


func _button(parent: Control, id: String, words: String, tall: float, pick: Callable) -> Button:
	var b := Button.new()
	b.name = id
	b.text = words
	b.size_flags_horizontal = SIZE_EXPAND_FILL
	b.custom_minimum_size.y = tall
	b.add_theme_font_size_override("font_size", 29)
	b.pressed.connect(pick)
	parent.add_child(b)
	if first == null:
		first = b
	return b


func _cover() -> void:
	var grid: GridContainer = _grid(2)
	_page(grid, "Tips", "Read a tip again", TalkFace.of(TalkFace.TIP).emblem, MenuLook.CATCHING)
	_page(grid, "Types", "What hits harder?", TeamLook.icon("fire"), MenuLook.PAGE_COLOURS["Team"])
	_page(grid, "Films", "Watch again", _starter(), MenuLook.PAGE_COLOURS["MainMenu"])
	_page(grid, "Tunes", "Listen to music", load(NOTE), MenuLook.HEALING)


func _starter() -> Texture2D:
	return HudArt.face(menu.party.titans.get_titan(BattleRules.STARTER[0]))


func _page(grid: GridContainer, title: String, line: String, picture: Texture2D, colour: Color, pick: Callable = Callable()) -> void:
	if not pick.is_valid():
		pick = func() -> void: menu.push(make(menu, title), title)
	var b: Button = _button(grid, title, "", 294.0, pick)
	b.material = MenuLook.painted(294.0)
	var column := VBoxContainer.new()
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	column.mouse_filter = MOUSE_FILTER_IGNORE
	column.set_anchors_preset(PRESET_FULL_RECT)
	b.add_child(column)
	var sticker := PauseAlbum.Sticker.new()
	sticker.custom_minimum_size.y = 142.0
	sticker.mouse_filter = MOUSE_FILTER_IGNORE
	sticker.picture = picture
	sticker.tint = colour
	column.add_child(sticker)
	var heading: Label = MenuLook.rounded(MenuLook.ink("Title", title, 44))
	heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(heading)
	var words: Label = MenuLook.ink("Line", line, 27, MenuLook.INK_SOFT)
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(words)


func _note(words: String) -> void:
	var line: Label = MenuLook.light("Note", words, 32)
	line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(line)


func _tips() -> void:
	var read: Dictionary[String, String] = TamerHandbook.tips(menu.party)
	if read.is_empty():
		_note("Your tips will go here.")
		return
	var grid: GridContainer = _grid(2 if read.size() > 4 else 1)
	for flag: String in read:
		var card: PanelContainer = MenuLook.card(flag, 150.0)
		card.size_flags_horizontal = SIZE_EXPAND_FILL
		card.custom_minimum_size.y = 150.0
		grid.add_child(card)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 20)
		card.add_child(row)
		var icon: TextureRect = HudArt.icon_view("", 80.0)
		icon.texture = TalkFace.of(TalkFace.TIP).emblem
		row.add_child(icon)
		var words: Label = MenuLook.ink("Words", read[flag], 28 if grid.columns == 2 else 32)
		words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		words.size_flags_horizontal = SIZE_EXPAND_FILL
		row.add_child(words)
	GameInput.of(menu).buttons_changed.connect(_new_buttons)


## The Controls shortcut can change the bike button while the book is open.
func _new_buttons() -> void:
	var read: Dictionary[String, String] = TamerHandbook.tips(menu.party)
	for card: Control in get_node("Grid").get_children():
		(card.find_child("Words", true, false) as Label).text = read[String(card.name)]


func _types() -> void:
	var met: Array[String] = TamerHandbook.types(menu.party)
	if met.is_empty():
		_note("Meet a titan to see its type here.")
		return
	for type: String in met:
		var card: PanelContainer = MenuLook.card(type, 112.0)
		card.custom_minimum_size.y = 112.0
		add_child(card)
		var row := HBoxContainer.new()
		row.alignment = BoxContainer.ALIGNMENT_CENTER
		row.add_theme_constant_override("separation", 32)
		card.add_child(row)
		row.add_child(_type(type))
		var other: String = BattleRules.BEATS.get(type, "")
		if met.has(other):
			row.add_child(MenuLook.ink("Rule", "is strong against", 32))
			row.add_child(_type(other))
		elif other.is_empty():
			row.add_child(MenuLook.ink("Rule", "hits every type the same.", 30))
		else:
			row.add_child(MenuLook.ink("Rule", "Meet more types to find a match.", 30, MenuLook.INK_SOFT))


func _type(type: String) -> PanelContainer:
	var pill: PanelContainer = TeamLook.pill(type, type.capitalize(), TeamLook.TYPES[type], MenuLook.INK, 38, TeamLook.type_icon(type))
	pill.custom_minimum_size = Vector2(255.0, 68.0)
	pill.size_flags_vertical = SIZE_SHRINK_CENTER
	(pill.get_node("Row") as HBoxContainer).alignment = BoxContainer.ALIGNMENT_CENTER
	return pill


func _films() -> void:
	var path: String = OpeningBook.clip_of({"clip": OpeningBook.FILM})
	var grid: GridContainer = _grid(2)
	if not path.is_empty():
		_page(grid, "Opening", "How it all began", _starter(), MenuLook.PAGE_COLOURS["MainMenu"], _watch.bind(path))
	if menu.party.has_flag(StoryLife.GAME_COMPLETE):
		_page(grid, "Credits", "Who made the game", MenuLook.heart_sticker(), MenuLook.HEART, _watch.bind(""))
	if first == null:
		_note("Your films will go here.")
	elif grid.get_child_count() == 1:
		grid.size_flags_horizontal = SIZE_SHRINK_CENTER
		first.custom_minimum_size.x = 640.0


## Just the film and its own Skip. Playing the story's whole opening would send the tamer home.
func _watch(path: String) -> void:
	if show != null:
		return
	_listen(CreditsRoll.TUNE if path.is_empty() else "")
	var save: GameSave = menu.party.save
	if path.is_empty():
		var credits := CreditsRoll.make(CreditsRoll.DATA, HeroName.of(save) if HeroName.is_set(save) else "")
		credits.play_tune = false
		show = credits
		add_child(credits)
		credits.finished.connect(_over.bind(&"Credits"))
		return
	show = CanvasLayer.new()
	show.layer = Opening.LAYER
	add_child(show)
	var film := OpeningFilm.make(path, OpeningBook.open().film_lines(HeroName.of(save)))
	film.mouse_filter = MOUSE_FILTER_STOP
	show.add_child(film)
	var hold := HoldToSkip.new()
	hold.rests = true
	show.add_child(hold)
	hold.skipped.connect(_over.bind(&"Opening"))
	film.over.connect(_over.bind(&"Opening"))
	film.play()


## Skip and the credits take their keys first. Nothing reaches the menu behind the film.
func _input(event: InputEvent) -> void:
	if show != null and (event is InputEventKey or event is InputEventJoypadButton or event is InputEventJoypadMotion):
		get_viewport().set_input_as_handled()


func _over(which: StringName) -> void:
	if show == null:
		return
	show.queue_free()
	show = null
	_restore()
	if GameInput.of(menu).wants_highlight():
		ScreenKit.focus_soon(get_node("Grid/" + String(which)) as Button)


func _tunes() -> void:
	var heard: Dictionary[String, String] = TamerHandbook.tunes(menu.party)
	if heard.is_empty():
		_note("Your tunes will go here.")
		return
	var grid: GridContainer = _grid(mini(3, heard.size()))
	buttons = ButtonGroup.new()
	for piece: String in heard:
		var b: Button = _button(grid, piece, heard[piece], 88.0, _listen.bind(piece))
		b.toggle_mode = true
		b.button_group = buttons
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 22)
	add_child(row)
	var strip := PanelContainer.new()
	strip.add_theme_stylebox_override("panel", MenuLook.plate(0.65))
	strip.size_flags_horizontal = SIZE_EXPAND_FILL
	row.add_child(strip)
	playing = MenuLook.light("Playing", "Pick a tune.", 32, MenuLook.SUN)
	playing.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	strip.add_child(playing)
	var stop: Button = _button(row, "Stop", "Stop", 88.0, _listen.bind(""))
	stop.custom_minimum_size.x = 300.0
	stop.size_flags_horizontal = SIZE_SHRINK_END
	for i: int in grid.get_child_count():
		if i + grid.columns >= grid.get_child_count():
			var b := grid.get_child(i) as Button
			b.focus_neighbor_bottom = b.get_path_to(stop)
	stop.focus_neighbor_top = stop.get_path_to(grid.get_child(-1))


## Pause the story only on the first pick. Stop stays quiet until the player goes back.
func _listen(piece: String) -> void:
	var audio: GameAudio = GameAudio.of(menu)
	if player == null:
		audio.pause_music(true)
		player = AudioStreamPlayer.new()
		player.bus = GameAudio.MUSIC_BUS
		add_child(player)
	player.stop()
	if not piece.is_empty():
		player.stream = audio.stream(piece)
		player.play()
	if playing != null:
		var picked := buttons.get_pressed_button() as Button
		playing.text = "Stopped" if piece.is_empty() else "Playing  " + picked.text
		if piece.is_empty() and picked != null:
			picked.set_pressed_no_signal(false)


func _restore() -> void:
	if player == null:
		return
	player.stop()
	player.queue_free()
	player = null
	GameAudio.of(menu).pause_music(false)
	if playing != null:
		playing.text = "Pick a tune."
		if buttons.get_pressed_button() != null:
			buttons.get_pressed_button().set_pressed_no_signal(false)


func _ready() -> void:
	if name != &"Tunes" and name != &"Films":
		return
	menu.closed.connect(_restore)
	tree_exiting.connect(_restore)
	visibility_changed.connect(func() -> void:
		if not is_visible_in_tree():
			_restore())
