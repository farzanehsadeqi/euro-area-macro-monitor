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

## 4. Pages

**Overview**
- Six cards: EA and US policy rate, EA and US inflation, EUR/USD, policy
  spread. Add `Publication Lag (days)` as a second card or a tooltip on each —
  it is what tells the reader how current each figure is.
- Line chart from `mart_policy_divergence`: `month_start` on the axis,
  `ea_policy_rate` and `us_policy_rate` as values.
- Bar chart below it, same axis: `policy_rate_spread`.

**Monetary policy**
- Line chart: `ea_policy_rate`, `us_policy_rate`.
- Line chart: `ea_real_rate`, `us_real_rate`. This is the chart that carries
  the argument — the nominal rates look similar in shape, the real rates do
  not, and the euro area has been running a materially negative real rate
  while the US has been around zero.
- Card: `Real Rate Spread`.

**Prices and labour**
- Line chart: `ea_inflation`, `us_inflation`, with a constant line at 2
  (*Analytics pane → Constant line*) for the target.
- Line chart: `ea_unemployment`.
- If you build any of these from the star schema instead of the flat table,
  add `Is Rate = 1` as a visual-level filter. `us_cpi` is an index around 337
  and euro area inflation is a rate around 3.7; nothing else stops them
  sharing an axis.

Use a date slicer from `dim_date[date_key]` on every page, defaulted to the
last five years. The full history runs to 1996 and squashes recent movement.

## 5. Publishing

*File → Publish → My workspace* puts it on Power BI Service. For scheduled
refresh, the web source needs no gateway, so a daily refresh after 07:00 UTC
picks up each morning's commit.

## Design notes

Keep line charts to two or three series. With more, a sorted bar chart at a
point in time reads far better than a tangle of lines.

The exchange rate is bilateral and belongs to neither bloc, so it is a
standalone card rather than something to slice by region — slicing to US
would hide it, which is confusing rather than informative.
