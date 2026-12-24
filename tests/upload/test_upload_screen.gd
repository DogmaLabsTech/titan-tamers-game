extends GameTest
## The Upload a Titan screen, end to end against the fake home server (made-up pictures only):
## pick a picture, Use this, fill the form and Send, once by finger, once by mouse and once by
## controller only; a missed answer gets "Pick one!"; the drawing shows in My Drawings as waiting,
## then sent; the daily limit reads "more tomorrow"; the choices are big and fit 4:3 and 16:9;
## Back (button, Escape, B) returns to the menu from every view.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
const MIN_CHOICE: Vector2 = Vector2(160.0, 110.0)

var router: GameRouter
var server: FakeHomeServer
var folder: String
## The pass count just before an action that starts a sending pass.
var mark: int = 0


func run() -> void:
	router = GameRouter.of(root)
	folder = "user://test-upload-screen-%d/" % randi()
	server = FakeHomeServer.new()
	root.add_child(server)
	UploadScreen.queue_dir = folder
	UploadScreen.server_url = server.start()
	await router.go(GameRouter.MENU)
	await settle()
	await open_upload()
	check_home()
	check_picture_sources()
	await pick_after_camera_and_empty_pick()
	await send_by_finger()
	await send_by_mouse_while_away()
	await send_by_controller()
	await daily_limit_says_tomorrow()
	for size: Vector2i in SIZES:
		await check_layout(size)
	root.size = BASE_SIZE
	await back_from_every_view()
	await thumbnails_are_kept()
	await list_is_kept_when_nothing_changed()
	await snap_after_leaving_camera_is_ignored()
	await back_while_sending_still_records_it()
	await controller_after_touch_highlights_any_view()
	await old_snap_after_reopening_is_ignored()
	await good_pick_clears_old_note()
	server.stop()
	_remove_folder(folder)
	await kept_here_without_a_server()


## The public game has no home server: nothing on the screen says that a drawing will be sent.
func kept_here_without_a_server() -> void:
	folder = "user://test-upload-here-%d/" % randi()
	UploadScreen.queue_dir = folder
	UploadScreen.server_url = ""
	await router.go(GameRouter.MENU)
	await settle()
	await open_upload()
	check(screen().button("Form/FormBox/SendButton").text == "Keep it!", "no server: the button keeps the drawing")
	await fill_and_send("mouse", "Water", "Blob", "Big")
	await pass_after(mark)
	check(_row_status(0) == "Kept here", "no server: the drawing stays here (got '%s')" % _row_status(0))
	check((screen().node("Home/Note") as Label).text == "Saved! Your drawing stays on this device.", "no server: the note says so")
	check((screen().node("Home/Status") as Label).text.is_empty(), "no server: nothing about a home computer")
	await router.go(GameRouter.MENU)
	await settle()
	_remove_folder(folder)


func screen() -> UploadScreen:
	return current_scene as UploadScreen


func open_upload() -> void:
	await router.go("upload")
	await settle()
	await pass_after(0)


## Waits until the screen has finished more than `count` sending passes.
func pass_after(count: int) -> void:
	var done: bool = await until(func() -> bool: return screen() != null and screen().passes > count)
	check(done, "a sending pass finished in time")


## Waits until `ready` says true, at most 30 seconds (by the clock: a count of frames is short on a fast computer).
func until(ready: Callable) -> bool:
	var end: int = Time.get_ticks_msec() + 30000
	while not ready.call():
		if Time.get_ticks_msec() > end:
			return false
		await process_frame
	return true


func made_up_photo() -> PackedByteArray:
	var img := Image.create_empty(900, 700, false, Image.FORMAT_RGB8)
	img.fill(Color(1.0, 0.95, 0.85))
	img.fill_rect(Rect2i(200, 150, 500, 400), Color(0.3, 0.5, 0.9))
	return img.save_jpg_to_buffer(0.9)


func check_home() -> void:
	check(screen() != null and screen().view == "Home", "Upload a Titan opens on its home view")
	check(screen().button("Home/Actions/PickButton").visible, "the PC can pick a picture file")
	screen()._refresh_sources()
	var take: bool = UploadScreen.sources(CameraSnap.available(), true, false)["take"]
	check(screen().button("Home/Actions/TakeButton").visible == take, "Take a picture shows only when this PC has a camera")
	check((screen().node("Home/ListScroll/List/Empty") as Label).visible, "an empty list says drawings will show up")
	check((screen().node("Home/Status") as Label).text == "You can send 5 more today", "the server's count shows (got '%s')" % (screen().node("Home/Status") as Label).text)


