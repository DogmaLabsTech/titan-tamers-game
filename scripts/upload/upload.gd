class_name UploadScreen
extends SectionScreen
## Upload a Titan: the player photographs (or picks) a drawing of a new titan, tells the game about it
## on a short form, and the game keeps it on the device and sends it to a home server, when one is set,
## whenever that is reachable.
## Views (scenes/upload/build_upload.gd): Home, Camera, Confirm, Form. Back always goes to the menu.
## Gentle words only: a missed choice gets "Pick one!", never an error; the daily limit reads
## "more tomorrow".

signal view_shown(view: String)

const THUMB_EDGE: int = 240
## Rows that get a thumbnail picture (older ones show their name and status only).
const THUMB_ROWS: int = 30
## On a computer, how many times (once a second) to look for a camera that shows up late.
const CAMERA_LOOKS: int = 10

## Where drawings are kept and where they go. Tests point these at a test folder and the fake
## server before opening the screen; the game leaves them alone. Any other script run (a test or
## tool that opens this screen without setting them) gets a scratch folder and no server at all,
## so it can never touch the real list or reach the real home server.
static var queue_dir: String = default_dir()
static var server_url: String = default_url()

var queue: DrawingQueue
var sender: DrawingSender
var picker: PhotoPicker
var camera: CameraSnap
var rng := RandomNumberGenerator.new()
var view: String = "Home"
var _photo := PackedByteArray()
var _from_camera: bool = false
var _retry: Timer
var _groups: Dictionary[String, ButtonGroup] = {}
var _snapping: bool = false
## Counts camera openings, so a snap from an earlier opening is never taken as a new picture.
var _camera_session: int = 0
## Thumbnail pictures already made, by drawing id (so a repaint does not decode the photos again).
var _thumbs: Dictionary[String, Texture2D] = {}
## What the list showed when last painted (a repaint with nothing new is skipped).
var _painted: String = ""
## Rows still waiting for their thumbnail (one is made per frame, so opening never stalls).
var _thumb_todo: Array[String] = []
var _camera_looks: int = 0
## How many sending passes finished and repainted the list (tests wait for it to grow).
var passes: int = 0


func _ready() -> void:
	super()
	sender = DrawingSender.shared(get_tree(), queue_dir, server_url)
	queue = sender.queue
	picker = PhotoPicker.new()
	picker.name = "Picker"
	add_child(picker)
	picker.picked.connect(_on_picked)
	camera = CameraSnap.new()
	camera.name = "Camera"
	add_child(camera)
	_retry = Timer.new()
	_retry.name = "RetryTimer"
	_retry.one_shot = true
	_retry.wait_time = DrawingSender.RETRY_SECONDS
	_retry.timeout.connect(kick)
	add_child(_retry)
	_connect_buttons()
	if not can_send():
		button("Form/FormBox/SendButton").text = "Keep it!"
	_paint_list()
	_show("Home")
	kick.call_deferred() # after the sender has joined the tree


func node(path: String) -> Node:
	return get_node("Views/" + path)


func button(path: String) -> Button:
	return node(path) as Button


func _connect_buttons() -> void:
	button("Home/Actions/TakeButton").pressed.connect(open_camera)
	button("Home/Actions/PickButton").pressed.connect(picker.pick)
	# A device finds its camera a moment after asking (a tablet after the grown-up allows it).
	# The camera server reports that from its own thread, so the screen looks again once a second
	# on its own, until a camera shows up.
	var look := Timer.new()
	look.name = "CameraLook"
	look.wait_time = 1.0
	look.timeout.connect(_refresh_sources)
	add_child(look)
	look.start()
	_refresh_sources()
	# Connected once here (Controls outlives this screen, so it is disconnected on leaving).
	var controls: GameInput = GameInput.of(self)
	controls.kind_changed.connect(_on_input_kind_changed)
	tree_exiting.connect(func() -> void: controls.kind_changed.disconnect(_on_input_kind_changed), CONNECT_ONE_SHOT)
	button("Camera/CameraActions/SnapButton").pressed.connect(_snap)
	button("Camera/CameraActions/CameraCancelButton").pressed.connect(_close_camera)
	button("Confirm/ConfirmActions/UseButton").pressed.connect(_start_form)
	button("Confirm/ConfirmActions/RetryButton").pressed.connect(_try_again)
	button("Form/FormBox/Top/NameSection/NameRow/DiceButton").pressed.connect(_pick_name)
	button("Form/FormBox/SendButton").pressed.connect(submit)
	name_edit().text_changed.connect(func(_t: String) -> void: _hint("Name", false))
	for section: String in ["Type", "Body", "Size"]:
		var group := ButtonGroup.new()
		_groups[section] = group
		for b: Button in choice_buttons(section):
			b.button_group = group
			b.pressed.connect(_hint.bind(section, false))


