class_name BattleScreen
extends CanvasLayer
## The turn-based fight on screen: the two titans, their health, the player's buttons, the dodge
## ring, the catch game (CatchGame) and the Tamer Ball's throw (the 3D ball: BallThrow,
## scripts/items/ball_throw.gd). It only shows a Battle and passes on what the player does.
## The Bag button opens the player's items (GameItems): pick one, then the team titan it is for (the
## Lucky Charm needs none); using one takes the turn. Back or cancel closes it and uses nothing.
## Touch, mouse, keyboard and controller: buttons, and the accept button or a tap for the dodge and
## the catch game. Cancel (B, Escape) asks whether to run, or closes what is open; it never leaves the
## Story screen underneath.
## The look is the anime one: the slanted buttons and plates (FightHud), a
## camera that cuts between named shots (FightCamera), screen effects (FightScreenFx), each move
## type's own animation and the super hit's freeze (FightFx), and the scenes the fight waits for
## (FightShows): the entrance with VERSUS and power-move cutscenes, which a tap skips.

signal finished(outcome: String)
## Something worth keeping happened (a ball was thrown, the fight was decided): save it now, not
## when the player presses on, so closing the game cannot undo it.
signal changed
## A line of the fight's news is shown now (a cutscene holds its hit's lines back until its move
## lands): the same words and speaker as Battle.said, at the moment the player sees them, for sounds.
signal line_shown(text: String, who: String)

## Seconds between one side's move and the other's, and before the next titan steps in.
const ENEMY_WAIT: float = 1.0
const NEXT_WAIT: float = 1.2
## A popup that opened by itself takes no press for this long, so mashing does not answer it.
const SETTLE: float = 0.6
## A super hit's freeze: the fight's clock runs this slowly for this long (s).
const FREEZE_TIME: float = 0.12
const FREEZE_SPEED: float = 0.05
## The most one frame moves the fight's clock (s, before time_scale): a hitch (a shader compiled the
## first time, a slow machine) slows the fight for that frame instead of jumping it, so the dodge ring
## and the catch game's beats never skip past a press. Below 20 frames a second the fight runs slower.
const MAX_STEP: float = 0.05
## Trainers who are villains (their entrance glitches in): the
## story's villains.
const VILLAINS: Array[String] = ["Hackerlord", "Hackeen", "Darklord", "Diamondknite"]
const MINE_AT: Vector3 = Vector3(-1.9, 0.0, 1.0)
const FOE_AT: Vector3 = Vector3(1.9, 0.0, -0.8)
## Where the player's kid stands: behind our titan, on its far side from the camera, so that it hides nothing.
## The kid throws its arm up this long before a blow lands on ours, and stands easy this long after one that missed (seconds).
const KID_BRACES: float = 0.10
const KID_EASES: float = 0.25
const TAMER_AT: Vector3 = MINE_AT + FightStage.TAMER_FROM_MINE
## Seconds after a catch at which the kid jumps for joy: it is up in the air as the camera comes back from the ball.
const KID_JUMPS: float = 0.98
## The top of the round pad each titan stands on: the ground the Tamer Ball lands on.
const PAD_TOP: float = 0.04
## How tall each stage of titan stands in a fight (m): a stage-3 kaiju towers over a stage-1 pup.
const STAGE_TALL: Dictionary[int, float] = {1: 1.35, 2: 1.75, 3: 2.2}
## How fast a health bar runs down or up (a share of the whole bar a second).
const BAR_SPEED: float = 1.4
## Health bar colours: healthy, half, low.
const BAR_GOOD: Color = Color(0.36, 0.84, 0.36)
const BAR_HALF: Color = Color(1.0, 0.8, 0.2)
const BAR_LOW: Color = Color(0.95, 0.32, 0.25)
## The box of lines: how wide and high it is (px), how many lines it holds, how long a
## hit's line stands, and how fast a new line is told (letters a second).
const LOG_SIZE: Vector2 = Vector2(1090.0, 158.0)
const LINES: int = 2
## Where the words begin in it, right of the titan's picture, and how big that picture is.
const LOG_WORDS_FROM: float = 252.0
const LOG_FACE: float = 270.0
const HOLD: float = 0.6
## The box slides in behind the leaving buttons, and out before they come back (s).
const BOX_WAIT: float = 0.04
const BOX_TIME: float = 0.14
## How long a move's own line stands alone once its hit has landed, before the hit is told (s).
const MOVE_STANDS: float = 0.3
## A told line stands long enough for a new reader before another takes its place: READ_LEAST and READ_LETTER
## more for each letter, READ_MOST at most (s). The last FOE_UNDER of that passes while the foe already winds up
## (its move's name is big on the screen then) and its ring starts; a line that follows a hit, a level-up and the
## buttons come after FOLLOWS of it, as the hit stays above what follows.
const READ_LEAST: float = 1.2
const READ_LETTER: float = 0.045
const READ_MOST: float = 2.8
const FOE_UNDER: float = 0.9
const FOLLOWS: float = 0.5
## What a turn ends on stands this long before the box goes, whatever the titan is called: ours is fired up, and
## the foe powers up (its scene, 1.6 s, plays over that line).
const FIRED_UP_HOLD: float = 1.7
const POWERS_UP_HOLD: float = 2.2
const FIRST_LETTERS: int = 3
## What the box says as the ball flies and with each rock (BallThrow.ROCKS), and a throw's grade
## (BattleRules.calm_word) in words that are plainly about the throw.
const THROW_CALL: String = "Go, Tamer Ball!"
const ROCK_LINES: Array[String] = ["Hold on...", "Keep holding...", "Almost...!"]
const THROW_WORDS: Dictionary[String, String] = {"Perfect!": "Perfect throw!", "Good!": "Good throw!", "OK": "An OK throw.", "Wild...": "It was still wild..."}
const TELL_SPEED: float = 140.0
## How wide the card (popup) and how high its choices are (px), how long it takes to come up (s), and
## how dark the fight behind it gets.
const CARD_WIDE: float = 800.0
const CHOICE_TALL: float = 100.0
const BACK_TALL: float = 84.0
const BACK_WIDE: float = 260.0
const CARD_IN: float = 0.22
const CARD_DIM: float = 0.5
## A card about the foe stands low, so the foe is seen over it, and darkens the fight less.
const LOW_DIM: float = 0.2
const DEAF: float = 0.25
const LATE_TAP: float = 0.15

## FightSound holds the fight music back for music_kick (the entrance's VERSUS, or its skip) when
## this is true: set in begin, true only when an entrance plays.
var kicks_music: bool = false
## A stand-in for FightSound's static cry and music_kick (tests only); null means FightSound.
var sound_script: GDScript = null
var _music_kicked: bool = false
## Scripted runs (tests and tours, whose main loop is a script) go straight into the fight: no
## entrance, cutscene or other scene to wait for, unless they ask (as WildLife.meet_in_scripts).
static var shows_in_scripts: bool = false

var battle: Battle
var time_scale: float = 1.0
var root: Control
var camera: FightCamera
var mine_figure: TitanFigure
var foe_figure: TitanFigure
## Every button the player chooses with (the HUD's controls): shown only while choosing.
var buttons: Control
var hud: FightHud
var move_buttons: Array[Button] = []
var ball_button: Button
var bag_button: Button
var swap_button: Button
var run_button: Button
## What happens, two lines at most, in the box that takes the buttons' place while the player
## is not choosing.
var message: RichTextLabel
var log_box: PanelContainer
## The face of the titan the newest line is about, at the box's left end.
var log_face: TextFace
var _face_of: GameTitans.Titan
## The moves' shots, bursts, rising numbers, steps in and out (FightFx).
var fx: FightFx
## The player's kid (null: no model; the fight goes on without).
var tamer: FightTamer
## Speed lines, flashes, slams, shouts, VERSUS and the dodge ring, over the stage.
var screen_fx: FightScreenFx
## The scene playing now (an entrance, a cutscene; null: none) and what waits for it: the news it
## holds back (the hit comes when the move leaves) and whether the turn goes on after it.
var _show: FightShow
var _held_news: Array = []
## The held lines are going through now (release_news): none is held again.
var _releasing: bool = false
var _resume_after_show: bool = false
## A tap anywhere skips a scene: this takes it.
var _skip_area: Control
## Power moves already shown in full this fight ("<side> <move>"): short after.
var _seen_power: Dictionary[String, bool] = {}
## The foe's wind-up before this dodge ring has played.
var _wound_up: bool = false
## Seconds of a super hit's freeze left.
var _freeze: float = 0.0
var _victory_done: bool = false
## The camera glides home before the player's buttons come back.
var _homing: bool = false
var popup: PanelContainer
var popup_title: Label
## Faces and coins between the card's title and its words (an end card's).
var popup_art: HBoxContainer
## Under the card's words: the coins won, and room before the buttons.
var popup_coins: HBoxContainer
var popup_gap: Control
var popup_text: Label
var popup_buttons: VBoxContainer
## The question who makes room for the titan just caught, while it is open.
var _team_swap: TeamSwap
var overlay: Control
## The foe's attack and the counters that follow (FightDuel).
var duel: FightDuel
## Seconds into the dodge ring, and the moment the player pressed (-1: not yet).
var dodge_time: float = 0.0
var dodge_pressed: float = -1.0
## The catch game ("Heartbeat") from the Tamer Ball's press until the ball has told (null: none).
var catch_game: CatchGame
## Seconds into the ball's flight, drop and rocks once the catch game ended (-1: not throwing).
var _throw: float = -1.0
## What the throw already decided when the catch game ended (caught or not), shown when the ball gets there.
var _landed: bool = false
## The 3D Tamer Ball, its seconds waiting in the hand, and seconds into the catch's outcome (-1: none).
var ball_throw: BallThrow
var _ball_wait: float = 0.0
var _outcome: float = -1.0
var _wait: float = 0.0
var _settle: float = 0.0
## What cancel does while the popup is open (empty: nothing).
var _on_cancel := Callable()
var _stage: Node3D
## Where the fight stands (FightPlaces.where(); set before begin(), {} is Hearthfield's wild area)
## and the stage's live parts it built (FightStage: ring, particles, spotlights).
var where: Dictionary = {}
var stage_set: FightSet
## Only when a beaten trainer outdoors asked "Battle again?".
var friendly: TrainerRematch
var _shown: Array = ["", ""]
var _bars: Array[ProgressBar] = []
## The health each bar shows now (it runs to the real health), and whose it is.
var _bar_shown: Array[float] = [0.0, 0.0]
var _bar_of: Array[String] = ["", ""]
## Seconds before each bar starts to run (it waits for the hit's shot to land).
var _bar_wait: Array[float] = [0.0, 0.0]
## Seconds the kid stays tense: the foe's attack is not over yet.
var _tense: float = 0.0
## Each side's last move (null: none yet, or its hit is shown): how its hit is shown.
var _move_used: Array[GameTitans.Move] = [null, null]
## Level-ups and evolutions still to show (Battle.growth_events), the one playing and its clock.
var _growth: Array[Dictionary] = []
## The last evolution this fight (its end card is about it; empty: none).
var _evolved: Dictionary = {}
var _scene: GrowthScene
var _scene_t: float = 0.0
## The player let the dizzy wild titan go: it runs off rather than sinking down.
var _let_go_pressed: bool = false
## The fight is over but its growth scenes play first: the end card waits.
var _end_waiting: bool = false
var _end_shown: bool = false
var _lines: Array[String] = []
## Lines still to be told: [text, the titan it is about, seconds to wait after the one before, whether that one
## has all its time first]. One that waits no seconds of its own waits until the one before could be read.
var _later: Array[Array] = []
## The foe's turn is being said: its line waits until the box's newest could be read, whatever the foe does.
var _foe_acts: bool = false
## Our hit is a combo: its line says so (COMBO stands big on the screen too).
var _combo: bool = false
## Lines put off until the level-up scenes are over ("The leader sends the next one!").
var _after_growth: Array[Array] = []
## How long the newest line has stood told in the open box (s).
var _stood: float = 0.0
## How much longer a hit's line stands before the buttons may come (s).
var _hold: float = 0.0
## How long the box of lines has been coming, and going (below 0: it is not).
var _box_in: float = 0.0
var _box_out: float = -1.0
## The buttons were sweeping out when last looked at.
var _left: bool = false
## Letters of the box told so far (below 0: all of them).
var _told: float = -1.0
## Darkens the fight behind the card, and seconds since the card opened.
var _dim: ColorRect
var _card: HudSlab
var _card_age: float = 0.0
var _low: bool = false
## The dizzy question waits for the last hit to be told and its bar to run down.
var _asking: bool = false
## Seconds left in which what a press just brought (the buttons, a card and its choices) takes no press: a
## double tap is one tap.
var _deaf: float = 0.0
## The last lines told, for a player who missed them (FightButtons).
const KEPT_LINES: int = 6
var told_lines: Array[String] = []
var _done: bool = false


