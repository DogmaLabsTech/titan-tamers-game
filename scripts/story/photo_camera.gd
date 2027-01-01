class_name PhotoCamera
extends Control
## A frame over the stopped walk. Only the camera and what keeps its view clear go on moving.

var menu: PauseMenu
var camera: FollowCamera
var take: Button
var note: Label
var edge: Panel
var _hidden: Array[CanvasLayer] = []
var _moving: Dictionary[Node, ProcessMode] = {}
var _style: String
var _zoom: float = 0.0
var _taking: bool = false
var _fade: Tween
## Tests without a screen give it a small picture.
var read_picture: Callable = _read_picture


func _ready() -> void:
	name = "PhotoCamera"
	theme = MenuLook.theme()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var screen: StoryScreen = menu.screen
	camera = screen.camera()
	_style = camera.style
	if camera.rig == null:
		camera.set_style(FollowCamera.START_STYLE)
	camera.taking_photos = true
	for node: Node in [camera, screen.get_node("ClearView"), screen.see_through(), screen.get_node("World/Rooms/RoomShell"),
			screen.get_node("World/HearthEdges"), screen.get_node("LowViewCost")]:
		_moving[node] = node.process_mode
		node.process_mode = Node.PROCESS_MODE_ALWAYS
	# The title, stick and bike are on the screen itself. Prompts have their own layers.
	screen.hide()
	for layer: CanvasLayer in screen.find_children("*", "CanvasLayer", true, false):
		if layer != menu and layer.visible:
			_hidden.append(layer)
			layer.hide()
	menu.sheet.hide()
	menu.backdrop.hide()
	get_viewport().disable_3d = false
	_build()
	GameInput.of(self).kind_changed.connect(_hint)
	_hint(GameInput.of(self).last_kind)


func finish() -> void:
	camera.taking_photos = false
	camera._let_go()
	camera.rig.zoom = 0.0
	if camera.style != _style:
		camera.set_style(_style)
	for node: Node in _moving:
		node.process_mode = _moving[node]
	for layer: CanvasLayer in _hidden:
		if is_instance_valid(layer):
			layer.show()
	menu.screen.show()
	get_viewport().disable_3d = true
	menu.backdrop.show()
	menu.sheet.show()
	menu.finder = null
	menu.show_hints()
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(menu.camera_button)
	menu.remove_child(self)
	queue_free()


func _build() -> void:
	var back: Button = _button("Back", 174.0)
	back.position = Vector2.ONE * ScreenKit.MARGIN
	back.pressed.connect(finish)
	add_child(back)
	var zoom := HBoxContainer.new()
	zoom.add_theme_constant_override("separation", 18)
	add_child(zoom)
	zoom.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_MINSIZE, ScreenKit.MARGIN)
	zoom.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	for way: int in [-1, 1]:
		var b: Button = _button("−" if way < 0 else "+", 90.0)
		b.add_theme_font_size_override("font_size", 36)
		b.pressed.connect(_step.bind(way))
		zoom.add_child(b)
	var top := PanelContainer.new()
	top.add_theme_stylebox_override("panel", MenuLook.plate(0.64))
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(top)
	top.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP, Control.PRESET_MODE_MINSIZE, 50)
	top.grow_horizontal = Control.GROW_DIRECTION_BOTH
	note = MenuLook.light("Note", "", 28)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	top.add_child(note)
	take = _button("Take photo", 330.0)
	take.theme_type_variation = "SunButton"
	take.focus_mode = Control.FOCUS_ALL
	take.custom_minimum_size.y = 108.0
	take.pressed.connect(_take)
	add_child(take)
	take.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	take.position = size - take.custom_minimum_size - Vector2.ONE * 56.0
	edge = Panel.new()
	edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var rim := StyleBoxFlat.new()
	rim.draw_center = false
	rim.set_border_width_all(18)
	rim.border_color = Color.WHITE
	edge.add_theme_stylebox_override("panel", rim)
	edge.set_anchors_preset(Control.PRESET_FULL_RECT)
	edge.modulate.a = 0.0
	add_child(edge)


func _button(words: String, width: float) -> Button:
	var b := Button.new()
	b.text = words
	b.custom_minimum_size = Vector2(width, 84.0)
	b.add_theme_font_size_override("font_size", 32)
	b.focus_mode = Control.FOCUS_NONE
	return MenuLook.rounded_button(b)


func _draw() -> void:
	for x: float in [-1.0, 1.0]:
		for y: float in [-1.0, 1.0]:
			var corner: Vector2 = size * 0.5 + (size * 0.5 - Vector2.ONE * 24.0) * Vector2(x, y)
			_corner(corner, x, y, 10.0, Color(MenuLook.NIGHT, 0.32))
			_corner(corner, x, y, 6.0, Color(Color.WHITE, 0.8))


func _corner(at: Vector2, x: float, y: float, wide: float, colour: Color) -> void:
	var start := at + Vector2(x, y) * (wide / 2.0)
	draw_rect(Rect2(start, Vector2(-x * 76.0, -y * wide)).abs(), colour)
	draw_rect(Rect2(start - Vector2(0, y * wide), Vector2(-x * wide, -y * (76.0 - wide))).abs(), colour)


func _hint(kind: String) -> void:
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(take)
	if take.text != "Take photo":
		return
	match kind:
		GameInput.KEYBOARD:
			note.text = "Arrows to turn. Q and E to zoom."
		GameInput.CONTROLLER:
			note.text = "Turn with the stick. Zoom with the triggers."
		_:
			note.text = "Drag to look around."


