"""Walks the whole story as data (data/story/chapter*.json): every order a player can do it in, with gyms won early, fights
lost and the game closed after any save. No goal line may get stuck or fall behind the badges, the ending can always be
reached, and no gift the story owes can be missed or come twice. It plays the book by StoryLife's rules (run_event, hook)."""

import json
import pathlib
import unittest

FOLDER = pathlib.Path(__file__).resolve().parents[2] / "data" / "story"
# The places in order (GamePlaces.ORDER), the badge each one's gym gives, and what opens its road.
PLACES = {"hearthfield": "first", "shellport": "tide", "cinder-hollow": "ember", "galecrest": "gale", "starfall-summit": "star"}
ROADS = dict(zip(list(PLACES)[1:], list(PLACES.values())))
# A gift that must be won first: the flag of its event, and the trainer to beat. Every other gift is owed to everyone.
WON_BY = {"juno_team": "juno_5"}


class Book:
    """The chapters in one, with every condition as two sets of bits: those that must be on, and those that must be off."""

    def __init__(self, folder: pathlib.Path = FOLDER) -> None:
        self.people, self.events, self.steps, self.triggers = {}, {}, [], []
        chapters = sorted(folder.glob("chapter*.json"), key=lambda path: int(path.stem[len("chapter"):]))
        for path in chapters:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.people.update(data["people"])
            self.events.update(data["events"])
            self.steps += data["steps"]
            self.triggers += data["triggers"]
        self.names: dict[str, int] = {}
        self.untils = [[self.condition(c) for c in ([s["until"]] if isinstance(s["until"], str) else s["until"])] for s in self.steps]
        self.by_hook: dict[str, list] = {}
        for trigger in self.triggers:
            self.by_hook.setdefault(trigger["on"], []).append((*self.meets(trigger), trigger["do"]))
        self.talks: dict[str, list] = {place: [] for place in PLACES}
        for person in self.people.values():
            lines = [(*self.meets(line), line.get("then", "")) for line in person.get("lines", [])]
            if any(then for _, _, then in lines):
                self.talks[person.get("area", "hearthfield")].append(lines)
        self.roads = {place: self.bit("road_" + place) | self.bit("badge:" + badge) for place, badge in ROADS.items()}
        # Flags that nothing asks for tell no two games apart: they are left out.
        self.sets = {id: [f for f in e.get("set", []) if f in self.names or f in self.gift_flags()] for id, e in self.events.items()}

    def bit(self, name: str) -> int:
        return self.names.setdefault(name, 1 << len(self.names))

    def condition(self, text: str) -> tuple[int, int]:
        name = text.removeprefix("!").replace("place:", "at:")
        bit = self.bit("team" if name.startswith("team:") else name)
        return (0, bit) if text.startswith("!") else (bit, 0)

    def meets(self, entry: dict) -> tuple[int, int]:
        on = off = 0
        for text in entry.get("if", []):
            condition = self.condition(text)
            on, off = on | condition[0], off | condition[1]
        return on, off

    def gift_flags(self) -> set[str]:
        """The flag that says a gift was given, of each event that gives something."""
        return {e["set"][0] for e in self.events.values() if "give" in e or "titans" in e}


