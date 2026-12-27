extends "res://tests/story/test_shoulder_camera.gd"
## The world round the low camera a, and what the player sets for it: what hides the tamer opens, words keep a sensible
## size, the settings' speed and flip, the tamer's feet over the talk box, the ending's crests in the picture, closed
## rooms and Hearthfield's hidden edges. (How the camera itself moves: test_shoulder_camera.gd, whose helpers these are.)


func run() -> void:
	await open_story()
	await opens_what_hides_the_tamer()
	await words_keep_their_size()
	await a_wash_over_a_person_opens_too()
	an_include_asked_for_twice_is_there_twice()
	await turns_as_the_settings_say()
	await feet_stay_over_the_talk_box()
	await the_crests_are_in_the_picture()
	await rooms_are_closed()
	await the_edges_are_hidden()
	tidy()


func opens_what_hides_the_tamer() -> void:
	cam().set_style("a")
	await place(Vector3(0.0, 0.0, 5.0))
	cam().rig.look(0.0)
	await steps(30)
	var clear: ClearView = screen().get_node("ClearView") as ClearView
	var plain := StandardMaterial3D.new()
	var toon: Material = LookToon.toon_of(plain)
	var between: Vector3 = (cam().global_position + tamer().drawn_position() + Vector3.UP) / 2.0
	for kind: Array in [["a plain thing", plain, false], ["a toon thing", toon, false], ["a row of things", toon, true]]:
		var box := BoxMesh.new()
		box.size = Vector3(1.0, 2.0, 0.2)
		box.material = kind[1]
		var node: GeometryInstance3D = null
		if kind[2]:
			var row := MultiMeshInstance3D.new()
			row.multimesh = MultiMesh.new()
			row.multimesh.transform_format = MultiMesh.TRANSFORM_3D
			row.multimesh.mesh = box
			row.multimesh.instance_count = 1
			row.multimesh.set_instance_transform(0, Transform3D.IDENTITY)
			node = row
		else:
			var one := MeshInstance3D.new()
			one.mesh = box
			node = one
		screen().get_node("World").add_child(node)
		node.global_position = between
		await steps(90)
		check(clear.is_open(node) and look_of(node) is ShaderMaterial and look_of(node) != kind[1], "%s in front of the tamer is opened" % kind[0])
		check(look_of(node) is ShaderMaterial and (look_of(node) as ShaderMaterial).shader.code.contains("see_"), "%s: its twin has the hole" % kind[0])
		if not kind[2]:
			node.global_position = between + Vector3(8.0, 0.0, 0.0)
			await steps(90)
			check(not clear.is_open(node) and look_of(node) == kind[1], "%s out of the way has its own look back" % kind[0])
			node.global_position = between
			await steps(90)
		clear.put_back()
		check(not clear.is_open(node) and look_of(node) == kind[1], "%s can be put back at once (a trip does, before DayCycle looks)" % kind[0])
		await steps(3)
		check(clear.is_open(node), "%s is opened again after that" % kind[0])
		cam().set_style(FollowCamera.HIGH)
		await steps(3)
		check(not clear.is_open(node) and look_of(node) == kind[1], "%s is left alone by the high camera" % kind[0])
		cam().set_style("a")
		cam().rig.look(0.0)
		node.queue_free()
		await steps(5)


func look_of(node: GeometryInstance3D) -> Material:
	if node is MultiMeshInstance3D:
		return (node as MultiMeshInstance3D).multimesh.mesh.surface_get_material(0)
	return (node as MeshInstance3D).get_active_material(0)


func words_keep_their_size() -> void:
	var words: Label3D = screen().get_node("World/TravelSign") as Label3D
	var full: float = 0.006
	await place(words.global_position * Vector3(1.0, 0.0, 1.0) + Vector3(0.0, 0.0, 3.0))
	cam().rig.look(0.0)
	await steps(30)
	var far: float = cam().global_position.distance_to(words.global_position)
	check(far < 10.0 and absf(words.pixel_size - full * far / ClearView.WORDS_FROM) < 0.0003, "near the signpost its words shrink (%.4f at %.1f m)" % [words.pixel_size, far])


