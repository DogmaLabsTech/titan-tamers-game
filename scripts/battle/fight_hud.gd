class_name FightHud
extends Control
## The fight's buttons and readouts, the anime way, painted,
## touch first: the moves are three big slanted tiles stepping down at the right thumb (type icon and
## paint, name, power, and a "SUPER!" or "weak" tag against this foe), Bag, Team and Run at the left
## thumb, the Throw! button with the Tamer Ball between them (it glows when a catch is possible). Each
## side has a plate at the top (ours left, theirs right, mirrored): type emblem, name, level, health bar
## (a light chunk drains behind a hit) and numbers, a status tag; ours adds the XP and the team's
## faces under it; a leader's or trainer's a paw for each titan still to come. Controller and keys: a
## gold rim that glows on the button in focus, which comes forward.
## It only shows; BattleScreen fills it, wires the buttons and runs it on the fight's clock (advance).
## Its pieces: HudSlab (the painted panel), HudBar, HudTile (a button), HudArt (type, icons, faces).

## The slant of every panel (the anime look's lean).
const SKEW: float = HudSlab.LEAN
const MOVE_WIDTH: float = 452.0
const MOVE_HEIGHT: float = 120.0
const GAP: float = 13.0
const ACTION_WIDTH: float = 150.0
const BALL_WIDTH: float = 304.0
const PLATE_SIZE: Vector2 = Vector2(540.0, 150.0)
## The bottom edge's margin (px of the 1366x1024 base).
const MARGIN: float = 30.0
## Seconds between one tile's sweep in and the next one's.
const STEP_IN: float = 0.05

## Every button the player chooses with (BattleScreen's `buttons`): shown only while choosing.
var controls: Control
var moves_box: Control
var actions_box: HBoxContainer
var move_buttons: Array[Button] = []
var bag_button: Button
var team_button: Button
var run_button: Button
var ball_button: Button
var plates: Array[Plate] = []
var team_strip: TeamStrip
var _tiles: Array[HudTile] = []
## The button pressed last, and how long the buttons have been going (below 0: they are not).
var _chosen: HudTile
var _leave: float = -1.0


func _init() -> void:
	name = "Hud"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	team_strip = TeamStrip.new()
	team_strip.name = "TeamStrip"
	add_child(team_strip)
	for side: int in 2:
		var plate := Plate.new(side == 1)
		plate.name = "Mine" if side == 0 else "Foe"
		add_child(plate)
		plates.append(plate)
	controls = Control.new()
	controls.name = "Buttons"
	controls.set_anchors_preset(Control.PRESET_FULL_RECT)
	controls.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(controls)
	moves_box = Control.new()
	moves_box.name = "Moves"
	moves_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	controls.add_child(moves_box)
	# The tiles step down along the slant, so the three lean as one.
	var over: float = SKEW * (MOVE_HEIGHT + GAP)
	moves_box.custom_minimum_size = Vector2(MOVE_WIDTH + 2.0 * over, 3.0 * MOVE_HEIGHT + 2.0 * GAP)
	for i: int in 3:
		var tile := MoveTile.new()
		tile.set_up("Move%d" % i, Vector2(MOVE_WIDTH, MOVE_HEIGHT), HudTile.ROW)
		tile.position = Vector2((2 - i) * over, i * (MOVE_HEIGHT + GAP))
		tile.size = Vector2(MOVE_WIDTH, MOVE_HEIGHT)
		moves_box.add_child(tile)
		move_buttons.append(tile)
	actions_box = HBoxContainer.new()
	actions_box.name = "Actions"
	# Leaning boxes stand closer than their corners do.
	actions_box.add_theme_constant_override("separation", 0)
	controls.add_child(actions_box)
	bag_button = _action("Bag", "Bag", "bag", Color(0.16, 0.6, 0.42))
	team_button = _action("Swap", "Team", "team", Color(0.2, 0.46, 0.86))
	run_button = _action("Run", "Run", "run", Color(0.47, 0.44, 0.62))
	var ball: HudTile = HudTile.make("Ball", Vector2(BALL_WIDTH, GameTheme.BUTTON_MIN_HEIGHT), HudTile.ROW)
	ball.from = Vector2(0.0, 90.0)
	ball.forward = Vector2(0.0, -8.0)
	ball.set_colour(Color(0.86, 0.17, 0.24), 0.95)
	ball.words_centred = true
	ball.cue = Goal.new()
	ball.cue.visible = false
	ball.add_child(ball.cue)
	ball.show_picture(HudArt.item(GameItems.TAMER_BALL), 94.0, 1.0)
	controls.add_child(ball)
	ball_button = ball
	for tile: HudTile in tiles():
		tile.pressed.connect(func() -> void: _chosen = tile)
	controls.visibility_changed.connect(_on_controls_shown)
	visibility_changed.connect(_on_shown)


