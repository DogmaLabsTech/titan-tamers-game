extends GameTest
## The houses feel lived in (scripts/story/house_life.gd): the front door opens when the tamer walks up
## and stands on the porch step (its doorway then opens to walk in: tests/story/test_buildings.gd
## walks through), and closes once it walks away (on a house facing south and on one
## turned round); a quick step past does not open it; every chimney puffs smoke that drifts with the
## wind and hides while its house fades; every house's windows glow.

const STEPS_PER_SECOND: int = 60

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	await router.go("story")
	await settle()
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	every_house_has_a_door_smoke_and_glow()
	shaders_and_code_share_one_wind()
	await smoke_drifts_with_the_wind()
	await smoke_hides_while_its_house_fades()
	await a_quick_step_does_not_open_the_door()
	for i: int in TownLayout.HOUSES.size():
		await door_opens_on_the_step_and_closes_after(i)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func life() -> HouseLife:
	return screen().get_node("World/Houses") as HouseLife


func house(index: int) -> Node3D:
	return life().get_child(index) as Node3D


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func place(feet: Vector3) -> void:
	screen().tamer().place_at(feet)
	screen().camera().snap()
	await steps(3)


func key(code: Key, pressed: bool) -> InputEventKey:
	var k := InputEventKey.new()
	k.physical_keycode = code
	k.keycode = code
	k.pressed = pressed
	return k


## Holds `code` down for `seconds` (the tamer walks), then lets go.
func walk(code: Key, seconds: float) -> void:
	await send(key(code, true))
	await steps(int(STEPS_PER_SECOND * seconds))
	await send(key(code, false))
	await steps(5)


## Where house `index`'s door is, in town, and which way is out of it.
func door_of(index: int) -> Array:
	var turned: float = deg_to_rad(float(TownLayout.HOUSES[index][2]))
	var door: Vector3 = (TownLayout.HOUSES[index][1] as Vector3) + TownLayout.door_offset(index).rotated(Vector3.UP, turned)
	return [door, Vector3.BACK.rotated(Vector3.UP, turned)]


func every_house_has_a_door_smoke_and_glow() -> void:
	for i: int in TownLayout.HOUSES.size():
		var door: Node3D = house(i).find_child("Door", true, false) as Node3D
		check(door is MeshInstance3D, "house %d has its own Door mesh" % i)
		if door != null:
			check(is_zero_approx(door.rotation.y), "house %d's door starts shut" % i)
		var smoke: CPUParticles3D = life().smoke_of(i)
		if not plain(i):
			check(smoke == null, "house %d (a building's own model, no chimney) does not smoke" % i)
		check(not plain(i) or (smoke != null and smoke.emitting and smoke.amount > 0), "house %d's chimney smokes" % i)
		if smoke != null:
			check(smoke.global_position.y > 4.6, "house %d's smoke starts above its chimney (%.2f m)" % [i, smoke.global_position.y])
		check(glows(house(i)), "house %d's windows glow" % i)


## True when one of the house's surfaces is the Glow material with its light on.
func glows(node: Node) -> bool:
	for found: Node in node.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (found as MeshInstance3D).mesh
		for s: int in mesh.get_surface_count():
			var material: BaseMaterial3D = mesh.surface_get_material(s) as BaseMaterial3D
			if material != null and material.resource_name == "Glow" and material.emission_enabled and material.emission_energy_multiplier > 0.0:
				return true
	return false


## The smoke (TownWind) and the swaying trees (town_wind.gdshaderinc) blow the same way with the same
## gust rhythm: the two copies of the numbers must match.
func shaders_and_code_share_one_wind() -> void:
	var include: String = FileAccess.get_file_as_string("res://assets/story/shaders/town_wind.gdshaderinc")
	var direction: String = "TOWN_WIND_DIR = vec2(%.2f, %.2f);" % [TownWind.DIRECTION.x, TownWind.DIRECTION.y]
	check(include.contains(direction), "the shaders' wind blows where TownWind's does (%s)" % direction)
	for speed: float in [TownWind.GUSTS, TownWind.DRIFTS]:
		var text: String = "TOWN_WIND_HOUR * %.1f" % speed
		check(include.contains(text), "the shaders' gusts use TownWind's speed (%s)" % text)
	check(include.contains("TOWN_WIND_HOUR = 6.28318531 / 3600.0;"), "the shaders' hour is TownWind.HOUR (one turn an hour)")
	var drift: String = "+ %.1f * sin(time" % TownWind.DRIFT_AMOUNT
	check(include.contains(drift), "the shaders' gusts drift as far as TownWind's (%s)" % drift)
	var sharp: String = "pow(max(wave, 0.0), %.1f)" % TownWind.SHARPNESS
	check(include.contains(sharp), "the shaders' gusts peak as sharply as TownWind's (%s)" % sharp)


func smoke_drifts_with_the_wind() -> void:
	await steps(2)
	var wind := Vector3(TownWind.DIRECTION.x, 0.0, TownWind.DIRECTION.y)
	for i: int in plain_houses():
		var pull: Vector3 = life().smoke_of(i).gravity
		check(pull.y > 0.0, "house %d's smoke rises (%.2f)" % [i, pull.y])
		check(Vector3(pull.x, 0.0, pull.z).dot(wind) > 0.05, "house %d's smoke drifts with the wind (%s)" % [i, pull])


