extends PlacesKit
## An old save, a walk, a run and a ride through Whisper Meadow. Only a wanderer met
## during its nap helps the first ball. No change to a titan put there by the story.

const HOME := Vector2(1.1, -26.0)
var wild: WildLife
var day: DayCycle


func visit_or_walk() -> void:
	FollowCamera.opens_with = FollowCamera.HIGH
	router = GameRouter.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/wild-moods.json" % checkout
	write(SAVE)
	await router.go("story")
	await settle()
	check(life().party.coins == 900 and life().party.balls == 9, "a save without moods opens as it was")
	wild = life().wild
	wild._rustle_wait = 1000.0
	wild.rustle.hide()
	day = screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	light(0.5)
	await shy()
	await curious()
	await naps()
	check(FileAccess.get_file_as_string(file) == SAVE, "the walk has written nothing")
	await meet_asleep()
	WildLife.meet_in_scripts = false
	Weather.force("")
	clear()


func light(hour: float) -> void:
	day.time = hour
	day.apply()


## Pick the only kind in the pool, out of sight, then come up to it from the south.
func spawn(id: String, away: float) -> Dictionary:
	while not wild.wanderers.is_empty():
		wild._remove(0)
	tamer().place_at(TownLayout.START)
	wild.homes = [HOME]
	wild.pool = [id]
	wild._spawn()
	var w: Dictionary = wild.wanderers[0]
	w["wait"] = 60.0
	w["yaw"] = PI
	wild._stand(w, HOME)
	tamer().place_at(wild.ground_at(HOME + Vector2.DOWN * away))
	return w


func at(w: Dictionary) -> Vector2:
	var p: Vector3 = (w["node"] as TitanFigure).position
	return Vector2(p.x, p.z)


func shy() -> void:
	var w: Dictionary = spawn("bubbo", 4.0)
	Input.action_press(StoryControls.WALK_SLOW)
	Input.action_press(StoryControls.UP)
	await steps(75)
	Input.action_release(StoryControls.UP)
	Input.action_release(StoryControls.WALK_SLOW)
	check(wild._feet().distance_to(HOME) < 2.0 and at(w) == HOME, "a slow walk gets close to Bubbo")
	w = spawn("bubbo", 5.5)
	Input.action_press(StoryControls.UP)
	await steps(35)
	Input.action_release(StoryControls.UP)
	await steps(70)
	check(at(w).y < HOME.y - 0.6 and at(w).distance_to(HOME) <= WildMood.STEPS + 0.01, "at a run it trots a short way off")
	check(not (w["mood"] as WildMood).reacting, "it lets the tamer catch up")
	w = spawn("bubbo", 4.0)
	await steps(4)
	await press_key(KEY_B)
	await steps(100)
	check(tamer().is_riding() and at(w).y < HOME.y - 0.6, "the bike startles it too")
	WildLife.meet_in_scripts = true
	wild._calm = 0.0
	Input.action_press(StoryControls.UP)
	await until(func() -> bool: return wild._feet().y < at(w).y, "riding past Bubbo", 120)
	Input.action_release(StoryControls.UP)
	check(tamer().is_riding() and wild.meeting.is_empty() and life().fight == null, "a bike can still slip past")
	WildLife.meet_in_scripts = false