func _ready() -> void:
	_lay_out()
	_wire_focus()
	resized.connect(_lay_out)


## Each piece keeps to its corner at 4:3 and 16:9.
func _lay_out() -> void:
	_pin(plates[0], Vector2(0.0, 0.0), Vector2(MARGIN - 10.0, MARGIN - 6.0))
	_pin(plates[1], Vector2(1.0, 0.0), Vector2(-PLATE_SIZE.x - MARGIN + 10.0, MARGIN - 6.0))
	_pin(team_strip, Vector2(0.0, 0.0), Vector2(MARGIN + 6.0, MARGIN + PLATE_SIZE.y - 8.0))
	var moves: Vector2 = moves_box.custom_minimum_size
	_pin(moves_box, Vector2(1.0, 1.0), Vector2(-moves.x - MARGIN, -moves.y - MARGIN))
	_pin(actions_box, Vector2(0.0, 1.0), Vector2(MARGIN - 6.0, -GameTheme.BUTTON_MIN_HEIGHT - MARGIN))
	# Throw! sits between the two thumbs' groups, on their bottom edge.
	var room_left: float = MARGIN + 3.0 * ACTION_WIDTH + 14.0
	var room_right: float = size.x - moves.x - MARGIN - BALL_WIDTH - 14.0
	var x: float = clampf(size.x * 0.5 - BALL_WIDTH * 0.5, room_left, maxf(room_left, room_right)) if size.x > 0.0 else room_left
	_pin(ball_button, Vector2(0.0, 1.0), Vector2(x, -GameTheme.BUTTON_MIN_HEIGHT - MARGIN))


## Pins `control`'s top-left corner at `offset` from the point `anchor` (0..1 of the screen), at its
## minimum size.
static func _pin(control: Control, anchor: Vector2, offset: Vector2) -> void:
	control.anchor_left = anchor.x
	control.anchor_right = anchor.x
	control.anchor_top = anchor.y
	control.anchor_bottom = anchor.y
	var wanted: Vector2 = control.get_combined_minimum_size()
	control.offset_left = offset.x
	control.offset_top = offset.y
	control.offset_right = offset.x + wanted.x
	control.offset_bottom = offset.y + wanted.y


func _action(node_name: String, words: String, icon: String, colour: Color) -> HudTile:
	var tile: HudTile = HudTile.make(node_name, Vector2(ACTION_WIDTH, GameTheme.BUTTON_MIN_HEIGHT), HudTile.STACK)
	tile.from = Vector2(-90.0, 0.0)
	tile.forward = Vector2(0.0, -8.0)
	tile.set_colour(colour)
	tile.show_picture(HudArt.icon(icon), 54.0)
	tile.show_text(words)
	actions_box.add_child(tile)
	return tile


## Every tile: the moves, Throw!, Run, Team, Bag.
func tiles() -> Array[HudTile]:
	if _tiles.is_empty():
		for b: Button in move_buttons + [ball_button, run_button, team_button, bag_button]:
			_tiles.append(b as HudTile)
	return _tiles


## Back from a scene: the plates slide in again.
func _on_shown() -> void:
	if visible:
		for plate: Plate in plates:
			plate.slide_in()
		team_strip.arrive()


## A choice is made: the pressed button gives and flashes, the others sweep out. They are gone (not
## `leaving` any more) HudTile.LEAVE seconds later; BattleScreen hides them then.
func leave() -> void:
	_leave = 0.0
	for tile: HudTile in tiles():
		tile.leave(tile == _chosen)
	_chosen = null


func leaving() -> bool:
	return _leave >= 0.0


func _on_controls_shown() -> void:
	_leave = -1.0
	if not controls.visible:
		return
	_chosen = null
	for i: int in move_buttons.size():
		(move_buttons[i] as HudTile).arrive(i * STEP_IN)
	(ball_button as HudTile).arrive(STEP_IN)
	(run_button as HudTile).arrive(0.0)
	(team_button as HudTile).arrive(STEP_IN)
	(bag_button as HudTile).arrive(STEP_IN * 2.0)


