# Foursies: handoff

A word-sorting puzzle: 16 words, four hidden groups of four, four mistakes allowed. Read this before changing anything.

**Status (2026-12-26):** a new puzzle every day from 2026-12-26 through 2027-12-31 (371 of them), plus 13 starters. Tested in a headless browser at phone, tablet and laptop sizes. Not yet tried on a real iPhone or iPad.

## Files

| File | What it is |
| --- | --- |
| `index.html` | The whole game. |
| `test_game.py` | This game's own browser test (puzzles, rules, screens, whether words fit small screens). |
| `TEST_REPORT.md`, `bot-scores.json`, `bot-best-run.json` | Written by the harness `all` run. Don't edit by hand. |
| `tools/groups.txt` | The bank of about 890 groups the daily puzzles are built from. |
| `tools/holidays.txt` | 12 hand-written puzzles for special days. |
| `tools/daily.txt` | Every daily puzzle by date. **This is the one to edit.** |
| `tools/make_puzzles.py` | Builds and checks the daily puzzles and writes them into the game. |
| `manifest.webmanifest`, `sw.js`, icons | Add to Home Screen, full screen and offline play. |

Live: https://offset0x01.github.io/Funfactory/games/foursies/

## The request it was built from

- 2026-12-24: a game that works like the newspaper puzzle "Connections": pick four of the tiles, guess, and sort all 16 words into their groups. Start with practice puzzles.
- 2026-12-24: the finished puzzle, with its overall theme, is the reward, so no extra message is needed.
- 2026-12-24: add a themed puzzle that first shows at midnight US Eastern on 2026-12-25.
- 2026-12-24 (second build): mix the group styles in the themed puzzle (categories, fill in the blank, wordplay). When it is solved, show a spinning chess piece decorated like a Christmas tree and "Christmas puzzle win!", then the normal finished-puzzle screen.
- 2026-12-26: puzzles through the end of 2027, in the style of the newspaper puzzle but never copied from it.
- 2026-12-29: after a too-obscure puzzle (HI inside WHISPER): show the hidden word on finished groups, and stop hiding two-letter words.

## Decisions

| Decision | Why |
| --- | --- |
| Own name, colors and puzzles | The rules of a game are free to use, but the newspaper's puzzles, name and look are its own work, and this site is public. Every puzzle here was written for this game. |
| One new puzzle a day, opening at midnight on the player's own clock | Same rhythm as the original. Missed days stay playable under Past puzzles. |
| Every daily puzzle has one solution, checked by a solver, and was read by the builder | `groups.txt` lists extra words that also fit each group, so overlaps are traps and not mistakes. 356 of the 371 have a word that fits two groups. |
| Groups come back after at least 60 days with different words; words after at least 12 days | Keeps a year of puzzles fresh. |
| Hidden words have at least 3 letters, and finished groups underline them | Short words turn up inside long ones by accident, so they feel unfair. Upcoming puzzles that broke this were replaced. |
| Days up to tomorrow are locked in `make_puzzles.py` | A puzzle someone has played never changes. |
| Losing shows the answers | Same as the original. |
| Results screen shows all four finished groups | The solved puzzle is the point of the game. |
| The party runs 9 seconds, and any tap or Enter skips it | It must always lead to the finished puzzle. |
| The king is drawn with the same plain WebGL triangles, painted far to near | One small shape doesn't need a 3D library. |
| Pausing hides the words | Pausing would otherwise be free thinking time. |
| Words are HTML buttons over a WebGL backdrop | Sharp text at every size, and screen readers can read it. WebGL draws the drifting tiles and confetti. |
| Score: 100 a group, plus on a win 50 per unused mistake and up to 300 for speed | Gives the high score table some spread. There is no time limit. |
| Dots on each group as well as colors | Difficulty doesn't depend on telling colors apart. |

## Architecture

`index.html`, in order: CONFIG, PUZZLES (starters, then DAILY), random numbers, saved data, sound, input, the game, drawing, screens and board, full screen, main loop, test hook.

- Taps, keys and the bots all add to `Input.moves`; `Game.update` takes them out in order.
- `UI.sync()` runs every frame but only rebuilds the board when the tiles move.
- `UI.fit()` picks the biggest letters that fit each tile.
- Saved keys: `foursies.scores`, `foursies.initials`, `foursies.solved` (puzzle numbers counting from 0).

## Common changes

- **Fix or change a daily puzzle:** edit `tools/daily.txt`, then run `python3 games/foursies/tools/make_puzzles.py --keep --write`. It stops if a puzzle has a problem.
- **Someone finds a second solution:** add the missing word after the `|` of that group in `tools/groups.txt`, then run `make_puzzles.py --fix --write`. Only the puzzles with a problem are replaced.
- **New hidden-word group:** add its name and hidden words to `HIDDEN` in `index.html` too, so they get underlined. The test catches a missing one.
- **More days (2028):** move `LAST` in `make_puzzles.py`, add groups to `groups.txt`, and run `--fix --write` (missing days count as problems). Plain `--write` rebuilds every day after tomorrow, so `--fix` is nearly always the better choice.
- **Never reorder puzzles:** solved marks are saved by place in the list.
- **The words can be read in the page's code**, so a future puzzle is a surprise, not a secret.
- **Party when a puzzle is solved:** add it to `PARTIES` with the words to show. The spinning king is `KING` (its outline), `BAUBLES` and `drawParty()`. With "reduce motion" on, it holds still.
- **Feel:** the numbers in `CFG`.

## Testing

```
python3 test-harness/harness/run_tests.py smoke games/foursies/index.html
python3 games/foursies/test_game.py
python3 test-harness/harness/run_tests.py all games/foursies/index.html
```

- `progress`: groups found, plus how many picked words share a group. Only the harness sees it; `observe()` never gives it away. `maxSteps` is 5 minutes, `stallSeconds` 30 (a puzzle is slow).
- The hook's seed picks the puzzle: seed 1 is puzzle 1. It ignores dates, and the bots play starter 1.
- **Bot scores:** start 0, middle 0, best 866 (won, no mistakes, third pass, no extra flags).
- **Timing:** nothing in the game depends on quick reactions.

## Build log

| Date | What was built | Expected | Actual |
| --- | --- | --- | --- |
| 2026-12-24 | First version: 13 puzzles, one opening on a date, tests | about 20 minutes | about 45 minutes (mostly tests that checked the board before it had redrawn, and one stalled upload) |
| 2026-12-24 | Themed puzzle reworked; spinning Christmas king party. Saved bot run still wins. | about 20 minutes | about 10 minutes |
| 2026-12-26 | 371 daily puzzles, builder and checker, calendar of past puzzles. | about 45 minutes | about 26 minutes |
| 2026-12-29 | Hidden words underlined; 14 upcoming puzzles replaced; played days locked. | about 15 minutes | about 5 minutes |

## Sources and credits

- **Rules research:** https://en.wikipedia.org/wiki/Connections_(2023_video_game) and https://www.tomsguide.com/how-to/how-to-play-nyt-connections. Rules only; no puzzles, names or art were used.
- **Music:** the first line of "Jingle Bells" (James Lord Pierpont, 1857, public domain), played with synthesized notes.
- All puzzles, drawing, icons and sounds were made for this game. Built on the starter in `templates/game/`.

## Open items

- Try it on a real iPhone and iPad.
- Daily puzzles run out after 2027-12-31.
- The puzzles weren't compared with the newspaper's archive. They were written from scratch, but common ideas (planets, words that sound like letters) are bound to turn up in both.
- Ideas: a hint button; a streak counter; sharing the colored squares.
