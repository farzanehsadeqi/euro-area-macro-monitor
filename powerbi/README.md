# Building the dashboard

Everything that needs knowledge is already written: the five Power Query
scripts in `queries/` and the measures in `measures.dax`. What is left is
placing visuals, which takes about twenty minutes.

The queries read from this repository's raw GitHub URLs, so the dashboard
refreshes from whatever the daily workflow last published. No gateway, no
local file path, and it works from any machine.

## 1. Load the tables

For each file in `queries/`:

*Home → Transform data → New Source → Blank Query → Advanced Editor*, replace
everything in the box with the file's contents, *Done*, then rename the query
to match the file name.

Five queries: `fct_observations`, `dim_indicator`, `dim_region`, `dim_date`,
`mart_policy_divergence`. Then *Close & Apply*.

If Power BI asks about privacy levels, set each source to **Public** —
they are public GitHub URLs.

**On the culture argument.** Each script ends its type conversion with
`"en-US"`. That is not decoration, and removing it breaks the report in a way
that does not look broken. The CSVs write numbers with a decimal point;
without a culture, Power Query parses them with whatever locale the machine
uses, and on a German Windows the point reads as a thousands separator. A
federal funds rate of 3.88 loads as 388, and a value carrying full float
precision loads as a seventeen-digit integer. The cards still render. Nothing
fails and nothing warns — the dashboard simply reports numbers that are wrong
by orders of magnitude and look plausible at a glance.

If you ever meet this in a file built before the scripts were fixed, the
file-level equivalent is *File → Options → Current file → Regional settings →
Locale for import*, set to English (United States), then *Apply changes*.

## 2. Relationships

*Model view*. Power BI will have guessed some of these; check each one is
**one-to-many, single direction, from the dimension to the fact**, and delete
anything it invented beyond this list:

| From | To |
|---|---|
| `dim_date[date_key]` | `fct_observations[observation_date]` |
| `dim_indicator[indicator_key]` | `fct_observations[indicator_key]` |
| `dim_region[region_key]` | `fct_observations[region_key]` |

`mart_policy_divergence` stays **unrelated** to everything. It is a flat
presentation table; relating it would create ambiguous filter paths and the
measures would start returning surprising numbers.

Power BI invents relationships on its own, and the one it reliably invents
here is `dim_region` to `dim_indicator` on `region_key` — a snowflake that
closes a loop once the real relationships exist, which is why it arrives
inactive. Delete it, then turn the behaviour off: *File → Options → Current
file → Data load → Autodetect new relationships after data is loaded*. The
schema is designed; it should not be guessed at on every refresh.

Then select `dim_date` and use *Table tools → Mark as date table*, with
`date_key` as the date column. Without this, any time-intelligence measure
silently misbehaves.

## 3. Measures

*Home → New measure*, one at a time, from `measures.dax`. Create them on the
`fct_observations` table. Order matters only in that `Latest Date` and
`Latest Value` must exist before the ones that reference them.

Two details in that file are worth understanding rather than just pasting:

**`REMOVEFILTERS` in the indicator pickers.** Without it, `[EA Policy Rate]`
returns blank inside any visual already sliced to a different indicator —
which is every matrix and most charts. It is not defensive clutter.

**`Latest Date` rather than `TODAY()`.** Daily and monthly series end on
different dates. Anchoring to today would blank out every monthly card.

## 4. Look and feel

Two settings do more for the result than any amount of formatting visuals
one at a time.

**Import the theme.** *Design → Themes → Import theme*, and choose
`macro_intelligence_editorial_theme.json`. It sets the palette, the page
background, borders, gridlines and type for every visual at once: teal for
the euro area, gold for the United States. That pair was chosen because blue
against yellow-brown stays distinguishable under all three common kinds of
colour blindness, which Power BI's default blue-on-blue does not.

**Set every page to 1280 x 720.** *Design → Page size → 1280 x 720 (HD)*.
The default is 1920 x 1080, and with the layout given below the content
occupies roughly 1260 x 620 of it, so everything huddles in one corner of a
mostly empty canvas. Nothing else in this guide changes the result as much.

