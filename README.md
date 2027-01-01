# U.S. State Atlas

An updated take on "where people in each state were born", plus every state-to-state move the Census Bureau has
tabulated since 2005. Live page: https://zachzc3.github.io/state-migration/

The **front page** has the headline figures, a map, a place search with the chosen state's figures, what stands out, and links to
every page. Its numbers come from `front.json`; run `python -I scripts/build_front.py . front.json` after changing the data files it
reads. The menu groups the pages: People, Moving, Money and home, Health and politics, and Compare & find. To add a page, add it to
the menu and the front page's list in `index.html`, and to `TABS`, `PANES` and `PAGES`.

The pages on moving are **Where people come from** (`#people`: birthplaces, rankings, natives, migration twins), **Moves** (`#moves`: flows
between states and counties, who moves, income) and **Population history** (`#history`: the census map and county peaks). Every
chart has a link button; its address is `#tab/chart` (such as `?state=PA#history/peak`), from the card's `data-l`. Data files
load the first time a tab needs them (`NEED` and `WARM` in `index.html`).

- **Where people in each state were born:** for any state, 1850–2024, the share of its residents born there, in other
  states of each region, or abroad; flip it to see where people born in the state live now. Group the bands by
  **Region** or by **State**: in State mode the seven states with the largest average share over all the years get their
  own band and color (grouped by region), the rest are "Other states", and the table shows the same columns. Hover for
  every band's share in a year; tap a state on the map, or a state's band, to switch the chart to it.
- **Ranking the states: newcomers, stayers and leavers:** from the same birthplace counts, every state ranked (map and
  table) by transplants (residents born in another state), homegrown residents, how many of the people born there still
  live there (keeps its people, or loses them), net draw (residents born in other states for every native living in another
  state), how spread out its natives elsewhere are, residents born abroad, and young (25–34) and retiree (65+) transplants,
  for any year, with the change since any earlier year and a play button through 1850–2024. Below it, each state's
  residents by age and birthplace (2024). Click a state to chart it above.
- **Where each state's natives end up:** for one state, where its natives living in other states live (map with arrows,
  ranked table); or every state's top destination at once.
- **Where the money moves:** state pairs ranked by the net income (IRS adjusted gross income) that moved between them,
  or by how much richer the movers going one way were than those coming back, with arrows on a map.
- **Who moves in and who moves out:** for any state, the age, schooling and income of people who moved in from another
  state and of those who left, next to all its residents (2024); and every state ranked by its net gain of college
  graduates, people 25–34, people 65 and older, or people making $75,000 or more.
- **Migration twins:** the states most alike in where their residents were born, where their natives went, or where
  their new arrivals came from.
- **County to county:** for any county, where people moving in came from and where those leaving went, county by
  county on a map, with income per person (IRS, 2023–24).
- **One-sided moves between states:** state pairs ranked by net flow, by how many moved for each one who moved back, or
  by total moves both ways, over the latest year, the last five or all years, with arrows on a map.
- **Where Americans lived, census by census:** a map from 1790 to 2020, plus the 2024 estimates, with a play button. It shades every county by
  people per square mile, with the 100 largest cities at each census as circles.
  A list shows the biggest cities or metro areas that year, and a chart follows any city against its metro area.
- **Where two-thirds of the population lives:** for any state, the densest areas holding any chosen share of its people, and its population
  center's path, at every census from the state's first (as early as 1790) to 2020, with a play button. 1790–1980 are modelled estimates.
- **When did your county peak?** every county colored by the census year (1790–2020, plus 2025 estimates) when it held its
  largest share of the U.S. population. Click years in the legend to show
  only those counties, zoom in, or click a county to chart its share of the country since 1790.
- **Moves between states:** for any state and any span of years, where its newcomers came from, where its leavers went,
  and the net with every other state, plus the year-by-year totals. A play button steps through the survey years.
- **Who's gaining and losing:** net domestic moves per 1,000 residents for every state, as a map for the years picked
  or year by year (2005–2024), one row per state. A play button steps through the years in either view: the map
  keeps one color scale for every year, and the rows re-sort.
