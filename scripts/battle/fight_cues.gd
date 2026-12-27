class_name FightCues
extends Control
## What a child needs to see to choose well, over the fight: a bubble while the player chooses (the
## foe gathers power for a big move, it guards, its type is strong or weak against ours, it is tired
## enough to catch, ours is fired up), which names one button and shows its sign, with a frame round
## that button; and one big word when an answer worked (BLOCKED!, STOPPED!, FIRED UP!, HANGS ON!).
## What the titans themselves do about it is FightActs, how it is drawn CueArt. It only reads the
## Battle and listens to the screen's lines; nothing here changes the fight. The bubble follows the
## titan, so the HUD can be laid out as it likes.

const FIRE: Color = Color(1.0, 0.5, 0.12)
const DANGER: Color = Color(0.96, 0.36, 0.24)
const STEEL: Color = Color(0.5, 0.72, 1.0)
const GOOD: Color = Color(0.36, 0.8, 0.42)
## Seconds the bubble takes to pop in, the gathering scene, and from a hit's line to the big word
## about it.
const POP: float = 0.22
const GATHER_TIME: float = 1.6
const WORD_AFTER: float = 0.55
## A second big word waits until the first has slid away.
const WORD_GAP: float = 0.8
## Seconds "COMBO!" stands by the foe a combo hit: a small tag, as it can come every turn.
const COMBO_TIME: float = 0.9
## A last or a big hit is shown landing this late at most (the fight's seconds).
const LAND_LATEST: float = 0.9
## Seconds the stopped big move is looked at, from where it breaks on the shield.
const BLOCK_HOLD: float = 0.85

const TYPE_WORDS: Dictionary[String, String] = {"fire": "Fire", "water": "Water", "nature": "Nature", "storm": "Storm"}

var fight: BattleScreen
var acts: FightActs
## What the bubble says now ("" none): its title, tip, colour, signs (CueArt; two: the first beats the
## second), the titan it hangs at (0 ours, 1 the foe) and the button it points at (null).
var title: String = ""
var tip: String = ""
var colour: Color = DANGER
var signs: Array[String] = []
var at_side: int = 1
var answer: Button = null
## The move whose button says it would be a combo (-1: none): only the best one, and only when the
## bubble points nowhere.
var combo_on: int = -1
var _frame: Control
var _pop: float = 0.0
var _clock: float = 0.0
## Big words still to come: [seconds left, words, colour, the side they are about].
var _words: Array[Array] = []
## Seconds until the last big word has been read.
var _busy: float = 0.0
var _combo_left: float = 0.0
## The foe's plan its scene was shown for, and the pair whose types were told ("<ours> <foe>").
var _plan_shown: Battle.Plan = Battle.Plan.NONE
var _told: String = ""
var _telling: String = ""
var _big_shown: bool = false
## What the titans show: the foe gathers power, and which of ours is fired up (its uid, "" none: one
## swapped in does not take the fire over).
var _gathers: bool = false
var _burns: String = ""
## The scene that played last frame, and whether our guard is stopping the big move now.
var _show_was: FightShow
var _blocking: bool = false
var _block_left: float = -1.0
## What runs once the hit on its way lands, and how long it has been on its way.
var _on_landing: Array[Callable] = []
var _landing: float = 0.0


static func attach(to: BattleScreen) -> FightCues:
	var cues := FightCues.new()
	cues.name = "FightCues"
	cues.fight = to
	cues.acts = FightActs.new(to)
	cues.set_anchors_preset(Control.PRESET_FULL_RECT)
	cues.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cues.material = CueArt.paint()
	to.root.add_child(cues)
	# Over the plates and buttons, under the scenes' tap area, the dodge ring's and the popup.
	to.root.move_child(cues, to.hud.get_index() + 1)
	to.line_shown.connect(cues._on_line)
	return cues


## The player chooses now (the HUD's buttons may still be on their way out after a choice).
func choosing() -> bool:
	return fight.buttons.visible and fight.battle.phase == Battle.Phase.CHOOSE


## A big word is on its way or being read: the wait before the next turn is not hurried (FightPace).
func busy() -> bool:
	return _busy > 0.0 or not _words.is_empty()