## The d-pad: up and down go through the moves; left from a move goes to Throw! (or Run when Throw!
## is hidden); along the bottom Bag, Team, Run, Throw! and back to the first move.
func _wire_focus() -> void:
	for i: int in move_buttons.size():
		var b: Button = move_buttons[i]
		b.focus_neighbor_top = move_buttons[maxi(0, i - 1)].get_path()
		b.focus_neighbor_bottom = move_buttons[mini(move_buttons.size() - 1, i + 1)].get_path()
		b.focus_neighbor_right = b.get_path()
	for b: Button in [bag_button, team_button, run_button, ball_button]:
		b.focus_neighbor_top = move_buttons[0].get_path()
		b.focus_neighbor_bottom = b.get_path()
	bag_button.focus_neighbor_left = bag_button.get_path()
	bag_button.focus_neighbor_right = team_button.get_path()
	team_button.focus_neighbor_left = bag_button.get_path()
	team_button.focus_neighbor_right = run_button.get_path()
	run_button.focus_neighbor_left = team_button.get_path()
	ball_button.focus_neighbor_left = run_button.get_path()
	ball_button.focus_neighbor_right = move_buttons[0].get_path()
	wire_ball(true)


## Throw! joins the d-pad's path when it shows.
func wire_ball(shown: bool) -> void:
	var left_of_moves: Button = ball_button if shown else run_button
	for b: Button in move_buttons:
		b.focus_neighbor_left = left_of_moves.get_path()
	run_button.focus_neighbor_right = (ball_button if shown else move_buttons[0]).get_path()


## Fills move tile `index` with `move` against a foe of `foe_type`.
func show_move(index: int, move: GameTitans.Move, foe_type: String) -> void:
	(move_buttons[index] as MoveTile).show_move(move, foe_type)


## Fills Throw!: `words` under it, or how far the foe's health must come down first (Goal).
func show_ball(words: String, too_fresh: bool, foe: Fighter) -> void:
	var ball: HudTile = ball_button as HudTile
	ball.cue.visible = too_fresh
	if too_fresh:
		(ball.cue as Goal).show_foe(foe)
	ball.show_text("Throw!\n%s" % words)


## Fills our team strip.
func show_team(team: Array[Fighter], active: int) -> void:
	team_strip.show_team(team, active)


## Runs everything that moves on the fight's clock.
func advance(step: float) -> void:
	for plate: Plate in plates:
		plate.advance(step)
	team_strip.advance(step)
	if not controls.visible:
		return
	if _leave >= 0.0:
		_leave = _leave + step if _leave < HudTile.LEAVE else -1.0
		for tile: HudTile in tiles():
			tile.advance(step)
		return
	var ball: HudTile = ball_button as HudTile
	ball.calling = not ball.disabled
	for tile: HudTile in tiles():
		tile.advance(step)
	# The ball rocks when it can be thrown.
	ball.picture.pivot_offset = ball.picture.size * 0.5
	ball.picture.rotation = sin(ball._clock * 4.2) * 0.16 if ball.calling else 0.0


## A move's tile: its type's paint and icon, its name, its power as ten small slabs (a heal's as hearts)
## and a tag on the corner against this foe ("SUPER!", "weak").
class MoveTile:
	extends HudTile
	const PIPS: int = 10
	## A heal's row: a titan's health as hearts, those it gives back in full colour.
	const HEARTS: int = 4
	const PIP: Vector2 = Vector2(21.0, 25.0)
	var power: PowerRow
	var tag: Tag

	func set_up(node_name: String, minimum: Vector2, how: int) -> void:
		super(node_name, minimum, how)
		reach = 0.4
		power = PowerRow.new()
		add_child(power)
		tag = Tag.new()
		tag.visible = false
		add_child(tag)

	func show_move(move: GameTitans.Move, foe_type: String) -> void:
		var caring: bool = move.kind == "heal" or move.kind == "guard"
		if move.kind == "heal":
			power.show_power(roundi(BattleRules.MEND_SHARE * HEARTS), HEARTS, "heal", HudArt.HEAL)
		elif move.kind == "guard":
			power.show_power(1, 2, "guard", HudArt.GUARD)  # half the next hit
		else:
			power.show_power(move.power, PIPS, "", HudArt.move_paint(move))
		show_picture(HudArt.icon(HudArt.move_icon(move)), 66.0)
		show_text(move.name)
		set_colour(HudArt.move_paint(move), -1.0, 0 if caring else HudArt.stroke_of(move.type))
		var mult: float = 1.0 if caring else BattleRules.type_multiplier(move.type, foe_type)
		calling = mult > 1.0
		tag.visible = mult != 1.0
		if mult > 1.0:
			tag.show_tag("SUPER!", "up", HudArt.GOLD, HudArt.INK)
		elif mult < 1.0:
			tag.show_tag("weak", "down", Color(0.36, 0.42, 0.62), HudArt.WORDS)
		lay_out()

	func lay_out() -> void:
		super()
		if power == null:
			return
		title.position.y -= 18.0
		power.position = Vector2(title.position.x - 6.0, title.position.y + title.size.y - 5.0)
		tag.position = Vector2(size.x - tag.size.x - 8.0, -27.0)


