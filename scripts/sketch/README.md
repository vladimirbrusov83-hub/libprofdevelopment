# Hero drawings

The top of the page draws the landmark of each upcoming conference city, stroke by stroke. Strokes are in
`/sketch/<file>.json`; the city list is `SKETCHES` in index.html (city as written before the first comma or
bracket of `location` -> file, caption, optional height as a share of the band, default 1.2 or 1.42 for tall art).
A city that isn't in the list is skipped.

Add a city:
1. Find a CC0 or public-domain photo of a real landmark there, with a plain sky. Record it in `sources.json`.
   Openverse allows 10 anonymous searches a day; Wikimedia Commons needs slow, one-at-a-time requests.
2. Add an entry to `settings.json` (`{}` to start; `crop` is left, top, right, bottom as shares of the photo).
3. `uv run --with numpy --with scipy --with opencv-python-headless python scripts/sketch/make.py <file> <photo.jpg>`
4. Add the city to `SKETCHES` and look at it at 1280px and 375px.

Settings when the sky is filled with chalk or the building has holes: `gc: 0` (skip automatic cut-out, good for
black-and-white photos), `skymin` (lower for dark skies), `blue: 0.7` (treat all blue above 70% of the height as
sky), `holemin: 99999` (stop removing sky-coloured patches inside the building), `cut` (boxes to leave out).
