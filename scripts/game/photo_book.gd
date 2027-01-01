class_name PhotoBook
extends RefCounted
## The prints beside the open save. Only their names and captions go in the save, newest first.

const FIELD: String = "photos"
const MOST: int = 24
const WIDTH: int = 640


static func folder(save: GameSave) -> String:
	return save.path.get_basename() + "-photos"


## A save may have been edited. Only our numbered JPEGs in this player's folder can be opened or thrown away.
static func list_of(save: GameSave) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var raw: Variant = save.get_field(FIELD)
	if not raw is Array:
		return out
	var seen: Array[String] = []
	for entry: Variant in raw:
		if not entry is Dictionary or not entry.get("file") is String:
			continue
		var file: String = entry["file"]
		if file != "%d.jpg" % file.to_int() or file.to_int() < 1 or seen.has(file):
			continue
		if FileAccess.file_exists(folder(save).path_join(file)):
			out.append(entry)
			seen.append(file)
		if out.size() == MOST:
			break
	return out


static func keep(save: GameSave, picture: Image, caption: Dictionary) -> Error:
	var list: Array[Dictionary] = list_of(save)
	if list.size() >= MOST or save.read_only or picture == null or picture.is_empty():
		return ERR_UNAVAILABLE
	var dir: String = folder(save)
	if DirAccess.make_dir_recursive_absolute(dir) != OK:
		return ERR_CANT_CREATE
	# A new name even when two copies of the game have the same book open.
	var dice := RandomNumberGenerator.new()
	var file: String = "%d.jpg" % (1 + dice.randi())
	while FileAccess.file_exists(dir.path_join(file)):
		file = "%d.jpg" % (1 + dice.randi())
	var path: String = dir.path_join(file)
	if picture.get_width() > WIDTH:
		picture.resize(WIDTH, roundi(float(WIDTH) * picture.get_height() / picture.get_width()), Image.INTERPOLATE_LANCZOS)
	var bytes: PackedByteArray = picture.save_jpg_to_buffer(0.9)
	if bytes.is_empty() or SafeWrite.write(path, bytes) != OK:
		return ERR_FILE_CANT_WRITE
	var print_data: Dictionary = caption.duplicate()
	print_data["file"] = file
	list.push_front(print_data)
	var result: Error = _write(save, list)
	if result != OK:
		DirAccess.remove_absolute(path)
	return result


static func throw_away(save: GameSave, file: String) -> Error:
	var list: Array[Dictionary] = list_of(save)
	for i: int in list.size():
		if list[i].file != file:
			continue
		var entry: Dictionary = list.pop_at(i)
		var result: Error = _write(save, list)
		if result != OK:
			return result
		var path: String = folder(save).path_join(file)
		result = DirAccess.remove_absolute(path)
		if result != OK and FileAccess.file_exists(path):
			# The file is still there. Put the print back in its old place.
			var kept: Array[Dictionary] = list.duplicate()
			kept.insert(i, entry)
			_write(save, kept)
			return result
		return OK
	return ERR_DOES_NOT_EXIST


## On a failed write keep the old list, also for the next time the walk saves.
static func _write(save: GameSave, list: Array[Dictionary]) -> Error:
	var was: Variant = save.get_field(FIELD, [])
	save.set_field(FIELD, list)
	var result: Error = save.save_game()
	if result != OK:
		save.set_field(FIELD, was)
	return result


## One name under a little print. All the names are there when it opens.
static func line(entry: Dictionary, all: bool = false) -> String:
	var place: String = str(entry.get("place", ""))
	var names: Variant = entry.get("names")
	if names is Array and not names.is_empty():
		var who: String = str(names[0])
		if all and names.size() > 1:
			who = ", ".join(names.slice(0, -1)) + " and " + str(names[-1])
		place = who + " at " + place
	match entry.get("weather"):
		Weather.RAIN:
			return place + ", in the rain"
		Weather.SNOW:
			return place + ", in the snow"
	return place
