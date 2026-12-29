extends ChapterKit
## The first titan on a walk, a run and a bike ride, with a corner on the way. The old save has
## only the team's usual fields. Talk, healing and a change at the front, then a door and a fight.

var walker: Tamer
var buddy: Buddy
var heard: Array[String] = []


func run() -> void:
	GameAudio.of(root).settings = GameSettings.new()
	var fighters: Array = team(3, 12)
	fighters[0].id = "cinderpup"
	fighters[1].id = "bubbo"
	fighters[2].id = "crownadon"
	if not await open_story("buddy", 2, fighters):
		return
	await steps(6)
	walker = screen().tamer()
	buddy = walker.buddy
	check(buddy != null and buddy.visible, "the lead titan is outdoors")
	if buddy == null:
		return
	check(buddy.figure.model.titan_id == "cinderpup", "the first titan's own model")
	check(buddy.find_children("*", "CollisionObject3D", true, false).is_empty(), "nothing to get stuck on")
	check(buddy.figure.contact == null and has_patch(), "a shared soft shadow underfoot")
	for part: Node in buddy.find_children("*", "GeometryInstance3D", true, false):
		check((part as GeometryInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "no cast shadow on " + part.name)
	GameAudio.of(root).sound_played.connect(func(sound: String) -> void: heard.append(sound))
	await turn_and_talk()
	await sign_first()
	await follow_the_trail()
	await blocked_trail()
	await carried_by_the_wind()
	await worn_out()
	await ride()
	await change_the_lead()
	await through_the_door()
	await out_of_sight()
	clear()
	finish()


func has_patch() -> bool:
	var patches := screen().get_node("World/GroundMarks/SoftPatches") as SoftPatches
	for i: int in patches.count:
		if patches.spot_of(i).origin.distance_to(buddy.global_position) < 0.1:
			return true
	return false


func turn_and_talk() -> void:
	check(not buddy.can_greet(), "facing away does not offer Talk")
	Input.action_press(StoryControls.DOWN)
	await steps(5)
	Input.action_release(StoryControls.DOWN)
	await steps(40)
	check(story().talk_button.visible and story().near.is_empty(), "turning round offers Talk")
	await tap(story().talk_button)
	await steps(5)
	check(buddy.figure.position.y > 0.05 and heard.has("cries/cinderpup"), "a hop and its own cry")
	check(not story().busy() and not walker.held, "no talking box or hold")
	await steps(25)
	check(is_zero_approx(buddy.figure.position.y), "the titan lands")
	await press_button(JOY_BUTTON_A)
	check(heard.count("cries/cinderpup") == 2, "the controller greets it too")


func sign_first() -> void:
	var travel: PlaceTravel = story().travel
	await stand(travel.sign_spot() + Vector3.RIGHT)
	walker.turn_to(buddy.global_position)
	await steps(25)
	check(buddy.can_greet() and travel.prompt.visible and not story().talk_button.visible, "the sign gets the button first")
	await press_button(JOY_BUTTON_A)
	await steps(3)
	check(travel.panel.visible and not buddy.visible, "A opens the sign's list of places")
	await press_button(JOY_BUTTON_B)
	await steps(5)
	check(not travel.panel.visible and buddy.visible, "back from the list")


func follow_the_trail() -> void:
	await stand(Vector3(0.0, 0.0, 8.0))
	screen().camera().set_style(FollowCamera.HIGH)
	Input.action_press(StoryControls.WALK_SLOW)
	Input.action_press(StoryControls.UP)
	await steps(50)
	check(buddy.figure.walking and buddy.figure.model.animation_player().current_animation == "walk", "the model walks")
	Input.action_release(StoryControls.WALK_SLOW)
	var trail: PackedVector3Array = []
	for i: int in 80:
		if i == 40:
			Input.action_release(StoryControls.UP)
			Input.action_press(StoryControls.RIGHT)
		await physics_frame
		trail.append(walker.global_position)
		if i < 35:
			continue
		var closest: float = INF
		for at: Vector3 in trail:
			closest = minf(closest, buddy.global_position.distance_to(at))
		check(closest < 0.09, "round a corner on the trail (gap %.3f)" % closest)
	Input.action_release(StoryControls.RIGHT)
	var gap: float = walker.global_position.distance_to(buddy.global_position)
	check(gap > 1.0 and gap < 2.5, "keeps up at a run (%.2f m)" % gap)
	await steps(60)
	var yaw: float = buddy.rotation.y
	await steps(70)
	check(absf(angle_difference(yaw, buddy.rotation.y)) > 0.2, "looks around")
	await steps(140)
	check(not buddy.figure.walking and buddy.figure.model.animation_player().current_animation == "idle", "settles into idle")


func blocked_trail() -> void:
	await stand(Vector3(0.0, 0.0, 9.0))
	var wall := StaticBody3D.new()
	var block := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(2.0, 1.0, 0.1)
	block.shape = box
	wall.add_child(block)
	wall.position = Vector3(0.0, 0.5, 9.7)
	screen().get_node("World").add_child(wall)
	await steps(2)
	var hidden: bool = false
	Input.action_press(StoryControls.UP)
	for i: int in 75:
		await physics_frame
		if not buddy.visible:
			hidden = true
		elif not hidden:
			check(buddy.position.z > wall.position.z, "no walking through a closed path")
	Input.action_release(StoryControls.UP)
	check(hidden and buddy.visible and buddy.position.z < wall.position.z, "comes back by the tamer after a blocked path")
	wall.queue_free()


func carried_by_the_wind() -> void:
	await stand(Vector3(0.0, 0.0, 6.0))
	walker.held = true
	walker.carried_to = walker.global_position + Vector3.UP * 2.0
	await steps(4)
	check(not buddy.visible, "the wind carries only the tamer")
	walker.carried_to = null
	walker.held = false
	await steps(3)
	check(not buddy.visible, "the titan waits for the landing")
	await steps(60)
	check(buddy.visible and absf(buddy.global_position.y) < 0.05, "back on the ground after the drop")
	check(buddy.global_position.distance_to(walker.global_position) > 1.0, "clear of the tamer after landing")


func worn_out() -> void:
	await stand(Vector3(0.0, 0.0, 8.0))
	var lead: Fighter = party().fighters[0]
	lead.hurt = lead.max_hp() - 1
	await steps(5)
	check(buddy.tired and buddy._gaze.nod > 0.1, "at one health its head goes down")
	lead.take(1)
	var at: Vector3 = buddy.global_position
	Input.action_press(StoryControls.UP)
	await steps(30)
	var went: float = buddy.global_position.distance_to(at)
	check(buddy.tired and buddy.figure.walking and went < 1.0, "worn out, it still follows slowly (%.3f m)" % went)
	party().heal_all()
	at = buddy.global_position
	await steps(30)
	Input.action_release(StoryControls.UP)
	check(not buddy.tired and is_zero_approx(buddy._gaze.nod) and buddy.global_position.distance_to(at) > 1.5, "healed, it perks up and catches up")


func ride() -> void:
	await stand(Vector3(0.0, 0.0, 10.0))
	await press_key(KEY_B)
	await steps(42)
	Input.action_press(StoryControls.UP)
	await steps(55)
	check(walker.is_riding() and walker.ground_speed() > 6.0, "riding at speed")
	check(buddy.visible and buddy.figure.walking and buddy.global_position.distance_to(walker.global_position) < 3.0, "the titan keeps up with the bike")
	await steps(35)
	Input.action_release(StoryControls.UP)
	if story().box.is_open():
		check(not buddy.visible, "a first-time tip has the tamer")
		await talk_through("the walking tip")
	await stand(Vector3(10.0, 0.0, 14.0), -PI / 2.0)
	check(buddy.global_position.distance_to(walker.global_position) < 2.0, "a jump puts the titan back with the tamer")
	Input.action_press(StoryControls.RIGHT)
	await steps(44)
	Input.action_release(StoryControls.RIGHT)
	var marks := screen().get_node("World/GroundMarks") as GroundMarks
	check(marks.live_marks().any(func(mark: Dictionary) -> bool: return mark.shape == GroundMarks.PAW), "little prints on the grass")


func change_the_lead() -> void:
	await steps(42)
	var small: float = buddy.figure.height
	await press_button(JOY_BUTTON_START)
	var menu := screen().get_node("PauseMenu") as PauseMenu
	menu.go_to_tab("Team")
	await create_timer(0.5).timeout
	for button: JoyButton in [JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_A, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_A, JOY_BUTTON_START]:
		await press_button(button)
	await steps(5)
	var marks := screen().get_node("World/GroundMarks") as GroundMarks
	check(buddy.figure.model.titan_id == "bubbo" and marks.puffs_alive() > 0, "moving Bubbo to the front brings a puff")
	check(buddy.figure.position.y > 0.1 and has_patch(), "a fish glides over its shadow")
	party().fighters[0].hurt = 999
	await steps(20)
	check(buddy.figure.model.rotation.x > 0.2, "even the fish can bow its head")
	party().heal_all()
	party().swap(0, 2)
	await steps(3)
	check(buddy.figure.height > small and buddy.figure.height < LandTitan.height_of(party().fighters[0].species), "a giant is bigger but fits by the tamer")


func through_the_door() -> void:
	var doors := story().doors
	var shop: int = doors.houses.buildings.find("shop")
	var step: Array = doors.step_out_of(shop)
	var out: Vector3 = doors.houses.door_of(shop)[1]
	screen().camera().set_style("a")
	await stand(step[0] + out * 2.6, float(step[1]) + PI)
	screen().camera().snap()
	await steps(6)
	Input.action_press(StoryControls.UP)
	await until(func() -> bool: return doors.trip == BuildingDoors.Trip.COMING_IN, "walking in", 150)
	Input.action_release(StoryControls.UP)
	check(not buddy.visible and not walker.held, "the titan disappears as the room comes into view")
	await until(func() -> bool: return doors.trip == BuildingDoors.Trip.INSIDE, "the room", 90)
	check(not buddy.visible and buddy._trail.is_empty(), "no street trail indoors")
	await talk_through("the shop tip")
	Input.action_press(StoryControls.DOWN)
	await until(func() -> bool: return doors.trip == BuildingDoors.Trip.COMING_OUT, "walking out", 150)
	var at: Vector3 = walker.global_position
	var hidden: bool = true
	for i: int in 90:
		if doors.trip == BuildingDoors.Trip.OUTSIDE:
			break
		hidden = hidden and not buddy.visible
		await steps(1)
	check(hidden and not walker.held and doors.trip == BuildingDoors.Trip.OUTSIDE, "the room goes away before the titan returns")
	await steps(24)
	Input.action_release(StoryControls.DOWN)
	check(buddy.visible and (buddy.global_position - at).dot(out) >= -0.1, "back on the new trail outside the door")
	check(buddy.global_position.distance_to(walker.global_position) < 2.5, "still with the tamer")


func out_of_sight() -> void:
	story()._hold()
	await steps(2)
	check(not buddy.visible, "the story has the tamer")
	story()._release()
	await steps(2)
	check(buddy.visible, "free to walk again")
	var doors: BuildingDoors = story().doors
	doors.start_inside("shop", BuildingDoors.room_arrival("shop"), 0.0)
	await steps(3)
	check(walker.indoors and not buddy.is_visible_in_tree(), "the titan stays outside")
	walker.back_to_start()
	await steps(6)
	check(buddy.is_visible_in_tree(), "outdoors again")
	life().start_trainer("buddy-test", "Puddle", [["bubbo", 3]], 1)
	await steps(2)
	check(fight() != null and not buddy.is_visible_in_tree(), "only the fight shows the titan")
