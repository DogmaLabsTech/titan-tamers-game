extends PlacesKit
## Story Mode's weather (scripts/story/weather.gd): every place has its own showers and is clear most of the time, a
## shower comes and goes softly and leaves the ground wet, snow falls on the summit only, the sky, the light, the ground
## and the sound go with it, rooms and fights are dry, the same shower goes on behind a door and after a trip, and a
## clear sky puts everything back as it was. Nothing of it is in the save.


func visit_or_walk() -> void:
	each_place_has_its_showers()
	showers_come_and_go_softly()
	grey_keeps_the_hour()
	FollowCamera.opens_with = FollowCamera.START_STYLE
	router = GameRouter.of(root)
	router.fade_time = 0.0
	file = "user://tests/weather/save.json"
	write(SAVE)
	await router.go("story")
	await settle()
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = 0.5
	day.apply()
	check(life().party.coins == 900, "an old save, with no weather in it, opens")
	check(day.weather.kind == Weather.CLEAR and ground() == Vector4.ZERO, "tests and stills are clear unless they ask")
	await rain_is_seen_and_heard(day)
	await dry_behind_a_door(day)
	await dry_in_a_fight(day)
	await snow_only_on_the_summit(day)
	await the_day_brings_a_shower(day)
	Weather.force("")


func each_place_has_its_showers() -> void:
	for area: String in GamePlaces.ORDER + ["lantern-hollow"]:
		var wet: int = 0
		var steps_done: int = 0
		for date: int in 300:
			for part: int in 36:
				steps_done += 1
				wet += int(Weather.now_at(area, date, part / 36.0).x > 0.0)
		var share: float = float(wet) / steps_done
		check(share > 0.04 and share < 0.4, "%s has showers and is clear most of the time (%.0f%%)" % [area, share * 100.0])
		check(Weather.kind_of(area) == (Weather.SNOW if area == "starfall-summit" else Weather.RAIN), "%s has %s" % [area, Weather.kind_of(area)])
	for area: String in GamePlaces.BEYOND:
		if area != "lantern-hollow":
			check(Weather.kind_of(area) == Weather.CLEAR and Weather.now_at(area, 3, 0.4) == Vector3.ZERO, "%s keeps its own sky" % area)


## Second by second through many days, midnights too: nothing jumps, the sky is grey before the first drop, and the ground
## dries after the last.
func showers_come_and_go_softly() -> void:
	var before := Weather.now_at("shellport", 10, 0.0)
	var jump: float = 0.0
	var falling: int = 0
	var showers: int = 0
	for second: int in range(1, int(DayCycle.DAY_LENGTH) * 20):
		var days: float = second / DayCycle.DAY_LENGTH
		var now: Vector3 = Weather.now_at("shellport", 10 + floori(days), fposmod(days, 1.0))
		var step: Vector3 = (now - before).abs()
		jump = maxf(jump, maxf(step.x, maxf(step.y, step.z)))
		if now.x > 0.0:
			if falling == 0:
				showers += 1
				check(before.y > 0.6, "the sky is grey before the first drop (%.2f)" % before.y)
			falling += 1
		elif falling > 0:
			check(falling >= Weather.LASTS.x - 2.0 and falling <= Weather.LASTS.y + 2.0, "a shower lasts two or three minutes (%d s)" % falling)
			check(now.z > 0.8, "the ground is still wet as it stops (%.2f)" % now.z)
			falling = 0
		before = now
	check(jump < 0.25, "it comes and goes softly (%.2f in a second at most)" % jump)
	check(showers > 8, "showers in twenty days by the river (%d)" % showers)


func grey_keeps_the_hour() -> void:
	for at: float in [0.0, 0.3, 0.5, 0.72, 0.9]:
		var now: Dictionary = DayCycle.values_at(at)
		check(Weather.closed_over(now, 0.0) == now, "a clear sky changes nothing (%.2f)" % at)
		var under: Dictionary = Weather.closed_over(now, 1.0)
		check(under.night == now.night and under.exposure == now.exposure, "the lamps and the eye keep the hour (%.2f)" % at)
		check((under.horizon as Color).s < maxf((now.horizon as Color).s, 0.2) and float(under.energy) <= float(now.energy), "greyer, with a softer sun (%.2f)" % at)
		check((under.ambient as Color).get_luminance() * float(under.ambient_energy) > (now.ambient as Color).get_luminance() * float(now.ambient_energy) * 0.95,
				"the shade is as light as before: rain is never gloomy (%.2f)" % at)