func _init() -> void:
	name = "BattleScreen"
	layer = 20


func begin(fight: Battle, opening: String) -> void:
	battle = fight
	duel = FightDuel.new(self)
	HudSlab.set_night(FightPlaces.is_night(str(where.get("setting", ""))))
	_build()
	var settings: GameSettings = GameAudio.of(self).settings
	battle.timing_scale = BattleRules.EASY_TIMING if settings.easy_timing else 1.0
	camera.gentle = settings.gentle_effects
	screen_fx.gentle = settings.gentle_effects
	stage_set.gentle = settings.gentle_effects
	_say_line(opening)
	GameInput.of(self).kind_changed.connect(_on_kind_changed)
	refresh()
	kicks_music = shows_on()
	FightSound.attach(self)
	if kicks_music:
		_play(FightShows.entrance(self))
		# Its opening cue now (titans and plates hidden, the first shot), so no frame shows the fight.
		_show.advance(0.0)


## The first key or controller press shows the highlight (and moves nothing).
func _on_kind_changed(_kind: String) -> void:
	if not GameInput.of(self).wants_highlight() or root.get_viewport().gui_get_focus_owner() != null:
		return
	if popup.visible:
		if _settle <= 0.0:
			_arm_popup()
	elif battle.phase == Battle.Phase.CHOOSE and not _ball_busy() and _show == null:
		_focus_a_button()


func _build() -> void:
	root = Control.new()
	root.name = "Root"
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(root)
	var container := SubViewportContainer.new()
	container.name = "StageView"
	container.stretch = true
	container.set_anchors_preset(Control.PRESET_FULL_RECT)
	container.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(container)
	var view := SubViewport.new()
	view.name = "Viewport"
	view.own_world_3d = true
	view.msaa_3d = Viewport.MSAA_2X
	view.gui_disable_input = true
	container.add_child(view)
	_stage = Node3D.new()
	view.add_child(_stage)
	_build_stage()
	screen_fx = FightScreenFx.new()
	root.add_child(screen_fx)
	hud = FightHud.new()
	root.add_child(hud)
	for side: int in 2:
		_bars.append(hud.plates[side].bar)
	# The lines go in a slanted box where the moves are, shown while the player is not choosing (as
	# the genre does it): never over the titans, the plates or the rings.
	log_box = PanelContainer.new()
	log_box.name = "Log"
	log_box.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	log_box.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	log_box.offset_left = -LOG_SIZE.x * 0.5
	log_box.offset_right = LOG_SIZE.x * 0.5
	log_box.offset_top = -LOG_SIZE.y - FightHud.MARGIN
	log_box.offset_bottom = -FightHud.MARGIN
	log_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	log_box.visible = false
	log_box.offset_transform_enabled = true
	log_box.offset_transform_visual_only = true
	root.add_child(log_box)
	# The look of the box people talk in (TextBox): the titan the line is about breaks out of it at the left.
	log_face = TextFace.new()
	log_face.words_from = LOG_WORDS_FROM - 2.0
	var behind := Control.new()
	behind.mouse_filter = Control.MOUSE_FILTER_IGNORE
	log_box.add_child(behind)
	behind.add_child(log_face.behind)
	var log_slab: HudSlab = HudSlab.make(TextLook.TOP, TextLook.LOW, 26.0)
	log_slab.name = "LogSlab"
	log_slab.rim(TextLook.RIM, 4.0)
	log_slab.set_part("shadow", 0.55)
	log_box.add_child(log_slab)
	var corner := Control.new()
	corner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	log_box.add_child(corner)
	corner.add_child(log_face)
	message = RichTextLabel.new()
	message.name = "Message"
	message.bbcode_enabled = true
	message.scroll_active = false
	message.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	message.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var room := StyleBoxEmpty.new()
	room.content_margin_left = LOG_WORDS_FROM
	room.content_margin_right = 60.0
	message.add_theme_stylebox_override("normal", room)
	message.add_theme_font_override("normal_font", HudArt.font("words"))
	message.add_theme_color_override("font_outline_color", Color(HudArt.INK, 0.7))
	message.add_theme_constant_override("outline_size", 5)
	message.add_theme_constant_override("line_separation", 2)
	message.mouse_filter = Control.MOUSE_FILTER_IGNORE
	log_box.add_child(message)
	buttons = hud.controls
	move_buttons = hud.move_buttons
	for i: int in move_buttons.size():
		move_buttons[i].pressed.connect(_on_move.bind(i))
	ball_button = hud.ball_button
	ball_button.pressed.connect(_on_ball)
	bag_button = hud.bag_button
	bag_button.pressed.connect(open_bag)
	swap_button = hud.team_button
	swap_button.pressed.connect(_on_swap)
	run_button = hud.run_button
	run_button.pressed.connect(_ask_run)
	_skip_area = Control.new()
	_skip_area.name = "SkipArea"
	_skip_area.set_anchors_preset(Control.PRESET_FULL_RECT)
	_skip_area.visible = false
	_skip_area.gui_input.connect(_on_skip_input)
	root.add_child(_skip_area)
	overlay = Control.new()
	overlay.name = "Overlay"
	overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	overlay.visible = false
	overlay.gui_input.connect(_on_overlay_input)
	root.add_child(overlay)
	_dim = ColorRect.new()
	_dim.name = "Dim"
	_dim.color = Color(HudArt.INK, 0.0)
	_dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_dim.visible = false
	root.add_child(_dim)
	popup = PanelContainer.new()
	popup.name = "Popup"
	popup.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	popup.set_anchors_preset(Control.PRESET_CENTER)
	popup.grow_horizontal = Control.GROW_DIRECTION_BOTH
	popup.grow_vertical = Control.GROW_DIRECTION_BOTH
	popup.custom_minimum_size = Vector2(CARD_WIDE, 0.0)
	popup.visible = false
	popup.offset_transform_enabled = true
	popup.offset_transform_visual_only = true
	popup.offset_transform_pivot_ratio = Vector2(0.5, 0.5)
	popup.visibility_changed.connect(_on_card_shown)
	var card: HudSlab = HudSlab.make(Color(HudSlab.top.lightened(0.06), 0.98), Color(HudSlab.low, 0.98), 28.0)
	# A tall card leans less, or its corners would be far from its words.
	card.set_part("lean", 0.05)
	card.rim(Color(HudArt.CREAM, 0.95), 4.0)
	card.set_part("brush_size", 5.0)
	card.set_part("rough", 0.45)
	card.set_part("grain", 0.07)
	card.name = "Card"
	_card = card
	popup.add_child(card)
	var margins := MarginContainer.new()
	for side: String in ["left", "right"]:
		margins.add_theme_constant_override("margin_" + side, 64)
	margins.add_theme_constant_override("margin_top", 26)
	margins.add_theme_constant_override("margin_bottom", 34)
	popup.add_child(margins)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	popup_title = HudArt.label("title", 50, HudArt.WORDS, 8)
	popup_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	popup_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	# Without a width, a wrapping label asks for one word a line and the popup grows off the screen.
	popup_title.custom_minimum_size = Vector2(CARD_WIDE - 128.0, 0.0)
	popup_art = HBoxContainer.new()
	popup_art.name = "Art"
	popup_art.alignment = BoxContainer.ALIGNMENT_CENTER
	popup_art.add_theme_constant_override("separation", 22)
	popup_text = HudArt.label("words", 30, HudArt.QUIET.lightened(0.4), 5)
	popup_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	popup_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	popup_text.custom_minimum_size = Vector2(CARD_WIDE - 128.0, 0.0)
	popup_buttons = VBoxContainer.new()
	popup_buttons.name = "Choices"
	popup_buttons.add_theme_constant_override("separation", 10)
	column.add_child(popup_title)
	column.add_child(popup_art)
	column.add_child(popup_text)
	popup_coins = HBoxContainer.new()
	popup_coins.name = "Coins"
	popup_coins.alignment = BoxContainer.ALIGNMENT_CENTER
	popup_coins.add_theme_constant_override("separation", 10)
	column.add_child(popup_coins)
	popup_gap = Control.new()
	popup_gap.custom_minimum_size = Vector2(0.0, 6.0)
	column.add_child(popup_gap)
	column.add_child(popup_buttons)
	margins.add_child(column)
	root.add_child(popup)


func _on_card_shown() -> void:
	_dim.visible = popup.visible
	if popup.visible:
		_card_age = 0.0
		_move_card(0.0)


## Runs the card's entrance and its choices; it comes up small and quick, its choices one by one.
func _move_card(step: float) -> void:
	_card_age += step
	var t: float = clampf(_card_age / CARD_IN, 0.0, 1.0)
	_dim.color.a = (LOW_DIM if _low else CARD_DIM) * t
	popup.modulate.a = clampf(t * 1.6, 0.0, 1.0)
	popup.offset_transform_scale = Vector2.ONE * lerpf(0.9, 1.0, HudTile.ease_out(t))
	for child: Node in popup_buttons.get_children():
		(child as HudTile).advance(step)
	for rays: Node in popup_art.find_children("Rays", "", true, false):
		(rays as FightHud.Rays).advance(step)


