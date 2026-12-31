# The story's data

One file per chapter: `chapter1.json`, `chapter2.json`, ... `StoryBook` (`scripts/story/story_book.gd`) reads them
all, in chapter order, into one book, and `StoryLife` (`scripts/story/story_life.gd`) plays it in Story Mode. A new
chapter is a new file in this format: no new code, unless it needs a hook or a place this list does not have.
`tests/story/test_story_book.gd` checks every file (`StoryBook.validate()`: unknown events, people, titans, hooks,
music, places, speakers named in lines, lines with nothing to say, lines over 80 letters), and
`tests/story/test_story_walk.py` plays the data in every order: no goal line gets stuck, no gift is lost or doubled.
A gift that follows a fight can be cut off by closing the game: give it on `open` too (`juno_sends_potions`).
The chapters: 1 Hearthfield (Hazel), 2 Shellport (Marlo, Hackeen), 3 Cinder Hollow (Bram, Hackeen, Juno), 4 Galecrest
(Wren, Hackerlord), 5 Starfall Summit (Juno, Sol, Hackerlord, Darklord), then the ending, the credits and the
after-game (rematches, rare summit titans), then 6, the star gates: what is left to explore once `game_complete` is set
(docs/after-the-ending.md; `test_star_gate.gd`, `test_lantern_hollow.gd`). The lines say the places' shown names (`GamePlaces`);
flags and conditions keep the ids (`place:shellport`). Each chapter's tests: `tests/story/test_chapter<n>.gd`. Write short lines in easy words: the game is for young players.

The secret quests are files of their own in `quests/` (`quests/README.md`), in the same words.

## Conditions
A list of strings, all of which must hold: `"flag"` (a story flag is set), `"!flag"` (it is not), `"badge:first"` (the
player has that badge, ids in `scripts/game/game_gyms.gd`), `"!badge:first"`, `"team:2"` (the player has at least that
many titans), `"!team:2"`, `"place:shellport"` (the tamer is in that place now, a `scripts/game/game_places.gd` id),
`"!place:shellport"`. Flags live in the save's `flags` list (through `Party`); the story sets them, nothing else needs
declaring. The roads: `road_shellport`, `road_cinder-hollow`, `road_galecrest` and `road_starfall-summit` open those
places at the signposts (`scripts/game/game_places.gd`); until the story sets them, the badge before each place opens
it too. The game sets these by itself: `beat_<trainer id>` when a trainer is beaten, `tip_<tip id>` when a tip was shown,
and `woke_up` when a new player has seen the opening. Each chapter ends with `ch<n>_done` (chapter 5 with `game_complete`, which also opens the gym rematches, their
prizes once each as `rematch_<gym>_1`, and the summit's rare titans: `StoryLife.AFTER_GAME_WILDS`). In the places behind the star
gates a lantern flower sets `<place id>_lantern_<n>`, a shell `<place id>_shell_<n>`, a wind stone `<place id>_wind_<n>`,
a great crystal `<place id>_crystal_<n>` and the falling star `<place id>_star_<n>`; when all of a place are done, its
guardian's flag is set (`hollow_lit`, `cove_dry`, `shelf_awake`, `deep_calm`, `garden_lit`). A save from before
the story with badges only, or one from before chapters 2-5 with more badges than chapter 1 gives, gets one welcome
back (the chapter of its last badge sets every earlier chapter's flags; it runs while that chapter's own `got_<badge>`
flag is not set); the Star Badge alone leaves Hackerlord, Darklord and the ending still to play.

## Lines
A list; each line is a string (said by whoever speaks) or `{"who": "<person id>", "text": "..."}` for someone else.
`{hero}` in a line (and in `credits.json`) is the hero's name, as the player typed it (`scripts/game/hero_name.gd`; at most 12
letters, counted that long in the check of a line's length).
The talking box shows the speaker's `name` and types the text out at the player's text speed. `"who": ""` is a
narrator (no name shown), as is an event with no `who` and no `come`. A "message" from someone far away is a
person with `"where": "called"` and a name like "Grandpa Rowan (message)" (`rowan_msg`, `juno_msg` in chapter 2).
`{hero}` in a line (and in `credits.json`) is the hero's name, as the player typed it (`scripts/game/hero_name.gd`; at most 12
letters). An older save may have none: use it only in what a new player hears.

