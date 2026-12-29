extends SceneTree
## The pictures a fused titan's cards are painted from: its 3D model from the front and from behind, on nothing, in the
## style's light, and the same in the colours of its surface's directions (where the ink goes). Then paint_cards.py.
## Run on a hidden screen (never on the real desktop), from the repo root:
##   xvfb-run -a -s "-screen 0 1280x1024x24" godot --path . --display-driver x11 --audio-driver Dummy --script scripts/fusion/take_card_shots.gd \
##     -- --out <folder> [--titans sizzlet,hailjaw]

const SIDE: int = 1024
## How far round it stands on its card, front and back (degrees).
const TURNS: Dictionary[String, Vector2] = {"front": Vector2(-24.0, 0.0), "back": Vector2(-156.0, 0.0)}
const LONG_TURNS: Dictionary[String, Vector2] = {"front": Vector2(-44.0, 0.0), "back": Vector2(-142.0, 0.0)}
## One whose face tells more from the side.
const OWN_TURNS: Dictionary[String, Dictionary] = {"voidgryph": {"front": Vector2(-46.0, 0.0), "back": Vector2(-156.0, 0.0)}}
const WAYS: String = "shader_type spatial; render_mode unshaded, fog_disabled; void fragment() { ALBEDO = normalize(NORMAL) * 0.5 + 0.5; }"


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	if out.is_empty():
		push_error("take_card_shots: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	var titans: GameTitans = GameTitans.of(root)
	for id: String in _arg("--titans", "sizzlet,hailjaw").split(","):
		var view := SubViewport.new()
		view.size = Vector2i(SIDE, SIDE)
		view.own_world_3d = true
		view.transparent_bg = true
		view.msaa_3d = Viewport.MSAA_4X
		view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(view)
		var stage := Node3D.new()
		view.add_child(stage)
		LookLight.add_to(stage)
		var env: Environment = (stage.get_node("LookEnvironment") as WorldEnvironment).environment
		env.background_mode = Environment.BG_CLEAR_COLOR
		env.glow_enabled = false
		(stage.get_node("Sun") as DirectionalLight3D).shadow_enabled = false
		var figure: TitanFigure = TitanFigure.make(titans.get_titan(id), 2.0)
		stage.add_child(figure)
		var camera := Camera3D.new()
		camera.fov = 20.0
		stage.add_child(camera)
		camera.position = Vector3(0.0, 1.9, 9.4)
		camera.look_at(Vector3(0.0, 0.92, 0.0))
		var turns: Dictionary = OWN_TURNS.get(id, LONG_TURNS if figure.is_long() else TURNS)
		for side: String in turns:
			figure.rotation_degrees.y = (turns[side] as Vector2).x
			for i: int in 6:
				await process_frame
			await _save(view, "%s/%s-%s.png" % [out, id, side])
			var ways := ShaderMaterial.new()
			ways.shader = Shader.new()
			ways.shader.code = WAYS
			var meshes: Array[Node] = figure.find_children("*", "MeshInstance3D", true, false)
			for mesh: Node in meshes:
				(mesh as MeshInstance3D).material_override = ways
			await _save(view, "%s/%s-%s-ways.png" % [out, id, side])
			for mesh: Node in meshes:
				(mesh as MeshInstance3D).material_override = null
		view.queue_free()
	quit()


func _save(view: SubViewport, path: String) -> void:
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	view.get_texture().get_image().save_png(path)
	print("saved ", path)