## Slanted slabs, as many painted as the move is strong; hearts for a heal, shields for a guard.
class PowerRow:
	extends Control
	var strong: int = 0
	var most: int = 0
	var shape: String = ""
	var paint: Color = Color.WHITE

	func _init() -> void:
		name = "Power"
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func show_power(many: int, out_of: int, icon: String, colour: Color) -> void:
		strong = many
		most = out_of
		shape = icon
		paint = colour.lightened(0.28)
		queue_redraw()

	func _draw() -> void:
		var pip: Vector2 = MoveTile.PIP
		var left: float = 5.0
		if not shape.is_empty():
			for i: int in most:
				var here := Rect2(left + i * 41.0, -1.0, 38.0, 38.0)
				draw_texture_rect(HudArt.icon(shape), here, false, Color.WHITE if i < strong else Color(0.42, 0.38, 0.52, 0.6))
			return
		for i: int in most:
			var at := Vector2(left + i * (pip.x + 5.0), 6.0)
			FightHud.lean_box(self, Rect2(at, pip).grow(1.5), Color(HudArt.INK, 0.8))
			FightHud.lean_box(self, Rect2(at, pip), paint if i < strong else Color(1.0, 1.0, 1.0, 0.13))
			if i < strong:
				FightHud.lean_box(self, Rect2(at + Vector2(pip.y * 0.55 * HudSlab.LEAN, 0.0), Vector2(pip.x, pip.y * 0.45)), Color(1.0, 1.0, 1.0, 0.3))


## "Tire it first", without words: the foe's face and its health now, with a ball where the health has
## to come down to.
class Goal:
	extends Control
	var face: HudSlab
	var bar: HudBar

	func _init() -> void:
		name = "Cue"
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		size = Vector2(150.0, 36.0)
		face = HudSlab.make(Color.WHITE, Color.WHITE, 7.0)
		face.set_anchors_preset(Control.PRESET_TOP_LEFT)
		face.set_part("shadow", 0.2)
		face.size = Vector2(46.0, 36.0)
		add_child(face)
		bar = HudBar.make(BattleScreen.BAR_GOOD, 0, 5.0)
		bar.position = Vector2(48.0, 10.0)
		bar.size = Vector2(102.0, 18.0)
		add_child(bar)
		var ball: TextureRect = HudArt.icon_view("", 28.0)
		ball.name = "Mark"
		ball.texture = HudArt.item(GameItems.TAMER_BALL)
		ball.position = Vector2(48.0 + 102.0 * BattleRules.LOW_HEALTH - 14.0, 5.0)
		add_child(ball)

	func show_foe(foe: Fighter) -> void:
		FightHud.show_species(face, foe.species, true)
		bar.set_part("colour", BattleScreen.bar_colour(foe.health_share()))
		bar.fill(foe.health_share())


## A small leaning box, smooth at its edges.
static func lean_box(canvas: CanvasItem, box: Rect2, colour: Color) -> void:
	var lean: float = HudSlab.LEAN * box.size.y
	var points := PackedVector2Array([box.position + Vector2(lean, 0.0), box.position + Vector2(box.size.x, 0.0),
		box.end - Vector2(lean, 0.0), box.position + Vector2(0.0, box.size.y)])
	canvas.draw_colored_polygon(points, colour)
	points.append(points[0])
	canvas.draw_polyline(points, colour, 1.0, true)