func _build_stage() -> void:
	camera = FightCamera.new()
	camera.current = true
	# The style's field, light and sky round two earth pads (FightStage): only what the fight's shots
	# (measured for the biggest titans, whose shots stand furthest back) and the level-up scene's
	# close-ups see of it.
	camera.set_up(MINE_AT, FOE_AT, STAGE_TALL[3], STAGE_TALL[3])
	var views: Array[Transform3D] = camera.views()
	var home: Transform3D = camera.transform
	for stage: int in STAGE_TALL:
		# The close-up and the way the camera goes to it.
		var near: Transform3D = GrowthScene.close_up(MINE_AT + Vector3(0.0, PAD_TOP, 0.0), STAGE_TALL[stage])
		for k: int in 4:
			views.append(home.interpolate_with(near, (k + 1) / 4.0))
	stage_set = FightStage.add_to(_stage, [MINE_AT, FOE_AT], PAD_TOP, views, camera.widest(), where)
	_set_up_shots()
	_stage.add_child(camera)
	tamer = FightTamer.make(TAMER_AT, FOE_AT)
	if tamer != null:
		_stage.add_child(tamer)
	ball_throw = BallThrow.new()
	# In the kid's hand; without one it waits in front of our titan and to its right (between it and the wild one),
	# low enough not to hide our titan's face.
	ball_throw.in_hand = tamer != null
	ball_throw.hold_at = tamer.hand() if tamer != null else MINE_AT + Vector3(1.55, 0.75, 1.35)
	_stage.add_child(ball_throw)
	fx = FightFx.new()
	_stage.add_child(fx)
	if tamer != null:
		tamer.braked.connect(fx.skid)
		camera.was_cut.connect(func() -> void: tamer.stand_aside(camera.kid_behind, camera.shot_name == "mine_low"))


## How tall a titan of this species stands in a fight (by its stage).
static func tall_of(species: GameTitans.Titan) -> float:
	var share: float = TitanFigure.FAR_REACHING[species.id][0] if species != null and TitanFigure.FAR_REACHING.has(species.id) else 1.0
	return STAGE_TALL.get(species.stage if species != null else 2, STAGE_TALL[2]) * share


## Stands the two titans whose turn it is; only rebuilds one that changed. A new one steps in out
## of a flash (one called back first shrinks into one). Ours stays as it was while its level-up or
## evolution has yet to be shown (the scene shows the change).
func _show_figures() -> void:
	var sides: Array = [battle.mine(), battle.foe()]
	for side: int in 2:
		var f: Fighter = sides[side]
		var key: String = "%s %s" % [f.uid, f.id]
		if _shown[side] == key or (side == 0 and _growth_pending()):
			continue
		var first: bool = _shown[side] == ""
		var same_titan: bool = _shown[side].get_slice(" ", 0) == f.uid
		_shown[side] = key
		var old: TitanFigure = mine_figure if side == 0 else foe_figure
		var wait: float = 0.0
		var called: bool = false
		if old != null:
			fx.dizzy(old, false)
			if old.visible and not same_titan:
				wait = FightFx.BACK_TIME
				called = side == 0 and tamer != null and shows_on() and _show == null
				fx.call_back(old, tamer.hand if called else Callable())
			else:
				old.queue_free()
		var figure: TitanFigure = TitanFigure.make(f.species, tall_of(f.species), side == 0)
		figure.stand_on_ground(true)
		TitanMoves.of(figure)  # made now, not as the first ring closes
		var at: Vector3 = MINE_AT if side == 0 else FOE_AT
		var to: Vector3 = FOE_AT if side == 0 else MINE_AT
		# On the pad's top, not sunk into it.
		figure.position = at + Vector3(0.0, PAD_TOP, 0.0)
		# A model looks down +z: turn it to face the other side, a little towards the camera.
		figure.rotation.y = atan2(to.x - at.x, to.z - at.z + 2.0)
		_stage.add_child(figure)
		figure.ground_y = figure.global_position.y
		if side == 0:
			mine_figure = figure
		else:
			foe_figure = figure
		# An evolved titan is already shown by its scene; any other steps in (out of its ball, with
		# its close-up and cry, when scenes play; the first ones come in the entrance).
		if called:
			# The kid calls ours back while it still shrinks away, and throws the next one's ball.
			figure.visible = false
			_play(FightShows.send_out(self, side, true))
		elif first or not same_titan:
			fx.step_in(figure, wait)
			if not first and shows_on() and _show == null:
				# The call-back is finished now, so the send-out starts at once.
				fx.finish_all()
				figure.visible = false
				_play(FightShows.send_out(self, side))
	_set_up_shots()


## The camera's shots, for the two titans standing now (their sizes).
func _set_up_shots() -> void:
	var mine_tall: float = mine_figure.height if mine_figure != null else tall_of(battle.mine().species)
	var foe_tall: float = foe_figure.height if foe_figure != null else tall_of(battle.foe().species)
	camera.make_room(battle.mine().species.id, get_viewport().get_visible_rect().size)
	camera.set_up(MINE_AT + Vector3(0.0, PAD_TOP, 0.0), FOE_AT + Vector3(0.0, PAD_TOP, 0.0), mine_tall, foe_tall)


## The kid does `move` (FightTamer), then `then`.
func _kid(move: StringName, then: StringName = FightTamer.READY) -> void:
	if tamer != null:
		tamer.play(move, then)


## The foe's attack is on its way: the kid waits for it with its fists at its chest until it is over, and throws its arm up
## just before the blow lands.
func _kid_waits(step: float) -> void:
	if battle.phase == Battle.Phase.DODGE:
		_tense = FightFx.MOVE_TIME + KID_EASES
		if tamer.move == FightTamer.READY:
			_kid(FightTamer.WATCH)
		return
	_tense = maxf(_tense - step, 0.0)
	if _bar_wait[0] > 0.0 and _bar_wait[0] <= KID_BRACES and tamer.is_free() and tamer.move != FightTamer.FLINCH:
		_kid(FightTamer.FLINCH)
	elif tamer.move == FightTamer.WATCH and _tense <= 0.0 and battle.phase != Battle.Phase.THROWN and _throw < 0.0 and _outcome < 0.0:
		_kid(FightTamer.READY)


## Tells `text` in the box, with the face of the titan it is about (null: the foe).
## With `wait` (s) it comes that much later (a hit's line, when the hit lands); lines keep their order.
func _say_line(text: String, who: Fighter = null, wait: float = 0.0) -> void:
	if who == null:
		who = battle.foe()
	var whole: bool = _foe_acts and _later.is_empty() and log_box.visible and not _newest_read()
	if wait > 0.0 or whole or not _later.is_empty():
		_later.append([text, who, wait, whole])
	else:
		_show_line(text, who)


func _show_line(text: String, who: Fighter) -> void:
	_lines.append(text)
	told_lines.append(text)
	if told_lines.size() > KEPT_LINES:
		told_lines.pop_front()
	_show_face(who.species)
	log_face.self_modulate = Color.WHITE if who.is_up() else Color(0.62, 0.62, 0.70)
	# The turn's last line, told in the open box, stands a moment before the buttons come.
	if battle.phase == Battle.Phase.CHOOSE and log_box.visible:
		_hold = hold_time(text)
	(log_box.get_node("LogSlab") as HudSlab).paint(HudArt.paint_of(who.species.type), 0.24, false, HudArt.stroke_of(who.species.type))
	while _lines.size() > LINES:
		_lines.pop_front()
	# The newest line is big and is told letter by letter; the ones before it stand small above.
	var told: Array[String] = []
	var before: int = 0
	for i: int in _lines.size():
		var words: String = _lines[i].replace("[", "[lb]")
		if i < _lines.size() - 1:
			told.append("[font_size=32][color=#%s]%s[/color][/font_size]" % [HudArt.QUIET.lightened(0.25).to_html(false), words])
			before += _lines[i].length() + 1
		else:
			told.append("[font_size=42][color=#%s]%s[/color][/font_size]" % [line_colour(_lines[i]).to_html(false), words])
	message.text = "\n".join(told)
	# The first letters stand at once, with the face they are about.
	_told = float(mini(before + FIRST_LETTERS, before + _lines[-1].length()))
	_stood = 0.0
	message.visible_characters = int(_told)


## The titan the box's line is about, in its type's paint; a new one pops up.
func _show_face(species: GameTitans.Titan) -> void:
	if species == _face_of:
		return
	_face_of = species
	log_face.show_picture(HudArt.face(species), HudArt.paint_of(species.type).lightened(0.12), 1, LOG_FACE)
	log_face.stand_in(LOG_SIZE)
	log_face.pop(TextLook.calm(self))


## A line about `who` as a child would say it: "Super hit! Vinelet loses 18."
static func told_as(who: String, text: String) -> String:
	if text.begins_with("-"):
		var lost: String = "%s loses %s." % [who, text.trim_prefix("-").get_slice(" ", 0)]
		if text.contains("Super"):
			lost = "Super hit! " + lost
		elif text.contains("Weak"):
			lost = "Weak hit. " + lost
		# Nearly dodged: it hurt half as much.
		return "Close! " + lost if text.contains("Close!") else lost
	if text.begins_with("+"):
		return "%s heals %s!" % [who, text.trim_prefix("+")]
	return THROW_WORDS.get(text, "%s: %s" % [who, text])


## A line's colour: gold for a strong moment, green for a heal, else the words' own.
static func line_colour(text: String) -> Color:
	if text.contains("Super") or text.contains("COUNTER") or text.contains("Perfect") or text.contains("grew") or text.contains("evolved"):
		return HudArt.GOLD
	if text.contains(" heals ") or text.contains(" +"):
		return Color(0.6, 1.0, 0.7)
	return HudArt.WORDS


## How long `text` stands once told, to be read (s).
static func read_time(text: String) -> float:
	return minf(READ_MOST, READ_LEAST + READ_LETTER * text.length())


## How long `text` keeps the buttons away when it ends the turn (s).
static func hold_time(text: String) -> float:
	if text.ends_with(" is fired up!"):
		return FIRED_UP_HOLD
	if text.ends_with(" powers up!"):
		return POWERS_UP_HOLD
	return maxf(HOLD, read_time(text) * FOLLOWS)


## Whether every line has been told and the newest could be read (a box that is not shown holds no turn up).
func lines_read() -> bool:
	return _later.is_empty() and (not log_box.visible or _newest_read())


## The newest line has stood `share` of its time, `less` some seconds.
func _newest_read(share: float = 1.0, less: float = 0.0) -> bool:
	return _lines.is_empty() or (_told < 0.0 and _stood >= read_time(_lines[-1]) * share - less)


## Whether the foe's turn may come: the start of it still leaves the newest line in the box.
func foe_may_go() -> bool:
	return _later.is_empty() and (not log_box.visible or _newest_read(1.0, FOE_UNDER if shows_on() else 0.0))


## Whether a level-up or the end may be shown: the hit before it has been told, and stood as long as before any line that
## follows it (it stays above the scene's own words).
func _hit_was_told() -> bool:
	return _landed_lines() and (not log_box.visible or _newest_read(FOLLOWS))


## Tells more of the newest line.
func _tell(step: float) -> void:
	while not _later.is_empty():
		var follows: bool = _later[0][2] <= 0.0
		_later[0][2] -= step
		if _later[0][2] > 0.0 or (follows and not _newest_read(1.0 if _later[0][3] else FOLLOWS)):
			break
		var line: Array = _later.pop_front()
		_show_line(line[0], line[1])
		_hold = hold_time(line[0])
	if not log_box.visible:
		return
	if _told < 0.0:
		_stood += step
		return
	_told += step * TELL_SPEED
	message.visible_characters = int(_told)
	var all: int = 0
	for line: String in _lines:
		all += line.length() + 1
	if _told >= all:
		_told = -1.0
		message.visible_characters = -1


