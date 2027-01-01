extends PlacesKit
## Shoes and tyres in rain and snow. The ground goes on answering after the last drop, until it dries.

var day: DayCycle
var marks: GroundMarks
var sound: StorySound


func visit_or_walk() -> void:
	FollowCamera.opens_with = FollowCamera.HIGH
	router = GameRouter.of(root)
	file = "user://tests/underfoot/save.json"
	write(SAVE)
	await router.go("story")
	await settle()
	day = screen().get_node("World/DayCycle")
	day.held = true
	day.time = 0.5
	day.apply()
	sound = screen().get_node("World/Sound")
	marks = screen().get_node("World/GroundMarks")
	check(life().party.coins == 900 and tamer().underfoot() == 0.0, "a version 1 save opens on dry ground")
	await dry_dirt()
	await puddles_and_steps()
	await ride(false)
	await dry_in_the_house()
	travel().go_now(Weather.SUMMIT)
	await steps(4)
	await snow_on_the_summit()
	await ride(true)
	await drying_and_melting()
	Weather.force("")
	clear()


func shower(kind: String, share: float = 1.0) -> void:
	Weather.force(kind, share)
	day.apply()


func stand(at: Vector3) -> void:
	tamer().place_at(at)
	screen().camera().snap()
	await steps(5)
	# Let the previous walk's marks go, without moving the rest of the world.
	marks._process(20.0)


func dry_dirt() -> void:
	await stand(WildLayout.ground_at(0.0, -19.5))
	Input.action_press(StoryControls.UP)
	await steps(55)
	check(tamer().dust().emitting and marks.puffs_alive() > 0, "a run on dry dirt still kicks up dust")
	check(not marks.live_marks().is_empty() and not sound.player(&"underfoot").playing, "ordinary prints and steps")
	shower(Weather.RAIN)
	await steps(5)
	check(not tamer().dust().emitting, "the running dust stops on wet ground")
	Input.action_release(StoryControls.UP)
	await steps(3)
	check(not tamer().dust().emitting, "no dust braking either")


func puddles_and_steps() -> void:
	await stand(Vector3(0.45, 0.0, 11.5))
	Input.action_press(StoryControls.WALK_SLOW)
	Input.action_press(StoryControls.UP)
	await until(func() -> bool: return tamer().global_position.z < 8.45 and marks.puffs_alive() > 0, "a step in the puddle", 145)
	Input.action_release(StoryControls.UP)
	Input.action_release(StoryControls.WALK_SLOW)
	await wait_frames(2)
	check(not marks.live_marks().is_empty() and marks.puffs_alive() > 1, "a wet sole and several drops on paving")
	check(biggest_puff() < 0.08, "small drops, no dust")
	check_layer("wet")
	sound.muted = true
	await wait_frames(2)
	check(sound.heard().is_empty(), "mute covers the wet step too")
	sound.muted = false
	await steps(40)
	check(marks.puffs_alive() == 0 and not marks.live_marks().is_empty(), "the drops fall before the prints go")
	marks._process(GroundMarks.WET_LIFE)
	check(marks.live_marks().is_empty() and GroundMarks.WET_LIFE < GroundMarks.PRINT_LIFE, "wet prints dry quickly")
	# At the origin both layers of the ground's noise are at a grid point, well above the puddles.
	await stand(Vector3.ZERO)
	marks.foot_landed(Tamer.LEFT)
	check(marks.puffs_alive() == 0, "wet paving between puddles throws up no drops")
	await stand(Vector3(-7.3, 0.0, -5.65))
	marks.foot_landed(Tamer.LEFT)
	check(marks.live_marks().is_empty() and marks.puffs_alive() == 0, "no puddle or print on a porch")


func biggest_puff() -> float:
	var biggest: float = 0.0
	for size: float in marks.puff_sizes():
		biggest = maxf(biggest, size)
	return biggest


func check_layer(which: String) -> void:
	var layer: AudioStreamPlayer = sound.player(&"underfoot") as AudioStreamPlayer
	check(layer.stream != null and layer.stream.resource_path.ends_with("step-%s.ogg" % which), "the %s step plays" % which)
	check(layer.bus == GameAudio.SFX_BUS, "the step follows the sound setting")
	var gain: float = db_to_linear(layer.volume_db) + db_to_linear(sound.player(&"steps").volume_db)
	var dry: float = StorySound.STEP_WALK * StorySound.STEP_TRIM[GroundKind.COBBLE]
	check(gain < dry if which == "snow" else is_equal_approx(gain, dry), "no louder in rain, softer in snow (%.3f, dry %.3f)" % [gain, dry])