func _on_line(text: String, who: String) -> void:
	var battle: Battle = fight.battle
	if text.begins_with("-"):
		_landing = 0.0
		_on_landing.clear()
		if text.ends_with("Super!"):
			_on_landing.append(_clear_the_number.bind(0 if who == "me" else 1))
		if who == "foe" and (text.ends_with("Super!") or not battle.foe().is_up()):
			_combo_left = 0.0  # that is the word then
		if who == "foe" and not battle.foe().is_up():
			_on_landing.append(acts.throw_back)
		elif who == "me" and _big_shown:
			_on_landing.append(_big_hit_lands)
	if not who.is_empty():
		return
	if text.begins_with("Blocked!"):
		# Said as it broke on the shield (_stop_the_big_move); FIRED UP is the next bubble's.
		if not _blocking:
			_word("BLOCKED!", STEEL, 0, 0.05)
	elif text.ends_with(" is fired up!"):
		_word("FIRED UP!", FIRE, 0)
	elif text.ends_with(" stops its big move!"):
		_word("STOPPED!", GOOD, 1)
	elif text.ends_with(" breaks its guard!"):
		_word("GUARD BROKEN!", GOOD, 1)
	elif text.ends_with(" hangs on!"):
		_word("HANGS ON!", DANGER, 0)
	elif text.begins_with("Combo!"):
		_combo_left = COMBO_TIME


func _word(words: String, of: Color, side: int, after: float = WORD_AFTER) -> void:
	var at: float = after
	for waiting: Array in _words:
		at = maxf(at, float(waiting[0]) + WORD_GAP)
	_words.append([at, words, of, side])


func _process(delta: float) -> void:
	var step: float = fight.step_of(delta)
	_clock += step
	_busy = maxf(0.0, _busy - step)
	_combo_left = maxf(0.0, _combo_left - step)
	var show: FightShow = fight.show_playing()
	if show != _show_was and show != null:
		_words.clear()  # a new scene has words of its own
	_show_was = show
	if choosing() and _words.any(func(waiting: Array) -> bool: return waiting[1] == "FIRED UP!"):
		_words = _words.filter(func(waiting: Array) -> bool: return waiting[1] != "FIRED UP!")  # the bubble says it
	for waiting: Array in _words.duplicate():
		waiting[0] = float(waiting[0]) - step
		if float(waiting[0]) <= 0.0:
			_words.erase(waiting)
			_say_big(waiting[1], waiting[2], waiting[3])
	_watch_the_landing(step)
	_show_the_big_move()
	_stop_the_big_move(step)
	var battle: Battle = fight.battle
	# Until it leaves: a blocked one has broken on the shield already.
	var coming: bool = battle.phase == Battle.Phase.DODGE and battle.incoming_big and not (_blocking and _block_left >= 0.0)
	if fight._held_news.is_empty() and not fight.fx.shot_flying():
		# Not before the screen has shown the hit that ends it.
		_gathers = coming or (battle.foe_plan == Battle.Plan.GATHER and _plan_shown == battle.foe_plan)
		_burns = battle.mine().uid if battle.fired_up else ""
	acts.advance(step, _gathers, not _burns.is_empty() and _burns == battle.mine().uid)
	_read()
	_frame_answer()
	visible = not title.is_empty() or _combo_left > 0.0 or (choosing() and combo_on >= 0)
	_pop = minf(1.0, _pop + step / POP) if visible else 0.0
	if visible:
		queue_redraw()


func _say_big(words: String, of: Color, side: int) -> void:
	var s: Vector2 = fight.screen_fx.screen_size()
	_busy = WORD_GAP
	fight.screen_fx.slam(words, of, Vector2(s.x * (0.36 if side == 0 else 0.62), s.y * 0.6), 112, 0.5, -5.0)
	fight.fx.spray(fight.chest_of(side), of, 36, 4.0)
	fight.camera.punch(5.0, 0.25)