## Which ways to get a picture to show: {take, pick}. A phone or tablet always shows Take (its
## camera may only be found after it asks for permission), and at least one always shows.
static func sources(has_camera: bool, can_pick: bool, mobile: bool) -> Dictionary:
	var take: bool = has_camera or mobile or not can_pick
	return {"take": take, "pick": can_pick}


func _refresh_sources() -> void:
	if not is_inside_tree() or is_queued_for_deletion():
		return # the camera news came while the screen was closing
	# A tablet always shows Take, and looks for its camera only when Take is pressed: looking
	# makes it ask the grown-up for permission, which should not pop up on opening the screen.
	var mobile: bool = OS.has_feature("mobile")
	var has_camera: bool = not mobile and CameraSnap.available()
	var shown: Dictionary = sources(has_camera, PhotoPicker.can_pick(), mobile)
	button("Home/Actions/TakeButton").visible = shown["take"]
	button("Home/Actions/PickButton").visible = shown["pick"]
	_camera_looks += 1
	if mobile or has_camera or _camera_looks >= CAMERA_LOOKS:
		(get_node("CameraLook") as Timer).stop()


func name_edit() -> LineEdit:
	return node("Form/FormBox/Top/NameSection/NameRow/NameEdit") as LineEdit


func move_edits() -> Array[LineEdit]:
	var found: Array[LineEdit] = []
	for m: Node in node("Form/FormBox/MovesSection/MoveRow").get_children():
		found.append(m as LineEdit)
	return found


func choice_buttons(section: String) -> Array[Button]:
	var found: Array[Button] = []
	for b: Node in node("Form/FormBox/%sSection/Choices" % section).get_children():
		found.append(b as Button)
	return found


## The picked value of a choice section, "" when none.
func choice(section: String) -> String:
	var pressed: BaseButton = _groups[section].get_pressed_button()
	return str(pressed.get_meta("value")) if pressed != null else ""


## True when run as a script (`godot --script`: tests and tools), not as the game.
## `args` is the command line (tests pass a made-up one).
static func run_as_script(args: PackedStringArray = OS.get_cmdline_args()) -> bool:
	return "--script" in args or "-s" in args


## The game's drawings folder; a script run gets a scratch folder instead.
static func default_dir(args: PackedStringArray = OS.get_cmdline_args()) -> String:
	return "user://upload-script-run/" if run_as_script(args) else DrawingQueue.DEFAULT_DIR


## The home server's address; a script run gets none.
static func default_url(args: PackedStringArray = OS.get_cmdline_args()) -> String:
	return "" if run_as_script(args) else HomeClient.home_url()


## Shows one view and gives its first button the highlight for controller and keyboard players.
func _show(which: String) -> void:
	view = which
	for v: Node in get_node("Views").get_children():
		(v as Control).visible = v.name == which
	if GameInput.of(self).wants_highlight():
		var first: Button = _first_button(which)
		if first != null:
			ScreenKit.focus_soon(first)
	view_shown.emit(which)


## A player who picks up a controller (or keyboard) on any view gets the highlight on that view's
## first button, unless something already has it.
func _on_input_kind_changed(_kind: String) -> void:
	if not GameInput.of(self).wants_highlight() or get_viewport().gui_get_focus_owner() != null:
		return
	var first: Button = _first_button(view)
	if first != null and first.is_visible_in_tree():
		ScreenKit.focus_soon(first)


func _first_button(which: String) -> Button:
	match which:
		"Home":
			for b: Button in [button("Home/Actions/TakeButton"), button("Home/Actions/PickButton")]:
				if b.visible:
					return b
			return find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Button
		"Camera":
			return button("Camera/CameraActions/SnapButton")
		"Confirm":
			return button("Confirm/ConfirmActions/UseButton")
		"Form":
			return button("Form/FormBox/Top/NameSection/NameRow/DiceButton")
	return null


func open_camera() -> void:
	if not camera.start():
		_set_note("The camera isn't ready. Try again, or ask a grown-up to allow the camera in Settings.")
		_show("Home")
		return
	(node("Camera/Preview") as TextureRect).texture = camera.texture()
	_camera_session += 1
	_set_note("")
	_show("Camera")


func _close_camera() -> void:
	camera.stop()
	_camera_session += 1
	_show("Home")


func _snap() -> void:
	if _snapping:
		return
	_snapping = true
	var session: int = _camera_session
	var bytes: PackedByteArray = await camera.snap()
	_snapping = false
	if view != "Camera" or session != _camera_session:
		return # the player left (or closed and opened) the camera while the picture was being taken
	camera.stop()
	_from_camera = true
	use_photo(bytes)


func _on_picked(bytes: PackedByteArray) -> void:
	_from_camera = false
	use_photo(bytes)