## Shows what the battle has done since the last call.
func refresh() -> void:
	_growth.append_array(battle.growth_events)
	battle.growth_events.clear()
	_show_figures()
	var news: Array = battle.news.duplicate()
	battle.news.clear()
	_take_news(news)
	_show_dizzy_and_fainted()
	var fighters: Array = [battle.mine(), battle.foe()]
	for side: int in 2:
		var f: Fighter = fighters[side]
		if side == 0 and _growth_pending():
			continue  # its scene shows the new level and shape first
		if _bar_of[side] != f.uid:
			# Another titan: its bar starts where its health is.
			_bar_of[side] = f.uid
			_bar_shown[side] = f.hp()
			_bars[side].max_value = f.max_hp()
			_bars[side].value = _bar_shown[side]
			(_bars[side] as FightHud.HealthBar).reset_trail()
		_bars[side].max_value = f.max_hp()
		_bar_shown[side] = minf(_bar_shown[side], f.max_hp())
		_show_plate(side)
		_show_bar(side)
	hud.show_team(battle.party.team(), battle.mine_index)
	# Not while the ball's catch or break-out still plays (the fight is back at CHOOSE by then).
	var choosing: bool = battle.phase == Battle.Phase.CHOOSE and not _ball_busy()
	var list: Array[GameTitans.Move] = battle.moves()
	for i: int in move_buttons.size():
		var b: Button = move_buttons[i]
		b.visible = i < list.size()
		if b.visible:
			hud.show_move(i, list[i], battle.foe().species.type)
			b.disabled = not choosing
	ball_button.visible = not battle.gym
	if not battle.gym:
		var note: String = "%d left" % battle.party.balls
		if battle.party.balls <= 0:
			note = "none left"
		elif not battle.foe_is_low():
			note = "tire it first"
		hud.show_ball(note, battle.party.balls > 0 and not battle.foe_is_low(), battle.foe())
		ball_button.disabled = not (choosing and battle.can_throw())
	hud.wire_ball(ball_button.visible)
	bag_button.disabled = not choosing
	swap_button.disabled = not (choosing and battle.can_swap())
	run_button.disabled = not choosing
	run_button.text = "Leave" if battle.gym else "Run"
	_update_view()
	if buttons.visible and not hud.leaving() and choosing and _show == null and not popup.visible and GameInput.of(self).wants_highlight():
		_focus_a_button()


## Says and shows the battle's lines. A power move's lines after its name wait for its cutscene
## (release_news): the hit comes as the move leaves. While a scene plays, every new line waits too.
func _take_news(news: Array) -> void:
	if not news.is_empty():
		_tell_waiting()  # the fight has moved on: what still waited is told first
	for k: int in news.size():
		var entry: Array = news[k]
		if _show != null and not _releasing:
			_held_news.append(entry)
			continue
		var who: String = entry[1]
		var text: String = entry[0]
		line_shown.emit(text, who)
		if who.is_empty():
			if text.begins_with("Combo!"):
				_combo = true
				continue
			_say_line(text, _who_of_line(entry))
			if entry.size() > 2:
				_combo = false
				var side: int = 0 if entry[2] == "me" else 1
				var move: GameTitans.Move = _note_move(text, side)
				if side == 0 and move != null and _is_power(move) and shows_on() and _show == null:
					var key: String = "%d %s" % [side, move.id]
					_play(FightShows.power_move(self, side, move, not _seen_power.has(key)))
					_seen_power[key] = true
			continue
		var f: Fighter = battle.mine() if who == "me" else battle.foe()
		var about: int = 0 if who == "me" else 1
		_show_news(text, about)
		var told: String = told_as(f.title(), text)
		if _combo and about == 1 and text.begins_with("-"):
			_combo = false
			told = told.replace("Super hit!", "Super combo!") if told.begins_with("Super hit!") else "Combo! " + told
		# The box tells a hit as the bar falls: not before it lands, and once its move could be read.
		_say_line(told, f, _bar_wait[about] + MOVE_STANDS if text.begins_with("-") else 0.0)


## Which titan a line that names no speaker is about: whose move it is, else whose name it says (the
## foe's, or one of our team's, on the bench too), else the foe. Who sends the next one comes with the face of
## the one that is coming, not of the one that is down.
func _who_of_line(entry: Array) -> Fighter:
	if entry.size() > 2:
		return battle.mine() if entry[2] == "me" else battle.foe()
	var text: String = entry[0]
	# (The longest name it says: "Nightdust Driplet" says "Driplet" too.)
	var named: Fighter = null
	for f: Fighter in [battle.foe(), battle.mine()] + battle.party.team():
		if text.contains(f.title()) and (named == null or f.title().length() > named.title().length()):
			named = f
	if named != null:
		return named
	if battle.phase == Battle.Phase.NEXT and text.contains(" sends ") and battle.foe_index + 1 < battle.foes.size():
		return battle.foes[battle.foe_index + 1]
	return battle.mine() if text.begins_with("You") else battle.foe()


## The lines a cutscene held back, now (its move leaves).
func release_news() -> void:
	var held: Array = _held_news
	_held_news = []
	_releasing = true
	_take_news(held)
	_releasing = false


## A move with a type (or a special) gets its cutscene; a plain strike, a guard or a heal does not.
static func _is_power(move: GameTitans.Move) -> bool:
	return (move.kind == "attack" and not move.type.is_empty()) or move.kind == "special"


## The plate's colour, status and titans still to come.
func _show_plate(side: int) -> void:
	var f: Fighter = battle.mine() if side == 0 else battle.foe()
	var status: String = ""
	if not f.is_up():
		status = "DIZZY" if side == 1 and battle.phase == Battle.Phase.DIZZY else "WORN OUT"
	elif side == 0 and battle.guarding:
		status = "GUARD"
	elif side == 1 and battle.foe_is_low() and not battle.gym:
		status = "TIRED"
	if side == 1 and battle.outcome == "caught" and _throw < 0.0:
		status = "CAUGHT"
	var count: int = battle.foes.size() if side == 1 and battle.gym else 0
	var left: int = battle.foes.size() - battle.foe_index - (0 if battle.foe().is_up() else 1)
	hud.plates[side].show_fighter(f, status, count, left)


## The buttons while the player chooses; the box of lines while anything else happens.
func _update_view() -> void:
	# The buttons wait for the camera to be home (_go_home glides it back after a hit seen close).
	var choosing: bool = battle.phase == Battle.Phase.CHOOSE and not _ball_busy() and _scene == null and not _end_waiting and _show == null and not _homing and camera.shot_name == "wide" and _later.is_empty() and _hold <= 0.0
	# The box goes before the buttons come, and pressed buttons sweep out while it comes; a scene or a
	# card takes either away at once.
	var calm: bool = not popup.visible and _show == null and _scene == null
	if not (choosing and calm and log_box.visible):
		_box_out = -1.0
	elif _box_out < 0.0:
		_box_out = 0.0
	choosing = choosing and (_box_out < 0.0 or _box_out >= BOX_TIME)
	if buttons.visible and not choosing and calm and not hud.leaving() and not _left:
		hud.leave()
	if choosing and hud.leaving():
		buttons.visible = false  # so they come in anew
	var were: bool = buttons.visible
	buttons.visible = not popup.visible and (choosing or (calm and hud.leaving()))
	_left = hud.leaving()
	if buttons.visible and choosing and not were and GameInput.of(self).wants_highlight():
		_focus_a_button()
	# A scene with words of its own (the entrance, a cutscene until its move has landed, the victory)
	# shows no box of lines, nor does an open card, nor the moment between the victory and the end card.
	var told: bool = log_box.visible
	log_box.visible = not choosing and not popup.visible and not _victory_done and (_show == null or _show.tells)
	if log_box.visible and not told:
		_box_in = 0.0
		_move_box(0.0)
	_skip_area.visible = _show != null and _show.skippable and not popup.visible


## The box of lines slides up as it comes and down as it goes; the buttons wait for the last hit's line
## to have stood, then for the box to be gone.
func _move_box(step: float) -> void:
	var telling: bool = not _later.is_empty() or _hold > 0.0
	_hold = maxf(0.0, _hold - step)
	_box_in += step
	if _box_out >= 0.0:
		_box_out += step
	var shown: float = smoothstep(0.0, 1.0, (_box_in - BOX_WAIT) / BOX_TIME)
	if _box_out >= 0.0:
		shown = 1.0 - smoothstep(0.0, 1.0, _box_out / BOX_TIME)
	log_box.offset_transform_position = Vector2(0.0, 70.0 * (1.0 - shown))
	log_box.modulate.a = shown
	log_face.advance(step)
	if (telling and _later.is_empty() and _hold <= 0.0) or _box_out >= BOX_TIME or (_left and not hud.leaving()):
		if _box_out >= BOX_TIME:
			# A tap meant for the words, a moment too late, presses none of the buttons that come now.
			_deaf = maxf(_deaf, LATE_TAP)
		_update_view()


## The bar and the words over it, at the health the bar shows now (it runs to the real one).
func _show_bar(side: int) -> void:
	var f: Fighter = battle.mine() if side == 0 else battle.foe()
	if side == 0 and _growth_pending():
		return
	var shown: int = roundi(_bar_shown[side])
	hud.plates[side].show_words(f.title(), f.level, shown, f.max_hp())
	_bars[side].value = _bar_shown[side]
	var share: float = _bar_shown[side] / float(maxi(1, f.max_hp()))
	(_bars[side] as FightHud.HealthBar).colour = bar_colour(share)
	# It starts to droop from half its health on, and is worn out where a wild one is tired enough to throw at.
	var figure: TitanFigure = mine_figure if side == 0 else foe_figure
	if figure != null:
		figure.weary = 1.0 - smoothstep(BattleRules.LOW_HEALTH, 0.5, share)


## A health bar's colour with `share` of the health left.
static func bar_colour(share: float) -> Color:
	return BAR_GOOD if share > 0.5 else (BAR_HALF if share > 0.2 else BAR_LOW)


## Runs each bar towards the titan's real health.
func _run_bars(step: float) -> void:
	if not _held_news.is_empty():
		return  # the hit has not been shown yet (a cutscene holds it)
	var fighters: Array = [battle.mine(), battle.foe()]
	for side: int in 2:
		var f: Fighter = fighters[side]
		if _bar_of[side] != f.uid or (side == 0 and _growth_pending()):
			continue
		if side == 1 and _ball_busy():
			continue  # a caught titan's health is back the moment the catch game ends: show it after the catch
		if _bar_wait[side] > 0.0:
			_bar_wait[side] -= step
			continue
		# A lost fight heals the team at once (Battle): the bar shows the knock-out.
		var to: float = 0.0 if side == 0 and battle.outcome == "lost" else float(f.hp())
		if is_equal_approx(_bar_shown[side], to):
			continue
		_bar_shown[side] = move_toward(_bar_shown[side], to, f.max_hp() * BAR_SPEED * step)
		_show_bar(side)


## Shows the end card if the fight waits for it and nothing is left to play; whether it did.
func _end_when_still() -> bool:
	if not _end_waiting or _show != null or not _held_news.is_empty() or _growth_pending() or _ball_busy() or fx.acting() or not _bars_still() or not _later.is_empty() or not _hit_was_told():
		return false
	var word: String = {"won": "VICTORY!", "badge": "VICTORY!", "caught": "GOTCHA!"}.get(battle.outcome, "")
	if shows_on() and not _victory_done and not word.is_empty():
		# The box goes with it and does not come back: the last hit has all its time first.
		if not lines_read():
			return false
		_victory_done = true
		_play(FightShows.victory(self, word))
		return false
	_end_waiting = false
	_show_end()
	return true


