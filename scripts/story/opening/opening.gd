class_name Opening
extends CanvasLayer
## A new player's first minute in Story Mode, right after the hero's name is typed (StoryLife): the dream (yesterday's
## graduation, where the professor goes over the island's story and how to be a tamer: DreamStage), then the hero
## wakes up in their own bed (WakeScene) and the player has them, in the home, with Grandpa Rowan at the table.
## The words are in data/story/opening.json (OpeningBook). A beat of the dream may have a film
## (OpeningBook.clip_of): it plays in place of the game's own picture for that beat; without its file the game's
## own picture shows.
## With the film of it all in the game (OpeningBook.FILM), OpeningFilm plays that instead of both, straight through;
## holding "Skip" then leaves it for the game.
## Every line waits for the player, as in every talk (tap, click, accept, or a short press of cancel). Holding
## "Skip" (HoldToSkip) leaves the dream for the waking, and the waking for the game.
## It plays once for a save: play() ends with FLAG still to set (StoryLife sets and writes it), so a game closed in
## the middle starts it over. wanted() leaves out every save that has a story already.
## The screen is covered from the first frame it is there (under the name screen), and nothing but it takes a key.

signal moved_on(part: String)

const FLAG: String = "woke_up"
## GameAudio.LOOPS: the dream's tune; the home's own comes back as the hero wakes.
const TUNE: String = "title"
const VEIL: String = "res://assets/story/opening/opening_veil.gdshader"
const LAYER: int = 44
## Seconds: the dream fades up out of the dark, melts into white, and the eyes' blink that ends in the player's hands.
const FADE: float = 0.9
const MELT: float = 1.1
const BLINK: float = 0.16

## Set by tests that want it; otherwise a script run has no opening.
static var in_scripts: bool = false
## False (tests, films of the game's own pictures) leaves the film out though it is there.
static var with_film: bool = true

var story: StoryLife
var book: OpeningBook
var stage: DreamStage
var film: VideoStreamPlayer
var wake: WakeScene
## The whole opening as a film, null when it plays in the game's own pictures.
var whole: OpeningFilm
var box: TalkBox
var hold: HoldToSkip
## "" before it starts, then "dream", "asleep" and "waking", or "film"; then "over" (tests and pictures read it).
var part: String = ""
## The beat of the dream now, and seconds into the waking (below 0 until the last word is read).
var beat: int = -1
var waking: float = -1.0
var _veil: ShaderMaterial
var _clock: float = 0.0
var _skip: bool = false


## Is this save's player new? No story yet, no badge, no team of their own, and never walked anywhere.
static func wanted(party: Party) -> bool:
	return (in_scripts or Engine.get_main_loop().get_script() == null) and is_new(party)


static func is_new(party: Party) -> bool:
	return party.flags.is_empty() and party.badges.is_empty() and party.fighters.size() < 2 and party.place.is_empty()


static func attach(to: StoryLife) -> Opening:
	var opening := Opening.new()
	opening.name = "Opening"
	opening.story = to
	opening._build()
	to.add_child(opening)
	return opening


func _build() -> void:
	layer = LAYER
	book = OpeningBook.open()
	film = VideoStreamPlayer.new()
	film.name = "Film"
	film.expand = true
	film.visible = false
	film.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(film)
	var cover := ColorRect.new()
	cover.name = "Veil"
	cover.set_anchors_preset(Control.PRESET_FULL_RECT)
	_veil = ShaderMaterial.new()
	_veil.shader = load(VEIL) as Shader
	cover.material = _veil
	add_child(cover)
	_set_veil(0.0, 0.0, 1.0)
	box = TalkBox.new()
	box.layer = LAYER + 2
	add_child(box)
	hold = HoldToSkip.new()
	hold.visible = false
	add_child(hold)
	hold.skipped.connect(skip)
	hold.tapped.connect(func() -> void: box.advance())
	var path: String = OpeningBook.clip_of({"clip": OpeningBook.FILM}) if with_film else ""
	if not path.is_empty():
		whole = OpeningFilm.make(path, [])
		add_child(whole)
		move_child(whole, 0)


func _ready() -> void:
	if whole != null:
		return
	# While the player types a name there is time to build the square.
	stage = DreamStage.make(book, GameTitans.of(self))
	stage.visible = false
	add_child(stage)
	move_child(stage, 0)


func _set_veil(haze: float, white: float, lids: float) -> void:
	_veil.set_shader_parameter(&"haze", haze)
	_veil.set_shader_parameter(&"white", white)
	_veil.set_shader_parameter(&"lids", lids)


func veil(what: StringName) -> float:
	return float(_veil.get_shader_parameter(what))


## Leaves this part (the dream, the waking) at once.
func skip() -> void:
	_skip = true
	if box.is_open():
		box.queue.clear()
		box.advance.call_deferred()


## Plays it from start to end. Awaitable; the player's tamer then stands in the home, still held.
func play() -> void:
	hold.visible = true
	_show_hud(false)
	_world().visible = false
	if whole != null:
		await _whole_film()
	else:
		await _dream()
		_world().visible = true
		stage.queue_free()
		stage = null
		_skip = false
		await _wake_up()
	_go_to("over")
	hold.visible = false
	_show_hud(true)


func _go_to(what: String) -> void:
	part = what
	moved_on.emit(what)


## Story Mode's own words and buttons at the top (the goal line, Pause) go while this has the screen.
func _show_hud(on: bool) -> void:
	for path: NodePath in [^"Title", ^"PauseMenu"]:
		var item: Node = story.screen.get_node_or_null(path)
		if item != null:
			item.set(&"visible", on)


func _world() -> Node3D:
	return story.screen.get_node("World") as Node3D


# ---- the film ----

