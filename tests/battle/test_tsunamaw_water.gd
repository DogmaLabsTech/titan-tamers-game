extends "res://tests/battle/test_dodge_counter.gd"
## The water Tsunamaw stands in moves by itself (TitanSurf): it takes the stiff ring's place on every Tsunamaw, lies calm round one
## that waits, hangs behind and rises as it dodges, counters, attacks and is hit, splashes as it lands, and is calm again after. And no other titan has any.


func run() -> void:
	titans = GameTitans.of(root)
	await every_tsunamaw_has_it()
	await it_follows_a_walk()
	await a_figure_put_elsewhere_drags_nothing()
	await stirred_by("dodge")
	await stirred_by("counter")
	await stirred_by("hit")


func every_tsunamaw_has_it() -> void:
	var stiff: MeshInstance3D = ((load(TitanModel.path_for("tsunamaw")) as PackedScene).instantiate()).find_children("*", "MeshInstance3D", true, false).front()
	var before: int = stiff.mesh.get_surface_count()
	stiff.owner.free()
	for dark: bool in [false, true]:
		var figure: TitanFigure = a_figure("tsunamaw", dark)
		await wait_frames(3)
		var surf: TitanSurf = TitanSurf.of(figure.model)
		check(surf != null, "Tsunamaw stands in moving water")
		var body: MeshInstance3D = null
		for mesh: MeshInstance3D in figure.model.find_children("*", "MeshInstance3D", true, false):
			if mesh.skin != null:
				body = mesh
		check(body.mesh.get_surface_count() == before - 2, "and its stiff wave and foam are gone (%d of %d parts left)" % [body.mesh.get_surface_count(), before])
		var look := surf.get_surface_override_material(0) as ShaderMaterial
		check(look != null and look.shader.resource_path == (NightDust.SURF_SHADER if dark else LookToon.SURF_SHADER), "it is drawn as water%s" % (" under nightdust" if dark else ""))
		check(look.shader.resource_path in DayCycle.SHADE_SHADERS and look.shader.resource_path in DayCycle.BACK_SHADERS, "which the hour lights")
		check(surf.stir < 0.1 and surf.lift < 0.02, "it lies calm round a titan that waits (%.2f)" % surf.stir)
		check(absf(surf.global_position.y) < 0.02 and surf.global_basis.y.normalized().is_equal_approx(Vector3.UP), "flat on the ground")
		var code: String = FileAccess.get_file_as_string("res://assets/titans/look/look_surf.gdshaderinc")
		check(code.contains("SURF_LINES = %.1f" % TitanSurf.LINES) and code.contains("SURF_AGO = %s" % TitanSurf.AGO[-1]), "the shader and the mesh agree on its lines and times")
		figure.free()
	var other: TitanFigure = a_figure("splashfin", false)
	check(TitanSurf.of(other.model) == null, "no other titan has it")
	other.free()


func a_figure(id: String, dark: bool) -> TitanFigure:
	var species: GameTitans.Titan = titans.all().filter(func(t: GameTitans.Titan) -> bool: return t.id == id).front()
	var figure: TitanFigure = TitanFigure.make(species, 2.0)
	if dark:
		NightDust.put_on(figure.model)
	root.add_child(figure)
	return figure


func it_follows_a_walk() -> void:
	var figure: TitanFigure = a_figure("tsunamaw", false)
	await wait_frames(3)
	var surf: TitanSurf = TitanSurf.of(figure.model)
	for i: int in 30:
		figure.position.x += 0.05
		await process_frame
	var hangs: Vector4 = surf.get_instance_shader_parameter(&"surf_was_3")
	check(hangs.x < -0.2, "the outer water hangs behind a titan that walks (%.2f m)" % hangs.x)
	check(surf.global_position.distance_to(figure.global_position) < 0.3, "and its middle goes along (%.2f m off)" % surf.global_position.distance_to(figure.global_position))
	check(surf.stir > 0.1, "it is stirred")
	for i: int in 3000:
		await process_frame
		if surf.stir < 0.05:
			break
	hangs = surf.get_instance_shader_parameter(&"surf_was_3")
	check(surf.stir < 0.05 and Vector2(hangs.x, hangs.z).length() < 0.05, "and calms down once it stands")
	figure.free()


func a_figure_put_elsewhere_drags_nothing() -> void:
	var figure: TitanFigure = a_figure("tsunamaw", false)
	await wait_frames(3)
	figure.position = Vector3(40.0, 0.0, -20.0)
	await wait_frames(2)
	var hangs: Vector4 = TitanSurf.of(figure.model).get_instance_shader_parameter(&"surf_was_3")
	check(Vector2(hangs.x, hangs.z).length() < 0.1, "put somewhere else, its water is there at once")
	figure.free()


func stirred_by(move: String) -> void:
	var foe: Array[Fighter] = [Fighter.make(titans, "blazehound", 9)]
	var battle: Battle = Battle.start(party(["tsunamaw"]), foe, false, 4)
	battle.foe_answers = 0.0
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(battle, "Test")
	await wait_frames(3)
	var surf: TitanSurf = TitanSurf.of(fight.mine_figure.model)
	attack(battle)
	fight._after_action()
	var spray: CPUParticles3D = null
	if move != "hit":
		await until(0.08 if move == "counter" else 0.25)
		check(surf.stir < 0.35, "the water waits for the press (%.2f)" % surf.stir)
		fight.press_dodge()
		check(fight.duel.state == move, "the press starts a " + move)
		spray = fight.fx.get_node_or_null("Spray") as CPUParticles3D
		check(spray != null and spray.emitting, "water sprays as the %s starts" % move)
	var most: float = 0.0
	var high: float = 0.0
	var behind: float = 0.0
	var under: bool = true
	for i: int in 3000:
		await process_frame
		most = maxf(most, surf.stir)
		high = maxf(high, surf.lift)
		var hangs: Vector4 = surf.get_instance_shader_parameter(&"surf_was_3")
		behind = maxf(behind, Vector2(hangs.x, hangs.z).length())
		under = under and absf(surf.global_position.y - fight.spot_of(0).y) < 0.05 and surf.global_basis.y.normalized().is_equal_approx(Vector3.UP)
		if battle.phase != Battle.Phase.DODGE and not fight.fx.busy() and surf.stir < 0.12:
			break
	check(most > (0.25 if move == "hit" else 0.7), "a %s stirs the water (%.2f)" % [move, most])
	check(behind > (0.1 if move == "hit" else 0.8), "it hangs behind the titan (%.2f m)" % behind)
	check(under, "and never tips or leaves the ground")
	if move != "hit":
		check(high > 0.15, "it rises under the leap (%.2f m)" % high)
	check(surf.stir < 0.12, "and it is calm again after the " + move)
	await wait_frames(2)
	check(not is_instance_valid(spray) and not fight.fx.busy(), "the spray clears after the " + move)
	battle.party.save.free()
	fight.queue_free()
	await wait_frames(2)
