extends GameTest
## Walking into the buildings and out again (scripts/story/building_doors.gd, BuildingList): through
## each house's open door into its building's room (keys, controller stick and the on-screen stick),
## the room's walls and furniture blocks stop the tamer, walking out puts it on the step facing away,
## a second push during the fade never enters twice, the bike stays outside, leaving Story Mode from
## a room and coming back starts in the town, and visiting every building leaves the save file byte
## for byte as it was. Uses a made-up save of its own, never the player's.

const STEPS_PER_SECOND: int = 60
## Long enough for the door to open (HouseLife.WAIT and its swing) and the tamer to walk in.
const WALK_IN_LIMIT: float = 4.0

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	var save_file: String = made_up_save()
	var before: PackedByteArray = FileAccess.get_file_as_bytes(save_file)
	check(not before.is_empty(), "the made-up save was written (%s)" % save_file)
	await router.go("story")
	await settle()
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	# Night (DayCycle's midnight), so the rooms' indoor light differs from the hour's.
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = 0.0
	day.apply()
	contract_is_read()
	every_room_is_built()
	every_doorway_reads_dark()
	await doorway_is_shut_until_the_door_opens()
	# Every building, in and out, each with another kind of input.
	var ways: Array[String] = ["keys", "pad", "stick", "keys"]
	for i: int in TownLayout.HOUSES.size():
		await walk_in(i, ways[i])
		await walk_out(i, ways[i])
	await walls_and_blocks_stop_the_tamer(1)
	await a_second_push_does_not_enter_twice()
	await the_bike_stays_outside()
	check(FileAccess.get_file_as_bytes(save_file) == before, "visiting every building leaves the save file byte for byte the same")
	check(not FileAccess.file_exists(save_file + ".bak"), "nothing was saved (no backup made)")
	await leaving_story_mode_from_a_room_starts_in_the_town()
	clear(save_file)


## Inside each building's doorway the topmost floor is its dark hall, nothing pale over it: seen
## through the open door it reads as a dark opening. (The home's hall floor lies just over its stone
## base, whose sunlit top would show as a pale hole: scripts/story/blender/build_home.py HALL_LIFT.)
## Buildings whose door sill (through the front wall's thickness) is dark as well; the shop's and the
## gym's are stone thresholds by design, starting at their door line ("door" in building.json).
const DARK_SILLS: Array[String] = ["home"]


func every_doorway_reads_dark() -> void:
	var houses: Node = screen().get_node("World/Houses")
	for i: int in TownLayout.HOUSES.size():
		var house: Node3D = houses.get_child(i) as Node3D
		var shape: Dictionary = TownLayout.house_shape(i)
		var turned: float = deg_to_rad(float(TownLayout.HOUSES[i][2]))
		var triangles: Array[Array] = floor_triangles(house)
		var worst: float = 0.0
		var missed: int = 0
		for fx: float in [-0.6, 0.0, 0.6]:
			# The hall behind the front wall (the wall's own thickness may hold a stone sill, as the shop's
			# and the gym's do: a threshold, not a hole).
			for depth: float in [0.25 * float(shape["hall"]), 0.55 * float(shape["hall"]), 0.85 * float(shape["hall"])]:
				var local := Vector3(float(shape["door_x"]) + fx * float(shape["half"]), 0.0, float(shape["wall"]) - depth)
				var at: Vector3 = house.global_position + local.rotated(Vector3.UP, turned)
				var seen: float = topmost_floor_brightness(triangles, Vector2(at.x, at.z))
				if seen < 0.0:
					missed += 1
				worst = maxf(worst, seen)
		if DARK_SILLS.has(str(TownLayout.HOUSES[i][3])):
			# Its sill through the front wall's thickness (from the door line in) is dark too.
			for fx: float in [-0.6, 0.0, 0.6]:
				for depth: float in [0.02, 0.05, 0.08]:
					var local := Vector3(float(shape["door_x"]) + fx * float(shape["half"]), 0.0, float(shape["wall"]) - depth)
					var at: Vector3 = house.global_position + local.rotated(Vector3.UP, turned)
					var seen: float = topmost_floor_brightness(triangles, Vector2(at.x, at.z))
					if seen < 0.0:
						missed += 1
					worst = maxf(worst, seen)
		check(missed == 0, "house %d's (%s) doorway has a floor under every sample (%d missed)" % [i, TownLayout.HOUSES[i][3], missed])
		check(worst < 0.2, "house %d's (%s) doorway reads dark: its topmost floor is no brighter than %.2f" % [i, TownLayout.HOUSES[i][3], worst])


