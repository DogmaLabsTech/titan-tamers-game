class_name DrawingQueue
extends RefCounted
## The drawings kept on this device: each one's photo (`photos/<id>.jpg`) and a small record in
## `drawings.json`, both under `user://upload/`. A record's status:
##  - waiting: on the device, not sent yet (just made, the home server was away, or today's are used up)
##  - sent:    the home server has it (`server_id` is its name there)
##  - stuck:   it can never go: its photo is gone, or the server said no to it.
## add() keeps the photo first and only then the record, so a record never lacks its picture.
## The list file is written to a temp file and renamed into place, with the old one kept as
## `drawings.json.bak`; a damaged list loads from the .bak, and a bad record is dropped, never the list.

const DEFAULT_DIR: String = "user://upload/"
const LIST_FILE: String = "drawings.json"
const VERSION: int = 1
const WAITING: String = "waiting"
const SENT: String = "sent"
const STUCK: String = "stuck"
const PHOTO_MISSING: String = "photo-missing"
const REFUSED: String = "refused"
const SERVER_ID_MAX: int = 200
## Fields that belong to one status only (kept only on records with that status).
const STATUS_FIELDS: PackedStringArray = ["stuck_reason", "server_id", "sent_at"]

var dir: String = DEFAULT_DIR
## Every record, oldest first. Each: {id, created_at (unix ms), status, form, [stuck_reason],
## [sent_at], [server_id]}. Change them only through add() and record_outcome().
var drawings: Array[Dictionary] = []
var _md5_at_read: String = ""
## Set when a damaged list could not be moved aside: the next save writes over it (it cannot be
## read anyway) and keeps the good .bak as it is.
var _replace_damaged: bool = false
## Top-level keys of the list file this version does not know (a newer game's): written back as read.
var _extra: Dictionary = {}
static var _id_pattern: RegEx = RegEx.create_from_string("^[A-Za-z0-9-]{1,%d}\\z" % DrawingRules.ID_MAX)


func _init(folder: String = DEFAULT_DIR) -> void:
	dir = folder if folder.ends_with("/") else folder + "/"


func list_path() -> String:
	return dir + LIST_FILE


func photo_path(id: String) -> String:
	return dir + "photos/" + id + ".jpg"


## Reads the list (from the .bak when the main file is damaged). A missing list is an empty one.
func load_list() -> Error:
	drawings.clear()
	_extra = {}
	_md5_at_read = ""
	_replace_damaged = false
	var path: String = list_path()
	if not FileAccess.file_exists(path):
		if FileAccess.file_exists(path + ".bak"):
			push_warning("DrawingQueue: %s is missing; loading its backup" % path)
			_take(_read(path + ".bak"))
		return OK
	var data: Variant = _read(path)
	if data == null:
		# Set the damaged file aside (kept, not deleted) so the next save can write a good one.
		var aside: String = "%s.damaged-%d" % [path, int(Time.get_unix_time_from_system())]
		push_warning("DrawingQueue: %s is damaged; kept as %s, loading its backup" % [path, aside.get_file()])
		var moved: Error = DirAccess.rename_absolute(path, aside)
		if moved != OK:
			push_warning("DrawingQueue: could not set the damaged list aside (%s); the next save replaces it" % error_string(moved))
			_replace_damaged = true
		_take(_read(path + ".bak"))
		return ERR_FILE_CORRUPT
	_take(data)
	_md5_at_read = FileAccess.get_md5(path)
	return OK


func _read(path: String) -> Variant:
	var text: String = FileAccess.get_file_as_string(path)
	if text.is_empty():
		return null
	var data: Variant = DrawingRules.parse_json(text)
	return data if data is Dictionary else null


func _take(data: Variant) -> void:
	if not data is Dictionary or not (data as Dictionary).get("drawings") is Array:
		return
	for key: Variant in (data as Dictionary):
		if key != "version" and key != "drawings" and not _extra.has(key):
			_extra[key] = (data as Dictionary)[key]
	var seen: Dictionary[String, bool] = {}
	for item: Variant in (data as Dictionary)["drawings"]:
		var rec: Dictionary = _repair(item)
		if rec.is_empty() or seen.has(str(rec["id"])):
			continue
		seen[str(rec["id"])] = true
		drawings.append(rec)


