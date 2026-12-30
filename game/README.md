# Game data
`forecast.py` runs a few times a day on GitHub (it asks for twice an hour, GitHub grants fewer) (see `.github/workflows/game.yml`). It reads each model's public map files once, samples every arena, and replaces the single commit on the `game-data` branch. The site reads that branch, so players share one copy.

`build_arenas.py` picks the towns. Run it by hand to change the list. A town needs at least four people within 15 miles, at a similar height, who measured snow on 20 of the last 45 days, and a normal winter of 15 inches.

`league.py` is the referee: it opens contests, collects calls after they close, grades them and writes the season.

**Remove a player:** hover their name on the board to see their player code, then add it to `blocked.json`, like `["a1b2c3d4e5"]`.

`firestore.rules` is what goes in Firebase under Firestore > Rules. Every change to it is tested by `test/rules.mjs` on GitHub.

The Firebase key in the page is public by design. The rules do the protecting.

**Ski mountains** are graded only on the storm total the mountain itself reports. Add it to `official.json`, like `"killington-vt-1798448400": [11, "Killington Resort, December 29"]`. The storm id is in `storms.json` on the `game-data` branch. With no total after a week, the contest does not count.

**Merge two players** (someone rejoined on a new phone or address): add `"old code": "new code"` to `same.json`. Each player's code is on the Play tab, under Change.