## Whether both bars show their titans' health (none still running; a caught titan's is not shown).
func _bars_still() -> bool:
	var fighters: Array = [battle.mine(), battle.foe()]
	for side: int in (1 if battle.outcome == "caught" else 2):
		var f: Fighter = fighters[side]
		var to: float = 0.0 if side == 0 and battle.outcome == "lost" else float(f.hp())
		if _bar_of[side] == f.uid and not is_equal_approx(_bar_shown[side], to):
			return false
	return true


## Remembers the move side `side` used, as "<titan> uses <move>!" says it (how its hit is shown),
## and shows a guard's shield or a heal's glow. Returns it (null: not found).
func _note_move(text: String, side: int) -> GameTitans.Move:
	var move_name: String = text.get_slice(" uses ", 1).trim_suffix("!")
	var f: Fighter = battle.mine() if side == 0 else battle.foe()
	for move: GameTitans.Move in battle.moves_of(f):
		if move.name == move_name:
			_move_used[side] = move
			var figure: TitanFigure = mine_figure if side == 0 else foe_figure
			if figure != null:
				if move.kind == "guard":
					figure.act("attack")
					fx.shield(figure)
					fx.shock_ring(figure.position + Vector3(0.0, 0.5, 0.0), Color(0.7, 0.85, 1.0), 1.6)
					screen_fx.slam("GUARD!", Color(0.7, 0.85, 1.0), on_screen(chest_of(side)) + Vector2(0.0, -170.0), 90, 0.4)
				elif move.kind == "heal":
					figure.act("attack")
					fx.charge(chest_of(side), FightFx.HEAL, 0.5)
			return move
	return null


## Shows a line about side `side` (0 ours, 1 the wild or leader's) on the stage: a hit flies from the
## other side in its type's way (a plain strike dashes in) and lands, a heal sparkles, a grade rises in
## words. Dodges, counters and what the foe's attack does are the duel's to show.
func _show_news(text: String, side: int) -> void:
	var figure: TitanFigure = mine_figure if side == 0 else foe_figure
	var other: TitanFigure = foe_figure if side == 0 else mine_figure
	if figure == null or other == null:
		return
	var head: Vector3 = figure.position + Vector3(0.0, figure.height * 1.05, 0.0)
	var move: GameTitans.Move = _move_used[1 - side]
	var type: String = move.type if move != null else ""
	if text.begins_with("-"):
		var big: bool = text.contains("Super")
		var weak: bool = text.contains("Weak")
		var words: Color = FightFx.SUPER if big else (FightFx.WEAK if weak else FightFx.HURT)
		var away: Vector3 = figure.position - other.position
		var lands := func() -> void:
			if is_instance_valid(figure):
				figure.act("hit")
				fx.flinch(figure, away)
				# A super hit's word slams in big (_hit_lands): only its number rises.
				fx.rise(head, text.get_slice(" ", 0) if big else text, words)
				if big or text.contains("Critical"):
					Rumble.thump(self)
				else:
					Rumble.tap(self)
				_hit_lands(side, FightScreenFx.type_colour(type), big, weak)
		if not duel.shows(text, side, lands):
			other.act("attack")
			_strike(other, figure, type, lands)
		_move_used[1 - side] = null
	elif text.begins_with("+"):
		fx.sparkle(figure)
		fx.rise(head, text, FightFx.HEAL)
	elif duel.shows(text, side, Callable()):
		_move_used = [null, null]
	elif catch_game == null:
		# Words over its head. (A throw's grade, "Perfect!", is told in the box only: the catch game's
		# own big word is on the screen then.)
		fx.rise(head, text, GameTheme.CREAM)


## `from` hits `to` with a move of `type` ("" a plain strike: it dashes in); `lands` runs on the hit.
## The bar waits for it.
func _strike(from: TitanFigure, to: TitanFigure, type: String, lands: Callable) -> void:
	var side: int = 0 if to == mine_figure else 1
	if type.is_empty():
		_bar_wait[side] = FightFx.DASH_TIME
		fx.dash(from, to.position, lands)
		screen_fx.speed_burst(Color.WHITE, Vector2(0.5, 0.5), 0.35, true)
	else:
		_bar_wait[side] = FightFx.MOVE_TIME
		fx.move(type, FightFx.chest(from), FightFx.chest(to), FightFx.MOVE_TIME, lands)


## The hit lands on side `side`: the impact; a super hit freezes a beat, flashes, shakes and slams
## "SUPER!"; a weak one only nudges.
func _hit_lands(side: int, colour: Color, big: bool, weak: bool) -> void:
	var at: Vector3 = chest_of(side)
	fx.impact(at, colour, big)
	if side == 0 and tamer != null and tamer.is_free() and tamer.move != FightTamer.FLINCH:
		_kid(FightTamer.FLINCH)
	var on: Vector2 = on_screen(at)
	if big:
		_freeze = FREEZE_TIME
		screen_fx.flash(colour, 0.3, 0.75)
		camera.shake(2.0, 0.5)
		camera.punch(12.0, 0.3)
		screen_fx.burst(on, colour.lightened(0.3), 220.0, 0.35)
		screen_fx.slam("SUPER!", FightFx.SUPER, on + Vector2(0.0, -200.0), 110, 0.5, -10.0)
	elif weak:
		camera.shake(0.4, 0.2)
		screen_fx.burst(on, Color(0.8, 0.82, 0.9), 90.0, 0.25)
	else:
		screen_fx.flash(Color.WHITE, 0.12, 0.3)
		camera.shake(1.0, 0.3)
		screen_fx.burst(on, colour.lightened(0.3), 140.0, 0.3)


## Stars round a dizzy wild titan's head; a worn-out titan sinks down (ours too when the fight is
## lost, though Battle has healed the team by then). Not while a shot is on its way: it is hit first.
func _show_dizzy_and_fainted() -> void:
	if fx.shot_flying() or not _held_news.is_empty():
		return
	if foe_figure != null:
		var foe: Fighter = battle.foe()
		# A throw at it (the catch game running, the ball out, its catch or break-out) keeps it up for the ball.
		var throw_on: bool = _ball_busy() or battle.phase == Battle.Phase.THROWN
		var dizzy: bool = not foe.is_up() and battle.phase == Battle.Phase.DIZZY and not throw_on
		if dizzy and foe_figure.visible:
			fx.dizzy(foe_figure, true)
		elif not foe.is_up() and battle.outcome != "caught" and foe_figure.visible and not foe_figure.has_meta(&"fainted") and not throw_on:
			foe_figure.set_meta(&"fainted", true)
			if _let_go_pressed:
				fx.run_off(foe_figure, (FOE_AT - MINE_AT).normalized())
			else:
				fx.faint(foe_figure)
		if not dizzy:
			fx.dizzy(foe_figure, false)
	var mine_down: bool = not battle.mine().is_up() or battle.outcome == "lost"
	if mine_figure != null and mine_down and mine_figure.visible and not mine_figure.has_meta(&"fainted"):
		mine_figure.set_meta(&"fainted", true)
		fx.faint(mine_figure)
		_kid(FightTamer.OH_NO)


func _growth_pending() -> bool:
	return not battle.growth_events.is_empty() or not _growth.is_empty() or _scene != null


## Keeps the highlight on a button the player can press; the turn's best one unless they moved it.
func _focus_a_button() -> void:
	var owner_now: Control = root.get_viewport().gui_get_focus_owner()
	if owner_now is Button and buttons.is_ancestor_of(owner_now) and not (owner_now as Button).disabled \
			and owner_now != run_button and owner_now != swap_button and owner_now != bag_button:
		return
	var start: Button = _best_button()
	if start != null:
		start.grab_focus.call_deferred()


## Where the highlight starts: the button the cue bubble points at (FightCues), else our best attack, else
## the first move that can be pressed.
func _best_button() -> Button:
	var from: Array[Button] = []
	var cues: FightCues = root.get_node_or_null("FightCues") as FightCues
	if cues != null:
		from.append(cues.advised())
	var best: int = battle.best_attack()
	if best >= 0:
		from.append(move_buttons[best])
	from.append_array(move_buttons)
	for b: Button in from:
		if b != null and b.visible and not b.disabled:
			return b
	return null


func _on_move(index: int) -> void:
	if battle.phase != Battle.Phase.CHOOSE or popup.visible or _ball_busy() or _show != null:
		return
	fx.hush()
	_kid(FightTamer.POINT)
	battle.play(index)
	_after_action()


func _after_action() -> void:
	refresh()
	if battle.phase == Battle.Phase.OVER and not _end_waiting and not _end_shown:
		# Saved now, as decided (coins, XP, a trainer's flag), even while a cutscene still plays;
		# the last hit, sink or run-off and its level-ups and evolutions play first (_process),
		# then the end card.
		changed.emit()
		_end_waiting = true
	if _show != null:
		# The turn goes on once the scene is over (the dizzy question, the dodge ring, the wait).
		_resume_after_show = true
		_update_view()
		return
	match battle.phase:
		Battle.Phase.ENEMY:
			_wait = ENEMY_WAIT
		Battle.Phase.NEXT:
			_wait = NEXT_WAIT
		Battle.Phase.DIZZY:
			_asking = true
			_ask_when_told()
		Battle.Phase.DODGE:
			if shows_on() and not _wound_up and battle.chain == 0:
				_wound_up = true
				_play(FightShows.windup(self, battle.incoming))
				_resume_after_show = true
				_update_view()
			else:
				_start_dodge()
		Battle.Phase.OVER:
			_update_view()
			_end_when_still()


## The fight's clock for a frame of `delta` real seconds (FightSound follows the same clock).
func step_of(delta: float) -> float:
	return minf(delta, MAX_STEP) * time_scale