## A stored record checked field by field (JSON reads every number as a decimal), or {} when bad.
## Fields this version does not know are kept as they are (a newer game may have written them).
func _repair(item: Variant) -> Dictionary:
	if not item is Dictionary:
		return {}
	var r: Dictionary = item
	var id: Variant = r.get("id")
	var status: Variant = r.get("status")
	if not is_id(id) or not r.get("created_at") is float or not DrawingRules.is_form(r.get("form")):
		return {}
	if status != WAITING and status != SENT and status != STUCK:
		return {}
	var rec: Dictionary = r.duplicate(true)
	for key: String in STATUS_FIELDS:
		rec.erase(key)
	rec.merge({"id": id, "created_at": int(r["created_at"]), "status": status, "form": r["form"]}, true)
	if status == STUCK:
		rec["stuck_reason"] = PHOTO_MISSING if r.get("stuck_reason") == PHOTO_MISSING else REFUSED
	if status == SENT:
		# The server's name for it is only a label (never a file name): any short text.
		var server_id: Variant = r.get("server_id")
		if not server_id is String or (server_id as String).is_empty() or (server_id as String).length() > SERVER_ID_MAX:
			return {}
		rec["server_id"] = r["server_id"]
		rec["sent_at"] = int(r["sent_at"]) if r.get("sent_at") is float else 0
	return rec


## A drawing id we made (letters, digits and dashes only, since it names a file).
static func is_id(v: Variant) -> bool:
	return v is String and _id_pattern.search(v) != null


## Keeps a new waiting drawing: the photo first, then the record. Returns its id, or "" when the
## photo or the list could not be written (nothing is left half kept).
func add(form: Dictionary, jpeg: PackedByteArray, now_ms: int, id: String = DrawingRules.new_id()) -> String:
	if not is_id(id) or form.is_empty() or jpeg.is_empty():
		return ""
	var photo: String = photo_path(id)
	if DirAccess.make_dir_recursive_absolute(photo.get_base_dir()) != OK:
		push_warning("DrawingQueue: cannot make the photos folder")
		return ""
	if _write_file(photo, jpeg) != OK:
		return ""
	drawings.append({"id": id, "created_at": now_ms, "status": WAITING, "form": form.duplicate(true)})
	if save_list() != OK:
		_remove(id) # by id: a merge during the save may have added other drawings after it
		DirAccess.remove_absolute(photo)
		return ""
	return id


func _remove(id: String) -> void:
	for i: int in drawings.size():
		if drawings[i]["id"] == id:
			drawings.remove_at(i)
			return


## The drawing with this id, or {}.
func find(id: String) -> Dictionary:
	for d: Dictionary in drawings:
		if d["id"] == id:
			return d
	return {}


## The waiting drawings to send now, oldest first, never more than `remaining_today` (-1: no known
## cap, send them all and let the server say no to the extra).
func pick_to_send(remaining_today: int) -> Array[Dictionary]:
	var waiting: Array[Dictionary] = []
	for d: Dictionary in drawings:
		if d["status"] == WAITING:
			waiting.append(d)
	waiting.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return int(a["created_at"]) < int(b["created_at"]))
	if remaining_today < 0:
		return waiting
	return waiting.slice(0, remaining_today)


func waiting_count() -> int:
	var n: int = 0
	for d: Dictionary in drawings:
		if d["status"] == WAITING:
			n += 1
	return n


## What happened when a waiting drawing was sent: "sent" (with the server's id), "refused" or
## "photo-missing". Saves the list straight away, so a restart never sends it twice.
func record_outcome(id: String, outcome: String, server_id: String = "", now_ms: int = 0) -> Error:
	var d: Dictionary = find(id)
	if d.is_empty() or d["status"] != WAITING:
		return ERR_DOES_NOT_EXIST
	if outcome == SENT:
		d["status"] = SENT
		d["server_id"] = server_id
		d["sent_at"] = now_ms
	else:
		d["status"] = STUCK
		d["stuck_reason"] = PHOTO_MISSING if outcome == PHOTO_MISSING else REFUSED
	return save_list()