func _watch_the_landing(step: float) -> void:
	if _on_landing.is_empty():
		return
	_landing += step
	if fight.fx.shot_flying() and _landing < LAND_LATEST:
		return
	for then: Callable in _on_landing:
		then.call()
	_on_landing.clear()


## SUPER! comes in where the hit's number rises: below it, both can be read.
func _clear_the_number(side: int) -> void:
	_move_word("SUPER!", fight.on_screen(fight.chest_of(side)).y + 70.0)


## Puts the big word `words` of the fight's own scenes at `y` instead; whether it was there.
func _move_word(words: String, y: float) -> bool:
	for node: Node in fight.screen_fx.texts.find_children("Slam*", "Label", true, false):
		if (node as Label).text == words:
			(node as Label).position.y = minf(y, fight.screen_fx.screen_size().y * 0.78)
			return true
	return false


## The foe starts to gather power: a close look at it, once our hit has been read and the box tells of it.
## Its big hit's wind-up shakes the place.
func _show_the_big_move() -> void:
	var battle: Battle = fight.battle
	var told: bool = battle.foe_plan != Battle.Plan.GATHER or fight._later.is_empty()
	if battle.foe_plan != _plan_shown and fight.show_playing() == null and told:
		_plan_shown = battle.foe_plan
		if _plan_shown == Battle.Plan.GATHER and BattleScreen.shows_on():
			fight._play(_gathering())
	var show: FightShow = fight.show_playing()
	var big: bool = battle.phase == Battle.Phase.DODGE and battle.incoming_big and show != null and show.kind == "windup"
	if big and not _big_shown:
		var of: Color = FightScreenFx.type_colour(battle.incoming.type)
		fight.camera.shake(1.4, 0.7)
		fight.screen_fx.flash(DANGER, 0.3, 0.45)
		fight.screen_fx.speed_burst(of, fight.share_on_screen(fight.chest_of(1)), 0.7)
		fight.sfx("throw", 0.55)
	if big:
		_big_shown = true
		# Its name clear of the plates.
		_move_word(battle.incoming.name.to_upper(), fight.screen_fx.screen_size().y * 0.52)
	elif _big_shown and battle.phase != Battle.Phase.DODGE:
		# It leaves (a dodged one too).
		_big_shown = false
		if not _blocking:
			acts.let_go()


## The big hit was not stopped: the ground shakes with it.
func _big_hit_lands() -> void:
	var of: Color = FightScreenFx.type_colour(fight.battle.incoming.type)
	fight.camera.shake(2.4, 0.5)
	fight.screen_fx.flash(of, 0.25, 0.5)
	fight.fx.shock_ring(fight.spot_of(0) + Vector3(0.0, 0.1, 0.0), of, 3.0, 0.5)


## The big move on our guard: no ring to press, our shield stops it, then the turn is over.
func _stop_the_big_move(step: float) -> void:
	var battle: Battle = fight.battle
	if not battle.will_block() or fight.show_playing() != null:
		_blocking = false
		return
	fight.overlay.visible = false
	fight.screen_fx.hide_dodge()
	# Held, and as if pressed: a press now is not "Too early!" (dodge() does not look at it).
	fight.dodge_time = 0.0
	fight.dodge_pressed = 0.0
	if not _blocking:
		_blocking = true
		_block_left = -1.0
		acts.block(battle.incoming, func() -> void:
			_block_left = BLOCK_HOLD
			_say_big("BLOCKED!", STEEL, 0))
	elif _block_left >= 0.0:
		_block_left -= step
		if _block_left < 0.0:
			fight.dodge_time = BattleRules.DODGE_TIME


func _gathering() -> FightShow:
	var show := FightShow.new("gather")
	show.tells = fight.log_box.visible  # the foe's line stands on under it; a box that has gone stays away
	show.at(0.0, func() -> void:
		fight.camera.cut("foe_low")
		fight.camera.drift(0.25)
		fight.cry(1)
		fight.sfx("heal", 0.5))
	show.at(0.25, func() -> void:
		var s: Vector2 = fight.screen_fx.screen_size()
		fight.camera.shake(0.6, 1.0)
		fight.screen_fx.slam("BIG MOVE COMING!", DANGER, Vector2(s.x * 0.5, s.y * 0.7), 104, 1.0, -4.0))
	show.at(GATHER_TIME, func() -> void: fight.camera.home(), true)
	return show


