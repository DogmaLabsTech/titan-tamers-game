class_name FightWarm
extends RefCounted
## Gets the first fight ready beside the main menu (begin), or while the screen is still dark (Story Mode opening), so
## that it does not freeze the game while it reads its files and works out its ground: the files are read and held, and
## Hearthfield's wild stage, where a game's first fight is, is built once and thrown away (LandCache keeps its ground).
## Other places are not warmed: that would make every trip longer by more than it saves. Once while the game runs: coming back
## from the Titan-dex, the shop or the main menu opens Story Mode again, and is not made to wait for it a second time.

## What a fight reads that the world around it has not read already (one that is not there is passed over).
const FILES: Array[String] = [
	"res://assets/story/tamer/tamer.glb",
	"res://assets/battle/fx/fx_shapes.glb",
	"res://assets/battle/fx/fx_sheet.png",
	"res://assets/battle/fx/fx_noise.png",
	"res://assets/audio/game/fight.ogg",
]
## The stage's own pictures and shaders, which it loads by name.
const ARENA: Array[String] = [
	FightStage.LAWN_STROKES,
	"res://assets/story/places/shellport/paint/plants.png",
]
## An item that is handed over after a fight and wears a look of its own: the first badge.
const WON: String = "badge-1"
## Where the shaders of a fight are.
const SHADERS: Array[String] = ["res://assets/battle/arena/", "res://assets/battle/fx/", "res://assets/titans/look/", "res://assets/battle/", "res://assets/items/"]
## And the town's own: written ahead too, first.
const TOWN_SHADERS: String = "res://assets/story/shaders/"

## How long the moves take to be drawn (frames), and how much of the fight's clock each of those is (s): a move flies and
## bursts within half a second.
const MOVE_FRAMES: int = 16
const MOVE_STEP: float = 0.05
## The picture nobody sees is this big (px): the programs are the same for any size.
const VIEW: int = 256
## Godot makes a thing's programs beside the game as soon as it is in a 3D world, shown or not, but only for a picture as
## smooth-edged as this project setting says (it looks every frame). The fight's picture has smoother edges than the rest
## of the game: without this its programs were made one after another while the game stood still.
const SMOOTH: String = "rendering/anti_aliasing/quality/msaa_3d"
## Shaders written before the queue is let run empty.
const AT_A_TIME: int = 4
## The longest Story Mode's opening waits for what the menu began (s).
const MOST: float = 60.0

## Set by tests that want fights warmed; otherwise a script run (tests, stills) warms nothing by itself.
static var in_scripts: bool = false
## Held so they are not read again.
static var _held: Dictionary[String, Resource] = {}
static var _warmed: bool = false
static var _drawn: bool = false
## The places whose gym's fights were drawn already.
static var _seen: Dictionary[String, bool] = {}
## The menu's hidden fight is being got ready (begin), and somebody waits for it in the dark (finish).
static var _running: bool = false
## Which run of begin() it is: an older one is over (_cancel).
static var _run: int = 0
static var _hurry: bool = false
## Whose fight the menu drew (_what), until an opening has asked for it; and the project's own SMOOTH.
static var _for: Array = []
static var _project_edges: Variant = null
## The shaders of what was drawn, and the plain materials (Godot writes their shader, and drops it with the last of its
## kind): the graphics card's programs go with them.
static var _looks: Dictionary[Resource, bool] = {}


## False under a test or tool script that did not ask for it.
static func wanted() -> bool:
	return in_scripts or Engine.get_main_loop().get_script() == null


