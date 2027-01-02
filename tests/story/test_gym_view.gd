extends GymPlayKit
## What one sees in a gym, on the iPad's screen and a wide one: from the door the tamer and the member
## whose turn it is, whole; on each mat the tamer, whole, also over the box while someone talks; before
## the leader, both of them. In a usual room the camera keeps its usual framing.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
const TALL: float = 1.5
## Where the tamer is looked at: before the door, on each mat, at the counter (z in the room).
const DOOR: float = 5.2
const MATS: Array[float] = [4.0, 0.3]
## The most a dressed hall may hold, all of it at once with its people and titans: draw calls (mesh surfaces,
## shadows aside; the five hold 79 to 95) and triangles in full detail (210,000 to 220,000). On screen far
## figures are drawn simpler: gym_stills.gd prints each view's true cost, at most 79 calls and 109,000
## triangles in 1600x900 (docs/world-kit.md allows a view 245 and 132,000).
const MOST_DRAWS: int = 110
const MOST_TRIANGLES: int = 220000


func run() -> void:
	# Steers by the compass and checks what the high camera shows, so it opens with that one.
	FollowCamera.opens_with = FollowCamera.HIGH
	place = GamePlaces.HEARTHFIELD
	gym_id = GameGyms.FIRST
	a_usual_room_is_framed_as_before()
	if await open_gym("view", 1, []):
		party().set_flag(GymLife.HELLO + gym_id)
		await come_in(PAD)
		for size: Vector2i in SIZES:
			root.size = size
			await wait_frames(3)
			await look_round(size)
			await the_welcome_shows_the_leader(size)
		root.size = BASE_SIZE
		await arms_go_up(gym().figure_of(0), GymCheer.Move.CHEER, [true, true])
		await arms_go_up(gym().leader(), GymCheer.Move.WAVE, [false, true])
		fires_lean_back()
		await awake_only_with_the_tamer()
		await each_hall_keeps_its_budget()
	no_guest_spoils_the_story()
	finish()


## Counted, not drawn (no GPU needed), for each of the five gyms.
func each_hall_keeps_its_budget() -> void:
	for id: String in GameGyms.ORDER:
		# As after a trip there (the leader in that town's clothes), every gate open and its fires lit.
		for member: Dictionary in GameGyms.members_of(id):
			party().set_flag(GameGyms.beaten_flag(member["id"]))
		travel().area = GamePlaces.place_of_gym(id)
		story()._show_room_people()
		gym()._set_fans()
		await steps(2)
		var draws: int = 0
		var total: int = 0
		for found: Node in gym().room.find_children("*", "MeshInstance3D", true, false):
			var shape := found as MeshInstance3D
			if shape.mesh == null or not shape.is_visible_in_tree() or shape.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				continue
			# A second coat (GymOutfit's clothes) draws the mesh once more.
			var coats: int = 2 if shape.material_overlay != null else 1
			draws += shape.mesh.get_surface_count() * coats
			total += triangles(shape.mesh) * coats
		print("HALL COST %s triangles=%d draws=%d" % [id, total, draws])
		check(draws > 30 and draws <= MOST_DRAWS, "%s: the hall holds at most %d draw calls (%d)" % [id, MOST_DRAWS, draws])
		check(total <= MOST_TRIANGLES, "%s: the hall holds at most %d triangles (%d)" % [id, MOST_TRIANGLES, total])


static func triangles(mesh: Mesh) -> int:
	var count: int = 0
	for s: int in mesh.get_surface_count():
		var arrays: Array = mesh.surface_get_arrays(s)
		var indices: Variant = arrays[Mesh.ARRAY_INDEX]
		var corners: int = (indices as PackedInt32Array).size() if indices != null else 0
		count += (corners if corners > 0 else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()) / 3
	return count


func a_usual_room_is_framed_as_before() -> void:
	check(is_equal_approx(FollowCamera.room_follow(FollowCamera.ROOM_DEPTH), FollowCamera.ROOM_FOLLOW), "a room 7 m deep is followed as usual")
	check(FollowCamera.room_follow(12.0) > 0.5 and FollowCamera.room_follow(12.0) < 0.7, "the gym's hall is followed more (%.2f)" % FollowCamera.room_follow(12.0))