func _process(_delta: float) -> void:
	var pull: float = Input.get_axis(TownButtons.WIDER, TownButtons.CLOSER)
	camera.rig.zoom = pull if not is_zero_approx(pull) else _zoom
	var day: DayCycle = menu.screen.get_node("World/DayCycle") as DayCycle
	day.weather.follow(day.night())


func _step(way: int) -> void:
	_zoom = clampf(_zoom + way * 0.25, -0.75, 0.75)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed(PauseMenu.PAUSE_ACTION):
		get_viewport().set_input_as_handled()
		finish()
	elif event.is_action_pressed(PauseMenu.PAGE_BEFORE) or event.is_action_pressed(PauseMenu.PAGE_AFTER):
		_step(-1 if event.is_action_pressed(PauseMenu.PAGE_BEFORE) else 1)
		get_viewport().set_input_as_handled()


func _read_picture() -> Image:
	return null if DisplayServer.get_name() == "headless" else get_viewport().get_texture().get_image()


func _take() -> void:
	if _taking:
		return
	if PhotoBook.list_of(menu.party.save).size() >= PhotoBook.MOST:
		finish()
		menu._open_page("Photos")
		return
	_taking = true
	# Leave the controls in place for input, but out of the one frame we read.
	modulate.a = 0.0
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
	if not is_inside_tree():
		return
	var picture: Image = read_picture.call()
	modulate.a = 1.0
	_taking = false
	if PhotoBook.keep(menu.party.save, picture, caption()) != OK:
		note.text = "I could not save this photo."
		return
	_shutter()
	if _fade != null:
		_fade.kill()
	_fade = create_tween().set_trans(Tween.TRANS_SINE)
	_fade.tween_property(edge, "modulate:a", 0.9, 0.3)
	_fade.tween_property(edge, "modulate:a", 0.0, 0.55)
	var count: int = PhotoBook.list_of(menu.party.save).size()
	note.text = "Photo saved!   %d of %d" % [count, PhotoBook.MOST]
	if count == PhotoBook.MOST:
		take.text = "Photo book"
		note.text = "Photo saved! Your book is full."


## Two little clicks. A short, fading rattle over a lower knock.
func _shutter() -> void:
	var sound := AudioStreamWAV.new()
	sound.mix_rate = 32000
	sound.format = AudioStreamWAV.FORMAT_16_BITS
	var data := PackedByteArray()
	data.resize(4800 * 2)
	var dice := RandomNumberGenerator.new()
	dice.seed = 7
	for i: int in 4800:
		var t: float = float(i % 2400) / sound.mix_rate
		var tap: float = sin(TAU * t * (680.0 if i < 2400 else 450.0)) + dice.randf_range(-1.0, 1.0)
		data.encode_s16(i * 2, roundi(5400.0 * tap * exp(-t * 115.0) * minf(t * 900.0, 1.0)))
	sound.data = data
	var player := AudioStreamPlayer.new()
	player.bus = GameAudio.SFX_BUS
	player.stream = sound
	add_child(player)
	player.finished.connect(player.queue_free)
	player.play()


## Names as they were when the shutter closed, even if the team changes later.
func caption() -> Dictionary:
	var place: Dictionary = menu.keeper.here()
	var room: String = place.room
	if menu.keeper.doors.in_hidden():
		room = menu.keeper.doors.building.trim_prefix("quest_").capitalize()
	var day: DayCycle = menu.screen.get_node("World/DayCycle") as DayCycle
	var seen: Dictionary[Node3D, String] = {}
	for wild: WildLife in menu.life.live_wilds():
		for one: Dictionary in wild.wanderers:
			var figure: TitanFigure = one.node
			if _seen(figure, figure.height):
				seen[figure] = wild.titans.get_titan(one.species).name
	var buddy: Buddy = camera.target.buddy
	if buddy != null and buddy.figure != null and _seen(buddy.figure, buddy.figure.height):
		seen[buddy.figure] = buddy._kind.name
	var story: StoryLife = menu.screen.get_node_or_null("StoryLife") as StoryLife
	if story != null:
		for id: String in story.figures:
			if _seen(story.figures[id], StoryFigure.HEIGHT):
				seen[story.figures[id]] = story.book.name_of(id)
		if room.capitalize() in RoomLife.KEEPERS:
			var keeper: Node3D = story.rooms.keeper_of(room.capitalize())
			if _seen(keeper, StoryFigure.HEIGHT):
				var leader: String = story.book.name_of(story.leader_of(place.area))
				seen[keeper] = {"gym": leader, "shop": "Benny", "medical": BattleLife.HEALER}[room]
	# The little print has room for just the nearest one.
	var lens: Vector3 = camera.global_position
	var figures: Array = seen.keys()
	figures.sort_custom(func(a: Node3D, b: Node3D) -> bool: return lens.distance_squared_to(a.global_position) < lens.distance_squared_to(b.global_position))
	var names: Array[String] = []
	for figure: Node3D in figures:
		names.append(seen[figure])
	return {"place": GamePlaces.where(place.area, room, camera.target.global_position),
			"weather": Weather.CLEAR if day.indoors else day.weather.kind, "names": names}


## A chest or face on screen, with no wall between it and the lens.
func _seen(who: Node3D, tall: float) -> bool:
	if who == null or not who.is_visible_in_tree():
		return false
	var space: PhysicsDirectSpaceState3D = camera.get_world_3d().direct_space_state
	for share: float in [0.55, 0.85]:
		var point: Vector3 = who.global_position + Vector3.UP * tall * share
		if not camera.is_position_in_frustum(point):
			continue
		var ray := PhysicsRayQueryParameters3D.create(camera.global_position, point, camera.target.collision_mask)
		var hit: Dictionary = space.intersect_ray(ray)
		if hit.is_empty() or hit.collider == who:
			return true
	return false