## Behind the closed circle of a trip to `area`: works out the ground of its gym's fights, unless LandCache has it still,
## and on the first trip there draws them once where nobody sees it. Each gym wears looks no other has (a flume's water, a
## house that glows), and the menu's hidden fight was of the gym the player began beside. `near` is in the tree.
static func know_gym(near: Node, area: String) -> void:
	if not wanted() or not GamePlaces.PLACES.has(area):
		return
	var stage := Node3D.new()
	FightStage.add_to(stage, [BattleScreen.MINE_AT, BattleScreen.FOE_AT], BattleScreen.PAD_TOP, [], 40.0,
			FightPlaces.where(area, false, GamePlaces.gym_of(area)))
	if _seen.has(area):
		stage.free()
		return
	_seen[area] = true
	stage.add_child(_lens())
	var view: SubViewport = _view()
	view.add_child(stage)
	near.add_child(view)
	await DrawAhead.once(stage)
	if is_instance_valid(stage):
		_keep_looks(stage)
		view.queue_free()


## False if it was done already.
static func warm() -> bool:
	if _warmed:
		return false
	_warmed = true
	_hold_files()
	var stage := Node3D.new()
	FightStage.add_to(stage, [BattleScreen.MINE_AT, BattleScreen.FOE_AT], BattleScreen.PAD_TOP, [], 40.0,
			FightPlaces.where(GamePlaces.HEARTHFIELD, true))
	stage.free()
	return true


static func _hold_files() -> void:
	for path: String in FILES:
		if not _held.has(path) and ResourceLoader.exists(path):
			_held[path] = load(path)


## Draws a fight nobody sees while the screen is dark, once while the game runs: the wild stage and the gym of `area`, `who`
## stood on them, our tamer and every type's move with its burst. A first fight stopped the game for up to six seconds to
## make the graphics card's programs for all that, and each move's first use for 0.1 to 0.3 s more. `near` is in the tree.
## Returns how many stages were drawn (0 when it was done already).
static func draw(near: Node, area: String, who: Array[GameTitans.Titan]) -> int:
	var theirs: bool = _for.is_empty() or _for == _what(area, who)
	_for = []
	if _drawn and theirs:
		return 0
	_drawn = true
	return await _draw_stages(near, area, who, 0)


static func _what(area: String, who: Array[GameTitans.Titan]) -> Array:
	return [area, who.map(func(titan: GameTitans.Titan) -> String: return titan.look_id())]


## `run`: the run of begin() it is for, a piece at a time beside the game; 0: in the dark, all in one go.
static func _draw_stages(near: Node, area: String, who: Array[GameTitans.Titan], run: int) -> int:
	var tree: SceneTree = near.get_tree()
	var stages: Array[Dictionary] = [FightPlaces.where(GamePlaces.HEARTHFIELD, true)]
	var gym: String = GamePlaces.gym_of(area)
	if not gym.is_empty():
		stages.append(FightPlaces.where(area, false, gym))
	for i: int in stages.size():
		var view: SubViewport = _view()
		near.add_child(view)
		var stage := Node3D.new()
		stage.visible = run == 0
		view.add_child(stage)
		await _stand(tree, stage, stages[i], who, run)
		if run > 0 and not _hurry and not _left(tree, run):
			if i == 0:
				await _draw_moves(tree, stage)
			await DrawAhead.made(tree, _is_hurried)
		if run > 0 and _left(tree, run):
			view.queue_free()
			return i
		stage.visible = true
		if i == 0:
			await _draw_moves(tree, stage)
		await DrawAhead.once(stage)
		_keep_looks(stage)
		if i > 0:
			_seen[area] = true
		if run > 0 and i == stages.size() - 1:
			# Godot asks for a fight's programs without its smooth edges too (SMOOTH) as soon as the fight is there. None is
			# ever used, but thirty at once keep every one of the computer's threads busy while the first fight begins.
			_smooth(-1)
			await tree.process_frame
			if not _hurry:
				await DrawAhead.made(tree, _is_hurried)
		view.queue_free()
		await tree.process_frame
	return stages.size()


## What the hidden fight reads, for the menu to read ahead (a missing one is skipped there).
static func files(party: Party) -> Array[String]:
	var out: Array[String] = FILES.duplicate()
	out.append_array(ARENA)
	out.append(ItemModel.path_for(WON))
	out.append_array(shaders(TOWN_SHADERS) + shaders())
	for titan: GameTitans.Titan in team_of(party):
		out.append(TitanModel.path_for(titan.id))
	for path: String in FightPlaces.backdrop_of(area_of(party), null, false) + FightPlaces.backdrop_of(GamePlaces.HEARTHFIELD, null, true):
		if not out.has(path):
			out.append(path)
	return out


