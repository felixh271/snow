# Snow Models

A weather page that shows what each forecast model says, side by side, and explains in plain English why they disagree.

- 12 models per storm (HRRR, RRFS, Euro, GFS, ICON, Canadian, UK Met, NBM and two AI models), plus the official National Weather Service number
- A written forecast for each storm, a boom or bust chart from about 140 simulated storms, and a check on how each model has swung between runs
- Snow maps with printed totals for 10 models, at 10:1 or the Kuchera ratio, for one storm or the whole run, plus a blended map, side-by-side comparison, temperature and live US radar
- Storm track: each model's low-pressure center on one map
- Ten-day hourly forecast and a travel trouble strip
- Ski view: ranks nearby mountains by base and summit snow
- NWS alerts and forecaster notes, with jargon explained
- Share images, saved places and links

It is one file, `index.html`. No account, key or build step. Open it in a browser, or serve it with GitHub Pages.

The blended range and confidence levels are rules of thumb and have not been scored against real storms. For decisions that matter, use the [National Weather Service](https://www.weather.gov/).

State lines are from [us-atlas](https://github.com/topojson/us-atlas). Maps use [Leaflet](https://leafletjs.com/), an Esri light gray base map with [OpenStreetMap](https://www.openstreetmap.org/copyright) data, [Open-Meteo's weather map layer](https://github.com/open-meteo/weather-map-layer) (GPL-2.0, loaded from a CDN), and radar from the [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/).

Model data by [Open-Meteo](https://open-meteo.com/) (CC BY 4.0, free for non-commercial use). Forecasts and alerts from the National Weather Service.