- **Follow the money (IRS income migration):** state-to-state Adjusted Gross Income (AGI) migration from IRS Statistics of Income (SOI) files, tax years 2011–12 through 2023–24: net AGI gained or lost by state, average AGI per tax return for newcomers, leavers and stayers, pairwise state income corridors (2019–2024), and each state's 13-year annual net AGI bar chart.
- **Economy** (`#economy`): a map and ranked table of every state or **Census region** (with the **United States** pinned at the top) by income per person (as dollars,
  compared with the U.S., or **adjusted for cost of living** using BEA Regional Price Parities 2008–2024), the cost of living index (RPP) itself with a 2024 breakdown across goods, housing, utilities and services, GDP, GDP per person, real growth or share of U.S. GDP, with a play button through the years
  (income 1929–2025, GDP 1997–2025, RPP 2008–2024); the U.S., any Census region, or any state's income per person against all others since 1929; an **animated industry bubble chart (1997–2025)** showing all 14 industries growing and shrinking by GDP share or dollar GDP (plus a bar chart vs. the U.S.); the 100 largest metro areas by GDP, income per person and five-year real growth,
  each chartable against its state since 1969; **What things cost** (FRED/BLS everyday goods, inflation calculator 1947–2026, work-time required at average wages, and The Economist global Big Mac Index); and **American wealth & taxes** (Federal Reserve Distributional Financial Accounts 1989–2026:Q2 by wealth class, generation and income bracket in both share-of-the-pie and inflation-adjusted growing-pie views, asset composition, 1913–2026 top marginal tax rate, and federal tax bracket estimator).
- **Demographics** (`#demographics`): race for the U.S. or any state at every census since its first
  (1790–2020, plus 2024), with the Hispanic share since 1980, or race and Hispanic origin together for 2000–2024 (states
  and the 100 metro areas); a county map of each group's share, or of each county's largest group, in 2000, 2010,
  2020 and 2024, with a play button and a pie chart of any county's mix; a county map of any of about 400 groups
  (country of birth, picked from a world map or a list; Asian and Pacific Islander groups such as Hmong; American Indian
  and Alaska Native tribes; Hispanic origins; ancestries), with the counties where it is the largest share; a zoomable
  dot map of any of the 100 metro areas, one dot per 1 to 100 people of each group, scattered at random inside each 2020
  census block group, over a gray street map. It can also show household income, schooling, age, or owners and
  renters (ACS 2020–2024 block-group estimates), and clicking a legend group shows only its dots (click more to compare).
  It has a button that recounts the mix for whatever is on screen and an
  optional layer of cities, towns and neighborhoods (click one, or a row of its table, for its numbers); and,
  for the U.S., any state or metro, where its immigrants were born, its most common ancestries and its Hispanic origin
  groups, each mappable by state.
- **Sex, education & income** (`#social`): the typical person, picked with four buttons: Average American,
  State (or one of its counties), City (any city or town of 10,000+, or a whole metro area) and Neighborhood (in the 19
  cities split into neighborhoods). Switching levels stays in the same part of the country, and a level-by-level list
  compares the typical person in the neighborhood, its city, its state and the U.S. That's the more common sex, the median
  age, the largest race or Hispanic-origin group, the middle adult's schooling, the median household income and the
  largest religious group, each shown with its full breakdown. Also: a population pyramid against the U.S.,
  schooling and household income against the U.S., every county's degrees plotted against its income, a county map of
  eight measures (click a county to pick it), and a state map of any religious group alongside the place's whole
  religious mix.
- **Family** (`#family`), using the same place picker: married, never married and divorced adults,
  households with children and single parents, children per woman and the typical age of a new mother (from births in
  the past year), births to unmarried mothers, and same-sex married and cohabiting couples. Each comes with the U.S.
  for comparison and a level-by-level table (neighborhood, city, state, U.S.), plus marriage by sex, births by
  mother's age, a state map of same-sex couples, a county map of nine measures, and national survey figures on
  last names at marriage.