## Those of a fight, or of the folder `only`.
static func shaders(only: String = "") -> Array[String]:
	var out: Array[String] = []
	for dir: String in SHADERS if only.is_empty() else [only]:
		for file: String in ResourceLoader.list_directory(dir):
			if file.get_extension() == "gdshader":
				out.append(dir + file)
	return out


static func area_of(party: Party) -> String:
	return str(party.place.get("area", GamePlaces.HEARTHFIELD))


## The same from the main menu, beside the game: nothing is drawn before its programs are there, so the menu goes on.
## `ahead` reads its files first, and `asking` says when somebody is asked who plays: the fight is of that player's place
## and team. Story Mode's opening then has it behind it, or waits for the rest (finish). Another section opened meanwhile
## stops it: the menu begins again when it is back. `asking` is a function of a node, never one written in place (menu.gd).
static func begin(tree: SceneTree, ahead: ReadAhead, asking: Callable) -> void:
	if _drawn and not _running and StoryScreen.shadows_soft:
		return
	# (The menu is new: what an earlier one began was left, and Godot threw its programs away.)
	_cancel()
	# Before anything is read: it throws away every program made so far.
	StoryScreen.soften_shadows()
	var run: int = _run
	_running = true
	_drawn = false
	_for = []
	var router: GameRouter = GameRouter.of(tree.root)
	while not _hurry and run == _run and (ahead.is_reading() or router.is_busy() or (asking.is_valid() and asking.call())):
		await tree.process_frame
	var party: Party = Party.open(GameSave.of(tree.root), GameTitans.of(tree.root))
	if not _left(tree, run):
		_for = _what(area_of(party), team_of(party))
	if not _hurry and not _left(tree, run):
		# Somebody else may have been picked: their titans and place. (What is held already is not read again.)
		ahead.read(StoryAhead.files() + files(party))
		while not _hurry and not _left(tree, run) and ahead.is_reading():
			await tree.process_frame
	if not _left(tree, run):
		_hold_files()
		await _write_shaders(tree, run)
	if not _left(tree, run):
		_smooth(Viewport.MSAA_2X)
		await _draw_stages(tree.root, area_of(party), team_of(party), run)
	if not _left(tree, run):
		# Hearthfield's wild stage was one of them: its ground is worked out.
		_warmed = true
		_drawn = true
	if run == _run:
		_cancel()


## Another player was picked on the menu: a fight of the one before is no use to them.
static func player_changed(tree: SceneTree, ahead: ReadAhead, asking: Callable) -> void:
	var party: Party = Party.open(GameSave.of(tree.root), GameTitans.of(tree.root))
	if _for.is_empty() or _for == _what(area_of(party), team_of(party)):
		return
	_drawn = false
	begin(tree, ahead, asking)


## Ends the run there is: it draws nothing more, and what it does until it notices changes nothing here.
static func _cancel() -> void:
	_run += 1
	_running = false
	_smooth(-1)


## Run `run` is over, or another section than Story Mode was opened from the menu.
static func _left(tree: SceneTree, run: int) -> bool:
	if run != _run:
		return true
	var router: GameRouter = GameRouter.of(tree.root)
	return not (router.going_to if router.is_busy() else router.current) in [GameRouter.MENU, "story"]


## Has Godot make programs for pictures as smooth-edged as this (Viewport.MSAA); -1: as the project says.
static func _smooth(edges: int) -> void:
	if _project_edges == null:
		_project_edges = ProjectSettings.get_setting(SMOOTH)
	ProjectSettings.set_setting(SMOOTH, _project_edges if edges < 0 else edges)