func ride(snow: bool) -> void:
	await stand(PlaceMaps.start(Weather.SUMMIT) if snow else Vector3(0.45, 0.0, 12.5))
	await press_key(KEY_B)
	await steps(42)
	check(tamer().is_riding(), "on the bike")
	Input.action_press(StoryControls.UP)
	var spray: bool = false
	for i: int in 95:
		await physics_frame
		var size: float = biggest_puff()
		spray = spray or (size > 0.0 and size < 0.05)
	Input.action_release(StoryControls.UP)
	check(spray != snow, "fine spray from the wheels in rain only")
	check(marks.live_marks().any(func(mark: Dictionary) -> bool: return mark.shape == GroundMarks.TYRE), "the bike leaves a line")
	await steps(100)
	marks._process(GroundMarks.TRACK_LIFE)
	check(marks.live_marks().is_empty() != snow, "a track outlasts the usual one only in snow")


func dry_in_the_house() -> void:
	var door: Array[Vector3] = TownLayout.door_of(0)
	await stand(door[0] + door[1] * 3.0)
	Input.action_press(StoryControls.UP)
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE, "home in the rain")
	Input.action_release(StoryControls.UP)
	await steps(5)
	check(day.weather.wet > 0.0 and tamer().underfoot() == 0.0, "dry inside while still raining outside")
	await leave_room()


func snow_on_the_summit() -> void:
	shower(Weather.SNOW)
	await stand(PlaceMaps.start(Weather.SUMMIT))
	Input.action_press(StoryControls.WALK_SLOW)
	Input.action_press(StoryControls.UP)
	await steps(66)
	check_layer("snow")
	check(marks.puffs_alive() == 0, "no powder at a walk")
	Input.action_release(StoryControls.WALK_SLOW)
	await steps(55)
	Input.action_release(StoryControls.UP)
	check(not tamer().dust().emitting and marks.puffs_alive() > 0, "running lifts powder")
	await steps(40)
	marks._process(GroundMarks.PRINT_LIFE)
	var prints: Array[Dictionary] = marks.live_marks()
	check(not prints.is_empty(), "the shoes still show when dry ones would be gone")
	for mark: Dictionary in prints:
		check(mark.strength > 0.5 and mark.at.y < 0.04, "a clear print on the summit floor")
	await stand(PlaceMaps.start(Weather.SUMMIT) + Vector3.UP * 3.0)
	await until(func() -> bool: return tamer().move() == Tamer.TOUCHDOWN, "landing")
	check(marks.puffs_alive() > 0 and not tamer().dust().emitting, "landing sends up snow")


func drying_and_melting() -> void:
	Weather.force(Weather.AUTO)
	for area: String in [Weather.SUMMIT, GamePlaces.HEARTHFIELD]:
		if travel().area != area:
			travel().go_now(area)
			await steps(4)
		await stand(PlaceMaps.start(area) if area == Weather.SUMMIT else Vector3(0.0, 0.0, 8.0))
		# A little over halfway from the last drop or flake to bare ground.
		var dries: float = Weather.MELT if area == Weather.SUMMIT else Weather.DRY
		for date: int in 40:
			var shower_at: Vector2 = Weather.shower_in(area, date * Weather.PER_DAY)
			var at: float = shower_at.x + shower_at.y + dries * 0.6
			if shower_at != Vector2.ZERO and at < DayCycle.DAY_LENGTH / Weather.PER_DAY:
				DayCycle.days = date
				day.time = at / DayCycle.DAY_LENGTH
				day.apply()
				break
		check(day.weather.falls == 0.0 and absf(tamer().underfoot()) > 0.0, "the shower is over but the ground remembers it")
		marks.foot_landed(Tamer.RIGHT)
		var prints: Array[Dictionary] = marks.live_marks()
		check(prints.size() == 1 and prints[0].strength > 0.0 and prints[0].strength < 0.5, "a faint print as the ground clears")
		shower(Weather.CLEAR)
		marks._process(20.0)
		marks.foot_landed(Tamer.LEFT)
		check(marks.live_marks().is_empty() and marks.puffs_alive() == 0, "plain paving again in " + area)
		Weather.force(Weather.AUTO)