func _process(delta: float) -> void:
	if battle == null or _done:
		return
	var step: float = step_of(delta)
	_deaf = maxf(0.0, _deaf - delta)
	if _freeze > 0.0:
		# A super hit's freeze: everything holds for a beat.
		_freeze -= step
		step *= FREEZE_SPEED
	step = duel.slowed(step)
	fx.advance(step)
	if tamer != null:
		if camera.gliding() and not camera.kid_behind:
			tamer.hop_back()
		_kid_waits(step)
		tamer.advance(step)
		ball_throw.hold_at = tamer.hand()
	if stage_set != null:
		stage_set.advance(step)
	screen_fx.advance(step)
	hud.advance(step)
	_move_box(step)
	_tell(step)
	if popup.visible:
		_move_card(step)
	if _scene == null:
		camera.advance(step)
	_run_bars(step)
	_show_dizzy_and_fainted()
	# No stars once the titan goes into the ball or is up again (a catch).
	if foe_figure != null and (not foe_figure.visible or foe_figure.scale.x < 0.95 or battle.foe().is_up()):
		fx.dizzy(foe_figure, false)
	if _settle > 0.0:
		_settle -= step
		if _settle <= 0.0:
			_arm_popup()
	if popup.visible:
		return
	if _show != null:
		if _show.advance(step):
			_end_show()
		return
	if _go_home():
		return
	# A growth scene waits until the last hit, sink or run-off has played and been read.
	if _scene != null or (not _growth.is_empty() and not _ball_busy() and not fx.acting() and _hit_was_told() \
			and (battle.phase == Battle.Phase.NEXT or battle.phase == Battle.Phase.OVER)):
		_play_growth(step)
		return
	if _end_when_still() or _ask_when_told():
		return
	if _outcome >= 0.0:
		_outcome += step
		ball_throw.outcome_pose(_outcome)
		if tamer != null and tamer.move == FightTamer.WATCH and _outcome >= (KID_JUMPS if _landed else BallThrow.OUTCOME_TIME * BallThrow.STRAIN):
			_kid(FightTamer.CAUGHT if _landed else FightTamer.BROKE)
		if catch_game != null:
			catch_game.advance(step)
		if _outcome >= BallThrow.OUTCOME_TIME:
			_outcome = -1.0
			if not ball_throw.caught:
				ball_throw.finish(true)
			_end_catch_game()
			_after_action()
		return
	if _throw >= 0.0:
		_tell_throw(_throw, _throw + step)
		_throw += step
		ball_throw.throw_pose(minf(_throw, BallThrow.THROW_TIME))
		if _throw >= BallThrow.THROW_TIME:
			_throw = -1.0
			# The ball has got there: now show what was decided when the catch game ended.
			ball_throw.decide(_landed)
			if _landed:
				Rumble.thump(self)
			if catch_game != null:
				catch_game.show_result(_landed)
			_outcome = 0.0
			ball_throw.outcome_pose(0.0)
			refresh()
			if _landed:
				_say_line("You caught %s!" % battle.foe().title())
		return
	match battle.phase:
		Battle.Phase.ENEMY:
			_wait -= step
			if _wait <= 0.0 and foe_may_go():
				battle.foe_turn()
				_foe_acts = true
				_after_action()
				_foe_acts = false
		Battle.Phase.NEXT:
			_wait -= step
			# The last line stands on under the send-out, but not before a level-up or evolution has played: it
			# waits for that line to be read, and is only shown while nobody new stands there.
			if _wait <= 0.0 and _later.is_empty() and not _growth_pending():
				battle.send_next()
				_after_action()
		Battle.Phase.DODGE:
			duel.advance(step)
		Battle.Phase.THROWN:
			_ball_wait += step
			ball_throw.wait_pose(_ball_wait)
			if catch_game != null:
				catch_game.target_at = _heart_point()
				catch_game.advance(step)


## Plays the level-up and evolution scenes one after the other; the fight waits for them.
func _play_growth(step: float) -> void:
	if _scene == null:
		# The scene takes the camera from the fight's own view, and gives it back there.
		camera.home()
		var next: Dictionary = _growth.pop_front()
		if next["from"] != next["to"]:
			_evolved = next
		_scene = GrowthScene.make(next, battle.titans, MINE_AT + Vector3(0.0, PAD_TOP, 0.0), camera)
		_scene.gentle = camera.gentle
		_scene_t = 0.0
		fx.finish_all()
		if tamer != null:
			tamer.visible = false
		for figure: TitanFigure in [mine_figure, foe_figure]:
			if figure != null:
				figure.set_meta(&"was_shown", figure.visible)
				figure.visible = false
		_stage.add_child(_scene)
		_after_growth.append_array(_later)
		_later.clear()
		_say_line(_scene.before if _scene.evolving else _scene.title, next["fighter"])
		if _scene.evolving:
			# What it turns into, name and face, is told as it is seen.
			var was: String = str(next["from"])
			_show_face(battle.titans.dark_of(was) if (next["fighter"] as Fighter).species.dark else battle.titans.get_titan(was))
		_update_view()
		if not _scene.evolving:
			var s: Vector2 = screen_fx.screen_size()
			screen_fx.slam("LEVEL UP!", FightFx.SUPER, Vector2(s.x * 0.5, s.y * 0.2), 110, 1.2, -6.0)
	var before: float = _scene_t
	_scene_t += step
	if _scene.evolving and before < GrowthScene.FLASH_AT and _scene_t >= GrowthScene.FLASH_AT:
		Rumble.roll(self)
		var s: Vector2 = screen_fx.screen_size()
		screen_fx.flash(Color.WHITE, 0.5, 0.9)
		_show_line(_scene.title, _scene.event["fighter"])
		screen_fx.slam("EVOLVED!", FightFx.SUPER, Vector2(s.x * 0.5, s.y * 0.2), 120, 1.6, -6.0)
	_scene.pose(minf(_scene_t, _scene.length()))
	if _scene_t < _scene.length():
		return
	_scene.end()
	_scene.queue_free()
	_scene = null
	if tamer != null:
		tamer.visible = true
	for figure: TitanFigure in [mine_figure, foe_figure]:
		if figure != null and figure.has_meta(&"was_shown"):
			figure.visible = figure.get_meta(&"was_shown")
			figure.remove_meta(&"was_shown")
	if _growth.is_empty():
		# Ours now stands as it is (its new shape, level and health).
		_shown[0] = ""
		_bar_of[0] = ""
		if mine_figure != null:
			mine_figure.queue_free()
			mine_figure = null
		refresh()
		_later.append_array(_after_growth)
		_after_growth.clear()
		if mine_figure != null:
			fx.finish_all()
	else:
		_update_view()


func _start_dodge() -> void:
	_wound_up = false
	dodge_time = 0.0
	dodge_pressed = -1.0
	overlay.visible = true
	root.get_viewport().gui_release_focus()
	duel.begin()


## The accept button or a tap while the dodge ring closes.
func press_dodge() -> void:
	if battle.phase == Battle.Phase.DODGE:
		duel.press()


func _on_ball() -> void:
	if popup.visible or _ball_busy() or _show != null or not battle.throw_ball():
		return
	_start_throw()


func _start_throw() -> void:
	changed.emit()
	_throw = -1.0
	_ball_wait = 0.0
	_outcome = -1.0
	# Every step-in or flinch is at its end pose, so the titan the ball takes in is whole and home.
	# The stars stop: the throw is its own show (and _show_dizzy_and_fainted keeps them off).
	fx.finish_all()
	fx.dizzy(foe_figure, false)
	_kid(FightTamer.AIM)
	ball_throw.aim(foe_figure, FOE_AT + Vector3(0.0, PAD_TOP, 0.0), camera.still_eye() - FOE_AT)
	ball_throw.wait_pose(0.0)
	_end_catch_game()
	catch_game = CatchGame.new()
	catch_game.timing_scale = battle.timing_scale
	# Over the stage and the buttons, under the popup.
	root.add_child(catch_game)
	root.move_child(catch_game, popup.get_index())
	catch_game.finished.connect(end_catch)
	catch_game.start(_heart_point())
	root.get_viewport().gui_release_focus()
	# The game says what to do while it runs; a line here would stay after the throw.
	refresh()


## Where the catch game's heart sits on screen: the wild titan's middle.
func _heart_point() -> Vector2:
	var tall: float = foe_figure.height if foe_figure != null else 1.4
	return camera.still_position(FOE_AT + Vector3(0.0, PAD_TOP + tall * 0.5, 0.0))


## The catch game ended with the titan `calm` (0..1): the throw is decided and saved now, so closing the
## game during the throw loses nothing (the ball, the catch, a dizzy win's XP and coins) and gives
## nothing twice; the ball flies and shows the result when it gets there.
func end_catch(calm: float) -> void:
	if battle.phase != Battle.Phase.THROWN or _throw >= 0.0:
		return
	if catch_game != null and catch_game.running:
		catch_game.stop(false)  # ended from outside (a test, a shortcut): it reports nothing more
	_landed = battle.land_calm(calm)
	ball_throw.golden = BattleRules.calm_word(calm) == "Perfect!"
	changed.emit()
	_throw = 0.0
	# The box tells the throw from here on, with nothing left in it from before.
	_tell_waiting()
	_lines.clear()
	_say_line(THROW_CALL, battle.mine())
	_kid(FightTamer.PITCH, FightTamer.WATCH)


## A line for each rock of the ball, as it starts (`from` and `to`: seconds into the throw).
func _tell_throw(from: float, to: float) -> void:
	for k: int in ROCK_LINES.size():
		var at: float = BallThrow.THROW_TIME - BallThrow.ROCK_EVERY * (BallThrow.ROCKS - k)
		if from < at and to >= at:
			Rumble.tap(self)
			_say_line(ROCK_LINES[k])


func _end_catch_game() -> void:
	if catch_game != null:
		catch_game.queue_free()
		catch_game = null


# --- the scenes (FightShows) and what they use -------------------------------------------------

## Whether entrances and cutscenes play: always in the game, in a script only when it asks.
static func shows_on() -> bool:
	return shows_in_scripts or Engine.get_main_loop().get_script() == null


## Plays `show`; the fight waits for it (a tap or the accept button skips it).
func _play(show: FightShow) -> void:
	_show = show
	root.get_viewport().gui_release_focus()
	_update_view()


## The scene playing now (null: none).
func show_playing() -> FightShow:
	return _show


## The rest of the scene playing now needs the screen less: the box of lines stands under it.
func tell_under_show() -> void:
	if _show != null and not _show.tells:
		_show.tells = true
		_update_view()


## Skips the scene playing now (what the fight needs of it still happens).
func skip_show() -> void:
	if _show != null and _show.skippable:
		_show.skip()


func _on_skip_input(event: InputEvent) -> void:
	if CatchGame.is_tap(event):
		_skip_area.accept_event()
		skip_show()


## The scene is over: what it held back goes through and the turn goes on.
func _end_show() -> void:
	var resume: bool = _resume_after_show
	if _show.kind == "entrance":
		music_kick()  # skipped before VERSUS: the music still comes in now
	if _show.skipped:
		# What its skipped cues started on the screen (slams, shouts, VERSUS, glitch) ends now.
		screen_fx.finish_all()
		GameAudio.of(self).voices.hush()
		# The second half of a double tap presses none of the buttons that may come now.
		_deaf = maxf(_deaf, DEAF)
	if _show.skipped and _show.kind in ["entrance", "send_out"]:
		# And in 3D (a titan popping in or dropping from the sky), so the titans stand still on
		# their pads before the buttons come; the spotlights' sweep and the ring's flare end too.
		fx.finish_all()
		if tamer != null:
			tamer.settle()
		if stage_set != null:
			stage_set.finish_all()
	_show = null
	_resume_after_show = false
	if not _held_news.is_empty():
		release_news()
	hud.visible = true
	if screen_fx.letterboxed():
		screen_fx.letterbox(false, 0.15)
	fx.hide_backdrop()
	if resume:
		_after_action()
	else:
		refresh()


## The player's turn is seen from the fight's own view: the camera glides home after a hit seen
## from another shot, and the buttons wait for it. Whether it is still on its way.
func _go_home() -> bool:
	var turn: bool = battle.phase == Battle.Phase.CHOOSE and not _ball_busy() and not _end_waiting
	if camera.shot_name != "wide" and turn and not fx.acting():
		camera.glide("wide", 0.35)
		_homing = true
		_update_view()
	if _homing and not camera.moving():
		_homing = false
		refresh()
	return _homing


func figure_of(side: int) -> TitanFigure:
	return mine_figure if side == 0 else foe_figure


## Where side `side`'s titan stands (its pad's top).
func spot_of(side: int) -> Vector3:
	return (MINE_AT if side == 0 else FOE_AT) + Vector3(0.0, PAD_TOP, 0.0)


func chest_of(side: int) -> Vector3:
	var figure: TitanFigure = figure_of(side)
	var tall: float = figure.height if figure != null else STAGE_TALL[2]
	return spot_of(side) + Vector3(0.0, tall * 0.5, 0.0)