## A small slab with an icon and a word or two: a move's "SUPER!", a titan's "TIRED".
class Tag:
	extends Control
	const TALL: float = 44.0
	var slab: HudSlab
	var icon: TextureRect
	var word: Label

	func _init() -> void:
		name = "Tag"
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		slab = HudSlab.make(Color.WHITE, Color.WHITE, 8.0)
		slab.set_part("shadow", 0.3)
		add_child(slab)
		icon = HudArt.icon_view("", 20.0)
		add_child(icon)
		word = HudArt.label("title", 30, HudArt.INK, 0)
		word.add_theme_constant_override("shadow_offset_y", 0)
		add_child(word)

	func show_tag(says: String, icon_id: String, colour: Color, words: Color) -> void:
		word.text = says
		word.add_theme_color_override("font_color", words)
		slab.faces(colour.lightened(0.22), colour.darkened(0.08))
		slab.rim(Color(1.0, 1.0, 1.0, 0.75), 2.0)
		icon.visible = not icon_id.is_empty()
		var x: float = 16.0
		if icon.visible:
			icon.texture = HudArt.icon(icon_id)
			icon.modulate = words
			icon.position = Vector2(x + 1.0, (TALL - 20.0) * 0.5)
			x += 26.0
		var needs: Vector2 = word.get_minimum_size()
		word.position = Vector2(x, (TALL - needs.y) * 0.5)
		word.size = needs
		size = Vector2(x + HudArt.width_of(word) + 18.0, TALL)


## A side's health bar, in ten parts, coloured by how much is left, with a light chunk that waits a
## moment after a hit and then drains to the new health. `value` is the health it shows (BattleScreen
## runs it to the real health).
class HealthBar:
	extends ProgressBar
	## Seconds the chunk waits before draining, and how fast it drains (share a second).
	const HOLD: float = 0.4
	const DRAIN: float = 0.8
	## Under this share left, the bar glows slowly.
	const LOW: float = 0.2
	var colour: Color = Color(0.3, 0.95, 0.45)
	## The chunk's end (in health).
	var trail: float = 0.0
	var bar: HudBar
	var _hold: float = HOLD
	var _clock: float = 0.0

	func _init() -> void:
		show_percentage = false
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_theme_stylebox_override("background", StyleBoxEmpty.new())
		add_theme_stylebox_override("fill", StyleBoxEmpty.new())
		bar = HudBar.make(colour, 10)
		bar.set_anchors_preset(Control.PRESET_FULL_RECT)
		add_child(bar)
		value_changed.connect(func(_v: float) -> void: _show())

	## Starts the chunk where the health is (another titan on the plate).
	func reset_trail() -> void:
		trail = value
		_hold = HOLD
		_show()

	func advance(step: float) -> void:
		_clock += step
		if trail <= value:
			trail = value
			_hold = HOLD
		else:
			_hold -= step
			if _hold <= 0.0:
				trail = move_toward(trail, value, max_value * DRAIN * step)
		_show()

	func low() -> bool:
		return value > 0.0 and value / maxf(max_value, 1.0) <= LOW

	func _show() -> void:
		var top: float = maxf(max_value, 1.0)
		bar.set_part("colour", colour)
		bar.set_part("pulse", 0.5 + 0.5 * sin(_clock * 6.0) if low() else 0.0)
		bar.fill(value / top, trail / top)


