class_name OpeningFilm
extends Control
## The opening as one film (assets/story/opening/opening.ogv, with its own sound): the falling star, the graduation, how
## to be a tamer, and the hero waking up in their bed. Its words are not in the picture: they are the "film" of
## data/story/opening.json (OpeningBook.film), drawn here in time with it, so the hero's own name is in them.
## Opening shows it in place of the dream and the waking when the file is in the game. How it was made:
## scripts/story/film/README.md.

## Seconds a line takes to come and to go.
const FADE: float = 0.3
## The lowest line's place and size, as shares of the screen's height.
const FOOT: float = 0.10
const LETTERS: float = 0.05

## Said once, when it is over by itself.
signal over

var player: VideoStreamPlayer
var words: Label
## [{from, to, text}], with the hero's name put in.
var lines: Array[Dictionary] = []


static func make(path: String, said: Array[Dictionary]) -> OpeningFilm:
	var film := OpeningFilm.new()
	film.name = "OpeningFilm"
	film.lines = said
	film.set_anchors_preset(Control.PRESET_FULL_RECT)
	film.mouse_filter = Control.MOUSE_FILTER_IGNORE
	film.player = VideoStreamPlayer.new()
	film.player.name = "Player"
	film.player.expand = true
	film.player.bus = GameAudio.MUSIC_BUS
	film.player.mouse_filter = Control.MOUSE_FILTER_IGNORE
	film.player.stream = load(path) as VideoStream
	film.player.finished.connect(film.over.emit)
	film.add_child(film.player)
	film.words = Label.new()
	film.words.name = "Words"
	film.words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	film.words.set_anchors_preset(Control.PRESET_FULL_RECT)
	film.words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	film.words.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	film.words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	film.words.add_theme_color_override("font_color", GameTheme.CREAM)
	film.words.add_theme_color_override("font_outline_color", Color(GameTheme.NIGHT, 0.85))
	film.words.add_theme_color_override("font_shadow_color", Color(GameTheme.NIGHT, 0.5))
	film.words.modulate.a = 0.0
	TextLook.plate(film.words, Color(TextLook.LOW, 0.62), Vector2(54.0, 12.0))
	film.add_child(film.words)
	return film


func _ready() -> void:
	resized.connect(_fit)
	_fit()


func play() -> void:
	player.play()
	_fit()


func stop() -> void:
	player.stop()


## Seconds into the film.
func now() -> float:
	return player.stream_position


## The picture fills the screen, cut at its sides or its top and foot, never squeezed.
func _fit() -> void:
	player.size = cover(size, player.get_video_texture())
	player.position = (size - player.size) / 2.0
	words.offset_bottom = -size.y * FOOT
	words.offset_left = size.x * 0.06
	words.offset_right = -size.x * 0.06
	words.add_theme_font_size_override("font_size", roundi(size.y * LETTERS))
	words.add_theme_constant_override("outline_size", roundi(size.y * LETTERS * 0.28))
	words.add_theme_constant_override("shadow_offset_y", roundi(size.y * 0.004))


## The size that covers `room` with `picture` (16:9 until it is there).
static func cover(room: Vector2, picture: Texture2D) -> Vector2:
	var shape: Vector2 = picture.get_size() if picture != null and picture.get_width() > 0 else Vector2(16.0, 9.0)
	return shape * maxf(room.x / shape.x, room.y / shape.y)


## The line to read at `at` seconds, and how much of it shows (0 to 1).
func line_at(at: float) -> Dictionary:
	for line: Dictionary in lines:
		var from: float = line["from"]
		var to: float = line["to"]
		if at >= from and at <= to:
			return {"text": line["text"], "share": clampf(minf(at - from, to - at) / FADE, 0.0, 1.0)}
	return {"text": "", "share": 0.0}


func _process(_delta: float) -> void:
	var line: Dictionary = line_at(now()) if player.is_playing() else {"text": "", "share": 0.0}
	words.text = line["text"]
	words.modulate.a = line["share"]