## The film from its first picture to its last, or until skipped; then the hero's own eyes open in the home.
func _whole_film() -> void:
	story.quiet = true
	whole.lines = book.film_lines(HeroName.of(story.life.party.save))
	var ended: Array[bool] = [false]
	whole.over.connect(func() -> void: ended[0] = true)
	whole.play()
	_go_to("film")
	hold.rests = true
	_set_veil(0.0, 0.0, 0.0)
	while not ended[0] and not _skip:
		await _frame()
	await _over(BLINK, func(share: float) -> void: _set_veil(0.0, 0.0, share), true)
	whole.stop()
	whole.queue_free()
	whole = null
	_world().visible = true
	story.quiet = false
	_stand_up()
	await _frame()
	await _over(BLINK * 2.0, func(share: float) -> void: _set_veil(0.0, 0.0, 1.0 - share), true)


## The tamer on their feet in the home, still held by the story, before the game's own camera.
func _stand_up() -> void:
	if story.doors.building != "home" or story.doors.trip != BuildingDoors.Trip.INSIDE:
		_go_home()
	story.tamer.look().visible = true
	story.screen.camera().snap()
	story.screen.camera().current = true


func _go_home() -> void:
	story.doors.start_inside("home", BuildingList.room_origin("home") + WakeScene.START, deg_to_rad(WakeScene.START_YAW))
	# start_inside gives the player the tamer back; the story still holds it.
	story.tamer.held = true


# ---- the dream ----

func _dream() -> void:
	story.music_now = TUNE
	stage.visible = true
	_go_to("dream")
	for i: int in book.dream.size():
		beat = i
		var data: Dictionary = book.dream[i]
		stage.show_shot(str(data["shot"]))
		_play_film(OpeningBook.clip_of(data))
		if i == 0:
			await _over(FADE, func(share: float) -> void: _set_veil(1.0, 0.0, 1.0 - share))
		if not _skip:
			await _say(OpeningBook.lines(data.get("say", []), str(book.professor["name"]), HeroName.of(story.life.party.save)))
		if _skip:
			break
	await _over(MELT if not _skip else MELT * 0.4, func(share: float) -> void: _set_veil(1.0, share, 0.0), true)
	_play_film("")


## The film `path` over the dream's picture, or none.
func _play_film(path: String) -> void:
	film.stop()
	film.stream = load(path) as VideoStream if not path.is_empty() else null
	film.visible = film.stream != null
	if film.visible:
		film.play()
		_fit_film()


## The film fills the screen, cut at its sides or its top and foot, never squeezed (the iPad's 4:3, the ROG's 16:9).
func _fit_film() -> void:
	var room: Vector2 = film.get_viewport_rect().size
	film.size = OpeningFilm.cover(room, film.get_video_texture())
	film.position = (room - film.size) / 2.0


func _say(lines: Array[Dictionary]) -> void:
	if lines.is_empty():
		return
	box.say(lines)
	await box.finished


# ---- the waking ----

func _wake_up() -> void:
	var room: Vector3 = BuildingList.room_origin("home")
	_go_home()
	story.tamer.look().visible = false
	wake = WakeScene.make(story.tamer, room, _world().get_node("Rooms/Home").find_children("*", "OmniLight3D", true, false))
	_world().add_child(wake)
	wake.early_light(_world().get_world_3d().environment)
	wake.camera.current = true
	story.music_now = ""
	waking = -1.0
	_go_to("asleep")
	wake.pose_at(waking, _clock)
	await _over(FADE * 1.4, func(share: float) -> void: _set_veil(1.0 - share, 1.0 - share, 0.0))
	await _wait(1.6)
	if not _skip:
		await _say(OpeningBook.lines(book.wake.get("say", []), story.book.name_of(str(book.wake.get("who", ""))), HeroName.of(story.life.party.save)))
	_go_to("waking")
	waking = 0.0
	await _wait(WakeScene.DONE)
	# One more blink, and the player has them.
	await _over(BLINK, func(share: float) -> void: _set_veil(0.0, 0.0, share), true)
	wake.queue_free()
	wake = null
	_stand_up()
	await _frame()
	await _over(BLINK * 2.0, func(share: float) -> void: _set_veil(0.0, 0.0, 1.0 - share), true)


func _process(delta: float) -> void:
	_clock += delta
	_veil.set_shader_parameter(&"clock", _clock)
	if stage != null and part == "dream":
		var line: Dictionary = box.queue[0] if box.is_open() and not box.queue.is_empty() else {}
		stage.talk(box.typing() and str(line.get("who", "")) == str(book.professor.get("name", "")))
	if film.visible:
		_fit_film()
	if wake != null:
		if waking >= 0.0:
			waking += delta
		wake.pose_at(waking, _clock)


## The next frame. The game's own, not this node's: Story Mode may be left in the middle, and a node out of the tree
## has no tree to ask in the moment before it is freed (this then ends with it).
func _frame() -> void:
	await (Engine.get_main_loop() as SceneTree).process_frame


## Runs `each`(0 to 1) over `seconds`, at once when skipped (unless `whole`).
func _over(seconds: float, each: Callable, whole: bool = false) -> void:
	var t: float = 0.0
	while t < seconds and (whole or not _skip):
		each.call(t / seconds)
		await _frame()
		t += get_process_delta_time()
	each.call(1.0)


## Waits `seconds`, or until skipped.
func _wait(seconds: float) -> void:
	var t: float = 0.0
	while t < seconds and not _skip:
		await _frame()
		t += get_process_delta_time()


## Nothing under it hears a key while it plays (the talking box and Skip, its children, take theirs first).
func _input(event: InputEvent) -> void:
	if not part.is_empty() and part != "over" and (event is InputEventKey or event is InputEventJoypadButton):
		get_viewport().set_input_as_handled()
