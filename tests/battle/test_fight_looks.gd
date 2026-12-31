extends GameTest
## Whatever a gym's fight stage wears was drawn before the first fight there (FightWarm): by the menu's hidden fight for the
## gym of the player's own place, behind the closed circle of a trip for the others. A look nobody has seen yet stops the
## fight while the graphics card's program for it is made. And a look made in code is one shader however often it is made.

const SPOTS: Array[Vector3] = [BattleScreen.MINE_AT, BattleScreen.FOE_AT]


func run() -> void:
	FightWarm.in_scripts = true
	for area: String in GamePlaces.ORDER:
		check(not FightWarm._seen.has(area), "%s: nobody has been there" % area)
		await FightWarm.know_gym(root, area)
		check(FightWarm._seen.has(area), "%s: a trip there draws its gym's fight" % area)
		var kept: int = LandCache.count()
		var stage := Node3D.new()
		root.add_child(stage)
		FightStage.add_to(stage, SPOTS, BattleScreen.PAD_TOP, [], 40.0, FightPlaces.where(area, false, GamePlaces.gym_of(area)))
		check(LandCache.count() == kept, "%s: its ground is worked out (%d new pieces)" % [area, LandCache.count() - kept])
		var shaders: Array[Shader] = _shaders_on(stage)
		check(shaders.size() >= 5, "%s: its stage wears something (%d shaders)" % [area, shaders.size()])
		for shader: Shader in shaders:
			check(FightWarm._looks.has(shader), "%s: %s was drawn and is held" % [area, shader.resource_path])
		stage.free()
		var views: int = root.find_children("FightWarm*", "SubViewport", true, false).size()
		await wait_frames(2)
		check(root.find_children("FightWarm*", "SubViewport", true, false).is_empty(), "%s: the hidden picture is gone again (%d)" % [area, views])
		var began: int = Engine.get_process_frames()
		await FightWarm.know_gym(root, area)
		check(Engine.get_process_frames() == began, "%s: a second trip there does not wait for it" % area)
	FightWarm.in_scripts = false
	var code: String = "shader_type spatial;\nrender_mode unshaded;\nvoid fragment() { ALBEDO = vec3(0.25); }\n"
	check(FxKit.shader_of(code) == FxKit.shader_of(code), "the same code is the same shader")
	check(FxKit.shader_of(code) != FxKit.shader_of(code.replace("0.25", "0.5")), "other code is another one")
	check(FxKit.shader_of(code).code == code, "and it is that code")


func _shaders_on(under: Node) -> Array[Shader]:
	var out: Array[Shader] = []
	for thing: GeometryInstance3D in DrawAhead.things(under):
		var looks: Array[Material] = [thing.material_override, thing.material_overlay]
		if thing is MeshInstance3D and (thing as MeshInstance3D).mesh != null:
			for i: int in (thing as MeshInstance3D).mesh.get_surface_count():
				looks.append((thing as MeshInstance3D).get_active_material(i))
		for look: Material in looks:
			if look is ShaderMaterial and not out.has((look as ShaderMaterial).shader):
				out.append((look as ShaderMaterial).shader)
	return out
