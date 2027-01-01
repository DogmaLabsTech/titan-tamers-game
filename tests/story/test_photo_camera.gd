extends ChapterKit
## Take a photo while close enough to talk. The screen in a headless run gives no picture, so give the shutter one.

var menu: PauseMenu
var camera: FollowCamera
var reads: int = 0


func run() -> void:
	var folder: String = "user://tests/%s/" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	GameAudio.of(root).use_settings_file(folder + "photo-settings.json")
	GameAudio.of(root).settings.walk_with_titan = true
	Weather.force(Weather.RAIN)
	if not await open_story("camera", 2, team(1, 8)):
		return
	menu = screen().get_node("PauseMenu") as PauseMenu
	camera = screen().camera()
	await calm()
	var bramble: StoryFigure = story().figures["bramble"]
	await stand(bramble.global_position + Vector3(1.2, 0, 0), PI / 2.0)
	camera.snap()
	await steps(20)
	check(story().near == "bramble" and story().talk_button.is_visible_in_tree(), "Talk is there")
	check(menu.finder == null and not camera.taking_photos and not paused, "no camera frame while walking")
	await press_key(KEY_ESCAPE)
	await press_key(KEY_RIGHT)
	await press_key(KEY_UP)
	check(root.gui_get_focus_owner() == menu.camera_button, "the keys reach Camera")
	await press_key(KEY_ENTER)
	await wait_frames(5)
	var finder: PhotoCamera = menu.finder
	check(finder != null and paused and camera.can_process() and not root.disable_3d, "the view moves while play stands still")
	if finder == null:
		return
	check(not story().can_process() and not life().can_process() and not life().wild.can_process(), "no trainer, counter or wild meeting can start")
	check(not menu.sheet.visible and not story().talk_button.is_visible_in_tree(), "no menu or Talk over the view")
	var here: Vector3 = screen().tamer().global_position
	var trainer: StoryFigure = story().figures["puddle"]
	var home: Vector3 = trainer.global_position
	trainer.global_position = here + Vector3(1, 0, -2)
	var yaw: float = camera.rig.goes_to()
	await press_key(KEY_RIGHT)
	check(not is_equal_approx(yaw, camera.rig.goes_to()), "arrows turn the view")
	await press_key(KEY_E)
	check(camera.rig.zoom > 0.0, "the keyboard comes closer")
	await press_key(KEY_Q)
	await drag()
	check(not screen().stick().is_visible_in_tree() and not menu.button.visible, "a finger brings no walking stick or Pause")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	await press_button(JOY_BUTTON_Y)
	check(root.gui_get_focus_owner() == finder.take, "the shutter has the highlight again after a drag")
	check(not screen().tamer().is_riding() and menu.stack.size() == 1, "no bike, team or other page")
	camera.rig.look(PI / 2.0, 18.0)
	await steps(20)
	finder.read_picture = picture
	await press_button(JOY_BUTTON_A)
	var prints: Array[Dictionary] = PhotoBook.list_of(party().save)
	check(reads == 1 and prints.size() == 1, "one press, one read and one print")
	if prints.is_empty():
		return
	check(not screen().tamer().held and fight() == null and not story().box.is_open() and screen().tamer().global_position == here, "no trainer, talk, fight or step")
	trainer.global_position = home
	var print_data: Dictionary = prints[0]
	check(print_data.names.has("Bramble") and print_data.place == "Hearthfield" and print_data.weather == Weather.RAIN, "the person, town and shower (%s)" % print_data)
	await press_button(JOY_BUTTON_B)
	check(menu.finder == null and menu.is_open() and paused and not camera.can_process(), "Back brings the cards back")
	await press_key(KEY_ESCAPE)
	await steps(24)
	check(not paused and not root.disable_3d and story().talk_button.is_visible_in_tree(), "the walk and Talk come back")
	await subjects()
	await pages()
	Weather.force("")
	var dir: String = PhotoBook.folder(party().save)
	for name: String in DirAccess.get_files_at(dir):
		DirAccess.remove_absolute(dir.path_join(name))
	DirAccess.remove_absolute(dir)
	clear()
	finish()


