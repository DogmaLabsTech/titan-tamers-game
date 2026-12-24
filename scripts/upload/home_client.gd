class_name HomeClient
extends Node
## Talks to a home server:
## GET /health to see it is there, POST /drawings with one JSON object
## {photo: "data:image/jpeg;base64,...", form: {...}}. Every request has a hard timeout (4 s, and
## 30 s for a drawing, which can be a few hundred KB over a slow tablet link) and skips caches.
## It only ever talks to `base_url`: the home server over HTTPS (HOME_SETTING),
## or (tests only) a fake server on this computer. Every failure is quiet: the caller gets
## "offline" and the drawing waits.

## The project setting that holds the home server's address ("https://name:port"). It is empty in the repository: then
## nothing is sent and a drawing waits on the device. To use a server of your own, put the address in a file named
## override.cfg beside project.godot (Godot reads it by itself, and git ignores it):
##   [titan_tamers]
##   home_server="https://your-server:19443"
const HOME_SETTING: String = "titan_tamers/home_server"
const APP_ID: String = "titan-tamers-home"
const MIN_API: int = 2
const REQUEST_TIMEOUT: float = 4.0
const DRAWING_TIMEOUT: float = 30.0
## A frame counts for at most this much of a request's time (seconds).
const LONGEST_FRAME: float = 0.25
## The server's replies are a few hundred bytes; anything bigger is not it.
const REPLY_LIMIT: int = 64 * 1024
## Hosts plain HTTP may go to (this computer only: the tests' fake server).
const LOCAL_HOSTS: PackedStringArray = ["127.0.0.1", "localhost", "[::1]"]
## The refusal codes each status may carry; any other pairing is not a
## refusal we trust, so the drawing waits and is tried again.
const REFUSALS: Dictionary[int, PackedStringArray] = {
	413: ["too-big"],
	415: ["not-an-image", "not-json"],
	400: ["bad-request"],
}

var base_url: String = home_url()


## The home server's address from HOME_SETTING, "" when there is none.
static func home_url() -> String:
	return str(ProjectSettings.get_setting(HOME_SETTING, "")).strip_edges()


## True for an address we may send a player's drawings to: HTTPS, or plain HTTP to this computer only.
## The address is read whole: scheme, then a host name with an optional port and nothing else
## (no user@ part, no path), so "http://127.0.0.1:1@elsewhere" is refused.
static func is_allowed_url(url: String) -> bool:
	var m: RegExMatch = RegEx.create_from_string("^(https?)://([A-Za-z0-9.-]+|\\[::1\\])(:[0-9]{1,5})?\\z").search(url)
	if m == null:
		return false
	return m.get_string(1) == "https" or m.get_string(2).to_lower() in LOCAL_HOSTS


## The server's /health as {api, [daily_cap], [remaining_today]}, or {} when the real home server
## is not there (away, a timeout, another app answering). Tests give it less time.
func health(timeout: float = REQUEST_TIMEOUT) -> Dictionary:
	var reply: Dictionary = await _request("/health", HTTPClient.METHOD_GET, "", timeout)
	if reply.is_empty() or int(reply["status"]) != 200:
		return {}
	var body: Variant = DrawingRules.parse_json(str(reply["body"]))
	if not body is Dictionary or (body as Dictionary).get("app") != APP_ID:
		return {}
	var api: Variant = (body as Dictionary).get("api")
	if not (api is float or api is int) or float(api) < MIN_API:
		return {}
	var found: Dictionary = {"api": int(api)}
	if is_count((body as Dictionary).get("dailyCap")):
		found["daily_cap"] = int((body as Dictionary)["dailyCap"])
	if is_count((body as Dictionary).get("remainingToday")):
		found["remaining_today"] = int((body as Dictionary)["remainingToday"])
	return found


## Sends one drawing. The result's "kind" is "sent" (with "id" and maybe "remaining_today"),
## "daily-limit" (today's are used up), "refused" (the server will never take this one, with
## "error") or "offline" (anything else: try again later).
func send_drawing(jpeg: PackedByteArray, form: Dictionary) -> Dictionary:
	if not PhotoPrep.is_jpeg(jpeg):
		return {"kind": "refused", "error": "not-an-image"}
	var body: String = JSON.stringify({"photo": "data:image/jpeg;base64," + Marshalls.raw_to_base64(jpeg), "form": form})
	var reply: Dictionary = await _request("/drawings", HTTPClient.METHOD_POST, body, DRAWING_TIMEOUT)
	if reply.is_empty():
		return {"kind": "offline"}
	return read_drawing_reply(int(reply["status"]), str(reply["body"]))


## A /drawings reply as a result. Unknown shapes are "offline"
## (try again later), never a refusal.
static func read_drawing_reply(status: int, text: String) -> Dictionary:
	var parsed: Variant = DrawingRules.parse_json(text) if not text.is_empty() else null
	var rec: Dictionary = parsed if parsed is Dictionary else {}
	var id: Variant = rec.get("id")
	if status == 201 and rec.get("ok") == true and id is String and not (id as String).is_empty():
		var sent: Dictionary = {"kind": "sent", "id": id}
		if is_count(rec.get("remainingToday")):
			sent["remaining_today"] = int(rec["remainingToday"])
		return sent
	if status == 429 or rec.get("error") == "daily-limit":
		return {"kind": "daily-limit"}
	var error: Variant = rec.get("error")
	if REFUSALS.has(status) and error is String and REFUSALS[status].has(error):
		return {"kind": "refused", "error": error}
	return {"kind": "offline"}


## A whole number 0 or more (JSON reads every number as a decimal).
static func is_count(v: Variant) -> bool:
	if v is int:
		return v >= 0
	return v is float and v >= 0.0 and is_equal_approx(v, floorf(v)) and v < 1e9


## One request inside its timeout: {status, body}, or {} when it failed or timed out.
func _request(path: String, method: HTTPClient.Method, body: String, timeout: float) -> Dictionary:
	if not is_allowed_url(base_url) or not is_inside_tree():
		return {}
	var http := PatientRequest.new()
	http.patience = timeout
	http.use_threads = false
	# Never follow a redirect: the drawing would be sent again to wherever it points.
	http.max_redirects = 0
	http.body_size_limit = REPLY_LIMIT
	add_child(http)
	var headers: PackedStringArray = ["Cache-Control: no-store", "Accept: application/json"]
	if method == HTTPClient.METHOD_POST:
		headers.append("Content-Type: application/json")
	var err: Error = http.request(base_url + path, headers, method, body)
	if err != OK:
		http.queue_free()
		return {}
	var done: Array = await http.request_completed
	http.queue_free()
	if int(done[0]) != HTTPRequest.RESULT_SUCCESS:
		return {}
	return {"status": int(done[1]), "body": (done[3] as PackedByteArray).get_string_from_utf8()}


## A request that gives up after `patience` seconds of play. HTTPRequest's own timeout counts a frame however long it
## was: when the game stood still for a while (a big place loads, a tablet wakes up) the server would look away,
## though its answer is there and only waits to be read.
class PatientRequest extends HTTPRequest:
	var patience: float

	func _process(delta: float) -> void:
		patience -= minf(delta, LONGEST_FRAME)
		if patience <= 0.0:
			set_process(false)
			cancel_request()
			request_completed.emit(RESULT_TIMEOUT, 0, PackedStringArray(), PackedByteArray())
