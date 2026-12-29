extends StarGateKit
## Lantern Hollow, the place behind the home meadow's star gate, played on a made-up finished save. Run 1: its data
## has no problems; every lantern flower, tall grass, trainer and titan's home can be walked to and its edge holds;
## walking up to a dark flower lights it, saved; its trainer fights once. Run 2 (restarted inside it): the tamer is
## where the save left them, the flowers lit before still shine; the last one wakes the guardian, a big wild
## Grovecolossus, and Wick's prize comes once. Run 3: nothing replays, the guardian is still there and can be caught.


func run() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/lantern-hollow-save.json" % checkout
	if phase() == 1:
		var data: Dictionary = finished_save(["gate_told", "hollow_found"])
		data["place"] = {"area": HOLLOW, "room": "", "x": PlaceMaps.start(HOLLOW).x, "y": 0.05, "z": PlaceMaps.start(HOLLOW).z, "yaw": 0.0}
		await open_again(data)
	else:
		await open_again()
	check(travel().area == HOLLOW, "the save puts the tamer back in Lantern Hollow (%s)" % travel().area)
	if travel().area == HOLLOW:
		match phase():
			1:
				await the_data()
				var flowers: Array[Vector2] = []
				for f: Array in PlaceMaps.of(HOLLOW)["lanterns"]:
					flowers.append(f[0] + Vector2(0.0, 1.2))
				await every_corner(HOLLOW, flowers, lanterns())
				await first_lanterns()
				await tansy_fights()
				next_phase()
			2:
				await the_last_lantern()
				next_phase()
			_:
				await after_it()
				clear()
	finish()


func lanterns() -> HollowLanterns:
	return travel().place.lanterns


func the_data() -> void:
	var problems: PackedStringArray = PlaceKit.problems(PlaceMaps.of(HOLLOW))
	check(problems.is_empty(), "its data has no problems (%s)" % ", ".join(problems))
	check(FightPlaces.LOOKS.has(HOLLOW), "fights there have its own look")


func by_lantern(index: int) -> void:
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await stand((lanterns().things[index]["node"] as Node3D).global_position + Vector3(0.0, 0.0, 1.4))


func first_lanterns() -> void:
	check(lanterns().things.size() == 5 and lanterns().count_lit() == 0, "five flowers, all dark")
	for i: int in 3:
		await by_lantern(i)
		check(lanterns().count_lit() == i + 1 and saved_flags().has("lantern-hollow_lantern_%d" % i), "walking up to flower %d lights it, saved" % i)
	await steps(80)
	check(float(lanterns().things[2]["lit"]) >= 1.0, "it opens all the way")
	await calm()
	check(title().contains("five lanterns"), "the goal stays (%s)" % title())


func tansy_fights() -> void:
	await stand(PlaceMaps.start(HOLLOW))
	var said: String = await trainer_spots("tansy", HOLLOW)
	check(said.contains("strong and shy") and said.contains("Island Champion"), "Tansy has her own lines (%s)" % said)
	said = await talk_to_person("wick")
	check(said.contains("I'm Wick"), "Wick says who he is (%s)" % said)
	said = await talk_to_person("wick")
	check(said.contains("There are five"), "then what to do (%s)" % said)


func the_last_lantern() -> void:
	await nothing_replays("a restart in the hollow")
	check(lanterns().count_lit() == 3 and float(lanterns().things[0]["lit"]) >= 1.0, "the flowers lit before still shine (%d)" % lanterns().count_lit())
	var coins: int = party().coins
	var potions: int = party().item_count(GameItems.BIG_POTION)
	await by_lantern(3)
	check(not guardian_there(), "no guardian yet")
	await by_lantern(4)
	var said: String = await talk_through("the guardian wakes")
	await calm()
	check(said.contains("Something BIG") and said.contains("Grovecolossus"), "the last one wakes the guardian (%s)" % said)
	check(guardian_there(), "it stands by the old tree")
	check(party().coins == coins + 500 and party().item_count(GameItems.BIG_POTION) == potions + 3 and saved_flags().has("hollow_prize"), "the prize comes, saved")
	check(title().contains("waterfall"), "then the goal is the next gate (%s)" % title())


func guardian_there() -> bool:
	return not guardian("grovecolossus").is_empty()


func after_it() -> void:
	var coins: int = party().coins
	await nothing_replays("the guardian's scene")
	story().hook("flag:hollow_lit")
	await nothing_replays("its hook again")
	check(party().coins == coins and lanterns().all_lit() and guardian_there(), "no second prize; the lanterns shine and the guardian is there")
	the_dust_leaves_it_alone()
	await the_map(HOLLOW)
	await meet_the_guardian("grovecolossus", 38)
	await lose_to_a_wild_one(HOLLOW)


## It is always night in the hollow: the dark dust (NightDust) falls on one of the titans living here, never on the guardian.
func the_dust_leaves_it_alone() -> void:
	var wild: WildLife = travel().place.wild
	check(wild.is_dark_out(), "the dust falls here")
	var all: Array[Dictionary] = wild.wanderers.duplicate()
	wild.wanderers.assign(all.filter(func(w: Dictionary) -> bool: return str(w["species"]) == "grovecolossus"))
	check(wild.wanderers.size() == 1, "one guardian")
	wild._dust_wait = 0.0
	wild._dust(1.0)
	wild.wanderers.assign(all)
	check(guardian_there(), "the guardian stays what it is")