## Where `at` is on the screen now (the middle when it is behind the camera).
func on_screen(at: Vector3) -> Vector2:
	if camera.is_position_behind(at):
		return root.size / 2.0
	return camera.unproject_position(at)


## The same as a share of the screen (0..1 each way).
func share_on_screen(at: Vector3) -> Vector2:
	var p: Vector2 = on_screen(at)
	return Vector2(p.x / maxf(root.size.x, 1.0), p.y / maxf(root.size.y, 1.0))


func sfx(sound: String, pitch: float = 1.0) -> void:
	var audio: GameAudio = GameAudio.of(self)
	if audio != null:
		audio.sfx(sound, pitch)


## Side `side`'s titan's battle cry (FightSound's static cry, when it has one).
func cry(side: int) -> void:
	var sound: GDScript = _sound_script()
	if sound.has_method("cry"):
		sound.call("cry", (battle.mine() if side == 0 else battle.foe()).species.look_id())


## The fight music kicks in (FightSound's static music_kick, when it has that; see kicks_music).
func music_kick() -> void:
	if _music_kicked:
		return
	_music_kicked = true
	var sound: GDScript = _sound_script()
	if sound.has_method("music_kick"):
		sound.call("music_kick")


## Where cry and music_kick are asked for: FightSound itself, or a stand-in a test names.
func _sound_script() -> GDScript:
	return sound_script if sound_script != null else FightSound as GDScript


## A villain's fight (their entrance glitches in).
func is_villain() -> bool:
	return battle.is_trainer() and VILLAINS.has(battle.trainer_name)


## The other side's name on the VERSUS slam: a leader's, a trainer's, or the wild titan's.
func foe_side_name() -> String:
	if battle.is_trainer():
		return battle.trainer_name.to_upper()
	if battle.gym:
		return "LEADER " + str(battle.gym_data.get("leader", "")).to_upper()
	return battle.foe().title().to_upper()


## The ball is in the air or its catch or break-out still plays: the fight waits for it.
func _ball_busy() -> bool:
	return _throw >= 0.0 or _outcome >= 0.0


func _on_overlay_input(event: InputEvent) -> void:
	if CatchGame.is_tap(event):
		overlay.accept_event()
		_press()


## The turn is ours, seen from the fight's own view, and only the box of lines keeps the buttons away.
func _reading() -> bool:
	return battle.phase == Battle.Phase.CHOOSE and not buttons.visible and not popup.visible and not _ball_busy() \
		and _show == null and _scene == null and not _end_waiting and not _homing \
		and camera.shot_name == "wide" and not camera.moving() \
		and (not _later.is_empty() or _hold > 0.0 or _box_out >= 0.0)


## Tells the lines still waiting for their hit to land, now.
func _tell_waiting() -> void:
	for line: Array in _later:
		_show_line(line[0], line[1])
	_later.clear()


## Between turns, and before the end, only the box's newest line, told and stood a moment, keeps the next thing waiting.
func _between_turns() -> bool:
	return (battle.phase == Battle.Phase.ENEMY or battle.phase == Battle.Phase.NEXT or _end_waiting) and log_box.visible \
		and not popup.visible and _show == null and _scene == null and not _ball_busy() and not hud.leaving() \
		and _landed_lines() and _told < 0.0 and _stood >= FightShow.SETTLE


## No line still waits for its hit to land; one that only follows another may.
func _landed_lines() -> bool:
	return _later.all(func(line: Array) -> bool: return line[2] <= 0.0)


## The newest line has been read: the next one comes, or the next turn once nothing moves.
func _read_on() -> void:
	_stood = READ_MOST
	if _later.is_empty() and not fx.acting() and _bars_still():
		_wait = 0.0


## Tells what is still to be told now and brings the buttons; that the foe powers up is not passed over, as its
## scene comes with it: the hit before it has been read, and no more.
func _hurry() -> void:
	if not _reading():
		return
	if not _later.is_empty() and str(_later[0][0]).ends_with(" powers up!"):
		_stood = READ_MOST
		return
	_tell_waiting()
	_hold = 0.0
	log_box.visible = false
	_update_view()


func _press() -> void:
	if battle.phase == Battle.Phase.DODGE:
		press_dodge()
	elif battle.phase == Battle.Phase.THROWN and catch_game != null:
		catch_game.tap()


## Any press a button would take: also the copy Godot makes of a tap (as a click) or a click (as a touch).
static func _is_press(event: InputEvent) -> bool:
	return event.is_pressed() and (event is InputEventMouseButton or event is InputEventScreenTouch or event.is_action("ui_accept"))


func _input(event: InputEvent) -> void:
	if battle == null or _done:
		return
	if _deaf > 0.0 and (buttons.visible or popup.visible) and _is_press(event):
		get_viewport().set_input_as_handled()
		return
	if popup.visible:
		return
	if _show != null:
		if _show.skippable and event.is_action_pressed("ui_accept") and not event.is_echo():
			get_viewport().set_input_as_handled()
			skip_show()
		return
	if _reading():
		# A press or a tap while the last line stands: the buttons come at once (it presses none of them).
		var tap: bool = CatchGame.is_tap(event)
		# Not before the hit has landed: a late dodge tap would tell it early. What only follows it may be hurried.
		if (tap or (event.is_action_pressed("ui_accept") and not event.is_echo())) and _landed_lines():
			get_viewport().set_input_as_handled()
			_hurry()
			_deaf = DEAF
		return
	if _between_turns():
		# The same between turns: nobody has to wait for a line they have read.
		if CatchGame.is_tap(event) or (event.is_action_pressed("ui_accept") and not event.is_echo()):
			get_viewport().set_input_as_handled()
			_read_on()
		return
	if battle.phase != Battle.Phase.DODGE and battle.phase != Battle.Phase.THROWN:
		return
	if event.is_action_pressed("ui_accept") and not event.is_echo():
		get_viewport().set_input_as_handled()
		_press()


func _unhandled_input(event: InputEvent) -> void:
	if battle == null:
		return
	if event.is_action_pressed("ui_cancel"):
		# Never let the router take it: that would leave Story Mode in the middle of a fight.
		get_viewport().set_input_as_handled()
		if popup.visible:
			if _settle <= 0.0 and _on_cancel.is_valid():
				_on_cancel.call()
		elif battle.phase == Battle.Phase.CHOOSE and not _ball_busy() and _show == null:
			_ask_run()


## Opens the popup. `choices` is [[name, text, action, look], ...]; `cancel` is what B or Escape does.
## A choice's look (it may be left out): "colour" (its paint), "icon" (HudArt), "item" (an item's
## picture), "fighter" (its face and health).
func _open_popup(title: String, text: String, choices: Array, cancel: Callable, by_itself: bool) -> void:
	_low = false
	popup_title.text = title
	popup_text.text = text
	popup_text.visible = not text.is_empty()
	popup_gap.visible = popup_text.visible
	popup_coins.visible = false
	for box: Node in [popup_buttons, popup_art, popup_coins]:
		for child: Node in box.get_children():
			box.remove_child(child)
			child.queue_free()
	popup_art.visible = false
	popup_title.add_theme_color_override("font_color", HudArt.WORDS)
	# A brush of paint down the card's side, in the colour of what it is about.
	_card.paint(Color(0.45, 0.33, 0.72), 0.12)
	for choice: Array in choices:
		var b: HudTile = _choice(choice[0], choice[1], choice[3] if choice.size() > 3 else {})
		# Greyed only until it settles (_arm_popup); a choice greyed for its own reason stays so.
		b.disabled = by_itself
		if by_itself:
			b.set_meta(&"settling", true)
		b.pressed.connect(func() -> void: _deaf = DEAF)
		b.pressed.connect(choice[2])
		b.arrive(0.03 * b.get_index())
	_on_cancel = cancel
	popup.visible = true
	_update_view()
	overlay.visible = false
	popup.reset_size()
	popup.set_anchors_and_offsets_preset(Control.PRESET_CENTER, Control.PRESET_MODE_MINSIZE)
	root.get_viewport().gui_release_focus()
	_settle = SETTLE if by_itself else 0.0
	_deaf = 0.0 if by_itself else DEAF
	if not by_itself:
		_arm_popup()


## One choice on the card: a slanted tile with its picture, its words and a titan's health.
func _choice(node_name: String, words: String, look: Dictionary) -> HudTile:
	var b: HudTile = HudTile.make(node_name, Vector2(0.0, CHOICE_TALL), HudTile.ROW)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.from = Vector2(50.0, 0.0)
	b.forward = Vector2(8.0, 0.0)
	popup_buttons.add_child(b)
	b.set_colour(look.get("colour", Color(0.4, 0.38, 0.62)), 0.16)
	if look.has("fighter"):
		var f: Fighter = look["fighter"]
		b.set_colour(HudArt.paint_of(f.species.type), 0.24, HudArt.stroke_of(f.species.type))
		b.show_picture(HudArt.face(f.species), CHOICE_TALL + 2.0, -1.0)
		b.right_room = 292.0
		var bar: HudBar = HudBar.make(bar_colour(f.health_share()), 0, 6.0)
		bar.fill(f.health_share())
		bar.set_anchors_preset(Control.PRESET_CENTER_RIGHT)
		bar.offset_left = -300.0
		bar.offset_right = -36.0
		bar.offset_top = 8.0
		bar.offset_bottom = 28.0
		b.add_child(bar)
		var health: Label = HudArt.label("number", 26)
		health.text = "%d/%d" % [f.hp(), f.max_hp()] if f.is_up() else "Worn out"
		health.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		health.set_anchors_preset(Control.PRESET_CENTER_RIGHT)
		health.offset_left = -300.0
		health.offset_right = -34.0
		health.offset_top = -32.0
		health.offset_bottom = 4.0
		b.add_child(health)
	elif look.has("item"):
		b.show_picture(HudArt.item(look["item"]), CHOICE_TALL - 12.0)
	elif look.has("icon"):
		b.show_picture(HudArt.icon(look["icon"]), 48.0)
		if look["icon"] == "back":
			# A way out, not a choice: a short tile.
			b.custom_minimum_size = Vector2(BACK_WIDE, BACK_TALL)
			b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	b.show_text(words)
	return b


func _arm_popup() -> void:
	if not popup.visible:
		return
	var first: Button = null
	for child: Node in popup_buttons.get_children():
		var b: Button = child as Button
		if b.has_meta(&"settling"):
			b.remove_meta(&"settling")
			b.disabled = false
		if first == null and not b.disabled:
			first = b
	if first != null and GameInput.of(self).wants_highlight():
		first.grab_focus.call_deferred()


func _close_popup() -> void:
	popup.visible = false
	_settle = 0.0
	refresh()


## Asks the dizzy question once the fight has come to rest. Whether it did.
func _ask_when_told() -> bool:
	if not _asking or battle.phase != Battle.Phase.DIZZY or popup.visible or _show != null \
			or not _later.is_empty() or _hold > 0.0 or fx.acting() or not _bars_still():
		return false
	if camera.shot_name != "wide":
		# The last hit was seen from elsewhere: back to the fight's own view, where the foe stands.
		camera.glide("wide", 0.35)
	if camera.moving():
		return false
	_asking = false
	(_bars[1] as FightHud.HealthBar).reset_trail()
	_ask_dizzy()
	return true