## Has the shaders translated beside the game, one asked for a frame: asked for by the first thing that wears it, each
## stopped the game until it was done. A sky's is waited for as soon as it is asked for, with all that was asked for before
## it (1.0 to 1.4 s in one go), so skies are asked for last, with nothing left in the queue.
static func _write_shaders(tree: SceneTree, run: int) -> void:
	await DrawAhead.made(tree, _is_hurried)
	var skies: Array[Shader] = []
	var asked: int = 0
	for path: String in shaders(TOWN_SHADERS) + shaders():
		if _hurry or _left(tree, run):
			return
		var shader: Shader = load(path) as Shader
		_looks[shader] = true
		if shader.get_mode() == Shader.MODE_SKY:
			skies.append(shader)
			continue
		shader.get_rid()
		await tree.process_frame
		# A few at a time: with the queue full, whatever the menu itself asks the threads for waits behind all of it.
		asked += 1
		if asked % AT_A_TIME == 0:
			await DrawAhead.made(tree, _is_hurried, 0)
	for look: StandardMaterial3D in _titans_plain():
		if _hurry or _left(tree, run):
			return
		_looks[look] = true
		look.get_rid()
		await tree.process_frame
	for sky: Shader in skies:
		await DrawAhead.made(tree, _is_hurried)
		if _hurry or _left(tree, run):
			return
		sky.get_rid()
	await DrawAhead.made(tree, _is_hurried)


## The plain materials the titans' files come with. Nobody sees them (LookToon paints over them), but Godot writes the shader
## of each kind as its first titan is read: 0.2 s, in the middle of a walk, when none of the team is of that kind.
static func _titans_plain() -> Array[StandardMaterial3D]:
	var out: Array[StandardMaterial3D] = []
	for glows: bool in [false, true]:
		for rough: bool in [false, true]:
			var look := StandardMaterial3D.new()
			look.vertex_color_use_as_albedo = true
			look.normal_enabled = true
			look.emission_enabled = glows
			if glows:
				look.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
			if rough:
				look.metallic_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_BLUE
				look.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
			out.append(look)
	return out


## Waits in the dark for what the menu began, without the pauses it leaves the menu.
static func finish(tree: SceneTree) -> void:
	_hurry = true
	var end: int = Time.get_ticks_msec() + int(MOST * 1000.0)
	while _running and Time.get_ticks_msec() < end:
		await tree.process_frame
	# Nothing of it may still wait in the queue when the town's files are read: Godot 4.7 can stop for good when all the
	# computer's threads make programs while the game writes a shader (seen with four threads, one opening in four).
	if DrawAhead.wanted():
		await DrawAhead.made(tree, _is_hurried)
	_hurry = false
	if _running:
		push_warning("FightWarm: not done within %.0f s; Story Mode opens without it" % MOST)
		_cancel()


## Somebody waits in the dark: no pauses.
static func _is_hurried() -> bool:
	return _hurry


## Who stands in the hidden fight: the first two of the team.
static func team_of(party: Party) -> Array[GameTitans.Titan]:
	var team: Array[GameTitans.Titan] = []
	for fighter: Fighter in party.fighters.slice(0, 2):
		team.append(fighter.species)
	return team


## A picture like the fight's own (BattleScreen._build): another kind would need other programs.
static func _view() -> SubViewport:
	var view := SubViewport.new()
	view.name = "FightWarm"
	view.size = Vector2i(VIEW, VIEW)
	view.own_world_3d = true
	view.msaa_3d = Viewport.MSAA_2X
	view.gui_disable_input = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	return view


static func _lens() -> Camera3D:
	var camera := Camera3D.new()
	camera.position = Vector3(0.0, 2.2, 7.0)
	camera.rotation.x = -0.2
	camera.current = true
	return camera