func picture() -> Image:
	reads += 1
	check(is_zero_approx(menu.finder.modulate.a), "the frame is out of the print")
	return Image.create_empty(128, 96, false, Image.FORMAT_RGB8)


func drag() -> void:
	var yaw: float = camera.rig.goes_to()
	var touch := InputEventScreenTouch.new()
	touch.position = Vector2(800, 400)
	touch.pressed = true
	await send(touch)
	var slide := InputEventScreenDrag.new()
	slide.relative = Vector2(100, 0)
	slide.position = touch.position + slide.relative
	await send(slide)
	touch.pressed = false
	touch.position = slide.position
	await send(touch)
	check(not is_equal_approx(yaw, camera.rig.goes_to()), "a finger turns the view")


func subjects() -> void:
	await stand(Vector3(0, 0, 5))
	camera.snap()
	await steps(40)
	await tap_pause(menu.button)
	await tap(menu.camera_button)
	var finder: PhotoCamera = menu.finder
	check(finder != null, "Camera by touch")
	if finder == null:
		return
	finder.read_picture = picture
	var wild: WildLife = life().wild
	var one: Dictionary = wild.place_wanderer("bubbo", Vector2(1, 3))
	await wait_frames(10)
	var names: Array = finder.caption().names
	check(names.has("Bubbo") and names.has("Blazehound"), "a wanderer and the walking titan (%s)" % [names])
	check(names.front() == "Blazehound", "the nearer titan goes on the little print")
	one.node.hide()
	check(not finder.caption().names.has("Bubbo"), "a hidden titan is not named")
	one.node.show()
	one.node.global_position = camera.global_position + camera.global_basis.z * 4.0
	check(not finder.caption().names.has("Bubbo"), "nor one behind the camera")
	await tap(finder.take)
	check(reads == 2, "a tap takes one photo")
	await press_key(KEY_ESCAPE)
	check(menu.finder == null, "Escape leaves the viewfinder")


func pages() -> void:
	await click(menu.book_button)
	await wait_frames(8)
	var book := menu.stack[-1] as PausePhotos
	check(book != null and book.grid.visible, "a click opens the book")
	if book == null:
		return
	await tap(book.grid.get_child(1))
	check(book.big.visible and book.words.text.contains("Bramble"), "a tap opens the print big")
	await click(book.discard)
	check(book.no.visible and book.yes.visible, "both answers")
	await tap(book.no)
	check(book.big.visible and not book.no.visible and book.prints.size() == 2, "No keeps it")
	await tap(book.discard)
	await press_key(KEY_ESCAPE)
	check(book.big.visible and not book.no.visible, "Back keeps it too")
	await press_key(KEY_ENTER)
	check(root.gui_get_focus_owner() == book.no, "No has the highlight")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)
	check(book.grid.visible and book.prints.size() == 1, "Yes throws only that one away")
	await press_key(KEY_ESCAPE)
	var save: GameSave = party().save
	var small: Image = Image.create_empty(64, 48, false, Image.FORMAT_RGB8)
	for i: int in 23:
		check(PhotoBook.keep(save, small, {"place": "Shellport"}) == OK, "fill the book")
	await click(menu.camera_button)
	book = menu.stack[-1] as PausePhotos
	check(book != null and book.number.text.contains("full") and reads == 2, "a full book asks first and reads nothing")
	if book == null:
		return
	await press_key(KEY_DOWN)
	await wait_frames(8)
	book.first_focus().grab_focus()
	await press_key(KEY_DOWN)
	await press_key(KEY_DOWN)
	check(root.gui_get_focus_owner() == book.after, "down reaches the next page")
	await press_key(KEY_ENTER)
	check(book.picked == 6 and book.before.visible, "the next six")
	await tap(book.before)
	check(book.picked == 0, "back to the first six")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	check(menu.current == "Team", "the tabs lead out of the book")
	await wait_frames(15)
	await press_button(JOY_BUTTON_START)
	await wait_frames(25)
