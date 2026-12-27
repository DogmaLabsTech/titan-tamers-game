extends GameTest
## The lobby's network side, three sessions in one process on this computer only (127.0.0.1):
## host, two joiners, the player list, the test message, leaving, joining again; a wrong code, an
## unknown code, an old and a new version, a full lobby, a host that leaves; nothing listens until
## Host and after Leave; what a bad copy of the game sends is checked.

var port: int


func run() -> void:
	port = MpTestKit.free_port()
	check_codes()
	check_cleaning()
	await host_join_say_leave()
	await wrong_codes()
	await version_mismatch()
	await full_lobby()
	await host_leaves()
	await bad_joiners()
	await bad_host()
	await host_again_at_once()
	await same_names()
	await guarded_host()
	check_lobby_fits()


func session(name_for: String) -> LobbySession:
	var s := LobbySession.new()
	s.name = name_for
	s.bind_address = "127.0.0.1"
	s.port = port
	s.join_timeout = 1.5
	s.hello_timeout = 1.0
	root.add_child(s)
	return s


func code() -> String:
	return JoinCode.encode("127.0.0.1")


func check_codes() -> void:
	check(JoinCode.encode("192.168.1.19") == "100275", "home Wi-Fi code is 6 digits (got %s)" % JoinCode.encode("192.168.1.19"))
	for address: String in ["192.168.1.19", "192.168.255.255", "100.101.102.103", "10.0.0.7", "172.16.4.2", "172.31.255.1", "127.0.0.1"]:
		var c: String = JoinCode.encode(address)
		check(not c.is_empty() and JoinCode.decode(c) == address, "%s gives a code that comes back (%s)" % [address, c])
		check(JoinCode.decode(JoinCode.pretty(c)) == address, "the spaced code works too for %s" % address)
	for outside: String in ["8.8.8.8", "100.128.0.1", "172.32.0.1", "192.169.0.1", "1.2.3", "300.1.1.1", "a.b.c.d", ""]:
		check(JoinCode.encode(outside).is_empty(), "%s has no code (not a home address)" % outside)
	for bad: String in ["", "5", "12345", "1002750", "199999", "ABCDEF", "+00275", "9-1", "2999999999"]:
		check(JoinCode.decode(bad).is_empty(), "'%s' is not a code" % bad)
	check(JoinCode.pretty("100275") == "100 275", "codes read in threes")


