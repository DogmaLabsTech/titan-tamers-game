extends PlacesKit
## Weather follows the day through doors and trips. Use the old places save, with no weather in it.


func run() -> void:
	forecasts()
	FollowCamera.opens_with = FollowCamera.HIGH
	file = "user://tests/weather/save.json"
	write(SAVE)
	router = GameRouter.of(root)
	await router.go("story")
	await settle()
	var day := screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = 0.5
	day.apply()
	check(life().party.coins == 900, "the old save opened")
	var weather: Weather = day.weather
	check(weather.kind == "clear" and weather.get_child_count() == 0, "stills get no weather by default")
	await rain_and_light(day)
	await through_a_door(day)
	Weather.force("snow")
	day.apply()
	check(weather.kind == "clear", "no snow in the valley")
	await travel_by_panel("starfall-summit", _by_key.bind(KEY_ENTER))
	check(weather.kind == "snow" and weather.get_child_count() == 1, "only flakes on the summit")
	tamer().place_at(PlaceMaps.world(travel().area, Vector2(0, -26)))
	screen().camera().snap()
	await steps(3)
	check(weather.kind == "snow", "snow on Summit Trail too")
	Weather.force("rain")
	for area: String in GamePlaces.BEYOND:
		if area == "lantern-hollow":
			continue
		travel().go_now(area)
		day.apply()
		check(weather.kind == "clear" and weather.get_child_count() == 0, "%s keeps its own sky and sounds" % area)
	travel().go_now("shellport")
	var air: Environment = (screen().get_node("World/WorldEnvironment") as WorldEnvironment).environment
	check(weather.kind == "rain" and is_equal_approx(air.fog_density, travel().place.data.light.fog_density),
			"Shellport keeps its own haze in the rain")
	Weather.force("")
	day.apply()
	check(weather.kind == "clear" and weather.get_child_count() == 0, "back to a clear still")
	clear()


func forecasts() -> void:
	for area: String in GamePlaces.ORDER + ["lantern-hollow"]:
		var wet: int = 0
		for date: int in 50:
			for hour: int in 24:
				var at: float = hour / 24.0
				if Weather.forecast(area, date, at) > 0.0:
					wet += 1
		check(wet > 0 and wet < 600, "%s gets weather but is usually clear (%d of 1200 hours)" % [area, wet])
	var spell: int = 0
	var fading: int = 0
	for second: int in int(DayCycle.DAY_LENGTH) * 8:
		var date: int = floori(second / DayCycle.DAY_LENGTH)
		var at: float = fposmod(second / DayCycle.DAY_LENGTH, 1.0)
		var amount: float = Weather.forecast("hearthfield", date, at)
		if amount > 0.0:
			spell += 1
			if amount < 1.0:
				fading += 1
		elif spell > 0:
			check(spell in [89, 90], "a shower lasts three game hours (%d seconds)" % spell)
			check(fading >= 10, "several seconds coming and going (%d seconds)" % fading)
			return
	check(false, "a shower came to Hearthfield")


func rain_and_light(day: DayCycle) -> void:
	var sun := screen().get_node("World/Sun") as DirectionalLight3D
	var air: Environment = (screen().get_node("World/WorldEnvironment") as WorldEnvironment).environment
	var sound := screen().get_node("World/Sound") as StorySound
	var noon: Color = sun.light_color
	var mist: float = air.fog_density
	Weather.force("rain")
	day.apply()
	var weather: Weather = day.weather
	check(weather.kind == "rain" and weather.strength == 1.0, "rain on request")
	check(sun.light_color.r < noon.r and sun.shadow_opacity < DayCycle.SHADOW_DAY, "cooler light and softer shade")
	check(air.fog_density > mist, "a little more mist")
	check(weather.find_children("*", "GeometryInstance3D", false, false).size() == 2, "one shower and one row of splashes")
	var drops := weather.get_node("Air") as CPUParticles3D
	var look := drops.material_override as ShaderMaterial
	var bright: Color = look.get_shader_parameter("colour")
	day.time = 0.0
	day.apply()
	check((look.get_shader_parameter("colour") as Color).v < bright.v, "dimmer drops at night")
	var patter := weather.get_node("Rain") as PlaceSounds
	var loop := patter.player(0) as AudioStreamPlayer
	check(loop.playing and loop.bus == &"Sfx" and (loop.stream as AudioStreamOggVorbis).loop, "rain loops on Sfx")
	sound.muted = true
	await process_frame
	await process_frame
	check(loop.stream_paused, "mute stops the rain sound")
	sound.muted = false
	sound.volume = 0.5
	await process_frame
	await process_frame
	check(is_equal_approx(db_to_linear(loop.volume_db), Weather.PATTER * 0.5), "the rain follows the volume")
	sound.volume = 1.0
	Weather.force("clear")
	day.time = 0.5
	day.apply()
	check(weather.get_child_count() == 0 and sun.light_color == noon and air.fog_density == mist, "clear puts everything back")


func through_a_door(day: DayCycle) -> void:
	Weather.force("auto")
	day.time = 0.99
	var date: int = DayCycle.days
	day.advance(0.02 * day.day_length)
	check(DayCycle.days == date + 1, "midnight starts another day's forecast")
	for hour: int in 24 * 8:
		if day.weather.strength == 1.0:
			break
		day.advance(day.day_length / 24.0)
	check(day.weather.kind == "rain", "a shower in play")
	var patter := day.weather.get_node("Rain") as PlaceSounds
	var door: Array[Vector3] = TownLayout.door_of(0)
	tamer().place_at(door[0] + door[1] * 3.0, 0.0)
	await steps(3)
	var key := InputEventKey.new()
	key.physical_keycode = KEY_W
	key.pressed = true
	await send(key)
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE, "walking home in the rain")
	key.pressed = false
	await send(key)
	check(day.weather.kind == "clear" and day.weather.get_child_count() == 1, "only the fading sound follows us in")
	check(patter.gain_of(0) > 0.0 and patter.gain_of(0) < Weather.PATTER, "rain fades with the other outdoor sounds")
	await until(func() -> bool: return (patter.player(0) as AudioStreamPlayer).stream_paused, "quiet indoors")
	await leave_room()
	check(day.weather.kind == "rain" and day.weather.strength == 1.0, "the same shower on the step outside")
	await until(func() -> bool: return is_equal_approx(patter.gain_of(0), Weather.PATTER), "the patter comes back")
