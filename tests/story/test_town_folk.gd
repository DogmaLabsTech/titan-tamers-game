extends GameTest
## The passers-by of the five towns (TownFolk): each pair stands on open ground, off the main road and the door steps,
## faces one another, wears models of their own that nobody near them has, takes turns talking, falls silent and waves
## when the tamer comes near, and never gets a Talk button. A made-up save of its own, never the player's.

## The main road is this wide either side of the middle (m); a door step needs this much room round it.
const ROAD: float = 1.9
const STEP: float = 1.6
## Nobody nearer than this (m) to a passer-by has their model.
const ALIKE: float = 9.0


func run() -> void:
	StoryLife.in_scripts = true
	var file: String = "user://tests/%s/town-folk-save.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	GameSave.of(root).use_file(file)
	await GameRouter.of(root).go("story")
	await wait_frames(20)
	var screen: StoryScreen = current_scene as StoryScreen
	var story: StoryLife = screen.get_node("StoryLife") as StoryLife
	check(story.folk.keys() == [GamePlaces.HEARTHFIELD], "only the first town's passers-by are made when Story Mode opens (%s)" % [story.folk.keys()])
	for place: String in TownFolk.PAIRS:
		if place != GamePlaces.HEARTHFIELD:
			(screen.get_node("PlaceTravel") as PlaceTravel).go_now(place)
			await wait_frames(8)
			story.place_people(place)
		await wait_physics()
		in_the_open(story, place)
	var home: TownFolk = story.folk[GamePlaces.HEARTHFIELD]
	(screen.get_node("PlaceTravel") as PlaceTravel).go_now(GamePlaces.HEARTHFIELD)
	await wait_frames(8)
	await they_chat(screen, story, home)
	StoryLife.in_scripts = false
	DirAccess.remove_absolute(file)


func wait_physics() -> void:
	await physics_frame
	await physics_frame


func in_the_open(story: StoryLife, place: String) -> void:
	var folk: TownFolk = story.folk.get(place)
	check(folk != null and folk.pairs.size() == TownFolk.PAIRS[place].size(), "%s has its passers-by" % place)
	if folk == null:
		return
	var middle: Vector3 = Vector3.ZERO if place == GamePlaces.HEARTHFIELD else PlaceMaps.world(place, Vector2.ZERO)
	var space: PhysicsDirectSpaceState3D = folk.get_world_3d().direct_space_state
	var near_by: Array[StoryFigure] = []
	for id: String in story.figures:
		if story.figures[id].is_visible_in_tree():
			near_by.append(story.figures[id])
	for pair: Array in folk.pairs:
		near_by.append_array(pair)
	for pair: Array in folk.pairs:
		for figure: StoryFigure in pair:
			var at: Vector3 = figure.global_position
			var query := PhysicsShapeQueryParameters3D.new()
			var body := CylinderShape3D.new()
			body.radius = StoryFigure.RADIUS + 0.05
			body.height = 1.2
			query.shape = body
			query.transform.origin = at + Vector3(0.0, 0.9, 0.0)
			query.exclude = [figure.get_rid()]
			var hits: Array = space.intersect_shape(query).map(func(hit: Dictionary) -> String: return str((hit["collider"] as Node).name))
			check(hits.is_empty(), "%s stands clear of everything (%s)" % [figure.id, hits])
			check(absf(at.x - middle.x) > ROAD, "%s stands off the main road" % figure.id)
			check(not TownFolk.look(figure.id).is_empty(), "%s has a look" % figure.id)
			check(figure.get_node_or_null("Hat") == null, "%s wears no hat of the place" % figure.id)
			for other: StoryFigure in near_by:
				if other != figure and other.global_position.distance_to(at) < ALIKE:
					check(PeopleLooks.model_of(other.id, other.model_id) != PeopleLooks.model_of(figure.id, figure.model_id), "%s and %s near each other look different" % [figure.id, other.id])
			for door: Vector3 in doors_of(story, place):
				check(Vector2(door.x - at.x, door.z - at.z).length() > STEP, "%s leaves the door at %s free" % [figure.id, door])
		var gap: float = (pair[0] as Node3D).global_position.distance_to((pair[1] as Node3D).global_position)
		check(gap > 0.9 and gap < 1.6, "the two of a pair stand together (%.2f m)" % gap)


func doors_of(story: StoryLife, place: String) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for i: int in TownLayout.HOUSES.size():
		out.append((TownLayout.HOUSES[i][1] as Vector3) + TownLayout.door_offset(i) if place == GamePlaces.HEARTHFIELD else (story.travel.place.houses.get_child(i) as Node3D).global_position + story.travel.place.houses.door_offset(i))
	return out


func they_chat(screen: StoryScreen, story: StoryLife, folk: TownFolk) -> void:
	var pair: Array = folk.pairs[0]
	var one: StoryFigure = pair[0]
	var two: StoryFigure = pair[1]
	var tamer: Tamer = screen.tamer()
	tamer.place_at(one.global_position + Vector3(9.0, 0.0, 0.0), 0.0)
	await wait_frames(120)
	check(one.life.awake, "they are awake with the tamer in the town")
	var spoke: Dictionary = {}
	var both: bool = false
	for i: int in 1500:
		await process_frame
		var a: bool = one.player.current_animation == StoryFigure.TALK
		var b: bool = two.player.current_animation == StoryFigure.TALK
		spoke[0] = spoke.get(0, false) or a
		spoke[1] = spoke.get(1, false) or b
		both = both or (a and b)
		if spoke[0] and spoke[1]:
			break
	check(spoke.get(0, false) and spoke.get(1, false), "both have their turn talking (%s)" % [spoke])
	check(not both, "never both at once")
	tamer.place_at((one.global_position + two.global_position) / 2.0 + Vector3(0.0, 0.0, 1.7), 0.0)
	var waved: bool = false
	for i: int in 240:
		await process_frame
		waved = waved or one.player.current_animation == PersonLife.WAVE or two.player.current_animation == PersonLife.WAVE
	check(waved, "they wave at the tamer")
	check(one.player.current_animation != StoryFigure.TALK and two.player.current_animation != StoryFigure.TALK, "and stop chatting")
	check(not story.near.begins_with(TownFolk.ID), "no Talk button for them")
