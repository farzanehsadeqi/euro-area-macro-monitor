let
    Source = Csv.Document(
        Web.Contents("https://raw.githubusercontent.com/farzanehsadeqi/euro-area-macro-monitor/main/data/bi/mart_policy_divergence.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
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
    })
in
    Typed
