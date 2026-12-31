extends GameTest
## Where chapter 1's people stand (data/story/, StoryLife): each one on open, dry ground, clear of
## walls, props, trees and each other, with room in front to walk up and talk; the people in rooms
## stand in their room (drawn while the tamer is inside) and the outdoor ones are hidden with the
## outdoors. Trainers stand in the wild. A made-up save of its own, never the player's.

var file: String


func run() -> void:
	StoryLife.in_scripts = true
	file = "user://tests/%s/story-people-save.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	clear()
	GameSave.of(root).use_file(file)
	await GameRouter.of(root).go("story")
	await settle()
	var screen: StoryScreen = current_scene as StoryScreen
	var story: StoryLife = screen.get_node_or_null("StoryLife") as StoryLife
	check(story != null, "Story Mode has its story side")
	if story == null:
		StoryLife.in_scripts = false
		return
	var elsewhere: Array = story.figures.keys().filter(func(id: String) -> bool:
		return StoryLife.area_of(story.book.who(id)) != GamePlaces.HEARTHFIELD)
	check(elsewhere.is_empty(), "the people of places not visited yet are not made when Story Mode opens (%s)" % [elsewhere])
	for place: String in GamePlaces.ORDER + GamePlaces.BEYOND.keys():
		story.place_people(place)
	var everyone: Array = (story.book.people.keys() + story.book.trainers.keys()).filter(func(id: String) -> bool:
		return str(story.book.who(id).get("where", "")) in ["town", "wild"])
	check(story.figures.has_all(everyone), "every outdoor person stands in their place once it is visited")
	the_hour_lights_them_all(screen, story)
	await physics_frame
	await physics_frame
	var space: PhysicsDirectSpaceState3D = screen.tamer().get_world_3d().direct_space_state
	for id: String in story.figures:
		var figure: StoryFigure = story.figures[id]
		var where: String = str(story.book.who(id).get("where", ""))
		if where.begins_with("room:") or where == GameGyms.IN_GYM:
			check(figure.get_parent().get_parent().name == "Rooms", "%s stands in a room's own node" % id)
			continue
		var at: Vector3 = figure.global_position
		check(at.y > WildLayout.WATER_LEVEL + 0.1, "%s stands on dry ground (%.2f)" % [id, at.y])
		var hits: Array = blocked(space, at, [figure.get_rid()])
		check(hits.is_empty(), "%s stands clear of everything (%s)" % [id, hits])
		var front: Vector3 = at - figure.global_transform.basis.z * 1.2
		if where == QuestBook.PASSER_BY:
			# Two of them stand face to face: the way up to one is from any side their friend is not on.
			var pair: Array = (figure.get_parent() as TownFolk).pairs[int(figure.id.right(2).left(1))]
			var friend: Node3D = pair[0] if pair[1] == figure else pair[1]
			var away: Vector3 = (at - friend.global_position).normalized() * 1.2
			for turn: float in [0.0, PI / 2.0, -PI / 2.0]:
				front = at + away.rotated(Vector3.UP, turn)
				front.y = WildLayout.height(front.x, front.z)
				if blocked(space, front, [figure.get_rid()]).is_empty():
					break
		front.y = WildLayout.height(front.x, front.z)
		var in_front: Array = blocked(space, front, [figure.get_rid()])
		check(in_front.is_empty(), "there is room to walk up to %s (%s)" % [id, in_front])
		if story.book.trainers.has(id):
			var home: String = StoryLife.area_of(story.book.who(id))
			var south: float = WildLayout.SOUTH if home == GamePlaces.HEARTHFIELD else PlaceMaps.wild_from(home)
			check(at.z < south - 2.0, "trainer %s stands in the wild" % id)
	check(story.figures.has("rowan") and story.figures.has("bramble") and story.figures.has("puddle"), "people from the data stand in the world")
	await distances_count_apart(story)
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	var rooms: RoomLife = screen.get_node("RoomLife") as RoomLife
	doors.start_inside("home", rooms.counter_spot("home"), 0.0)
	await wait_frames(5)
	check(story.figures["rowan"].is_visible_in_tree(), "Rowan is drawn inside the home")
	check(not story.figures["bramble"].is_visible_in_tree(), "the town's people are hidden with the outdoors")
	StoryLife.in_scripts = false
	clear()


## The day lights everyone, also who came after it looked through the World (else they stand in noon's light at night).
func the_hour_lights_them_all(screen: StoryScreen, story: StoryLife) -> void:
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	var lit: Array[ShaderMaterial] = day.shaded_materials().duplicate()
	check(not lit.is_empty(), "the day has looked through the World")
	day.find_shaded()
	var missed: Array[String] = []
	for id: String in story.figures:
		for node: Node in story.figures[id].find_children("*", "MeshInstance3D", true, false):
			var mesh_node := node as MeshInstance3D
			for material: Material in [mesh_node.material_override] + range(mesh_node.get_surface_override_material_count()).map(mesh_node.get_surface_override_material):
				if material in day.shaded_materials() and not material in lit and not id in missed:
					missed.append(id)
	check(missed.is_empty(), "the hour lights the people of a place just come to (not: %s)" % [missed])


## Two listeners on one distance hook each count their own metres: the short one (the bike tip,
## 25 m) firing does not start the long one over.
func distances_count_apart(story: StoryLife) -> void:
	story.book.triggers.append({"on": "walk", "meters": 60.0, "do": "first_catch"})
	var queued: int = story._queue.size()
	for i: int in 6:
		story._measure("walk", 10.0)
	check(story._queue.size() == queued + 2, "the 25 m tip and the 60 m trigger both fire in 60 m (%d)" % (story._queue.size() - queued))
	story.book.triggers.pop_back()
	var trigger: Dictionary = {"on": "walk", "do": "closing"}
	queued = story._queue.size()
	story._queue_trigger(trigger)
	story._queue_trigger(trigger)
	check(story._queue.size() == queued + 1, "an event already waiting is not queued twice")
	story._queue.clear()
	story._queued_events.clear()
	story._queue_trigger({"on": "walk", "if": ["zorblax"], "do": "first_catch"})
	story._queue_trigger({"on": "walk", "do": "first_catch"})
	check(story._queue.size() == 1, "two triggers for one event wait as one")
	await (story._queue.pop_front() as Callable).call()
	check(story.has("first_catch"), "it runs when any of them still holds")
	await story._show_tip({"id": "zorblax", "on": "open", "if": ["zorblax"], "text": "Hi."})
	check(not story.has("tip_zorblax") and not story.box.text_label.text == "Hi.", "a tip whose conditions no longer hold is not shown")


## What a person-sized cylinder at `at` (feet) would touch, beside `skip`.
func blocked(space: PhysicsDirectSpaceState3D, at: Vector3, skip: Array) -> Array:
	var shape := CylinderShape3D.new()
	shape.radius = StoryFigure.RADIUS
	shape.height = StoryFigure.HEIGHT - 0.4
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = shape
	query.transform = Transform3D(Basis.IDENTITY, at + Vector3(0.0, 0.3 + shape.height / 2.0, 0.0))
	query.exclude = skip + [(current_scene as StoryScreen).tamer().get_rid()]
	var names: Array = []
	for hit: Dictionary in space.intersect_shape(query, 8):
		var body: Object = hit.get("collider")
		names.append(str((body as Node).get_path()) if body is Node else str(body))
	return names


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)
