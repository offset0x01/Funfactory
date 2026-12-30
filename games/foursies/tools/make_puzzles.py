#!/usr/bin/env python3
"""Builds Foursies' daily puzzles from groups.txt and holidays.txt. Run from the repo root:

  python3 games/foursies/tools/make_puzzles.py            # check only: rebuild and report
  python3 games/foursies/tools/make_puzzles.py --write    # also write daily.txt and the game
  python3 games/foursies/tools/make_puzzles.py --fix      # keep every good puzzle in daily.txt, replace only the ones with problems
  python3 games/foursies/tools/make_puzzles.py --keep     # check daily.txt as it is (after editing it by hand)
                                                          # add --write to put it in the game

What makes a puzzle fair here:
  - Exactly one way to sort its 16 words, using every word each group COULD hold (groups.txt lists those too).
  - No fifth group from the bank has 4 or more of its words on the board.
What makes it fun: words that also fit another group on the board, and 3 words that hint at a group that isn't there.
The same input always gives the same puzzles. Rebuilding changes puzzles people may have already played, so after
release, days up to tomorrow are locked. Still, edit daily.txt by hand (or add dates at the end) and use --keep instead.
"""
import collections
import datetime as dt
import json
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
FIRST, LAST = dt.date(2026, 12, 26), dt.date(2027, 12, 31)
LOCKED = str(dt.date.today() + dt.timedelta(1))   # people have played these days (tomorrow too, for time zones): never change them
CATEGORY_GAP, WORD_GAP, WORD_USES = 60, 12, 5   # days before a group or a word comes back; most uses of one word
REFILL = 120   # days before a group that has used all its words may use them again, mixed differently
PATTERNS = ["SCCF", "SCCW", "SCFW", "SCCF", "SSCF", "CCCF", "CCFW", "SCCF", "SSCW", "CCCW"]


# Anything in the groups on the right also belongs to the group on the left.
INCLUDES = {
    "Dogs": ["Small dogs"], "Fruit": ["Citrus", "Tropical fruit", "Berries", "Fruits with pits"], "Vegetables": ["Root vegetables"],
    "Bugs": ["Biting or stinging bugs"], "Birds": ["Birds of prey", "Water birds", "Colorful birds"], "Fish": ["Aquarium fish"],
    "Baby animals": ["Wild baby animals"], "Reptiles": ["Snakes"], "Extinct animals": ["Dinosaurs"],
    "Sea creatures": ["Ocean mammals", "Fish"], "Things with horns": ["Animals with horns"], "Things with stripes": ["Animals with stripes"],
    "Things with spots": ["Animals with spots"], "Things with tails": ["Farm animals", "Big cats", "Fish"],
    "Instruments": ["Brass instruments", "Woodwinds", "Instruments you hit", "Instruments with strings"],
    "Things with strings": ["Instruments with strings"], "Things you blow": ["Brass instruments", "Woodwinds"],
    "Desserts": ["Chocolate treats", "Cookies", "Pies"], "Sweet things": ["Candy", "Desserts"], "Crunchy foods": ["Salty snacks"],
    "Salty snacks": ["Nuts"], "Things with seeds": ["Fruit", "Berries"], "Things you peel": ["Citrus", "Fruit"],
    "Recipe verbs": ["Ways to cook"], "Olympic sports": ["Winter sports"], "Jobs": ["People with uniforms", "Scientists"],
    "Natural disasters": ["Storms"], "Countries": ["Island countries"], "Make-believe creatures": ["Myth monsters", "Monsters"],
    "Monsters": ["Myth monsters"], "Vehicles": ["Construction vehicles"], "Things with wheels": ["Vehicles"], "Things you ride": ["Vehicles"],
    "Things that fly": ["Aircraft", "Birds"], "Things that float": ["Boats"], "Things that glow": ["Light sources"],
    'Things with an "on" switch': ["Kitchen appliances"], "Things you plug in": ["Kitchen appliances", 'Things with an "on" switch'],
    "Things made of metal": ["Hand tools", "Kitchen tools", "Pots and pans", "Jewelry"], "Things with arms": ["Tops", "Jackets", "Chairs", "For cold weather"],
    "Things with legs": ["Bottoms", "Farm animals", "Chairs", "Big cats"], "Things with a neck": ["Tops"],
    "Things you wear": ["Hats", "Footwear", "Jewelry", "Tops", "Bottoms", "Jackets", "For cold weather"], "Things you fold": ["Tops", "Bottoms"],
    "Things you write": ["Things to read", "Kinds of poems", "Kinds of stories", "School work"],
    "Things to read": ["Kinds of poems", "Kinds of stories"], "Things you read": ["Things to read", "Notice on a wall"],
    "Things you toss": ["Things you throw"], "Things you throw": ["Things you toss"], "Soft things": ["Fabrics"],
}