## Puts the fight at `where` on `stage`: beside the game a piece a frame, else in one go.
static func _stand(tree: SceneTree, stage: Node3D, where: Dictionary, who: Array[GameTitans.Titan], run: int) -> void:
	var spots: Array[Vector3] = [BattleScreen.MINE_AT, BattleScreen.FOE_AT]
	if run > 0 and not _hurry:
		await FightStage.add_slowly(tree, stage, spots, BattleScreen.PAD_TOP, where, _is_hurried, _left.bind(tree, run))
		if _left(tree, run):
			return
	else:
		FightStage.add_to(stage, spots, BattleScreen.PAD_TOP, [], 40.0, where)
	stage.add_child(_lens())
	var kid: FightTamer = FightTamer.make(BattleScreen.TAMER_AT, BattleScreen.FOE_AT)
	if kid != null:
		stage.add_child(kid)
	# What only the fight itself has: its buttons and bars, and the ball in the kid's hand with its light and its shadow.
	if run > 0 and not _hurry:
		await DrawAhead.made(tree, _is_hurried)
	stage.add_child(_hud())
	stage.add_child(BallThrow.new())
	# And what is won, or the first badge stops the game as it is handed over.
	var won: Node3D = ItemModel.make(WON, 0.1)
	if won != null:
		won.position.z = -20.0
		stage.add_child(won)
	for i: int in who.size():
		var figure: TitanFigure = TitanFigure.make(who[i], BattleScreen.tall_of(who[i]))
		figure.stand_on_ground(true)
		figure.position = BattleScreen.MINE_AT.lerp(BattleScreen.FOE_AT, (i + 0.5) / who.size())
		stage.add_child(figure)
		if run > 0 and not _hurry:
			await DrawAhead.made(tree, _is_hurried)
			if _left(tree, run):
				return


## The fight's buttons, bars and flashes, all of them showing.
static func _hud() -> CanvasLayer:
	var layer := CanvasLayer.new()
	layer.add_child(FightHud.new())
	var over := FightScreenFx.new()
	layer.add_child(over)
	for flash: CanvasItem in over.find_children("*", "ColorRect", true, false):
		flash.visible = true
	return layer


static func _draw_moves(tree: SceneTree, stage: Node3D) -> void:
	var fx := FightFx.new()
	stage.add_child(fx)
	var up := Vector3(0.0, 0.8, 0.0)
	for kind: String in FightScreenFx.TYPE_COLOURS:
		fx.move(kind, BattleScreen.MINE_AT + up, BattleScreen.FOE_AT + up, FightFx.MOVE_TIME,
				fx.impact.bind(BattleScreen.FOE_AT + up, FightScreenFx.type_colour(kind)))
	# (And the number that rises from who was hit.)
	fx.rise(BattleScreen.FOE_AT + up, "-1", FightFx.SUPER)
	for i: int in MOVE_FRAMES:
		fx.advance(MOVE_STEP)
		await tree.process_frame
		# A bolt or a vine is gone again long before the last frame.
		_keep_looks(fx)
	fx.finish_all()
	fx.queue_free()


static func _keep_looks(under: Node) -> void:
	for thing: GeometryInstance3D in DrawAhead.things(under):
		var looks: Array[Material] = [thing.material_override, thing.material_overlay]
		var mesh: Mesh = null
		if thing is MeshInstance3D:
			mesh = (thing as MeshInstance3D).mesh
			for i: int in (thing as MeshInstance3D).get_surface_override_material_count():
				looks.append((thing as MeshInstance3D).get_surface_override_material(i))
		elif thing is MultiMeshInstance3D and (thing as MultiMeshInstance3D).multimesh != null:
			mesh = (thing as MultiMeshInstance3D).multimesh.mesh
		elif thing is CPUParticles3D:
			mesh = (thing as CPUParticles3D).mesh
		if mesh != null:
			for i: int in mesh.get_surface_count():
				looks.append(mesh.surface_get_material(i))
		for look: Material in looks:
			_keep_look(look)
	for sky: Node in under.find_children("*", "WorldEnvironment", true, false):
		var air: Environment = (sky as WorldEnvironment).environment
		if air != null and air.sky != null:
			_keep_look(air.sky.sky_material)


static func _keep_look(look: Material) -> void:
	if look is ShaderMaterial and (look as ShaderMaterial).shader != null:
		_looks[(look as ShaderMaterial).shader] = true
	elif look is BaseMaterial3D:
		_looks[look] = true