## Every upward-facing triangle of the house's model, lower than a doorway's top, in the town:
## [a, b, c, colour]. The door and the shadow-only copies are left out.
func floor_triangles(house: Node3D) -> Array[Array]:
	var out: Array[Array] = []
	for found: Node in house.find_children("*", "MeshInstance3D", true, false):
		var mesh_node: MeshInstance3D = found as MeshInstance3D
		if mesh_node.name == BuildingList.SHADOW_NODE or mesh_node.name == "Door" or mesh_node.mesh == null:
			continue
		var place: Transform3D = mesh_node.global_transform
		for s: int in mesh_node.mesh.get_surface_count():
			var arrays: Array = mesh_node.mesh.surface_get_arrays(s)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var colours: PackedColorArray = arrays[Mesh.ARRAY_COLOR] if arrays[Mesh.ARRAY_COLOR] != null else PackedColorArray()
			var order := PackedInt32Array()
			if arrays[Mesh.ARRAY_INDEX] != null and not (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).is_empty():
				order = arrays[Mesh.ARRAY_INDEX]
			else:
				order = PackedInt32Array(range(points.size()))
			for t: int in range(0, order.size(), 3):
				var a: Vector3 = place * points[order[t]]
				var b: Vector3 = place * points[order[t + 1]]
				var c: Vector3 = place * points[order[t + 2]]
				if maxf(a.y, maxf(b.y, c.y)) > house.global_position.y + 1.0:
					continue
				var facing: Vector3 = (c - a).cross(b - a)
				if facing.length() < 1e-9 or facing.normalized().y < 0.9:
					continue
				# What is drawn: the vertex colour times the surface's own colour.
				var tint: Color = Color.WHITE
				var look: BaseMaterial3D = mesh_node.get_active_material(s) as BaseMaterial3D
				if look != null:
					tint = look.albedo_color
				var vertex: Color = colours[order[t]] if not colours.is_empty() else Color.WHITE
				out.append([a, b, c, vertex * tint])
	return out


## The brightness of the highest of `triangles` over the ground point `flat` (-1 when none is there).
func topmost_floor_brightness(triangles: Array[Array], flat: Vector2) -> float:
	var best_y: float = -INF
	var brightness: float = -1.0
	for tri: Array in triangles:
		var a: Vector3 = tri[0]
		var b: Vector3 = tri[1]
		var c: Vector3 = tri[2]
		var hit: Variant = Geometry3D.ray_intersects_triangle(Vector3(flat.x, 50.0, flat.y), Vector3.DOWN, a, b, c)
		if hit == null:
			continue
		var y: float = (hit as Vector3).y
		if y > best_y:
			best_y = y
			brightness = (tri[3] as Color).get_luminance()
	return brightness


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func doors() -> BuildingDoors:
	return screen().get_node("Doors") as BuildingDoors


func life() -> HouseLife:
	return screen().get_node("World/Houses") as HouseLife


func walker() -> Tamer:
	return screen().tamer()


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


## A save of made-up titans in a file of this checkout's own (user:// is shared by every copy).
func made_up_save() -> String:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	var file: String = "user://tests/%s/buildings-save.json" % checkout
	clear(file)
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	save.add_titan("diamondknite", "Testy")
	save.save_game()
	clear(file + ".bak")
	save.load_game()
	return file


func clear(file: String) -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func place(feet: Vector3, yaw: float = 0.0) -> void:
	walker().place_at(feet, yaw)
	screen().camera().snap()
	await steps(3)


func key(code: Key, pressed: bool) -> InputEventKey:
	var k := InputEventKey.new()
	k.physical_keycode = code
	k.keycode = code
	k.pressed = pressed
	return k


func stick_axis(axis: JoyAxis, value: float) -> InputEventJoypadMotion:
	var m := InputEventJoypadMotion.new()
	m.axis = axis
	m.axis_value = value
	return m