func ground() -> Vector4:
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	return day.weather._told


func shown(day: DayCycle) -> Array[String]:
	var out: Array[String] = []
	for row: Node in day.weather.get_children():
		if row is GeometryInstance3D and (row as GeometryInstance3D).is_visible_in_tree():
			out.append(row.name)
	return out


func rain_is_seen_and_heard(day: DayCycle) -> void:
	var sun: DirectionalLight3D = screen().get_node("World/Sun") as DirectionalLight3D
	var air: Environment = (screen().get_node("World/WorldEnvironment") as WorldEnvironment).environment
	var sky: ShaderMaterial = air.sky.sky_material as ShaderMaterial
	var clear: Array = [sun.light_color, sun.light_energy, sun.shadow_opacity, air.fog_density, air.fog_light_color, sky.get_shader_parameter(&"top_color")]
	check(shown(day).is_empty(), "no drops under a clear sky (%s)" % [shown(day)])
	Weather.force(Weather.RAIN)
	day.apply()
	await wait_frames(3)
	check(day.weather.kind == Weather.RAIN and shown(day) == ["Drops", "Splashes"], "rain: a row of drops and one of splashes (%s)" % [shown(day)])
	check(sun.light_energy < float(clear[1]) and sun.shadow_opacity < float(clear[2]) and air.fog_density > float(clear[3]), "a softer sun and more haze")
	check((sky.get_shader_parameter(&"top_color") as Color).s < (clear[5] as Color).s * 0.6, "a grey sky")
	check(ground().x == 1.0 and ground().y == 1.0 and ground().z == 0.0, "wet ground with rings on its water (%s)" % ground())
	var sound: StorySound = screen().get_node("World/Sound") as StorySound
	var sounds: PlaceSounds = day.weather.get_node("Sounds") as PlaceSounds
	var loop: AudioStreamPlayer = sounds.player(0) as AudioStreamPlayer
	check(loop.playing and not loop.stream_paused and loop.bus == GameAudio.SFX_BUS and (loop.stream as AudioStreamOggVorbis).loop, "it is heard, on the Sfx bus")
	check(is_equal_approx(sounds.gain_of(0), Weather.LOUD[Weather.RAIN]) and (sounds.player(1) as AudioStreamPlayer).stream_paused, "the rain, not the snow")
	check(float(sound.heard().get(&"birds", 0.0)) < StorySound.BIRDS * 0.2, "the birds hush")
	var most: float = Weather.LOUD[Weather.RAIN] + StorySound.STEP_RUN + StorySound.WIND_GUST + StorySound.WATER + StorySound.LEAVES
	check(most * StorySound.PEAK <= 1.1, "the busiest mix stays about full scale at worst (%.2f)" % (most * StorySound.PEAK))
	sound.muted = true
	await wait_frames(3)
	check(loop.stream_paused, "mute stops it")
	sound.muted = false
	# Splashes land on the ground round the tamer, never on water.
	await wait_frames(40)
	var landed: int = 0
	var splashes: MultiMesh = (day.weather.get_node("Splashes") as MultiMeshInstance3D).multimesh
	for i: int in splashes.instance_count:
		var at: Vector3 = splashes.get_instance_transform(i).origin
		landed += int(at.y > -1.0 and at.distance_to(tamer().global_position) < Weather.SPLASH_REACH + Weather.SPLASH_AHEAD + 1.0)
	check(landed > Weather.SPLASHES / 2, "splashes round the tamer (%d of %d)" % [landed, Weather.SPLASHES])
	check(is_inf(Weather.floor_at(Vector3(-10.0, 0.0, HearthScenery.CREEK_Z), GamePlaces.HEARTHFIELD)), "none on the creek")
	check(is_inf(Weather.floor_at(WildLayout.POND_MIDDLE, GamePlaces.HEARTHFIELD)), "none on the pond")
	Weather.force(Weather.CLEAR)
	day.apply()
	await wait_frames(2)
	var after: Array = [sun.light_color, sun.light_energy, sun.shadow_opacity, air.fog_density, air.fog_light_color, sky.get_shader_parameter(&"top_color")]
	check(after == clear and shown(day).is_empty() and ground() == Vector4.ZERO, "a clear sky puts everything back (%s, %s)" % [clear, after])