## A side's plate: a painted slab with the titan's type emblem at the outer end, its name and level, the
## health bar and numbers, a status tag; ours the XP bar; a leader's the titans still to come.
class Plate:
	extends Control
	const SLAB_TALL: float = 126.0
	## How long a new titan's plate takes to slide in, and a hit's shake (s).
	const SLIDE: float = 0.35
	const SHAKE: float = 0.35
	var foe: bool = false
	var slab: HudSlab
	var emblem: HudSlab
	var friend: TextureRect
	var icon: TextureRect
	var title: Label
	var level: Label
	var health: Label
	var bar: HealthBar
	var xp: HudBar
	var xp_word: Label
	var tag: Tag
	var paws: Array[TextureRect] = []
	var colour: Color = Color.WHITE
	## Where the words and the bar start and end (px).
	var _left: float = 0.0
	var _right: float = 0.0
	var _says: String = ""
	var _who: String = ""
	var _at_level: int = 0
	var _xp_wanted: float = 0.0
	var _xp_shown: float = 0.0
	var _slide: float = 0.0
	var _shake: float = 0.0
	var _last: float = -1.0
	var _clock: float = 0.0

	func _init(is_foe: bool) -> void:
		foe = is_foe
		custom_minimum_size = FightHud.PLATE_SIZE
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		offset_transform_enabled = true
		offset_transform_visual_only = true
		var wide: float = FightHud.PLATE_SIZE.x
		slab = HudSlab.make()
		slab.set_anchors_preset(Control.PRESET_TOP_LEFT)
		slab.position = Vector2(0.0 if foe else 34.0, 2.0)
		slab.size = Vector2(wide - 34.0, SLAB_TALL)
		add_child(slab)
		emblem = HudSlab.make(Color.WHITE, Color.WHITE, 16.0)
		emblem.set_anchors_preset(Control.PRESET_TOP_LEFT)
		emblem.size = Vector2(108.0, 98.0)
		emblem.position = Vector2(wide - 108.0 if foe else 0.0, 14.0)
		emblem.rim(Color(1.0, 1.0, 1.0, 0.95), 4.0)
		add_child(emblem)
		icon = HudArt.icon_view("", 62.0)
		icon.position = emblem.position + (emblem.size - icon.size) * 0.5
		add_child(icon)
		_left = 34.0 if foe else 122.0
		_right = wide - (124.0 if foe else 36.0)
		title = HudArt.label("title", 34)
		title.name = "Title"
		add_child(title)
		if not foe:
			friend = FriendshipHearts.badge(34.0)
			add_child(friend)
		level = HudArt.label("number", 28, HudArt.GOLD)
		level.name = "Level"
		add_child(level)
		bar = HealthBar.new()
		bar.name = "Health"
		bar.position = Vector2(_left - 2.0, 53.0)
		bar.size = Vector2(_right - _left + 4.0, 30.0)
		add_child(bar)
		health = HudArt.label("number", 27)
		health.name = "Numbers"
		add_child(health)
		if not foe:
			xp_word = HudArt.label("title", 25, Color(0.62, 0.86, 1.0), 5)
			xp_word.text = "XP"
			xp_word.position = Vector2(_left - 5.0, 86.0)
			add_child(xp_word)
			xp = HudBar.make(Color(0.32, 0.72, 1.0), 0, 5.0)
			xp.position = Vector2(_left + 38.0, 97.0)
			xp.size = Vector2(188.0, 16.0)
			add_child(xp)
		tag = Tag.new()
		tag.visible = false
		add_child(tag)

	## Fills it for `f`: `status` ("" none) and, for a leader's or trainer's side, `count` titans of
	## which `left` are still to fight.
	func show_fighter(f: Fighter, status: String, count: int = 0, left: int = 0) -> void:
		if not foe:
			friend.visible = f.hearts() == Fighter.FULL_HEARTS
		if f.uid != _who:
			# Another titan: its plate slides in, its XP does not count up from the last one's.
			_who = f.uid
			slide_in()
			_last = -1.0
			_xp_shown = clampf(float(f.xp) / BattleRules.XP_PER_LEVEL, 0.0, 1.0)
		elif f.level != _at_level:
			# A new level: its XP fills up from nothing, never backwards.
			_xp_shown = 0.0
		_at_level = f.level
		colour = HudArt.paint_of(f.species.type)
		icon.texture = HudArt.icon(HudArt.type_icon(f.species.type))
		emblem.faces(colour.lightened(0.2), colour.darkened(0.25))
		slab.paint(colour, 0.38, foe, HudArt.stroke_of(f.species.type))
		_xp_wanted = clampf(float(f.xp) / BattleRules.XP_PER_LEVEL, 0.0, 1.0)
		_show_paws(count, left)
		tag.visible = not status.is_empty()
		if tag.visible:
			match status:
				"GUARD":
					tag.show_tag(status, "guard", HudArt.GUARD.lightened(0.15), HudArt.WORDS)
				"CAUGHT":
					tag.show_tag(status, "heal", HudArt.GOLD, HudArt.INK)
				"WORN OUT":
					tag.show_tag(status, "", Color(0.5, 0.5, 0.6), HudArt.WORDS)
				_:
					tag.show_tag(status, "cosmic" if status == "DIZZY" else "down", HudArt.GOLD, HudArt.INK)
			tag.position = Vector2(_left + 4.0 if foe else _right - tag.size.x, SLAB_TALL - 14.0)

	func slide_in() -> void:
		_slide = SLIDE
		_pose()

	## Its words now: the name, the level, the health.
	func show_words(who: String, at_level: int, hp: int, most: int) -> void:
		_says = "%s  Lv %d   %d/%d" % [who, at_level, hp, most]
		title.text = who
		level.text = "Lv %d" % at_level
		health.text = "%d/%d" % [hp, most]
		var level_wide: float = HudArt.width_of(level)
		level.size = level.get_minimum_size()
		level.position = Vector2(_right - level_wide + 4.0, 12.0)
		var room: float = _right - _left - level_wide - 16.0
		var best_friend: bool = not foe and friend.visible
		if best_friend:
			room -= 40.0
		title.add_theme_font_size_override("font_size", 34)
		var wide: float = HudArt.width_of(title)
		if wide > room:
			title.add_theme_font_size_override("font_size", maxi(23 if best_friend else 18, floori(34.0 * room / wide)))
		title.size = title.get_minimum_size()
		title.scale.x = minf(1.0, room / maxf(1.0, title.size.x)) if best_friend else 1.0
		title.position = Vector2(_left + 4.0, 29.0 - title.size.y * 0.5)
		if best_friend:
			friend.position = Vector2(title.position.x + title.size.x * title.scale.x + 6.0, 12.0)
		health.size = health.get_minimum_size()
		health.position = Vector2(_right - HudArt.width_of(health) - 6.0, 85.0)

	## The same in one line, as a player would read it out.
	func says() -> String:
		return _says

	func _show_paws(count: int, left: int) -> void:
		while paws.size() < count:
			var paw: TextureRect = HudArt.icon_view("team", 25.0)
			paw.position = Vector2(_left + paws.size() * 32.0, 91.0)
			add_child(paw)
			paws.append(paw)
		for i: int in paws.size():
			paws[i].visible = i < count
			# Those still to fight are bright; the beaten ones, at the end, are faint.
			paws[i].modulate = Color.WHITE if i < left else Color(1.0, 1.0, 1.0, 0.24)

	func advance(step: float) -> void:
		_clock += step
		bar.advance(step)
		if _last >= 0.0 and bar.value < _last - 0.01:
			_shake = SHAKE
		_last = bar.value
		_shake = maxf(0.0, _shake - step)
		_slide = maxf(0.0, _slide - step)
		_pose()
		if xp != null:
			_xp_shown = move_toward(_xp_shown, _xp_wanted, step * 0.8)
			xp.fill(_xp_shown)
		# Ours low on health: the plate's edge glows red with the bar (a wild one's has its TIRED tag).
		var alarm: float = 0.5 + 0.5 * sin(_clock * 6.0) if bar.low() and not foe else 0.0
		slab.glow(Color(1.0, 0.25, 0.2, 0.75 * alarm), 24.0)
		slab.rim(Color(colour.lightened(0.45), 0.95).lerp(Color(1.0, 0.45, 0.38), alarm), 3.0)

	## Where the plate is drawn now: sliding in, or shaking from a hit.
	func _pose() -> void:
		var away: float = 1.0 - HudTile.ease_out(1.0 - _slide / SLIDE)
		var side: float = 1.0 if foe else -1.0
		offset_transform_position = Vector2(side * away * 160.0 + sin(_clock * 70.0) * 7.0 * _shake / SHAKE, 0.0)
		modulate.a = clampf(1.0 - _slide / SLIDE * 0.9, 0.0, 1.0)