- **Housing & commute** (`#home`), same place picker:
  - **Language:** language spoken at home (12 groups) and how well people speak English, the top single languages
    for the state, and a state map of any of 41 languages.
  - **Housing costs:** owning vs. renting, home values, rents, and rent as a share of income.
  - **The homes:** year built, type of building, bedrooms and cars.
  - **Remote work and commuting:** work-from-home, driving alone, carpooling, public transit, walking/biking, one-way commute length, 60+ minute super-commuters, annual post-pandemic remote work trend (2021–2024), and a county-by-county commuting map.
  - Each comes with the U.S. for comparison, a level-by-level table and county maps.
- **Vices & safety** (`#vices`), state by state: pick a state for 20 balanced tiles with its figure, rank and the U.S.
  figure on crime, homelessness, overdose deaths, obesity, drinking, alcohol sold, smoking, vaping, fast-food places,
  bars, gambling jobs, DUI/drug/prostitution arrests, life expectancy, and marijuana/sports-betting legality; click a tile, or pick any of 41 measures or the two law maps, for a state map (grey where there is no figure)
  and ranked table. Arrest rates are flagged as reflecting enforcement as much as behavior.
- **Health** (`#health`), state by state: CDC NCHS state life expectancy at birth by sex (2018–2021, highlighting the 2019–2021 pandemic shift), a **1900–2024** U.S. historical life expectancy chart highlighting both the 1918 flu and 2020–21 COVID-19 pandemics with toggles for **by sex**, **by race (1900–2024)**, and **all race & Hispanic origin groups (2019–2024)**, and age-adjusted death rates across the 10 leading causes of death by state vs. the U.S.
- **Politics** (`#politics`): Cook-style Partisan Voting Index (PVI, 75% 2024 + 25% 2020 relative two-party presidential share) for all 51 jurisdictions and 3,104 counties, 2024 margin and 2020 → 2024 shift maps, Red vs. Blue domestic migration (`2005–2024`) and IRS AGI flows (`2011–2024`), Huntington–Hill 2030 Electoral College reapportionment projections, and a 3,104-county scatter explorer correlating PVI/shift with 12 demographic, economic, housing, and commuting traits.
- **Compare & find** (`#compare`):
  - **State at a glance:** one state's headline figures from every tab, each with its rank among the 50 states and D.C.;
    click a tile to open that topic, or copy a link (`?state=CO#compare`).
  - **Head-to-head comparison:** compare any two **states**, **metro areas (100)**, **cities/towns (2,840)**, or **neighborhoods (2,044 across 19 major cities)** side by side (with tailored rivalry presets and deep links into the Typical Person view).
  - **Find your state, county, city, or neighborhood:** interactive range sliders across key traits that highlight matching states (51), counties (3,140), cities (2,840 on the U.S. map), or neighborhoods (2,044 across 19 cities, with a per-city Rent vs. Income scatter plot) in real time.
- **Universal quick search & shareable URLs:** jump directly to any state, county, metro area, city, or neighborhood from the top bar, with synced state selection across tabs and shareable `?state=XX#tab` links.

- **Labor** (`#labor`; old `#rush` links still work), all 100 metro areas: one modelled weekday of each
  metro's commuters on a dark OpenStreetMap street map. Blue terraces show commuters at home and gold at work; a bus in the corner
  fills with everyone on the way, up to the day's busiest moment (gold heading to work, blue heading home); a clock, a play button and a time slider run
  the day, and tiles give the morning and evening peaks, when work overtakes home, and the busiest spot. Below the map,
  *Who works here*: jobs by industry against all 100 metros, the 8 biggest job sites (numbered on the map; click to zoom),
  and the big organizations headquartered in the area,
  plus pay bands against all 100 metros, the industry mix every other year since 2002, the areas that gain and lose the
  most people by day, where the residents of any neighborhood or town work, how people get to work, the share of jobs near downtown since 2002,
  the workday next to any other metro's, and median earnings against BEA metro price levels. A *Map shows*
  menu switches the map between the workday, working from home and getting to work without a car (by block group), busier by day or by night, and where an
  area's residents work (click an area).