## Brings a control into view in the form's scroll box, then taps or clicks it.
func press(control: Control, how: String) -> void:
	var scroll: ScrollContainer = control.get_parent() as ScrollContainer
	var up: Node = control
	while up != null and not up is ScrollContainer:
		up = up.get_parent()
	scroll = up as ScrollContainer
	if scroll != null:
		scroll.ensure_control_visible(control)
		await wait_frames(3)
	if how == "finger":
		await tap(control)
	else:
		await click(control)
	await wait_frames(2)


func fill_and_send(how: String, type: String, body: String, size: String) -> void:
	screen().picker.picked.emit(made_up_photo())
	await wait_frames(2)
	check(screen().view == "Confirm", "%s: the picked picture shows big" % how)
	await press(screen().button("Confirm/ConfirmActions/UseButton"), how)
	check(screen().view == "Form", "%s: Use this opens the form" % how)
	await press(screen().button("Form/FormBox/SendButton"), how)
	check(screen().view == "Form" and (screen().node("Form/FormBox/Top/NameSection/Hint") as Label).visible, "%s: Send with no name asks gently for one" % how)
	await press(screen().button("Form/FormBox/Top/NameSection/NameRow/DiceButton"), how)
	check(not screen().name_edit().text.is_empty(), "%s: Pick for me fills the name" % how)
	await press(screen().button("Form/FormBox/SendButton"), how)
	check(screen().view == "Form" and (screen().node("Form/FormBox/TypeSection/Hint") as Label).visible, "%s: a missed type says Pick one!" % how)
	await press(screen().button("Form/FormBox/TypeSection/Choices/Type" + type), how)
	await press(screen().button("Form/FormBox/BodySection/Choices/Body" + body), how)
	await press(screen().button("Form/FormBox/SizeSection/Choices/Size" + size), how)
	check(screen().choice("Type") == type.to_lower() and screen().choice("Size") == size.to_lower(), "%s: the picked choices hold (%s %s)" % [how, screen().choice("Type"), screen().choice("Size")])
	screen().move_edits()[0].text = "Zorb Zap"
	mark = screen().passes
	await press(screen().button("Form/FormBox/SendButton"), how)
	check(screen().view == "Home", "%s: Send goes back to My Drawings" % how)
	check((screen().node("Home/Note") as Label).text.begins_with("Saved!"), "%s: it says Saved!" % how)


func send_by_finger() -> void:
	await fill_and_send("finger", "Storm", "Serpent", "Big")
	await pass_after(mark)
	check(server.received.size() == 1, "finger: the home server got the drawing")
	if server.received.size() == 1:
		var form: Dictionary = server.received[0]["form"]
		check(form["type"] == "storm" and form["body"] == "serpent" and form["size"] == "big" and form["moves"] == ["Zorb Zap"], "finger: it got what was picked (%s)" % form)
	check(_row_status(0) == "Sent!", "finger: My Drawings shows it Sent! (got '%s')" % _row_status(0))


func send_by_mouse_while_away() -> void:
	server.stop()
	screen().sender.client.base_url = FakeHomeServer.AWAY
	await fill_and_send("mouse", "Fire", "Blob", "Small")
	await pass_after(mark)
	check(_row_status(0) == "Waiting to send", "mouse, server away: the drawing waits (got '%s')" % _row_status(0))
	check((screen().node("Home/Status") as Label).text.contains("when it's on"), "the status says it goes when the home computer is on")
	check(screen().get_node("RetryTimer").time_left > 0.0, "it will try again by itself")
	UploadScreen.server_url = server.start()
	screen().sender.client.base_url = UploadScreen.server_url
	mark = screen().passes
	screen().kick()
	await pass_after(mark)
	check(_row_status(0) == "Sent!", "server back: the waiting drawing goes (got '%s')" % _row_status(0))


