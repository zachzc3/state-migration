# Where Americans come from

An updated take on "where people in each state were born", plus every state-to-state move the Census Bureau has
tabulated since 2005. Live page: https://zachzc3.github.io/state-migration/

- **Where people in each state were born:** share of each state's residents born there, in each other state, or abroad,
  2005–2024, from American Community Survey Public Use Microdata (place of birth by state of residence).
- **Moves between states:** for any state and any span of years, where its newcomers came from, where its leavers went,
  and the net with every other state, plus the year-by-year totals.
- **Who's gaining and losing:** net domestic moves per 1,000 residents for every state.

## Data

- Moves: U.S. Census Bureau, [State-to-State Migration Flows](https://www.census.gov/data/tables/time-series/demo/geographic-mobility/state-to-state-migration.html),
  ACS 1-year estimates 2005–2024 (no 2020 release). Public domain. A mover lived in a different state a year earlier.
  `scripts/build_flows.py <folder of the downloaded tables> flows.json` parses every single-year table (old wide
  layouts and the 2023+ long layout) into `flows.json`.
- Birthplace: ACS Public Use Microdata, place of birth (`POBP`) by state (`ST`), person weights (`PWGTP`).
- Map: [us-atlas](https://github.com/topojson/us-atlas) state outlines (`states.json`), from Census cartographic boundaries.

Estimates come from a sample and carry margins of error (shown on hover). Inspired by the New York Times' 2014
"Where We Came From" charts; the data processing and design here are original.