## Starts pushing the way `way` (a direction on the ground) with `input`: "keys", "pad" (the
## controller's left stick) or "stick" (the on-screen stick).
func push(input: String, way: Vector3) -> void:
	match input:
		"keys":
			await send(key(KEY_W if way.z < 0.0 else KEY_S, true))
		"pad":
			await send(stick_axis(JOY_AXIS_LEFT_Y, signf(way.z)))
		"stick":
			screen().stick().vector = Vector2(0.0, signf(way.z))


func let_go(input: String) -> void:
	match input:
		"keys":
			await send(key(KEY_W, false))
			await send(key(KEY_S, false))
		"pad":
			await send(stick_axis(JOY_AXIS_LEFT_Y, 0.0))
		"stick":
			screen().stick().vector = Vector2.ZERO
	await steps(2)


## Steps until `done` says true, at most `seconds`. True when it did.
func until(done: Callable, seconds: float) -> bool:
	for i: int in int(seconds * STEPS_PER_SECOND):
		if done.call():
			return true
		await physics_frame
	return done.call()


func contract_is_read() -> void:
	for name: String in BuildingList.NAMES:
		var building: Dictionary = BuildingList.building(name)
		check(BuildingList.valid(building), "%s follows the building contract (from its building.json or its placeholder)" % name)
		# The gym's hall is deeper: two battles stand before the leader's.
		var wanted := Vector2(9.0, 12.0) if name == "gym" else Vector2(9.0, 7.0)
		check(BuildingList.room_size(name) == wanted, "%s's room is %.0f by %.0f m" % [name, wanted.x, wanted.y])
	check(not BuildingList.valid({"footprint": [1, 2], "door": [0, 0], "room": [9, 7], "blocks": [], "spots": {"npc": [0, 0], "counter": [0, 0]}}), "a footprint without its height breaks the contract")
	check(not BuildingList.valid({"footprint": [1, 2, 3], "door": [0, 0], "room": [9, 7], "blocks": [[0, 0, 1]], "spots": {"npc": [0, 0], "counter": [0, 0]}}), "a block without its depth breaks the contract")
	check(BuildingList.valid({"footprint": [1, 2, 3], "door": [0, 0], "room": [9, 7], "blocks": [[0, 0, 1, 1]], "spots": {"npc": [0, 0], "counter": [0, 0]}}), "a whole building.json follows the contract")
	var named: Array[String] = []
	for house: Array in TownLayout.HOUSES:
		named.append(str(house[3]))
	named.sort()
	var names: Array[String] = BuildingList.NAMES.duplicate()
	names.sort()
	check(named == names, "each building has one house in the town (%s)" % [named])


func every_room_is_built() -> void:
	for name: String in BuildingList.NAMES:
		var room: Node3D = screen().get_node_or_null("World/Rooms/" + name.capitalize()) as Node3D
		check(room != null, "the %s room is in the scene" % name)
		if room == null:
			continue
		check(room.global_position.is_equal_approx(BuildingList.room_origin(name)), "the %s room stands at its place" % name)
		check(room.find_child("Npc", true, false) != null and room.find_child("Counter", true, false) != null, "the %s room has its Npc and Counter spots" % name)
		# A rounded block is several shapes (Block<n>Part<k>): count the blocks they belong to.
		var made: Dictionary[String, bool] = {}
		for shape: Node in room.get_node("Blocks").get_children():
			made[str(shape.name).get_slice("Part", 0)] = true
		check(made.size() == BuildingList.blocks(name).size(), "the %s room blocks each of its furniture boxes" % name)


## With the door shut the doorway blocks: pushing at it from the step goes nowhere until the door
## opens.
func doorway_is_shut_until_the_door_opens() -> void:
	var door: Array[Vector3] = TownLayout.door_of(0)
	await place(BuildingDoors.doorstep(0)[0])
	check(not life().doorway_open(0), "house 0's doorway is blocked while its door is shut")
	await push("keys", -door[1])
	await steps(int(STEPS_PER_SECOND * HouseLife.WAIT * 0.5))
	var local: Vector3 = (life().get_child(0) as Node3D).to_local(walker().global_position)
	check(local.z > TownLayout.door_offset(0).z, "the shut doorway stops the tamer at the house's front (%.2f m from its middle)" % local.z)
	await let_go("keys")
	await place(TownLayout.START)
	await steps(STEPS_PER_SECOND)


