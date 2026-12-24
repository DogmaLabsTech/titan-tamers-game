class_name FightSound
extends Node
## The fight's music and sounds, added to a BattleScreen by FightSound.attach (one call in
## BattleScreen.begin, so the fight code stays about fighting). It starts the fight music (the gym
## piece for a gym fight), plays a sound for each heal and dodge as the screen tells them
## (BattleScreen.line_shown), for each hit as it lands and its faint after it, the Tamer Ball's throw, landing, rocks and break-out in time with the ball on
## screen, a blip for each new line of text, and when the end card shows the jingle for the win, the catch or
## the badge, then one for the level-ups and one for the evolutions. A new fight stops the last one's jingles.
## Whoever opened the fight puts its own music back afterwards (StoryMusic in Story Mode).
##
## The anime fight's moments (for the fight screen and the catch game; each plays on the Sfx bus, so the
## sound volume covers it):
## - FightSound.cry(titan_id): that titan's own battle cry (assets/audio/game/cries/, made by
##   scripts/game/sound/cries.py). Safe for any id: an unknown one plays nothing and returns false.
## - FightSound.music_kick(): when the fight screen has `kicks_music` set to true, the fight's music
##   (fight, gym, or villain against Hackeen, Hackerlord and Darklord) waits in silence from the start of the
##   fight and kicks in here, at the VERSUS slam, from its first beat; if nobody calls it, by itself
##   KICK_LATEST seconds of fight time in. A screen without `kicks_music` hears its music at once.
##   `kicks_music` is read once, when BattleScreen.begin attaches this: declare it with its value
##   (`var kicks_music: bool = true`), not set after begin(). A screen that sets it calls music_kick() on
##   every path, also one that skips the entrance (a rematch, a catch-game scene), or that fight is
##   silent until the safety net.
## - FightSound.entrance() (a titan bursts in), versus() (the VERSUS slam), power_move() (a power move's
##   cutscene), heartbeat(), beat_good(), beat_miss() (the catch game's beats), catch_lock() (caught!),
##   shout() (a tamer's battle cry) and villain_laugh().
##   FightShows calls the first three, the shout and the laugh.
## - Played on their own here, so do not call them too: the super-effective sting with a super hit, and
##   the ball's throw, opening, shutting, rocks and break-out (read from BattleScreen._throw and _outcome). A catch game that
##   does not use those clocks calls FightSound.break_free() itself.

## Seconds after the hit landed before a fainting titan's sound, so the two do not land on top of each other.
const FAINT_DELAY: float = 0.35
## Seconds into the throw (BallThrow's timeline) when the ball lands, and the rocks start.
const LANDS_AT: float = BallThrow.FLY + BallThrow.TAKE_IN + BallThrow.DROP * BallThrow.LANDS
const ROCKS_FROM: float = BallThrow.FLY + BallThrow.TAKE_IN + BallThrow.DROP
## The throw's sounds before that: [seconds into the throw, sound, pitch], in order: it leaves the hand, knocks
## against the titan, springs open, snaps shut, lands.
const THROW_SOUNDS: Array[Array] = [
	[BallThrow.FLY * BallThrow.WIND_UP, "throw", 1.0],
	[BallThrow.FLY, "ball_rock", 1.35],
	[BallThrow.FLY + BallThrow.TAKE_IN * BallThrow.OPENS, "ball_open", 1.0],
	[BallThrow.FLY + BallThrow.TAKE_IN * BallThrow.SHUT, "ball_shut", 1.0],
	[LANDS_AT, "ball_rock", 0.8],
]
## Each rock knocks a little higher than the one before: the question is asked louder.
const ROCK_PITCH: Array[float] = [0.94, 1.06, 1.2]
## Seconds into the outcome when a ball that does not hold bursts open, after it has rattled this often; and when
## a caught one lands from its hop.
const BURSTS_AT: float = BallThrow.OUTCOME_TIME * BallThrow.STRAIN
const RATTLES: int = 4
const HOP_LANDS_AT: float = BallThrow.OUTCOME_TIME * BallThrow.HOP_TO
const JINGLE_OF: Dictionary[String, String] = {"won": "win", "caught": "caught", "badge": "badge"}
## Seconds (fight time) after the fight opens when its music starts if music_kick() was not called.
## Only a safety net: it must outlast the longest entrance (both titans and the slam).
const KICK_LATEST: float = 8.0
## A trainer fight whose trainer's name holds one of these (lower case, no spaces) plays the villain tune.
## So does a trainer fight with one of these titans in the trainer's team.
const VILLAINS: Array[String] = ["hackeen", "hackerlord", "darklord"]