Lines are said aloud too: `assets/story/voice/` has a recording for each, found by who speaks and the words (`StoryVoice`). A new
or changed line is only read until it is spoken; `tests/story/test_story_voice.gd` lists what is missing, and the top of
`scripts/story/voice/make_voices.py` says how to speak it. How each person sounds is in `scripts/story/voice/cast.json`. The hero's
name is left out of what is said. The narrator, the tips and the professor have no voice.

## Fields of a chapter file
- `chapter` (number), `title` (text).
- `people`: id -> a person.
  - `name`; `area` (optional): the place they belong to, a `scripts/game/game_places.gd` id (`"shellport"`,
    `"cinder-hollow"`, `"galecrest"`, `"starfall-summit"`; left out: `"hearthfield"`). People in rooms show only
    in their own place's buildings (the four rooms are shared by every place).
  - `where`: `"town"` or `"wild"` (then `at`: `[x, z]` in metres, TownLayout's and WildLayout's numbers in
    Hearthfield, or from the place's middle in another place (`scripts/game/place_maps.gd`: its town is
    -16..16 across and along, its wild area north of z -16), and `face`: degrees, 0 north, 90 west, 180 south,
    270 east), `"room:<building>"` (stands at that room's Npc spot;
    the player talks from the room's Counter spot), or `"counter:gym"` (the gym leader behind the gym's counter: their
    lines come before the gym's fight question; with an `area`, that place's gym). `"gym"` is for the gyms' own
    members only: they are trainers written in `GameGyms.MEMBERS` (`scripts/game/game_gyms.gd`), which `StoryBook.open()`
    adds here, and `GymLife` places them.
  - `model`: `"tamer"` (a kid), `"healer"` (a grown-up) or `"leader"` (Hazel), or `"titan:<id>"` (that titan's
    own 3D model from assets/titans, as the villains are); which body, skin, hair and clothes each person has is in
    `scripts/story/people_looks.gd` (someone new gets one by their name). `tint`: a colour like `"#ffb86b"`, their main
    piece of clothing (a titan is washed with it). A gym leader's (`counter:gym`) `tint` dresses the gym's keeper in their place.
  - `lines`: a list of `{"if": [conditions], "say": [lines], "then": "<event id>"}`; the first whose conditions hold
    is said when the player talks to them (`then`, optional, runs that event afterwards).
