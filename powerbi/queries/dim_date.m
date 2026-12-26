let
    Source = Csv.Document(
        Web.Contents("https://raw.githubusercontent.com/farzanehsadeqi/euro-area-macro-monitor/main/data/bi/dim_date.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"date_key",      type date},
        {"year",          Int64.Type},
        {"quarter",       Int64.Type},
        {"month",         Int64.Type},
        {"month_name",    type text},
        {"year_month",    type text},
        {"month_start",   type date},
        {"quarter_start", type date},
        {"day_of_week",   Int64.Type},
        {"is_weekday",    type logical}
    })
in
    Typed
