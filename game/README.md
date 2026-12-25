# Game data
`forecast.py` runs every hour on GitHub (see `.github/workflows/game.yml`). It reads each model's public map files once, samples every arena, and replaces the single commit on the `game-data` branch. The site reads that branch, so players share one copy.

`build_arenas.py` picks the towns. Run it by hand to change the list. A town needs at least four people within 15 miles, at a similar height, who measured snow on 20 of the last 45 days, and a normal winter of 15 inches.