## Our team under our plate: a small slab per titan with its face on its type's colour and its health
## under it; the one fighting has a gold rim, a worn-out one is grey.
class TeamStrip:
	extends Control
	const TOKEN: Vector2 = Vector2(88.0, 68.0)
	var tokens: Array[HudSlab] = []
	var bars: Array[HudBar] = []
	var _age: float = 0.0

	func _init() -> void:
		custom_minimum_size = Vector2((TOKEN.x - 4.0) * BattleRules.TEAM_SIZE, TOKEN.y + 14.0)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		for i: int in BattleRules.TEAM_SIZE:
			var token: HudSlab = HudSlab.make(Color.WHITE, Color.WHITE, 10.0)
			token.name = "Face%d" % i
			token.set_anchors_preset(Control.PRESET_TOP_LEFT)
			token.position = Vector2(i * (TOKEN.x - 4.0), 0.0)
			token.size = TOKEN
			token.visible = false
			add_child(token)
			tokens.append(token)
			var bar: HudBar = HudBar.make(BattleScreen.BAR_GOOD, 0, 4.0)
			bar.position = Vector2(token.position.x - 3.0, TOKEN.y - 5.0)
			bar.size = Vector2(TOKEN.x - 10.0, 13.0)
			bar.visible = false
			add_child(bar)
			bars.append(bar)
			for part: Control in [token, bar]:
				part.offset_transform_enabled = true
				part.offset_transform_visual_only = true
		arrive()

	## The faces come in one after the other, behind the plate.
	func arrive() -> void:
		_age = 0.0
		advance(0.0)

	func advance(step: float) -> void:
		if _age > 1.0:
			return
		_age += step
		for i: int in tokens.size():
			var t: float = clampf((_age - 0.12 - 0.05 * i) / HudTile.ARRIVE, 0.0, 1.0)
			for part: Control in [tokens[i], bars[i]]:
				part.offset_transform_position = Vector2(-60.0 * (1.0 - HudTile.ease_out(t)), 0.0)
				part.modulate.a = t

	func show_team(team: Array[Fighter], active: int) -> void:
		for i: int in tokens.size():
			var here: bool = i < team.size()
			tokens[i].visible = here
			bars[i].visible = here
			if not here:
				continue
			var f: Fighter = team[i]
			# The one fighting stands out: up a little, with a glow; the others wait, a shade darker.
			tokens[i].position.y = -5.0 if i == active else 0.0
			tokens[i].size.y = TOKEN.y + (5.0 if i == active else 0.0)
			FightHud.show_face(tokens[i], f, i == active, true)
			tokens[i].glow(Color(HudTile.FOCUS, 0.8) if i == active else Color.TRANSPARENT, 14.0)
			if f.is_up() and i != active:
				tokens[i].set_part("lift", -0.12)
			bars[i].set_part("colour", BattleScreen.bar_colour(f.health_share()))
			bars[i].fill(f.health_share())