func look_round(size: Vector2i) -> void:
	var middle: Vector3 = gym().room.global_position
	await stand_at_z(middle, DOOR)
	seen_whole(screen().tamer().global_position, "the tamer at the door (%s)" % size)
	seen_whole(gym().figure_of(0).global_position, "the first member from the door (%s)" % size)
	# With both beaten nobody starts a fight while the tamer is looked at.
	party().set_flag("beat_gym_fern")
	party().set_flag("beat_gym_moss")
	gym().settle()
	for z: float in MATS:
		await stand_at_z(middle, z)
		seen_whole(screen().tamer().global_position, "the tamer at %.1f (%s)" % [z, size])
		story().tell([{"who": "Fern", "text": "Hi!"}] as Array[Dictionary])  # Not waited for: read below.
		await steps(4)
		screen().camera().snap()
		await wait_frames(4)
		check(screen().camera().room_lean > 0.0, "the camera leans while someone talks")
		var top: float = story().box.box.get_global_rect().position.y
		var feet: float = cam().unproject_position(screen().tamer().global_position).y
		check(feet < top, "the tamer's feet at %.1f are over the talk box (%.0f, its top %.0f; %s)" % [z, feet, top, size])
		story().box.speed_override = 6.0
		await read(PAD, "the test line")
		await steps(4)
		check(is_zero_approx(screen().camera().room_lean), "and back after it")
	var counter: Vector3 = (gym().room.find_child("Counter", true, false) as Node3D).global_position
	var npc: Vector3 = (gym().room.find_child("Npc", true, false) as Node3D).global_position
	await stand_at_z(middle, counter.z - middle.z)
	seen_whole(screen().tamer().global_position, "the tamer before the leader (%s)" % size)
	seen_whole(npc, "the leader (%s)" % size)
	party().flags.erase("beat_gym_fern")
	party().flags.erase("beat_gym_moss")
	await stand_at_z(middle, DOOR)
	gym().settle()


## However a fire is turned, its tip leans to the back wall: from the camera it stands up.
func fires_lean_back() -> void:
	var fires: Array[Node] = gym().room.get_node("Model").find_children("Flame*", "MeshInstance3D", true, false)
	check(fires.size() == 6, "six fires (%d)" % fires.size())
	for fire: Node in fires:
		var up: Vector3 = (fire as Node3D).global_basis.y.normalized()
		check(absf(up.x) < 0.02 and up.z < -0.3 and up.y > 0.5, "%s stands up as the camera sees it (%s)" % [fire.name, up])


## The titans on the benches and the members move while the tamer is in the gym, and only then.
func awake_only_with_the_tamer() -> void:
	check(gym()._fans.size() == 4, "a titan in every seat (%d)" % gym()._fans.size())
	var still: Callable = func() -> bool: return not gym().figure_of(0).player.active and gym()._fans.all(func(f: Node3D) -> bool: return not f.can_process())
	var lively: Callable = func() -> bool: return gym().figure_of(0).player.active and gym()._fans.all(func(f: Node3D) -> bool: return f.can_process())
	check(lively.call(), "everybody moves while the tamer is there")
	await out_of_room()
	await steps(4)
	check(still.call(), "nobody moves once the tamer is out")
	await come_in(PAD)
	check(lively.call(), "and they move again when the tamer comes back")


## No villain, and not the titan who comes down from the stars at the story's end, sits on a bench.
func no_guest_spoils_the_story() -> void:
	for type: String in GymLife.GUESTS:
		for id: String in GymLife.GUESTS[type]:
			check(TitanModel.has_model(id) and not FightPlaces.VILLAINS.has(id) and id != "diamondknite", "%s may sit in the %s gym" % [id, type])


## While the leader says hello to a new visitor at the door, the camera has them whole.
func the_welcome_shows_the_leader(size: Vector2i) -> void:
	gym()._lean = GymLife.WELCOME_LEAN
	await stand_at_z(gym().room.global_position, DOOR)
	seen_whole(gym().leader().global_position, "the leader saying hello (%s)" % size)
	gym()._lean = 0.0
	await steps(2)


## `person` throws up the arms that go with `move` (left, right), over what their model plays, and has
## them down again after.
func arms_go_up(person: Node3D, move: GymCheer.Move, raised: Array[bool]) -> void:
	var cheer: GymCheer = GymCheer.of(person)
	check(cheer != null, "%s has arms to move" % person.name)
	if cheer == null:
		return
	var over: Array[float] = [0.0, 0.0]
	var look: Callable = func() -> void:
		var bones: Skeleton3D = cheer.get_skeleton()
		for side: int in 2:
			var hand: Vector3 = bones.get_bone_global_pose(bones.find_bone(GymCheer.ARMS[side][2])).origin
			over[side] = hand.y - bones.get_bone_global_pose(bones.find_bone("neck")).origin.y
	cheer.modification_processed.connect(look)
	GymCheer.play(person, move, 0.6)
	await create_timer(0.4).timeout
	for side: int in 2:
		check((over[side] > 0.1) == raised[side], "%s: the %s hand is %s (%.2f m over the neck)" % [person.name, ["left", "right"][side], "up" if raised[side] else "down", over[side]])
	await create_timer(0.8).timeout
	check(is_zero_approx(cheer.amount()), "%s's arms are down again" % person.name)
	cheer.modification_processed.disconnect(look)


func cam() -> Camera3D:
	return screen().camera()


func stand_at_z(middle: Vector3, z: float) -> void:
	screen().tamer().place_at(middle + Vector3(0.0, 0.0, z), PI)
	await steps(3)
	screen().camera().snap()
	await wait_frames(4)


## Someone standing at `feet` is on the screen from their feet to the top of their head.
func seen_whole(feet: Vector3, what: String) -> void:
	var view := Rect2(Vector2.ZERO, root.get_visible_rect().size)
	for up: float in [0.0, TALL]:
		var at: Vector2 = cam().unproject_position(feet + Vector3.UP * up)
		check(view.has_point(at), "%s is in view (%s of %s)" % [what, at, view.size])
