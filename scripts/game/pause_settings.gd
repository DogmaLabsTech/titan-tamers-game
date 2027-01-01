class_name PauseSettings
extends VBoxContainer
## The pause menu's Settings page: music, sound and voice volume (sliders: drag, or left and right with the
## highlight on them), text speed (three buttons), how fast the view turns and whether up and down are flipped, Controls,
## a page that shows the buttons for the device in use, the hero's name, the walking titan, the handbook and the comfort switches.
## Kept in GameSettings (user://settings.json, never the save) through GameAudio, so
## the volumes change at once and stay after a restart.

## Text speed choices: name -> GameSettings.text_speed.
const TEXT_SPEEDS: Array[Array] = [["Slow", 0.5], ["Normal", 1.0], ["Fast", 2.0]]
## How fast the view turns: name -> GameSettings.view_speed.
const VIEW_SPEEDS: Array[Array] = [["Slow", 0.6], ["Normal", 1.0], ["Fast", 1.6]]
const SLIDER_STEP: float = 0.1
## Who says what when the voice volume changes, to hear how loud it is now.
const VOICE_SAMPLE: Array[String] = ["Hazel", "Welcome to my gym!"]

const CHOICE_HEIGHT: float = 84.0
## How wide a slider's name and its amount are, so that the sliders stand under each other.
const SLIDER_NAME: float = 300.0
const SLIDER_AMOUNT: float = 110.0

var menu: PauseMenu
var music: HSlider
var sound: HSlider
var voice: HSlider
var speeds: HBoxContainer
var view_speeds: HBoxContainer
## On: up looks down and down looks up.
var view_flip: Button
var controls_button: Button
var name_button: Button
var switches: HBoxContainer
var buddy_button: Button
var handbook_button: Button
var name_screen: HeroNameScreen
var note: Label


static func make(of_menu: PauseMenu) -> PauseSettings:
	var page := PauseSettings.new()
	page.name = "Settings"
	page.menu = of_menu
	page._build()
	return page


func _build() -> void:
	add_theme_constant_override("separation", 16)
	var audio: GameAudio = GameAudio.of(menu)
	music = _slider("Music", "Music volume", audio.settings.music_volume, func(v: float) -> void: _said(audio.set_music_volume(v)))
	sound = _slider("Sound", "Sound volume", audio.settings.sound_volume, func(v: float) -> void:
		_said(audio.set_sound_volume(v))
		audio.sfx("button"))
	voice = _slider("Voice", "Voice volume", audio.settings.voice_volume, func(v: float) -> void:
		_said(audio.set_voice_volume(v))
		audio.voices.say(StoryVoice.key_of(VOICE_SAMPLE[0], VOICE_SAMPLE[1])))
	speeds = _choices("TextSpeed", "Text speed (for talking)", TEXT_SPEEDS, audio.settings.text_speed, set_text_speed)
	view_speeds = _choices("ViewSpeed", "Looking around", VIEW_SPEEDS, audio.settings.view_speed, set_view_speed)
	view_flip = Button.new()
	view_flip.name = "Flip"
	view_flip.text = "Flip up and down"
	view_flip.toggle_mode = true
	view_flip.custom_minimum_size = Vector2(0.0, CHOICE_HEIGHT)
	view_flip.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	view_flip.size_flags_stretch_ratio = 1.6
	view_flip.button_pressed = audio.settings.view_flipped
	view_flip.toggled.connect(set_view_flipped)
	view_speeds.add_child(view_flip)
	_link_row(speeds)
	_link_row(view_speeds)
	controls_button = Button.new()
	controls_button.name = "Controls"
	controls_button.text = "Controls"
	controls_button.custom_minimum_size = Vector2(0.0, CHOICE_HEIGHT)
	controls_button.pressed.connect(func() -> void: menu.push(PauseControls.make(menu), "Controls"))
	controls_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_button = Button.new()
	name_button.name = "HeroName"
	name_button.custom_minimum_size = Vector2(0.0, CHOICE_HEIGHT)
	name_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_button.pressed.connect(change_name)
	var last := HBoxContainer.new()
	last.name = "Last"
	last.add_theme_constant_override("separation", 16)
	add_child(last)
	last.add_child(controls_button)
	last.add_child(name_button)
	buddy_button = Button.new()
	buddy_button.name = "Buddy"
	buddy_button.text = "Titan walks with you"
	buddy_button.toggle_mode = true
	buddy_button.custom_minimum_size = Vector2(0.0, CHOICE_HEIGHT)
	buddy_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	buddy_button.button_pressed = audio.settings.walk_with_titan
	buddy_button.toggled.connect(set_walk_with_titan)
	last.add_child(buddy_button)
	handbook_button = Button.new()
	handbook_button.name = "Handbook"
	handbook_button.text = "Handbook"
	handbook_button.custom_minimum_size.y = CHOICE_HEIGHT
	handbook_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	handbook_button.pressed.connect(func() -> void: menu.push(PauseHandbook.make(menu), "Handbook"))
	last.add_child(handbook_button)
	for b: Button in last.get_children():
		b.add_theme_font_size_override("font_size", 27)
	_link_row(last)
	_show_name()
	switches = HBoxContainer.new()
	switches.name = "Comfort"
	switches.add_theme_constant_override("separation", 18)
	add_child(switches)
	if GameSettings.can_full_screen():
		_switch("FullScreen", "Full screen", &"full_screen")
	_switch("BigWords", "Bigger words", &"big_words")
	_switch("GentleEffects", "Gentle effects", &"gentle_effects")
	_switch("EasyTiming", "Easy timing", &"easy_timing")
	_switch("Rumble", "Rumble", &"rumble")
	_link_row(switches)
	note = Label.new()
	note.name = "Note"
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.add_theme_font_size_override("font_size", 28)
	note.add_theme_color_override("font_color", GameTheme.SUN)
	add_child(note)
	_link()


