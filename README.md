# Snow Models

A weather page that shows what each forecast model says, side by side, and explains in plain English why they disagree.

- 12 models per storm (HRRR, RRFS, Euro, GFS, ICON, Canadian, UK Met, NBM and two AI models), plus the official National Weather Service number
- A written forecast for each storm, a boom or bust chart from about 140 simulated storms, and a check on how each model has swung between runs
- Snow maps with printed totals for 10 models, at 10:1 or the Kuchera ratio, for one storm or the whole run, plus a blended map, side-by-side comparison, temperature and live US radar
- Today tab: right now, what to wear, good hours to be out, next 24 hours, ten days with model spread, sun, moon, and how today compares with the record books
- Storm brief: tap-through slides you can save and post
- How big is this, really: the storm against every one in the local logbook
- Two weeks out: which way the odds lean, against normal
- Since you last looked: what changed between visits
- Watch it pile up: the storm in a front yard, hour by hour, for any model
- Play tab: call the storm, get graded against local observers, earn ranks and badges
- Who gets the snow: a national board of 425 arenas, prepared a few times a day by GitHub (see `game/`)
- Town leagues: sealed calls on Firebase, graded on GitHub, town, state and national standings (see `game/`)
- Challenge links: friends' calls travel inside the link, so there is no server and no account
- Snow, sleet or rain: follow a flake through the real air above town
- The steering wheel: jet stream map, GFS and Euro
- Ground: White Christmas history, this winter against normal, what actually fell
- Scoreboard: how far each model missed near you lately
- Live radar and satellite, installs to a phone, opens offline
- Storm track: each model's low-pressure center on one map
- Ten-day hourly forecast and a travel trouble strip
- Ski view: ranks nearby mountains by base and summit snow
- NWS alerts and forecaster notes, with jargon explained
- Share images, saved places and links

It is one file, `index.html`. No account, key or build step. Open it in a browser, or serve it with GitHub Pages.

The blended range and confidence levels are rules of thumb and have not been scored against real storms. For decisions that matter, use the [National Weather Service](https://www.weather.gov/).

State lines are from [us-atlas](https://github.com/topojson/us-atlas). Maps use [Leaflet](https://leafletjs.com/), an Esri light gray base map with [OpenStreetMap](https://www.openstreetmap.org/copyright) data, [Open-Meteo's weather map layer](https://github.com/open-meteo/weather-map-layer) (GPL-2.0, loaded from a CDN), and radar from the [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/).

Model data by [Open-Meteo](https://open-meteo.com/) (CC BY 4.0, free for non-commercial use). Forecasts and alerts from the National Weather Service.
