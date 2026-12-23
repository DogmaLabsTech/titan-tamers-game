class_name DrawingSender
extends Node
## Takes the drawings waiting on this device to the home server:
## /health first, then the oldest waiting drawings, never more
## than the server says are left today. A "daily-limit" reply keeps that drawing and the rest
## waiting for tomorrow; the server being away (or going away mid-pass) keeps them waiting for
## the next pass. Only a photo that is gone for good, or a drawing the server refuses, goes stuck.
## One pass at a time; each outcome is saved before the next drawing goes, so a restart never
## sends the same drawing twice. It runs only when asked (the Upload screen asks on opening,
## after a new drawing and every RETRY_SECONDS while something waits).
## The game keeps one (shared()) under the scene root, not under the Upload screen: leaving the
## screen mid-send must not drop a request the home server may already have kept, or the
## drawing would stay "waiting" and be sent again.

signal pass_finished(summary: Dictionary)

## While a drawing waits, the Upload screen tries again this often.
const RETRY_SECONDS: float = 20.0
const SHARED_NAME: String = "UploadSender"
## A photo that cannot be read counts as lost only after this many passes in a row AND this long
## since the first failed read, so quick passes (Send! pressed, the screen reopened) cannot make
## it stuck in a few seconds.
const READ_TRIES: int = 3
const READ_GIVE_UP_MS: int = 10 * 60 * 1000

var queue: DrawingQueue
var client: HomeClient
## The clock, in unix ms (tests swap it).
var now_ms: Callable = func() -> int: return int(Time.get_unix_time_from_system() * 1000.0)
## What the latest pass learned: {reachable, [remaining_today]} ({} before any).
var last_known: Dictionary = {}
var _running: bool = false
var _again: bool = false
## Drawing id -> {tries: passes in a row its photo could not be read, since: unix ms of the first}.
var _read_failures: Dictionary[String, Dictionary] = {}


func _init(drawing_queue: DrawingQueue = null, home: HomeClient = null) -> void:
	queue = drawing_queue
	client = home if home != null else HomeClient.new()


func _ready() -> void:
	if client.get_parent() == null:
		add_child(client)


## The game's one sender for drawings kept in `dir` and sent to `url`, made (with its list read
## from disk) the first time. It joins the scene root at the end of this frame, so ask it to send
## from a deferred call. A sender for another folder or address (tests only) is replaced.
static func shared(tree: SceneTree, dir: String, url: String) -> DrawingSender:
	var found: DrawingSender = tree.root.get_node_or_null(SHARED_NAME) as DrawingSender
	if found != null and found.queue.dir == DrawingQueue.new(dir).dir and found.client.base_url == url:
		return found
	if found != null:
		found.name = SHARED_NAME + "Old"
		found.queue_free()
	var q := DrawingQueue.new(dir)
	if q.load_list() == ERR_FILE_CORRUPT:
		push_warning("DrawingSender: the drawings list was damaged; using its backup")
	var made := DrawingSender.new(q)
	made.name = SHARED_NAME
	made.client.base_url = url
	tree.root.add_child.call_deferred(made)
	return made


func is_running() -> bool:
	return _running


## Runs a pass now, or right after the one in flight. The summary: {reachable, sent,
## daily_limit_hit, [remaining_today]}; pass_finished sends it too.
func send_now() -> Dictionary:
	if _running:
		_again = true
		var later: Array = [await pass_finished]
		return later[0]
	_running = true
	_again = false # a repeat asked for before a pass that never ran is already covered by this one
	var summary: Dictionary = await _pass()
	while _again and is_inside_tree():
		_again = false
		var more: Dictionary = await _pass()
		more["sent"] = int(more["sent"]) + int(summary["sent"])
		more["daily_limit_hit"] = bool(more["daily_limit_hit"]) or bool(summary["daily_limit_hit"])
		summary = more
	_again = false
	_running = false
	last_known = {"reachable": summary["reachable"]}
	if summary.has("remaining_today"):
		last_known["remaining_today"] = summary["remaining_today"]
	pass_finished.emit(summary)
	return summary


func _pass() -> Dictionary:
	var summary: Dictionary = {"reachable": false, "sent": 0, "daily_limit_hit": false}
	if queue == null:
		return summary
	var health: Dictionary = await client.health()
	if health.is_empty():
		return summary
	summary["reachable"] = true
	var remaining: int = int(health.get("remaining_today", -1))
	if remaining >= 0:
		summary["remaining_today"] = remaining
	for queued: Dictionary in queue.pick_to_send(remaining):
		var id: String = queued["id"]
		if queue.find(id).get("status") != DrawingQueue.WAITING:
			continue
		var photo: Dictionary = queue.read_photo(id)
		if photo.has("missing"):
			if not _recorded(queue.record_outcome(id, DrawingQueue.PHOTO_MISSING)):
				break
			continue
		if not photo.has("photo"):
			# Could not read it now. It waits, and the drawings behind it still go; after a few
			# passes in a row over some minutes it counts as lost.
			var now: int = int(now_ms.call())
			var failed: Dictionary = _read_failures.get(id, {"tries": 0, "since": now})
			failed["tries"] = int(failed["tries"]) + 1
			_read_failures[id] = failed
			if int(failed["tries"]) >= READ_TRIES and now - int(failed["since"]) >= READ_GIVE_UP_MS:
				_read_failures.erase(id)
				if not _recorded(queue.record_outcome(id, DrawingQueue.PHOTO_MISSING)):
					break
			continue
		_read_failures.erase(id)
		var form: Dictionary = DrawingRules.form_payload(id, int(queued["created_at"]), queued["form"])
		var result: Dictionary = await client.send_drawing(photo["photo"], form)
		match str(result["kind"]):
			"sent":
				summary["sent"] = int(summary["sent"]) + 1
				if not _recorded(queue.record_outcome(id, DrawingQueue.SENT, str(result["id"]), int(now_ms.call()))):
					break
				if result.has("remaining_today"):
					remaining = int(result["remaining_today"])
				elif remaining > 0:
					remaining -= 1
				if remaining >= 0:
					summary["remaining_today"] = remaining
			"daily-limit":
				summary["daily_limit_hit"] = true
				summary["remaining_today"] = 0
				break
			"refused":
				if not _recorded(queue.record_outcome(id, DrawingQueue.REFUSED)):
					break
			_:
				break # away mid-pass: everything left waits
	return summary


## True when an outcome was saved. When the list cannot be written, the pass stops: sending more
## while nothing is saved could send them again after a restart.
func _recorded(err: Error) -> bool:
	if err != OK:
		push_warning("DrawingSender: could not save a drawing's outcome (%s); stopping this pass" % error_string(err))
	return err == OK