## From a little way out on house `index`'s door path, walks up the step and through the door.
func walk_in(index: int, input: String) -> void:
	var door: Array[Vector3] = TownLayout.door_of(index)
	var name: String = str(TownLayout.HOUSES[index][3])
	var trips: int = doors().trips_in
	await place(door[0] + door[1] * 3.0, atan2(door[1].x, door[1].z))
	await push(input, -door[1])
	var went: bool = await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE, WALK_IN_LIMIT)
	await let_go(input)
	check(went, "by %s, the tamer walks through house %d's door into the %s room" % [input, index, name])
	check(doors().trips_in == trips + 1, "one trip in (%d)" % (doors().trips_in - trips))
	var local: Vector3 = walker().global_position - BuildingList.room_origin(name)
	var half: Vector2 = BuildingList.room_size(name) / 2.0
	check(absf(local.x) < half.x and absf(local.z) < half.y and absf(local.y) < 0.1, "the tamer stands on the %s room's floor (%s)" % [name, local])
	check(walker().indoors, "the tamer knows it is indoors")
	check(not doors().outdoors_shown(), "the town is not drawn while the tamer is in a room")
	var sun: DirectionalLight3D = screen().get_node("World/Sun") as DirectionalLight3D
	var indoor: Dictionary = DayCycle.values_at(DayCycle.INDOOR_TIME)
	check(is_equal_approx(sun.light_energy, float(indoor.energy)), "the room has the indoor light, whatever the hour (sun %.2f, wants %.2f)" % [sun.light_energy, indoor.energy])
	check(screen().camera().room != null, "the camera frames the room")
	var aim: Vector3 = screen().camera().global_position - walker().global_position
	check(aim.length() < (FollowCamera.OFFSET - FollowCamera.LOOK_AT).length() * 0.85, "the camera comes in closer inside (%.1f m)" % aim.length())
	check(is_zero_approx(doors().darkness()), "the fade has cleared")
	check(not walker().held, "the player has the tamer back")


## Walks back out of the room and checks the tamer stands on house `index`'s step facing away.
func walk_out(index: int, input: String) -> void:
	var door: Array[Vector3] = TownLayout.door_of(index)
	await push(input, Vector3.BACK)
	var went: bool = await until(func() -> bool: return doors().trip == BuildingDoors.Trip.COMING_OUT, WALK_IN_LIMIT + 2.0)
	check(went, "by %s, walking down through the room's door gap leads out" % input)
	var step: Array = BuildingDoors.doorstep(index)
	var at: Vector3 = walker().global_position
	check(Vector2(at.x - step[0].x, at.z - step[0].z).length() < 0.2, "house %d: the tamer comes out onto the step (%.2f m off)" % [index, Vector2(at.x - step[0].x, at.z - step[0].z).length()])
	check(absf(angle_difference(walker().rotation.y, float(step[1]))) < 0.05, "house %d: the tamer faces away from the door (%.2f, wants %.2f)" % [index, walker().rotation.y, step[1]])
	var forward := Vector3(-sin(walker().rotation.y), 0.0, -cos(walker().rotation.y))
	check(forward.dot(door[1]) > 0.99, "house %d: facing away means facing out of the door" % index)
	check(life().door_open(index) > 0.9, "house %d's door stands open behind it" % index)
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.OUTSIDE, 1.0)
	await let_go(input)
	check(not walker().indoors and screen().camera().room == null, "outside again: the camera follows as in the town")
	check(doors().outdoors_shown(), "the town is drawn again")
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	check(not day.indoors and is_equal_approx((screen().get_node("World/Sun") as DirectionalLight3D).light_energy, float(DayCycle.values_at(day.time).energy)), "outside, the light is the hour's again")
	check(not walker().held, "the player has the tamer back outside")
	await steps(STEPS_PER_SECOND * 2)
	check(doors().trip == BuildingDoors.Trip.OUTSIDE, "standing on the step does not take the tamer back in")