def load_groups():
    groups, kind = [], None
    for line in (HERE / "groups.txt").read_text().splitlines():
        if not line or line[0] == "#":
            continue
        if line[0] == "[":
            kind = line[1]
            continue
        name, _, words = line.partition(": ")
        show, _, also = words.partition(" | ")
        show = show.split(", ")
        groups.append({"kind": kind, "name": name, "show": show, "all": set(show) | set(filter(None, also.split(", "))), "left": list(show), "last": -999, "uses": 0})
    by_name, before = {g["name"]: g for g in groups}, {g["name"]: set(g["all"]) for g in groups}
    for g in groups:
        g["own"] = before[g["name"]]   # its own line only: used to spot a fifth group on the board
    for big, parts in INCLUDES.items():
        for part in parts:
            by_name[big]["all"] |= before[part]
    return groups


def load_days(path):
    days, day = {}, None
    for line in path.read_text().splitlines():
        if not line or line[0] == "#":
            continue
        if line[:2] == "20":
            day = days.setdefault(line.strip(), [])
        else:
            name, _, words = line.partition(": ")
            day.append([name, *words.split(", ")])
    return days


def solutions(words, sets, limit=2):
    """How many ways can 16 words be split into the 4 groups, 4 each? Stops counting at `limit`."""
    fits = sorted(([g for g in range(4) if w in sets[g]] for w in words), key=len)
    room, found = [4] * 4, 0

    def place(i):
        nonlocal found
        if i == 16:
            found += 1
            return
        for g in fits[i]:
            if room[g] and found < limit:
                room[g] -= 1
                place(i + 1)
                room[g] += 1
    place(0)
    return found


def strays(words, chosen, index):
    """Groups that are NOT in the puzzle but have words on the board: {group number: how many}."""
    count = collections.Counter(g for w in words for g in index[w])
    for g in chosen:
        del count[g]
    return count


def build(groups, holidays, keep={}):
    rnd = random.Random(20261226)
    index = collections.defaultdict(list)
    for i, g in enumerate(groups):
        for w in g["own"]:
            index[w].append(i)
    used, last, seen = collections.Counter(), {}, set()
    total = (LAST - FIRST).days + 1
    fixed = {(dt.date.fromisoformat(d) - FIRST).days: p for d, p in {**keep, **holidays}.items()}
    number = {g["name"]: i for i, g in enumerate(groups)}
    out = {}
    for n in range(total):
        if n in fixed:
            out[n] = fixed[n]
            for g in fixed[n]:
                for w in g[1:]:
                    last[w] = n; used[w] += 1
                if g[0] in number and str(FIRST + dt.timedelta(n)) not in holidays:
                    old = groups[number[g[0]]]
                    old["last"] = n; old["uses"] += 1
                    seen.add((number[g[0]], frozenset(g[1:])))
                    old["left"] = [w for w in (old["left"] if len(old["left"]) >= 4 else old["show"]) if w not in g[1:]]
            continue
        near = {w for d in range(n, n + WORD_GAP) if d in fixed for g in fixed[d] for w in g[1:]}
        soon = {g[0] for d in range(n, n + CATEGORY_GAP) if d in fixed for g in fixed[d]}   # groups coming up in kept puzzles
        ok = lambda w: n - last.get(w, -999) >= WORD_GAP and used[w] < WORD_USES and w not in near
        pool = {k: [] for k in "SCFW"}
        for i, g in enumerate(groups):
            if g["name"] in soon:
                continue
            if n - g["last"] >= REFILL and len(g["left"]) < 4:   # every word has been used once: start again
                g["left"] = list(g["show"])
            if n - g["last"] >= CATEGORY_GAP and len([w for w in g["left"] if ok(w)]) >= 4:
                pool[g["kind"]].append(i)
        best = None
        for _ in range(1500):
            pat = rnd.choice(PATTERNS)
            if any(pat.count(k) > len(pool[k]) for k in set(pat)):
                continue
            pick = []
            for k in pat:   # groups used less often, and with more words left, come first
                cand = [i for i in rnd.sample(pool[k], min(4, len(pool[k]))) if i not in pick]
                if not cand:
                    break
                if pick and rnd.random() < 0.75:   # look for a group that shares words with one already picked
                    linked = [j for i in pick for w in groups[i]["left"] if ok(w) for j in index[w] if j in pool[k] and j not in pick]
                    if linked:
                        cand = [rnd.choice(linked)]
                pick.append(min(cand, key=lambda i: (groups[i]["uses"], -len(groups[i]["left"]))))
            if len(pick) < 4:
                continue
            sets = [groups[i]["all"] for i in pick]
            if any(len(sets[a] & sets[b]) >= 4 for a in range(4) for b in range(a)):
                continue   # two groups that are nearly the same thing
            words, bad = [], False
            for i in pick:
                can = [w for w in groups[i]["left"] if ok(w) and w not in words]
                if len(can) < 4:
                    bad = True
                    break
                rnd.shuffle(can)
                can.sort(key=lambda w: -(sum(w in s for s in sets) > 1) * (rnd.random() < 0.8))
                words += can[:4]
            if bad or len(set(words)) < 16:
                continue
            traps = sum(sum(w in s for s in sets) > 1 for w in words)
            count = strays(words, pick, index)
            if count and max(count.values()) >= 4:
                continue
            if any((i, frozenset(words[k * 4:k * 4 + 4])) in seen for k, i in enumerate(pick)):
                continue   # the same four words were together before
            if solutions(words, sets) != 1:
                continue
            three = sum(v == 3 for v in count.values())
            score = min(traps, 4) * 3 + min(three, 3) * 1.5 - sum(groups[i]["uses"] for i in pick) * 1.2 + rnd.random()
            if best is None or score > best[0]:
                best = (score, pick, words)
        if best is None:
            sys.exit(f"Could not build a puzzle for {FIRST + dt.timedelta(n)}: add more groups to groups.txt")
        _, pick, words = best
        out[n] = [[groups[i]["name"], *words[k * 4:k * 4 + 4]] for k, i in enumerate(pick)]
        for i in pick:
            g = groups[i]
            g["last"] = n; g["uses"] += 1
        for k, i in enumerate(pick):
            seen.add((i, frozenset(words[k * 4:k * 4 + 4])))
            groups[i]["left"] = [w for w in groups[i]["left"] if w not in words[k * 4:k * 4 + 4]]
        for w in words:
            last[w] = n; used[w] += 1
    return {str(FIRST + dt.timedelta(n)): out[n] for n in range(total)}


