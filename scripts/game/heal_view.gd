class_name HealView
extends VBoxContainer
## What the Medical Center's healing shows under the healer's words: each team titan with its health
## bar filling from where it was to full (a worn-out one says so, then "Up again!"), and the Tamer
## Balls the healer gives a player who has none, as the ball's model with "+3". Made from the team
## as it was before the heal (before()), so it can show the change after Party.visit_healer().
##   var view := HealView.make(HealView.before(party.team()), given)
## Only a picture: touch, mouse and controller go to the panel's buttons.

## Seconds the bars take to fill, one after another by this much.
const FILL_TIME: float = 0.9
const STAGGER: float = 0.12
const BAR_SIZE: Vector2 = Vector2(300.0, 26.0)
const FULL_COLOR: Color = Color(0.36, 0.8, 0.38)
const LOW_COLOR: Color = Color(0.93, 0.33, 0.25)

## Per titan: [title, level, health share before, max hp].
var rows: Array = []
var given: int = 0
var bars: Array[ProgressBar] = []
var gift: ItemPicture
var _tween: Tween


## The team as it is now, for make(): call it before the heal.
static func before(team: Array[Fighter]) -> Array:
	var out: Array = []
	for f: Fighter in team:
		out.append([f.title(), f.level, f.health_share(), f.max_hp()])
	return out


static func make(team_before: Array, balls_given: int) -> HealView:
	var view := HealView.new()
	view.rows = team_before
	view.given = balls_given
	view._build()
	return view


## True when nobody needed it (every titan was already at full health).
func nobody_hurt() -> bool:
	return rows.all(func(r: Array) -> bool: return float(r[2]) >= 1.0)


func _build() -> void:
	name = "Healing"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 6)
	for i: int in rows.size():
		var r: Array = rows[i]
		var line := HBoxContainer.new()
		line.name = "Titan%d" % (i + 1)
		line.mouse_filter = Control.MOUSE_FILTER_IGNORE
		line.add_theme_constant_override("separation", 16)
		var who := Label.new()
		who.name = "Who"
		who.text = "%s  Lv %d" % [r[0], r[1]]
		who.add_theme_font_size_override("font_size", 28)
		who.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		line.add_child(who)
		var bar := ProgressBar.new()
		bar.name = "Bar"
		bar.show_percentage = false
		bar.custom_minimum_size = BAR_SIZE
		bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		bar.max_value = 1.0
		bar.step = 0.0
		bar.value = float(r[2])
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		bar.add_theme_stylebox_override("background", GameTheme.box(Color(1.0, 1.0, 1.0, 0.15)))
		var fill: StyleBoxFlat = GameTheme.box(_color(float(r[2])))
		fill.shadow_size = 0
		bar.add_theme_stylebox_override("fill", fill)
		for box: String in ["background", "fill"]:
			var style: StyleBoxFlat = bar.get_theme_stylebox(box) as StyleBoxFlat
			style.set_corner_radius_all(13)
			style.set_content_margin_all(0.0)
		line.add_child(bar)
		var state := Label.new()
		state.name = "State"
		state.add_theme_font_size_override("font_size", 26)
		state.custom_minimum_size = Vector2(170.0, 0.0)
		state.text = "Worn out" if float(r[2]) <= 0.0 else ""
		line.add_child(state)
		bars.append(bar)
		add_child(line)
	if given > 0:
		var line := HBoxContainer.new()
		line.name = "Gift"
		line.alignment = BoxContainer.ALIGNMENT_CENTER
		line.mouse_filter = Control.MOUSE_FILTER_IGNORE
		gift = ItemPicture.make(GameItems.TAMER_BALL, 84)
		line.add_child(gift)
		var words := Label.new()
		words.name = "Words"
		words.text = "+%d Tamer Balls" % given
		words.add_theme_color_override("font_color", GameTheme.SUN)
		line.add_child(words)
		add_child(line)


static func _color(share: float) -> Color:
	return LOW_COLOR.lerp(FULL_COLOR, clampf(share * 2.0, 0.0, 1.0))


func _ready() -> void:
	play()


## Fills every bar to full, one after another, and says who got up.
func play() -> void:
	if _tween != null:
		_tween.kill()
		_tween = null
	if nobody_hurt() and gift == null:
		return
	_tween = create_tween().set_parallel()
	for i: int in bars.size():
		var bar: ProgressBar = bars[i]
		if bar.value >= 1.0:
			continue
		var at: float = i * STAGGER
		_tween.tween_method(_fill.bind(bar), bar.value, 1.0, FILL_TIME).set_delay(at).set_trans(Tween.TRANS_SINE)
		if bar.value <= 0.0:
			var state: Label = bar.get_parent().get_node("State") as Label
			_tween.tween_callback(state.set_text.bind("Up again!")).set_delay(at + FILL_TIME)
	if gift != null:
		_tween.tween_callback(gift.pop).set_delay(FILL_TIME)


func _fill(value: float, bar: ProgressBar) -> void:
	bar.value = value
	((bar.get_theme_stylebox("fill") as StyleBoxFlat)).bg_color = _color(value)


## Jumps to the end (every bar full).
func finish() -> void:
	if _tween != null:
		_tween.custom_step(FILL_TIME + STAGGER * bars.size() + 1.0)
