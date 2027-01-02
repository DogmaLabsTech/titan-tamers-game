extends PlacesKit
## At Posy's desk, on a save of our own. The first guest came before postcards.

const OLD: String = '''{"version":1,"titans":[],"coins":10,"badges":["first"],"album":{"steps":80},
	"fighters":[{"uid":"top","id":"blazehound","level":25},{"uid":"b","id":"bubbo","level":4,"nickname":"Pip"}],
	"daycare":{"titans":[{"fighter":{"uid":"d","id":"driplet","level":4},"xp":220}]}}'''

var day: DaycareLife
var party: Party
var panel: DaycarePanel


func visit_or_walk() -> void:
	file = "user://tests/postcards-%d/save.json" % OS.get_process_id()
	write(OLD)
	router = GameRouter.of(root)
	await router.go("story")
	await settle()
	travel().go_now("shellport")
	day = screen().get_node("DaycareLife")
	party = day.party
	doors().start_inside("daycare", BuildingDoors.room_arrival("daycare"), 0.0)
	await steps(5)
	tamer().place_at((day.room.find_child("Counter", true, false) as Node3D).global_position)
	await steps(4)
	Weather.force(Weather.RAIN)
	(screen().get_node("World/DayCycle") as DayCycle).apply()
	await press_button(JOY_BUTTON_A)
	panel = day.panel
	check(panel != null and panel.buttons.size() == 1 and DaycareMail.on(party), "on to start, no empty book to open")
	check(not GameSave.read_file(file).daycare.has("postcards"), "looking writes nothing")
	await an_old_stay()
	await another_stay()
	await read_again()
	await off_and_on()
	await press_key(KEY_ESCAPE)
	await steps(3)
	check(day.panel == null and not paused, "the counter lets go")
	Weather.force("")
	six_kept()
	await router.go("menu")
	await settle()
	clear()


func an_old_stay() -> void:
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)
	check(panel.view == DaycarePanel.View.POSTCARD and root.gui_get_focus_owner() == panel.buttons[0], "the postcard has the highlight")
	var data: Dictionary = GameSave.read_file(file)
	check(data.daycare.titans.is_empty() and data.coins == 0 and data.fighters[-1].level == 5, "the titan is home on disk with the one level paid for")
	var card: Dictionary = data.daycare.postcards.recent[0]
	check(card.id == "driplet" and card.sky == Weather.RAIN, "the old shape and the rain at the door")
	check(card.lines.size() == 3 and card.lines[1].contains("220 XP"), "all the training, no guess at steps")
	check(panel.find_child("Picture", true, false).texture == HudArt.face(party.titans.get_titan("driplet")), "its own cut-out")
	panel.grow = day.grow
	await press_button(JOY_BUTTON_START)
	check(not panel.visible and day._scene != null and not paused, "Start goes on to the growth, without skipping it")
	await press_button(JOY_BUTTON_A)
	await until(func() -> bool: return panel.view == DaycarePanel.View.HOME, "the result follows the show")
	await press_key(KEY_ESCAPE)


func another_stay() -> void:
	party.album.counts["steps"] = 104
	check(Daycare.bring(party, "b").is_empty(), "Pip stays")
	party.album.counts["steps"] += 17
	check(Daycare.bring(party, "d").is_empty(), "and a friend")
	party.daycare.won_fight(party)
	party.daycare.walked(party, 30.0)
	day.fill()
	panel.show_beds()
	await steps(4)
	await click(panel.cards[0])
	party.save.read_only = true
	await click(panel.buttons[0])
	party.save.read_only = false
	check(panel.view == DaycarePanel.View.BEDS and panel.note.text == Daycare.NOT_SAVED, "a failed write gives no postcard")
	check(party.persist() == OK and GameSave.read_file(file).daycare.postcards.recent.size() == 1, "none slips into the next write")
	await tap(panel.cards[0])
	await tap(panel.buttons[0])
	var lines: Array = panel.last.postcard.lines
	check(lines[0] == "Pip blew bubbles for Posy." and lines[1] == "You took 17 steps.", "its name, type and the steps since it came")
	check(lines[2].contains("23 XP") and lines[3].contains("Splashfin"), "a win and a walk, and who else is here")
	await fits()
	await click(panel.find_child("Picture", true, false))
	check(panel.view == DaycarePanel.View.HOME, "a click on the picture goes on")
	await tap(panel.buttons[0])


