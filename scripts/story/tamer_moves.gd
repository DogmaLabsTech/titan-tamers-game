class_name TamerMoves
extends RefCounted
## Plays the tamer's moves (made by scripts/story/blender/build_tamer.py) through an AnimationTree
## that Tamer builds once and steps itself every drawn frame (so a test, or a 120 Hz screen, sees
## the pose that belongs to where the tamer is drawn).
##
## One Transition picks the move ("state") with a short cross-fade. Four moves are not played by
## the clock but put at a phase the tamer works out from how far it really went:
## - "gait": walk and run blended by speed, both at the same point of their cycle, so a planted
##   foot moves back exactly as fast as the ground goes by and does not slide.
## - "ride": the pedalling, at the bike's crank angle, so the feet stay on the pedals.
## - "start": getting going from standing, by the ground covered (Tamer.START_DISTANCE), so the
##   left foot stays planted while the right one pushes off; it ends where the gait takes over.
## - "mount": getting on (played forwards) and off (backwards).
## The others (idle, idle_look, turn, stop, ride_idle) play by the clock from their start. How long
## each cross-fade takes is Tamer's choice, per pair of moves (Tamer.fade()).

## The states, in the Transition's input order. Each is a clip of the same name, except "gait".
const STATES: Array[StringName] = [&"idle", &"idle_look", &"gait", &"start", &"turn", &"stop", &"ride", &"ride_idle",
	&"mount"]
## Clips driven by a TimeSeek (their time is set every frame).
const SEEKED: Array[StringName] = [&"walk", &"run", &"start", &"ride", &"mount"]
const STATE: String = "parameters/state/"

var tree: AnimationTree
var _player: AnimationPlayer
var _state: StringName = &"idle"


func _init(player: AnimationPlayer) -> void:
	_player = player
	tree = AnimationTree.new()
	tree.name = "MoveTree"
	tree.tree_root = _build()
	tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	# Every frame starts from the rest pose, never from last frame's (TamerPose touches the pose up
	# after the tree, and those touch-ups must not feed back into the next frame).
	tree.deterministic = true
	player.add_sibling(tree)
	tree.anim_player = tree.get_path_to(player)
	tree.active = true
	# The Transition plays nothing until asked for a state: without this the skeleton stands in its
	# rest pose from opening until the first change of move.
	tree.set(STATE + "transition_request", String(_state))


func _build() -> AnimationNodeBlendTree:
	var root := AnimationNodeBlendTree.new()
	for clip: StringName in SEEKED:
		var anim := AnimationNodeAnimation.new()
		anim.animation = clip
		root.add_node(clip, anim)
		root.add_node(String(clip) + "_at", AnimationNodeTimeSeek.new())
		root.connect_node(String(clip) + "_at", 0, clip)
	root.add_node(&"gait", AnimationNodeBlend2.new())
	root.connect_node(&"gait", 0, &"walk_at")
	root.connect_node(&"gait", 1, &"run_at")
	var state := AnimationNodeTransition.new()
	for name: StringName in STATES:
		state.add_input(name)
	root.add_node(&"state", state)
	for i: int in STATES.size():
		var name: StringName = STATES[i]
		var source: StringName = name
		if name in SEEKED:
			source = StringName(String(name) + "_at")
		elif name != &"gait":
			var anim := AnimationNodeAnimation.new()
			anim.animation = name
			source = StringName(String(name) + "_clip")
			root.add_node(source, anim)
		state.set_input_reset(i, true)
		root.connect_node(&"state", i, source)
	root.connect_node(&"output", 0, &"state")
	return root


## Switches to `state` (one of STATES), cross-fading for `fade` seconds. Asking for the state that
## plays already changes nothing.
func show(state: StringName, fade: float) -> void:
	if state == _state:
		return
	_state = state
	(tree.tree_root.get_node(&"state") as AnimationNodeTransition).xfade_time = fade
	tree.set(STATE + "transition_request", String(state))


func state() -> StringName:
	return _state


## The gait at `phase` (0 to 1, the left foot lands at 0) with `run_share` of the run in it.
func set_gait(phase: float, run_share: float) -> void:
	tree.set("parameters/gait/blend_amount", run_share)
	_seek(&"walk", phase)
	_seek(&"run", phase)


## The pedalling at `phase` (0 to 1: one turn of the crank).
func set_ride(phase: float) -> void:
	_seek(&"ride", phase)


## Getting going at `share` (0 standing, 1 the clip's end, a little past where the walk takes over:
## Tamer.START_OVER).
func set_start(share: float) -> void:
	_seek(&"start", share)


## Getting on at `share` (0 standing, 1 on the bike).
func set_mount(share: float) -> void:
	_seek(&"mount", share)


func _seek(clip: StringName, share: float) -> void:
	tree.set("parameters/%s_at/seek_request" % clip, clampf(share, 0.0, 1.0) * length(clip))


func length(clip: StringName) -> float:
	return _player.get_animation(clip).length


## Moves every playing clip on by `delta` seconds and poses the skeleton.
func advance(delta: float) -> void:
	tree.advance(delta)
