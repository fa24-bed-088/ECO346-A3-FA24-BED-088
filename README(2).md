# ECO346 – Assignment 3 (Section B, Fall 2026) – FA24-BED-088

**Language:** Python (geopandas, pandas, matplotlib). **Run:** `python3 code/a3_remittances.py` – every input is read straight from the course repository URLs, no local copies. The script also writes `results.json` (every number below) and `area_shares.csv`.

**Focus country:** N = 088 → k = ((88 − 1) mod 217) + 1 = 88 → row 88 of `countries.csv` = **Indonesia (IDN)**.

---------------------------------------------------------------------

## Question 1 – From a raw World Bank file to a world map

**1.1 Read, reshape, drop aggregates.** I skipped the 4 note lines, reshaped the year columns into country-year rows, and joined to the metadata on `Country Code`. The join matched 265 of the 266 rows; the one non-match is `INX` "Not classified", which is not in the metadata, so it was dropped. Removing everything with an empty Region (the 48 aggregates) plus that row removes 49 rows.
- **217 economies remain** (equal to `countries.csv`).
- **174 of them have a 2023 value.**

**1.2 Three joins of the 2023 values to the 177 map units**

| Key | Map units with a value |
|---|---|
| ISO_A3 | 141 |
| **ISO_A3_EH** | **143** (best) |
| ADM0_A3 | 142 |

**1.3 Anti-joins on ISO_A3_EH.** 34 map units (incl. Antarctica) had no value; 31 data economies had no map unit. The recodable unit is **Kosovo**: the map has `-99` in ISO_A3_EH (ADM0_A3 = KOS) while the World Bank uses `XKX`. After recoding Kosovo → XKX, **144 of the 177 map units have a value**.

> *Why ISO_A3 misses two large countries, and why units are still empty (78 words):* Natural Earth writes `-99` in ISO_A3 for France and Norway (their codes are ambiguous because of overseas territories), so those two never match; ISO_A3_EH repairs them. Units remain blank for two reasons. Seven map units, such as Taiwan, Western Sahara and Antarctica, are not World Bank economies. Another 26, such as Afghanistan, Cuba, Iran, Syria and Greenland, are in the file but have no 2023 value. In addition, 30 small economies have no polygon in the 110m map.

**1.4 Focus country – Indonesia.** 2023 value = **1.06 % of GDP** (1.055). It **has a map unit** after the join (IDN, matched directly on ISO_A3_EH).

**1.5 Map** → `figures/q1_remittances_2023_equal_earth.svg`

![Q1 map](figures/q1_remittances_2023_equal_earth.svg)

 (Equal Earth, EPSG:8857, Antarctica left out, sequential YlGnBu classes, gray = no data).

---------------------------------------------------------------------

## Question 2 – Projections change what a map says

**2.1 Share of total area by continent (Antarctica excluded), %**

| Continent | Web Mercator (EPSG:3857) | Equal Earth (EPSG:8857) |
|---|---|---|
| Asia | 14.4 | 23.1 |
| Africa | 10.2 | 22.2 |
| North America | 34.6 | 18.1 |
| Europe | 31.1 | 17.1 |
| South America | 6.4 | 13.2 |
| Oceania | 3.3 | 6.3 |
| Seven seas (open ocean) | 0.0 | 0.0 |

**2.2 Side by side** → `figures/q2_mercator_vs_equal_earth.svg`

![Q2 maps](figures/q2_mercator_vs_equal_earth.svg)



**2.3 Which projection for a choropleth? (86 words)**
> A choropleth lets the reader judge a variable by how much coloured area they see, so it needs an equal-area projection such as Equal Earth. Web Mercator stretches areas away from the equator: Europe takes 31.1 % of the map's land area against 17.1 % in Equal Earth, while Africa shrinks to 10.2 % from 22.2 %. Africa is really bigger than Europe, yet Mercator makes it look about a third of Europe's size. That distorts how much of the world each colour seems to cover.

---------------------------------------------------------------------

## Question 3 – Mapping change (2023 minus 2013, percentage points of GDP)

**3.1 Results**
- Countries with both years: 167 overall; **141 of them are drawn on the map** (26 are small economies with no polygon).
- **Falls: 57** on the map (84 rises); 72 falls among all 167.
- **Largest rise: Nicaragua, +16.34 pp** (9.85 % → 26.18 %).
- **Largest fall: Armenia, −13.32 pp** (19.71 % → 6.40 %).
- **Indonesia: +0.22 pp** (0.83 % → 1.06 %).

(Tonga, +15.6 pp, and Naoero, −10.8 pp, have large moves but no polygon on this map. They do not change either extreme.)

![Q3 map](figures/q3_change_2013_2023_equal_earth.svg)

**3.2 Map** → `figures/q3_change_2013_2023_equal_earth.svg`. Diverging RdBu classes (red = fall, blue = rise); the limits are −17 to +17 and the class breaks are mirror images, so zero sits in the middle of a neutral class.

**3.3 Why the midpoint must be zero (74 words)**
> Zero is the only meaningful dividing line here: above it a country gained remittance dependence, below it a country lost it, so colour hue has to flip exactly at zero. If one side of the scale were longer, the neutral colour would sit at a non-zero value. Equal changes of the same size would then get different shades, small gains could look like losses (or the reverse), and the map would exaggerate one direction.

---------------------------------------------------------------------

## Bonus – Dorling cartogram

![Bonus Dorling cartogram](figures/bonus_dorling_2023.svg)

`figures/bonus_dorling_2023.svg`: 170 circles (map units with 2023 population in `wdi_multi.csv`), area ∝ population, colour = 2023 remittances. Python has no `cartogram_dorling()`, so the circles start from each unit's largest-polygon centroid in Equal Earth coordinates and are pushed apart until they stop overlapping (see the code).

> **What it shows that the Q1 map hides (74 words)**
> The Q1 map gives space to land area, so empty giants like Russia, Canada and Australia dominate and tiny, remittance-heavy places barely show. The cartogram weights by people. The 21 units above 10 % of GDP hold only about 2 % of these countries' population, while India, Pakistan, Bangladesh, Nigeria, the Philippines and Egypt (3–9 % of GDP) hold far more. A population-weighted average is 2.6 % of GDP, half the unweighted 5.1 %.

---------------------------------------------------------------------

## Files
- `code/a3_remittances.py` – full pipeline
- `figures/` – 4 SVG maps (Q1, Q2, Q3, bonus)
- `area_shares.csv`, `results.json` – computed numbers
