extends WildTestKit
## The town gate: shut, it stops the tamer; when the tamer walks up, its doors swing open away from
## the tamer and it walks through into the wild area; once the tamer has walked off it shuts again;
## walking back south through it brings the tamer into town right at the gate. Standing just north
## of the gate, the gate fades so it never hides the tamer. Held shut, it never closes on a tamer in
## the doorway: a closing gate opens again when the tamer steps in, and doors that already went solid
## let go of it at once.


func run() -> void:
	# Steers by the compass and checks how the gate fades, both the high camera's.
	FollowCamera.opens_with = FollowCamera.HIGH
	if not await open_story():
		return
	await shut_gate_stops_the_tamer()
	await gate_opens_and_lets_the_tamer_into_the_wild()
	await gate_shuts_behind_the_tamer()
	await back_through_the_gate_to_town()
	await gate_fades_in_front_of_the_tamer()
	await held_shut_gate_waits_for_the_doorway()
	await closing_gate_reopens_for_the_doorway()


func shut_gate_stops_the_tamer() -> void:
	gate().keep_closed = true
	await place(0.0, -13.0)
	await walk(Vector2.UP, STEPS_PER_SECOND * 2)
	var face: float = TownLayout.GATE_POSITION.z + 0.15
	check(gate().open_amount() == 0.0, "a gate held shut stays shut with the tamer at it")
	check(gate().doors_block(), "the shut doors block the doorway")
	check(tamer().global_position.z > face + TAMER_RADIUS - 0.05, "the shut gate stops the tamer (at z %.2f, doors at %.2f)" % [tamer().global_position.z, face])
	check(tamer().global_position.z < face + TAMER_RADIUS + 0.4, "the tamer walked right up to the doors (at z %.2f)" % tamer().global_position.z)
	gate().keep_closed = false
	await steps(10)


func gate_opens_and_lets_the_tamer_into_the_wild() -> void:
	await place(0.0, -9.0)
	await steps(STEPS_PER_SECOND)
	check(gate().open_amount() == 0.0, "the gate is shut while the tamer is far away (%.2f)" % gate().open_amount())
	var widest: Array[float] = [0.0]
	var turned: Array[float] = [0.0]
	var blocked_at: Array[float] = [-1.0]
	var watch := func(at: Vector3) -> void:
		widest[0] = maxf(widest[0], gate().open_amount())
		turned[0] = maxf(turned[0], gate().door_angle())
		if gate().doors_block() and absf(at.z - TownLayout.GATE_POSITION.z) < 0.5:
			blocked_at[0] = at.z
	await walk(Vector2.UP, STEPS_PER_SECOND * 3, watch)
	check(widest[0] > 0.99, "the doors swing all the way open as the tamer comes (%.2f)" % widest[0])
	check(gate().swing() > 0.0, "coming from the town, the doors swing north, away from the tamer")
	check(turned[0] > deg_to_rad(80.0), "the left door turned past 80 degrees (%.0f)" % rad_to_deg(turned[0]))
	check(blocked_at[0] < 0.0, "the doors never stood in the tamer's way while it walked through")
	var at: Vector3 = tamer().global_position
	check(at.z < TownLayout.GATE_POSITION.z - 2.0, "the tamer walked through the gate into the wild area (at z %.2f)" % at.z)
	check(absf(at.y - WildLayout.height(at.x, at.z)) < 0.15, "it walks on the wild area's ground (feet %.2f, ground %.2f)" % [at.y, WildLayout.height(at.x, at.z)])


func gate_shuts_behind_the_tamer() -> void:
	await walk(Vector2.UP, STEPS_PER_SECOND)
	var away: float = flat(tamer().global_position - gate().global_position).length()
	check(away > Gate.CLOSE_DISTANCE, "the tamer walked off (%.1f m from the gate)" % away)
	await steps(int(Gate.SWING_TIME * STEPS_PER_SECOND) + 10)
	check(gate().open_amount() == 0.0, "the gate shut behind the tamer (%.2f)" % gate().open_amount())
	check(gate().doors_block(), "the shut doors block again")


func back_through_the_gate_to_town() -> void:
	await place(0.0, -26.0)
	var swung: Array[float] = [0.0]
	var watch := func(_at: Vector3) -> void:
		if gate().open_amount() > 0.5:
			swung[0] = gate().swing()
	var reached: bool = await walk_to(Vector2(0.0, -14.0), 6.0, 0.6, watch)
	check(reached, "walking south from the wild area, the tamer comes back through the gate (at %s)" % tamer().global_position)
	check(swung[0] < 0.0, "coming from the wild, the doors swing south, away from the tamer")
	var at: Vector3 = tamer().global_position
	check(at.z > TownLayout.GATE_POSITION.z + 2.0 and at.z < TownLayout.GATE_POSITION.z + 6.0, "the tamer is back in town, by the gate (z %.2f)" % at.z)
	check(absf(at.x) < TownLayout.PATH_WIDTH / 2.0, "on the town's main path below the gate (x %.2f)" % at.x)
	check(absf(at.y) < 0.1, "on the town's flat ground (y %.2f)" % at.y)
	await steps(STEPS_PER_SECOND)