func check_cleaning() -> void:
	check(LobbySession.clean_name("  Zorblax  ") == "Zorblax", "names are trimmed")
	check(LobbySession.clean_name("Zorb\nlax\u0007") == "Zorblax", "control characters go")
	check(LobbySession.clean_name("ABCDEFGHIJKLMNOPQRSTUVWXYZ").length() == LobbySession.MAX_NAME, "names are cut to 16")
	check(LobbySession.clean_name(42) == "Player" and LobbySession.clean_name("   ") == "Player", "no name becomes Player")
	var team: Array = LobbySession.clean_team([
		{"id": "sparkit", "nickname": "Zappo"}, {"id": "not-a-titan"}, "junk", {"id": 5},
		{"id": "bubbo", "nickname": 7}, {"id": "bubbo"}, {"id": "bubbo"}, {"id": "bubbo"}, {"id": "bubbo"}, {"id": "bubbo"}])
	check(team.size() == LobbySession.MAX_TEAM, "a team is at most 6 real titans (got %d)" % team.size())
	check(team[0] == {"id": "sparkit", "nickname": "Zappo"} and team[1] == {"id": "bubbo", "nickname": ""}, "unknown titans and odd nicknames go (got %s)" % [team.slice(0, 2)])
	check(LobbySession.clean_team("junk").is_empty(), "a team that is not a list is empty")
	check(LobbySession.clean_name("\u202Eevil\u200B\u2066x\uFEFF") == "evilx", "invisible and direction-flipping characters go (got %s)" % LobbySession.clean_name("\u202Eevil\u200B\u2066x\uFEFF"))
	check(LobbySession.clean_name("\u200B\u200B") == "Player", "a name of only invisible characters becomes Player")
	check(LobbySession.clean_name("\u3164\u2800\u00AD") == "Player", "blank-looking fillers count as invisible")
	check(LobbySession.clean_name("\u00A0\u3000\u2003") == "Player", "a name of only other kinds of space becomes Player")
	check(LobbySession.clean_name("Big\u00A0Zorb") == "Big Zorb", "other spaces inside a name become plain ones")
	check(LobbySession.clean_team([{"id": "sparkit", "nickname": "Zappo (boss)"}])[0]["nickname"] == "Zappo (boss)", "nicknames keep their brackets")
	check(LobbySession.clean_name("Zorblax (host)") == "Zorblax host", "a name cannot carry its own (host) or (you) (got %s)" % LobbySession.clean_name("Zorblax (host)"))
	var desktop_like: Array = [
		{"name": "docker0", "addresses": ["172.17.0.1"]}, {"name": "br-0123456789ab", "addresses": ["172.18.0.1"]},
		{"name": "virbr0", "addresses": ["192.168.122.1"]}, {"name": "veth0123456", "addresses": ["fe80::1"]},
		{"name": "tailscale0", "addresses": ["100.101.102.103", "fd7a:115c:a1e0::1234"]},
		{"name": "enp7s0", "addresses": ["192.168.1.19", "2001:db8::1c05"]}, {"name": "lo", "addresses": ["127.0.0.1"]},
	]
	var shown: PackedStringArray = LobbySession.codes_from(desktop_like)
	check(shown == PackedStringArray(["100275", JoinCode.encode("100.101.102.103")]), "the home Wi-Fi number comes first, then Tailscale; Docker, VMs and this computer are left out (got %s)" % [shown])
	var ipad_like: Array = [{"name": "pdp_ip0", "addresses": ["100.70.1.2"]}, {"name": "en0", "addresses": ["192.168.1.40"]}, {"name": "utun3", "addresses": ["100.90.28.30"]}]
	check(LobbySession.codes_from(ipad_like) == PackedStringArray([JoinCode.encode("192.168.1.40"), JoinCode.encode("100.90.28.30")]), "phone data is left out, Tailscale on Apple devices kept")
	check(JoinCode.network_name(JoinCode.encode("10.0.0.7")) == "another network", "10.x is not called Wi-Fi")
	for home: String in ["192.168.1.5", "::ffff:192.168.1.5", "100.101.102.103", "127.0.0.1", "10.1.2.3"]:
		check(LobbySession.is_home_address(home), "%s is a home address" % home)
	for outside: String in ["8.8.8.8", "::ffff:8.8.8.8", "2001:db8::1", "", "junk"]:
		check(not LobbySession.is_home_address(outside), "%s is not a home address" % outside)


func host_join_say_leave() -> void:
	var host: LobbySession = session("Host")
	check(MpTestKit.port_is_free(port), "nothing listens before Host")
	check(host.host("Zorblax", [{"id": "sparkit", "nickname": "Zappo"}]) == "", "hosting starts")
	check(host.is_listening() and not MpTestKit.port_is_free(port), "the host listens while hosting")
	check(host.codes() == PackedStringArray([code()]), "the host shows its code (got %s)" % [host.codes()])
	var one: LobbySession = session("One")
	var two: LobbySession = session("Two")
	check(one.join(code(), "Quibble", [{"id": "bubbo", "nickname": ""}]) == "", "first joiner starts")
	check(two.join(code(), "Snorf", []) == "", "second joiner starts")
	check(await MpTestKit.until(self, func() -> bool: return host.players.size() == 3 and one.players.size() == 3 and two.players.size() == 3), "all three see three players")
	for s: LobbySession in [host, one, two]:
		var names: Array = s.player_list().map(func(p: Dictionary) -> String: return p["name"])
		check(names == ["Zorblax", "Quibble", "Snorf"], "%s sees Zorblax, Quibble, Snorf (got %s)" % [s.name, names])
		check(s.player_list()[0]["team"] == [{"id": "sparkit", "nickname": "Zappo"}], "%s sees the host's team" % s.name)
		check(s.player_list()[1]["team"] == [{"id": "bubbo", "nickname": ""}], "%s sees Quibble's team" % s.name)
	check(one.player_list()[1]["me"] and not one.player_list()[0]["me"], "a joiner knows which one is itself")

	var heard: Dictionary = {"Host": [], "One": [], "Two": []}
	for s: LobbySession in [host, one, two]:
		var who: String = s.name
		s.said.connect(func(player_name: String, what: String) -> void: (heard[who] as Array).append(player_name + ":" + what))
	one.say("hi")
	one.say("hi")  # too soon after the first: dropped
	one.say("rude words")  # not a saying: never sent
	check(await MpTestKit.until(self, func() -> bool: return (heard["Two"] as Array).size() >= 1 and (heard["Host"] as Array).size() >= 1 and (heard["One"] as Array).size() >= 1), "the test message reaches everyone")
	await wait_frames(20)
	for who: String in heard:
		check(heard[who] == ["Quibble:hi"], "%s heard Quibble say hi once (got %s)" % [who, heard[who]])
	host.say("hi")
	check(await MpTestKit.until(self, func() -> bool: return (heard["Two"] as Array).size() == 2), "the host's test message reaches the joiners")

	var ended: Array = []
	two.ended.connect(func(reason: String) -> void: ended.append(reason))
	one.leave()
	check(await MpTestKit.until(self, func() -> bool: return host.players.size() == 2 and two.players.size() == 2), "a joiner that leaves is gone from every list")
	check(one.state == LobbySession.State.IDLE and one.players.is_empty(), "the one that left is out")
	check(one.join(code(), "Quibble", []) == "", "joining again starts")
	check(await MpTestKit.until(self, func() -> bool: return host.players.size() == 3 and two.players.size() == 3 and one.is_in_lobby()), "joining again after leaving works")
	check(ended.is_empty(), "nobody else was thrown out")
	one.leave()
	two.leave()
	host.leave()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout
	check(MpTestKit.port_is_free(port), "nothing listens after the host leaves")
	for s: LobbySession in [host, one, two]:
		s.queue_free()