func dry_behind_a_door(day: DayCycle) -> void:
	Weather.force(Weather.RAIN)
	day.apply()
	var sounds: PlaceSounds = day.weather.get_node("Sounds") as PlaceSounds
	var door: Array[Vector3] = TownLayout.door_of(0)
	tamer().place_at(door[0] + door[1] * 3.0, 0.0)
	screen().camera().snap()
	await steps(3)
	var key := InputEventKey.new()
	key.physical_keycode = KEY_W
	key.keycode = KEY_W
	key.pressed = true
	await send(key)
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE, "walking home in the rain")
	key = key.duplicate() as InputEventKey
	key.pressed = false
	await send(key)
	await wait_frames(3)
	check(day.indoors and shown(day).is_empty(), "no rain in a room (%s)" % [shown(day)])
	await steps(90)
	var through: float = Weather.LOUD[Weather.RAIN] * Weather.THROUGH_WALLS[Weather.RAIN]
	check(is_equal_approx(sounds.gain_of(0), through), "it is heard softly on the roof (%.3f)" % sounds.gain_of(0))
	await leave_room()
	await wait_frames(3)
	check(shown(day).has("Drops"), "and goes on outside")


func dry_in_a_fight(day: DayCycle) -> void:
	var sounds: PlaceSounds = day.weather.get_node("Sounds") as PlaceSounds
	var their: Array[Fighter] = [Fighter.make(GameTitans.of(root), "bubbo", 2)]
	life().start_fight(their, false, "A wild Bubbo!")
	await wait_frames(4)
	check(shown(day).is_empty() and (sounds.player(0) as AudioStreamPlayer).stream_paused, "no rain is seen or heard in a fight")
	life()._on_finished("fled")
	await wait_frames(4)
	check(shown(day).has("Drops") and not (sounds.player(0) as AudioStreamPlayer).stream_paused, "it is back after it")
	Weather.force(Weather.CLEAR)
	day.apply()


## Goes from place to place by the hour's own weather, at an hour when it falls there.
func snow_only_on_the_summit(day: DayCycle) -> void:
	Weather.force(Weather.AUTO)
	for area: String in GamePlaces.ORDER:
		travel().go_now(area)
		await wait_frames(3)
		_find_a_shower(day, area)
		var wants: Array[String] = ["Flakes"]
		if area != "starfall-summit":
			wants = ["Drops", "Splashes"]
		check(day.weather.falls == 1.0 and shown(day) == wants, "%s: %s fall (%s)" % [area, wants, shown(day)])
		check((day.weather.lies > 0.0) == (area == "starfall-summit") and (day.weather.wet > 0.0) == (area != "starfall-summit"), "%s: snow lies on the summit alone" % area)
	travel().go_now("moonwater-cove")
	await wait_frames(3)
	day.apply()
	check(shown(day).is_empty() and ground() == Vector4.ZERO, "none behind the star gates")
	travel().go_now(GamePlaces.HEARTHFIELD)
	await wait_frames(3)


func _find_a_shower(day: DayCycle, area: String) -> void:
	for part: int in 40 * 72:
		var at: float = part / 72.0
		if Weather.now_at(area, floori(at), fposmod(at, 1.0)).x == 1.0:
			DayCycle.days = floori(at)
			day.time = fposmod(at, 1.0)
			day.apply()
			return
	check(false, "a shower within forty days in %s" % area)


func the_day_brings_a_shower(day: DayCycle) -> void:
	Weather.force(Weather.AUTO)
	day.time = 0.99
	var date: int = DayCycle.days
	day.advance(0.02 * day.day_length)
	check(DayCycle.days == date + 1 and day.time < 0.02, "midnight starts the next day")
	var rained: bool = false
	for minute: int in 24 * 60:
		day.advance(day.day_length / 120.0)
		if day.weather.kind == Weather.RAIN:
			rained = true
			break
	check(rained, "a shower comes by itself as the days go by")
	await wait_frames(2)