func gate_fades_in_front_of_the_tamer() -> void:
	await place(0.0, TownLayout.GATE_POSITION.z - 1.3)
	await steps(STEPS_PER_SECOND / 2)
	var fader: SeeThrough = screen().see_through()
	check(fader.fade_of(gate()) > 0.5, "just north of the gate, the gate fades (%.2f)" % fader.fade_of(gate()))
	await place(0.0, -8.0)
	await steps(STEPS_PER_SECOND / 2)
	check(fader.fade_of(gate()) == 0.0, "back in town the gate is solid again (%.2f)" % fader.fade_of(gate()))


## Holding the gate shut while the tamer stands in the open doorway waits until it has stepped out,
## so the doors never close on it.
func held_shut_gate_waits_for_the_doorway() -> void:
	await place(0.0, TownLayout.GATE_POSITION.z)
	await steps(int(Gate.SWING_TIME * STEPS_PER_SECOND) + 10)
	check(gate().open_amount() == 1.0, "with the tamer in the doorway the gate stands open")
	gate().keep_closed = true
	await steps(int(Gate.SWING_TIME * STEPS_PER_SECOND) + 10)
	check(not gate().doors_block() and gate().open_amount() == 1.0, "held shut, the gate still waits while the tamer is in the doorway")
	await place(0.0, TownLayout.GATE_POSITION.z + 3.0)
	await steps(int(Gate.SWING_TIME * STEPS_PER_SECOND) + 10)
	check(gate().open_amount() == 0.0 and gate().doors_block(), "once the tamer has stepped out, the held gate shuts")
	gate().keep_closed = false


## Held shut, the gate starts closing with the tamer just outside the doorway; the tamer steps in
## before the doors turn solid: they open again and never turn solid on it.
func closing_gate_reopens_for_the_doorway() -> void:
	await place(0.0, TownLayout.GATE_POSITION.z)
	await steps(int(Gate.SWING_TIME * STEPS_PER_SECOND) + 10)
	check(gate().open_amount() == 1.0, "the gate stands open for the closing test")
	await place(0.0, TownLayout.GATE_POSITION.z + 1.0)
	gate().keep_closed = true
	while gate().open_amount() >= 1.0:
		await physics_frame
	check(gate().open_amount() >= Gate.PASSABLE_FROM and not gate().doors_block(), "held shut, the gate starts closing but is not solid yet (%.2f)" % gate().open_amount())
	await place(0.0, TownLayout.GATE_POSITION.z)
	var solid_on_tamer: Array[bool] = [false]
	for i: int in int(Gate.SWING_TIME * STEPS_PER_SECOND) + 10:
		await physics_frame
		if gate().doors_block():
			solid_on_tamer[0] = true
	check(not solid_on_tamer[0], "the doors never turn solid on the tamer in the doorway")
	check(gate().open_amount() == 1.0, "with the tamer back in the doorway the gate opens again (%.2f)" % gate().open_amount())
	await place(0.0, TownLayout.GATE_POSITION.z + 3.0)
	await steps(int(Gate.SWING_TIME * STEPS_PER_SECOND) + 10)
	check(gate().open_amount() == 0.0 and gate().doors_block(), "once the tamer has stepped out, the held gate shuts")
	gate().keep_closed = false
	await solid_doors_let_go_of_the_tamer()


## Held shut and already solid (part closed, or fully shut), the doors let go of a tamer that ends up
## in the doorway at once, and open again for it.
func solid_doors_let_go_of_the_tamer() -> void:
	for shut_fully: bool in [false, true]:
		await place(0.0, TownLayout.GATE_POSITION.z)
		await steps(int(Gate.SWING_TIME * STEPS_PER_SECOND) + 10)
		await place(0.0, TownLayout.GATE_POSITION.z + 1.0)
		gate().keep_closed = true
		while not gate().doors_block() or (shut_fully and gate().open_amount() > 0.0):
			await physics_frame
		var how: String = "fully shut" if shut_fully else "part closed (%.2f open)" % gate().open_amount()
		tamer().place_at(Vector3(0.0, 0.0, TownLayout.GATE_POSITION.z))
		await steps(2)
		# The Gate comes before the Tamer in the scene, so it lets go in the same physics frame,
		# before the solid box could push the tamer out; check that premise so a change shows clearly.
		check(gate().tamer_in_doorway(), "the tamer is still in the doorway after the teleport (%s)" % how)
		check(not gate().doors_block(), "doors %s let go of a tamer in the doorway at once" % how)
		await steps(int(Gate.SWING_TIME * STEPS_PER_SECOND) + 10)
		check(gate().open_amount() == 1.0 and not gate().doors_block(), "and open again for it (%s)" % how)
		await place(0.0, TownLayout.GATE_POSITION.z + 3.0)
		await steps(int(Gate.SWING_TIME * STEPS_PER_SECOND) + 10)
		gate().keep_closed = false