func _try_again() -> void:
	if _from_camera:
		open_camera()
	else:
		_show("Home")
		picker.pick()


## A picture to work on (from the camera or a file): ready it and show it big, or say kindly that
## it did not work.
func use_photo(bytes: PackedByteArray) -> void:
	var jpeg: PackedByteArray = PhotoPrep.prepare(bytes)
	if jpeg.is_empty():
		_set_note("Hmm, that picture didn't work. Let's try another one!")
		_show("Home")
		return
	_photo = jpeg
	_set_note("") # an old "didn't work" note no longer fits
	(node("Confirm/Photo") as TextureRect).texture = _texture_of(jpeg, 0)
	_show("Confirm")


func _start_form() -> void:
	name_edit().text = ""
	for m: LineEdit in move_edits():
		m.text = ""
	for section: String in ["Type", "Body", "Size"]:
		for b: Button in choice_buttons(section):
			b.set_pressed_no_signal(false)
		_hint(section, false)
	_hint("Name", false)
	(node("Form/FormBox/FormNote") as Label).text = ""
	(node("Form/FormBox/Top/FormPhoto") as TextureRect).texture = _texture_of(_photo, THUMB_EDGE * 2)
	(node("Form") as ScrollContainer).scroll_vertical = 0
	_show("Form")


func _pick_name() -> void:
	name_edit().text = DrawingRules.friendly_name(rng, name_edit().text.strip_edges())
	_hint("Name", false)


func _hint(section: String, on: bool) -> void:
	var path: String = "Form/FormBox/Top/NameSection/Hint" if section == "Name" else "Form/FormBox/%sSection/Hint" % section
	(node(path) as Label).visible = on


## Send! The form is checked (a missed answer gets a soft "Pick one!" and the highlight), the
## drawing is kept on the device, and sending starts.
func submit() -> void:
	var moves: PackedStringArray = []
	for m: LineEdit in move_edits():
		moves.append(m.text)
	var form: Dictionary = DrawingRules.make_form(name_edit().text, choice("Type"), choice("Body"), choice("Size"), moves)
	if form.is_empty():
		_point_at_missing()
		return
	var id: String = queue.add(form, _photo, int(sender.now_ms.call()))
	if id.is_empty():
		(node("Form/FormBox/FormNote") as Label).text = "Couldn't keep that picture. Try again!"
		return
	_photo = PackedByteArray()
	_from_camera = false
	_set_note("Saved! It will fly to the home computer." if can_send() else "Saved! Your drawing stays on this device.")
	_paint_list()
	_show("Home")
	kick.call_deferred() # after the sender has joined the tree


func _point_at_missing() -> void:
	var missing: String = ""
	if DrawingRules.clean_text(name_edit().text).is_empty():
		missing = "Name"
	else:
		for section: String in ["Type", "Body", "Size"]:
			if choice(section).is_empty():
				missing = section
				break
	_hint(missing, true)
	var target: Control = name_edit() if missing == "Name" else choice_buttons(missing)[0]
	(node("Form") as ScrollContainer).ensure_control_visible(target)
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(button("Form/FormBox/Top/NameSection/NameRow/DiceButton") if missing == "Name" else target)


## Runs a sending pass (or asks for another after the one running) and repaints the list. While
## anything waits, it tries again in RETRY_SECONDS.
func kick() -> void:
	_retry.stop()
	await sender.send_now()
	if not is_inside_tree():
		return
	_paint_list()
	if queue.waiting_count() > 0:
		_retry.start()
	passes += 1


func _set_note(text: String) -> void:
	(node("Home/Note") as Label).text = text


## False without a home server (HomeClient.HOME_SETTING is empty): a drawing is kept on this device and never sent.
func can_send() -> bool:
	return not sender.client.base_url.is_empty()


func remaining_today() -> int:
	return int(sender.last_known.get("remaining_today", -1))


func status_text() -> String:
	if not can_send():
		return ""
	var remaining: int = remaining_today()
	if sender.last_known.get("reachable", true) == false:
		return "Drawings fly to the home computer when it's on." if queue.waiting_count() > 0 else ""
	if remaining == 0:
		return "You can send more tomorrow!"
	if remaining > 0:
		return "You can send %d more today" % remaining
	return ""


## The kind words for a drawing's status.
func chip_text(d: Dictionary) -> String:
	match str(d["status"]):
		DrawingQueue.WAITING:
			if not can_send():
				return "Kept here"
			return "Sends tomorrow" if remaining_today() == 0 else "Waiting to send"
		DrawingQueue.SENT:
			return "Sent!"
	if d.get("stuck_reason") == DrawingQueue.PHOTO_MISSING:
		return "Picture got lost"
	return "Couldn't send this one"