func _press_until_focused(direction: JoyButton, wanted: Callable, limit: int = 12) -> bool:
	for i: int in limit:
		var owner: Control = root.gui_get_focus_owner()
		if owner != null and wanted.call(owner):
			return true
		await press_button(direction)
		await wait_frames(2)
	var last: Control = root.gui_get_focus_owner()
	return last != null and wanted.call(last)


func _in_section(section: String) -> Callable:
	return func(c: Control) -> bool: return c is Button and c.get_parent().get_parent().name == section + "Section"


func send_by_controller() -> void:
	var before: int = server.received.size()
	await press_button(JOY_BUTTON_DPAD_DOWN) # the first press only shows the highlight
	screen().picker.picked.emit(made_up_photo())
	await wait_frames(3)
	check(root.gui_get_focus_owner() == screen().button("Confirm/ConfirmActions/UseButton"), "controller: Use this has the highlight (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_A)
	await wait_frames(3)
	check(screen().view == "Form", "controller: A on Use this opens the form")
	check(root.gui_get_focus_owner() == screen().button("Form/FormBox/Top/NameSection/NameRow/DiceButton"), "controller: Pick for me has the highlight (no typing needed)")
	await press_button(JOY_BUTTON_A)
	check(not screen().name_edit().text.is_empty(), "controller: A on Pick for me fills the name")
	for section: String in ["Type", "Body", "Size"]:
		var found: bool = await _press_until_focused(JOY_BUTTON_DPAD_DOWN, _in_section(section))
		check(found, "controller: the d-pad reaches %s" % section)
		await press_button(JOY_BUTTON_DPAD_RIGHT)
		await press_button(JOY_BUTTON_A)
		check(not screen().choice(section).is_empty(), "controller: A picks a %s" % section)
	var send: Button = screen().button("Form/FormBox/SendButton")
	var reached: bool = await _press_until_focused(JOY_BUTTON_DPAD_DOWN, func(c: Control) -> bool: return c == send)
	check(reached, "controller: the d-pad reaches Send!")
	mark = screen().passes
	await press_button(JOY_BUTTON_A)
	check(screen().view == "Home", "controller: A on Send! keeps the drawing")
	await pass_after(mark)
	check(server.received.size() == before + 1, "controller: the home server got it")
	await tap(screen().get_node("Title") as Control) # back to touch for the rest


func daily_limit_says_tomorrow() -> void:
	server.used_today = server.daily_cap
	await router.back()
	await settle()
	await open_upload()
	screen().picker.picked.emit(made_up_photo())
	await wait_frames(2)
	await press(screen().button("Confirm/ConfirmActions/UseButton"), "finger")
	screen().name_edit().text = "Zorbtomorrow"
	await press(screen().button("Form/FormBox/TypeSection/Choices/TypeCosmic"), "finger")
	await press(screen().button("Form/FormBox/BodySection/Choices/BodyWisp"), "finger")
	await press(screen().button("Form/FormBox/SizeSection/Choices/SizeMedium"), "finger")
	mark = screen().passes
	await press(screen().button("Form/FormBox/SendButton"), "finger")
	await pass_after(mark)
	check((screen().node("Home/Status") as Label).text == "You can send more tomorrow!", "the daily limit reads more tomorrow (got '%s')" % (screen().node("Home/Status") as Label).text)
	check(_row_status(0) == "Sends tomorrow", "the new drawing sends tomorrow (got '%s')" % _row_status(0))
	server.used_today = 0
	mark = screen().passes
	screen().kick()
	await pass_after(mark)
	check(_row_status(0) == "Sent!", "the next day it goes")


func _row_status(i: int) -> String:
	var rows: Array[Node] = screen().node("Home/ListScroll/List").get_children().filter(func(n: Node) -> bool: return n.name.begins_with("Drawing_") and not n.is_queued_for_deletion())
	if i >= rows.size():
		return "<no row>"
	return (rows[i].find_child("Status", true, false) as Label).text


func check_layout(size: Vector2i) -> void:
	root.size = size
	screen().picker.picked.emit(made_up_photo())
	await wait_frames(2)
	screen().button("Confirm/ConfirmActions/UseButton").pressed.emit()
	await wait_frames(4)
	var width: float = screen().get_viewport_rect().size.x
	for section: String in ["Type", "Body", "Size"]:
		for b: Button in screen().choice_buttons(section):
			check(b.size.x >= MIN_CHOICE.x and b.size.y >= MIN_CHOICE.y, "%s: %s is big enough (%s)" % [size, b.name, b.size])
			var r: Rect2 = b.get_global_rect()
			check(r.position.x >= 0.0 and r.end.x <= width, "%s: %s fits across the screen" % [size, b.name])
			var text_width: float = b.get_theme_font("font").get_string_size(b.text, HORIZONTAL_ALIGNMENT_LEFT, -1, b.get_theme_font_size("font_size")).x
			check(text_width <= b.size.x - 16.0, "%s: the words on %s fit" % [size, b.name])
	var send: Button = screen().button("Form/FormBox/SendButton")
	check(send.get_global_rect().end.x <= width, "%s: Send! fits" % size)
	await router.back()
	await settle()
	await open_upload()


func back_from_every_view() -> void:
	# Back button from Home (by finger)
	await tap(screen().find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Control)
	await settle()
	check(router.current == GameRouter.MENU, "Back from Upload returns to the menu")
	# Escape from the form
	await open_upload()
	screen().picker.picked.emit(made_up_photo())
	await wait_frames(2)
	screen().button("Confirm/ConfirmActions/UseButton").pressed.emit()
	await wait_frames(2)
	await press_key(KEY_BACKSPACE)
	await settle()
	check(router.current == "upload" and screen().view == "Form", "Backspace in the form stays (someone may be typing)")
	await press_key(KEY_ESCAPE)
	await settle()
	check(router.current == GameRouter.MENU, "Escape from the form returns to the menu")
	# B from the big picture
	await open_upload()
	screen().picker.picked.emit(made_up_photo())
	await wait_frames(2)
	await press_button(JOY_BUTTON_B)
	await settle()
	check(router.current == GameRouter.MENU, "B from the big picture returns to the menu")


func _remove_folder(path: String) -> void:
	for sub: String in DirAccess.get_directories_at(path):
		_remove_folder(path + sub + "/")
	for file: String in DirAccess.get_files_at(path):
		DirAccess.remove_absolute(path + file)
	DirAccess.remove_absolute(path)


## A tablet always offers Take a picture (its camera shows up after it asks); every device offers
## at least one way to get a picture.
func check_picture_sources() -> void:
	check(UploadScreen.sources(false, false, true) == {"take": true, "pick": false}, "an iPad with its camera not found yet still shows Take")
	check(UploadScreen.sources(false, false, false)["take"], "with nothing found, Take still shows (never no way at all)")
	check(UploadScreen.sources(false, true, false) == {"take": false, "pick": true}, "a PC without a camera shows only Pick")
	check(UploadScreen.sources(true, true, false) == {"take": true, "pick": true}, "a PC with a camera shows both")


## After a camera picture, a picked file's Try again opens the file picker (not the camera); a
## picked file that is not a picture says so.
func pick_after_camera_and_empty_pick() -> void:
	screen()._from_camera = true
	screen().picker.picked.emit(made_up_photo())
	await wait_frames(2)
	check(not screen()._from_camera, "a picked file is not a camera picture")
	await router.back()
	await settle()
	await open_upload()
	screen().picker.picked.emit(PackedByteArray())
	await wait_frames(2)
	check(screen().view == "Home" and (screen().node("Home/Note") as Label).text.begins_with("Hmm"), "a pick that could not be read says so kindly")


## My Drawings keeps each thumbnail once made: a repaint does not read the photos again.
func thumbnails_are_kept() -> void:
	await open_upload()
	var first: Dictionary = screen().queue.drawings[screen().queue.drawings.size() - 1]
	check(screen()._thumbs.has(str(first["id"])), "the newest drawing's thumbnail was made")
	var path: String = screen().queue.photo_path(str(first["id"]))
	var kept: PackedByteArray = FileAccess.get_file_as_bytes(path)
	DirAccess.remove_absolute(path)
	screen()._paint_list()
	var row: Node = screen().node("Home/ListScroll/List").get_node("Drawing_" + str(first["id"]))
	check((row.find_child("Thumb", true, false) as TextureRect).texture != null, "a repaint uses the kept thumbnail")
	var f: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	f.store_buffer(kept)
	f.close()


func list_is_kept_when_nothing_changed() -> void:
	var list: Node = screen().node("Home/ListScroll/List")
	var row: Node = list.get_child(1)
	screen()._paint_list()
	check(list.get_child(1) == row, "a repaint with nothing new keeps the rows")
	screen().queue.drawings[screen().queue.drawings.size() - 1]["status"] = DrawingQueue.STUCK
	screen()._paint_list()
	check(list.get_child(1) != row, "a changed status repaints")
	screen().queue.drawings[screen().queue.drawings.size() - 1]["status"] = DrawingQueue.SENT


## A snap that finishes after the player left the camera does nothing (no note, no big picture).
func snap_after_leaving_camera_is_ignored() -> void:
	screen()._set_note("")
	screen().view = "Home"
	await screen()._snap()
	check(screen().view == "Home" and (screen().node("Home/Note") as Label).text.is_empty(), "a late snap is ignored")


## Send, then Back at once: the drawing still goes and is recorded as sent (the sender outlives
## the screen), so it is never sent twice; coming back finds the same sender.
func back_while_sending_still_records_it() -> void:
	await open_upload()
	var before: int = server.received.size()
	var sender_before: DrawingSender = screen().sender
	screen().picker.picked.emit(made_up_photo())
	await wait_frames(2)
	screen().button("Confirm/ConfirmActions/UseButton").pressed.emit()
	await wait_frames(2)
	screen().name_edit().text = "Zorbhurry"
	screen().button("Form/FormBox/TypeSection/Choices/TypeWater").button_pressed = true
	screen().button("Form/FormBox/BodySection/Choices/BodyBlob").button_pressed = true
	screen().button("Form/FormBox/SizeSection/Choices/SizeSmall").button_pressed = true
	screen().submit()
	var id: String = str(screen().queue.drawings[screen().queue.drawings.size() - 1]["id"])
	router.back()
	await until(func() -> bool: return server.received.size() > before and sender_before.queue.find(id).get("status") == DrawingQueue.SENT)
	await settle()
	check(router.current == GameRouter.MENU, "Back left the screen at once")
	check(server.received.size() == before + 1, "the drawing still reached the home server")
	var on_disk := DrawingQueue.new(folder)
	on_disk.load_list()
	check(on_disk.find(id).get("status") == DrawingQueue.SENT, "and it is saved as sent, so it never goes twice")
	await open_upload()
	check(screen().sender == sender_before, "coming back uses the same sender")


## Tapping to the big picture, then picking up the controller: the first press shows the
## highlight on Use this.
func controller_after_touch_highlights_any_view() -> void:
	await tap(screen().get_node("Title") as Control)
	screen().picker.picked.emit(made_up_photo())
	await wait_frames(2)
	check(root.gui_get_focus_owner() == null, "after touch, no highlight on the big picture")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await wait_frames(2)
	check(root.gui_get_focus_owner() == screen().button("Confirm/ConfirmActions/UseButton"), "the first controller press highlights Use this (got %s)" % root.gui_get_focus_owner())
	await tap(screen().get_node("Title") as Control)
	screen()._show("Home")


## Snap!, then Not now and Take a picture again quickly: the first snap is not taken as a picture.
func old_snap_after_reopening_is_ignored() -> void:
	var cam: CameraSnap = screen().camera
	cam._viewport = SubViewport.new()
	cam.add_child(cam._viewport)
	screen()._set_note("")
	screen().view = "Camera"
	var snapping: Callable = func() -> void: await screen()._snap()
	snapping.call()
	screen()._close_camera()
	# opened again (as open_camera does on a device with a camera)
	cam._viewport = SubViewport.new()
	cam.add_child(cam._viewport)
	screen()._camera_session += 1
	screen().view = "Camera"
	RenderingServer.frame_post_draw.emit()
	await wait_frames(3)
	check(screen().view == "Camera" and (screen().node("Home/Note") as Label).text.is_empty(), "an old snap does nothing in the new camera opening")
	cam.stop()
	screen()._show("Home")


func good_pick_clears_old_note() -> void:
	screen().picker.picked.emit(PackedByteArray())
	await wait_frames(2)
	screen().picker.picked.emit(made_up_photo())
	await wait_frames(2)
	check((screen().node("Home/Note") as Label).text.is_empty(), "a picture that works clears the old 'didn't work' note")
	screen()._show("Home")