func _switch(node_name: String, title: String, field: StringName) -> void:
	var settings: GameSettings = GameAudio.of(menu).settings
	var b := Button.new()
	b.name = node_name
	b.text = title
	b.toggle_mode = true
	b.button_pressed = settings.get(field) or (field == &"full_screen" and GameSettings.is_full_now())
	b.custom_minimum_size = Vector2(0.0, CHOICE_HEIGHT)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.toggled.connect(func(on: bool) -> void:
		settings.set(field, on)
		if field == &"full_screen":
			settings.apply_full_screen()
		_said(settings.write()))
	switches.add_child(b)


## The way down the page and up again, told outright: the buttons of a row are equally near to what is over and under
## them, and which one Godot then takes differs between its versions.
func _link() -> void:
	var talk := speeds.get_child(1) as Control
	var look := view_speeds.get_child(1) as Control
	music.focus_neighbor_bottom = music.get_path_to(sound)
	sound.focus_neighbor_top = sound.get_path_to(music)
	sound.focus_neighbor_bottom = sound.get_path_to(voice)
	voice.focus_neighbor_top = voice.get_path_to(sound)
	voice.focus_neighbor_bottom = voice.get_path_to(talk)
	for b: Control in speeds.get_children():
		b.focus_neighbor_top = b.get_path_to(voice)
		b.focus_neighbor_bottom = b.get_path_to(look)
	for b: Control in view_speeds.get_children():
		b.focus_neighbor_top = b.get_path_to(talk)
		b.focus_neighbor_bottom = b.get_path_to(controls_button)
	for b: Control in [controls_button, name_button, buddy_button, handbook_button]:
		b.focus_neighbor_top = b.get_path_to(look)
	controls_button.focus_neighbor_bottom = controls_button.get_path_to(switches.get_node("GentleEffects"))
	name_button.focus_neighbor_bottom = name_button.get_path_to(switches.get_node("EasyTiming"))
	buddy_button.focus_neighbor_bottom = buddy_button.get_path_to(switches.get_node("Rumble"))
	handbook_button.focus_neighbor_bottom = handbook_button.get_path_to(switches.get_node("Rumble"))
	var above: Dictionary[StringName, Button] = {&"EasyTiming": name_button, &"Rumble": buddy_button}
	for b: Control in switches.get_children():
		b.focus_neighbor_top = b.get_path_to(above.get(b.name, controls_button))
		b.focus_neighbor_bottom = ^"."


## A title and under it a row of buttons, one of them on: [[name, value]...]; `on_pick` gets the value.
func _choices(node_name: String, title: String, choices: Array[Array], now: float, on_pick: Callable) -> HBoxContainer:
	var words := Label.new()
	words.text = title
	add_child(words)
	var row := HBoxContainer.new()
	row.name = node_name
	row.add_theme_constant_override("separation", 16)
	add_child(row)
	var group := ButtonGroup.new()
	for choice: Array in choices:
		var b := Button.new()
		b.name = choice[0]
		b.text = choice[0]
		b.toggle_mode = true
		b.button_group = group
		b.custom_minimum_size = Vector2(0.0, CHOICE_HEIGHT)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.button_pressed = is_equal_approx(now, float(choice[1]))
		b.pressed.connect(on_pick.bind(float(choice[1])))
		row.add_child(b)
	return row