## With the tamer just behind a plain house the house fades (SeeThrough) and its smoke hides, so the
## puffs never cover the tamer; once the tamer is clear the smoke shows again.
func smoke_hides_while_its_house_fades() -> void:
	if plain_houses().is_empty():
		return  # Every building has its own model: no chimney smokes.
	var p: int = plain_houses()[0]
	var other: int = (p + 1) % TownLayout.HOUSES.size()
	var box: AABB = TownLayout.house_box(p)
	await place(Vector3(box.get_center().x - 0.5, 0.0, box.position.z - 0.5))
	await steps(STEPS_PER_SECOND)
	var fade: float = screen().see_through().fade_of(house(p))
	check(fade > SeeThrough.SMOKE_HIDES, "house %d fades with the tamer behind it (%.2f)" % [p, fade])
	check(not life().smoke_of(p).visible, "house %d's smoke hides while the house is see-through" % p)
	check(is_equal_approx(glow_now(house(p)), glow_now(house(other))), "the windows in house %d's walls that stay glow as a solid house's (%.2f, %.2f)" % [p, glow_now(house(p)), glow_now(house(other))])
	await place(TownLayout.START)
	await steps(STEPS_PER_SECOND)
	check(life().smoke_of(p).visible, "house %d's smoke shows again once the tamer is clear" % p)


## True when house `index` stands as the plain house (its building's models are not made yet).
func plain(index: int) -> bool:
	return bool(TownLayout.house_shape(index)["plain"])


func plain_houses() -> Array[int]:
	var out: Array[int] = []
	for i: int in TownLayout.HOUSES.size():
		if plain(i):
			out.append(i)
	return out


## The open door lies inside the dark hall and never cuts into its walls. The hall
## (scripts/story/blender/build_town_pieces.py, doorway()) reaches 0.505 m either side of the door's
## middle and from the front wall (1.42 m out from the house's middle) 1.1 m in.
func door_stays_in_the_hall(index: int, hinge: Node3D) -> void:
	const HALL_HALF: float = 0.505
	const FRONT: float = 1.42
	const DEPTH: float = 1.1
	var side: float = TownLayout.door_offset(index).x - HALL_HALF
	var mesh: Mesh = (hinge as MeshInstance3D).mesh
	var lowest_x: float = INF
	var deepest: float = INF
	for i: int in mesh.get_surface_count():
		for point: Vector3 in mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
			var at: Vector3 = house(index).to_local(hinge.global_transform * point)
			lowest_x = minf(lowest_x, at.x)
			deepest = minf(deepest, at.z)
	check(lowest_x > side + 0.005, "house %d's open door stays off the hall's side wall (%.3f m, wall at %.3f)" % [index, lowest_x, side])
	check(deepest > FRONT - DEPTH, "house %d's open door stays inside the hall (reaches %.2f m, hall ends at %.2f)" % [index, deepest, FRONT - DEPTH])


## How brightly the house's glass glows as drawn now (its see-through copy while it fades).
func glow_now(node: Node) -> float:
	for found: Node in node.find_children("*", "MeshInstance3D", true, false):
		var shape: MeshInstance3D = found as MeshInstance3D
		for s: int in shape.mesh.get_surface_count():
			var own: BaseMaterial3D = shape.mesh.surface_get_material(s) as BaseMaterial3D
			var drawn: Material = shape.get_active_material(s)
			if own != null and own.resource_name == "Glow" and drawn != null:
				if drawn is ShaderMaterial:
					return float((drawn as ShaderMaterial).get_shader_parameter(&"emission_energy"))
				return (drawn as BaseMaterial3D).emission_energy_multiplier
	return -1.0


func a_quick_step_does_not_open_the_door() -> void:
	var door: Array = door_of(0)
	await place((door[0] as Vector3) + (door[1] as Vector3) * 0.5)
	await steps(int(STEPS_PER_SECOND * HouseLife.WAIT * 0.5))
	await place(TownLayout.START)
	await steps(STEPS_PER_SECOND)
	check(life().door_open(0) == 0.0, "walking over the step without stopping leaves the door shut (%.2f)" % life().door_open(0))


## Walks the tamer up the door path onto the step, waits, sees the door swung in; walks it away,
## sees the door shut.
func door_opens_on_the_step_and_closes_after(index: int) -> void:
	var door: Array = door_of(index)
	var out: Vector3 = door[1]
	var towards: Key = KEY_W if out.z > 0.0 else KEY_S
	var away: Key = KEY_S if out.z > 0.0 else KEY_W
	await place((door[0] as Vector3) + out * 2.5)
	check(life().door_open(index) == 0.0, "house %d's door is shut before the tamer comes" % index)
	await walk(towards, 1.0)
	var gap: float = (screen().tamer().global_position - (door[0] as Vector3)).dot(out)
	check(gap < 0.6, "the tamer walked up onto house %d's step (%.2f m off the door)" % [index, gap])
	await steps(STEPS_PER_SECOND * 3 / 2)
	var hinge: Node3D = house(index).find_child("Door", true, false) as Node3D
	check(life().door_open(index) == 1.0, "house %d's door opens while the tamer stands on the step (%.2f)" % [index, life().door_open(index)])
	check(is_equal_approx(hinge.rotation.y, deg_to_rad(HouseLife.OPEN_ANGLE)), "house %d's door has swung in on its hinge (%.1f degrees)" % [index, rad_to_deg(hinge.rotation.y)])
	check(not (house(index).get_node("Bubble") as Label3D).visible, "house %d shows no bubble to a tamer on foot" % index)
	check(life().doorway_open(index), "house %d's doorway opens with its door" % index)
	# A building's own model checks its hall in its own test (tests/story/test_building_<name>.gd).
	if plain(index):
		door_stays_in_the_hall(index, hinge)
	await walk(away, 1.5)
	await steps(STEPS_PER_SECOND * 3 / 2)
	check(life().door_open(index) == 0.0, "house %d's door shuts after the tamer walks away (%.2f)" % [index, life().door_open(index)])
	check(is_zero_approx(hinge.rotation.y), "house %d's door is back in its frame" % index)
	check(not life().doorway_open(index), "house %d's doorway blocks again once the door is shut" % index)