func fits() -> void:
	for size: Vector2i in [Vector2i(1920, 1080), BASE_SIZE]:
		root.size = size
		await wait_frames(4)
		var area := Rect2(Vector2.ZERO, panel.size)
		for node: Node in panel.find_children("*", "Label", true, false):
			var label := node as Label
			if label.is_visible_in_tree():
				check(label.get_theme_font_size("font_size") >= 23 and area.encloses(label.get_global_rect()), "big enough and on screen at %s: %s" % [size, label.text])
		for b: Button in panel.buttons:
			check(area.encloses(b.get_global_rect()) and b.size.y >= 88, "room for %s at %s" % [b.name, size])


func read_again() -> void:
	await tap(panel.buttons[-1])
	check(panel.view == DaycarePanel.View.READ and panel.note.text == "Postcard 1 of 2", "newest first")
	await fits()
	await press_key(KEY_RIGHT)
	check(root.gui_get_focus_owner() == panel.buttons[1], "the highlight starts on Next card")
	await press_key(KEY_ENTER)
	check(root.gui_get_focus_owner() == panel.buttons[1], "and stays on Next card")
	check(panel.note.text == "Postcard 2 of 2" and panel.find_child("Line0", true, false).text.contains("Driplet"), "the old card has the name it had")
	await tap(panel.buttons[-1])
	check(not DaycareMail.on(party), "off by touch")
	await press_key(KEY_ESCAPE)


func off_and_on() -> void:
	await tap(panel.cards[0])
	await tap(panel.buttons[0])
	check(panel.view == DaycarePanel.View.HOME and DaycareMail.recent(party).size() == 2, "off gives the usual result straight away")
	await tap(panel.buttons[0])
	await click(panel.buttons[-1])
	await click(panel.buttons[-1])
	check(DaycareMail.on(party), "back on by mouse")
	await press_key(KEY_ESCAPE)
	for size: Vector2i in [Vector2i(1920, 1080), BASE_SIZE]:
		root.size = size
		await wait_frames(4)
		await any_press()


func any_press() -> void:
	for how: String in ["touch", "mouse", "key", "pad"]:
		check(Daycare.bring(party, "b").is_empty(), "another visit")
		panel.show_beds()
		await steps(4)
		await tap(panel.cards[0])
		await tap(panel.buttons[0])
		check(panel.view == DaycarePanel.View.POSTCARD and panel.last.postcard.lines[1].contains("rested"), "a visit without XP")
		match how:
			"touch": await tap(panel.find_child("Picture", true, false))
			"mouse": await click(panel.buttons[0])
			"key": await press_key(KEY_SPACE)
			"pad": await press_button(JOY_BUTTON_X)
		check(panel.view == DaycarePanel.View.HOME, "%s at %s goes on once" % [how, root.size])
		await press_key(KEY_ESCAPE)


func six_kept() -> void:
	for i: int in 7:
		Daycare.bring(party, "b")
		if i == 6:
			party.save.use_file(file)
			party = Party.open(party.save, party.titans)
			party.album.counts["steps"] += 1
		party.daycare.walked(party, (i + 1) * Daycare.METRES_AN_XP)
		Daycare.pick_up(party, "b")
	party.save.use_file(file)
	var again: Party = Party.open(party.save, party.titans)
	var mail: Array[Dictionary] = DaycareMail.recent(again)
	check(mail.size() == 6 and mail.front().lines[2].begins_with("7 XP") and mail.back().lines[1].begins_with("2 XP"), "the last six in order after opening again")
	check(mail.front().lines[1] == "You took 1 step.", "the starting count survives a restart too")