def check(days, groups):
    """Checks every puzzle again from scratch. Returns a list of problems."""
    by_name = {g["name"]: g for g in groups}
    index = collections.defaultdict(list)
    for i, g in enumerate(groups):
        for w in g["own"]:
            index[w].append(i)
    problems, want, traps, boards = [], FIRST, 0, set()
    for day, puzzle in days.items():
        played = day <= LOCKED
        if day != str(want):
            problems.append(f"{day}: expected {want}")
        want += dt.timedelta(1)
        words = [w for g in puzzle for w in g[1:]]
        if len(puzzle) != 4 or len(words) != 16 or len(set(words)) != 16:
            problems.append(f"{day}: not 4 groups of 4 different words")
            continue
        if played:
            boards.add(tuple(sorted(words)))
            continue
        if any(max(map(len, w.replace("-", " ").split())) > 10 for w in words):
            problems.append(f"{day}: a word is too long for its tile")
        for g in puzzle:
            if day not in HOLIDAYS and (g[0] not in by_name or not set(g[1:]) <= set(by_name[g[0]]["show"])):
                problems.append(f"{day}: '{g[0]}' or one of its words isn't in groups.txt")
        sets = [set(g[1:]) | (by_name[g[0]]["all"] if g[0] in by_name else set()) for g in puzzle]
        if solutions(words, sets) != 1:
            problems.append(f"{day}: more than one solution")
        names = {g[0] for g in puzzle}
        for i, v in strays(words, [], index).items():
            if v >= 4 and groups[i]["name"] not in names and day not in HOLIDAYS:
                problems.append(f"{day}: '{groups[i]['name']}' has {v} words on the board")
        traps += any(sum(w in s for s in sets) > 1 for w in words)
        boards.add(tuple(sorted(words)))
    if want != LAST + dt.timedelta(1):
        problems.append(f"the puzzles stop before {LAST}")
    print(f"{len(days)} puzzles, {len(boards)} different boards, {traps} with a word that fits two groups, {len(problems)} problems")
    return problems


HOLIDAYS = load_days(HERE / "holidays.txt")
if __name__ == "__main__":
    groups = load_groups()
    if "--keep" in sys.argv or "--fix" in sys.argv:
        days = load_days(HERE / "daily.txt")
        if "--fix" in sys.argv:
            bad = {p[:10] for p in check(days, groups)}
            print("Replacing", *sorted(bad))
            days = build(groups, HOLIDAYS, {d: p for d, p in days.items() if d not in bad})
    else:
        old = load_days(HERE / "daily.txt") if (HERE / "daily.txt").exists() else {}
        days = build(groups, HOLIDAYS, {d: p for d, p in old.items() if d <= LOCKED})
    problems = check(days, groups)
    print("\n".join(problems))
    if problems:
        sys.exit(1)
    if "--write" in sys.argv:
        if "--keep" not in sys.argv:
            text = "# Foursies' daily puzzles, one a day. Groups go from easiest to trickiest. See make_puzzles.py --keep.\n"
            text += "".join(f"{d}\n" + "".join(f"{g[0]}: {', '.join(g[1:])}\n" for g in p) for d, p in days.items())
            (HERE / "daily.txt").write_text(text)
        page = HERE.parent / "index.html"
        s = page.read_text()
        a, b = "// DAILY-START", "// DAILY-END"
        body = "\n".join("  " + json.dumps(["|".join(g) for g in p], ensure_ascii=False) + "," for p in days.values())
        i, j = s.index(a), s.index(b)
        s = s[:s.index("\n", i) + 1] + body + "\n  " + s[j:]
        page.write_text(s)
        print("Wrote the puzzles into index.html")