## In building `index`'s room: the back wall, both side walls, the front either side of the gap and
## every furniture block stop the tamer. Each wall is walked at along a lane clear of furniture.
func walls_and_blocks_stop_the_tamer(index: int) -> void:
	await walk_in(index, "keys")
	var name: String = str(TownLayout.HOUSES[index][3])
	var origin: Vector3 = BuildingList.room_origin(name)
	var half: Vector2 = BuildingList.room_size(name) / 2.0
	var radius: float = BuildingDoors.TAMER_RADIUS
	# [wall, which way (on the floor), the key, how far the tamer's middle may get along that way].
	var walls: Array[Array] = [
		["back wall", Vector2(0.0, -1.0), KEY_W, half.y - radius],
		["left wall", Vector2(-1.0, 0.0), KEY_A, half.x - radius],
		["right wall", Vector2(1.0, 0.0), KEY_D, half.x - radius],
		["front beside the gap", Vector2(0.0, 1.0), KEY_S, half.y - radius],
	]
	for wall: Array in walls:
		var way: Vector2 = wall[1]
		var start: Variant = clear_lane(name, way)
		if start == null and way.y > 0.0:
			# The model's own front wall pieces are blocks (the shop's): then they hold the front.
			var edge: float = half.y - radius
			var x: float = BuildingList.DOOR_GAP / 2.0 + radius + 0.2
			check(blocked(name, Vector2(-x, edge), Rect2()) and blocked(name, Vector2(x, edge), Rect2()), "%s room: blocks line the front beside the gap" % name)
			continue
		check(start != null, "%s room: some lane to the %s is clear of furniture" % [name, wall[0]])
		if start == null:
			continue
		await place(origin + Vector3((start as Vector2).x, 0.0, (start as Vector2).y))
		await send(key(wall[2], true))
		await steps(STEPS_PER_SECOND * 3)
		await send(key(wall[2], false))
		var local: Vector3 = walker().global_position - origin
		var reach: float = Vector2(local.x, local.z).dot(way)
		check(reach <= float(wall[3]) + 0.05, "%s room: the %s stops the tamer (%.2f m out, wall at %.2f)" % [name, wall[0], reach, float(wall[3]) + radius])
		check(reach >= float(wall[3]) - 0.3, "%s room: the tamer got right up to the %s (%.2f m out)" % [name, wall[0], reach])
		check(doors().trip == BuildingDoors.Trip.INSIDE, "%s room: still inside after walking into the %s" % [name, wall[0]])
	# Each furniture block: walk at it from the south, or the north when the south has no room.
	for r: Rect2 in BuildingList.blocks(name):
		var from := Vector2(r.get_center().x, r.end.y + radius + 0.6)
		var key_code: Key = KEY_W
		if from.y > half.y - radius or blocked(name, from, r):
			from = Vector2(r.get_center().x, r.position.y - radius - 0.6)
			key_code = KEY_S
		if from.y < -half.y + radius or blocked(name, from, r) or absf(from.x) > half.x - radius:
			continue  # Against a wall on both sides: the walls hold the tamer off it.
		await place(origin + Vector3(from.x, 0.0, from.y))
		await send(key(key_code, true))
		await steps(STEPS_PER_SECOND * 2)
		await send(key(key_code, false))
		var local: Vector3 = walker().global_position - origin
		var grown: Rect2 = r.grow(radius - 0.05)
		check(not grown.has_point(Vector2(local.x, local.z)), "%s room: the block at %s stops the tamer (at %s)" % [name, r, local])
	await place(BuildingDoors.room_arrival(name))
	await walk_out(index, "keys")


## A spot from which the tamer can walk `way` to the wall without touching furniture (or the door gap,
## going south): the lane with the longest clear stretch reaching the wall, at least LANE long, or
## null when there is none.
const LANE: float = 1.0


func clear_lane(name: String, way: Vector2) -> Variant:
	var half: Vector2 = BuildingList.room_size(name) / 2.0
	var radius: float = BuildingDoors.TAMER_RADIUS + 0.1
	var across: Vector2 = Vector2(-way.y, way.x)
	var span: float = half.x if way.y != 0.0 else half.y
	var deep: float = (half.y if way.y != 0.0 else half.x) - radius
	var best: Variant = null
	var best_run: float = LANE
	var o: float = -span + radius
	while o <= span - radius:
		if not (way.y > 0.0 and absf(o) < BuildingList.DOOR_GAP / 2.0 + radius):
			# From the wall inwards, as far as the lane stays clear (at most 2.5 m).
			var run: float = 0.0
			while run < 2.5 and not blocked(name, across * o + way * (deep - run), Rect2()):
				run += 0.1
			if run > best_run:
				best_run = run
				best = across * o + way * (deep - run + 0.1)
		o += 0.1
	return best