func _paint_list() -> void:
	var now_showing: String = status_text()
	for d: Dictionary in queue.drawings:
		now_showing += "|%s:%s" % [d["id"], chip_text(d)]
	if now_showing == _painted:
		return
	_painted = now_showing
	(node("Home/Status") as Label).text = status_text()
	_thumb_todo.clear()
	var list: VBoxContainer = node("Home/ListScroll/List") as VBoxContainer
	var highlighted: Control = get_viewport().gui_get_focus_owner()
	var keep: NodePath = list.get_path_to(highlighted) if highlighted != null and list.is_ancestor_of(highlighted) else ^""
	for row: Node in list.get_children():
		if row.name != "Empty":
			# Out of the list now, so the new rows keep their names (Drawing_<id>).
			list.remove_child(row)
			row.queue_free()
	(list.get_node("Empty") as Control).visible = queue.drawings.is_empty()
	var newest_first: Array[Dictionary] = queue.drawings.duplicate()
	newest_first.reverse()
	for i: int in newest_first.size():
		list.add_child(_row(newest_first[i], i < THUMB_ROWS))
	if not keep.is_empty() and list.has_node(keep):
		(list.get_node(keep) as Control).grab_focus()


func _row(d: Dictionary, with_thumb: bool) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.name = "Drawing_" + str(d["id"])
	panel.set_meta("status", d["status"])
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 28)
	var thumb := TextureRect.new()
	thumb.name = "Thumb"
	thumb.custom_minimum_size = Vector2(THUMB_EDGE, THUMB_EDGE * 0.75)
	thumb.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	thumb.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	if with_thumb:
		if _thumbs.has(str(d["id"])):
			thumb.texture = _thumbs[str(d["id"])]
		else:
			_thumb_todo.append(str(d["id"]))
	row.add_child(thumb)
	var words := VBoxContainer.new()
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	var title := Label.new()
	title.name = "Name"
	title.text = str(d["form"]["name"])
	title.add_theme_font_size_override("font_size", 44)
	words.add_child(title)
	var chip := Label.new()
	chip.name = "Status"
	chip.text = chip_text(d)
	chip.add_theme_color_override("font_color", GameTheme.SUN if d["status"] != DrawingQueue.SENT else Color(0.7, 1.0, 0.7))
	words.add_child(chip)
	row.add_child(words)
	panel.add_child(row)
	panel.add_theme_stylebox_override("panel", GameTheme.box(Color(0.12, 0.1, 0.3, 0.55), GameTheme.INK, 4))
	# A finger may scroll the list from here, and a controller or keyboard goes from drawing to drawing to scroll it.
	panel.mouse_filter = Control.MOUSE_FILTER_PASS
	panel.focus_mode = Control.FOCUS_ALL
	panel.draw.connect(func() -> void:
		if panel.has_focus():
			panel.draw_style_box(_row_ring(), Rect2(Vector2.ZERO, panel.size)))
	panel.focus_exited.connect(panel.queue_redraw)
	panel.focus_entered.connect(func() -> void:
		panel.queue_redraw()
		if not GameInput.of(self).wants_highlight():
			panel.release_focus.call_deferred())  # A finger or a mouse needs no ring.
	return panel


## The highlight's ring, inside the drawing's edge (outside it the list would cut it off).
static func _row_ring() -> StyleBoxFlat:
	var ring: StyleBoxFlat = GameTheme.focus_ring()
	ring.set_expand_margin_all(0.0)
	ring.set_corner_radius_all(GameTheme.CORNER)
	return ring


## Makes one waiting thumbnail per frame.
func _process(_delta: float) -> void:
	if _thumb_todo.is_empty():
		return
	var id: String = _thumb_todo.pop_front()
	var row: Node = node("Home/ListScroll/List").get_node_or_null("Drawing_" + id)
	if row != null:
		(row.find_child("Thumb", true, false) as TextureRect).texture = _thumb(id)


func _thumb(id: String) -> Texture2D:
	if not _thumbs.has(id):
		var photo: Dictionary = queue.read_photo(id)
		if not photo.has("photo"):
			return null # no picture (gone, or not readable right now: asked again next time)
		_thumbs[id] = _texture_of(photo["photo"], THUMB_EDGE)
	return _thumbs[id]


## A texture of a JPEG, shrunk so its long edge is at most `edge` px (0: as it is).
func _texture_of(jpeg: PackedByteArray, edge: int) -> ImageTexture:
	var image := Image.new()
	if image.load_jpg_from_buffer(jpeg) != OK:
		return null
	if edge > 0:
		var fit: Vector2i = PhotoPrep.fit_size(image.get_width(), image.get_height(), edge)
		image.resize(fit.x, fit.y, Image.INTERPOLATE_BILINEAR)
	return ImageTexture.create_from_image(image)