## Left and right stay in their row, even when a wide button above or below is nearer.
static func _link_row(row: HBoxContainer) -> void:
	var last: int = row.get_child_count() - 1
	for i: int in row.get_child_count():
		var b := row.get_child(i) as Button
		b.focus_neighbor_left = b.get_path_to(row.get_child(maxi(0, i - 1)))
		b.focus_neighbor_right = b.get_path_to(row.get_child(mini(last, i + 1)))


## A slider between its name and how much it is.
func _slider(node_name: String, text: String, value: float, on_change: Callable) -> HSlider:
	var row := HBoxContainer.new()
	row.name = node_name + "Row"
	row.add_theme_constant_override("separation", 24)
	add_child(row)
	var l := Label.new()
	l.text = text
	l.custom_minimum_size.x = SLIDER_NAME
	row.add_child(l)
	var amount := Label.new()
	amount.name = node_name + "Amount"
	amount.add_theme_color_override("font_color", GameTheme.SUN)
	amount.custom_minimum_size.x = SLIDER_AMOUNT
	amount.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var slider := HSlider.new()
	slider.name = node_name
	slider.min_value = 0.0
	slider.max_value = 1.0
	slider.step = SLIDER_STEP
	slider.value = value
	slider.custom_minimum_size = Vector2(0.0, 56.0)
	slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	slider.focus_mode = Control.FOCUS_ALL
	_dress(slider)
	amount.text = "%d%%" % roundi(value * 100.0)
	slider.value_changed.connect(func(v: float) -> void: amount.text = "%d%%" % roundi(v * 100.0))
	slider.value_changed.connect(on_change)
	row.add_child(slider)
	row.add_child(amount)
	return slider


## A thick track, a sun-coloured fill and a big round knob, easy to see and to grab with a finger.
static func _dress(slider: HSlider) -> void:
	var track := StyleBoxFlat.new()
	track.bg_color = Color(GameTheme.CREAM, 0.25)
	track.set_corner_radius_all(12)
	track.content_margin_top = 12.0
	track.content_margin_bottom = 12.0
	var fill := track.duplicate() as StyleBoxFlat
	fill.bg_color = GameTheme.SUN
	slider.add_theme_stylebox_override("slider", track)
	slider.add_theme_stylebox_override("grabber_area", fill)
	slider.add_theme_stylebox_override("grabber_area_highlight", fill)
	slider.add_theme_icon_override("grabber", _knob(GameTheme.CREAM))
	slider.add_theme_icon_override("grabber_highlight", _knob(GameTheme.HIGHLIGHT))


static func _knob(color: Color) -> Texture2D:
	const SIZE: int = 56
	var image := Image.create(SIZE, SIZE, false, Image.FORMAT_RGBA8)
	var middle := Vector2(SIZE, SIZE) / 2.0
	for y: int in SIZE:
		for x: int in SIZE:
			var d: float = Vector2(x + 0.5, y + 0.5).distance_to(middle)
			var edge: float = clampf(middle.x - d, 0.0, 1.0)
			var ring: bool = d > middle.x - 5.0
			image.set_pixel(x, y, Color(GameTheme.NIGHT if ring else color, edge))
	return ImageTexture.create_from_image(image)


func first_focus() -> Control:
	return music


func _show_name() -> void:
	name_button.text = "Name: %s" % HeroName.of(menu.party.save)


## The hero's name again (HeroNameScreen), with the one it has now in the field.
func change_name() -> void:
	if name_screen != null:
		return
	name_screen = HeroNameScreen.make(HeroName.of(menu.party.save), true)
	menu.screen.add_child(name_screen)
	var said: Array = await name_screen.finished
	name_screen = null
	if said[1]:
		_said(HeroName.keep(menu.party, str(said[0])))
		_show_name()
	if GameInput.of(menu).last_kind in [GameInput.KEYBOARD, GameInput.CONTROLLER]:
		name_button.grab_focus()


## Keeps the text speed (GameSettings.text_speed) and writes the settings file.
func set_text_speed(speed: float) -> void:
	var settings: GameSettings = GameAudio.of(menu).settings
	settings.text_speed = speed
	_said(settings.write())


func set_view_speed(speed: float) -> void:
	var settings: GameSettings = GameAudio.of(menu).settings
	settings.view_speed = speed
	_said(settings.write())


func set_view_flipped(on: bool) -> void:
	var settings: GameSettings = GameAudio.of(menu).settings
	settings.view_flipped = on
	_said(settings.write())


func set_walk_with_titan(on: bool) -> void:
	var settings: GameSettings = GameAudio.of(menu).settings
	settings.walk_with_titan = on
	_said(settings.write())


## Says when the settings file could not be written (the change works until the game closes).
func _said(result: Error) -> void:
	note.text = "" if result == OK else "This could not be saved. It works until you close the game."