var screen: BattleScreen
var audio: GameAudio
## Sounds waiting to play: [seconds left, sound name].
var _due: Array = []
var _was_guarding: bool = false
var _throw_seen: float = -1.0
## For each hit still to be shown, as it was decided: [was it guarded, did it wear the titan out].
## The screen shows it later (BattleScreen.line_shown), when a lost fight has already healed the team.
var _hits: Array[Array] = []
## Hits the screen has told whose shot is still on its way: [their sounds, did it wear the titan out].
var _landing: Array[Array] = []
var _outcome_seen: float = -1.0
var _ended: bool = false
var _text: String = ""
## Fight time until the music kicks in by itself (below 0 once the countdown is over).
var _kick_in: float = KICK_LATEST


static func attach(fight_screen: BattleScreen) -> FightSound:
	var sound := FightSound.new()
	sound.name = "FightSound"
	sound.screen = fight_screen
	fight_screen.add_child(sound)
	return sound


func _ready() -> void:
	audio = GameAudio.of(self)
	audio.stop_jingles()  # the last fight's, when this one starts soon after it
	var wait: bool = screen.get(&"kicks_music") == true
	audio.music(piece_for(screen.battle), wait)
	if not wait:
		_kick_in = -1.0
	# A hit sounds when the screen shows it, but whether it was guarded or wore its titan out is known
	# only as it is decided.
	screen.battle.said.connect(_on_decided)
	screen.line_shown.connect(_on_said)
	_text = screen.message.text


func _on_decided(text: String, who: String) -> void:
	if text.begins_with("-"):
		var battle: Battle = screen.battle
		var target: Fighter = battle.mine() if who == "me" else battle.foe()
		_hits.append([who == "me" and battle.guarding, not target.is_up()])


func _on_said(text: String, who: String) -> void:
	var battle: Battle = screen.battle
	if text.begins_with("-"):
		var target: Fighter = battle.mine() if who == "me" else battle.foe()
		# As decided (a line shown without Battle.said, as a test sends it: as things are now).
		var hit: Array = _hits.pop_front() if not _hits.is_empty() else [who == "me" and battle.guarding, not target.is_up()]
		var guarded: bool = hit[0]
		var worn_out: bool = hit[1]
		var sounds: Array[String] = ["guard" if guarded else "hit"]
		if text.ends_with("Super!"):
			sounds = ["super_hit", "super_sting"]
		elif text.ends_with("Weak..."):
			sounds = ["weak_hit"]
		_landing.append([sounds, worn_out])
	elif text.begins_with("+"):
		audio.sfx("heal")
	elif text == "Dodged!" or text == "COUNTER!":
		audio.sfx("dodge")


func _process(delta: float) -> void:
	var step: float = screen.step_of(delta)
	# The countdown stops once nothing waits any more (music_kick() was called).
	if _kick_in >= 0.0 and not audio.waiting:
		_kick_in = -1.0
	if _kick_in >= 0.0:
		_kick_in -= step
		if _kick_in < 0.0:
			music_kick()
	for entry: Array in _due.duplicate():
		entry[0] -= step
		if entry[0] <= 0.0:
			_due.erase(entry)
			audio.sfx(entry[1])
	# A line tells of its hit as the move leaves; it is heard once nothing flies any more: it has landed.
	if not _landing.is_empty() and not screen.fx.shot_flying():
		for hit: Array in _landing:
			for sound: String in hit[0]:
				audio.sfx(sound)
			if hit[1]:
				_due.append([FAINT_DELAY, "faint"])
		_landing.clear()
	var battle: Battle = screen.battle
	if battle.guarding and not _was_guarding:
		audio.sfx("guard")
	_was_guarding = battle.guarding
	_follow_ball()
	if screen.message.text != _text:
		_text = screen.message.text
		audio.sfx("text_blip")
	if not _ended and screen.end_card_shown():
		_ended = true
		_play_end(battle)