# --- the bubble --------------------------------------------------------------------------------

## The button the bubble points at now (null: none), for where a controller's highlight starts.
func advised() -> Button:
	_read()
	return answer


## Works out what the bubble says, while the player chooses: one thing, and one button for it.
func _read() -> void:
	var battle: Battle = fight.battle
	var pair: String = "%s %s" % [battle.mine().uid, battle.foe().uid]
	combo_on = -1
	if not choosing():
		# The turn went on: the types are told once a pair.
		if _telling == pair and battle.phase != Battle.Phase.CHOOSE:
			_told = pair
		_say("", "", DANGER, [])
		return
	var list: Array[GameTitans.Move] = battle.moves()
	var best: int = battle.best_attack()
	var strong: int = _find(list, func(m: GameTitans.Move) -> bool: return BattleRules.type_multiplier(m.type, battle.foe().species.type) > 1.0)
	var guard: int = _find(list, func(m: GameTitans.Move) -> bool: return m.kind == "guard")
	var mend: int = _find(list, func(m: GameTitans.Move) -> bool: return m.kind == "heal")
	# A SUPER hit or a fired-up one breaks what the foe is up to.
	var breaker: int = strong if strong >= 0 else (best if battle.fired_up else -1)
	var stand: int = battle.matchup(battle.mine())
	if battle.foe_plan == Battle.Plan.GATHER:
		if breaker >= 0:
			_say_move("Big move next!", "%s stops it!", DANGER, breaker)
		elif guard >= 0:
			_say_move("Big move next!", "%s blocks it!", DANGER, guard)
		elif battle.can_swap():
			_say("Big move next!", "Swap! A new titan blocks it.", DANGER, ["team"], fight.swap_button)
		else:
			_say("Big move next!", "Get ready to dodge!", DANGER, ["!"])
	elif battle.foe_plan == Battle.Plan.GUARD:
		if breaker >= 0:
			_say_move("It is on guard!", "%s breaks it!", STEEL, breaker)
		elif mend >= 0 and battle.mine().health_share() < 0.75:
			_say_move("It is on guard!", "Good time for %s!", STEEL, mend)
		else:
			_say("It is on guard!", "Hits do half now.", STEEL, ["guard"])
	elif battle.can_throw():
		_say("It is tired!", "Throw a ball!", GOOD, ["ball"], fight.ball_button)
	elif battle.fired_up and best >= 0:
		_say("Fired up!", "", FIRE, [CueArt.sign_of(list[best])], fight.move_buttons[best], 0)
	elif _told != pair and stand != 0:
		_telling = pair
		var ours: String = battle.mine().species.type
		var theirs: String = battle.foe().species.type
		if stand > 0:
			_say("Good match!", "%s beats %s!" % [TYPE_WORDS.get(ours, ""), str(TYPE_WORDS.get(theirs, "")).to_lower()], GOOD, [ours, theirs], fight.move_buttons[strong] if strong >= 0 else null)
		else:
			_say("Careful!", "%s beats %s!" % [TYPE_WORDS.get(theirs, ""), str(TYPE_WORDS.get(ours, "")).to_lower()], DANGER, [theirs, ours])
	else:
		_say("", "", DANGER, [])
	if answer == null and best >= 0 and battle.combo_with(list[best]):
		combo_on = best


## The bubble about our move number `index`: its name in `words`, its sign, its button.
func _say_move(new_title: String, words: String, of: Color, index: int, side: int = 1) -> void:
	var move: GameTitans.Move = fight.battle.moves()[index]
	_say(new_title, words % move.name, of, [CueArt.sign_of(move)], fight.move_buttons[index], side)


func _say(new_title: String, new_tip: String, of: Color, with_signs: Array[String], points_at: Button = null, side: int = 1) -> void:
	if new_title != title:
		_pop = 0.0
	title = new_title
	tip = new_tip
	colour = of
	signs = with_signs
	answer = points_at
	at_side = side