class Walk:
    """Every state a player can come to from a new game (go_everywhere), or just what one state leads to (after). A state is a set of
    bits: the story's flags, the badges, the place and whether the game is closed."""

    def __init__(self, book: Book) -> None:
        self.book, self.bit = book, book.bit
        self.closed, self.wild = self.bit("(closed)"), self.bit("(in the wild)")
        self.places = {place: self.bit("at:" + place) for place in PLACES}
        self.anywhere = sum(self.places.values()) | self.wild
        self.given_twice: set[str] = set()
        self.run_before: dict = {}
        self.next: dict[int, set[int]] = {}
        self.before: dict[int, list[int]] = {}

    def go_everywhere(self) -> None:
        todo = [self.places["hearthfield"] | self.closed]
        while todo:
            state = todo.pop()
            if state not in self.next:
                self.next[state] = self.after(state)
                todo += self.next[state]
                for other in self.next[state]:
                    self.before.setdefault(other, []).append(state)

    def after(self, state: int) -> set[int]:
        """What one thing done in `state` can lead to. Closed, the only thing to do is to open the game again."""
        if state & self.closed:
            return self.fire("open", state & ~self.closed)
        out = {state | self.closed}
        here = next(place for place, bit in self.places.items() if state & bit)
        for place in PLACES:
            if place != here and (place not in ROADS or state & self.book.roads[place]):
                out |= self.fire("arrive:" + place, self.move(state, place))
        if state & self.wild:
            out |= self.fire("wild_walk", state) | self.fire("area:town", state & ~self.wild)
            out |= self.fire("fight:caught", state | self.bit("team"))
        else:
            out |= self.fire("area:wild", state | self.wild)
        badge = "badge:" + PLACES[here]
        won = (state | self.bit(badge)) & ~self.wild
        out |= {won | self.closed} | self.fire("fight:" + badge, won)
        for lines in self.book.talks[here]:
            then = next((then for on, off, then in lines if state & on == on and not state & off), "")
            if then:
                out |= self.run(then, state)
        return out - {state}

    def move(self, state: int, place: str) -> int:
        return state & ~self.anywhere | self.places[place]

    def fire(self, hook: str, state: int) -> set[int]:
        """StoryLife.hook: the triggers that hold now queue their events; each runs if one of them still holds at its turn."""
        waiting: dict[str, list] = {}
        for on, off, event in self.book.by_hook.get(hook, []):
            if state & on == on and not state & off:
                waiting.setdefault(event, []).append((on, off))
        states = {state}
        for event, conditions in waiting.items():
            states = self.each(states, lambda s, e=event, cs=conditions:
                               self.run(e, s) if any(s & on == on and not s & off for on, off in cs) else {s})
        return states

    def each(self, states: set[int], do) -> set[int]:
        out: set[int] = set()
        for state in states:
            out |= {state} if state & self.closed else do(state)
        return out

    def run(self, name: str, state: int) -> set[int]:
        """StoryLife.run_event: everything it can end in, the game closed after each save among them."""
        key = (name, state)
        if key not in self.run_before:
            self.run_before[key] = self._run(name, state)
        return self.run_before[key]

    def _run(self, name: str, state: int) -> set[int]:
        event, flags = self.book.events[name], self.book.sets[name]
        states = {state}
        if "give" in event or "titans" in event:
            gift = self.bit("gift:" + event["set"][0])
            if state & gift:
                self.given_twice.add(name)
            states = {state | gift}
        if flags:
            states = {s | self.bits(flags) for s in states}
            states |= {s | self.closed for s in states}
        if "fight" in event:
            states = self.each(states, lambda s: self.fight(event["fight"], s))
        if "travel" in event:
            states = self.each(states, lambda s: self.fire("arrive:" + event["travel"], self.move(s, event["travel"])))
        for flag in flags:
            states = self.each(states, lambda s, f=flag: self.fire("flag:" + f, s))
        if "then" in event:
            states = self.each(states, lambda s: self.run(event["then"], s))
        return states

    def fight(self, trainer: str, state: int) -> set[int]:
        won = state | self.bit("beat_" + trainer)
        if trainer in WON_BY.values():
            won |= self.bit("won:" + trainer)
        return {state & ~self.wild, won | self.closed} | self.fire("flag:beat_" + trainer, won)

    def bits(self, names: list[str]) -> int:
        return sum(self.bit(name) for name in names)

    def goal(self, state: int) -> int:
        """Which step the goal line shows (StoryBook.goal), the number of steps when all are done."""
        for number, until in enumerate(self.book.untils):
            if not any(state & on == on and not state & off for on, off in until):
                return number
        return len(self.book.untils)

    def can_reach(self, wanted: set[int]) -> set[int]:
        found, todo = set(wanted), list(wanted)
        while todo:
            for state in self.before.get(todo.pop(), []):
                if state not in found:
                    found.add(state)
                    todo.append(state)
        return found

    def tell(self, state: int) -> str:
        return ", ".join(name for name, bit in self.book.names.items() if state & bit)