func a_wash_over_a_person_opens_too() -> void:
	await place(Vector3(0.0, 0.0, 5.0))
	cam().rig.look(0.0)
	await steps(30)
	var clear: ClearView = screen().get_node("ClearView") as ClearView
	var box := BoxMesh.new()
	box.size = Vector3(1.0, 2.0, 0.2)
	box.material = StandardMaterial3D.new()
	var node := MeshInstance3D.new()
	node.mesh = box
	var wash := StandardMaterial3D.new()
	wash.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	node.material_overlay = wash
	screen().get_node("World").add_child(node)
	node.global_position = (cam().global_position + tamer().drawn_position() + Vector3.UP) / 2.0
	await steps(90)
	check(clear.is_open(node) and node.material_overlay is ShaderMaterial, "the wash over a person is opened with them")
	clear.put_back()
	check(node.material_overlay == wash, "and is put back")
	node.free()


func an_include_asked_for_twice_is_there_twice() -> void:
	var seen: Array[String] = []
	var line: String = "#include \"%s\"\n" % ClearView.HOLE_SHADER
	var once: String = ClearView._written_out(line, [] as Array[String])
	var twice: String = ClearView._written_out(line + line, seen)
	check(once.length() > 100 and twice.length() >= once.length() * 2, "both are written out (%d, %d)" % [once.length(), twice.length()])


func turns_as_the_settings_say() -> void:
	var settings: GameSettings = GameAudio.of(root).settings
	var was: Array = [settings.view_speed, settings.view_flipped]
	await place(Vector3(0.0, 0.0, 5.0))
	var turned: Array[Vector2] = []
	for now: Array in [[1.0, false], [2.0, false], [1.0, true]]:
		settings.view_speed = now[0]
		settings.view_flipped = now[1]
		cam().rig.look(0.0, 10.0)
		await steps(2)
		cam().rig.turn_by(Vector2(40.0, 30.0))
		await steps(60)
		turned.append(Vector2(cam().rig.yaw, cam().rig.pitch - 10.0))
	settings.view_speed = was[0]
	settings.view_flipped = was[1]
	check(turned[0].y > 3.0 and absf(turned[1].x / turned[0].x - 2.0) < 0.05 and absf(turned[1].y / turned[0].y - 2.0) < 0.05, "twice the speed turns twice as far (%s)" % [turned])
	check(absf(turned[2].x - turned[0].x) < 0.01 and absf(turned[2].y + turned[0].y) < 0.3, "flipped, up is down and the sides stay (%s)" % [turned])


func feet_stay_over_the_talk_box() -> void:
	var was: TalkBox = cam().talk_box
	var box := TalkBox.new()
	screen().add_child(box)
	cam().talk_box = box
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	for size: Vector2i in [Vector2i(1366, 1024), Vector2i(1920, 1080)]:
		root.size = size
		for inside: String in ["", "gym", "shop"]:
			if inside.is_empty():
				await place(Vector3(0.0, 0.0, 5.0))
			else:
				doors.start_inside(inside, BuildingDoors.room_arrival(inside) + Vector3(0.0, 0.0, -1.5), 0.0)
			await steps(5)
			box.say([{"who": "Fern", "text": "Hi!"}] as Array[Dictionary])
			await steps(60)
			var top: float = box.box.get_global_rect().position.y
			var feet: float = cam().unproject_position(tamer().drawn_position()).y
			var head: Vector3 = tamer().drawn_position() + Vector3(0.0, 1.6, 0.0)
			check(feet < top and on_screen(head), "%s %s: the feet are over the talk box (%.0f, its top %.0f)" % [size, inside if not inside.is_empty() else "outdoors", feet, top])
			box.visible = false
			await steps(40)
			if not inside.is_empty():
				doors._back_in_town()
	root.size = BASE_SIZE
	cam().talk_box = was
	box.queue_free()


func the_crests_are_in_the_picture() -> void:
	await place(Vector3(0.0, 0.0, 5.0))
	var someone := Node3D.new()
	screen().get_node("World").add_child(someone)
	someone.global_position = tamer().global_position + Vector3(0.5, 0.0, -1.5)
	for pitch: float in [ShoulderRig.PITCH_UP, 10.0, ShoulderRig.PITCH_DOWN]:
		cam().rig.look(0.0, pitch)
		# As in the ending: Juno talks first, and the crests rise as the talk ends.
		cam().talk_with = someone
		await steps(30)
		cam().talk_with = null
		var glow: CrestsGlow = CrestsGlow.make(cam())
		screen().add_child(glow)
		await steps(roundi(CrestsGlow.FLASH_AT * 60.0) - 3)
		var out: int = glow.balls.filter(func(ball: MeshInstance3D) -> bool: return not on_screen(ball.global_position)).size()
		check(out == 0, "looking %.0f down before, all five crests are in the picture (%d out)" % [pitch, out])
		check(absf(cam().rig.pitch - float(cam().rig.framing["pitch"])) < 1.0, "and it looks level again for them, not as before the talk (%.1f)" % cam().rig.pitch)
		glow.free()
	someone.free()