static func _find(list: Array[GameTitans.Move], fits: Callable) -> int:
	for i: int in list.size():
		if fits.call(list[i]):
			return i
	return -1


func _draw() -> void:
	if choosing() and combo_on >= 0 and fight.move_buttons[combo_on].visible:
		var on: Rect2 = fight.move_buttons[combo_on].get_global_rect()
		_draw_combo(on.position - global_position + Vector2(20.0, -20.0), 1.0, 1.0)
	if _combo_left > 0.0:
		# By the foe's shoulder, under its number: pops in, then fades.
		var pop: float = 1.7 * (1.0 + 0.4 * maxf(0.0, 1.0 - (COMBO_TIME - _combo_left) / 0.12))
		_draw_combo(fight.on_screen(fight.chest_of(1)) + Vector2(-76.0 * pop, 70.0), pop, minf(1.0, _combo_left / 0.2))
	if not title.is_empty():
		_draw_bubble()


func _draw_bubble() -> void:
	var k: float = 1.0 - pow(1.0 - _pop, 3.0)
	var room: float = 116.0 if signs.size() < 2 else 206.0
	var box := Vector2(room + maxf(CueArt.wide(title, 42), CueArt.wide(tip, 31)) + 40.0, 98.0 if tip.is_empty() else 128.0)
	var figure: TitanFigure = fight.figure_of(at_side)
	var tall: float = figure.height if figure != null else 1.4
	# It hangs beside the titan's head, toward the middle; the tail ends beside the head, not on its face.
	var inward: float = 1.0 if at_side == 0 else -1.0
	var head: Vector2 = fight.on_screen(fight.spot_of(at_side) + Vector3(tall * (0.42 if at_side == 0 else -0.3), tall * (0.88 if at_side == 0 else 0.8), 0.0))
	var corner := Vector2(head.x + (44.0 if at_side == 0 else -box.x - 92.0), head.y - box.y * 0.95)
	# Clear of both plates (the top corners) and of the team's dots under ours.
	var plates: float = FightHud.PLATE_SIZE.x + 40.0
	if corner.x < plates or corner.x + box.x > size.x - plates:
		corner.y = maxf(corner.y, FightHud.PLATE_SIZE.y + (110.0 if at_side == 0 else 64.0))
	corner = corner.clamp(Vector2(24.0, 24.0), (size - box - Vector2(24.0, 24.0)).max(Vector2(24.0, 24.0)))
	# It pops out of its tail, and bobs a little.
	var root_at := Vector2(0.0 if at_side == 0 else box.x, box.y * 0.58)
	var hang: Vector2 = corner + root_at + Vector2(0.0, 4.0 * sin(_clock * 3.0))
	draw_set_transform(hang, 0.0, Vector2.ONE * lerpf(0.5, 1.0, k))
	var lean: float = 14.0
	var to_head: Vector2 = head - hang
	# A curved tail, from inside the card's edge to the head and back.
	var tail := PackedVector2Array()
	var from := Vector2(6.0 + 14.0 * inward, -22.0)
	var to := Vector2(6.0 + 14.0 * inward, 20.0)
	var bend := Vector2(to_head.x * 0.45, -4.0)
	var bend_back := Vector2(to_head.x * 0.4, 14.0)
	for i: int in 7:
		var u: float = i / 6.0
		tail.append(from.lerp(bend, u).lerp(bend.lerp(to_head, u), u))
	for i: int in range(1, 7):
		var u: float = i / 6.0
		tail.append(to_head.lerp(bend_back, u).lerp(bend_back.lerp(to, u), u))
	var body: PackedVector2Array = CueArt.moved(CueArt.card(box, lean), -root_at)
	CueArt.rim(self, tail, Color(colour.darkened(0.5), k), 13.0)
	CueArt.rim(self, tail, Color(colour, k), 8.0)
	CueArt.draw_card(self, body, colour, CueArt.CREAM, k)
	draw_colored_polygon(tail, Color(CueArt.CREAM, k))
	var o: Vector2 = -root_at
	var beat: float = 1.0 + 0.05 * sin(_clock * 7.0)
	if signs.size() == 1:
		CueArt.draw_sign(self, signs[0], o + Vector2(66.0, box.y * 0.5), (38.0 if not tip.is_empty() else 33.0) * beat, k)
	elif signs.size() == 2:
		CueArt.draw_sign(self, signs[0], o + Vector2(62.0, box.y * 0.5), 36.0 * beat, k)
		CueArt.draw_arrow(self, o + Vector2(115.0, box.y * 0.5), 13.0, Color(CueArt.INK, 0.8 * k), false)
		CueArt.draw_sign(self, signs[1], o + Vector2(162.0, box.y * 0.54), 27.0, k)
	draw_string(CueArt.font(), o + Vector2(room, 57.0), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 42, Color(CueArt.INK, k))
	draw_string(CueArt.font(), o + Vector2(room - 3.0, 101.0), tip, HORIZONTAL_ALIGNMENT_LEFT, -1, 31, Color(CueArt.INK.lerp(colour.darkened(0.35), 0.55), k))
	draw_set_transform(Vector2.ZERO)