func wrong_codes() -> void:
	var lost: LobbySession = session("Lost")
	check(lost.join("12AB", "Quibble", []) == LobbySession.BAD_CODE, "a code that isn't a number says so")
	check(lost.join("5123456", "Quibble", []) == LobbySession.BAD_CODE, "a code of no known kind says so")
	check(lost.state == LobbySession.State.IDLE, "a bad code starts nothing")
	var reasons: Array = []
	lost.ended.connect(func(reason: String) -> void: reasons.append(reason))
	check(lost.join(JoinCode.encode("127.0.0.2"), "Quibble", []) == "", "a real-looking code starts looking")
	check(await MpTestKit.until(self, func() -> bool: return not reasons.is_empty(), 4.0), "a code with no game behind it gives up")
	check(reasons == [LobbySession.NOT_FOUND], "and says no game was found (got %s)" % [reasons])
	lost.queue_free()


func version_mismatch() -> void:
	var host: LobbySession = session("Host")
	host.host("Zorblax", [])
	# The copy from before trading (version 1) and one from the future.
	for case: Array in [[LobbySession.VERSION - 1, LobbySession.OLDER], [LobbySession.VERSION + 1, LobbySession.NEWER]]:
		var other: LobbySession = session("Other")
		other.version = int(case[0])
		var reasons: Array = []
		other.ended.connect(func(reason: String) -> void: reasons.append(reason))
		other.join(code(), "Quibble", [])
		check(await MpTestKit.until(self, func() -> bool: return not reasons.is_empty()), "version %d is turned away" % case[0])
		check(reasons == [case[1]], "version %d is told %s (got %s)" % [case[0], case[1], reasons])
		check(host.players.size() == 1, "the other version never shows in the lobby")
		other.queue_free()
	host.leave()
	host.queue_free()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout


func full_lobby() -> void:
	var host: LobbySession = session("Host")
	host.host("Zorblax", [])
	var guests: Array[LobbySession] = []
	for i: int in 3:
		var g: LobbySession = session("Guest%d" % i)
		g.join(code(), "Guest%d" % i, [])
		guests.append(g)
	check(await MpTestKit.until(self, func() -> bool: return host.players.size() == 4), "four players fit")
	var late: LobbySession = session("Late")
	var reasons: Array = []
	late.ended.connect(func(reason: String) -> void: reasons.append(reason))
	late.join(code(), "Late", [])
	check(await MpTestKit.until(self, func() -> bool: return not reasons.is_empty()), "a fifth gives up")
	check(reasons == [LobbySession.FULL], "a fifth is told the game is full (got %s)" % [reasons])
	check(host.players.size() == 4, "the lobby stays at four")
	host.leave()
	for s: LobbySession in guests + [late, host]:
		s.leave()
		s.queue_free()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout


func host_leaves() -> void:
	var host: LobbySession = session("Host")
	host.host("Zorblax", [])
	var one: LobbySession = session("One")
	var reasons: Array = []
	one.ended.connect(func(reason: String) -> void: reasons.append(reason))
	one.join(code(), "Quibble", [])
	check(await MpTestKit.until(self, func() -> bool: return one.is_in_lobby()), "joined before the host leaves")
	host.leave()
	check(await MpTestKit.until(self, func() -> bool: return not reasons.is_empty()), "the joiner notices the host left")
	check(reasons == [LobbySession.HOST_LEFT], "and is told the host left (got %s)" % [reasons])
	check(one.state == LobbySession.State.IDLE and one.players.is_empty(), "the joiner is back out of the lobby")
	one.queue_free()
	host.queue_free()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout


## A copy that sends junk, too much, or skips hello cannot get in or break the host.
func bad_joiners() -> void:
	var host: LobbySession = session("Host")
	host.host("Zorblax", [])
	var raw := ENetMultiplayerPeer.new()
	raw.create_client("127.0.0.1", port)
	var connected: Callable = func() -> bool:
		raw.poll()
		return raw.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED
	check(await MpTestKit.until(self, connected), "a raw client connects")
	raw.set_target_peer(1)
	raw.put_packet("not json".to_utf8_buffer())
	raw.put_packet(JSON.stringify({"t": "say", "what": "hi"}).to_utf8_buffer())
	raw.put_packet(JSON.stringify({"t": "hello", "game": "titan-tamers-v2", "v": LobbySession.VERSION, "name": "Bigname", "team": "x".repeat(LobbySession.MAX_PACKET)}).to_utf8_buffer())
	raw.put_packet(JSON.stringify({"t": "hello", "game": "titan-tamers-v2", "v": LobbySession.VERSION, "name": "Sneaky", "team": []}).to_utf8_buffer())
	var dropped: Callable = func() -> bool:
		raw.poll()
		return raw.get_connection_status() == MultiplayerPeer.CONNECTION_DISCONNECTED
	check(await MpTestKit.until(self, dropped), "a client that sends too much is dropped")
	check(host.players.size() == 1, "its hello right behind the big message is not welcomed")
	check(host.players.size() == 1, "junk never joins the lobby")
	raw.close()

	var silent := ENetMultiplayerPeer.new()
	silent.create_client("127.0.0.1", port)
	var silent_dropped: Callable = func() -> bool:
		silent.poll()
		return silent.get_connection_status() == MultiplayerPeer.CONNECTION_DISCONNECTED
	await wait_frames(10)
	check(await MpTestKit.until(self, silent_dropped, 4.0), "a client that never says hello is dropped")
	silent.close()
	check(host.players.size() == 1 and host.is_listening(), "the host is fine after bad clients")
	host.leave()
	host.queue_free()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout


## A host that is not a real copy of the game (junk names, unknown titans, too many players, odd
## types) cannot put anything but clean names and real titans on a joiner's screen.
func bad_host() -> void:
	var fake := ENetMultiplayerPeer.new()
	fake.set_bind_ip("127.0.0.1")
	check(fake.create_server(port, 4) == OK, "a fake host starts")
	var one: LobbySession = session("One")
	one.join(code(), "Quibble", [])
	var joiner_id: Array = []
	fake.peer_connected.connect(func(id: int) -> void: joiner_id.append(id))
	var heard_hello: Callable = func() -> bool:
		fake.poll()
		return fake.get_available_packet_count() > 0
	check(await MpTestKit.until(self, heard_hello), "the joiner says hello to the fake host")
	fake.get_packet()
	var players: Array = [
		{"id": 1, "name": "Evil\nHost\u0007 with a very long name indeed", "team": [{"id": "sparkit", "nickname": "x".repeat(200)}, {"id": "nope"}, 5]},
		{"id": joiner_id[0], "name": 42, "team": "junk"},
		"not a player", {"id": "seven"},
	]
	for i: int in 10:
		players.append({"id": 100 + i, "name": "Extra%d" % i, "team": []})
	for message: Dictionary in [{"t": "welcome", "you": joiner_id[0]}, {"t": "lobby", "players": players}, {"t": "said", "from": 1, "what": "rude words"}]:
		fake.set_target_peer(joiner_id[0])
		fake.put_packet(JSON.stringify(message).to_utf8_buffer())
	var said: Array = []
	one.said.connect(func(player_name: String, what: String) -> void: said.append(what))
	var listed: Callable = func() -> bool:
		fake.poll()
		return one.players.size() > 0
	check(await MpTestKit.until(self, listed), "the joiner takes the fake host's list")
	await wait_frames(10)
	var list: Array[Dictionary] = one.player_list()
	check(list.size() == LobbySession.MAX_PLAYERS, "at most 4 players are shown (got %d)" % list.size())
	check(list[0]["name"] == "EvilHost with a", "the host's name is cleaned and cut (got %s)" % list[0]["name"])
	check(list[0]["team"] == [{"id": "sparkit", "nickname": "x".repeat(LobbySession.MAX_NICKNAME)}], "only real titans, short nicknames (got %s)" % [list[0]["team"]])
	check(list[1]["name"] == "Player" and list[1]["team"] == [], "odd types become Player with no team")
	check(said.is_empty(), "an unknown saying is never shown")
	one.leave()
	one.queue_free()
	fake.close()
	await wait_frames(5)


## Host, Leave and Host again at once: the old connection must not block the port.
func host_again_at_once() -> void:
	var host: LobbySession = session("Host")
	check(host.host("Zorblax", []) == "", "hosting starts")
	host.leave()
	check(host.host("Zorblax", []) == "", "hosting again right after Leave works")
	var one: LobbySession = session("One")
	one.join(code(), "Quibble", [])
	check(await MpTestKit.until(self, func() -> bool: return host.players.size() == 2), "and a friend can join it")
	one.leave()
	host.leave()
	for s: LobbySession in [one, host]:
		s.queue_free()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout


func same_names() -> void:
	var host: LobbySession = session("Host")
	host.host("ROG player", [])
	var friends: Array[LobbySession] = []
	for i: int in 2:
		var f: LobbySession = session("F%d" % i)
		f.join(code(), "ROG player", [])
		friends.append(f)
		check(await MpTestKit.until(self, func() -> bool: return host.players.size() == i + 2), "friend %d joins" % i)
	var names: Array = host.player_list().map(func(p: Dictionary) -> String: return p["name"])
	check(names == ["ROG player", "ROG player 2", "ROG player 3"], "the same name gets a number (got %s)" % [names])
	host.leave()
	for f: LobbySession in friends + [host]:
		f.leave()
		f.queue_free()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout


## What the host sends goes only to players who said hello; a device that floods is dropped; a
## version that is not a whole number is turned away.
func guarded_host() -> void:
	var host: LobbySession = session("Host")
	# Long enough that no client here is dropped for being slow to say hello.
	host.hello_timeout = 20.0
	host.host("Zorblax", [])
	var silent := ENetMultiplayerPeer.new()
	silent.create_client("127.0.0.1", port)
	var connected: Callable = func() -> bool:
		silent.poll()
		return silent.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED
	check(await MpTestKit.until(self, connected), "a silent client connects")
	var silent_known: Callable = func() -> bool:
		silent.poll()
		return host._waiting.has(silent.get_unique_id())
	check(await MpTestKit.until(self, silent_known), "the host knows the silent client")
	var one: LobbySession = session("One")
	one.join(code(), "Quibble", [])
	check(await MpTestKit.until(self, func() -> bool: return one.is_in_lobby() and one.players.size() == 2), "a real friend joins meanwhile")
	host.say("hi")
	var silent_heard: Callable = func() -> bool:
		silent.poll()
		return silent.get_available_packet_count() > 0
	check(not await MpTestKit.until(self, silent_heard, 1.0), "a client that never said hello gets nothing")
	check(silent.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED, "(it was still connected all along)")
	silent.close()

	var flood := ENetMultiplayerPeer.new()
	flood.create_client("127.0.0.1", port)
	var flood_connected: Callable = func() -> bool:
		flood.poll()
		return flood.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED
	check(await MpTestKit.until(self, flood_connected), "a flooding client connects")
	flood.set_target_peer(1)
	flood.put_packet(JSON.stringify({"t": "hello", "game": LobbySession.GAME_ID, "v": LobbySession.VERSION, "name": "Flood", "team": []}).to_utf8_buffer())
	check(await MpTestKit.until(self, func() -> bool: return host.players.size() == 3), "the flooding client joins first")
	for i: int in LobbySession.MAX_MESSAGES_PER_SECOND + 10:
		flood.put_packet(JSON.stringify({"t": "say", "what": "hi"}).to_utf8_buffer())
	var flood_dropped: Callable = func() -> bool:
		flood.poll()
		return flood.get_connection_status() == MultiplayerPeer.CONNECTION_DISCONNECTED
	check(await MpTestKit.until(self, flood_dropped), "a client that floods is dropped")
	flood.close()

	var odd := ENetMultiplayerPeer.new()
	odd.create_client("127.0.0.1", port)
	var odd_connected: Callable = func() -> bool:
		odd.poll()
		return odd.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED
	check(await MpTestKit.until(self, odd_connected), "a client with an odd version connects")
	odd.set_target_peer(1)
	odd.put_packet(JSON.stringify({"t": "hello", "game": LobbySession.GAME_ID, "v": LobbySession.VERSION + 0.5, "name": "Odd", "team": []}).to_utf8_buffer())
	var refused: Callable = func() -> bool:
		odd.poll()
		return odd.get_available_packet_count() > 0
	check(await MpTestKit.until(self, refused), "the odd version gets an answer")
	var answer: Variant = JSON.parse_string(odd.get_packet().get_string_from_utf8())
	check(answer is Dictionary and answer.get("t") == "refuse" and answer.get("why") == "version", "version %s is refused (got %s)" % [LobbySession.VERSION + 0.5, answer])
	odd.close()
	check(await MpTestKit.until(self, func() -> bool: return host.players.size() == 2), "only the real friend is left in the lobby")

	# A hello whose game is no text (a broken copy) is turned away and dropped, so it does not keep one of the places.
	var broken := ENetMultiplayerPeer.new()
	broken.create_client("127.0.0.1", port)
	var broken_connected: Callable = func() -> bool:
		broken.poll()
		return broken.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED
	check(await MpTestKit.until(self, broken_connected), "a broken copy connects")
	broken.set_target_peer(1)
	broken.put_packet(JSON.stringify({"t": "hello", "game": 5, "v": LobbySession.VERSION, "name": "Broken", "team": []}).to_utf8_buffer())
	var broken_dropped: Callable = func() -> bool:
		broken.poll()
		return broken.get_connection_status() == MultiplayerPeer.CONNECTION_DISCONNECTED
	check(await MpTestKit.until(self, broken_dropped, 5.0), "a hello for no game is dropped")
	broken.close()
	one.leave()
	host.leave()
	for s: LobbySession in [one, host]:
		s.queue_free()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout


## The biggest lobby message there can be (4 players, 6 titans each, the longest names and
## nicknames in 4-byte characters) fits what a joiner accepts.
func check_lobby_fits() -> void:
	var big_team: Array = []
	for i: int in LobbySession.MAX_TEAM:
		big_team.append({"id": "grovecolossus", "nickname": "\U01F409".repeat(LobbySession.MAX_NICKNAME)})
	var players: Array = []
	for i: int in LobbySession.MAX_PLAYERS:
		players.append({"id": 2147483647, "name": "\U01F409".repeat(LobbySession.MAX_NAME), "team": LobbySession.clean_team(big_team), "host": false, "titans": LobbySession.known_titans()})
	var size: int = JSON.stringify({"t": "lobby", "players": players}).to_utf8_buffer().size()
	check(size * 2 < LobbySession.MAX_HOST_PACKET, "the biggest lobby message (%d bytes) is well under the limit" % size)
	var hello: Dictionary = {"t": "hello", "game": LobbySession.GAME_ID, "v": LobbySession.VERSION, "name": players[0]["name"], "team": players[0]["team"], "titans": LobbySession.known_titans()}
	size = JSON.stringify(hello).to_utf8_buffer().size()
	check(size * 3 < LobbySession.MAX_PACKET * 2, "the biggest hello (%d bytes) is well under the limit" % size)