func curious() -> void:
	var w: Dictionary = spawn("fizzfawn", 2.6)
	await steps(160)
	check(at(w).y > HOME.y + 0.2 and wild._feet().distance_to(at(w)) >= WildMood.STOP_SHORT - 0.01,
		"Fizzfawn comes closer but leaves room to choose a fight")
	check((w["node"] as TitanFigure).basis.z.z > 0.9, "it turns to look")
	await until(func() -> bool: return not (w["mood"] as WildMood).reacting, "the last step")
	await until(func() -> bool: return w["goal"] != at(w), "a fresh wandering spot")
	check((w["goal"] as Vector2).distance_to(HOME) <= WildLife.ROAM, "then it wanders as usual")
	w = spawn("driplet", 5.0)
	await steps(3)
	check(w["goal"] == HOME, "too far for Driplet on a clear day")
	Weather.force(Weather.RAIN)
	day.apply()
	await steps(3)
	check((w["goal"] as Vector2).y > HOME.y, "rain brings Driplet over from further away")
	Weather.force("")
	day.apply()
	w = spawn("fizzfawn", 4.0)
	var other: Dictionary = wild.place_wanderer("vinelet", HOME + Vector2.DOWN * 1.5)
	other["wait"] = 60.0
	await steps(5)
	check(w["goal"] == HOME, "a greeting never goes through another titan")
	w = spawn("vinelet", 3.0)
	await steps(5)
	check(w["goal"] == HOME and (w["mood"] as WildMood).kind == WildMood.Kind.BOLD, "a bold one keeps its own plans")


func naps() -> void:
	var w: Dictionary = spawn("nibula", 3.0)
	await steps(3)
	check((w["mood"] as WildMood).asleep, "Nibula swims the night sky and naps by day")
	wild._dust_wait = 100.0
	light(0.92)
	await steps(3)
	check(not (w["mood"] as WildMood).asleep, "it wakes at night")
	w = spawn("coalcub", 3.0)
	var placed: Dictionary = wild.place_wanderer("coalcub", HOME + Vector2.RIGHT * 3.0)
	placed["wait"] = 60.0
	await steps(3)
	check(not placed.has("mood") and float(placed["wait"]) < 60.0, "one placed by the story still wanders")
	check((w["mood"] as WildMood).asleep and wild._sleep.multimesh.visible_instance_count == 1, "a Z only over the sleeper")
	wild._turn_into(w, "coalcub" + GameTitans.DARK_MARK)
	await steps(3)
	check((w["mood"] as WildMood).asleep and at(w) == HOME, "night dust leaves the nap alone")
	light(0.5)
	await steps(3)
	check(not (w["mood"] as WildMood).asleep and not wild._sleep.visible, "daylight wakes it and the Z goes away")


func meet_asleep() -> void:
	var w: Dictionary = spawn("coalcub", 2.8)
	light(0.92)
	wild._dust_wait = 100.0
	wild._calm = 0.0
	WildLife.meet_in_scripts = true
	Input.action_press(StoryControls.UP)
	var met: bool = await until(func() -> bool: return not wild.meeting.is_empty(), "a meeting with the sleeper")
	Input.action_release(StoryControls.UP)
	if not met:
		return
	light(0.5)
	if not await until(func() -> bool: return life().fight != null, "the fight"):
		return
	var b: Battle = life().fight.battle
	check(b.foe().species.id == w["species"] and not b.throw_ball(), "still the same fight, no ball at full health")
	var plain: Battle = Battle.start(life().party, b.foes, false)
	b.foe().take(b.foe().hp() - 1)
	var usual: float = plain.chance_for(0.0)
	check(is_equal_approx(b.chance_for(0.0), usual + 0.05), "five points more even if dawn came during the hop")
	b.party.add_item(GameItems.LUCKY_CHARM)
	check(b.use_item(GameItems.LUCKY_CHARM), "a charm can still be used")
	b.phase = Battle.Phase.CHOOSE
	check(b.throw_ball(), "the first ball flies")
	check(is_equal_approx(b.chance_for(0.0), usual + BattleRules.NAP_BONUS + GameItems.amount(GameItems.LUCKY_CHARM)), "both help")
	check(b.chance_for(1.0) == BattleRules.CATCH_MAX_CHANCE, "never above the usual limit")
	b.rng.seed = 11
	check(not b.land_calm(0.0) and b.throw_ball(), "it breaks free and we throw again")
	check(is_equal_approx(b.chance_for(0.0), usual), "the second throw gets neither bonus")
