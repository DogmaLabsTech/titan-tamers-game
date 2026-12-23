class_name RoomWalkKit
extends GameTest
## One building's room walked by the player's own input (the on-screen stick, steered along the
## widest way RoomFloorKit finds; no moving the tamer by hand): from just inside the door to every
## place the player wants to reach (RoomFloorKit.TARGETS) and back out through the door gap, never
## stuck on the way; every walkway the picture shows open is open to the tamer, and the ways to the
## targets are at least RoomFloorKit.WALKWAY wide (the narrowest printed); no block reaches more than
## OVERHANG past the furniture the model shows; walking into each block's corners on a slant slides
## round them; and the visit leaves the save file byte for byte as it was. Each test_room_walk_<name>.gd
## sets `building`. Uses a made-up save of its own, never the player's.

const STEPS_PER_SECOND: int = 60
## How far a block may reach past the furniture shown (metres; the grid's own step on top).
const OVERHANG: float = 0.15
## A target is reached when the tamer's middle is this close to its stand spot; the stand spot is at
## most REACH from the target's near edge.
const ARRIVED: float = 0.2
const REACH: float = 0.75
## How far ahead along the way the stick aims (metres) and how hard it is pushed (a walk).
const LOOK_AHEAD: float = 0.5
const PUSH: float = 0.6
## Pushing, the tamer is stuck when it moves less than STUCK_MOVE in STUCK_TIME seconds.
const STUCK_MOVE: float = 0.05
## (Long enough for the tamer to turn round on the spot, which it does before walking back.)
const STUCK_TIME: float = 1.0
## Walking at a block's corner on a slant: from this far back, the tamer's middle passing this far
## from the corner (its radius is 0.35, so each pass runs into the corner), both ways.
const SLANT_BACK: float = 1.2
const SLANT_PASSES: Array[float] = [0.15]
## The game runs this many times as fast for the walks: physics ticks this much more often, each
## the same 1/60 s of game time (Engine.time_scale), so the tamer moves exactly as it does in play.
const SPEED_UP: int = 4
## ... and after SLANT_TIME seconds it must be this far along its way (it slid round, not stuck).
const SLANT_TIME: float = 2.5
const SLANT_GONE: float = 1.6

var building: String = ""
var router: GameRouter
var kit: RoomFloorKit
var origin: Vector3


func run() -> void:
	router = GameRouter.of(root)
	var save_file: String = made_up_save()
	var before: PackedByteArray = FileAccess.get_file_as_bytes(save_file)
	check(not before.is_empty(), "the made-up save was written (%s)" % save_file)
	await router.go("story")
	await steps(5)
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	var normal_steps: int = Engine.max_physics_steps_per_frame
	Engine.physics_ticks_per_second = STEPS_PER_SECOND * SPEED_UP
	Engine.max_physics_steps_per_frame = 8 * SPEED_UP
	Engine.time_scale = SPEED_UP
	use_building(building)
	blocks_hug_the_furniture()
	arrival_is_clear()
	open_floor_is_open()
	await walk_to_every_target()
	await corners_slide()
	Engine.physics_ticks_per_second = STEPS_PER_SECOND
	Engine.max_physics_steps_per_frame = normal_steps
	Engine.time_scale = 1.0
	check(FileAccess.get_file_as_bytes(save_file) == before, "%s: the visit leaves the save file byte for byte the same" % building)
	check(not FileAccess.file_exists(save_file + ".bak"), "%s: nothing was saved (no backup made)" % building)
	clear(save_file)


## Measures building `name`'s room (in the open Story Mode) for the walks.
func use_building(name: String) -> void:
	building = name
	origin = BuildingList.room_origin(name)
	kit = RoomFloorKit.new(screen().get_node("World/Rooms/" + name.capitalize()) as Node3D, name)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func doors() -> BuildingDoors:
	return screen().get_node("Doors") as BuildingDoors


func walker() -> Tamer:
	return screen().tamer()


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func made_up_save() -> String:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	var file: String = "user://tests/%s/room-walk-%s-save.json" % [checkout, building]
	clear(file)
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	save.add_titan("diamondknite", "Zorblax")
	save.save_game()
	clear(file + ".bak")
	save.load_game()
	return file


func clear(file: String) -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


## Where the tamer stands now, on the room's floor.
func here() -> Vector2:
	var at: Vector3 = walker().global_position - origin
	return Vector2(at.x, at.z)


## Just out of the room's door gap, on the room's floor: where the ways in are measured from.
func door() -> Vector2:
	return Vector2(0.0, kit.half.y + RoomFloorKit.OUT_PAST - RoomFloorKit.CELL)