## True when the tamer at `spot` (from the room's middle) would touch a block other than `except`.
func blocked(name: String, spot: Vector2, except: Rect2) -> bool:
	for r: Rect2 in BuildingList.blocks(name):
		if r != except and r.grow(BuildingDoors.TAMER_RADIUS + 0.05).has_point(spot):
			return true
	return false


## A second push, tap or bike press while the screen fades into a room starts nothing more: one trip
## in, the tamer in the room once, and the fade runs to its end.
func a_second_push_does_not_enter_twice() -> void:
	var door: Array[Vector3] = TownLayout.door_of(0)
	var trips: int = doors().trips_in
	await place(door[0] + door[1] * 3.0, atan2(door[1].x, door[1].z))
	await push("keys", -door[1])
	var started: bool = await until(func() -> bool: return doors().trip == BuildingDoors.Trip.GOING_IN, WALK_IN_LIMIT)
	check(started, "the trip in starts")
	# Mid fade: let go and push again, tap the stick, press the bike button.
	await let_go("keys")
	await push("keys", -door[1])
	screen().stick().vector = Vector2(0.0, -1.0)
	await send(key(KEY_B, true))
	await send(key(KEY_B, false))
	check(walker().held, "while it fades the player's input waits")
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE, 2.0)
	screen().stick().vector = Vector2.ZERO
	await let_go("keys")
	await steps(STEPS_PER_SECOND)
	check(doors().trips_in == trips + 1, "a second push during the fade does not enter twice (%d trips)" % (doors().trips_in - trips))
	check(not walker().is_riding(), "the bike press during the fade did nothing")
	check(doors().trip == BuildingDoors.Trip.INSIDE and doors().building == "home", "the tamer is in the home room, once")
	await place(BuildingDoors.room_arrival("home"))
	await walk_out(0, "keys")


## On the bike the open doorway stays blocked and says so; inside, getting on is refused.
func the_bike_stays_outside() -> void:
	var door: Array[Vector3] = TownLayout.door_of(0)
	await place(door[0] + door[1] * 4.0)
	await send(key(KEY_B, true))
	await send(key(KEY_B, false))
	await steps(STEPS_PER_SECOND)
	check(walker().is_riding(), "the tamer gets on the bike in front of house 0")
	await push("keys", -door[1])
	await steps(STEPS_PER_SECOND * 3)
	check(life().door_open(0) > 0.9, "the door opens for a rider on the step")
	check(not life().doorway_open(0), "but the doorway stays blocked to the bike")
	check((life().get_child(0).get_node("Bubble") as Label3D).visible, "and a bubble says the bike stays outside")
	check(doors().trip == BuildingDoors.Trip.OUTSIDE, "the tamer on the bike does not go in")
	await let_go("keys")
	await send(key(KEY_B, true))
	await send(key(KEY_B, false))
	await steps(STEPS_PER_SECOND * 2)
	check(not walker().is_riding(), "the tamer gets off")
	await walk_in(0, "keys")
	await send(key(KEY_B, true))
	await send(key(KEY_B, false))
	await steps(STEPS_PER_SECOND)
	check(not walker().is_riding(), "inside, the bike button does not get the tamer on a bike")
	await place(BuildingDoors.room_arrival("home"))
	await walk_out(0, "keys")


## Back to the menu from inside a room, then Story Mode again: the tamer starts in the town, on its
## start spot, outdoors, with the town camera.
func leaving_story_mode_from_a_room_starts_in_the_town() -> void:
	await walk_in(3, "keys")
	check(doors().is_inside(), "the tamer is in a room before leaving")
	await router.back()
	await settle()
	check(router.current == GameRouter.MENU, "Back from a room goes to the menu (got %s)" % router.current)
	await router.go("story")
	await settle()
	if screen() == null:
		check(false, "Story Mode opens again")
		return
	await steps(5)
	var at: Vector3 = walker().global_position
	check(at.distance_to(TownLayout.START) < 0.3, "coming back, the tamer starts in the town (at %s)" % at)
	check(not BuildingList.in_rooms(at) and not walker().indoors, "not in a room")
	check(doors().trip == BuildingDoors.Trip.OUTSIDE and screen().camera().room == null, "with the town's camera")
	# And not in a wall: it can walk.
	await send(key(KEY_W, true))
	await steps(STEPS_PER_SECOND)
	await send(key(KEY_W, false))
	check(walker().global_position.z < at.z - 1.0, "and it walks off freely (%.2f m)" % (at.z - walker().global_position.z))