One thing the theme may not reach: the big number on a card. The theme
styles the older `card` visual, while a card added recently is Power BI's
newer card visual, which takes its colour from a different key. If a number
comes out in the default grey rather than the theme's ink, select the card
and set *Format → Visual → Callout* to `#172F3A`.

A series takes its colour from its order in the field well, so keep the
euro area first in every chart. Otherwise the same bloc is teal in one chart
and gold in the next.

## 5. Pages

Each page answers one question, and that division is not cosmetic. The cards
read the star schema through the measures, which is related to `dim_date`.
The charts read `mart_policy_divergence`, which deliberately is not. Put both
on one page with a slicer and half the page moves while the other half sits
still — worse than having no slicer at all.

So: **a page's slicer must come from the same table its visuals read.**

**Overview — where things stand now**

Seven cards, three to a row, 380 x 140 each: ECB policy rate, US federal
funds rate, policy rate gap; euro area inflation, US inflation, inflation
gap; euro in US dollars. Rename each measure in the visual rather than
titling the card, and carry the unit in the name — a reader seeing 2.90 and
1.07 side by side should not have to guess which is a percentage. Gaps are
in percentage points, not percent.

Below them, a table: `dim_indicator[indicator_label]` against `Publication
Lag (days)`, with totals switched off.

That table replaced a single `Publication Lag` card, and the reason is worth
keeping. The measure takes a maximum, so one card shows the age of the
*freshest* series. In late December 2026 it read 1 — the policy rate was a
day old — while on the same screen euro area unemployment was 87 days old and
every inflation figure 56. A card saying 1 tells the reader everything is
current. The table tells the truth:

| Series | Days old |
|---|---|
| ECB policy rate | 1 |
| EUR/USD | 3 |
| Inflation and fed funds | 56 |
| Euro area unemployment | 87 |

Slicer from `dim_date[date_key]`, full width across the top.

**Monetary policy — how the rates got here**

Line chart, `month_start` on the axis, `ea_policy_rate` and `us_policy_rate`
as values, series renamed to Euro area and United States.

Below it the same chart for `ea_real_rate` and `us_real_rate`. This is the
one that carries an argument. The nominal rates have a similar shape; the
real rates do not. Both blocs ran deeply negative real rates through the
inflation shock — the euro area bottomed at -9.4% in October 2022, the US at
-8.4% in March — but the recovery parted. Over the two years to November
2026 the euro area averaged **-0.2%** and the US **+1.0%**, and the latest
readings are -1.1% against +0.1%.

Then a `Real Rate Spread` card. It will not match the chart's last point, and
that is correct rather than a bug: the card takes the latest reading of each
series, so it pairs a policy rate from last week with inflation from last
month, while the chart pairs November with November. Say so in the subtitle.
Both are defensible; silently showing two different numbers for the same
concept is not.

Slicer from `mart_policy_divergence[month_start]`, style *Between*.

**Prices and labour**

Line chart for `ea_inflation` and `us_inflation`, with *Analytics → Y-axis
constant line* at 2 for the target, dashed. Without that line the chart shows
two series going up and down; with it, the chart shows distance from a
mandate.

Below it `ea_unemployment` on its own, legend off.

Note the series start at different dates — euro area inflation in 1997, euro
area unemployment in 2000, US inflation only in 2016, because the FRED pull
begins in 2015 and a year-on-year figure needs twelve months behind it. Left
at full history the recent movement is squashed into the last third. Drag the
slicer in to around 2016; where you leave it is where it saves.

Slicer from `mart_policy_divergence[month_start]`, style *Between*.

If you ever build these from the star schema instead of the flat table, add
`Is Rate = 1` as a visual-level filter. `us_cpi` is an index around 337 and
euro area inflation is a rate around 3.7; nothing else stops them sharing an
axis.

## 6. Publishing

*File → Publish → My workspace* puts it on Power BI Service. For scheduled
refresh, the web source needs no gateway, so a daily refresh after 07:00 UTC
picks up each morning's commit.

## Design notes

Keep line charts to two or three series. With more, a sorted bar chart at a
point in time reads far better than a tangle of lines.

The exchange rate is bilateral and belongs to neither bloc, so it is a
standalone card rather than something to slice by region — slicing to US
would hide it, which is confusing rather than informative.