## Data
- Labor, who works here (`employers.json`, built by `scripts/build_employers.py <LODES folder> cb_2020_us_bg_500k.zip
  history.json dots areas employers.json [wikidata cache folder]`, about 30 minutes): LODES 8 workplace area characteristics,
  primary jobs (JT01), by 2-digit NAICS sector, summed over the metro's counties and by block group for job sites (federal
  statistics never name employers; head-office blocks as below are left out of the sites). Organizations: Wikidata (CC0)
  businesses, universities and hospitals with a current headquarters in the metro's counties, not dissolved, subsidiaries of
  a listed parent dropped; employee counts are company-wide and only as current as Wikidata (the build script corrects headquarters moves
  Wikidata has missed: Boeing, Chicago to Arlington, Virginia, 2022). Basemap tiles: © OpenStreetMap contributors.
- Labor across metros (`labor/metrics.json`, built by `scripts/build_labor_metrics.py history.json rush dots labor employers.json
  MARPP.zip acsdt5y2024-b20002.dat labor/metrics.json`): each metro's workday curves; ACS 2020–2024 table B20002 median earnings
  and BEA Regional Price Parities for metro areas, 2024 (https://apps.bea.gov/regional/zip/MARPP.zip), both by 2023 metro
  definitions, matched by first city and state; and figures from the files below. Used by the Labor tab and by Compare & find
  (metro rows in Compare, and a *Metro areas (100)* level in Find).
- Labor, more (`labor/<metro>.json` and `labor/all.json`, built by `scripts/build_labor.py <pl folder> <ACS folder> <LODES folder>
  <older LODES folder> rush/_cache history.json dots areas labor [metro index ...]`, about 15 minutes): working from home and
  car-free commuting (transit, bike, walk) from ACS 2020–2024 table B08301 by block group; jobs within 5 and 10 km of downtown
  (the block group with the most jobs within 2 km) for every year of workplace files; day and night and where residents work from the block-group home-to-work counts
  `build_rushhour.py` caches (LODES 8 primary jobs), summed to neighborhoods (in the 19 cities that have them) or else the
  largest places, each block group going to the nearest; industry over time from LODES 8 workplace files (JT01) for 2002,
  2004, … 2022 and the newest year, by county; pay from the same files' three monthly earnings bands (not adjusted for inflation).
- Labor, the workday map (`rush/<metro>.json`, built by `scripts/build_rushhour.py <LODES folder> <ACS folder>
  cb_2020_us_bg_500k.zip history.json dots areas rush [metro index ...]`, all 100 by default, about 15 minutes): Census Bureau LEHD Origin-Destination
  Employment Statistics (LODES 8) 2024 (Michigan: 2021, its newest year), primary jobs, home and work block summed to block groups; American Community
  Survey 2020–2024 tables B08301 (to leave out people working from home), B08302 (time leaving home) and B08303 (travel
  time), by home tract. Time at work is an assumption (4–12 hour shifts, about 8 on average); the way home takes as long
  as the way there; trips over 100 km are left out. Workplace blocks with 10,000+ jobs that are 90%+ school or government
  jobs (LODES workplace files) are treated as head offices, and those workers are placed in their home block group.
  The curves are stored in low-rank form (6 components, about 1% error) and 6,000 sampled trips (no longer drawn).

- Moves: U.S. Census Bureau, [State-to-State Migration Flows](https://www.census.gov/data/tables/time-series/demo/geographic-mobility/state-to-state-migration.html),
  ACS 1-year estimates 2005–2024 (no 2020 release). Public domain. A mover lived in a different state a year earlier.
  `scripts/build_flows.py <folder of the downloaded tables> flows.json` parses every single-year table (old wide
  layouts and the 2023+ long layout) into `flows.json`.
- Who moves (`movers.json`, built by `scripts/build_movers.py <folder> movers.json`): American Community Survey 2024
  1-year, tables B07001, B07009, B07010, B07401, B07409 and B07410, by state.
- County to county (`countyflows/<state FIPS>.json`, built by `scripts/build_county_flows.py countyinflow2324.csv
  countyoutflow2324.csv countyflows`): IRS Statistics of Income county-to-county migration data, 2023–24.
- Birthplace by age (`births_age.json`, built by `scripts/build_births_age.py <acsdt1y2024-b06001.dat> births_age.json`):
  American Community Survey 2024 1-year, table B06001 (place of birth by age), by state.
- Birthplace, 1850–2000: census samples from IPUMS USA (Steven Ruggles, Sarah Flood, Matthew Sobek et al., *IPUMS USA*,
  Minneapolis, MN: IPUMS, 2026; https://usa.ipums.org): 1% samples, 5% for 1980–2000, variables `STATEFIP`, `BPL`,
  `PERWT`. Only the weighted state-by-birthplace counts are in this repo, not the microdata. No 1890 (that census was
  lost in a 1921 fire); 1850 and 1860 cover the free population only.
- Birthplace, 2005–2024: ACS Public Use Microdata through the Census Bureau's API, place of birth (`POBP`) by state,
  weighted by `PWGTP` (needs a free API key; no 2020 1-year release).
  `scripts/build_births.py ipums <extract.csv.gz> births.json` and `scripts/build_births.py acs <key file> births.json`
  build `births.json`, which holds every residence-state × birthplace count for each year, so both the region and the
  state views are computed in the page.
- Population history (`history.json`, built by `scripts/build_history.py <folder of downloads> history.json`; the
  script's docstring lists every file and URL): states 1790–1890 from the census counts as listed in Wikipedia's
  "List of U.S. states and territories by historical population"; counties 1790–1990 from Jonathan P. Schroeder,
  *Historical Population Estimates for 2010 U.S. States, Counties and Metro/Micro Areas, 1790–2010* (Data Repository
  for the University of Minnesota, 2016, http://doi.org/10.13020/D6XW2H, CC BY 4.0), estimates of each census's count
  within 2010 county borders, because 300+ counties were created after 1900; state totals
  1900–1990 from Richard Forstall's Census compilation *Population of Counties by Decennial Census: 1900 to 1990* (archived
  census.gov file); counties 2000–2024
  from Census population estimates files (2000 and 2020 estimates bases, 2010 census; Connecticut 2020 from the
  vintage-2020 estimate, and 2024 from its town estimates summed into the old counties, since later county files use
  its new planning regions); the 100 largest cities 1790–1990 from Census
  Working Paper 27 (Campbell Gibson, 1998), 2000, 2010 and 2024 from the Census place estimates files, 2020 and 2025 from the
  Census as listed in Wikipedia's "List of United States cities by population"; land areas and city locations from the
  2020 Census Gazetteer; metro areas are the Census Bureau's 2020 metropolitan statistical areas, summed from their
  counties back to 1790. County outlines are today's, from us-atlas `counties-10m.json`.
- County peaks (`peak.json`, drawn by `peak.js`, built by `scripts/build_peak.py <folder of downloads> history.json peak.json`): the
  same Schroeder file for every census 1790–2010 on fixed 2010 county borders (as in `history.json`), 2020 from `history.json`, 2025 from the Census Bureau's vintage-2025 county
  estimates. A peak is "firm" when its count needed no splitting between counties and no estimated year comes within 10% of it.
- Economy (`econ.json`, built by `scripts/build_econ.py <folder of downloads> history.json econ.json`): U.S. Bureau of
  Economic Analysis [regional data](https://apps.bea.gov/regional/downloadzip.htm), public domain: state GDP and GDP by
  industry (SAGDP, 1997–2025), state personal income and population (SAINC, 1929–2025), county GDP (CAGDP1, 2001–2025)
  and county personal income (CAINC1, 1969–2025), the county figures summed into the same 2020 metro areas. Connecticut
  metros stop at 2023, when BEA switched to the state's planning regions.
- Demographics (`demog.json`, built by `scripts/build_demog.py <folder of downloads> history.json demog.json`; the
  script's docstring lists every file and URL), all Census Bureau tables, public domain: race 1790–1990 and Hispanic
  origin 1980–1990 from Working Paper 56 (Campbell Gibson and Kay Jung, *Historical Census Statistics on Population
  Totals by Race, 1790 to 1990, and by Hispanic Origin, 1970 to 1990*, 2002); race and Hispanic origin by county for
  2000, 2010 and 2020 (the estimates bases, from those censuses) and July 2024 from the population estimates files
  (Connecticut 2020 from the vintage-2020 July estimate; for 2024 the map draws Connecticut's nine planning regions,
  which replaced its counties in 2022, from the Census 2024 cartographic boundary file `cb_2024_us_county_20m`); country of birth (B05006), ancestry (B04006) and Hispanic origin (B03001) from the 2020–2024 American
  Community Survey 5-year table-based summary files (the 1-year tables leave out about half the states), matched to the
  2020 metro areas through the 2023 delineation file. The county group map (`groups/`, built by
  `scripts/build_groups.py <folder of downloads> groups`) uses the same 5-year summary files at the county level, adding
  B02015 (Asian alone by group), B02016 (Native Hawaiian and Pacific Islander alone by group) and B02020 (American
  Indian and Alaska Native alone by tribe or village); since those tables report Connecticut by planning region, its
  towns (county subdivisions) are summed into its old counties, placed by the 2020 Gazetteer. World outlines: [world-atlas](https://github.com/topojson/world-atlas) (Natural Earth).
- Dot map (`dots/`, one file per metro, built by `scripts/build_dots.py <folder of downloads> history.json dots`): 2020
  Census redistricting data (P.L. 94-171) table P2 by block group, for every state in the 100 metro areas, and the
  Census 2020 cartographic boundary files for block groups and counties (`cb_2020_us_bg_500k`, `cb_2020_us_county_500k`,
  clipped to the shoreline). The outlines are projected to a local grid in 15 m steps and simplified (each file keeps
  the grid's exact origin, so the page can turn it back into latitude and longitude); the page places the dots itself,
  the same way on every visit, and draws them in Web Mercator over the street map. Place names are the 40 largest
  census places in each metro. Street map: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors
  (ODbL), standard tiles loaded from tile.openstreetmap.org in the visitor's browser and shown in gray.
- Dot map layers (`dotx/<layer>/<metro>.json`, built by `scripts/build_dotcats.py <folder of 2020 P.L. files and
  block group outlines> <folder of ACS files> history.json dots dotx`): American Community Survey 2020–2024 tables
  B19001 (household income), B15003 (schooling, 25 and older), B01001 (age) and B25003 (tenure) for each block group, in
  the same order as `dots/` (the script checks this). Connecticut's newer block group codes are matched to 2020 ones by
  tract and block group number; 39 block groups have no match and show no dots in these layers.
- Neighborhoods and cities (`areas/`, one file per metro, built by `scripts/build_areas.py <folder of downloads>
  history.json dots areas`; the script's docstring lists every file): cities and towns are every 2020 census place of
  10,000 people or more whose center is in the metro, with its exact 2020 count (P.L. 94-171 table P2), outlined from
  the Census 2020 place cartographic boundary files (`cb_2020_<state>_place_500k`). Neighborhoods are estimates: the
  2020 census blocks whose internal point falls inside each one are summed. Neighborhood maps, each from the city's (or
  county's) open data: New York (NYC Department of City Planning, 2020 Neighborhood Tabulation Areas), Los Angeles (Los
  Angeles County Countywide Statistical Areas, the City of Los Angeles communities), Chicago (community areas), Houston
  (super neighborhoods), Washington (D.C. neighborhood clusters, CC BY 4.0), Phoenix (urban villages), Boston
  (neighborhoods approximated by 2020 block groups), San Francisco (analysis neighborhoods), Seattle (Neighborhood
  Map Atlas, PDDL), Philadelphia (neighborhoods by Robert Cheetham, OpenDataPhilly, CC BY 4.0), Atlanta
  (neighborhoods), Detroit (current neighborhoods), Baltimore (neighborhood statistical areas), Minneapolis
  (neighborhoods), Denver (statistical neighborhoods), San Diego (community planning areas), Portland (neighborhood
  association boundaries, where a few shared areas count toward one neighborhood only), Pittsburgh (neighborhoods) and
  Austin (neighborhood planning areas).
- Family (`family.json`, `family_cty.json`, written by the same `scripts/build_social.py`, plus each area's family
  counts in `areas/`): American Community Survey 2020–2024 tables B12001 (marital status), B11005 (households with
  children under 18), B09001 (people under 18), B09019 (spouses and unmarried partners, opposite- and same-sex), B13016
  and B13002 (women who had a baby in the past year, by age and by marital status), and, for states and the U.S. only,
  B12007 (median age at first marriage) and B11009 (same-sex couples by sex). Children per woman is estimated from
  B13016's births by age, the way a total fertility rate is figured. Last names: Pew Research Center's April 2023
  survey (national figures only).
- Vices and safety (`vices.json`, built by `scripts/build_vices.py <folder of downloads> vices.json`), states and D.C. only:
  FBI Uniform Crime Reporting, *Crime in the United States, 2019*, Tables 5 (estimated offenses) and 69 (arrests, per
  resident of the area of agencies that reported; left blank under 25% coverage: Alabama, D.C., Florida, Georgia,
  Illinois); HUD 2025 Point-in-Time counts by state; CDC NCHS provisional drug overdose deaths, 12 months ending
  December 2025; CDC BRFSS 2024 prevalence (obesity, overweight, drinking, binge and heavy drinking, smoking, vaping,
  no exercise; no Tennessee survey in 2024); NIAAA Surveillance Report #124 (alcohol sold per person 14+, 2024); Census
  County Business Patterns 2023 (limited-service restaurants, drinking places, beer/wine/liquor stores, gambling and
  casino-hotel employees); Census population estimates (NST-EST2025). Marijuana and sports-betting status compiled
  from state law as of mid-2026. Not included: state gambling revenue, marijuana use and sales, and city or county crime.
- Home and language (`home.json`, `home_cty.json` from `scripts/build_social.py`, plus each area's vector in `areas/`):
  American Community Survey 2020–2024 tables C16001 (language spoken at home by ability to speak English, down to
  tracts), B16001 (41 languages, states and the U.S. only), B25002, B25003, B25075, B25077, B25063, B25064, B25070,
  B25034, B25035, B25024, B25041 and B25044 (occupancy, tenure, value, rent, rent burden, year built, units in
  structure, bedrooms, vehicles, down to block groups). Medians for metros, Connecticut counties and neighborhoods are
  read off the value, rent and year-built brackets.
- Sex, education and income (`social.json`, `social_cty.json`, built by `scripts/build_social.py <folder of downloads>
  <folder of Pew pages> history.json .`): Census Bureau American Community Survey 2020–2024 5-year estimates, from the
  table-based summary files (tables B01001 sex by age, B01002 median age, B15003 educational attainment, B19001 and
  B19013 household income, B03002 Hispanic or Latino origin by race) for the U.S., states, counties (Connecticut's old
  counties summed from its towns) and metro areas (summed from their counties, with medians read off the age groups and
  income brackets). `scripts/build_areas.py` adds the same figures to each city and town (its published place figures)
  and each neighborhood (block groups weighted by the share of their 2020 population inside it). Only published
  totals are used, never microdata.
- Religion: Pew Research Center, [2023–24 Religious Landscape Study](https://www.pewresearch.org/religious-landscape-study/),
  adults, for the U.S., every state and the 34 metro areas Pew reports. The published percentages are taken from each
  state and metro page. Counties, cities and neighborhoods show their metro's figures, or else their state's. The Census
  Bureau doesn't ask about religion.
- IRS income migration (`irs.json`, built by `scripts/build_irs.py <folder of stateinflow/stateoutflow CSVs> irs.json`): IRS Statistics of Income (SOI) state-to-state migration files, tax years 2011–12 through 2023–24, public domain.
- Cost of living / Regional Price Parities (`rpp.json`, built by `scripts/build_rpp.py SARPP.zip rpp.json`): U.S. Bureau of Economic Analysis Regional Price Parities (`SARPP.zip`, 2008–2024), public domain.
- Commuting & remote work (`commute.json`, `commute_cty.json`, built by `scripts/build_commute.py <folder> history.json .`): Census Bureau American Community Survey 2020–2024 5-year tables B08301, B08013 and B08303 (U.S., states, metros and counties, with Connecticut towns summed into its eight old counties), plus 2021–2024 1-year table B08301 for annual state remote-work trends.
- Health & life expectancy (`health.json`, built by `scripts/build_health.py <folder> econ.json health.json`): CDC NCHS U.S. State Life Expectancy by Sex (2018–2021), NCHS historical U.S. life tables (1900–2018), and NCHS Leading Causes of Death by State (age-adjusted death rates per 100,000, 1999–2017).
- Everyday prices & wealth (`prices.json`, `wealth.json`, built by `scripts/build_fred.py <folder> .`): Federal Reserve Economic Data (FRED / BLS average price series, CPI-U `CPIAUCSL`, average hourly earnings `AHETPI`, median home sale price `MSPUS`, 30-year mortgage rate `MORTGAGE30US`, historical top marginal federal income tax rate `IITTRHB`), Federal Reserve Board Distributional Financial Accounts (`dfa.zip`, 1989:Q3–2026:Q2), and The Economist Big Mac Index (2000–2026).
- Politics & PVI (`politics.json`, built by `scripts/build_politics.py <folder> econ.json politics.json <politics repo>/data/results.json`): 2020 and 2024 county-level presidential election results (`tonmcg/US_County_Level_Election_Results_08-24`), 2024 statewide totals from the certified counts in [zachzc3/politics](https://github.com/zachzc3/politics), Cook-style PVI (75% 2024 + 25% 2020 two-party vote share vs. U.S. average), and Huntington–Hill 2030 Electoral College projections from 2020–2025 BEA/Census state population growth.
- Map: [us-atlas](https://github.com/topojson/us-atlas) state outlines (`states.json`), from Census cartographic boundaries.

Estimates come from a sample and carry margins of error (shown on hover). Inspired by the New York Times' 2014
"Where We Came From" charts; the data processing and design here are original.

### Population concentration and metro projections

Open `?state=AZ#history/concentration`. Rebuild the state files with
`python -I scripts/build_concentration.py /tmp/centers` (1990–2020), then
`python -I scripts/build_concentration_early.py <grids> /tmp/centers` (1790–1980; its docstring lists the inputs).
`concentration/<fips>.json`: each triple stores longitude and latitude in hundred-thousandths of a degree and population, from
Census Bureau block-group mean centers (2000, 2010, 2020) and 1990 Summary Tape File 1A block groups at their internal points.
`concentration/early/<fips>.json`: one fixed set of points per state and a population list per census, from the 1 km grids of
[Fang & Jawitz (2018)](https://doi.org/10.6084/m9.figshare.5803110) (CC BY 4.0, model M5), rescaled to the county counts in
`history.json` and the state's census total. No 1960 grid exists, so that year averages the 1950 and 1970 patterns. Alaska and Hawaii
spread county counts over 1990 block groups; D.C. starts in 1990. These years are modelled: some of the change from 1980 to 1990 is the change of
method (the two-thirds area grows by about half in California, but by under 10% either way in Illinois, New York and Colorado).
The state width or height (whichever is larger) spans 400 grid steps.
D3 blur radius 8 smooths the weighted centers. The contour threshold includes at least two-thirds
of mapped residents by default, with ties. The slider supports 1% to 100%. The fraction counts centers, not individual addresses. Map scale
affects smoothing, so these outlines are unsuitable for comparing precise land fractions.

`metro_growth_2025_2050.csv` transcribes the 50 rounded growth percentages in
[Dion Thompson-Davoli’s graphic](https://x.com/2024dion/status/2137273654287520032).
The graphic credits Census Vintage 2025 county estimates and regional MPO forecasts.
The percentages have not been independently verified against the individual plans.
No absolute 2050 totals were inferred from the circles. These projections are separate from census observations.
