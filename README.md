# Where Americans come from

An updated take on "where people in each state were born", plus every state-to-state move the Census Bureau has
tabulated since 2005. Live page: https://zachzc3.github.io/state-migration/

- **Where people in each state were born:** for any state, 1850–2024, the share of its residents born there, in other
  states of each region, or abroad; flip it to see where people born in the state live now. Group the bands by
  **Region** or by **State**: in State mode the seven states with the largest average share over all the years get their
  own band and color (grouped by region), the rest are "Other states", and the table shows the same columns. Hover for
  every band's share in a year; tap a state on the map, or a state's band, to switch the chart to it.
- **Moves between states:** for any state and any span of years, where its newcomers came from, where its leavers went,
  and the net with every other state, plus the year-by-year totals.
- **Who's gaining and losing:** net domestic moves per 1,000 residents for every state.

## Data

- Moves: U.S. Census Bureau, [State-to-State Migration Flows](https://www.census.gov/data/tables/time-series/demo/geographic-mobility/state-to-state-migration.html),
  ACS 1-year estimates 2005–2024 (no 2020 release). Public domain. A mover lived in a different state a year earlier.
  `scripts/build_flows.py <folder of the downloaded tables> flows.json` parses every single-year table (old wide
  layouts and the 2023+ long layout) into `flows.json`.
- Birthplace, 1850–2000: census samples from IPUMS USA (Steven Ruggles, Sarah Flood, Matthew Sobek et al., *IPUMS USA*,
  Minneapolis, MN: IPUMS, 2026; https://usa.ipums.org): 1% samples, 5% for 1980–2000, variables `STATEFIP`, `BPL`,
  `PERWT`. Only the weighted state-by-birthplace counts are in this repo, not the microdata. No 1890 (that census was
  lost in a 1921 fire); 1850 and 1860 cover the free population only.
- Birthplace, 2005–2024: ACS Public Use Microdata through the Census Bureau's API, place of birth (`POBP`) by state,
  weighted by `PWGTP` (needs a free API key; no 2020 1-year release).
  `scripts/build_births.py ipums <extract.csv.gz> births.json` and `scripts/build_births.py acs <key file> births.json`
  build `births.json`, which holds every residence-state × birthplace count for each year, so both the region and the
  state views are computed in the page.
- Map: [us-atlas](https://github.com/topojson/us-atlas) state outlines (`states.json`), from Census cartographic boundaries.

Estimates come from a sample and carry margins of error (shown on hover). Inspired by the New York Times' 2014
"Where We Came From" charts; the data processing and design here are original.
