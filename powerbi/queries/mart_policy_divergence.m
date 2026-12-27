let
    Source = Csv.Document(
        Web.Contents("https://raw.githubusercontent.com/farzanehsadeqi/euro-area-macro-monitor/main/data/bi/mart_policy_divergence.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // The "en-US" is not decoration. The CSV writes numbers with a dot and
    // dates as ISO. Without a culture, Power Query parses them with whatever
    // locale Windows happens to use, and on a German machine the dot reads as
    // a thousands separator: a policy rate of 3.88 becomes 388, and a value
    // carrying full float precision becomes a seventeen-digit integer. The
    // cards still render, which is what makes it dangerous.
    Typed = Table.TransformColumnTypes(Headers, {
        {"month_start",             type date},
        {"ea_policy_rate",          type number},
        {"us_policy_rate",          type number},
        {"policy_rate_spread",      type number},
        {"ea_inflation",            type number},
        {"us_inflation",            type number},
        {"inflation_gap",           type number},
        {"ea_inflation_vs_target",  type number},
        {"us_inflation_vs_target",  type number},
        {"ea_real_rate",            type number},
        {"us_real_rate",            type number},
        {"real_rate_spread",        type number},
        {"ea_unemployment",         type number},
        {"eur_usd",                 type number}
    }, "en-US")
in
    Typed
