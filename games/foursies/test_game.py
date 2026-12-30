#!/usr/bin/env python3
"""Foursies' own browser test. Run it from the repo root after every change:

  python3 games/foursies/test_game.py

It checks the puzzles, the rules, the screens, and that every word fits its tile on small screens.
The shared harness (test-harness/harness/run_tests.py) covers what every game must do.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "test-harness" / "harness"))
from gamebot.browser import GameSession  # noqa: E402

GAME = HERE / "index.html"
SHOTS = HERE / "test-results"
SHOTS.mkdir(exist_ok=True)
fails = []


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


# Wait until the game has handled every tap and redrawn. A fixed wait isn't enough when the computer is busy.
def settle(pg):
    pg.wait_for_function("__game.Input.moves.length === 0")
    pg.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")


# Tap words with a real mouse or finger, given as [group, how many] pairs.
def tap_words(pg, parts, touch=False):
    settle(pg)
    for group, count in parts:
        for word in pg.evaluate("([g, n]) => __game.Game.groups[g].slice(1, n + 1)", [group, count]):
            el = pg.locator(".tile", has_text=word).filter(has=pg.locator("xpath=.")).all()
            el = next(e for e in el if e.inner_text() == word)
            el.tap() if touch else el.click()
    settle(pg)


def guess(pg, touch=False):
    pg.locator("#btnGuess").tap() if touch else pg.locator("#btnGuess").click()
    settle(pg)


# Tiles or group bars whose text is cut off, or that are too small for a finger
FIT = """() => { const bad = [];
  for (const el of document.querySelectorAll('.tile')) { const r = document.createRange(); r.selectNodeContents(el);
    const a = r.getBoundingClientRect(), b = el.getBoundingClientRect(), f = parseFloat(getComputedStyle(el).fontSize);
    if (a.width > b.width || a.height > b.height || b.height < 44 || f < 9) bad.push(`${el.textContent} ${f}px ${Math.round(b.width)}x${Math.round(b.height)}`); }
  for (const el of document.querySelectorAll('#board .group')) if (el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1) bad.push('bar ' + el.innerText);
  return bad; }"""

with GameSession(str(GAME)) as g:
    pg = g.page
    js = pg.evaluate
    S = "__game.Game."

    # ---------- puzzles ----------
    check(js("GAME_TEST_HOOK.selfCheck()") == [], f"all {js('__game.PUZZLES.length')} puzzles have 4 named groups of 4 different words")
    check(js("puzzleProblem([['A','1','2','3','4'],['B','1','6','7','8'],['C','9','10','11','12'],['D','13','14','15','16']])") != "", "a repeated word is caught")
    check(js("puzzleProblem([['A','1','2','3']])") != "", "a puzzle with missing words is caught")

    # ---------- hidden words ----------
    lost = js('''() => PUZZLES.flat().filter(g => /^(Hidden|Hiding|Start with|End with|Take away)/.test(g[0]))
      .flatMap(([name, ...words]) => words.filter(w => !hiddenIn(name, w)).map(w => name + ': ' + w))''')
    check(not lost, f"every word in a hidden-word group has something to underline {lost[:4]}")
    short = js('''() => PUZZLES.slice(STARTERS.length + 5).flat().filter(g => g[0] !== 'Start with PI')
      .flatMap(([name, ...words]) => words.filter(w => (hiddenIn(name, w) || [0, 3])[1] < 3))''')
    check(not short, f"no upcoming puzzle hides a two-letter word {short[:4]}")
    check(js("hiddenIn('Hidden pets', 'SCATTER').join() + ' ' + hiddenIn('End with a chess piece', 'BROOK').join()") == "1,3 1,4", "the right letters are found")

    # ---------- one puzzle a day ----------
    # Set only the page's clock, then look at the title screen.
    def title_at(when):
        pg.clock.set_fixed_time(when)
        js("__game.Game.toTitle()")
        return pg.inner_text("#btnPlay"), js("today()"), js("PUZZLES.filter((_, i) => isOpen(i)).length")

    TODAY = "Play today's puzzle"
    first = js("STARTERS.length")
    check(js("PUZZLES.length") == first + 371, "there is a daily puzzle for all 371 days")
    check(title_at("2026-12-26T23:59:59") == (TODAY, first, first + 1), "the first day opens one daily puzzle")
    check(title_at("2026-12-27T00:00:00") == (TODAY, first + 1, first + 2), "the next one opens at midnight")
    check(js("[0, 40, 100, 200, 315, 370].every(n => dayOf(dateOf(STARTERS.length + n)) === n)"), "days still line up after the summer clock changes")
    check(js("nameOf(STARTERS.length + 370)") == "Dec 31, 2027" and js("nameOf(STARTERS.length + dayOf(new Date(2027, 6, 4)))") == "Jul 4, 2027", "the last puzzle is for December 31, 2027")
    check("Founding Fathers" in js("JSON.stringify(PUZZLES[STARTERS.length + dayOf(new Date(2027, 6, 4))])"), "holiday puzzles land on their holidays")
    title_at("2028-01-05T09:00:00")
    check(pg.inner_text("#btnPlay") == "Play Dec 31, 2027", "after the last day, the game still works")
    title_at("2027-03-15T09:00:00")
    pg.click("#btnPast")
    check(pg.inner_text("#monthName") == "March 2027" and pg.locator("#calendar button:enabled").count() == 15 and pg.is_disabled("#btnLater"), "the calendar opens this month and locks later days")
    for _ in range(3):
        pg.click("#btnEarlier")
    check(pg.inner_text("#monthName") == "December 2026" and pg.locator("#calendar button").count() == 6 and pg.is_disabled("#btnEarlier"), "the calendar goes back to the first day")
    pg.locator("#calendar button").nth(1).click()
    check(js(S + "number") == first + 1 and js(S + "state") == "play", "a past day can be played")

    # ---------- the party puzzle ----------
    js("__game.Game.toTitle()")
    pg.click("#btnPast")
    pg.locator("#starters button").nth(12).click()
    settle(pg)
    for group in range(4):
        tap_words(pg, [(group, 4)])
        guess(pg)
    pg.wait_for_selector("#scrParty:not([hidden])")
    check(pg.inner_text("#partyText") == "Christmas puzzle win!" and not pg.is_visible("#board"), "solving it starts the party")
    first = pg.locator("#view").screenshot()
    pg.wait_for_timeout(500)
    check(pg.locator("#view").screenshot() != first, "the king spins")
    pg.wait_for_selector("#scrEnd:not([hidden])", timeout=20000)
    check(js("[...document.querySelectorAll('#endBoard .c3 u')].map(u => u.textContent).join()") == "PAWN,ROOK,KING,BISHOP", "the finished puzzle underlines the hidden words")
    check("END WITH A CHESS PIECE" in pg.inner_text("#endBoard").upper() and pg.is_hidden("#scrParty"), "the party ends by itself and shows the finished puzzle")
    pg.screenshot(path=str(SHOTS / "dated-end.png"))
    pg.click("#btnMenu")
    pg.click("#btnPast")
    check(pg.locator("#starters .done").count() == 1, "a solved puzzle is marked")
    pg.evaluate("localStorage.clear()")
    g.open()
    pg = g.page
    js = pg.evaluate
    pg.clock.set_fixed_time("2026-12-26T12:00:00")
    js("__game.Game.toTitle()")

    # ---------- starting ----------
    pg.keyboard.press("Enter")
    settle(pg)
    check(js(S + "state") == "play" and pg.locator(".tile").count() == 16, "Enter starts a game with 16 tiles")

    # ---------- picking ----------
    tap_words(pg, [(0, 3)])
    check(pg.locator(".tile.on").count() == 3 and pg.is_disabled("#btnGuess"), "3 picked: Guess is off")
    tap_words(pg, [(0, 1)])
    check(pg.locator(".tile.on").count() == 2, "tapping a picked word puts it back")
    tap_words(pg, [(0, 1), (1, 2)])
    check(pg.locator(".tile.on").count() == 4 and pg.is_enabled("#btnGuess"), "a 5th word can't be picked, and Guess is on")
    order = js(S + "tiles.map(t => t.word).join()")
    pg.click("#btnShuffle")
    settle(pg)
    check(js(S + "tiles.map(t => t.word).join()") != order and pg.locator(".tile.on").count() == 4, "Shuffle moves the words and keeps the picks")

    # ---------- wrong guesses ----------
    guess(pg)
    check(js(S + "mistakes") == 1 and pg.inner_text("#toast") == "One away!", "3 right and 1 wrong costs a mistake and says One away")
    guess(pg)
    check(js(S + "mistakes") == 1 and "already" in pg.inner_text("#toast"), "the same guess again costs nothing")
    pg.click("#btnClear")
    settle(pg)
    check(pg.locator(".tile.on").count() == 0, "Clear puts everything back")
    tap_words(pg, [(0, 2), (1, 2)])
    guess(pg)
    check(js(S + "mistakes") == 2 and pg.inner_text("#toast") == "Not a group", "2 and 2 is not 'one away'")
    pg.click("#btnClear")

    # ---------- right guesses, win, scores ----------
    tap_words(pg, [(3, 4)])
    guess(pg)
    check(pg.locator("#board .group.c3").count() == 1 and pg.locator(".tile").count() == 12, "a right guess turns into a colored bar")
    pg.click("#btnPause")
    check(js(S + "state") == "paused" and js("getComputedStyle(document.querySelector('.tile')).visibility") == "hidden", "pausing hides the words")
    pg.click("#btnResume")
    for group in (0, 1, 2):
        tap_words(pg, [(group, 4)])
        guess(pg)
    score = js(S + "score")
    check(js(S + "state") == "won" and 700 < score <= 800, f"finding all 4 groups wins; 2 mistakes scores 400 + 100 + speed ({score})")
    pg.keyboard.press("Enter")
    check(js(S + "state") == "won", "a quick Enter doesn't skip the results")
    pg.wait_for_selector("#scrEnd:not([hidden])")
    names = js(S + "groups.map(g => g[0].toUpperCase())")
    shown = pg.inner_text("#endBoard").upper()
    check(all(n in shown for n in names) and js(S + "groups.flatMap(g => g.slice(1)).every(w => document.querySelector('#endBoard').textContent.includes(w))"),
          "the results show the whole finished puzzle")
    check(pg.locator("#history i").count() == 24, "the results show every guess as colored squares")
    pg.fill("#initials", "p1q")
    pg.keyboard.press("Enter")
    saved = js("JSON.parse(localStorage.getItem('foursies.scores'))")
    check(bool(saved) and saved[0]["initials"] == "PQ" and js(S + "state") == "won", f"initials save the score and don't start a new game ({saved})")
    pg.click("#btnMenu")
    check("You solved today" in pg.inner_text("#titleToday") and pg.inner_text("#btnPlay") == "Play Starter 1", "solving today's puzzle says so, and Play offers another")

    check(js("!PARTIES[0]"), "ordinary puzzles have no party")

    # ---------- keyboard only: solve puzzle 2 ----------
    pg.keyboard.press("Enter")
    for group in range(4):
        for _ in range(4):
            path = js("""(g) => { const G = __game.Game, i = G.tiles.findIndex(t => t.group === g && !G.picked.includes(t));
              return { dx: i % 4 - G.cursor % 4, dy: Math.floor(i / 4) - Math.floor(G.cursor / 4) }; }""", group)
            for d, neg, pos in ((path["dx"], "ArrowLeft", "ArrowRight"), (path["dy"], "ArrowUp", "ArrowDown")):
                for _ in range(abs(d)):
                    pg.keyboard.press(pos if d > 0 else neg)
            pg.keyboard.press("Space")
            settle(pg)
        pg.keyboard.press("Enter")
        settle(pg)
    check(js(S + "state") == "won" and js(S + "mistakes") == 0, "a whole puzzle can be solved with the keyboard")

    # ---------- losing ----------
    pg.wait_for_selector("#scrEnd:not([hidden])")
    pg.click("#btnMenu")
    pg.click("#btnPast")
    pg.locator("#starters button").nth(4).click()
    settle(pg)
    for other in ((0, 3, 1, 1), (0, 3, 2, 1), (0, 3, 3, 1), (0, 2, 1, 2)):
        tap_words(pg, [(other[0], other[1]), (other[2], other[3])])
        guess(pg)
        if js(S + "state") == "play":
            pg.click("#btnClear")
            settle(pg)
    check(js(S + "state") == "lost" and pg.locator("#board .group").count() == 4, "the 4th mistake ends the game and shows the answers")
    pg.wait_for_selector("#scrEnd:not([hidden])")
    pg.click("#btnAgain")
    check(js(S + "state") == "play" and js(S + "number") == 4 and js(S + "mistakes") == 0, "Try again restarts the same puzzle")
    check(not g.errors, f"no console errors ({g.errors[:2]})")

    # ---------- small screens, with touch ----------
    for name, size in (("small phone", (320, 568)), ("phone", (390, 844)), ("phone sideways", (844, 390)), ("small phone sideways", (568, 320)), ("tablet", (820, 1180))):
        g.open(viewport=size, touch=True)
        pg = g.page
        pg.evaluate("() => { const G = __game.Game; G.play(12); G.end(true); }")
        pg.wait_for_selector("#scrParty:not([hidden])")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS / f"{name.replace(' ', '-')}-party.png"))
        box = pg.locator("#scrParty button").bounding_box()
        check(box["y"] + box["height"] <= size[1] and pg.evaluate("document.querySelector('#partyText').scrollWidth <= innerWidth"), f"{name}: the party fits the screen")
        pg.touchscreen.tap(size[0] / 2, size[1] / 2)
        check(pg.is_visible("#scrEnd") and pg.is_visible("#endBoard"), f"{name}: a tap anywhere skips to the finished puzzle")
        pg.evaluate("() => { __game.UI.pending = null; __game.Game.toTitle(); localStorage.clear(); }")
        bad = pg.evaluate("""() => { const fit = %s, bad = [];
          for (let n = 0; n < PUZZLES.length; n++) { __game.Game.play(n); __game.UI.sync(); bad.push(...fit().map(b => n + ': ' + b)); }
          return bad; }""" % FIT)
        check(not bad, f"{name}: every word in every puzzle fits its tile {bad[:4]}")
        pg.evaluate("__game.Game.play(1)")
        settle(pg)
        tap_words(pg, [(3, 4)], touch=True)
        guess(pg, touch=True)
        bad = pg.evaluate(FIT)
        check(pg.locator("#board .group").count() == 1 and not bad, f"{name}: solving with taps works and the bar fits {bad[:3]}")
        tap_words(pg, [(0, 2)], touch=True)
        slug = name.replace(" ", "-")
        pg.screenshot(path=str(SHOTS / f"{slug}-play.png"))
        pg.evaluate("() => { __game.Game.mistakes = 0; __game.Game.picked = []; }")
        for group in (0, 1, 2):
            tap_words(pg, [(group, 4)], touch=True)
            guess(pg, touch=True)
        pg.wait_for_selector("#scrEnd:not([hidden])")
        pg.screenshot(path=str(SHOTS / f"{slug}-end.png"))
        pg.evaluate("() => { __game.UI.pending = null; __game.Game.toTitle(); }")
        pg.wait_for_timeout(100)
        pg.screenshot(path=str(SHOTS / f"{slug}-title.png"))
        pg.evaluate("__game.UI.openPast()")
        pg.wait_for_timeout(50)
        check(pg.evaluate("[...document.querySelectorAll('#scrPast button')].every(b => b.getBoundingClientRect().right <= innerWidth && b.clientHeight >= 40)"), f"{name}: the calendar fits")
        pg.screenshot(path=str(SHOTS / f"{slug}-past.png"))

print("\nRESULT:", "ALL PASS" if not fails else f"{len(fails)} FAILED")
sys.exit(1 if fails else 0)
