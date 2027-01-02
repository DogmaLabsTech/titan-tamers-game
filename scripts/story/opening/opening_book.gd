class_name OpeningBook
extends RefCounted
## The opening's words, read from data/story/opening.json (data/story/README.md, "The opening"): the professor (the
## one place the name is written), the class, the dream's beats in order and what is called when the hero wakes up.
## No scene here: Opening plays it, and tests ask it with validate().

const PATH: String = "res://data/story/opening.json"
## Where a beat's film is looked for: a clip whose file is not there is played by the game itself (DreamStage).
const CLIPS: String = "res://assets/story/opening/%s.ogv"
## The whole opening as a film (OpeningFilm). Without it the dream and the waking play in the game's own pictures.
const FILM: String = "opening"
## Stands for the professor's name in the film's words, so that it is written once.
const PROFESSOR: String = "{professor}"

## {name, model, tint}: who tells the dream.
var professor: Dictionary = {}
## [{tint}]: the young tamers.
var class_list: Array = []
## [{shot, say, clip}]: a picture (DreamStage.SHOTS) and what is said over it.
var dream: Array = []
## {who (a person of the story), say}.
var wake: Dictionary = {}
## [{from, to, text}]: the film's words and when they show (seconds).
var film: Array = []
var problems: Array[String] = []


static func open(path: String = PATH) -> OpeningBook:
	var book := OpeningBook.new()
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not data is Dictionary:
		book.problems.append("%s: not an opening" % path)
		return book
	book.professor = data.get("professor", {})
	book.class_list = data.get("class", [])
	book.dream = data.get("dream", [])
	book.wake = data.get("wake", {})
	book.film = data.get("film", [])
	return book


## The lines of a beat as the talking box wants them, [{who, text, voice}], said by `speaker` unless a line names
## somebody else ("" for nobody), with the hero's name put in.
static func lines(said: Array, speaker: String, hero: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for line: Variant in said:
		var who: String = str(line.get("who", speaker)) if line is Dictionary else speaker
		var text: String = str(line.get("text", "")) if line is Dictionary else str(line)
		out.append({"who": who, "text": text.replace(HeroName.HERO, hero), "voice": StoryVoice.key_of(who, text)})
	return out


## The film of a beat, "" when it has none or its file is not in the game.
static func clip_of(beat: Dictionary) -> String:
	var clip: String = str(beat.get("clip", ""))
	var path: String = clip if clip.begins_with("res://") else CLIPS % clip
	return path if not clip.is_empty() and ResourceLoader.exists(path) else ""


## The film's words with the hero's and the professor's names put in.
func film_lines(hero: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for line: Dictionary in film:
		var text: String = str(line.get("text", "")).replace(PROFESSOR, str(professor.get("name", ""))).replace(HeroName.HERO, hero)
		out.append({"from": float(line.get("from", 0.0)), "to": float(line.get("to", 0.0)), "text": text})
	return out


## Every mistake in the file: a shot the stage does not have, nothing to say, a line too long to read, words
## of the film that run into each other or go by too fast.
func validate(story: StoryBook) -> Array[String]:
	var out: Array[String] = problems.duplicate()
	if str(professor.get("name", "")).is_empty():
		out.append("the professor has no name")
	if dream.is_empty():
		out.append("the dream is empty")
	var said: Array = (wake.get("say", []) as Array).duplicate()
	if said.is_empty() or story.who(str(wake.get("who", ""))).is_empty():
		out.append("nobody the story knows wakes the hero")
	for beat: Dictionary in dream:
		if not DreamStage.SHOTS.has(str(beat.get("shot", ""))):
			out.append("the dream has a shot the stage does not know: %s" % beat.get("shot", ""))
		if (beat.get("say", []) as Array).is_empty():
			out.append("nothing is said over the shot '%s'" % beat.get("shot", ""))
		said.append_array(beat.get("say", []))
	for line: Dictionary in lines(said, "", "M".repeat(HeroName.LONGEST)):
		if str(line["text"]).is_empty() or str(line["text"]).length() > StoryBook.MAX_LINE:
			out.append("a line is empty or longer than %d letters: %s" % [StoryBook.MAX_LINE, line["text"]])
	var last: float = 0.0
	for line: Dictionary in film_lines("M"):
		if str(line["text"]).is_empty() or line["from"] < last or line["to"] - line["from"] < 1.2:
			out.append("the film's line at %.1f s is empty, too short or starts before the last one ends" % line["from"])
		last = line["to"]
	return out