- `trainers`: id -> a trainer. `name`, `where` (`"town"`, `"wild"` or `"called"`: not standing anywhere, only
  brought by an event's `come`), `at`, `face`, `model`, `tint` as for people, plus:
  - `spot`: metres; a trainer not yet beaten who sees the tamer this close shows "!", walks up, talks and fights.
    After a loss or running away they wait until the tamer has left and come back.
  - `team`: `[[species, level], ...]` (their titans cannot be caught); `prize`: coins for the first win.
  - `before` (said before the fight), `won` (after the player wins), `lost` (optional, after the player loses),
    `chat` (whenever the player talks to them after beating them). Trainers outdoors offer a rematch after
    `chat`. It skips `before`, `won` and `lost` and fires no fight hooks.
- `steps`: `[{"until": "<condition>", "goal": "<text>"}]` in order; the goal line at the top shows the first step
  whose `until` does not hold yet (`until` may be a list of conditions: any one of them will do). `done_goal`: shown once every step is done (a later chapter's steps come after).
- `triggers`: `[{"on": "<hook>", "if": [conditions], "do": "<event id>"}]`; distance hooks take `"meters": n`.
  The conditions are checked when the hook fires and again when the event's turn comes; an event already waiting
  is not queued a second time.
- `events`: id -> an event, all fields optional, done in this order:
  `come` (a person or trainer walks up to the tamer from `from`: `[x, z]` metres off the tamer),
  `music` (a tune of `GameAudio.LOOPS`, such as `"villain"` or `"ending"`, played while the event runs; a fight plays
  its own), `who` (the speaker when nobody comes), `say` (lines), `show` (`"crests"`: the five crests shine,
  `CrestsGlow`), `titans` (`[[species, level], ...]` given to the player: into the team while it has room, else
  home), `give` (`{"balls": n, "coins": n, "<item id>": n}`, item ids in `scripts/game/game_items.gd`), `set`
  (flags), `fight` (a trainer's fight, as above; the next event runs whatever the outcome, so what follows a win
  listens for `flag:beat_<id>`), `leave` (the one who came walks away; one who fought always does), `travel` (a
  place id: the tamer travels there with the fade), `credits` (`true`: the credits roll, `CreditsRoll`, from
  `credits.json`), `then` (the next event).
- `tips`: `[{"id": "...", "on": "<hook>", "if": [conditions], "text": "..."}]`: shown once each, in the talking box
  under the name "Tip".

## Hooks
`open` (Story Mode opened), `flag:<flag>` (the story just set a flag), `arrive:<place>` (the tamer arrived in that
place by the signpost or a story trip; putting the tamer back there when Story Mode opens can fire it too, so guard
every `arrive:` trigger with a one-shot flag, as chapters 2-5 do (`!ch2_arrived`); one put back there also hears
`open`, so pair it with an `open` trigger and the `place:` condition), `enter:<building>` (walked into home, shop,
medical or gym, in any place), `area:wild` and `area:town` (crossed the gate, or another place's opening into its
wild area), `near_grass` (came near tall grass), `walk` and
`wild_walk` (with `meters`: walked that far, anywhere or in the wild; the distance starts over once one fires),
`fight:any`, `fight:<outcome>` and `fight:<outcome>:<against>` (a fight ended: `won`, `caught`, `badge`, `lost`,
`fled`; `against` is a trainer's id or a gym's), `talk:<person>` (a talk with someone ended).

## The opening
`opening.json` (`OpeningBook`, checked by `tests/story/test_opening.gd`): what a new player sees after typing the name.
- `professor`: `name` (written here and nowhere else), `model` and `tint` as for people; their look is `professor` in
  `scripts/story/people_looks.gd`.
- `class`: the young tamers who listen, one `{"tint": ...}` each (at most four: `class_a` to `class_d` in the same file).
- `dream`: the beats in order. `shot`: one of `DreamStage.SHOTS`; `say`: lines, said by the professor unless they have a
  `who` (`""` is the narrator); `clip` (optional): a film's name, played full screen in place of the shot while its lines
  are read, from `assets/story/opening/<clip>.ogv`. Without that file the shot shows. Making one from an `.mp4`:
  `ffmpeg -i in.mp4 -an -vf scale=1280:720 -c:v libtheora -q:v 8 -g 24 assets/story/opening/<clip>.ogv`.
- `wake`: who calls the sleeping hero (a person's id) and what they say.
- `film`: the words over the whole opening's film, `{"from": s, "to": s, "text": "..."}` in order (`{hero}` as elsewhere, `{professor}` for the professor's name). The
  film is `assets/story/opening/opening.ogv`, with its own sound and no words in its picture; when it is there it plays
  instead of `dream` and `wake`. It is made by `scripts/story/film/` (its `README.md` says how).

## The credits
`credits.json`: `seconds` (how long the roll takes) and `parts`, each `{"head": "...", "lines": ["...", ...]}`, shown
in order on a dark screen over the ending's tune. A tap, click, accept or cancel ends it after its first second.