## A drawing's photo: {"photo": bytes} when read, {"missing": true} when the file is gone for good,
## {} when it could not be read right now (try again later).
func read_photo(id: String) -> Dictionary:
	var path: String = photo_path(id)
	if not FileAccess.file_exists(path):
		return {"missing": true}
	var bytes: PackedByteArray = FileAccess.get_file_as_bytes(path)
	if bytes.is_empty():
		push_warning("DrawingQueue: could not read the photo of drawing %s (%s)" % [id, error_string(FileAccess.get_open_error())])
		return {}
	return {"photo": bytes}


## Writes the list: when the file changed since it was read (someone else wrote it), merges that
## writer's drawings in first; keeps the file on disk as .bak, writes a temp file and renames it
## into place.
func save_list() -> Error:
	var path: String = list_path()
	if DirAccess.make_dir_recursive_absolute(dir) != OK:
		push_warning("DrawingQueue: cannot make %s" % dir)
		return ERR_CANT_CREATE
	if FileAccess.file_exists(path) and not _replace_damaged:
		if FileAccess.get_md5(path) != _md5_at_read:
			if not _merge_from_disk():
				push_warning("DrawingQueue: %s changed since it was read and cannot be read now; not overwriting it" % path)
				return ERR_FILE_ALREADY_IN_USE
			push_warning("DrawingQueue: %s changed since it was read; kept its drawings too" % path)
		var backup: Error = DirAccess.copy_absolute(path, path + ".bak")
		if backup != OK:
			push_warning("DrawingQueue: could not back up %s (%s)" % [path, error_string(backup)])
			return backup
	var whole: Dictionary = _extra.duplicate(true)
	whole.merge({"version": VERSION, "drawings": drawings}, true)
	var text: String = JSON.stringify(whole, "\t")
	var err: Error = _write_file(path, text.to_utf8_buffer())
	if err == OK:
		_md5_at_read = FileAccess.get_md5(path)
		_replace_damaged = false
	return err


## Someone else wrote the list: keep every drawing it has that this list lacks. For a drawing both
## have, the more final record wins (sent or stuck beats waiting: a drawing never goes back to
## waiting); when both are equally final, this list's record stays. The winner also gets any
## field only the other record has. False when the file cannot be read.
func _merge_from_disk() -> bool:
	var data: Variant = _read(list_path())
	if data == null:
		return false
	var mine: Array[Dictionary] = drawings.duplicate()
	drawings.clear()
	_take(data)
	var theirs: Array[Dictionary] = drawings.duplicate()
	drawings = mine
	for rec: Dictionary in theirs:
		var id: String = str(rec["id"])
		var have: Dictionary = find(id)
		if have.is_empty():
			drawings.append(rec)
			continue
		var take_theirs: bool = have["status"] == WAITING and rec["status"] != WAITING
		var winner: Dictionary = rec if take_theirs else have
		var loser: Dictionary = have if take_theirs else rec
		for key: Variant in loser:
			if not winner.has(key) and not key in STATUS_FIELDS:
				winner[key] = loser[key]
		if take_theirs:
			drawings[drawings.find(have)] = rec
	drawings.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return int(a["created_at"]) < int(b["created_at"]))
	return true


## Writes `bytes` to a temp file beside `path`, then renames it into place.
static func _write_file(path: String, bytes: PackedByteArray) -> Error:
	var tmp: String = path + ".tmp"
	var f: FileAccess = FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		push_warning("DrawingQueue: cannot write %s (%s)" % [tmp, error_string(FileAccess.get_open_error())])
		return ERR_CANT_CREATE
	var stored: bool = f.store_buffer(bytes)
	f.close()
	if not stored:
		push_warning("DrawingQueue: writing %s failed (disk full?)" % tmp)
		DirAccess.remove_absolute(tmp)
		return ERR_FILE_CANT_WRITE
	var err: Error = DirAccess.rename_absolute(tmp, path)
	if err != OK:
		push_warning("DrawingQueue: could not put %s in place (%s)" % [path, error_string(err)])
		DirAccess.remove_absolute(tmp)
	return err
