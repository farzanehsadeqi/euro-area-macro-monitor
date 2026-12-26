let
    Source = Csv.Document(
        Web.Contents("https://raw.githubusercontent.com/farzanehsadeqi/euro-area-macro-monitor/main/data/bi/fct_observations.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"indicator_key",        type text},
        {"region_key",           type text},
        {"observation_date",     type date},
        {"vintage_date",         type date},
        {"value",                type number},
        {"measure_type",         type text},
        {"category",             type text},
        {"frequency",            type text},
        {"publication_lag_days", Int64.Type}
    })
in
    Typed
