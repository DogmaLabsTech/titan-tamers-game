extends GymPlayKit
## A gym's fights are ready before they begin: the trip to its place works out their ground, and near its door everyone
## fought in there, the gym and what stands behind it are read beside the game (GymAhead). A made-up save of its own.

## Physics steps the reading may take (a slow computer).
const READING: int = 3600


func run() -> void:
	place = "cinder-hollow"
	gym_id = GamePlaces.gym_of(place)
	var titans: GameTitans = GameTitans.of(root)
	for id: String in GameGyms.ORDER:
		var theirs: Array = []
		for team: Array in GameGyms.members_of(id).map(func(m: Dictionary) -> Array: return m["team"]) + [GameGyms.of(id)["team"]]:
			for entry: Array in team:
				if not theirs.has(entry[0]):
					theirs.append(entry[0])
		var got: Array = GymAhead.foes(id, titans).map(func(t: GameTitans.Titan) -> String: return t.id)
		check(got == theirs and got.size() >= 3, "%s: everyone fought in there, once each (%s)" % [id, got])
	check(OneWay.wanted() == false, "without a graphics card nothing is told how pictures are finished")
	ReadAhead.in_scripts = true
	DrawAhead.in_scripts = true
	FightWarm.in_scripts = true
	# (A trip as a player makes it: open_gym() only puts the tamer there.)
	place = GamePlaces.HEARTHFIELD
	if await open_gym("ahead", 3, []):
		LandCache.clear()
		place = "cinder-hollow"
		check(travel().go(place), "a trip to Bram's place")
		await until(func() -> bool: return not travel().travelling(), "the trip to be over")
		check(LandCache.count() >= 3, "it worked out the ground of the fights there (%d pieces)" % LandCache.count())
		await calm_after_talk()
		party().set_flag(GymLife.HELLO + gym_id)
		await near_the_door()
		await no_ground_left_to_work_out()
	ReadAhead.in_scripts = false
	DrawAhead.in_scripts = false
	FightWarm.in_scripts = false
	finish()


func near_the_door() -> void:
	var ahead: GymAhead = gym().ahead
	check(ahead.gym != gym_id or not ahead.is_busy(), "far from the door nothing is being read for this gym")
	var step: Array = doors().step_out_of(doors().houses.buildings.find("gym"))
	screen().tamer().place_at(step[0], float(step[1]) + PI)
	await steps(2)
	check(ahead.gym == gym_id, "near its door this gym's fights are got ready (%s)" % ahead.gym)
	for i: int in READING:
		if not ahead.is_busy():
			break
		await steps(1)
	check(not ahead.is_busy(), "all of it is there")
	var files: Array[String] = ahead.files(place)
	check(files.size() > 10, "it is a gym's worth of files (%d)" % files.size())
	for path: String in files:
		check(not ResourceLoader.exists(path) or ResourceLoader.has_cached(path), "%s is read" % path)


func no_ground_left_to_work_out() -> void:
	await come_in(PAD)
	var kept: int = LandCache.count()
	var foe: Array[Fighter] = [Fighter.make(GameTitans.of(root), "coalcub", 4)]
	life().start_fight(foe, true, "A gym fight!", gym_id)
	check(life().fight != null and str(life().fight.where.get("gym", "")) == gym_id, "a fight in this gym begins")
	check(LandCache.count() == kept, "it works out no ground (%d new pieces)" % (LandCache.count() - kept))
	await steps(4)
	life()._on_finished("fled")
	await steps(2)