## A titan's face on its type's colour in `slab`; `chosen` has a gold rim, a worn-out one is grey.
static func show_face(slab: HudSlab, f: Fighter, chosen: bool = false, close: bool = false) -> void:
	show_species(slab, f.species, close)
	slab.rim(HudTile.FOCUS if chosen else Color(HudArt.CREAM, 0.8), 4.0 if chosen else 2.5)
	slab.set_part("grey", 0.0 if f.is_up() else 0.9)
	slab.set_part("lift", 0.0 if f.is_up() else -0.22)


## The face alone. Small (`close`): cut to the slab's shape. Large: all of it.
static func show_species(slab: HudSlab, species: GameTitans.Titan, close: bool = false) -> void:
	var paint: Color = HudArt.paint_of(species.type)
	slab.faces(paint.lightened(0.42), paint.darkened(0.12))
	if close:
		slab.picture(HudArt.face(species, false), Rect2(Vector2.ZERO, slab.size))
	else:
		var side: float = slab.size.y - 4.0
		slab.picture(HudArt.face(species), Rect2((slab.size.x - side) * 0.5, 2.0, side, side))
	slab.rim(Color(HudArt.CREAM, 0.8), 2.5)


## Slow rays of light behind a picture (the end card's), fading out from the middle.
class Rays:
	extends Control
	const COUNT: int = 14
	var paint: Color = HudArt.GOLD
	var reach: float = 150.0
	var _turn: float = 0.0

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func advance(step: float) -> void:
		_turn += step * 0.35
		queue_redraw()

	func _draw() -> void:
		var middle: Vector2 = size * 0.5
		var inner := Color(paint, 0.5)
		var outer := Color(paint, 0.0)
		for i: int in COUNT:
			var a: float = _turn + TAU * i / COUNT
			var far: float = reach * (1.0 if i % 2 == 0 else 0.8)
			draw_polygon(PackedVector2Array([middle, middle + Vector2.from_angle(a - 0.11) * far, middle + Vector2.from_angle(a + 0.11) * far]),
				PackedColorArray([inner, outer, outer]))
