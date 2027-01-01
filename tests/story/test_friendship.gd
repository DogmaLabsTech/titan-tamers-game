extends ChapterKit
## Only the titan that came along gets the walk and the hello. No steps for a jump or a rest.


func run() -> void:
	var settings := GameSettings.new()
	GameAudio.of(root).settings = settings
	settings.walk_with_titan = false
	StoryPlace.force_on = true
	var fighters: Array = team(2, 12)
	fighters[0].id = "cinderpup"
	if not await open_story("friendship-walk", 2, fighters):
		return
	var walker: Tamer = screen().tamer()
	var f: Fighter = party().fighters[0]
	screen().camera().set_style(FollowCamera.HIGH)
	await stand(Vector3(0, 0, 10))
	Input.action_press(StoryControls.UP)
	await steps(30)
	Input.action_release(StoryControls.UP)
	await steps(20)
	check(walker.buddy == null and f.friendship == 0, "no walking credit with the switch off")
	settings.walk_with_titan = true
	await steps(10)
	var buddy: Buddy = walker.buddy
	await stand(Vector3(0, 0, 10))
	await steps(40)
	check(f.friendship == 0, "no steps for standing still or jumping there")
	walker.turn_to(buddy.global_position)
	await steps(42)
	check(story().talk_button.visible and buddy.can_greet(), "ready to say hello")
	await tap(story().talk_button)
	await steps(5)
	check(f.friendship == Fighter.HELLO and is_zero_approx(buddy.figure.rotation.y), "a first hello still hops without turning")
	await steps(32)
	await press_button(JOY_BUTTON_START)
	var menu := screen().get_node("PauseMenu") as PauseMenu
	check(saved().fighters[0].friendship == Fighter.HELLO, "even a hello standing still is kept")
	menu.go_to_tab("Team")
	await create_timer(0.5).timeout
	var page := menu.stack[-1] as PauseTeam
	var hearts := page.row(0).face.get_node("Hearts") as FriendshipHearts
	check(hearts.count == 0 and not page._friend.visible, "five empty places, no badge")
	check(hearts.mouse_filter == Control.MOUSE_FILTER_IGNORE, "a heart never takes a tap")
	await press_button(JOY_BUTTON_START)
	await steps(16)
	f.friendship = 4 * Fighter.PER_HEART - Fighter.HELLO
	await stand(Vector3(0, 0, 10))
	Input.action_press(StoryControls.UP)
	await steps(82)
	Input.action_release(StoryControls.UP)
	await steps(40)
	var gap: Vector3 = buddy.global_position - walker.global_position
	check(gap.x > 1.0 and absf(gap.z) < 0.4, "beside the tamer on a clear path (%s)" % gap)
	var walked: int = f.friendship - (4 * Fighter.PER_HEART - Fighter.HELLO)
	check(walked >= 4 and walked <= 9 and party().fighters[1].friendship == 0, "metres only for the lead (%d)" % walked)
	walker.turn_to(buddy.global_position)
	await steps(42)
	await press_key(KEY_ENTER)
	await steps(7)
	check(f.hearts() == 4 and absf(buddy.figure.rotation.y) > 0.1, "the fourth heart brings a turn in the air")
	check(screen().has_node("StickerNote") and not walker.held, "a little note, free to play")
	check(saved().fighters[0].friendship == f.friendship, "the whole heart is saved at once")
	await steps(140)
	check(is_zero_approx(buddy.figure.rotation.y) and not screen().has_node("StickerNote"), "landed, note gone")
	settings.sticker_notes = false
	f.friendship = 5 * Fighter.PER_HEART - Fighter.HELLO
	await click(story().talk_button)
	await steps(12)
	check(f.hearts() == 5 and not screen().has_node("StickerNote"), "notes off stays quiet")
	await press_button(JOY_BUTTON_START)
	menu.go_to_tab("Team")
	await create_timer(0.5).timeout
	page = menu.stack[-1] as PauseTeam
	check(page._friend.visible and (page.row(0).face.get_node("Hearts") as FriendshipHearts).count == 5, "the name and card both show it")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(not page._friend.visible, "the next name has no heart")
	await press_button(JOY_BUTTON_START)
	await steps(10)
	StoryPlace.force_on = false
	clear()
	finish()