class StoryWalk(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.book = Book()
        cls.walk = Walk(cls.book)
        cls.walk.go_everywhere()
        # The states each goal line shows in; the last list: every step done.
        cls.showing: list[list[int]] = [[] for _ in range(len(cls.book.steps) + 1)]
        for state in cls.walk.next:
            cls.showing[cls.walk.goal(state)].append(state)

    def none(self, states, what: str) -> None:
        """Fails with how many `states` there are and the simplest of them."""
        if states:
            self.fail(f"{what}: {len(states)} states, such as [{self.walk.tell(min(states, key=lambda s: (s.bit_count(), s)))}]")

    def test_the_walk_goes_everywhere(self) -> None:
        self.assertGreater(len(self.walk.next), 1000)
        idle = {name for name in self.book.events if name not in {event for event, _ in self.walk.run_before}}
        # A welcome back is for a save from before the story.
        self.assertEqual({name for name in idle if not name.startswith("welcome")}, set(), "events that nothing leads to")

    def test_no_goal_line_gets_stuck(self) -> None:
        ends = self.walk.can_reach(set(self.showing[-1]))
        for step, states in zip(self.book.steps, self.showing):
            with self.subTest(step["goal"]):
                self.none([s for s in states if s not in ends], "this goal line never goes away")

    def test_no_goal_line_is_behind_the_badges(self) -> None:
        for number, step in enumerate(self.book.steps):
            later = sum(self.book.bit(s["until"]) for s in self.book.steps[number:] if str(s["until"]).startswith("badge:"))
            with self.subTest(step["goal"]):
                self.none([s for s in self.showing[number] if s & later], "this goal line shows with a later badge won")

    def test_the_ending_can_always_be_reached(self) -> None:
        walk, complete = self.walk, self.book.bit("game_complete")
        self.none(walk.next.keys() - walk.can_reach({s for s in walk.next if s & complete}), "the ending is out of reach")

    def test_no_gift_is_missed_or_given_twice(self) -> None:
        walk = self.walk
        self.assertEqual(walk.given_twice, set(), "events that give their gift a second time")
        for flag in sorted(self.book.gift_flags()):
            gift = self.book.bit("gift:" + flag)
            owed = self.book.bit("won:" + WON_BY[flag]) if flag in WON_BY else 0
            missed = {s for s in walk.next if s & owed == owed} - walk.can_reach({s for s in walk.next if s & gift})
            with self.subTest(flag):
                self.none(missed, "this gift can no longer be had")

    def test_old_saves_that_lost_junos_gift_get_it(self) -> None:
        """Before "juno_sends_potions" a game closed right after Juno's last fight lost it; the player may be anywhere since."""
        since = ["met_rowan", "first_catch", "ch1_done", "ch2_done", "ch3_done", "ch4_done", "ch5_arrived", "beat_juno_5", "won:juno_5",
                 "badge:first", "badge:tide", "badge:ember", "badge:gale", "at:hearthfield"]
        walk = Walk(self.book)
        gift = walk.bit("gift:juno_team")
        for flag in ["", "badge:star", "got_star", "beat_hackerlord_5", "beat_darklord", "crests_shone", "got_diamondknite", "game_complete"]:
            since += [flag] if flag else []
            with self.subTest(since[-1]):
                opened = walk.after(walk.bits(since) | walk.closed)
                self.none([s for s in opened if not s & (gift | walk.closed)], "opening the game does not give Juno's potions")
                for state in opened:
                    walk.after(state | walk.closed)
                self.assertEqual(walk.given_twice, set(), "opening it again gives them again")


if __name__ == "__main__":
    unittest.main()
