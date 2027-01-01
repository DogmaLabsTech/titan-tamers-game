extends ChapterKit
## The first titan notices the weather, its tamer and the grass. Nothing has to wait for it.

var buddy: Buddy
var day: DayCycle
var walker: Tamer


func run() -> void:
	var audio: GameAudio = GameAudio.of(root)
	audio.settings = GameSettings.new()
	var fighters: Array = team(2, 12)
	fighters[0].id = "cinderpup"
	if not await open_story("buddy-feelings", 2, fighters):
		return
	walker = screen().tamer()
	buddy = walker.buddy
	day = screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	check(audio.settings.walk_with_titan and buddy != null, "an old save starts with the walking titan")
	if buddy == null:
		return
	await rests()
	await showers()
	await wet_feet()
	await grass()
	await talk()
	await stand(Vector3(0, 0, 8))
	screen().camera().snap()
	await steps(390)
	check(buddy._bubble.visible, "a picture before switching off")
	audio.settings.walk_with_titan = false
	await steps(3)
	check(walker.buddy == null and not is_instance_valid(buddy), "off takes the picture away with the titan")
	check(saved().has("unknown_field") and not saved().has("buddy") and not saved().has("walk_with_titan"), "nothing new to save")
	Weather.force("")
	clear()
	finish()


func sky(kind: String, at: float = 0.5) -> void:
	Weather.force(kind)
	day.time = at
	day.apply()


func rests() -> void:
	sky(Weather.CLEAR)
	await stand(Vector3(0, 0, 8))
	buddy._rest = 5.9
	await steps(45)
	check(buddy._bubble.picture == "heart" and buddy._legs.fold > 0.5, "sits by day")
	check(buddy._gaze.target.is_equal_approx(walker.global_position + Vector3.UP * 1.4), "looks up at the tamer")
	await steps(88)
	check(not buddy._bubble.visible and buddy._legs.fold > 0.5, "after two seconds the heart goes and the titan stays")
	Input.action_press(StoryControls.UP)
	await steps(4)
	Input.action_release(StoryControls.UP)
	check(buddy._doing.is_empty() and buddy._legs.fold == 0.0 and buddy._gaze.target == Vector3.INF, "gets up at once")
	sky(Weather.CLEAR, 0.0)
	await stand(Vector3(0, 0, 10))
	buddy._rest = 2.4
	await steps(40)
	check(buddy._bubble.picture == "z" and buddy._gaze.nod < -0.2, "at night it yawns sooner")
	await steps(80)
	check(buddy._legs.fold > 0.7 and buddy._gaze.nod > 0.2, "curls up with its head down")
	await press_button(JOY_BUTTON_X)
	await steps(2)
	check(buddy._doing.is_empty() and buddy._legs.fold == 0.0 and buddy._hop > 0.0, "Call comes first")
	await steps(30)


func showers() -> void:
	await stand(Vector3(0, 0, 8))
	sky(Weather.RAIN)
	await steps(6)
	check(buddy._doing.is_empty(), "no shake at the first drop")
	buddy._shake_in = 0.1
	await steps(15)
	check(buddy._bubble.picture == "drop" and buddy._bubble._steam and absf(buddy.figure.rotation.y) > 0.02, "a fire titan shakes and steams")
	check(buddy._shake_in > 20.0, "a long wait between shakes")
	sky(Weather.CLEAR)
	await steps(14)
	check(buddy._bubble._drops and buddy._doing == "dry" and absf(buddy._gaze.shake) > 0.1, "a bigger shake as the shower ends")
	await steps(125)
	check(not buddy._bubble.visible and buddy._doing.is_empty() and buddy._gaze.shake == 0.0, "only once")
	sky(Weather.SNOW)
	await stand(Vector3(0, 0, 10))
	buddy._rest = 1.4
	await steps(45)
	check(buddy._doing == "sniff" and buddy._gaze.nod > 0.3, "nose down in snow")
	await press_key(KEY_F)
	await steps(3)
	check(not buddy._bubble.visible and buddy._hop > 0.0 and buddy._gaze.nod == 0.0, "a call cuts the sniff short")
	await steps(36)
	await stand(Vector3(0, 0, 8))
	buddy._rest = 1.6
	await steps(4)
	check(buddy._doing.is_empty() and day.weather.kind == Weather.SNOW and day.time == 0.5, "one sniff, same snow and hour")


func wet_feet() -> void:
	var pool := Vector3(0, 0, 8.6)
	check(GroundMarks.puddle(pool, 1.0) and not GroundMarks.puddle(pool, 0.0), "a hollow on the path fills in rain")
	check(not GroundMarks.puddle(Vector3(0, 0, 7.0), 1.0), "dry land between puddles")
	sky(Weather.RAIN)
	screen().camera().set_style(FollowCamera.HIGH)
	await stand(Vector3(0, 0, 9.1))
	var hops: int = 0
	var up: bool = false
	Input.action_press(StoryControls.UP)
	for i: int in 64:
		await physics_frame
		var now: bool = buddy.figure.position.y > 0.02
		if now and not up:
			hops += 1
			check(buddy._bubble.picture == "drop" and buddy._hop == 0.0, "a puddle hop without a greeting")
		up = now
	Input.action_release(StoryControls.UP)
	check(hops == 1 and not up and not walker.held, "one hop on the run (%d)" % hops)
	check(wet_paws(), "wet prints on stone")
	await steps(205)
	check(not wet_paws(), "the wet prints have dried")


func wet_paws() -> bool:
	for mark: Dictionary in buddy._marks.live_marks():
		if mark.shape == GroundMarks.PAW and is_equal_approx(mark.surface, GroundMarks.WET_PAW):
			return true
	return false


func grass() -> void:
	sky(Weather.CLEAR)
	party().set_flag("tip_catch")
	party().set_flag("tip_grass")
	var wild: WildLife = life().wild
	await stand(WildLayout.ground_at(-5.6, -29.0))
	for i: int in range(1, 9):
		await stand(WildLayout.ground_at(-5.6, -29.0 - i * 0.2))
	wild.rustle_at(Vector2(14, -24))
	await steps(48)
	check(buddy._doing.is_empty(), "quiet by a still patch")
	wild.rustle_at(Vector2(-9.2, -28.2))
	var blades: Vector3 = wild.rustle.position
	await steps(38)
	check(buddy._bubble.picture == "!" and buddy._gaze.tilt > 0.1 and not buddy.figure.walking, "perks up")
	check(buddy._gaze.target.is_equal_approx(wild.ground_at(Vector2(-10, -29)) + Vector3.UP * 0.9), "looks to the patch as a whole")
	check(wild.rustling() and wild.rustle.position == blades and wild.meeting.is_empty(), "nothing happens to the wild titan")
	Input.action_press(StoryControls.DOWN)
	await steps(5)
	Input.action_release(StoryControls.DOWN)
	check(not buddy._bubble.visible and buddy._gaze.tilt == 0.0, "off again at the first step")


func talk() -> void:
	var bramble: StoryFigure = story().figures["bramble"]
	await stand(bramble.global_position + Vector3.FORWARD * 1.5, PI)
	screen().camera().snap()
	await steps(390)
	check(buddy._bubble.visible and story().talk_button.visible, "a picture leaves Talk free")
	await tap(story().talk_button)
	await steps(3)
	check(story().box.is_open() and not buddy._bubble.visible and buddy._doing.is_empty(), "talk ends the rest")
	await talk_through("Bramble")
	await calm()