func _ask_dizzy() -> void:
	_open_popup("%s is dizzy!" % battle.foe().title(), "One last throw, or let it go?", [
		["Throw", "Throw a Tamer Ball\n%d left" % battle.party.balls, _throw_dizzy, {"item": GameItems.TAMER_BALL, "colour": Color(0.86, 0.17, 0.24)}],
		["LetGo", "Let it go", _let_go, {"icon": "run"}],
	], Callable(), true)
	_stand_low()


func _throw_dizzy() -> void:
	if battle.throw_ball():
		popup.visible = false
		_start_throw()


func _let_go() -> void:
	popup.visible = false
	_let_go_pressed = true
	_say_line("%s runs off into the grass." % battle.foe().title())
	battle.let_go()
	_after_action()


func _on_swap() -> void:
	if popup.visible or _ball_busy() or _show != null or not battle.can_swap():
		return
	var choices: Array = []
	var team: Array[Fighter] = battle.party.team()
	for i: int in team.size():
		if i != battle.mine_index and team[i].is_up():
			choices.append(["Swap%d" % i, "%s\nLv %d" % [team[i].title(), team[i].level], _swap_to.bind(i), {"fighter": team[i]}])
	choices.append(["Back", "Back", _close_popup, {"icon": "back"}])
	_open_popup("Who goes in?", "", choices, _close_popup, false)


func _swap_to(index: int) -> void:
	popup.visible = false
	battle.swap(index)
	_after_action()


## The bag: each item the player has, with how many (one they cannot use now is greyed, with why).
func open_bag() -> void:
	if popup.visible or battle.phase != Battle.Phase.CHOOSE or _ball_busy() or _show != null:
		return
	var choices: Array = []
	for item: String in GameItems.bag_items():
		var count: int = battle.party.item_count(item)
		if count > 0:
			choices.append([_node_name(item), "%s  x%d\n%s" % [GameItems.title(item), count, _bag_note(item)], _pick_item.bind(item), {"item": item, "colour": Color(0.16, 0.6, 0.42)}])
	choices.append(["Back", "Back", _close_popup, {"icon": "back"}])
	var text: String = "" if choices.size() > 1 else "Your bag is empty. Buy things at the shop!"
	_open_popup("Your bag", text, choices, _close_popup, false)
	for item: String in GameItems.bag_items():
		var b: Button = popup_buttons.get_node_or_null(_node_name(item)) as Button
		if b != null:
			b.disabled = not _usable(item)
	_arm_popup()


## Under a titan's name when an item is picked: its level, or why the item does nothing for it now.
func _why_not(item: String, f: Fighter, index: int) -> String:
	if battle.item_problem(item, index).is_empty():
		return "Lv %d" % f.level
	if not f.is_up():
		return "Worn out"
	return "Full health!" if GameItems.effect(item) == "heal" else "Wide awake!"


static func _node_name(item: String) -> String:
	return item.to_pascal_case().replace("-", "")


## Can the item be used now on anyone?
func _usable(item: String) -> bool:
	if GameItems.effect(item) == "luck":
		return battle.item_problem(item).is_empty()
	for i: int in battle.party.team().size():
		if battle.item_problem(item, i).is_empty():
			return true
	return false


func _bag_note(item: String) -> String:
	if _usable(item):
		return GameItems.says(item)
	match GameItems.effect(item):
		"heal":
			return "Everyone is healthy (or worn out)."
		"wake":
			return "Nobody is worn out."
	return battle.item_problem(item)


func _pick_item(item: String) -> void:
	if GameItems.effect(item) == "luck":
		_use_item(item, -1)
		return
	var choices: Array = []
	var team: Array[Fighter] = battle.party.team()
	for i: int in team.size():
		var f: Fighter = team[i]
		choices.append(["Titan%d" % i, "%s\n%s" % [f.title(), _why_not(item, f, i)], _use_item.bind(item, i), {"fighter": f}])
	choices.append(["Back", "Back", open_bag_again, {"icon": "back"}])
	_open_popup("%s on who?" % GameItems.title(item), "", choices, open_bag_again, false)
	for i: int in team.size():
		(popup_buttons.get_node("Titan%d" % i) as Button).disabled = not battle.item_problem(item, i).is_empty()
	_arm_popup()


## Back from picking a titan: the bag again.
func open_bag_again() -> void:
	popup.visible = false
	open_bag()


func _use_item(item: String, index: int) -> void:
	if not battle.use_item(item, index):
		return
	if tamer != null:
		tamer.use(item)
	popup.visible = false
	changed.emit()
	_after_action()


func _ask_run() -> void:
	_hurry()
	if popup.visible or not buttons.visible or hud.leaving():
		return
	_open_popup(("Leave the fight?" if battle.is_trainer() else "Leave the gym fight?") if battle.gym else "Run away?", "", [
		["Stay", "Keep fighting", _close_popup, {"icon": "strike", "colour": Color(0.93, 0.34, 0.13)}],
		["Leave", "Leave", _leave, {"icon": "run"}],
	], _close_popup, false)
	_stand_low()


## The card stands at the bottom: the foe it asks about is seen over it.
func _stand_low() -> void:
	_low = true
	popup.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, int(FightHud.MARGIN) - 6)


func _leave() -> void:
	popup.visible = false
	battle.run_away()
	if tamer != null:
		tamer.run_off()
	_after_action()


## True once the end card is up (FightSound starts the end's jingles then).
func end_card_shown() -> bool:
	return _end_shown


func _show_end() -> void:
	_end_shown = true
	changed.emit()
	if tamer != null and battle.outcome != "fled":
		tamer.turn_to_player(true)
		_kid(FightTamer.SLUMP if battle.outcome == "lost" else FightTamer.CHEER)
	var title: String = {
		"won": "You won!", "badge": "You won!" if battle.had_badge else "You won the badge!", "lost": "Your titans are worn out",
		"fled": "You got away", "caught": "You caught %s!" % battle.foe().title(),
	}.get(battle.outcome, "Done")
	var lines: Array[String] = []
	if friendly != null:
		if battle.outcome != "fled":
			lines.append(title)
		title = "Friendly battle"
	if battle.outcome == "caught":
		lines.append("It joins your team." if battle.party.team().has(battle.foe()) else "Your team is full.\nIt lives in %s now." % TeamSwap.LAND)
	if battle.outcome == "lost":
		lines.append("You wake up in the Medical Center. Nothing was lost.")
	lines.append_array(battle.growth)
	var choices: Array = [["GoOn", "Go on", _finish, {"icon": "next", "colour": Color(0.16, 0.6, 0.42)}]]
	if battle.outcome == "caught" and not battle.party.on_team(battle.foe().uid):
		choices.append(["ToTeam", "Put it on my team", _ask_team, {"icon": "team", "colour": Color(0.86, 0.6, 0.12)}])
	_open_popup(title, _end_text(lines), choices, Callable(), true)
	popup_title.add_theme_color_override("font_color", HudArt.GOLD if battle.outcome in ["won", "badge", "caught"] else HudArt.WORDS)
	_show_end_art()
	# The one thing left to press is painted all over.
	var on: HudTile = popup_buttons.get_child(0) as HudTile
	on.centred = true
	on.set_colour(Color(0.16, 0.6, 0.42), 1.6)
	on.lay_out()


## A full team: the one just caught can trade places right here (TeamSwap), or wait in Glimmerland (Titan-dex).
func _ask_team() -> void:
	if _done or _team_swap != null:
		return
	_team_swap = TeamSwap.make(battle.party, battle.foe().uid)
	_team_swap.done.connect(func(swapped: bool) -> void:
		var said: String = _team_swap.said
		_team_swap = null
		if swapped:
			popup_text.text = said
			(popup_buttons.get_node("ToTeam") as Control).visible = false
		if GameInput.of(self).wants_highlight():
			ScreenKit.focus_soon(popup_buttons.get_node("GoOn" if swapped else "ToTeam") as Control))
	popup.get_parent().add_child(_team_swap)


## A trainer says goodbye after the news, even when an evolution takes the card.
func _end_text(lines: Array[String]) -> String:
	if friendly != null:
		lines.append("%s: %s" % [battle.trainer_name, friendly.goodbye])
	return "\n".join(lines)


## The end card's pictures: who evolved (before and after), who was caught, or who fought, with rays of
## light behind a happy one, and the coins won.
func _show_end_art() -> void:
	if battle.outcome == "fled":
		return
	var who: Fighter = battle.foe() if battle.outcome == "caught" else battle.mine()
	# A win with an evolution is about that; a catch, a badge or a loss says so itself (the evolution is
	# in its lines).
	if battle.outcome == "won" and not _evolved.is_empty():
		who = _evolved["fighter"]
		var old: GameTitans.Titan = battle.titans.get_titan(_evolved["from"])
		if who.species.dark:
			old = battle.titans.dark_of(old.id)
		var named: String = who.nickname if not who.nickname.is_empty() else old.name
		# The title and the two faces say it: of its own lines, only what it is now stays.
		var lines: Array[String] = ["Meet %s, level %d!" % [who.species.name, who.level]]
		if friendly == null:
			popup_title.text = "%s evolved!" % named
		else:
			lines.push_front("%s evolved!" % named)
		lines.append_array(battle.growth)
		for own: String in ["%s is now level %d." % [named, who.level], "%s evolved into %s!" % [named, who.species.name]]:
			lines.erase(own)  # one of each: a namesake's stays
		popup_text.text = _end_text(lines)
		var small := Control.new()
		small.custom_minimum_size = Vector2(156.0, 122.0)
		small.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		popup_art.add_child(small)
		var before: HudSlab = HudSlab.make(Color.WHITE, Color.WHITE, 16.0)
		before.set_anchors_preset(Control.PRESET_TOP_LEFT)
		before.size = small.custom_minimum_size
		small.add_child(before)
		FightHud.show_species(before, old)
		var on: TextureRect = HudArt.icon_view("next", 44.0)
		on.modulate = HudArt.GOLD
		popup_art.add_child(on)
	var place := Control.new()
	place.name = "Star"
	place.custom_minimum_size = Vector2(250.0, 196.0)
	popup_art.add_child(place)
	if battle.outcome != "lost":
		var rays := FightHud.Rays.new()
		rays.name = "Rays"
		rays.reach = 190.0
		rays.set_anchors_preset(Control.PRESET_FULL_RECT)
		place.add_child(rays)
	var face: HudSlab = HudSlab.make(Color.WHITE, Color.WHITE, 22.0)
	face.set_anchors_preset(Control.PRESET_TOP_LEFT)
	face.position = Vector2(8.0, 6.0)
	face.size = Vector2(234.0, 184.0)
	place.add_child(face)
	FightHud.show_face(face, who, battle.outcome != "lost")
	_card.paint(HudArt.paint_of(who.species.type), 0.16)
	if battle.coins_won > 0:
		var coin: TextureRect = HudArt.icon_view("", 46.0)
		coin.texture = HudArt.item("coin")
		popup_coins.add_child(coin)
		var many: Label = HudArt.label("number", 34, HudArt.GOLD, 7)
		many.text = "+%d" % battle.coins_won
		popup_coins.add_child(many)
		popup_coins.visible = true
	popup_art.visible = true
	popup.reset_size()
	popup.set_anchors_and_offsets_preset(Control.PRESET_CENTER, Control.PRESET_MODE_MINSIZE)


func _finish() -> void:
	if _done:
		return
	_done = true
	finished.emit(battle.outcome)