func rooms_are_closed() -> void:
	var shell: RoomShell = screen().get_node("World/Rooms/RoomShell") as RoomShell
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	check(not shell.visible, "outdoors no ceiling is drawn")
	var band: Color = Color(0.4, 0.5, 0.25)
	var worn: Dictionary = shell._gym
	shell.wear(GymLife.LOOKS["nature"])
	check(shell._tinted("gym", band, "type").is_equal_approx(band), "Hearthfield's gym goes on in its own colours")
	shell.wear(GymLife.LOOKS["water"])
	check(shell._tinted("gym", band, "type").b > band.b + 0.1 and shell._tinted("shop", band) == band, "Shellport's in its blue, other rooms as they are")
	shell.wear(worn)
	for name: String in BuildingList.NAMES:
		doors.start_inside(name, BuildingDoors.room_arrival(name), 0.0)
		await steps(5)
		check(shell.visible and shell.position == BuildingList.room_origin(name) and shell.get_child_count() == 1, "the %s is closed" % name)
		# Rays from the furthest the camera stands out of the front meet it whichever way it turns.
		var half: Vector2 = BuildingList.room_size(name) / 2.0
		var faces: PackedVector3Array = (shell.get_child(0) as MeshInstance3D).mesh.get_faces()
		var open: int = 0
		for yaw: int in range(0, 360, 5):
			for tilt: int in [-80, -30, 0, 20, 40, 80]:
				var way: Vector3 = Basis(Vector3.UP, deg_to_rad(yaw)) * Basis(Vector3.RIGHT, deg_to_rad(tilt)) * Vector3.FORWARD
				# Only where it looks out of the model: past the front, or over the walls.
				var from := Vector3(0.0, 1.8, half.y + ShoulderRig.ROOM_FRONT)
				if way.z < 0.0 and tilt <= 20 and absf(from.x + way.x / -way.z * ShoulderRig.ROOM_FRONT) < half.x:
					continue
				var met: bool = false
				for i: int in range(0, faces.size(), 3):
					if Geometry3D.ray_intersects_triangle(from, way, faces[i], faces[i + 1], faces[i + 2]) != null:
						met = true
						break
				if not met:
					open += 1
		check(open == 0, "the %s has no gap past its front (%d of 432 ways)" % [name, open])
		check(ShoulderRig.ROOM_FRONT < RoomShell.ON, "further than the camera stands back")
		cam().set_style(FollowCamera.HIGH)
		await steps(3)
		check(not shell.visible, "the high camera looks in from above (%s)" % name)
		cam().set_style("a")
		doors._back_in_town()
		await steps(3)


func the_edges_are_hidden() -> void:
	var edges: HearthEdges = screen().get_node("World/HearthEdges") as HearthEdges
	var grown: Node3D = edges.get_node("Grown") as Node3D
	check(grown.is_visible_in_tree() and grown.get_child_count() == 7, "treelines, a belt of trees and five overgrown hedges (%d)" % grown.get_child_count())
	var wrong: int = 0
	var west: MultiMesh = (grown.get_node("ShrubsTownWest") as MultiMeshInstance3D).multimesh
	check(edges.spots["TownWest"].size() == west.instance_count and west.instance_count > 40, "the west hedge is grown over")
	for spot: Transform3D in edges.spots["TownWest"]:
		var box: AABB = spot * west.mesh.get_aabb()
		if box.end.z > -8.0 and box.position.z < 2.0 and box.end.x > -17.5:
			wrong += 1
	check(wrong == 0, "no shrub pokes through the mural (%d do)" % wrong)
	cam().set_style(FollowCamera.HIGH)
	await steps(2)
	check(not grown.visible, "the high camera draws none of it")
	cam().set_style("a")
	await steps(2)
	check(grown.visible, "back with the low camera")
