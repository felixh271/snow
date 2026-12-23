# Snow Models

A weather page that shows what each forecast model says, side by side, and explains in plain English why they disagree.

- 12 models per storm (HRRR, RRFS, Euro, GFS, ICON, Canadian, UK Met, NBM and two AI models), plus the official National Weather Service number
- A range, a confidence level with its reason, and the change since yesterday
- Counts from about 140 ensemble runs
- A written forecast for each storm, and a blended map with low, most likely and high versions
- Storm track: each model's low-pressure center on one map, with a plain read on how they disagree
- Hour-by-hour forecast for ten days, for all models together or any one of them
- Storm-total snow and rain maps for 10 models, temperature maps, and live US radar
- NWS alerts and forecaster notes, with jargon explained

It is one file, `index.html`. No account, key or build step. Open it in a browser, or serve it with GitHub Pages.

The blended range and confidence levels are rules of thumb and have not been scored against real storms. For decisions that matter, use the [National Weather Service](https://www.weather.gov/).

Maps use [Leaflet](https://leafletjs.com/), an Esri light gray base map with [OpenStreetMap](https://www.openstreetmap.org/copyright) data, [Open-Meteo's weather map layer](https://github.com/open-meteo/weather-map-layer) (GPL-2.0, loaded from a CDN), and radar from the [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/).

Model data by [Open-Meteo](https://open-meteo.com/) (CC BY 4.0, free for non-commercial use). Forecasts and alerts from the National Weather Service.