## The ball's sounds follow BattleScreen's throw clock (-1 when not throwing) and its outcome. They
## read the screen's own clocks (_throw, _outcome) rather than add hooks to the fight's code.
func _follow_ball() -> void:
	var t: float = screen._throw
	# The throw ended this frame: any mark not reached yet is played now, never skipped.
	if t < 0.0 and _throw_seen >= 0.0:
		t = INF
	if t >= 0.0:
		for mark: Array in THROW_SOUNDS:
			if _crossed(_throw_seen, mark[0], t):
				audio.sfx(mark[1], mark[2])
		for k: int in BallThrow.ROCKS:
			if _crossed(_throw_seen, ROCKS_FROM + k * BallThrow.ROCK_EVERY, t):
				audio.sfx("ball_rock", ROCK_PITCH[k])
	_throw_seen = screen._throw
	var o: float = screen._outcome
	if o < 0.0 and _outcome_seen >= 0.0:
		o = INF
	if o >= 0.0:
		if screen.ball_throw.caught:
			# A catch's click is the catch game's (CatchGame.show_result plays catch_lock with GOTCHA!).
			if _crossed(_outcome_seen, HOP_LANDS_AT, o):
				audio.sfx("ball_rock", 1.15)
		else:
			for k: int in RATTLES:
				if _crossed(_outcome_seen, BURSTS_AT * k / RATTLES, o):
					audio.sfx("ball_rock", 1.3 + 0.12 * k)
			if _crossed(_outcome_seen, BURSTS_AT, o):
				audio.sfx("break_free")
	_outcome_seen = screen._outcome


## True when a clock that stood at `before` last frame has now passed `mark`.
func _crossed(before: float, mark: float, now: float) -> bool:
	return before < mark and now >= mark


func _play_end(battle: Battle) -> void:
	if JINGLE_OF.has(battle.outcome):
		audio.jingle(JINGLE_OF[battle.outcome])
	# One tune for all that grew and one for all that evolved: one each lasted into the next fight.
	var tunes: Array[String] = []
	for line: String in battle.growth:
		var tune: String = "evolve" if line.contains(" evolved into ") else "level_up"
		if not tunes.has(tune):
			tunes.append(tune)
			audio.jingle(tune)


## The music for `battle`: the villain tune for a trainer fight against Hackeen, Hackerlord or Darklord
## (by the trainer's name, or a villain titan in the team), the gym tune for a gym leader or another
## trainer, else the fight tune. A wild titan is never a villain, even a wild Darklord.
static func piece_for(battle: Battle) -> String:
	if battle.is_trainer():
		var who: String = battle.trainer_name.to_lower().replace(" ", "")
		for villain: String in VILLAINS:
			if who.contains(villain):
				return "villain"
		for foe: Fighter in battle.foes:
			if VILLAINS.has(foe.id):
				return "villain"
	return "gym" if battle.gym else "fight"


## Starts the fight's music now, at full, from its first beat (at the VERSUS slam). Once only: later
## calls, and the KICK_LATEST safety net, do nothing (GameAudio.kick only starts a waiting piece).
static func music_kick() -> void:
	var game_audio: GameAudio = _game_audio()
	if game_audio != null:
		game_audio.kick()


## Plays titan `titan_id`'s battle cry. False, and silence, for an id with no cry (never an error).
static func cry(titan_id: String) -> bool:
	var game_audio: GameAudio = _game_audio()
	return game_audio != null and game_audio.cry(titan_id)


static func entrance() -> void:
	_sting("entrance")


static func versus() -> void:
	_sting("versus")


static func power_move() -> void:
	_sting("power_move")


static func heartbeat() -> void:
	_sting("heartbeat")


static func beat_good() -> void:
	_sting("beat_good")


static func beat_miss() -> void:
	_sting("beat_miss")


static func catch_lock() -> void:
	_sting("catch_lock")


static func break_free() -> void:
	_sting("break_free")


static func shout() -> void:
	_sting("shout")


static func villain_laugh() -> void:
	_sting("villain_laugh")


static func _sting(sound: String) -> void:
	var game_audio: GameAudio = _game_audio()
	if game_audio != null:
		game_audio.sfx(sound)


## The Audio autoload, found without a node (the static calls above), or null outside the game.
static func _game_audio() -> GameAudio:
	var tree: SceneTree = Engine.get_main_loop() as SceneTree
	if tree == null or tree.root == null:
		return null
	return tree.root.get_node_or_null("Audio") as GameAudio