## Where the player comes in: the doors' arrival spot, on the room's floor.
func arrival() -> Vector2:
	var at: Vector3 = BuildingDoors.room_arrival(building) - origin
	return Vector2(at.x, at.z)


func blocks_hug_the_furniture() -> void:
	var worst: float = 0.0
	for s: Array in kit.blocks():
		var past: float = kit.overhang(s)
		worst = maxf(worst, past)
		check(past <= OVERHANG + RoomFloorKit.CELL, "%s: the block at %s reaches %.2f m past the furniture shown (at most %.2f)" % [building, s[0], past, OVERHANG])
	print("%s: blocks reach at most %.2f m past the furniture shown" % [building, worst])


## The doors put the tamer just inside the door gap clear of every block (BuildingDoors.room_arrival).
func arrival_is_clear() -> void:
	var gap: float = kit.gap_at(arrival())
	check(gap >= RoomFloorKit.RADIUS, "%s: the tamer arrives clear of the furniture (%.2f m from it at %s)" % [building, gap, arrival()])


func open_floor_is_open() -> void:
	var reach: Dictionary[int, bool] = kit.reachable(arrival())
	var open: Dictionary[int, bool] = kit.open_in_picture(RoomFloorKit.WALKWAY)
	check(not open.is_empty(), "%s: the picture shows a walkway in from the door" % building)
	var shut: Array[Vector2] = []
	for i: int in open:
		if not reach.has(i):
			shut.append(kit.spot_of(i))
	check(shut.is_empty(), "%s: every walkway the picture shows open is open to the tamer (%d spots shut, the first %s)" % [building, shut.size(), shut.slice(0, 3)])


## The ways from the door to each target are wide enough; then one walk by the stick: in from the
## door, to each target in turn, and back out through the door gap.
func walk_to_every_target() -> void:
	var narrowest: float = INF
	var between: float = INF
	var stands: Array[Vector2] = []
	for target: Array in RoomFloorKit.TARGETS[building]:
		var what: String = target[0]
		var near: Vector2 = target[1]
		var stand: Vector2 = kit.stand_spot(near, arrival(), RoomFloorKit.WAY_GAP)
		stands.append(stand)
		check(stand.distance_to(near) <= REACH, "%s: the tamer can stand by the %s (%.2f m from it, at most %.2f)" % [building, what, stand.distance_to(near), REACH])
		var way_in: Array = kit.widest_way(door(), stand)
		var wide: float = 2.0 * float(way_in[0])
		narrowest = minf(narrowest, wide)
		between = minf(between, middle_width(way_in))
		check(wide >= RoomFloorKit.WALKWAY - 0.001, "%s: the way in to the %s is %.2f m wide (at least %.2f; narrowest at %s)" % [building, what, wide, RoomFloorKit.WALKWAY, way_in[2] if way_in.size() > 2 else null])
	print("%s: the narrowest way to a target is %.2f m (its ends, where the tamer stands by the furniture, count); away from the ends the narrowest walkway is %.2f m" % [building, narrowest, between])
	await come_in()
	for k: int in stands.size():
		var what: String = RoomFloorKit.TARGETS[building][k][0]
		var way: Array = kit.widest_way(here(), stands[k])
		check(float(way[0]) >= 0.0, "%s: there is a way on to the %s from %s" % [building, what, here()])
		if float(way[0]) < 0.0:
			continue
		var reached: bool = await follow(way[1], what)
		check(reached, "%s: walking by the stick reaches the %s (stopped at %s, wants %s)" % [building, what, here(), stands[k]])
	var way_out: Array = kit.widest_way(here(), door())
	check(float(way_out[0]) >= 0.0, "%s: there is a way out from the last target" % building)
	if float(way_out[0]) < 0.0:
		return
	var left: bool = await follow(way_out[1], "door (going out)", true)
	check(left, "%s: walking by the stick from the last target back out through the door leaves the room" % building)


## Starts each trip just inside the door, facing in, as walking in leaves the tamer.
func come_in() -> void:
	screen().stick().vector = Vector2.ZERO
	doors().start_inside(building, BuildingDoors.room_arrival(building), 0.0)
	screen().camera().snap()
	await steps(3)