## "COMBO" on a small painted slab with an arrow up (it hits harder), its top left at `at`.
func _draw_combo(at: Vector2, by: float, alpha: float) -> void:
	draw_set_transform(at, 0.0, Vector2.ONE * by)
	CueArt.draw_card(self, CueArt.card(Vector2(140.0, 36.0), 6.0, 10.0), STEEL, STEEL.lightened(0.55), alpha)
	CueArt.draw_arrow(self, Vector2(23.0, 18.0), 11.0, Color(GOOD.darkened(0.35), alpha), true)
	draw_string(CueArt.font(), Vector2(40.0, 27.0), "COMBO", HORIZONTAL_ALIGNMENT_LEFT, -1, 25, Color(CueArt.INK, alpha))
	draw_set_transform(Vector2.ZERO)


# --- the button that answers ----------------------------------------------------------------------

## The frame that breathes round it. It hangs on that button, behind its face, so it is wherever the
## HUD has the button and never over its words.
func _frame_answer() -> void:
	var on: Button = answer if choosing() else null
	if not is_instance_valid(_frame):
		_frame = Control.new()
		_frame.name = "AnswerFrame"
		_frame.show_behind_parent = true
		_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_frame.material = CueArt.paint()
		_frame.draw.connect(_draw_frame.bind(_frame))
		_frame.visible = false
		add_child(_frame)
	_frame.visible = on != null
	if on == null:
		return
	if _frame.get_parent() != on:
		_frame.reparent(on, false)
	_frame.queue_redraw()


## Always green with a cream heart: "press this", whatever the bubble says, and never taken for the
## controller's highlight (gold); a soft one breathes out round it.
func _draw_frame(on: Control) -> void:
	var box: Vector2 = (on.get_parent() as Control).size
	var beat: float = 0.5 + 0.5 * sin(_clock * 5.0)
	var line: PackedVector2Array = _outline(box, 8.0 + beat * 3.0)
	on.draw_polyline(_outline(box, 20.0 + beat * 10.0), Color(GOOD.lightened(0.2), 0.6 * (1.0 - beat * 0.6)), 9.0, true)
	on.draw_polyline(line, GOOD.darkened(0.55), 20.0, true)
	on.draw_polyline(line, GOOD, 13.0, true)
	on.draw_polyline(line, CueArt.CREAM, 5.0, true)


## The outline of a button's slanted slab, `grow` px outside it. `box` is the button's size: the slab
## leans inside it (HudSlab), its top to the right.
static func _outline(box: Vector2, grow: float) -> PackedVector2Array:
	var lean: float = box.y * FightHud.SKEW
	# The slant carries on past the slab, so the frame's sides stay beside it.
	var past: float = grow * FightHud.SKEW
	var top_left := Vector2(lean + past - grow, -grow)
	var top_right := Vector2(box.x + past + grow, -grow)
	return PackedVector2Array([top_left, top_right, Vector2(box.x - lean - past + grow, box.y + grow),
		Vector2(-past - grow, box.y + grow), top_left, top_right])
