# The secret quests' data

One file per quest: `gray-egg.json` is the quest `gray-egg`. `QuestBook` (`scripts/story/quests/quest_book.gd`) reads them all into
the story's book, and `QuestLife` plays them in Story Mode. **A new quest is a new file here and no new code**, unless it needs a
puzzle of a new kind (a class over `QuestThing`, named in its `KINDS`). `tests/story/quests/test_quest_data.gd` checks every file:
unknown flags, events, places and models, two to four parts, nothing to begin it, a goal that can never be reached.

A quest is found by talking: nothing in the game says that it is there. Write short lines in easy words: the game is for young children.
Stakes, but nothing gruesome. No puzzle may lock a player in, run out, or need a quick hand or an ear: a mistake costs a moment.

## Fields
- `people`, `trainers`, `events`, `triggers`, `tips`: as in a chapter (`data/story/README.md`), and also:
  - a person may be one of the passers-by who stand in every town (`TownFolk.PAIRS`): `"where": "passer-by"`, `"as":
    "folk_hearthfield_2a"` (place, pair, which of the two). They get a name, the Talk button and `lines`. `passers-by.json` gives
    them small talk, so nobody can tell who has a secret.
  - `"wears"`: a hood of their own (a model made round the head's middle), `"size"`: how big they are (1 is as others are). How they
    look is in `scripts/story/people_looks.gd`; `"as"` says whose look it is (`pinch`, for `pinch_1`, `pinch_2`).
  - a trainer's `"match"`: how many levels over (or, under 0, below) the player's best titan theirs are, never under the levels in
    `team`: a secret can be found at any time.
  - an event's `"from": "quest:<thing>"`: who comes walks out of that thing's door. `"show": "quest:<thing>"`: that thing's show.
    `"look": "<thing>"`: the view goes close to that thing while the event talks and shows (its `shot`: `[toward the tamer, aside, up,
    how high it looks]` in m), and stays there when the next event looks too.
- `asks`: `{"<person>": [line sets]}` gives someone lines for a quest before their own. They must already be in the book.
  The files are read by name, so `skip-skip-plop.json` can use Winnie, Olga and Lottie from `passers-by.json`.
- `quest`: `title`; `about` (one sentence); `prize` (in words); `clue` (what the player found out); `hush` (`true`: the group is behind
  it); `order` (its place in the list); `parts`: two to four of `{"name", "steps": [{"goal", "until"}]}`. The goal line shows the first
  step whose flag (`until`) is not set. The quest begins with the flag `quest.<id>.started`.
- `things`: id -> what stands in the world for the quest: `kind`, `area` (a place), `at` (`[x, z]`, as for people), `face` (degrees),
  `if` (there only while these hold), `looks` (`[{"if", "prompt", "then"}]`: the button's words and its event, the first that holds),
  `reach` (m), `model` (`assets/story/quests/<model>.glb`) with `round` (a body of this radius), `calm` (m: wild titans leave the tamer
  alone here), `sets` (the flag for its puzzle solved) and `then` (the event after it).

## Kinds of things
- `look`: something to look at.
- `nest`: `eggs` (`[{"if", "model", "at"}]`) and `hatches` (`{"egg": which, "titan"}`), its show.
- `prints`: a trail over the ground in `legs`; each leg is a fork of `trails` with a `mark` each (`eye`, `star`, `paw`, `duck`) along a
  `line`; one is `"true": true`, each other has an `end` event and can be tried again.
- `pipes`: a stump with a door that opens to `tunes` (lists of pipes, 0 to 3) whistled on four pipes. It listens while `plays` holds.

- `door`: leads `into` a hidden room (`QuestRoom.ROOMS`) while `opens` holds; before that its `looks` count. What stands in the room has
  `"room": "<id>"`, its spots from the middle of that floor. Closed in there, the game opens before the door again.
- `lead`: a `flock` (`[{"titan" or "person", "at", "says"}]`) to find and bring `home` (with `home_round`, m), or each to a `plate`
  of `plates`; `scares` (`[{"at", "round"}]`) are geese they run back from.
- `order`: `posts` to touch in the `order` a riddle or picture says; `lines` draws a line of light from each to the next.
- `boat`: `stops`, with two `ways` marked by buoys between them and a rock in one; the player shines the lamp of the other.
- `grid`: pieces to turn so that water (`"theme": "pipes"`), a kite (`wind`) or a beam of light (`mirrors`) gets from `start` to `goal`.
  `right` is how each has to stand; the check follows the way and says when it does not lead there.
- `stones`: `tiles`, in an order that works: all of them have to light up in one walk, each stepped on once.
- `pick`: `ones` who each say something (`tells`), and one is the one (`true`); the others have a `wrong` event.
- `crates`: a `map` of letters (`#` stands there, `.` floor, `c` crate, `o` hole), a `lever` that puts all back, a `goal`.
- `sneak`: `guards` who walk a `way` with a lantern; `safe` spots, a `goal`. Seen, the tamer stands at the last safe spot again.
- `mix`: a pot with three `jars` (red, yellow, blue) and the colours it `wants` (orange, green, purple).

What several kinds share: `plays` (its puzzle is there to be done while these hold), `wrong` (the event after the first mistake),
`overlook` (`{"from": [x, z, up], "at", "near", "fov"}`: the view stands up there while the player is at the puzzle), `clear` and `mow`
(`[x, z, x, z]`: no flowers, no tall grass there meanwhile), `person` or `titan` (`tall`, `asleep`) that stands there, `says` (words over
it), `models` (more parts). After two or three mistakes every puzzle shows the next right step.
A `nest` can have an egg to keep warm (`warm`: `{"if", "egg", "times", "prompt", "then"}`).

## Flags
`quest.<id>.<what>` are kept in a section of the player's save of their own (`QuestLog`: `"quests"`), each player's own. Everything
else asks for them and sets them like any flag of the story.
