extends SceneTree
## Pictures of the wave Tsunamaw stands in (TitanSurf) through a fight's moves, for looking at or a film. Not a test. On a hidden
## screen, never the real desktop:
##   xvfb-run -a -s "-screen 0 1280x720x24" godot --path . --display-driver x11 --audio-driver Dummy --resolution 1280x720 \
##     --fixed-fps 60 --script tests/battle/capture_surf.gd -- --scene dodge --out <folder> [--each 1] [--from 0] [--to 999] [--eye close]
## --scene: idle, dodge, counter, attack (its smash), jet (its water move), hit, walk. Frames are named by their number in the scene, so
## two versions of the game line up. --eye close: a camera of its own beside Tsunamaw. --foe: Tsunamaw stands on the other side.

const SAVE: String = "user://tests/capture/surf.json"
const WARM: int = 50

var fight: BattleScreen


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var out: String = _value("--out", "user://surf")
	var scene: String = _value("--scene", "dodge")
	var each: int = int(_value("--each", "1"))
	var first: int = int(_value("--from", "0"))
	var last: int = int(_value("--to", "150"))
	DirAccess.make_dir_recursive_absolute(out)
	DirAccess.make_dir_recursive_absolute(SAVE.get_base_dir())
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(SAVE + suffix)
	var file: FileAccess = FileAccess.open(SAVE, FileAccess.WRITE)
	file.store_string('{"version": 1, "titans": [], "coins": 20}\n')
	file.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(SAVE)
	var party: Party = Party.open(save, GameTitans.of(root))
	party.fighters.clear()
	var foes: bool = OS.get_cmdline_user_args().has("--foe")
	party.fighters.append(Fighter.make(party.titans, "blazehound" if foes else "tsunamaw", 14))
	var their: Array[Fighter] = [Fighter.make(party.titans, "tsunamaw" if foes else "blazehound", 14)]
	RenderingServer.render_loop_enabled = false
	seed(4)
	fight = BattleScreen.new()
	fight.where = FightPlaces.where(_value("--place", GamePlaces.HEARTHFIELD), true, "", false)
	root.add_child(fight)
	var battle: Battle = Battle.start(party, their, false, 4)
	battle.foe_answers = 0.0
	fight.begin(battle, "Surf")
	var whale: TitanFigure = fight.foe_figure if foes else fight.mine_figure
	for i: int in WARM:
		await process_frame
	if _value("--eye", "") == "close":
		var eye := Camera3D.new()
		eye.cull_mask = fight.camera.cull_mask
		fight.camera.get_parent().add_child(eye)
		var at: Vector3 = whale.global_position + Vector3(0.0, 0.75, 0.0)
		eye.global_transform = Transform3D(Basis(), at + Vector3(0.6, 1.3, 4.4)).looking_at(at, Vector3.UP)
		eye.fov = 48.0
		eye.make_current()
	var player: AnimationPlayer = whale.model.animation_player()
	player.seek(0.0, true)
	match scene:
		"dodge", "counter", "hit":
			battle.phase = Battle.Phase.ENEMY
			battle._attack_us(battle.moves_of(battle.foe())[1])
			fight._after_action()
		"attack":
			fight._on_move(1)
		"jet":
			fight._on_move(0)
		"walk":
			whale.walk(true)
	var home: Vector3 = whale.position
	for n: int in last + 1:
		if battle.phase == Battle.Phase.DODGE and scene in ["dodge", "counter"] \
				and battle.ring_time() - fight.dodge_time <= (0.08 if scene == "counter" else 0.25):
			fight.press_dodge()
			scene += "d"
		if scene == "walk":  # to the foe's side and back
			var t: float = n / 60.0
			whale.position = home + Vector3(1.4 * sin(t * 1.9), 0.0, 0.5 - 0.5 * cos(t * 1.9))
		var take: bool = n >= first and n % each == 0
		RenderingServer.render_loop_enabled = take or n == first - 1
		await process_frame
		if take:
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_jpg("%s/%04d.jpg" % [out, n], 0.93)
	quit()


func _value(option: String, otherwise: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(option)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else otherwise
