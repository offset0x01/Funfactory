# Foursies: handoff

A word-sorting puzzle: 16 words, four hidden groups of four, four mistakes allowed. Read this before changing anything.

**Status (2026-12-24):** first version, tested in a headless browser at phone, tablet and laptop sizes. 13 puzzles; number 13 opens on a date. Not yet tried on a real iPhone or iPad.

## Files

| File | What it is |
| --- | --- |
| `index.html` | The whole game. |
| `test_game.py` | This game's own browser test (puzzles, rules, screens, whether words fit small screens). |
| `TEST_REPORT.md`, `bot-scores.json`, `bot-best-run.json` | Written by the harness `all` run. Don't edit by hand. |
| `manifest.webmanifest`, `sw.js`, icons | Add to Home Screen, full screen and offline play. |

Live: https://offset0x01.github.io/Funfactory/games/foursies/

## The request it was built from

- 2026-12-24: a game that works like the newspaper puzzle "Connections": pick four of the tiles, guess, and sort all 16 words into their groups. Start with practice puzzles.
- 2026-12-24: the finished puzzle, with its overall theme, is the reward, so no extra message is needed.
- 2026-12-24: add a themed puzzle that first shows at midnight US Eastern on 2026-12-25.
- 2026-12-24 (second build): mix the group styles in the themed puzzle (categories, fill in the blank, wordplay). When it is solved, show a spinning chess piece decorated like a Christmas tree and "Christmas puzzle win!", then the normal finished-puzzle screen.

## Decisions

| Decision | Why |
| --- | --- |
| Own name, colors and puzzles | The rules of a game are free to use, but the newspaper's puzzles, name and look are its own work, and this site is public. Every puzzle here was written for this game. |
| Losing shows the answers | Same as the original. |
| Results screen shows all four finished groups | The solved puzzle is the point of the game. |
| The party runs 9 seconds, and any tap or Enter skips it | It must always lead to the finished puzzle. |
| The king is drawn with the same plain WebGL triangles, painted far to near | One small shape doesn't need a 3D library. |
| Pausing hides the words | Pausing would otherwise be free thinking time. |
| Words are HTML buttons over a WebGL backdrop | Sharp text at every size, and screen readers can read it. WebGL draws the drifting tiles and confetti. |
| Score: 100 a group, plus on a win 50 per unused mistake and up to 300 for speed | Gives the high score table some spread. There is no time limit. |
| Dots on each group as well as colors | Difficulty doesn't depend on telling colors apart. |

## Architecture

`index.html`, in order: CONFIG, PUZZLES (and OPENS), random numbers, saved data, sound, input, the game, drawing, screens and board, full screen, main loop, test hook.

- Taps, keys and the bots all add to `Input.moves`; `Game.update` takes them out in order.
- `UI.sync()` runs every frame but only rebuilds the board when the tiles move.
- `UI.fit()` picks the biggest letters that fit each tile.
- Saved keys: `foursies.scores`, `foursies.initials`, `foursies.solved` (puzzle numbers counting from 0).

## Common changes

- **New puzzle:** add a block at the **end** of `PUZZLES`, easiest group first. Never reorder them: solved marks are saved by number. Check that only one sorting works. The test catches repeats, missing words and words that don't fit.
- **Open a puzzle on a date:** add it to `OPENS`. It is hidden until then, and Play offers it first until it is solved. It uses the device's clock, and the words can be read in the page's code, so this is a surprise, not a lock.
- **Party when a puzzle is solved:** add it to `PARTIES` with the words to show. The spinning king is `KING` (its outline), `BAUBLES` and `drawParty()`. With "reduce motion" on, it holds still.
- **Feel:** the numbers in `CFG`.

## Testing

```
python3 test-harness/harness/run_tests.py smoke games/foursies/index.html
python3 games/foursies/test_game.py
python3 test-harness/harness/run_tests.py all games/foursies/index.html
```

- `progress`: groups found, plus how many picked words share a group. Only the harness sees it; `observe()` never gives it away. `maxSteps` is 5 minutes, `stallSeconds` 30 (a puzzle is slow).
- The hook's seed picks the puzzle: seed 1 is puzzle 1. It ignores dates.
- **Bot scores:** start 0, middle 0, best 866 (won, no mistakes, third pass, no extra flags).
- **Timing:** nothing in the game depends on quick reactions.

## Build log

| Date | What was built | Expected | Actual |
| --- | --- | --- | --- |
| 2026-12-24 | First version: 13 puzzles, one opening on a date, tests | about 20 minutes | about 45 minutes (mostly tests that checked the board before it had redrawn, and one stalled upload) |
| 2026-12-24 | Themed puzzle reworked; spinning Christmas king party. Saved bot run still wins. | about 20 minutes | about 10 minutes |

## Sources and credits

- **Rules research:** https://en.wikipedia.org/wiki/Connections_(2023_video_game) and https://www.tomsguide.com/how-to/how-to-play-nyt-connections. Rules only; no puzzles, names or art were used.
- **Music:** the first line of "Jingle Bells" (James Lord Pierpont, 1857, public domain), played with synthesized notes.
- All puzzles, drawing, icons and sounds were made for this game. Built on the starter in `templates/game/`.

## Open items

- Try it on a real iPhone and iPad.
- Ideas: a hint button; a new puzzle every day; a puzzle maker.
