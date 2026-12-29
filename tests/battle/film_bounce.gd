extends SceneTree
## Films how titans of every weight crouch, spring, land and grow (TitanBounce), in the real fight on a made-up save (never
## the player's), the same moments frame for frame every time, so two films can stand side by side:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 --audio-driver Dummy \
##     --resolution 1920x1080 --fixed-fps 60 --script tests/battle/film_bounce.gd -- --out <folder> \
##     [--titans cinderpup,boulderback] [--do entry,strike,hit,drop,evolve] [--near] [--every 2]
## --near: from close by at its side in place of the fight's own camera. --every: only every so many frames, --from and --to: only those between. --shrink 3: a quick, rough look.
## Frames: <folder>/<titan>-<what>/0000.jpg on.

const FRAMES: Dictionary[String, int] = {"entry": 100, "strike": 80, "hit": 70, "drop": 110, "evolve": 400}

var out: String
var every: int = 1
var fight: BattleScreen
var eye: Camera3D


func _initialize() -> void:
	_run.call_deferred()


func _arg(key: String, default: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	return args[args.find(key) + 1] if args.has(key) else default


func _run() -> void:
	out = _arg("--out", "user://film-bounce")
	every = int(_arg("--every", "1"))
	RenderingServer.render_loop_enabled = false
	for id: String in _arg("--titans", "cinderpup,boulderback,galeforce,bubbo").split(","):
		for what: String in _arg("--do", "entry,strike,drop,evolve").split(","):
			await _film(id, what)
	quit()


func _open(id: String) -> void:
	if fight != null:
		fight.queue_free()
		await process_frame
	seed(7)
	var save: GameSave = GameSave.of(root)
	save.use_file("user://tests/capture/film-bounce-%s.json" % out.md5_text())
	var titans: GameTitans = GameTitans.of(root)
	var party: Party = Party.open(save, titans)
	party.fighters.clear()
	party.fighters.append(Fighter.make(titans, id, 9))
	BattleScreen.shows_in_scripts = false
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(Battle.start(party, [Fighter.make(titans, "vinelet" if id != "vinelet" else "mossling", 9)], false, 7), "Ready!")
	var pane: SubViewportContainer = fight.root.get_child(0) as SubViewportContainer
	pane.stretch_shrink = int(_arg("--shrink", "1"))
	if pane.stretch_shrink > 1:
		(pane.get_child(0) as SubViewport).msaa_3d = Viewport.MSAA_DISABLED
		for sun: Node in fight.find_children("*", "DirectionalLight3D", true, false):
			(sun as DirectionalLight3D).shadow_enabled = false
	for i: int in 45:
		await process_frame


func _film(id: String, what: String) -> void:
	var grown: String = GameTitans.of(root).get_titan(id).evolves_to
	if what == "evolve" and grown.is_empty():
		return
	await _open(id)
	var mine: TitanFigure = fight.mine_figure
	BattleScreen.shows_in_scripts = true
	eye = null
	if OS.get_cmdline_user_args().has("--near"):
		root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	if OS.get_cmdline_user_args().has("--near") and what != "evolve":
		eye = Camera3D.new()
		eye.fov = 40.0
		fight._stage.add_child(eye)
		var to: Vector3 = (fight.foe_figure.position - mine.position).normalized()
		var look: Vector3 = mine.position + Vector3.UP * mine.height * 0.5 + to * (1.6 if what == "strike" else 0.0) + Vector3.UP * (0.1 if what == "strike" else 0.0)
		eye.position = look + (to.cross(Vector3.UP) * 4.4 + Vector3.UP * 0.5) * (0.6 + mine.height * 0.25)
		eye.look_at(look)
		eye.make_current()
	match what:
		"entry":
			mine.visible = false
			fight._play(FightShows.send_out(fight, 0))
		"strike":
			fight._move_used[0] = null
			fight._show_news("-7", 1)
		"hit":
			fight._move_used[1] = null
			fight._show_news("-7", 0)
		"drop":
			fight.fx.drop_in(mine, 9.0, 0.45)
		"evolve":
			fight._growth = [{"fighter": fight.battle.mine(), "from": id, "to": grown, "from_level": 9, "level": 10}]
			fight._play_growth(0.0)
	var folder: String = out.path_join("%s-%s" % [id, what])
	DirAccess.make_dir_recursive_absolute(folder)
	for frame: int in FRAMES[what]:
		if frame % every != 0 or frame < int(_arg("--from", "0")) or frame > int(_arg("--to", "9999")):
			await process_frame
			continue
		if eye != null and is_instance_valid(eye):
			eye.make_current()
			for over: Node in fight.root.get_children():
				if over is CanvasItem and not over is SubViewportContainer:
					(over as CanvasItem).visible = false
			if fight.tamer != null:
				fight.tamer.visible = false
		RenderingServer.render_loop_enabled = true
		await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_jpg("%s/%04d.jpg" % [folder, frame], 0.93)
		RenderingServer.render_loop_enabled = false
	BattleScreen.shows_in_scripts = false
	print("%s %s: %.0f s" % [id, what, Time.get_ticks_msec() / 1000.0])