## Steers the stick along `path` (spots on the floor) until the tamer is at its end (or, with
## `out`, has left the room). False when it got stuck or ran out of time.
func follow(path: Array, what: String, out: bool = false) -> bool:
	var last: Vector2 = path[path.size() - 1]
	var limit: int = int((path.size() * RoomFloorKit.CELL * 2.0 + 4.0) * STEPS_PER_SECOND)
	var since: Vector2 = here()
	var still: int = 0
	var k: int = 0
	var done: bool = false
	for step: int in limit:
		if out and doors().trip != BuildingDoors.Trip.INSIDE:
			done = true
			break
		if not out and here().distance_to(last) <= ARRIVED:
			done = true
			break
		# Aim LOOK_AHEAD along the way from its spot nearest the tamer.
		while k < path.size() - 1 and (path[k] as Vector2).distance_to(here()) < LOOK_AHEAD:
			k += 1
		var aim: Vector2 = (path[k] as Vector2) - here()
		screen().stick().vector = aim.normalized() * PUSH if aim.length() > 0.01 else Vector2.ZERO
		await physics_frame
		still += 1
		if here().distance_to(since) >= STUCK_MOVE:
			since = here()
			still = 0
		elif still > int(STUCK_TIME * STEPS_PER_SECOND):
			push_warning("%s: stuck going to the %s at %s" % [building, what, here()])
			break
	screen().stick().vector = Vector2.ZERO
	if out:
		await until_outside()
	else:
		await steps(10)
	return done


func until_outside() -> void:
	for i: int in STEPS_PER_SECOND * 3:
		if doors().trip == BuildingDoors.Trip.OUTSIDE:
			return
		await physics_frame


## Each block corner with floor round it: walked at on a slant (45 degrees to both its sides),
## passing it SLANT_PASSES out on either side; the tamer slides round and goes on.
func corners_slide() -> void:
	await come_in()
	# Rounded blocks have no corner to catch on; their straight parts' corners are inside them.
	for s: Array in kit.box_blocks():
		var middle: Vector2 = s[0]
		var h: Vector2 = s[1]
		for sign: Vector2 in [Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, -1)]:
			var corner: Vector2 = middle + h * sign
			var out_way: Vector2 = sign.normalized()
			for pass_by: float in SLANT_PASSES:
				for way: float in [1.0, -1.0]:
					# Going across out_way (45 degrees to both of the block's sides), passing pass_by from it.
					var along: Vector2 = Vector2(-out_way.y, out_way.x) * way
					var from: Vector2 = corner + out_way * pass_by - along * SLANT_BACK
					var to: Vector2 = corner + out_way * pass_by + along * SLANT_BACK
					if not clear_line(from, to, s):
						continue  # No room to walk this pass (a wall or other furniture there).
					if doors().trip != BuildingDoors.Trip.INSIDE:
						await come_in()
					walker().place_at(origin + Vector3(from.x, 0.0, from.y), Tamer.facing_of(along))
					await steps(3)
					screen().stick().vector = along * PUSH
					for t: int in int(SLANT_TIME * STEPS_PER_SECOND):
						await physics_frame
						if (here() - from).dot(along) >= SLANT_GONE:
							break
					screen().stick().vector = Vector2.ZERO
					var gone: float = (here() - from).dot(along)
					check(gone >= SLANT_GONE, "%s: walking past the corner %s of the block at %s on a slant (%.2f m from it) slides round it (got %.2f m along)" % [building, corner, middle, pass_by, gone])
					await steps(20)


## True when the tamer can walk the straight line `from` to `to` on the floor touching nothing but
## block `except`.
func clear_line(from: Vector2, to: Vector2, except: Array) -> bool:
	var n: int = ceili(from.distance_to(to) / RoomFloorKit.CELL)
	for t: int in n + 1:
		var p: Vector2 = from.lerp(to, float(t) / n)
		if p.y > kit.half.y - RoomFloorKit.RADIUS:
			return false
		for s: Array in kit.shapes:
			if s != except and RoomFloorKit.shape_gap(s, p) < RoomFloorKit.RADIUS + 0.05:
				return false
	return true


## How wide way `way` (from RoomFloorKit.widest_way) is at its narrowest, leaving out the spots
## within ENDS of either end (where the tamer stands up close to the furniture).
const ENDS: float = 0.6


func middle_width(way: Array) -> float:
	var spots: Array = way[1]
	if spots.is_empty():
		return 0.0
	var first: Vector2 = spots[0]
	var last: Vector2 = spots[spots.size() - 1]
	var narrowest: float = INF
	for p: Vector2 in spots:
		if p.distance_to(first) > ENDS and p.distance_to(last) > ENDS:
			narrowest = minf(narrowest, kit.gap[kit.index_of(p)])
	return 2.0 * narrowest
