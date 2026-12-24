extends GameTest
## My Drawings and the upload form scroll with a finger that starts on a drawing or on a choice, and My Drawings also with
## a controller: down goes from drawing to drawing, the one with the highlight in sight. Made-up pictures, no server.

const DRAWINGS: int = 8

var s: UploadScreen


func run() -> void:
	var folder: String = "user://test-upload-lists-%d/" % randi()
	UploadScreen.queue_dir = folder
	UploadScreen.server_url = ""
	var image := Image.create_empty(320, 240, false, Image.FORMAT_RGB8)
	image.fill(Color.CORAL)
	var photo: PackedByteArray = image.save_jpg_to_buffer()
	var queue := DrawingQueue.new(folder)
	for i: int in DRAWINGS:
		queue.add(DrawingRules.make_form("Pic %d" % i, "fire", "blob", "small", []), photo, 1000 + i)
	await GameRouter.of(root).go(GameRouter.MENU)
	await settle()
	await GameRouter.of(root).go("upload")
	await settle()
	s = current_scene as UploadScreen
	await MpTestKit.until(self, func() -> bool: return s.passes > 0 and s._thumb_todo.is_empty(), 10.0)
	await a_finger_scrolls_my_drawings()
	await a_controller_scrolls_my_drawings()
	await a_finger_on_a_choice_scrolls_the_form(photo)
	for file: String in DirAccess.get_files_at(folder):
		DirAccess.remove_absolute(folder + file)
	DirAccess.remove_absolute(folder)


func scroll_of(path: String) -> ScrollContainer:
	return s.node(path) as ScrollContainer


func row(i: int) -> Control:
	return scroll_of("Home/ListScroll").get_child(0).get_child(i + 1) as Control  # (The first child is the "Empty" words.)


func a_finger_scrolls_my_drawings() -> void:
	var scroll: ScrollContainer = scroll_of("Home/ListScroll")
	await drag_up(row(1), 200.0)
	check(scroll.scroll_vertical > 100, "a finger that starts on a drawing scrolls the list (got %d)" % scroll.scroll_vertical)
	await MpTestKit.at_rest(self, scroll)
	await tap(row(3))
	check(root.gui_get_focus_owner() == null, "a tap on a drawing leaves no ring (got %s)" % root.gui_get_focus_owner())


func a_controller_scrolls_my_drawings() -> void:
	var scroll: ScrollContainer = scroll_of("Home/ListScroll")
	scroll.scroll_vertical = 0
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await wait_frames(2)
	check(root.gui_get_focus_owner() is Button, "the first press highlights a button (got %s)" % root.gui_get_focus_owner())
	for i: int in DRAWINGS:
		await press_button(JOY_BUTTON_DPAD_DOWN)
		await wait_frames(1)
		check(root.gui_get_focus_owner() == row(i), "down goes to drawing %d (got %s)" % [i, root.gui_get_focus_owner()])
		check(scroll.get_global_rect().grow(1.0).encloses(row(i).get_global_rect()), "and it can be seen (%s in %s)" % [row(i).get_global_rect(), scroll.get_global_rect()])
	# News about a drawing makes the rows anew: the highlight stays where it was.
	var on: String = root.gui_get_focus_owner().name
	s.queue.drawings[0]["status"] = DrawingQueue.SENT
	s._paint_list()
	await wait_frames(2)
	check(root.gui_get_focus_owner() != null and root.gui_get_focus_owner().name == on, "the highlight stays on the drawing when its news comes (got %s)" % root.gui_get_focus_owner())
	for i: int in DRAWINGS:
		await press_button(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() is Button, "up comes back to the buttons (got %s)" % root.gui_get_focus_owner())


func a_finger_on_a_choice_scrolls_the_form(photo: PackedByteArray) -> void:
	s.use_photo(photo)
	await wait_frames(2)
	s._start_form()
	await wait_frames(3)
	var form: ScrollContainer = scroll_of("Form")
	var on: Button = s.choice_buttons("Type")[2]
	await drag_up(on, 200.0)
	check(form.scroll_vertical > 60, "a finger that starts on a choice scrolls the form (got %d)" % form.scroll_vertical)
	check(s.choice("Type").is_empty(), "and picks nothing on the way (got %s)" % s.choice("Type"))
	await MpTestKit.at_rest(self, form)
	form.scroll_vertical = 0
	await wait_frames(2)
	await tap(on)
	check(on.button_pressed, "a tap still picks it")


func drag_up(on: Control, far: float) -> void:
	var from: Vector2 = centre_of(on)
	var down := InputEventScreenTouch.new()
	down.position = from
	down.pressed = true
	await send(down)
	for k: int in 10:
		var move := InputEventScreenDrag.new()
		move.relative = Vector2(0.0, -far / 10.0)
		move.position = from + move.relative * float(k + 1)
		await send(move)
	var up := InputEventScreenTouch.new()
	up.position = from - Vector2(0.0, far)
	await send(up)
	await wait_frames(2)
